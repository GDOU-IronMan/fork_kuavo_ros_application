import cv2
from ultralytics import YOLO
from pathlib import Path
import datetime
import argparse


def run_yolo_auto_annotation(model_name="yolov8n.pt", base_dir="yolo", camera_index=0):
    """
    运行YOLOv8自动标注程序

    参数:
    model_name (str): YOLO模型文件名，默认为'yolov8n.pt'
    base_dir (str): 基础目录路径，默认为'yolo'
    camera_index (int): 摄像头索引，默认为0
    """
    # 创建保存目录
    images_dir = f"{base_dir}/images"
    labels_dir = f"{base_dir}/labels"
    Path(images_dir).mkdir(parents=True, exist_ok=True)
    Path(labels_dir).mkdir(parents=True, exist_ok=True)

    # 加载YOLOv8模型
    model = YOLO(model_name)

    # 获取类别名称列表
    class_names = model.names

    # 生成classes.txt文件
    classes_file = f"{base_dir}/labels/classes.txt"
    with open(classes_file, 'w') as f:
        for class_id, class_name in class_names.items():
            f.write(f"{class_name}\n")
    print(f"已生成类别文件: {classes_file} ({len(class_names)}个类别)")

    # 打开摄像头
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        print(f"错误: 无法打开摄像头索引 {camera_index}")
        return

    print(f"YOLOv8实时检测中... 按空格键保存结果，按ESC退出 (模型: {model_name})")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("错误: 无法读取摄像头帧")
                break

            # 进行YOLOv8检测
            results = model.predict(frame, verbose=False)

            # 获取第一个结果（因为只处理单帧）
            if len(results) > 0:
                result = results[0]

                # 绘制检测结果并显示
                annotated_frame = result.plot()
                cv2.imshow(f'YOLOv8 Detection ({model_name}) - Press SPACE to Save', annotated_frame)
            else:
                cv2.imshow(f'YOLOv8 Detection ({model_name}) - Press SPACE to Save', frame)

            # 按键检测
            key = cv2.waitKey(1)
            if key % 256 == 27:  # ESC键退出
                print("程序已退出")
                break
            elif key % 256 == 32:  # 空格键保存结果
                save_annotation(frame, results, images_dir, labels_dir)

    finally:
        # 确保资源被释放
        cap.release()
        cv2.destroyAllWindows()


def save_annotation(frame, results, images_dir, labels_dir):
    """保存当前帧的图像和标注"""
    # 生成唯一文件名
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    img_name = f"{images_dir}/{timestamp}.jpg"
    txt_name = f"{labels_dir}/{timestamp}.txt"

    # 保存原始图像
    cv2.imwrite(img_name, frame)
    print(f"保存图像: {img_name}")

    # 获取检测框信息（归一化坐标）
    if len(results) > 0 and hasattr(results[0], 'boxes'):
        result = results[0]
        boxes = result.boxes.xywhn.cpu().numpy()  # 归一化的(x_center, y_center, width, height)
        class_ids = result.boxes.cls.cpu().numpy().astype(int)

        # 写入标注文件
        with open(txt_name, 'w') as f:
            for i, box in enumerate(boxes):
                class_id = class_ids[i]
                # YOLO格式: class_id x_center y_center width height
                f.write(f"{class_id} {box[0]:.6f} {box[1]:.6f} {box[2]:.6f} {box[3]:.6f}\n")

        print(f"保存标注: {txt_name} (包含 {len(boxes)} 个对象)")
    else:
        # 没有检测到任何对象时创建空标注文件
        open(txt_name, 'w').close()
        print(f"保存空标注: {txt_name} (未检测到对象)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="运行YOLOv8自动标注程序")
    parser.add_argument('--model_name', type=str, default="yolov8n.pt", help='YOLO模型文件名 (默认: yolov8n.pt)')
    parser.add_argument('--base_dir', type=str, default="yolo", help='数据保存的基础目录 (默认: yolo)')
    parser.add_argument('--camera_index', type=int, default=0, help='摄像头索引 (默认: 0)')

    args = parser.parse_args()

    run_yolo_auto_annotation(
        model_name=args.model_name,
        base_dir=args.base_dir,
        camera_index=args.camera_index
    )