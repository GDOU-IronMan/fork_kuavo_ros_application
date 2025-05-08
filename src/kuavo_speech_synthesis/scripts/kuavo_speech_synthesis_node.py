#!/opt/lejurobot/kuavo-wifi-announce/venv/bin/python
import rospy
import rospy.service
from kuavo_speech_synthesis.srv import SpeechSynthesis, SpeechSynthesisResponse
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from tts_generate import TTSGenerator

class SpeechSynthesisNode:
    def __init__(self):
        self.tts = TTSGenerator()
        rospy.init_node('kuavo_speech_synthesis_node')
        self.service = rospy.Service('speech_synthesis', SpeechSynthesis, self.speech_synthesis_callback)
        rospy.loginfo("语音合成服务已启动")

    def speech_synthesis_callback(self, req):
        """
        ROS服务回调函数，接收文本并合成语音
    
        Args:
            req: 服务请求，包含要合成的文本
            
        Returns:
            TriggerResponse: 服务响应，包含成功/失败状态和消息
        """
        try:
            text = req.data
            if not text.strip():
                return SpeechSynthesisResponse(success=False)
                
            rospy.loginfo(f"正在合成音频: {text}")
            if self.tts.generate_text_to_speech(text, "output.wav"):
                rospy.loginfo("音频合成成功")
                os.system('aplay output.wav')
                return SpeechSynthesisResponse(success=True)
            else:
                rospy.logwarn("音频合成失败")
                return SpeechSynthesisResponse(success=False)
        except Exception as e:
            rospy.logerr(f"语音合成服务发生错误: {e}")
            return SpeechSynthesisResponse(success=False)
    def run(self):
        rospy.spin()
def main():
    """
    ROS节点主函数
    """
    speech_synthesis = SpeechSynthesisNode()
    # 保持节点运行
    speech_synthesis.run()

if __name__ == '__main__':
    try:
        main()
    except rospy.ROSInterruptException:
        pass

    
