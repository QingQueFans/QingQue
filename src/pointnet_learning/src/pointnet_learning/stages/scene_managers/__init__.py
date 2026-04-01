#!/usr/bin/env python3
"""
场景管理模块

包含场景相关的 Stage：
- GazeboManager: Gazebo 场景管理（启动、桥接）
- RandomSceneGenerator: 随机场景生成
- ObjectLoader: 物体模型加载
- LightManager: 光照环境管理
- NoiseSimulator: 点云噪声模拟
"""
from .base import SceneManagerStage
from .gazebo_manager import GazeboManager

# 后续扩展
# from .random_scene_generator import RandomSceneGenerator
# from .object_loader import ObjectLoader
# from .light_manager import LightManager
# from .noise_simulator import NoiseSimulator

__all__ = [
    'SceneManagerStage',
    'GazeboManager',
]