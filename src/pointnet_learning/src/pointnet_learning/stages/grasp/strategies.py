#!/usr/bin/env python3
"""
抓取策略
"""
import numpy as np
import math
from geometry_msgs.msg import PoseStamped
from scipy.spatial import KDTree


class GraspStrategies:
    """抓取策略集合"""
    
    @staticmethod
    def centroid_grasp(points: np.ndarray, frame_id: str) -> PoseStamped:
        """质心抓取"""
        center = np.mean(points, axis=0)
        pose = PoseStamped()
        pose.header.frame_id = frame_id
        pose.pose.position.x = float(center[0])
        pose.pose.position.y = float(center[1])
        pose.pose.position.z = float(center[2] + 0.15)
        pose.pose.orientation.w = 1.0
        return pose
    
    @staticmethod
    def normal_grasp(points: np.ndarray, frame_id: str) -> PoseStamped:
        """法向量抓取"""
        center = np.mean(points, axis=0)
        
        # 法向量估计
        tree = KDTree(points)
        _, indices = tree.query(center, k=min(50, len(points)))
        local_points = points[indices]
        cov = np.cov(local_points.T)
        eigvals, eigvecs = np.linalg.eig(cov)
        normal = eigvecs[:, np.argmin(eigvals)]
        if normal[2] < 0:
            normal = -normal
        angle = math.atan2(normal[1], normal[0])
        
        pose = PoseStamped()
        pose.header.frame_id = frame_id
        pose.pose.position.x = float(center[0])
        pose.pose.position.y = float(center[1])
        pose.pose.position.z = float(center[2] + 0.15)
        pose.pose.orientation.x = 0.0
        pose.pose.orientation.y = math.sin(angle/2)
        pose.pose.orientation.z = 0.0
        pose.pose.orientation.w = math.cos(angle/2)
        return pose
    
    @staticmethod
    def random_grasp(points: np.ndarray, frame_id: str) -> PoseStamped:
        """随机抓取"""
        center = np.mean(points, axis=0)
        pose = PoseStamped()
        pose.header.frame_id = frame_id
        pose.pose.position.x = float(center[0] + np.random.uniform(-0.1, 0.1))
        pose.pose.position.y = float(center[1] + np.random.uniform(-0.1, 0.1))
        pose.pose.position.z = float(center[2] + np.random.uniform(0.1, 0.2))
        pose.pose.orientation.w = 1.0
        return pose
    
    @staticmethod
    def class_guided_grasp(
        points: np.ndarray,
        frame_id: str,
        class_name: str
    ) -> PoseStamped:
        """分类引导抓取"""
        center = np.mean(points, axis=0)
        pose = PoseStamped()
        pose.header.frame_id = frame_id
        
        if class_name == "cup":
            # 杯子：抓杯柄（偏移）
            pose.pose.position.x = float(center[0] + 0.05)
            pose.pose.position.z = float(center[2] + 0.12)
        elif class_name == "bowl":
            # 碗：抓边缘
            pose.pose.position.x = float(center[0] + 0.04)
            pose.pose.position.z = float(center[2] + 0.08)
        elif class_name == "bottle":
            # 瓶子：抓瓶身
            pose.pose.position.z = float(center[2] + 0.10)
        else:
            # 默认：质心抓取
            pose.pose.position.z = float(center[2] + 0.15)
        
        pose.pose.position.y = float(center[1])
        pose.pose.orientation.w = 1.0
        return pose