# 搬箱子案例

## 环境安装
`pip install ultralytics`

## 数据集准备   
1. 数据采集  
修改 相机索引参数 `camera_index`  
设置 图像保存路径 `output_folder`  
启动：`python 1.save_image_from_camera.py --capture_index 4 --output_folder ~/Desktop/yolo/yolo_images/`
使用方式：按下空格键可保存图像窗口中图像到指定目录

2. 数据标注  
使用 labelimg  
安装 `pip install labelimg`  
启动 `labelimg`  

![img_1.png](doc_resource/img_1.png)

3. 数据集生成  
设置图片所在目录 `image_directory`，  
设置标注文件所在目录 `label_directory`  
设置输出目录`output_directory`
设置训练集比例 `split_ratio`
执行 `2.generate_yolo_dataset.py`  

`python3 2.generate_yolo_dataset.py 
  --img_dir ~/Desktop/yolo/images 
  --label_dir ~/Desktop/yolo/labels 
  --output_dir ~/Desktop/yolo/dataset 
  --split_ratio 0.8 
  --shuffle`
  



## 数据自动标注  
使用对部分数据训练后得到的模型，对新数据进行自动标注  
`3.yolo_auto_annotation.py` 为 `YOLO` 自动标注工具
   - 基于 YOLO 的实时检测和自动标注功能
   - 从摄像头捕获视频流，进行实时检测并显示结果
   - 可通过按键保存检测结果为图像和标注文件，用于数据集构建
   - 生成 classes.txt 文件，包含模型的所有类别名称

5. 自动标注完成后，打开 labelimg 对数据集进行确认，查看是否存在漏标错标的数据，进行修正后保存
6. 使用 2.generate_yolo_dataset.py 脚本生成yolo数据集  
`python 3.yolo_auto_annotation.py --model_name yolov8n.pt --base_dir my_dataset --camera_index 4`




## 模型训练
设置预训练模型文件的路径：
设置数据集的目录的路径：
设置训练的轮数：

`python 4.yolo_train.py --model_path yolov8n.pt --dataset_path dataset.yaml --epochs 50`

## 案例流程：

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