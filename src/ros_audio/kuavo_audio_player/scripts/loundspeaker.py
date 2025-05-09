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
from kuavo_audio_player.srv import playmusic, playmusicResponse
import os
import subprocess
import time
audio_path = "/home/lab/.config/lejuconfig/music"

class MusicPlayerNode:
    def __init__(self):
        while not self.check_sound_card():
            print("未检测到播音设备，不启用播音功能！")
            time.sleep(10000)   

        rospy.init_node('music_player_node')
        self.service = rospy.Service('play_music', playmusic, self.play_music_callback)
        self.music_directory = audio_path
        self.audio_subscriber = rospy.Subscriber('audio_data', Int16MultiArray, self.audio_callback, queue_size=10)
        rospy.loginfo("已创建 audio_data 话题的订阅者")

        # 初始化 PyAudio 播放
        self.chunk_size = 8192
        self.buffer_queue = queue.Queue(maxsize=50)  # 限制最大缓冲块数
        self.playing = True
        self.empty_count = 0
        self.rate = 16000
        self.channels = 1

        self.p = pyaudio.PyAudio()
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

    def play_music_callback(self, req):
        try:
            music_file = os.path.join(self.music_directory, f"{req.music_number}")
            play_command = ['play', '-q', music_file]
            subprocess.call(play_command)
            rospy.loginfo(f"播放本地音乐 {music_file}，音量 {req.volume}%")
            return playmusicResponse(success_flag=True)
        except Exception as e:
            rospy.logerr(f"播放音乐出错: {str(e)}")
            return playmusicResponse(success_flag=False)

    def stop_music(self):
        """
        停止当前正在播放的音乐
        """
        try:
            # 使用系统命令停止所有正在播放的音乐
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
