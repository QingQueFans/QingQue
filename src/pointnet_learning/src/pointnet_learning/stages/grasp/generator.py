#!/usr/bin/env python3
"""
抓取位姿生成器 Stage
根据策略和分类结果生成抓取位姿
"""
import numpy as np
from typing import Dict, Any, Optional

from .base import GraspStage
from .strategies import GraspStrategies


class GraspGenerator(GraspStage):
    """
    抓取位姿生成器 Stage
    
    支持多种策略：
    - centroid: 质心抓取
    - normal: 法向量抓取
    - random: 随机抓取
    - class_guided: 分类引导抓取
    
    Args:
        strategy: 抓取策略，默认 'centroid'
    """
    
    def __init__(self, strategy: str = 'centroid'):
        super().__init__(name=f"grasp_generator")
        self.strategy = strategy
        
        # 策略映射
        self._strategies = {
            'centroid': GraspStrategies.centroid_grasp,
            'normal': GraspStrategies.normal_grasp,
            'random': GraspStrategies.random_grasp,
            'class_guided': GraspStrategies.class_guided_grasp,
        }
    
    def execute(self, context: Dict[str, Any]) -> bool:
        """
        生成抓取位姿
        
        Args:
            context: 任务上下文，需要包含 'object_points'
            
        Returns:
            bool: 成功返回 True，否则 False
        """
        # 获取 logger
        logger = context.get('logger')
        if logger:
            self.set_logger(logger)
        
        # 获取物体点云
        points = context.get('object_points')
        if points is None:
            points = context.get('pointcloud')
        
        if points is None or len(points) < 10:
            self._log_error("缺少点云数据")
            self.error_message = "缺少点云数据"
            return False
        
        frame_id = context.get('pointcloud_frame_id', 'world')
        
        # 获取分类结果（如果存在）
        class_name = context.get('object_class', 'unknown')
        
        self._log_info(f"生成抓取位姿 | 策略: {self.strategy} | 物体: {class_name}")
        
        try:
            # 选择策略
            if self.strategy == 'class_guided':
                grasp_pose = GraspStrategies.class_guided_grasp(points, frame_id, class_name)
                self._log_data("抓取策略", "分类引导")
            else:
                strategy_func = self._strategies.get(self.strategy, GraspStrategies.centroid_grasp)
                grasp_pose = strategy_func(points, frame_id)
                self._log_data("抓取策略", self.strategy)
            
            # 存储到 context
            context['grasp_pose'] = grasp_pose
            context['grasp_strategy'] = self.strategy
            
            # 打印位姿信息
            pos = grasp_pose.pose.position
            self._log_data("抓取位置", f"({pos.x:.3f}, {pos.y:.3f}, {pos.z:.3f})")
            
            self.grasp_pose = grasp_pose
            self.success = True
            self._log_success("抓取位姿生成成功")
            
            return True
            
        except Exception as e:
            self._log_error(f"生成抓取位姿失败: {e}")
            self.error_message = f"生成抓取位姿失败: {e}"
            return False