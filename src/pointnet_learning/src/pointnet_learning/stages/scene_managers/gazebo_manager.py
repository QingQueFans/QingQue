#!/usr/bin/env python3
"""
Gazebo 场景管理 Stage
负责启动 Gazebo、桥接、点云话题、静态 TF
"""
import subprocess
import time
import os
from typing import Dict, Any

from .base import SceneManagerStage


class GazeboManager(SceneManagerStage):
    """Gazebo 场景管理器"""
    
    def __init__(
        self,
        world_path: str = None,
        bridge_topics: list = None,
        camera_pose: tuple = (0.8, 0, 0.6, 0, 0, 0)  # 改为 0 旋转，因为光学坐标系会处理
    ):
        super().__init__(name="gazebo_manager")
        
        if world_path is None:
            world_path = os.path.expanduser('~/clean_ws/src/simple.world')
        self.world_path = world_path
        
        if bridge_topics is None:
            # 改：使用 /camera/points（Gazebo 实际发布的）
            bridge_topics = [
                '/camera/points@sensor_msgs/msg/PointCloud2[gz.msgs.PointCloudPacked'
            ]
        self.bridge_topics = bridge_topics
        
        self.camera_pose = camera_pose
        
        self._gazebo_process = None
        self._bridge_process = None
        self._tf_process = None
    
    def execute(self, context: Dict[str, Any]) -> bool:
        logger = context.get('logger')
        if logger:
            self.set_logger(logger)
        
        self._log_info(f"启动 Gazebo，世界文件: {self.world_path}")
        
        try:
            # 1. 启动 gzserver
            self._log_info("启动 gzserver...")
            self._gazebo_process = subprocess.Popen(
                f'gzserver {self.world_path} --verbose',
                shell=True,
                preexec_fn=os.setsid,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            self._register_resource(self._gazebo_process, "gzserver")
            time.sleep(3)
            self._log_success("gzserver 启动成功")
            
            # 2. 启动桥接
            self._log_info("启动 ROS-Gazebo 桥接...")
            bridge_cmd = 'ros2 run ros_gz_bridge parameter_bridge'
            for topic in self.bridge_topics:
                bridge_cmd += f' {topic}'
            
            self._bridge_process = subprocess.Popen(
                bridge_cmd,
                shell=True,
                preexec_fn=os.setsid,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            self._register_resource(self._bridge_process, "ros_gz_bridge")
            time.sleep(3)
            self._log_success("桥接启动成功")
            
            # 3. 发布静态 TF: world -> camera_link_optical
            self._log_info("发布静态 TF: world -> camera_link_optical...")
            x, y, z, roll, pitch, yaw = self.camera_pose
            tf_cmd = f'ros2 run tf2_ros static_transform_publisher 0.8 0 0.6 -1.5708 0 -1.5708 world camera_link_optical'
            self._tf_process = subprocess.Popen(
                tf_cmd,
                shell=True,
                preexec_fn=os.setsid,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            self._register_resource(self._tf_process, "static_tf")
            time.sleep(1)
            self._log_success(f"静态 TF 发布成功: camera_link_optical 在 world 下的位置 ({x}, {y}, {z})")
            
            # 存储到 context
            context['gazebo_process'] = self._gazebo_process
            context['bridge_process'] = self._bridge_process
            context['gazebo_world'] = self.world_path
            
            self._log_data("世界文件", self.world_path)
            self._log_data("桥接话题", ", ".join(self.bridge_topics))
            self._log_data("相机位置", f"({x}, {y}, {z})")
            
            self.success = True
            return True
            
        except Exception as e:
            self._log_error(f"启动 Gazebo 失败: {e}")
            self.error_message = f"启动 Gazebo 失败: {e}"
            self.cleanup()
            return False
    
    def cleanup(self):
        """清理进程"""
        self._log_info("清理 Gazebo 进程")
        
        if self._gazebo_process:
            try:
                self._gazebo_process.terminate()
                self._log_info("已终止 gzserver")
            except Exception as e:
                self._log_warn(f"终止 gzserver 失败: {e}")
        
        if self._bridge_process:
            try:
                self._bridge_process.terminate()
                self._log_info("已终止桥接进程")
            except Exception as e:
                self._log_warn(f"终止桥接进程失败: {e}")
        
        if self._tf_process:
            try:
                self._tf_process.terminate()
                self._log_info("已终止 TF 发布进程")
            except Exception as e:
                self._log_warn(f"终止 TF 发布进程失败: {e}")
        
        self._cleanup_resources()
    
    def on_failure(self, context):
        self._log_error("Gazebo 启动失败，清理资源")
        self.cleanup()
    
    def on_success(self, context):
        self._log_success("Gazebo 环境已就绪")