# Kuavo SLAM 工作空间

这是一个基于ROS1的SLAM（同时定位与地图构建）和导航系统

## 系统架构

该系统集成了以下主要组件：

- **Livox ros driver2** - Livox-MID360 激光雷达 ROS 驱动
- **FAST-LIO** - 激光雷达惯性里程计算法以及 3D 点云地图构建
- **Octomap Server** - 2D占用栅格地图构建
- **Move Base** - ROS导航框架
- **Map Manager** - 地图和任务点管理服务
- **Foxglove Bridge** - 可视化桥接工具

## 快速开始

### 0. 前期准备

配置好上位机的静态 ip 以及雷达的 ip ，参考文档[雷达配置](LivoxViewer2/readme.md)

### 1. 构建地图

使用以下命令启动地图构建：

```bash
roslaunch kuavo_mapping build_map.launch
```

#### 主要参数说明：

- `pointcloud_min_z` / `pointcloud_max_z`: 点云Z轴过滤范围（默认：-0.5 到 0.5）
- `occupancy_min_z` / `occupancy_max_z`: 占用栅格Z轴范围（默认：-0.5 到 0.5）
- `sensor_model/min_range` / `sensor_model/max_range`: 传感器有效范围（默认：0.5 到 10.0米
- `crop_box`: 是否启用点云裁剪（默认：true）
- `foxglove`: 是否启动Foxglove可视化（默认：false）

#### 启动的节点：

1. **clear_pcd.sh** - 清理之前的PCD文件
2. **livox_ros_driver2** - MID360激光雷达驱动
3. **pointcloud_to_laserscan** - 点云转激光扫描数据
4. **fast_lio** - **激光雷达惯性里程计**
5. **octomap_server** - 2D地图构建服务器

#### 点云过滤配置

系统支持点云裁剪过滤，配置文件位于 `kuavo_mapping/config/mid360_filter.yaml`：

```yaml
crop_box:
  enable: true              # 启用点云裁剪过滤
  
  # 定义边界框（世界坐标系，单位：米）
  min_x: 0.0                # X轴最小值
  max_x: 10.0               # X轴最大值
  min_y: -5.0               # Y轴最小值
  max_y: 5.0                # Y轴最大值
  min_z: -0.5               # Z轴最小值（地面高度）
  max_z: 1.0                # Z轴最大值（高度限制）
```


#### 建图注意事项

**环境要求**：
- **人员位置**：建图时用户应站在机器人身后，避免遮挡激光雷达视野
- **动态物体**：确保环境中没有动态物体（如人、车、动物等）
- **静态环境**：建图期间环境应保持相对静止

**影响说明**：
- **3D地图噪点**：动态物体会在3D点云地图中产生噪点，影响全局定位精度
- **2D地图异常**：动态物体会在2D栅格地图中产生不应该出现的占用栅格，影响路径规划
- **定位精度**：环境中的动态干扰会降低SLAM算法的定位精度

**建议**：
- 选择人流量较少的时间进行建图
- 建图前清理环境中的临时障碍物
- 建图过程中保持环境稳定
- 如果必须有人在场，确保人员远离激光雷达扫描范围

### 2. 保存地图

地图构建完成后，运行保存脚本：

```bash
rosrun kuavo_mapping save_map.sh
```

该脚本会：

- 保存2D栅格地图到 `~/maps/` 目录
- 复制并处理PCD文件到 `~/pcd/` 目录
- 使用时间戳命名文件

**重要提示**：

- 运行保存脚本后，脚本会等待PCD文件生成
- 在脚本等待期间，请按 `Ctrl+C` 停止 `build_map.launch` 进程
- 如果30秒内PCD文件未生成，脚本会提示错误

### 3. 启用导航系统

#### 启动导航系统

```bash
roslaunch kuavo_navigation kuavo_navigation.launch map:=map_YYYY-MM-DD_HH-MM-SS
```

#### 主要参数说明：

- `base_local_planner`: 局部路径规划器（dwa_local_planner 或 mpc_local_planner）
- `map`: 地图文件路径
- `foxglove`: 是否启动Foxglove可视化（默认：true）
- `sim`: 是否为仿真模式（默认：true）
- `crop_box`: 是否启用点云裁剪（默认：true）

#### 启动的节点：

1. **move_base** - 导航核心节点
2. **global_localization** - 全局定位节点
3. **lio_base_link_tf_pub** - 坐标系发布
4. **load_map** - 地图加载
5. **map_manager** - 地图和任务点管理服务

#### 全局定位

导航系统启动后，需要进行全局定位以确定机器人在地图中的位置：

**方法1：使用RViz进行定位**

1. 启动RViz：`rviz`
2. 添加Map、PointCloud2和PoseWithCovarianceStamped显示
3. 点击 **2D Pose Estimate** 按钮，在地图上设置机器人初始位置和朝向

**方法2：使用Foxglove进行定位**

1. 在Foxglove Studio中连接ROS1 Bridge
2. 添加地图和点云显示
3. 使用位姿估计工具设置初始位置

**方法3：基于任务点的定位**
使用 `/initialpose_with_taskpoint` 话题，通过任务点名称进行定位：
- 系统会根据任务点名称查找对应的任务点位置
- 自动将任务点位置转发到 `/initialpose` 话题进行全局定位
- 适用于已知任务点位置的快速定位

```bash
# 通过任务点名称进行定位（只需要传任务点名称）
rostopic pub /initialpose_with_taskpoint std_msgs/String "data: 'home_position'"
```

#### 导航控制方法

1. **使用RViz发送导航目标**：
   - 在RViz中点击 **2D Nav Goal** 按钮
   - 在地图上点击目标位置并拖拽设置朝向

2. **使用Foxglove发送导航目标**：
   - 在Foxglove Studio中使用导航目标工具
   - 设置目标位置和朝向

3. **使用服务调用导航到任务点**：
   ```bash
   rosservice call /navigate_to_task_point "task_name: 'home_position'"
   ```


#### Map Manager 服务接口

导航系统集成了Map Manager，提供以下服务接口：

**1. 地图管理服务**

- **load_map** (`kuavo_mapping/LoadMap`)
  - 输入：`string map_name` - 地图名称
  - 输出：`bool success` - 加载成功状态，`string message` - 状态信息

- **get_current_map** (`kuavo_mapping/GetCurrentMap`)
  - 输入：空
  - 输出：`string current_map` - 当前加载的地图名称

- **get_all_maps** (`kuavo_mapping/GetAllMaps`)
  - 输入：空
  - 输出：`string[] maps` - 所有可用地图名称列表

**2. 任务点管理服务**

- **task_point** (`kuavo_mapping/TaskPointOperation`)
  - 操作类型常量：
    - `ADD=0` - 添加任务点
    - `UPDATE=1` - 更新任务点
    - `DELETE=2` - 删除任务点
    - `GET=3` - 获取所有任务点
  - 输入：
    - `int8 operation` - 操作类型
    - `kuavo_mapping/TaskPoint task_point` - 任务点位姿信息
    - `string name` - 任务点名称
    - `bool use_robot_current_pose` - 是否使用机器人当前位置
  - 输出：
    - `bool success` - 操作成功状态
    - `string message` - 状态信息
    - `kuavo_mapping/TaskPoint[] task_points` - 任务点列表（GET操作时返回）

- **navigate_to_task_point** (`kuavo_mapping/NavigateToTaskPoint`)
  - 输入：`string task_name` - 任务点名称
  - 输出：`bool success` - 导航启动状态，`string message` - 状态信息

**3. 话题订阅服务**
- **/initialpose_with_taskpoint** (`std_msgs/String`)
  - 功能：基于任务点的全局定位
  - 接收任务点名称字符串
  - 根据任务点名称查找对应的任务点位置
  - 自动将任务点位置转发到 `/initialpose` 话题进行全局定位
  - 适用于快速定位到已知任务点位置

任务点会发布 `/task_points_markers` 话题，便于可视化。

## 配置说明

### 传感器配置

系统针对Livox MID360激光雷达进行了优化配置：

- 点云过滤参数在 `kuavo_mapping/config/mid360_filter.yaml`
- 导航参数在 `kuavo_navigation/config/` 目录下

### 坐标系说明

- **仿真模式**: 使用 `base_link` 作为机器人基座坐标系
- **实机模式**: 使用 `lio_base_link` 作为机器人基座坐标系

## 文件结构

```
kuavo_slam_ws/
├── src/
│   ├── kuavo_mapping/
│   │   ├── launch/
│   │   │   ├── build_map.launch      # 地图构建启动文件
│   │   │   └── load_map.launch       # 地图加载启动文件
│   │   ├── scripts/
│   │   │   ├── save_map.sh           # 地图保存脚本
│   │   │   └── map_manager.py        # 地图管理器
│   │   └── config/
│   │       └── mid360_filter.yaml    # 传感器过滤配置
│   └── kuavo_navigation/
│       ├── launch/
│       │   └── kuavo_navigation.launch  # 导航启动文件
│       └── config/                   # 导航配置文件
└── README.md
```

## 注意事项

1. **地图保存**: 确保地图构建完成后再运行保存脚本，否则PCD文件可能不存在
2. **坐标系**: 仿真和实机模式使用不同的坐标系，请根据实际情况选择
3. **参数调优**: 根据实际环境调整点云过滤和传感器范围参数
4. **可视化**: 建议启用Foxglove进行实时可视化监控
5. **全局定位**: 导航前必须进行全局定位，确保机器人位置准确
6. **任务点管理**: 使用Map Manager服务可以方便地管理常用位置点

## 故障排除

### 常见问题

1. **PCD文件不存在**: 检查地图构建是否完成，等待足够时间让FAST-LIO生成点云数据
2. **导航失败**: 检查地图文件路径是否正确，确保坐标系配置正确
3. **传感器数据异常**: 检查激光雷达连接和驱动配置
4. **定位失败**: 确保全局定位已完成，检查TF变换是否正确
5. **任务点操作失败**: 检查Map Manager是否正常运行，数据库权限是否正确
