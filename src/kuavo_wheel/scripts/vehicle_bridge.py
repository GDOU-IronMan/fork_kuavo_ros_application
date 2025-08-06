#!/usr/bin/env python3
import os
import time
import multiprocessing
import rospy
from std_msgs.msg import String
from nav_msgs.msg import Odometry
import signal
import sys
from geometry_msgs.msg import Twist

def kuavo_process(cmd_vel_queue, odom_queue, master_uri):
    """kuavo进程 - 订阅cmd_vel，发布odom，连接到 ROS Master A"""
    try:
        # 彻底清理和重新设置环境变量
        os.environ.clear()
        # 重新设置必要的环境变量
        os.environ['ROS_MASTER_URI'] = master_uri
        os.environ['ROS_ROOT'] = '/opt/ros/noetic/share/ros'
        os.environ['ROS_IP'] = rospy.get_param('~kuavo_slave_ip', '192.168.26.12')
        os.environ['ROS_PACKAGE_PATH'] = '/opt/ros/noetic/share'
        os.environ['ROS_ETC_DIR'] = '/opt/ros/noetic/etc/ros'
        os.environ['ROS_DISTRO'] = 'noetic'
        
        print(f"[Kuavo Process] Connecting to ROS Master: {master_uri}")
        print(f"[Kuavo Process] Current ROS_MASTER_URI: {os.environ.get('ROS_MASTER_URI')}")
        print(f"[Kuavo Process] Using ROS_IP: {os.environ.get('ROS_IP')}")
        
        rospy.init_node('kuavo_bridge_node', anonymous=True)
        print(f"[Kuavo Process] Node initialized: {rospy.get_name()}")
        
        # 验证连接到的 ROS Master
        try:
            master_uri_actual = rospy.get_master().getUri()
            print(f"[Kuavo Process] Actually connected to: {master_uri_actual}")
        except Exception as e:
            print(f"[Kuavo Process] Error getting master URI: {e}")
        
        # 创建odom发布者
        odom_pub = rospy.Publisher('/odom', Odometry, queue_size=10)
        print("[Kuavo Process] Publisher created for /odom")
        
        def cmd_vel_callback(msg):
            # 将Twist消息转换为字符串并放入队列
            cmd_vel_str = f"{msg.linear.x},{msg.linear.y},{msg.linear.z},{msg.angular.x},{msg.angular.y},{msg.angular.z}"
            cmd_vel_queue.put(cmd_vel_str)
            # print(f"[Kuavo Process] Received cmd_vel: linear=({msg.linear.x:.2f}, {msg.linear.y:.2f}, {msg.linear.z:.2f}), angular=({msg.angular.x:.2f}, {msg.angular.y:.2f}, {msg.angular.z:.2f})")
        
        rospy.Subscriber('/cmd_vel', Twist, cmd_vel_callback)
        print("[Kuavo Process] Subscribed to /cmd_vel")
        
        # 发布odom消息
        rate = rospy.Rate(10)
        while not rospy.is_shutdown():
            try:
                # 从队列获取odom消息并发布
                if not odom_queue.empty():
                    odom_msg = odom_queue.get(timeout=1)
                    odom_pub.publish(odom_msg)
                    # print(f"[Kuavo Process] Sent odom to /odom")
            except Exception as e:
                # 队列为空或其他错误，继续循环
                pass
            rate.sleep()
        
    except Exception as e:
        print(f"[Kuavo Process] Error: {e}")

def wheel_process(cmd_vel_queue, odom_queue, master_uri):
    """wheel进程 - 订阅odom，发布cmd_vel，连接到 ROS Master B"""
    try:
        # 彻底清理和重新设置环境变量
        os.environ.clear()
        # 重新设置必要的环境变量
        os.environ['ROS_MASTER_URI'] = master_uri
        os.environ['ROS_ROOT'] = '/opt/ros/noetic/share/ros'
        os.environ['ROS_IP'] = rospy.get_param('~wheel_slave_ip', '169.254.128.109')
        os.environ['ROS_PACKAGE_PATH'] = '/opt/ros/noetic/share'
        os.environ['ROS_ETC_DIR'] = '/opt/ros/noetic/etc/ros'
        os.environ['ROS_DISTRO'] = 'noetic'
        
        print(f"[Wheel Process] Connecting to ROS Master: {master_uri}")
        print(f"[Wheel Process] Current ROS_MASTER_URI: {os.environ.get('ROS_MASTER_URI')}")
        print(f"[Wheel Process] Using ROS_IP: {os.environ.get('ROS_IP')}")
        
        rospy.init_node('wheel_bridge_node', anonymous=True)
        print(f"[Wheel Process] Node initialized: {rospy.get_name()}")
        
        # 验证连接到的 ROS Master
        try:
            master_uri_actual = rospy.get_master().getUri()
            print(f"[Wheel Process] Actually connected to: {master_uri_actual}")
        except Exception as e:
            print(f"[Wheel Process] Error getting master URI: {e}")
        
        # 创建cmd_vel发布者
        cmd_vel_pub = rospy.Publisher('/base_cmd_vel', String, queue_size=10)
        print("[Wheel Process] Publisher created for /base_cmd_vel")
        
        def odom_callback(msg):
            # 将Odometry消息放入队列
            odom_queue.put(msg)
            # print(f"[Wheel Process] Received odom: position=({msg.pose.pose.position.x:.2f}, {msg.pose.pose.position.y:.2f}, {msg.pose.pose.position.z:.2f})")
        
        rospy.Subscriber('/odom', Odometry, odom_callback)
        print("[Wheel Process] Subscribed to /odom")
        
        # 发布cmd_vel消息
        rate = rospy.Rate(10)
        while not rospy.is_shutdown():
            try:
                # 从队列获取cmd_vel消息并发布
                if not cmd_vel_queue.empty():
                    data = cmd_vel_queue.get(timeout=1)
                    msg = String(data=data)
                    cmd_vel_pub.publish(msg)
                    # print(f"[Wheel Process] Sent cmd_vel to /base_cmd_vel")
            except Exception as e:
                # 队列为空或其他错误，继续循环
                pass
            rate.sleep()
            
    except Exception as e:
        print(f"[Wheel Process] Error: {e}")

def main():
    # 初始化ROS节点以读取参数
    rospy.init_node('vehicle_bridge_main', anonymous=True)
    
    # 从参数服务器读取配置
    kuavo_master = rospy.get_param('~kuavo_master', 'http://192.168.26.1:11311')
    wheel_master = rospy.get_param('~wheel_master', 'http://10.10.20.53:11311')
    kuavo_slave_ip = rospy.get_param('~kuavo_slave_ip', '192.168.26.12')
    wheel_slave_ip = rospy.get_param('~wheel_slave_ip', '169.254.128.109')

    print(f"Starting ROS Bridge...")
    print(f"  Kuavo Master: {kuavo_master}")
    print(f"  Wheel Master: {wheel_master}")
    print(f"  Kuavo Slave IP: {kuavo_slave_ip}")
    print(f"  Wheel Slave IP: {wheel_slave_ip}")
    print("")

    # 进程通信队列
    cmd_vel_queue = multiprocessing.Queue()
    odom_queue = multiprocessing.Queue()    

    # 创建两个进程
    # Kuavo进程: 订阅cmd_vel，发布odom
    kuavo_proc = multiprocessing.Process(target=kuavo_process, args=(cmd_vel_queue, odom_queue, kuavo_master))
    
    # Wheel进程: 订阅odom，发布cmd_vel
    wheel_proc = multiprocessing.Process(target=wheel_process, args=(cmd_vel_queue, odom_queue, wheel_master))

    try:
        # 启动两个进程
        kuavo_proc.start()
        print("[Main] Kuavo process started")
        time.sleep(2)  # 等kuavo进程先启动
        
        wheel_proc.start()
        print("[Main] Wheel process started")

        print("[Main] Bridge started. Press Ctrl+C to stop.")

        # 等待两个进程
        kuavo_proc.join()
        wheel_proc.join()

    except KeyboardInterrupt:
        print("\n[Main] Interrupted by user")
        kuavo_proc.terminate()
        wheel_proc.terminate()
        
        kuavo_proc.join()
        wheel_proc.join()

if __name__ == '__main__':
    main() 