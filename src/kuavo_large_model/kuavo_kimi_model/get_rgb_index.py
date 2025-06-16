import cv2
import numpy as np

class CameraManager:
    def __init__(self, max_index=10):
        self.max_index = max_index
        self.available_cameras = []
        self.rgb_camera_index = None
        
    def detect_available_cameras(self):
        """检测所有可用摄像头索引（兼容多后端）"""
        self.available_cameras = []
        for i in range(self.max_index):
            try:
                for api in [cv2.CAP_ANY, cv2.CAP_DSHOW, cv2.CAP_V4L2]:
                    cap = cv2.VideoCapture(i, api)
                    if cap.isOpened():
                        self.available_cameras.append(i)
                        cap.release()
                        break
            except:
                continue
        return self.available_cameras

    def is_real_rgb_frame(self, frame, min_variance=15):
        """验证是否为真实RGB帧（非灰度伪装）"""
        if len(frame.shape) != 3 or frame.shape[2] != 3:
            return False
        
        # 检查三通道差异（排除伪RGB）
        channel_diff = np.std(frame, axis=2)
        if np.mean(channel_diff) < min_variance:
            return False
        
        # 检查颜色多样性
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        saturation = hsv[:, :, 1]
        if np.mean(saturation) < 40:  # 饱和度低于阈值可能是灰度
            return False
        
        return True

    def get_camera_resolution(self, index):
        """获取摄像头分辨率"""
        cap = cv2.VideoCapture(index)
        if cap.isOpened():
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            cap.release()
            return (width, height)
        return (0, 0)

    def find_rgb_camera(self):
        """精确识别真实RGB相机并返回索引"""
        if not self.available_cameras:
            self.detect_available_cameras()
            
        if not self.available_cameras:
            print("❌ 未检测到可用摄像头")
            return None
            
        rgb_candidates = []
        
        for idx in self.available_cameras:
            cap = cv2.VideoCapture(idx)
            if not cap.isOpened():
                continue
                
            # 设置合理分辨率提高准确性
            try:
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            except:
                pass
            
            # 读取多帧提高准确性
            valid_frames = 0
            for _ in range(10):
                ret, frame = cap.read()
                if not ret:
                    continue
                    
                if self.is_real_rgb_frame(frame):
                    valid_frames += 1
                    
                if valid_frames >= 3:  # 连续3帧验证通过
                    rgb_candidates.append(idx)
                    break
                    
            cap.release()
        
        # 选择最佳候选（分辨率最高）
        if rgb_candidates:
            self.rgb_camera_index = max(rgb_candidates, key=lambda i: self.get_camera_resolution(i)[0])
            print(f"✅ 发现RGB相机 [索引:{self.rgb_camera_index}]")
            return self.rgb_camera_index
        
        print("❌ 未找到RGB相机")
        return None

    def get_rgb_camera_index(self):
        """获取RGB相机索引（如果尚未检测则自动检测）"""
        if self.rgb_camera_index is None:
            self.find_rgb_camera()
        return self.rgb_camera_index

    def capture_frame(self, index=None, save_path=None):
        """捕获并返回单帧图像"""
        if index is None:
            index = self.get_rgb_camera_index()
            if index is None:
                return None
                
        cap = cv2.VideoCapture(index)
        if not cap.isOpened():
            return None
            
        ret, frame = cap.read()
        cap.release()
        
        if ret and save_path:
            cv2.imwrite(save_path, frame)
            
        return frame if ret else None

# ===== 使用示例 =====
if __name__ == "__main__":
    # 创建相机管理器实例
    cam_manager = CameraManager()
    
    # 获取RGB相机索引
    rgb_index = cam_manager.get_rgb_camera_index()
    
    if rgb_index is not None:
        print(f"RGB相机索引: {rgb_index}")
        
        # 可选：捕获并保存一帧
        frame = cam_manager.capture_frame(save_path="rgb_capture.jpg")
        if frame is not None:
            print("成功捕获RGB帧")
    else:
        print("未找到RGB相机，尝试使用第一个可用摄像头")
        if cam_manager.available_cameras:
            print(f"使用索引 {cam_manager.available_cameras[0]}")