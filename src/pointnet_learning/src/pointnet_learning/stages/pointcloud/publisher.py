#!/usr/bin/env python3
"""
点云发布 Stage
将点云发布到 ROS2 话题
"""
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import PointCloud2, PointField
import sensor_msgs_py.point_cloud2 as pc2
import numpy as np
from typing import Dict, Any, Optional

from .base import PointCloudStage


class PointCloudPublisher(PointCloudStage):
    """
    点云发布 Stage
    
    将点云发布到 ROS2 话题
    
    Args:
        topic: 发布话题名称，默认 '/object_points'
        frame_id: 坐标系名称，默认 'world'
    """
    
    def __init__(self, topic: str = '/object_points', frame_id: str = 'world'):
        super().__init__(name="pointcloud_publisher")
        self.topic = topic
        self.frame_id = frame_id
        self._publisher = None
    
    def execute(self, context: Dict[str, Any]) -> bool:
        """
        执行点云发布
        
        Args:
            context: 任务上下文，需要包含 'object_points' 或 'pointcloud'
            
        Returns:
            bool: 成功返回 True，否则 False
        """
        node = context.get('node')
        if node is None:
            self.error_message = "context 中缺少 'node'"
            return False
        
        # 获取点云（优先使用物体点云）
        points = context.get('object_points')
        if points is None:
            points = context.get('pointcloud')
        
        if not self._validate_pointcloud(points):
            return False
        
        frame_id = context.get('pointcloud_frame_id', self.frame_id)
        
        try:
            # 创建发布器
            if self._publisher is None:
                self._publisher = node.create_publisher(PointCloud2, self.topic, 10)
            
            # 创建点云消息
            msg = self._create_pointcloud_msg(points, frame_id, node)
            
            # 发布
            self._publisher.publish(msg)
            
            # 存储到 context
            context['published_topic'] = self.topic
            context['published_points'] = points
            
            self.success = True
            return True
            
        except Exception as e:
            self.error_message = f"发布点云失败: {e}"
            return False
    
    def _create_pointcloud_msg(self, points: np.ndarray, frame_id: str, node: Node) -> PointCloud2:
        """创建 ROS2 点云消息"""
        msg = PointCloud2()
        msg.header.stamp = node.get_clock().now().to_msg()
        msg.header.frame_id = frame_id
        msg.height = 1
        msg.width = len(points)
        msg.is_bigendian = False
        msg.is_dense = True
        msg.fields = [
            PointField(name='x', offset=0, datatype=PointField.FLOAT32, count=1),
            PointField(name='y', offset=4, datatype=PointField.FLOAT32, count=1),
            PointField(name='z', offset=8, datatype=PointField.FLOAT32, count=1),
        ]
        msg.point_step = 12
        msg.row_step = msg.point_step * msg.width
        msg.data = points.astype(np.float32).tobytes()
        return msg