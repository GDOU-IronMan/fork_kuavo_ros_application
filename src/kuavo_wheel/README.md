# Kuavo Wheel Bridge

这个包提供了kuavo系统和轮式小车系统之间的ROS话题桥接功能。

## 话题映射

### Kuavo系统 → Wheel系统
- `/cmd_vel` (Twist) → `/base_cmd_vel` (Twist)

### Wheel系统 → Kuavo系统  
- `/odom` (Odometry) → `/odom` (Odometry)

## 使用方法

### 基本使用（使用默认参数）
```bash
cd <kuavo-ros-application>
python3 src/kuavo_wheel/scripts/vehicle_bridge.py
```

### 使用自定义参数
```bash
cd <kuavo-ros-application>
python3 src/kuavo_wheel/scripts/vehicle_bridge.py \
    --kuavo-master http://192.168.26.1:11311 \
    --wheel-master http://169.254.128.2:11311 \
    --kuavo-slave-ip 192.168.26.12 \
    --wheel-slave-ip 169.254.128.109
```

### 查看帮助信息
```bash
python3 src/kuavo_wheel/scripts/vehicle_bridge.py --help
```

## 参数说明

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--kuavo-master` | `http://192.168.26.1:11311` | Kuavo系统的ROS Master URI |
| `--wheel-master` | `http://169.254.128.2:11311` | Wheel系统的ROS Master URI |
| `--kuavo-slave-ip` | `192.168.26.12` | Kuavo从机的IP地址 |
| `--wheel-slave-ip` | `169.254.128.109` | Wheel从机的IP地址 |
