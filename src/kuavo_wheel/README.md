# Kuavo Wheel Bridge

这个包提供了kuavo系统和轮式小车系统之间的ROS话题桥接功能。

## 话题映射

### Kuavo系统 → Wheel系统
- `/cmd_vel` (Twist) → `/base_cmd_vel` (Twist)

### Wheel系统 → Kuavo系统  
- `/odom` (Odometry) → `/odom` (Odometry)

## 使用方法

# 使用自定义参数
```bash

cd <kuavo-ros-application>

python3 src/kuavo_wheel/scripts/vehicle_bridge.py 

```