#!/usr/bin/env python3
"""
第一个完整抓取脚本
"""
import sys
import os
import time

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))

import rclpy
from pointnet_learning.logger import ConsoleLogger
from pointnet_learning.core import Task
from pointnet_learning.containers import SerialContainer
from pointnet_learning.stages.scene_managers import GazeboManager
from pointnet_learning.stages.pointcloud import (
    PointCloudGenerator,
    PointCloudSegmenter,
    PointCloudClassifier,
    CoordinateTransformer
)
from pointnet_learning.stages.grasp import GraspGenerator
from pointnet_learning.stages.moveit import MoveItExecutor


class GraspTask(Task):
    """完整抓取任务"""
    
    def setup(self):
        self.create_solution()
        
        rclpy.init()
        self.node = rclpy.create_node('grasp_task')
        self.set_context('node', self.node)
        self.set_context('_task', self)
        
        self.container = SerialContainer(name="grasp_pipeline")
        self.container.add(GazeboManager())
        self.container.add(PointCloudGenerator())
        self.container.add(PointCloudSegmenter())
        self.container.add(PointCloudClassifier())
        self.container.add(GraspGenerator(strategy='class_guided'))
        self.container.add(CoordinateTransformer())
        self.container.add(MoveItExecutor())
    
    def run(self) -> bool:
        return self.container.execute(self.context)
    
    def cleanup(self):
        if hasattr(self, 'node') and self.node:
            self.node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    # 获取项目根目录
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    # 创建结果目录: results/任务名/
    task_name = "first_grasp"
    results_dir = os.path.join(project_root, 'results', task_name)
    os.makedirs(results_dir, exist_ok=True)
    
    logger = ConsoleLogger()
    task = GraspTask(name=task_name)
    task.set_logger(logger)
    
    try:
        success = task.execute()
        task.print_summary()
        
        # 保存到 results/任务名/时间戳.json
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filepath = os.path.join(results_dir, f"{timestamp}.json")
        task.save_solution(filepath)
        logger.info(f"结果已保存: {filepath}")
        
    except KeyboardInterrupt:
        logger.info("用户中断")
    finally:
        task.cleanup()