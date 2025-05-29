#!/bin/bash

source /opt/ros/noetic/setup.bash

catkin build kuavo_msgs ocs2_msgs
source $KUAVO_ROS_APPLICATION_WS_PATH/devel/setup.bash
roslaunch rosbridge_server rosbridge_websocket.launch