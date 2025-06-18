#!/usr/bin/env python3
import rospy
import numpy as np
import threading
import queue
try:    
    import pyaudio
except ImportError:
    print("pyaudio 未安装，先安装 pyaudio")
    command = "sudo apt-get install python3-pyaudio"
    os.system(command)  
    import pyaudio
from std_msgs.msg import Int16MultiArray
from std_msgs.msg import Bool
from kuavo_msgs.srv import playmusic, playmusicResponse
import os
import subprocess  # 引入 subprocess 模块
import time

audio_path = "/home/kuavo/.config/lejuconfig/music"
print(audio_path)

class MusicPlayerNode:
    def __init__(self):
        while not self.check_sound_card():
            print("未检测到播音设备，不启用播音功能！",flush=True)
            time.sleep(10000)

        rospy.init_node('music_player_node')
        self.service = rospy.Service('play_music', playmusic, self.play_music_callback)
        self.music_directory = rospy.get_param('music_path', "/home/kuavo/.config/lejuconfig/music")
        self.audio_subscriber = rospy.Subscriber('audio_data', Int16MultiArray, self.audio_callback, queue_size=10)
        self.stop_music_subscriber = rospy.Subscriber('stop_music', Bool, self.stop_music_callback, queue_size=10)   
        rospy.loginfo("已创建 audio_data 话题的订阅者")

        # 初始化 PyAudio 播放
        self.chunk_size = 8192
        self.buffer_queue = queue.Queue(maxsize=50)  # 限制最大缓冲块数
        self.playing = True
        self.empty_count = 0
        self.rate = 16000
        self.channels = 1

        self.p = pyaudio.PyAudio()
        self.current_music_process = []
        self.stream = self.p.open(format=pyaudio.paInt16,
                                  channels=self.channels,
                                  rate=self.rate,
                                  output=True,
                                  frames_per_buffer=self.chunk_size)

        # 播放线程
        self.play_thread = threading.Thread(target=self.play_from_buffer)
        self.play_thread.daemon = True
        self.play_thread.start()

    def set_rate(self, new_rate):
        if self.stream is not None:
            self.stream.stop_stream()
            self.stream.close()

        self.rate = new_rate
        self.stream = self.p.open(format=pyaudio.paInt16,
                                channels=1,
                                rate=self.rate,
                                output=True,
                                frames_per_buffer=self.chunk_size)


    def audio_callback(self, msg):
        try:
            # rospy.loginfo(f"收到音频块，大小: {len(msg.data)}")
            audio_chunk = np.array(msg.data, dtype=np.int16)
            if len(audio_chunk) < self.chunk_size and self.buffer_queue.qsize() == 0:
                rospy.loginfo(f"音频块大小不足，补齐")
                audio_chunk = np.concatenate((audio_chunk, np.zeros(self.chunk_size - len(audio_chunk), dtype=np.int16))) 
            self.buffer_queue.put(audio_chunk, timeout=1)  # 超时避免卡死
        except queue.Full:
            rospy.logwarn("音频缓冲区已满，丢弃音频块")
        except Exception as e:
            rospy.logerr(f"添加到缓冲区失败: {e}")

    def play_from_buffer(self):
        while not rospy.is_shutdown():
            try:
                chunk = self.buffer_queue.get(timeout=1)
                self.stream.write(chunk.tobytes())
            except queue.Empty:
                if(self.empty_count > 100):
                    rospy.logwarn("缓冲区为空，等待音频输入")
                    self.empty_count = 0
                self.empty_count += 1
            except Exception as e:
                rospy.logerr(f"播放缓冲区音频失败: {e}")

    def check_sound_card(self):
        try:
            headphone_command = 'pactl list | grep -i Headphone'
            headphone_result = subprocess.run(headphone_command, shell=True, capture_output=True, text=True)
            if "not available" not in headphone_result.stdout:
                return True

            speaker_command = 'pactl list | grep -i Speaker'
            speaker_result = subprocess.run(speaker_command, shell=True, capture_output=True, text=True)
            return bool(speaker_result.stdout.strip())
        except Exception as e:
            print(f"检查声卡状态时出错: {str(e)}")
            return False
        

    # 异步方式：启动一个线程监控音乐进程，播放结束后自动恢复pyaudio
    def monitor_music_process(self, proc):
        try:
            proc.wait()
            try:
                self.p = pyaudio.PyAudio()
                self.stream = self.p.open(format=pyaudio.paInt16,
                                            channels=1,
                                            rate=self.rate,
                                            output=True,
                                            frames_per_buffer=self.chunk_size)
                rospy.loginfo("音乐播放结束，已重新打开pyaudio")
            except Exception as e:
                rospy.logerr(f"重新打开pyaudio时出错: {e}")
        except Exception as e:
            rospy.logerr(f"监控音乐进程时出错: {e}")

    def play_music_callback(self, req):
        try:
            # 1. 回调开始时释放pyaudio资源
            try:
                if self.stream is not None:
                    self.stream.stop_stream()
                    self.stream.close()
                    self.stream = None
                if self.p is not None:
                    self.p.terminate()
                    self.p = None
                rospy.loginfo("已释放pyaudio资源，准备播放本地音乐")
            except Exception as e:
                rospy.logwarn(f"释放pyaudio资源时出错: {e}")

            music_file = os.path.join(self.music_directory, f"{req.music_number}")
            volume = req.volume / 100
            play_command = ['play', '-q', music_file, 'vol', str(volume)]
            process = subprocess.Popen(play_command)
            self.current_music_process.append(process)
            rospy.loginfo(f"播放本地音乐 {music_file}，音量 {req.volume}%，进程ID: {process.pid}")
            monitor_thread = threading.Thread(target=self.monitor_music_process, args=(process,))
            monitor_thread.daemon = True
            monitor_thread.start()

            return playmusicResponse(success_flag=True)
        except Exception as e:
            rospy.logerr(f"播放音乐出错: {str(e)}")
            return playmusicResponse(success_flag=False)

    def stop_music_callback(self, msg):
        """
        停止当前正在播放的音乐
        """
        if msg.data:
            try:
                # 如果有记录的音乐进程，直接终止该进程
                if self.current_music_process is not None:
                    for process in self.current_music_process:
                        if process.poll() is None:  # 检查进程是否仍在运行
                           kill_command = ['kill', '-9', str(process.pid)]
                           subprocess.call(kill_command)    
                           rospy.loginfo(f"已停止音乐进程 PID: {process.pid}")
                    self.current_music_process = []
                else:
                    # 使用系统命令停止所有正在播放的音乐（备用方法）
                    stop_command = ['killall', 'play']
                    subprocess.call(stop_command)
                    rospy.loginfo("已停止所有正在播放的音乐")
                
                self.buffer_queue.queue.clear()
                return True
            except Exception as e:
                rospy.logerr(f"停止音乐时出错: {str(e)}")
                return False

    def shutdown(self):
        self.playing = False
        self.stream.stop_stream()
        self.stream.close()
        self.p.terminate()
        rospy.loginfo("播放已停止，资源已释放")

    def run(self):
        rospy.on_shutdown(self.shutdown)
        rospy.spin()

if __name__ == '__main__':
    player_node = MusicPlayerNode()
    player_node.run()
