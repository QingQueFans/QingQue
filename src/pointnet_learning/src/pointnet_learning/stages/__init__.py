#!/usr/bin/env python3
"""
任务阶段模块
"""
from .base import Stage

# 点云处理
from .pointcloud import (
    PointCloudStage,
    PointCloudGenerator,
    PointCloudPublisher,
    PointCloudSegmenter,
    PointCloudClassifier,
    CoordinateTransformer,
)

# 抓取生成
from .grasp import (
    GraspStage,
    GraspGenerator,
    GraspStrategies,
)

# MoveIt 执行
from .moveit import (
    MoveItStage,
    MoveItExecutor,
)

# 场景管理
from .scene_managers import (
    SceneManagerStage,
    GazeboManager,
)

__all__ = [
    # 基类
    'Stage',
    
    # 点云处理
    'PointCloudStage',
    'PointCloudGenerator',
    'PointCloudPublisher',
    'PointCloudSegmenter',
    'PointCloudClassifier',
    'CoordinateTransformer',
    
    # 抓取生成
    'GraspStage',
    'GraspGenerator',
    'GraspStrategies',
    
    # MoveIt 执行
    'MoveItStage',
    'MoveItExecutor',
    
    # 场景管理
    'SceneManagerStage',
    'GazeboManager',
]