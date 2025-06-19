#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import math
import os
import rospkg
import rospy
import cv2
from geometry_msgs.msg import Twist
from sensor_msgs.msg import Image
from cv_bridge import CvBridge, CvBridgeError
import numpy as np
from ultralytics import YOLO

class MoveBoxes:
    def __init__(self):
        rospy.init_node('move_boxes', anonymous=True)

        # 创建一个 CvBridge 对象用于 ROS 图像与 OpenCV 图像之间的转换
        self.bridge = CvBridge()

        # 图像订阅者，订阅原始图像话题
        self.image_sub = rospy.Subscriber("/camera/color/image_raw", Image, self.image_callback)

        # # 图像发布者，发布处理后的图像
        # self.image_pub = rospy.Publisher("/camera/color/image_processed", Image, queue_size=10)

        # 获取当前 ros 包的路径
        self.package_path = rospkg.RosPack().get_path('roban_move_boxes')
        model_path = os.path.join(self.package_path, 'model/best.pt')
        self.model = YOLO(model_path)

    def image_callback(self, data):

        rate = rospy.Rate(30)
        try:
            # 将 ROS Image 转换为 OpenCV 格式
            cv_image = self.bridge.imgmsg_to_cv2(data, "bgr8")
            frame = cv_image

            # 运行模型
            results = self.model(frame, conf=0.90, classes=[0], verbose=False)

            # 创建一个空列表，用于存储多个盒子的位置和大小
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
                offset_x, offset_y = box[0] + (box[2] - box[0]) / 2 - frame.shape[1] / 2, box[1] + (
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

            center_x = frame.shape[1] // 2
            center_y = frame.shape[0] // 2

            # 绘制图像中心坐标系
            cv2.line(frame, (center_x, 0), (center_x, frame.shape[0]), (0, 0, 255), 2)
            cv2.line(frame, (0, center_y), (frame.shape[1], center_y), (0, 0, 255), 2)

            # # 显示原始图像处理结果
            # cv2.imshow('result', frame)
            # cv2.waitKey(1)  # 等待 1ms 来刷新窗口

        except CvBridgeError as e:
            rospy.logerr(e)
            return

        try:
            # # 将处理后的 OpenCV 图像转回 ROS Image 消息并发布
            # ros_msg = self.bridge.cv2_to_imgmsg(frame, "bgr8")
            # self.image_pub.publish(ros_msg)
            pass
        except CvBridgeError as e:
            rospy.logerr(e)

        rate.sleep()

    def run(self):
        rospy.spin()
        # cv2.destroyAllWindows()



if __name__ == '__main__':
    try:
        node = MoveBoxes()
        node.run()
    except rospy.ROSInterruptException:
        cv2.destroyAllWindows()
        pass
