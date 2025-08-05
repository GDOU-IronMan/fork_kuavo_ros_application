cmake_minimum_required(VERSION 2.8.3)
project(wheel_arm)

find_package(catkin REQUIRED COMPONENTS
  rospy
  geometry_msgs
  std_msgs
)

catkin_python_setup()

catkin_package(
  CATKIN_DEPENDS rospy geometry_msgs std_msgs
)

include_directories(
  ${catkin_INCLUDE_DIRS}
)

# 安装脚本
install(PROGRAMS
  scripts/wheel_arm_node.py
  DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION}
)

# 安装启动文件
install(DIRECTORY
  launch/
  DESTINATION ${CATKIN_PACKAGE_SHARE_DESTINATION}
)