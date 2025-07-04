# 搬箱子案例

## 功能概述
该案例实现了机器人通过视觉识别箱子并执行抓取操作的功能。主要功能包括：
1. 使用 YOLO 模型实时检测图像中的箱子
2. 计算箱子与图像中心的偏移量
3. 根据偏移量控制机器人移动（前进/后退/转向）
4. 当机器人移动到合适位置时执行抓取动作
5. 支持键盘控制（空格键启停机器人运动）

## 1. 程序启动：  
```
source devel/setup.bash
roslaunch roban_move_boxes roban_move_boxes.launch
```

注意： 使用 ssh 登录机器人，无法显示图像窗口  
1. 需要配置主从机后，在 rviz 或者 rqt 中订阅图像话题  
2. 使用 VNC 连接机器人  


## 2. 环境安装
```
pip install labelimg
pip install ultralytics
```

## 3. 模型训练
### 1. 数据采集
  - 启动脚本：```roslaunch roban2_move_boxes get_boxes_image.launch ```
  - 使用方式：按下空格键可保存图像窗口中图像到 `~/Desktop/yolo/images` 目录


### 2. 数据标注
  - 在终端运行 
  ```pip install labelimg```
  - 安装成功后 ，终端运行 `labelimg`
  ![img_1.png](doc_resource/img_1.png)
  - labelimg 的使用
    1. 点击`打开目录`，选择上一步中图像保存的目录
    2. 点击`改变存放目录`，选择存放标注文件的目录
    3. 点击`YOLO`，将数据标注格式改为 `YOLO`
    4. 点击`创建区块`，在图像上对箱子进行框选打打上类别标签
    5. 标注后点击`保存`
    6. 点击`下一个图片`，切换到下一个图片
    7. 重启4-6步骤，直到所有图片都完成标注


- 数据集生成  
  终端执行 
  ```
  python3 generate_yolo_dataset.py 
    --img_dir ~/Desktop/yolo/images 
    --label_dir ~/Desktop/yolo/labels 
    --output_dir ~/Desktop/yolo/dataset 
    --split_ratio 0.8 
    --shuffle
    ```  
  设置图片所在目录 `image_directory`  
  设置标注文件所在目录 `label_directory`   
  设置输出目录`output_directory`  
  设置训练集比例 `split_ratio`  


### 3. 模型训练
  终端执行：
  ```commandline
  python3 yolo_train.py --model_path yolov8n.pt --dataset_path dataset.yaml --epochs 200
  ```
  `model_path`: 预训练模型文件的路径  
  `dataset_path`: yolo数据集的目录的路径  
  `epochs`:设置训练的轮数  

 
### 数据自动标注(可选)  
运行脚本
```
python3 yolo_auto_annotation.py --model_name best.pt --base_dir my_dataset --yolo_conf 0.6
```

1. 主要功能：  
使用`模型训练`中对部分数据训练后得到的新的模型，对新数据进行自动标注
   - 从摄像头捕获视频流，进行实时检测并显示结果
   - 可通过按键保存检测结果为图像和标注文件，用于数据集构建
   - 生成 classes.txt 文件，包含模型的所有类别名称

2. 参数说明：   
加载模型：--model_name best.pt 指定训练好的 YOLO 模型文件  
指定数据集：--base_dir my_dataset 设置包含待标注图片的目录路径  
设置置信度：--yolo_conf 0.6 只保留置信度 ≥ 0.6 的检测结果（过滤低质量预测） 

3. 使用方式：
   1. 脚本运行后，通过查看图像界面，检测结果符合预期，点击保存按键，对图像和标注信息进行保存。  
   2. 自动标注完成后，打开 `labelimg` 对数据集进行确认，查看是否存在漏标错标的数据，进行修正后保存。  
   3. 使用 `generate_yolo_dataset.py` 脚本生成 yolo 数据集。 
   4. 对生成的数据使用`yolo_train.py `进行训练。

  
## 案例流程：

### 话题：

1.`/camera/color/image_raw`:


### 服务：
`/roban2_arm_action`:

### 箱子的位置及面积大小：
使用 yolo 检测出箱子的位置，并计算出箱子的 x 坐标与图像中心 x 坐标的差值，以及 y 坐标与图像中心 y 坐标的差值。  
使用检测框的中文箱子的大小。


### 机器人移动策略
箱子中心的 x 坐标与图像中心的 x 差值 offset_x<-50：设置 twist.angular.z = 0.1，机器人身体右转。  
箱子中心的 x 坐标与图像中心的 x 差值 offset_x>50：设置 twist.angular.z = -0.1，机器人身体左转。  
在箱子中心的 x 坐标与图像中心的 x 差值 -50<offset_x<50 的情况下:  
    箱子中心的 y 坐标与图像中心的 y 差值 offset_y<-50：设置 twist.linear.x=0.4，机器人向前移动。  
    箱子中心的 y 坐标与图像中心的 y 差值 offset_y>10：设置 twist.linear.x=-0.4，机器人向后移动。  
    箱子中心的 y 坐标与图像中心的 y 差值 -50<offset_y<10：设置 twist.linear.x=0.0，twist.angular.z = 0.0 ，机器人停止移动，改为站立状态。


## 节点说明
### 发布的话题
- `/joy` (Joy): 手柄控制消息
- `/cmd_vel` (Twist): 机器人速度控制
- `/camera/color/image_processed` (Image): 处理后的图像
- `/key_pressed` (String): 按键消息

### 订阅的话题
- `/camera/color/image_raw` (Image): 原始相机图像
- `/key_pressed` (String): 按键消息

### 调用的服务
- `/roban2_arm_action` (Roban2ArmAction): 执行机械臂动作

## 使用流程
1. **启动节点**：
   `rosrun roban2_move_boxes move_boxes_demo.py`
2. **键盘控制**：
   - 按**空格键**：启停机器人运动
     - 第一次按空格：进入运动模式（机器人开始移动）
     - 第二次按空格：退出运动模式（机器人停止）

3. **自动抓取逻辑**：
   - 机器人会自动检测图像中的箱子
   - 当检测到箱子时：
     - 如果水平偏移 > 100像素：转向调整
     - 如果垂直偏移 > 50像素：前后移动调整
     - 当箱子居中（偏移<50像素）且面积比例 > 30% 时，执行抓取动作

## 重要参数
- `conf=0.90`: YOLO检测置信度阈值
- `classes=[0]`: 只检测类别0（箱子）
- 运动控制参数：
  - 转向速度：±0.2 rad/s
  - 前进/后退速度：±0.4 m/s
  - 接近速度：0.1 m/s（当面积比例>15%但<30%时）

## 文件结构
- 模型路径：roban2_move_boxes/model/best.pt
- 主脚本：roban2_move_boxes/src/scripts/move_boxes_demo.py

## 注意事项
1. 确保相机话题`/camera/color/image_raw`已发布
2. 确保机械臂服务`/roban2_arm_action`可用
3. 首次运行时需要下载YOLO模型
4. 抓取动作名称：
   - `roban2_stand`: 站立准备
   - `roban2_move_boxes_2`: 抓取箱子动作

## 运行示例
`rosrun roban2_move_boxes move_boxes_demo.py`
按空格键开始任务，机器人将自动寻找并抓取箱子。

## 
```commandline
catkin build roban2_move_boxes kuavo_msgs

```