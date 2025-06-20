import time

import cv2
import os

def save_images_from_camera(output_folder):
    """
    从摄像头捕获数据，按下空格键时保存当前帧为图像。

    :param output_folder: 保存图像的文件夹路径
    """
    # 检查输出文件夹是否存在，不存在则创建
    output_folder = os.path.expanduser(output_folder)
    if not os.path.exists(output_folder):
        print(f"输出目录 {output_folder} 不存在，正在创建...")
        os.makedirs(output_folder)
    else:
        print(f"输出目录 {output_folder} 已存在。")

    # 打开默认摄像头
    cap = cv2.VideoCapture(4)

    if not cap.isOpened():
        print("无法打开摄像头")
        return

    save_count = 0

    while True:
        ret, frame = cap.read()

        if not ret:
            print("无法获取帧")
            break

        # 显示当前帧
        cv2.imshow('Camera Feed', frame)

        # 等待按键事件，等待 1 毫秒
        key = cv2.waitKey(30)

        # 按下空格键保存当前帧
        if key == 32:  # 32 是空格键的 ASCII 码
            # 使用时间
            timestamp = int(time.time())
            image_path = os.path.join(output_folder, f"frame_{timestamp}_{save_count:04d}.jpg")
            cv2.imwrite(image_path, frame)
            print(f"已保存图像到 {image_path}")
            save_count += 1

        # 按下 'q' 键退出循环
        elif key == ord('q'):
            break

    # 释放摄像头资源并关闭所有窗口
    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    output_folder = "~/Desktop/yolo/yolo_images/"  # 替换为你想保存图像的文件夹路径
    save_images_from_camera(output_folder)