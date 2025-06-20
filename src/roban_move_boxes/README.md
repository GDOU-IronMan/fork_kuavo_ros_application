## yolo 标注:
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


