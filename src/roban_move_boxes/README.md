# 搬箱子案例
## 数据集准备   
1. 数据采集  
执行 `1.save_image_from_camera.py`  
修改 相机索引参数 `camera_index`  
设置 图像保存路径 `output_folder`
2. 数据标注  
使用 labelimg

3. 数据集生成  
执行 `2.generate_yolo_dataset.py`  
设置图片所在目录 `image_directory`  
设置标注文件所在目录 `label_directory`  
设置输出目录`output_directory`  
设置训练集比例 `split_ratio`

4. 数据自动标注  
`3.yolo_auto_annotation.py` 为 `YOLO` 自动标注工具
   - 基于 YOLO 的实时检测和自动标注功能
   - 从摄像头捕获视频流，进行实时检测并显示结果
   - 可通过按键保存检测结果为图像和标注文件，用于数据集构建
   - 生成 classes.txt 文件，包含模型的所有类别名称



## 模型训练


