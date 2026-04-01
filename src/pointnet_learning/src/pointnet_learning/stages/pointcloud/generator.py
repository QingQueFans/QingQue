#!/usr/bin/env python3
"""
点云生成 Stage
从 Gazebo/RealSense 订阅点云话题
"""
import rclpy
from sensor_msgs.msg import PointCloud2
import sensor_msgs_py.point_cloud2 as pc2
import numpy as np
from typing import Dict, Any, Optional

from ..base import Stage


class PointCloudGenerator(Stage):
    """点云生成 Stage"""
    
    def __init__(self, topic: str = '/camera/points', timeout: float = 5.0):  # 改1：话题改为 /camera/points
        super().__init__(name="pointcloud_generator")
        self.topic = topic
        self.timeout = timeout
        self._pointcloud_received = False
        self._latest_pointcloud: Optional[np.ndarray] = None
        self._latest_frame_id: Optional[str] = None
    
    def execute(self, context: Dict[str, Any]) -> bool:
        node = context.get('node')
        if node is None:
            self._log_error("context 中缺少 'node'")
            return False
        
        logger = context.get('logger')
        if logger:
            self.set_logger(logger)
        
        self._log_info(f"等待点云话题: {self.topic}")
        
        self._pointcloud_received = False
        self._latest_pointcloud = None
        
        sub = node.create_subscription(
            PointCloud2,
            self.topic,
            self._callback,
            10
        )
        
        start_time = node.get_clock().now().nanoseconds / 1e9
        while not self._pointcloud_received:
            rclpy.spin_once(node, timeout_sec=0.1)
            current_time = node.get_clock().now().nanoseconds / 1e9
            if current_time - start_time > self.timeout:
                node.destroy_subscription(sub)
                self._log_error(f"等待点云超时 ({self.timeout}s)")
                return False
        
        node.destroy_subscription(sub)
        
        context['pointcloud'] = self._latest_pointcloud
        context['pointcloud_frame_id'] = 'camera_link_optical'  # 改2：frame_id 改为 camera_link_optical
        
        self._log_data("点云点数", len(self._latest_pointcloud))
        self._log_success(f"点云获取成功，点数: {len(self._latest_pointcloud)}")
        
        self.success = True
        return True
    
    def _callback(self, msg: PointCloud2) -> None:
        try:
            points = pc2.read_points(msg, skip_nans=True, field_names=("x", "y", "z"))
            points_array = np.array([[p[0], p[1], p[2]] for p in points], dtype=np.float32)
            
            self._latest_pointcloud = points_array
            self._latest_frame_id = msg.header.frame_id
            self._pointcloud_received = True
            
        except Exception as e:
            self._log_error(f"点云解析失败: {e}")