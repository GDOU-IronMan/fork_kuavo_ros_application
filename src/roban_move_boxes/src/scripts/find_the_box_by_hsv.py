#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import rospy
import cv2
from geometry_msgs.msg import Twist
from sensor_msgs.msg import Image
from cv_bridge import CvBridge, CvBridgeError
import numpy as np
# from ultralytics import YOLO

class ImageProcessor:
    def __init__(self):
        rospy.init_node('image_processor', anonymous=True)

        # 创建一个 CvBridge 对象用于 ROS 图像与 OpenCV 图像之间的转换
        self.bridge = CvBridge()

        # 创建 Twist 消息对象
        self.twist = Twist()

        # 启动 OpenCV 窗口线程
        # cv2.startWindowThread()

        # 图像订阅者，订阅原始图像话题
        self.image_sub = rospy.Subscriber("/camera/color/image_raw", Image, self.image_callback)

        # 图像发布者，发布处理后的图像
        self.image_pub = rospy.Publisher("/camera/color/image_processed", Image, queue_size=10)

        # 创建 cmd_vel 话题发布者
        self.cmd_vel_pub = rospy.Publisher('/cmd_vel', Twist, queue_size=10)

        # self.model = YOLO("/home/robot/Projects/kuavo_ros_application/src/roban_move_boxes/model/best.pt")

        cv2.namedWindow('Controls')
        cv2.createTrackbar('H Min', 'Controls', 40, 179, lambda x: None)
        cv2.createTrackbar('H Max', 'Controls', 179, 179, lambda x: None)
        cv2.createTrackbar('S Min', 'Controls', 80, 255, lambda x: None)
        cv2.createTrackbar('S Max', 'Controls', 255, 255, lambda x: None)
        cv2.createTrackbar('V Min', 'Controls', 50, 255, lambda x: None)
        cv2.createTrackbar('V Max', 'Controls', 255, 255, lambda x: None)

    def image_callback(self, data):

        rate = rospy.Rate(30)
        try:
            # 将 ROS Image 转换为 OpenCV 格式
            cv_image = self.bridge.imgmsg_to_cv2(data, "bgr8")

            frame= cv_image

            # results = self.model(frame,conf=0.25)
            # for result in results:
            #     print(result.boxes)  # Boxes object for bounding box outputs

            # 对图像进行滤波
            frame = cv2.GaussianBlur(frame, (5, 5), 0)
            # 直方图均衡化
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2YUV)
            frame[:, :, 0] = cv2.equalizeHist(frame[:, :, 0])
            frame = cv2.cvtColor(frame, cv2.COLOR_YUV2BGR)

            # 转换为 HSV 颜色空间
            hsv_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

            # 获取滑动条当前值
            h_min = cv2.getTrackbarPos('H Min', 'Controls')
            h_max = cv2.getTrackbarPos('H Max', 'Controls')
            s_min = cv2.getTrackbarPos('S Min', 'Controls')
            s_max = cv2.getTrackbarPos('S Max', 'Controls')
            v_min = cv2.getTrackbarPos('V Min', 'Controls')
            v_max = cv2.getTrackbarPos('V Max', 'Controls')

            # 创建阈值掩膜
            lower = np.array([h_min, s_min, v_min])
            upper = np.array([h_max, s_max, v_max])
            mask = cv2.inRange(hsv_frame, lower, upper)

            # 形态学操作：开操作（去除噪声）
            kernel = np.ones((3, 3), np.uint8)
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

            # 选出面积最大的那一块
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if contours:
                max_contour = max(contours, key=cv2.contourArea)
                # 计算最大轮廓的面积
                max_area = cv2.contourArea(max_contour)
                # 打印最大轮廓的面积
                rospy.loginfo(f"面积大小: {max_area}，箱体占比：{max_area/(frame.shape[0]*frame.shape[1])*100:0.2f} %")
                mask = np.zeros_like(mask)
                mask[mask > 0] = 255
                cv2.drawContours(mask, [max_contour], -1, 255, -1)



            center_x = frame.shape[1] // 2
            center_y = frame.shape[0] // 2

            offset_x=0
            offset_y=0

            # 计算掩膜质点
            moments = cv2.moments(mask)
            if moments['m00'] != 0:
                cx = int(moments['m10'] / moments['m00'])
                cy = int(moments['m01'] / moments['m00'])
                cv2.circle(frame, (cx, cy), 5, (0, 255, 0), -1)  # 绘制质点

                # 计算质点和图像执行的偏移量
                offset_x = cx - center_x
                offset_y = cy - center_y
                # 绘制偏移量
                cv2.putText(frame, f'Offset X: {offset_x}', (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                cv2.putText(frame, f'Offset Y: {offset_y}', (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)


            # 控制机器人运动
            if offset_x > 50:
                rospy.loginfo("Turn right")
                self.twist.linear.x = 0.0
                self.twist.angular.z = -0.1
                self.cmd_vel_pub.publish(self.twist)

            elif offset_x < -50:
                rospy.loginfo("Turn left")
                self.twist.linear.x = 0.0
                self.twist.angular.z = 0.1
                self.cmd_vel_pub.publish(self.twist)

            else:
                if offset_y > 20:
                    rospy.loginfo("Move backward")
                    self.twist.linear.x = -0.4
                    self.twist.angular.z = 0.0
                    self.cmd_vel_pub.publish(self.twist)

                elif offset_y < -50:
                    rospy.loginfo("Move forward")
                    self.twist.linear.x = 0.4
                    self.twist.angular.z = 0.0
                    self.cmd_vel_pub.publish(self.twist)

                else:
                    # 停止机器人运动
                    rospy.loginfo("Stop")
                    self.twist.linear.x = 0.0
                    self.twist.angular.z = 0.0
                    self.cmd_vel_pub.publish(self.twist)

                    # 开始进行抓取动作
                    rospy.loginfo("Start grab")

            # 应用掩膜到原始图像
            result = cv2.bitwise_and(frame, frame, mask=mask)

            # 绘制图像中心坐标系
            cv2.line(frame, (center_x, 0), (center_x, frame.shape[0]), (0, 0, 255), 2)
            cv2.line(frame, (0, center_y), (frame.shape[1], center_y), (0, 0, 255), 2)

            # 显示原始图像、HSV 图像、掩膜和处理结果
            cv2.imshow('Original', frame)
            # cv2.imshow('HSV', hsv_frame)
            cv2.imshow('Mask', mask)
            # cv2.imshow('Result', result)

            cv2.waitKey(1)  # 等待 1ms 来刷新窗口

        except CvBridgeError as e:
            rospy.logerr(e)
            return

        try:
            # 将处理后的 OpenCV 图像转回 ROS Image 消息并发布
            ros_msg = self.bridge.cv2_to_imgmsg(frame, "bgr8")
            self.image_pub.publish(ros_msg)
        except CvBridgeError as e:
            rospy.logerr(e)

        rate.sleep()

    def run(self):
        rospy.spin()
        cv2.destroyAllWindows()

if __name__ == '__main__':
    try:
        node = ImageProcessor()
        node.run()
    except rospy.ROSInterruptException:
        cv2.destroyAllWindows()
        pass
