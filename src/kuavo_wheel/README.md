# Kuavo Wheel Bridge

这个包提供了kuavo系统和轮式小车系统之间的ROS话题桥接功能。

## 功能

- **双向通信**: 支持cmd_vel和odom话题的双向传输
- **参数化配置**: 通过launch文件参数灵活配置网络地址
- **多进程架构**: 使用两个独立进程确保稳定连接

## 话题映射

### Kuavo系统 → Wheel系统
- `/cmd_vel` (Twist) → `/base_cmd_vel` (String)

### Wheel系统 → Kuavo系统  
- `/odom` (Odometry) → `/odom` (Odometry)

## 使用方法

### 1. 编译包
```bash
cd ~/kuavo_ros_application
catkin_make
source devel/setup.bash
```

### 2. 启动桥接
```bash
# 使用默认参数
roslaunch kuavo_wheel vehicle_bridge.launch

# 使用自定义参数
roslaunch kuavo_wheel vehicle_bridge.launch \
  kuavo_master:=http://192.168.26.1:11311 \
  wheel_master:=http://10.10.20.53:11311 \
  kuavo_slave_ip:=192.168.26.12 \
  wheel_slave_ip:=169.254.128.109
```

### 3. 参数说明

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `kuavo_master` | `http://192.168.26.1:11311` | Kuavo系统的ROS Master地址 |
| `wheel_master` | `http://10.10.20.53:11311` | Wheel系统的ROS Master地址 |
| `kuavo_slave_ip` | `192.168.26.12` | Kuavo系统的从机IP地址 |
| `wheel_slave_ip` | `169.254.128.109` | Wheel系统的从机IP地址 |

## 网络配置

确保两个系统之间的网络连接正常：

1. **Kuavo系统**: 192.168.26.x 网段
2. **Wheel系统**: 10.10.20.x 或 169.254.x.x 网段

## 故障排除

### 连接问题
- 检查网络连通性: `ping <target_ip>`
- 检查ROS Master: `rostopic list -r`
- 检查防火墙设置

### 话题问题  
- 检查话题是否存在: `rostopic list`
- 检查话题数据: `rostopic echo /topic_name`
- 检查话题频率: `rostopic hz /topic_name`

## 日志

脚本会输出详细的连接和传输日志，包括：
- 连接状态
- 话题订阅/发布状态
- 数据传输统计
- 错误信息

按 `Ctrl+C` 可以安全停止桥接程序。 