#!/usr/bin/env python3

import rospy
import subprocess
import os
import signal
from kuavo_mapping.srv import LoadMap, LoadMapResponse
from kuavo_mapping.srv import GetCurrentMap, GetCurrentMapResponse
from kuavo_mapping.srv import GetAllMaps, GetAllMapsResponse
import argparse

def parse_args():
    parser = argparse.ArgumentParser(description='Map Manager')
    parser.add_argument('--map', type=str, default='', help='map file path')
    return parser.parse_known_args()


class MapManager:
    def __init__(self):
        rospy.init_node('map_manager')

        self.pcd_dir = os.path.expanduser('~/pcd')
        self.yaml_dir = os.path.expanduser('~/maps')
        self.current_map = ""
        
        # 存储进程PID
        self.pcd_process = None
        self.map_server_process = None

        # 发布服务
        self.load_map_srv = rospy.Service('load_map', LoadMap, self.handle_load_map)
        self.get_current_map_srv = rospy.Service('get_current_map', GetCurrentMap, self.handle_get_current_map)
        self.get_all_maps_srv = rospy.Service('get_all_maps', GetAllMaps, self.handle_get_all_maps)

        rospy.loginfo("MapManager services ready.")

    def kill_process(self, process):
        if process is not None:
            try:
                rospy.loginfo(f"Killing process with PID {process.pid} ...")
                os.kill(process.pid, signal.SIGTERM)
                process.wait(timeout=5)  # 等待进程结束
                rospy.loginfo(f"Process with PID {process.pid} killed.")
            except ProcessLookupError:
                rospy.logwarn(f"Process with PID {process.pid} not found.")
            except subprocess.TimeoutExpired:
                rospy.logwarn(f"Process with PID {process.pid} did not terminate gracefully, forcing...")
                os.kill(process.pid, signal.SIGKILL)
            except Exception as e:
                rospy.logwarn(f"Error killing process: {str(e)}")

    def launch_node(self, map_file):
        # 3d point cloud
        cmd = ['rosrun', 'pcl_ros', 'pcd_to_pointcloud', os.path.join(self.pcd_dir, map_file + ".pcd"), '5', '_frame_id:=map', 'cloud_pcd:=/point_cloud_map']
        rospy.loginfo(f"Point cloud 3D map: {' '.join(cmd)}")
        self.pcd_process = subprocess.Popen(cmd)

        # 2d map
        cmd = ['rosrun', 'map_server', 'map_server', os.path.join(self.yaml_dir, map_file + ".yaml")]
        rospy.loginfo(f"2D map: {' '.join(cmd)}")
        self.map_server_process = subprocess.Popen(cmd)

    def handle_load_map(self, req):
        map_name = req.map_name.strip()
        rospy.loginfo(f"Request to load map: {map_name}")

        pcd_path = os.path.join(self.pcd_dir, map_name + ".pcd")
        yaml_path = os.path.join(self.yaml_dir, map_name + ".yaml")

        if not os.path.isfile(pcd_path) and not os.path.isfile(yaml_path):
            msg = f"Neither PCD nor YAML files found for map '{map_name}'"
            rospy.logwarn(msg)
            return LoadMapResponse(False, msg)

        # 杀死旧进程
        self.kill_process(self.pcd_process)
        self.kill_process(self.map_server_process)
        self.pcd_process = None
        self.map_server_process = None

        # 启动新进程
        if os.path.isfile(pcd_path) and os.path.isfile(yaml_path):
            self.launch_node(map_name)

        self.current_map = map_name
        return LoadMapResponse(True, f"Map '{map_name}' loaded.")

    def handle_get_current_map(self, req):
        return GetCurrentMapResponse(self.current_map)

    def handle_get_all_maps(self, req):
        # 根据目录找所有地图名（去除扩展名）
        pcd_maps = set([f[:-4] for f in os.listdir(self.pcd_dir) if f.endswith('.pcd')])
        yaml_maps = set([f[:-5] for f in os.listdir(self.yaml_dir) if f.endswith('.yaml')])
        all_maps = sorted(list(pcd_maps.union(yaml_maps)))
        return GetAllMapsResponse(all_maps)

    def cleanup(self):
        # 清理进程
        self.kill_process(self.pcd_process)
        self.kill_process(self.map_server_process)

if __name__ == '__main__':
    try:
        map_manager = MapManager()
        args, unknown = parse_args()
        if args.map == '':
            rospy.logwarn("No default map loaded")
        else:
            map_manager.current_map = args.map
            map_manager.launch_node(args.map)

        rospy.spin()
    except rospy.ROSInterruptException:
        map_manager.cleanup()