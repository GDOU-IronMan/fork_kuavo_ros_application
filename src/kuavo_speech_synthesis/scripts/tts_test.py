#import rospy
#import rospy.service
#from std_srvs.srv import Trigger, TriggerResponse
import os
from tts_generate import TTSGenerator
from tts_generate import TTSGenerator


tts = TTSGenerator()
print("欢迎使用文本转语音系统！")
print("请输入要转换的文本，输入'退出'结束程序。")

while True:
    try:
        user_input = input("请输入文本: ")
        if user_input.lower() == '退出':
            print("程序已退出")
            break
        
        if not user_input.strip():
            print("输入不能为空，请重新输入")
            continue
            
        print(f"正在合成音频: {user_input}")
        if tts.generate_text_to_speech(user_input, "test.wav"):
            print("音频合成成功，正在播放...")
            # os.system('aplay test.wav')
        else:
            print("音频合成失败，请重试")
    except KeyboardInterrupt:
        print("\n程序已中断")
        break
    except Exception as e:
        print(f"发生错误: {e}")

class Generate_speech:
    def __init__(self) -> None:
        rospy.init_node('generate_speech_node')
        self.servuce = rospy.Service('generate_speech', Trigger, self.generate_speech_callback  )

    def generate_speech_callback(self, req):
        print("生成语音")
        return TriggerResponse(success=True, message="语音生成成功")
    
    
