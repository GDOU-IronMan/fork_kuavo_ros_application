 #!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import math
import os
import rospkg
import rospy
import cv2
from std_srvs.srv import Empty,Trigger,SetBool
from sensor_msgs.msg import Joy
from geometry_msgs.msg import Twist
from sensor_msgs.msg import Image
from cv_bridge import CvBridge, CvBridgeError
import numpy as np
from ultralytics import YOLO
from kuavo_msgs.srv import Roban2ArmAction
from kuavo_msgs.msg import robotHeadMotionData


import rospy
from std_msgs.msg import String
import sys
import tty
import termios
import select


class MoveBoxes:
    def __init__(self):
        rospy.init_node('move_boxes', anonymous=True)

        # 创建 joy 订阅者，订阅 joy 消息
        self.joy_pub = rospy.Publisher('/joy', Joy, queue_size=10)
        self.joy_msg = Joy()
        self.joy_msg.axes = [0.0] * 8
        self.joy_msg.buttons = [0] * 11

        self.is_grad_boxes =  False
        self.is_enable_move = False
        self.is_grad_finish = False

        # 获取当前 ros 包的路径
        self.package_path = rospkg.RosPack().get_path('roban2_move_boxes')
        model_path = os.path.join(self.package_path, 'model/best.pt')
        self.model = YOLO(model_path)


        # 创建一个 CvBridge 对象用于 ROS 图像与 OpenCV 图像之间的转换
        self.bridge = CvBridge()

        # 创建 Twist 消息对象
        self.twist = Twist()
        self.pose_twist = Twist()

        # 图像订阅者，订阅原始图像话题
        self.image_sub = rospy.Subscriber("/camera/color/image_raw", Image, self.image_callback)

        # 图像发布者，发布处理后的图像
        self.image_pub = rospy.Publisher("/camera/color/image_processed", Image, queue_size=10)

        # 头控制发布
        self.head_pub = rospy.Publisher('/robot_head_motion_data', robotHeadMotionData, queue_size=1)

        self.pose_pub = rospy.Publisher('/cmd_pose', Twist, queue_size=10)

        # 创建 cmd_vel 话题发布者
        self.cmd_vel_pub = rospy.Publisher('/cmd_vel', Twist, queue_size=10)

        # 发布键盘按键消息
        self.keyboard_pub = rospy.Publisher('/key_pressed', String, queue_size=10)

        # 抓取动作服务
        self.grab_boxes = rospy.ServiceProxy('/roban2_arm_action', Roban2ArmAction)

        # key 的发布和订阅
        self.key_pub = rospy.Publisher('/key_pressed', String, queue_size=10)
        self.key_sub = rospy.Subscriber('/key_pressed', String, self.keyboard_callback)

        self.offset_x = 0
        self.offset_y = 0
        self.area_ratio = 0

        

    def image_callback(self, data):

        if True:
            rate = rospy.Rate(30)
            try:
                # 将 ROS Image 转换为 OpenCV 格式
                cv_image = self.bridge.imgmsg_to_cv2(data, "bgr8")
                frame = cv_image

                # 运行模型
                results = self.model.predict(frame, conf=0.60, classes=[0], verbose=False)

                # 创建一个空列表，用于存储多个箱子的位置和大小
                offset_x_list = []
                offset_y_list = []
                area_ratio_list = []

                # 获取所有检测框
                boxes = results[0].boxes.xyxy.cpu().numpy()  # 坐标

                # 绘制边界框和中心
                for box in boxes:
                    cv2.rectangle(frame, (int(box[0]), int(box[1])), (int(box[2]), int(box[3])), (0, 255, 0), 2)
                    cv2.circle(frame, (int(box[0] + (box[2] - box[0]) / 2), int(box[1] + (box[3] - box[1]) / 2)), 5,
                               (0, 0, 255), -1)

                    # 计算矩形框中心和图像中心之间的偏移量
                    offset_x, offset_y = box[0] + (box[2] - box[0]) / 2 - (frame.shape[1] / 2+70), box[1] + (
                            box[3] - box[1]) / 2 - frame.shape[0] / 2

                    # 计算矩形框的面积比例
                    area_ratio = ((box[2] - box[0]) * (box[3] - box[1])) / (frame.shape[1] * frame.shape[0])
                    # rospy.loginfo("面积比: {:.2f} %".format(area_ratio * 100))

                    # 保存到列表中
                    offset_x_list.append(offset_x)
                    offset_y_list.append(offset_y)
                    area_ratio_list.append(area_ratio)

                    cv2.putText(frame, f'Offset X: {offset_x:0.0f}', (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255),
                                2)
                    cv2.putText(frame, f'Offset Y: {offset_y:0.0f}', (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255),
                                2)
                    cv2.putText(frame, f'Area Ratio: {area_ratio*100:0.2f} %', (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                                (0, 0, 255), 2)

                center_x = frame.shape[1] // 2+70
                center_y = frame.shape[0] // 2

                # 绘制图像中心坐标系
                cv2.line(frame, (center_x, 0), (center_x, frame.shape[0]), (0, 0, 255), 2)
                cv2.line(frame, (0, center_y), (frame.shape[1], center_y), (0, 0, 255), 2)

                # # 显示原始图像处理结果
                # cv2.imshow('result', frame)
                # cv2.waitKey(1)  # 等待 1ms 来刷新窗口

                # 控制机器人运动，检测到多个箱子先搬左边的那个
                if offset_x_list == []:
                    offset_x_list.append(0)
                    offset_y_list.append(0)
                    area_ratio_list.append(0)
                else:
                    # offset_x_list按 x 的升序排序， offset_y_list 和 area_ratio_list按照 offset_x_list变换的顺序进行排序
                    offset_x_list, offset_y_list, area_ratio_list = zip(*sorted(zip(offset_x_list, offset_y_list, area_ratio_list)))
                    pass

                # 获取最左边箱子的位置和大小
                self.offset_x= offset_x_list[0]
                self.offset_y = offset_y_list[0]
                self.area_ratio = area_ratio_list[0]

            except CvBridgeError as e:
                rospy.logerr(e)
                return

            try:
                # 将处理后的 OpenCV 图像转回 ROS Image 消息并发布
                ros_msg = self.bridge.cv2_to_imgmsg(frame, "bgr8")
                self.image_pub.publish(ros_msg)
                pass
            except CvBridgeError as e:
                rospy.logerr(e)

            rate.sleep()

    def keyboard_callback(self, data):
        self.key = data.data

        # 如果等于keyboard_key为空格，则执行抓取动作
        if self.key == ' ':

            if not self.is_enable_move:
                # 步态切换
                self.is_enable_move =  True
                self.joy_msg.buttons[0] = 0
                self.joy_msg.buttons[3] = 1
                rospy.loginfo("Start moving")
            else:
                self.is_enable_move = False
                # 步态切换
                # 获取当前self.twist.linear.x，逐渐减小，最终变为0 ，
                def adjust_value(value):
                    if value > 0:
                        value -= 0.05
                        if value < 0:
                            value = 0.0
                    else:
                        value += 0.05
                        if value > 0:
                            value = 0.0
                    return value

                while self.twist.linear.x != 0 or self.twist.angular.z != 0:
                    self.twist.linear.x = adjust_value(self.twist.linear.x)
                    self.twist.angular.z = adjust_value(self.twist.angular.z)

                    self.cmd_vel_pub.publish(self.twist)
                    rospy.sleep(0.5)

                self.joy_msg.buttons[0] = 1
                self.joy_msg.buttons[3] = 0

                rospy.loginfo("Stop moving")

    def robot_moves_go(self):
        
        if self.is_enable_move and not self.is_grad_boxes and not self.is_grad_finish:

            if self.offset_x > 50:
                rospy.loginfo("Turn right")
                self.twist.linear.x = 0.0
                self.twist.angular.z = -0.05
                self.cmd_vel_pub.publish(self.twist)
            elif self.offset_x < -50:
                rospy.loginfo("Turn left")
                self.twist.linear.x = 0.0
                self.twist.angular.z = 0.05
                self.cmd_vel_pub.publish(self.twist)
            else:
                if self.offset_y > 190:
                    rospy.loginfo("Move backward")
                    self.twist.linear.x = -0.05
                    self.twist.angular.z = 0.0
                    self.cmd_vel_pub.publish(self.twist)

                elif self.offset_y < 110:
                    rospy.loginfo("fast:Move forward:offset_y:{self.offset_y},area_ratio:{self.area_ratio}")
                    self.twist.linear.x = 0.1
                    self.twist.angular.z = 0.0
                    self.cmd_vel_pub.publish(self.twist)

                elif self.offset_y < 130:
                    rospy.loginfo(f"Move forward:offset_y:{self.offset_y},area_ratio:{self.area_ratio}")
                    self.twist.linear.x = 0.025
                    self.twist.angular.z = 0.0
                    self.cmd_vel_pub.publish(self.twist)

                else:
                    # 停止机器人运动
         
                    if self.offset_y > 130 and self.area_ratio <0.35:
                        # 开始进行抓取动作
                        def adjust_value(value):
                            if value > 0:
                                value -= 0.05
                                if value < 0:
                                    value = 0.0
                            else:
                                value += 0.05
                                if value > 0:
                                    value = 0.0
                            return value

                        while self.twist.linear.x != 0 or self.twist.angular.z != 0:
                            # self.twist.linear.x = adjust_value(self.twist.linear.x)
                            # self.twist.angular.z = adjust_value(self.twist.angular.z)

                            self.twist.linear.x = 0
                            self.twist.angular.z = 0

                            self.cmd_vel_pub.publish(self.twist)
                            rospy.sleep(0.5)

                        self.joy_msg.buttons[0] = 1
                        self.joy_msg.buttons[3] = 0
                        self.joy_pub.publish(self.joy_msg)

                        rospy.sleep(3)
                        rospy.loginfo("下蹲")
                        self.pose_twist.linear.z = -0.1
                        self.pose_pub.publish(self.pose_twist)
                        rospy.sleep(3)


                        rospy.loginfo("Start grab")

                        # while True:
                    

                        self.grad_boxes()

                        # 休眠1s
                        rospy.sleep(3)
                        rospy.loginfo("上蹲")
                        self.pose_twist.linear.z = 0.1
                        self.pose_pub.publish(self.pose_twist)
                        rospy.sleep(3)

                        self.robot_moves_back()


                        rospy.spin()

                    # if self.area_ratio > 0.15:
                    #     rospy.loginfo("减速前进:area_ratio:)
                    #     # 面积比小于阈值，慢速前进
                    #     self.twist.linear.x = 0.025
                    #     self.cmd_vel_pub.publish(self.twist)
                    #     pass
   
    def robot_moves_back(self):
        rospy.loginfo("Move backward")

        
        self.twist.linear.x = 0.0
        self.twist.angular.z = 0.1
        rate = rospy.Rate(10)  
        start_time = rospy.Time.now().to_sec()
        
        while not rospy.is_shutdown() and (rospy.Time.now().to_sec() - start_time) < 30:
            self.cmd_vel_pub.publish(self.twist)
            rate.sleep()
        
        self.twist.linear.x = 0.1
        self.twist.angular.z = 0.0
        # 发布5S
        rate = rospy.Rate(10)  # 10Hz
        start_time = rospy.Time.now().to_sec()
        
        while not rospy.is_shutdown() and (rospy.Time.now().to_sec() - start_time) < 10:
            self.cmd_vel_pub.publish(self.twist)
            rate.sleep()

        self.twist.linear.x = -0.0 
        self.twist.angular.z = 0.0
        self.cmd_vel_pub.publish(self.twist)
        pass

    def grad_boxes(self):
        # 发送一个抓取请求
        self.is_grad_boxes = True
        arm_action_name = "roban2_stand_1"
        service_name = 'roban2_arm_action'
        rospy.wait_for_service(service_name, timeout=10)
        try:
            response = self.grab_boxes(arm_action_name)
        except rospy.ServiceException as e:
            rospy.logerr(f"Service call failed: {e}")
            return
        arm_action_name = "roban2_move_boxes_7"
        rospy.wait_for_service(service_name, timeout=30)
        try:
            response = self.grab_boxes(arm_action_name)
        except rospy.ServiceException as e:
            rospy.logerr(f"${arm_action_name} :Service call failed: {e}")
            return
        self.is_grad_finish = True
        rospy.loginfo(f"结果: {response.arm_action_state}")
        self.is_grad_boxes = False

    def run(self):

        # self.keyboard_reader()
        self.keyboard_reader()
        # rospy.spin()
        # cv2.destroyAllWindows()

    def getKey(self):
        """
        获取一个按键字符（非阻塞）
        """
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(sys.stdin.fileno())
            i, o, e = select.select([sys.stdin], [], [], 0.1)  # 设置超时时间，实现非阻塞
            if i:
                key = sys.stdin.read(1)
            else:
                key = ''
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        return key

    def keyboard_reader(self):

        rate = rospy.Rate(20)  # 20Hz
        rospy.loginfo("Reading from keyboard...")
        rospy.loginfo("use space to enable/disable robot movement. Press Ctrl+C to quit.")

        while not rospy.is_shutdown():
            key = self.getKey()
            if key:
                self.key_pub.publish(key)


            joint_data = [-12,20]
            self.head_pub.publish(joint_data)

            self.joy_pub.publish(self.joy_msg)
            self.robot_moves_go()

            if (key == '\x03'):  # Ctrl-C
                break

            rate.sleep()


if __name__ == '__main__':
    try:
        node = MoveBoxes()
        node.run()
    except rospy.ROSInterruptException:
        cv2.destroyAllWindows()
        pass
