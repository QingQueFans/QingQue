#!/usr/bin/env python3
"""
坐标变换 Stage
使用 TF2 将位姿从一个坐标系转换到另一个坐标系
"""
import rclpy
import tf2_ros
import tf2_geometry_msgs
from geometry_msgs.msg import PoseStamped
from typing import Dict, Any, Optional
import time

from ..base import Stage


class CoordinateTransformer(Stage):
    """
    坐标变换 Stage
    
    将位姿从源坐标系转换到目标坐标系
    
    Args:
        target_frame: 目标坐标系，默认 'world'
        timeout: 等待 TF 超时时间（秒），默认 5.0
    """
    
    def __init__(
        self,
        target_frame: str = 'world',
        timeout: float = 5.0
    ):
        super().__init__(name="coordinate_transformer")
        self.target_frame = target_frame
        self.timeout = timeout
        self._tf_buffer = None
        self._tf_listener = None
    
    def _setup_tf(self, node):
        """初始化 TF2"""
        if self._tf_buffer is None:
            self._tf_buffer = tf2_ros.Buffer()
            self._tf_listener = tf2_ros.TransformListener(self._tf_buffer, node)
            self._log_info("TF2 已初始化")
    
    def _wait_for_transform(self, source_frame: str, target_frame: str, node) -> bool:
        """等待 TF 变换就绪（使用 TransformListener 的方法）"""
        try:
            self._log_info(f"等待变换: {source_frame} -> {target_frame}")
            
            # ROS2 Humble 中 wait_for_transform 在 tf_buffer 上，但需要正确调用
            # 实际上直接循环查询更可靠
            for i in range(10):  # 重试 10 次
                try:
                    self._tf_buffer.lookup_transform(
                        target_frame,
                        source_frame,
                        rclpy.time.Time()
                    )
                    self._log_success(f"变换就绪: {source_frame} -> {target_frame}")
                    return True
                except Exception as e:
                    if i < 9:
                        self._log_warn(f"查询失败，重试 {i+1}/10...")
                        rclpy.spin_once(node, timeout_sec=0.5)
                    else:
                        raise e
            return False
        except Exception as e:
            self._log_error(f"等待变换超时: {e}")
            return False
    
    def execute(self, context: Dict[str, Any]) -> bool:
        """
        执行坐标变换
        """
        # 获取 logger
        logger = context.get('logger')
        if logger:
            self.set_logger(logger)
        
        # 获取节点
        node = context.get('node')
        if node is None:
            self._log_error("context 中缺少 'node'")
            self.error_message = "context 中缺少 'node'"
            return False
        
        # 获取需要转换的位姿
        pose = context.get('grasp_pose')
        if pose is None:
            pose = context.get('object_pose')
        
        if pose is None:
            self._log_error("没有找到需要转换的位姿 (grasp_pose 或 object_pose)")
            self.error_message = "没有找到需要转换的位姿"
            return False
        
        # 初始化 TF2
        self._setup_tf(node)
        
        # 记录原始位姿
        source_frame = pose.header.frame_id
        self._log_data("源坐标系", source_frame)
        self._log_data("目标坐标系", self.target_frame)
        
        # 等待 TF 变换就绪
        if not self._wait_for_transform(source_frame, self.target_frame, node):
            self.error_message = f"TF 变换不可用: {source_frame} -> {self.target_frame}"
            return False
        
        try:
            # 执行坐标变换
            transformed_pose = self._tf_buffer.transform(
                pose,
                self.target_frame,
                rclpy.duration.Duration(seconds=1.0)
            )
            
            # 记录转换后的位姿
            pos = transformed_pose.pose.position
            self._log_data("变换后位置", f"({pos.x:.3f}, {pos.y:.3f}, {pos.z:.3f})")
            self._log_success(f"坐标变换成功: {source_frame} -> {self.target_frame}")
            
            # 存储到 context
            context['grasp_pose'] = transformed_pose
            context['grasp_pose_transformed'] = True
            
            self.success = True
            return True
            
        except Exception as e:
            self._log_error(f"坐标变换失败: {e}")
            self.error_message = str(e)
            return False