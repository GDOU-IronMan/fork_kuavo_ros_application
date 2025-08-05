#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import rospy
import threading
import os
import time
import sys
from geometry_msgs.msg import Twist

class WheelArmNode:
    def __init__(self):
        # 获取参数
        self.source_master = 'http://192.168.26.1:11311'
        self.target_master = 'http://169.254.128.2:11311'
        
        rospy.loginfo(f"Source master: {self.source_master}")
        rospy.loginfo(f"Target master: {self.target_master}")
        
        # 创建转发队列
        self.cmd_vel_queue = []
        self.queue_lock = threading.Lock()
        
        # 启动目标master连接
        self.setup_target_master()
        
        # 启动源master连接
        self.setup_source_master()
        
    def setup_target_master(self):
        """设置目标master的发布者"""
        try:
            # 启动目标master线程
            self.target_thread = threading.Thread(target=self.target_master_thread)
            self.target_thread.daemon = True
            self.target_thread.start()
            
            rospy.loginfo("Target master thread started")
            time.sleep(1)  # 等待线程启动
            
        except Exception as e:
            rospy.logerr(f"Failed to create target master thread: {e}")
            
    def setup_source_master(self):
        """设置源master的订阅者"""
        try:
            # 启动源master线程
            self.source_thread = threading.Thread(target=self.source_master_thread)
            self.source_thread.daemon = True
            self.source_thread.start()
            
            rospy.loginfo("Source master thread started")
            time.sleep(1)  # 等待线程启动
            
        except Exception as e:
            rospy.logerr(f"Failed to create source master thread: {e}")
            
    def cmd_vel_callback(self, msg):
        """处理从源master接收到的cmd_vel消息"""
        with self.queue_lock:
            self.cmd_vel_queue.append(msg)
            rospy.loginfo(f"Received cmd_vel: linear.x={msg.linear.x}, angular.z={msg.angular.z}")
                
    def target_master_thread(self):
        """目标master线程：发布到/base_cmd_vel"""
        try:
            # 设置环境变量指向目标master
            original_env = os.environ.copy()
            os.environ['ROS_MASTER_URI'] = self.target_master
            
            # 重新初始化ROS节点
            rospy.init_node('target_publisher', anonymous=True, argv=sys.argv)
            
            # 创建发布者
            pub = rospy.Publisher('/base_cmd_vel', Twist, queue_size=10)
            
            # 等待发布者就绪
            rospy.sleep(1)
            
            rospy.loginfo(f"Target publisher started on {self.target_master}")
            
            # 定期检查队列并发布消息
            rate = rospy.Rate(50)  # 50Hz
            while not rospy.is_shutdown():
                with self.queue_lock:
                    if self.cmd_vel_queue:
                        msg = self.cmd_vel_queue.pop(0)
                        pub.publish(msg)
                        rospy.loginfo(f"Published to /base_cmd_vel: linear.x={msg.linear.x}, angular.z={msg.angular.z}")
                
                rate.sleep()
            
        except Exception as e:
            rospy.logerr(f"Target master thread error: {e}")
        finally:
            # 恢复原始环境变量
            os.environ.clear()
            os.environ.update(original_env)
                
    def source_master_thread(self):
        """源master线程：订阅/cmd_vel"""
        try:
            # 设置环境变量指向源master
            original_env = os.environ.copy()
            os.environ['ROS_MASTER_URI'] = self.source_master
            
            # 重新初始化ROS节点
            rospy.init_node('source_subscriber', anonymous=True, argv=sys.argv)
            
            # 创建订阅者
            rospy.Subscriber('/cmd_vel', Twist, self.cmd_vel_callback)
            
            rospy.loginfo(f"Source subscriber started on {self.source_master}")
            rospy.spin()
            
        except Exception as e:
            rospy.logerr(f"Source master thread error: {e}")
        finally:
            # 恢复原始环境变量
            os.environ.clear()
            os.environ.update(original_env)
            
    def run(self):
        """运行节点"""
        rospy.loginfo("Wheel arm node started")
        rospy.loginfo("Waiting for cmd_vel messages...")
        
        try:
            rospy.spin()
        except KeyboardInterrupt:
            rospy.loginfo("Wheel arm node stopped")

if __name__ == '__main__':
    try:
        # 初始化主节点
        rospy.init_node('wheel_arm_node', anonymous=True)
        node = WheelArmNode()
        node.run()
    except rospy.ROSInterruptException:
        pass