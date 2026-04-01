#!/usr/bin/env python3
"""
Task Container - 整合分割、抓取生成、执行
替代原来的三个节点，解决同步问题
"""
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from sensor_msgs.msg import PointCloud2
from geometry_msgs.msg import PoseStamped
from moveit_msgs.action import MoveGroup
from moveit_msgs.msg import MotionPlanRequest, Constraints, PositionConstraint
from shape_msgs.msg import SolidPrimitive
import sensor_msgs_py.point_cloud2 as pc2
import numpy as np
import time
import json
import os
from datetime import datetime
import sys

# 导入你的分割模型
sys.path.append('/home/qingque_love_fuxuan/clean_ws/src/Pointnet_Pointnet2_pytorch')
from models.pointnet2_sem_seg import get_model
import torch


class TaskContainer(Node):
    def __init__(self):
        super().__init__('task_container')
        
        # ========== 1. 订阅原始点云（来自 Gazebo） ==========
        self.sub = self.create_subscription(
            PointCloud2,
            '/camera/points',
            self.pointcloud_callback,
            10
        )
        
        # ========== 2. MoveIt Action 客户端 ==========
        self.action_client = ActionClient(self, MoveGroup, '/move_action')
        self.get_logger().info('等待 MoveGroup Action 服务器...')
        if not self.action_client.wait_for_server(timeout_sec=10.0):
            self.get_logger().error('MoveGroup Action 服务器未响应！')
            return
        
        # ========== 3. 加载分割模型 ==========
        model_path = '/home/qingque_love_fuxuan/clean_ws/src/Pointnet_Pointnet2_pytorch/log/segmentation/ycb_seg/best_model.pth'
        self.model = get_model(num_classes=4)
        if os.path.exists(model_path):
            checkpoint = torch.load(model_path, map_location='cpu', weights_only=False)
            if 'model_state_dict' in checkpoint:
                self.model.load_state_dict(checkpoint['model_state_dict'])
            else:
                self.model.load_state_dict(checkpoint)
            self.model.eval()
            self.model.cpu()
            self.get_logger().info('✅ 分割模型加载成功')
        else:
            self.get_logger().error('❌ 分割模型不存在')
            self.model = None
        
        # ========== 4. 实验配置 ==========
        self.declare_parameter('strategy', 'centroid')
        self.declare_parameter('num_trials', 50)
        self.strategy = self.get_parameter('strategy').value
        self.num_trials = self.get_parameter('num_trials').value
        
        self.trial_count = 0
        self.results = []
        
        # 创建日志目录
        self.log_dir = os.path.expanduser('~/clean_ws/experiment_results')
        os.makedirs(self.log_dir, exist_ok=True)
        self.experiment_id = datetime.now().strftime("%Y%m%d_%H%M%S") + f"_{self.strategy}"
        self.experiment_dir = os.path.join(self.log_dir, self.experiment_id)
        os.makedirs(self.experiment_dir, exist_ok=True)
        
        # 保存配置
        self.save_config()
        
        self.get_logger().info('=' * 50)
        self.get_logger().info(f'📊 Task Container 启动')
        self.get_logger().info(f'   策略: {self.strategy}')
        self.get_logger().info(f'   目标次数: {self.num_trials}')
        self.get_logger().info(f'   日志目录: {self.experiment_dir}')
        self.get_logger().info('=' * 50)
    
    def save_config(self):
        config = {
            'experiment_id': self.experiment_id,
            'strategy': self.strategy,
            'num_trials': self.num_trials,
            'timestamp': datetime.now().isoformat()
        }
        with open(os.path.join(self.experiment_dir, 'config.json'), 'w') as f:
            json.dump(config, f, indent=2)
    
    def pointcloud_callback(self, msg):
        """收到点云 -> 分割 -> 生成抓取 -> 执行 -> 记录"""
        if self.trial_count >= self.num_trials:
            self.finish_experiment()
            return
        
        if self.model is None:
            return
        
        try:
            # ========== 步骤1: 点云转 numpy ==========
            points = self.pointcloud_to_numpy(msg)
            if len(points) < 100:
                return
            
            # ========== 步骤2: 分割物体（复用 gazebo_segmenter.py 的逻辑） ==========
            object_points = self.segment_object(points)
            if len(object_points) < 10:
                self.get_logger().warn('未分割出物体')
                return
            
            self.trial_count += 1
            self.get_logger().info(f"\n{'='*50}")
            self.get_logger().info(f"第 {self.trial_count}/{self.num_trials} 次抓取")
            
            start_time = time.time()
            
            # ========== 步骤3: 生成抓取位姿（复用 grasp_from_pointcloud.py 的逻辑） ==========
            grasp_pose = self.generate_grasp(object_points, msg.header.frame_id)
            
            # ========== 步骤4: 执行抓取（复用 simple_moveit.py 的逻辑） ==========
            success = self.execute_grasp(grasp_pose)
            
            # ========== 步骤5: 记录结果 ==========
            execution_time = time.time() - start_time
            
            result_entry = {
                'trial_id': self.trial_count,
                'strategy': self.strategy,
                'success': success,
                'execution_time': execution_time,
                'grasp_position': {
                    'x': grasp_pose.pose.position.x,
                    'y': grasp_pose.pose.position.y,
                    'z': grasp_pose.pose.position.z
                },
                'timestamp': datetime.now().isoformat()
            }
            self.results.append(result_entry)
            self.save_results()
            
            success_count = sum(1 for r in self.results if r['success'])
            success_rate = success_count / self.trial_count * 100
            
            self.get_logger().info(
                f"结果: {'✅成功' if success else '❌失败'} | "
                f"耗时: {execution_time:.1f}s | "
                f"成功率: {success_rate:.1f}% ({success_count}/{self.trial_count})"
            )
            
        except Exception as e:
            self.get_logger().error(f'处理失败: {e}')
    
    def segment_object(self, points):
        """分割物体 - 复用 gazebo_segmenter.py 的逻辑"""
        # 采样到 1024 点
        if len(points) > 1024:
            idx = np.random.choice(len(points), 1024, replace=False)
            points_sampled = points[idx]
        else:
            idx = np.random.choice(len(points), 1024, replace=True)
            points_sampled = points[idx]
        
        # 归一化
        center = np.mean(points_sampled, axis=0)
        points_sampled = points_sampled - center
        
        # 转换为 tensor
        points_tensor = torch.from_numpy(points_sampled).float().transpose(0, 1).unsqueeze(0).cpu()
        
        # 推理
        with torch.no_grad():
            pred, _ = self.model(points_tensor)
            pred_labels = torch.argmax(pred, dim=2).squeeze().cpu().numpy()
        
        # 提取标签为 1 的物体点云
        object_mask = pred_labels == 1
        object_points = points_sampled[object_mask]
        
        # 恢复到原始位置
        object_points = object_points + center
        
        self.get_logger().info(f'分割出物体点云: {len(object_points)} 个点')
        return object_points
    
    def generate_grasp(self, points, frame_id):
        """生成抓取位姿 - 复用 grasp_from_pointcloud.py 的逻辑"""
        center = np.mean(points, axis=0)
        
        pose = PoseStamped()
        pose.header.frame_id = frame_id
        
        if self.strategy == 'centroid':
            pose.pose.position.x = float(center[0])
            pose.pose.position.y = float(center[1])
            pose.pose.position.z = float(center[2] + 0.15)
            pose.pose.orientation.w = 1.0
        
        elif self.strategy == 'normal':
            from scipy.spatial import KDTree
            import math
            tree = KDTree(points)
            _, indices = tree.query(center, k=min(50, len(points)))
            local_points = points[indices]
            cov = np.cov(local_points.T)
            eigvals, eigvecs = np.linalg.eig(cov)
            normal = eigvecs[:, np.argmin(eigvals)]
            if normal[2] < 0:
                normal = -normal
            angle = math.atan2(normal[1], normal[0])
            
            pose.pose.position.x = float(center[0])
            pose.pose.position.y = float(center[1])
            pose.pose.position.z = float(center[2] + 0.15)
            pose.pose.orientation.x = 0.0
            pose.pose.orientation.y = math.sin(angle/2)
            pose.pose.orientation.z = 0.0
            pose.pose.orientation.w = math.cos(angle/2)
        
        else:  # random
            pose.pose.position.x = float(center[0] + np.random.uniform(-0.1, 0.1))
            pose.pose.position.y = float(center[1] + np.random.uniform(-0.1, 0.1))
            pose.pose.position.z = float(center[2] + np.random.uniform(0.1, 0.2))
            pose.pose.orientation.w = 1.0
        
        self.get_logger().info(f'生成抓取位姿: ({center[0]:.3f}, {center[1]:.3f}, {center[2]:.3f})')
        return pose
    
    def execute_grasp(self, grasp_pose):
        """执行抓取 - 复用 simple_moveit.py 的逻辑，带等待"""
        # 构造目标
        goal = self.build_move_group_goal(grasp_pose)
        
        # 发送目标
        future = self.action_client.send_goal_async(goal)
        
        # 等待结果
        start = time.time()
        while time.time() - start < 60.0:
            rclpy.spin_once(self, timeout_sec=0.1)
            if future.done():
                result = future.result().result
                if result:
                    return result.error_code.val == 1
                return False
        
        self.get_logger().warn('执行超时')
        return False
    
    def build_move_group_goal(self, pose_msg):
        """构造 MoveGroup 目标"""
        goal = MoveGroup.Goal()
        request = MotionPlanRequest()
        request.group_name = "panda_arm"
        request.num_planning_attempts = 1
        request.allowed_planning_time = 10.0
        request.planner_id = "RRTConnectkConfigDefault"
        
        constraint = Constraints()
        constraint.name = "goal_pose"
        
        position_constraint = PositionConstraint()
        position_constraint.header = pose_msg.header
        position_constraint.link_name = "panda_link8"
        position_constraint.target_point_offset.x = pose_msg.pose.position.x
        position_constraint.target_point_offset.y = pose_msg.pose.position.y
        position_constraint.target_point_offset.z = pose_msg.pose.position.z
        
        primitive = SolidPrimitive()
        primitive.type = SolidPrimitive.SPHERE
        primitive.dimensions = [0.001]
        
        position_constraint.constraint_region.primitives.append(primitive)
        position_constraint.constraint_region.primitive_poses.append(pose_msg.pose)
        
        constraint.position_constraints.append(position_constraint)
        request.goal_constraints.append(constraint)
        request.path_constraints = Constraints()
        
        goal.request = request
        return goal
    
    def pointcloud_to_numpy(self, msg):
        """ROS 点云转 numpy"""
        points = pc2.read_points(msg, skip_nans=True, field_names=("x", "y", "z"))
        return np.array([[p[0], p[1], p[2]] for p in points], dtype=np.float32)
    
    def save_results(self):
        """保存实验结果"""
        json_file = os.path.join(self.experiment_dir, f'{self.strategy}_results.json')
        with open(json_file, 'w') as f:
            json.dump({
                'experiment_id': self.experiment_id,
                'strategy': self.strategy,
                'total_trials': self.trial_count,
                'success_count': sum(1 for r in self.results if r['success']),
                'success_rate': sum(1 for r in self.results if r['success']) / self.trial_count if self.trial_count > 0 else 0,
                'avg_execution_time': np.mean([r['execution_time'] for r in self.results]) if self.results else 0,
                'results': self.results
            }, f, indent=2)
        
        csv_file = os.path.join(self.experiment_dir, f'{self.strategy}_results.csv')
        with open(csv_file, 'w') as f:
            f.write('trial_id,success,execution_time,x,y,z\n')
            for r in self.results:
                pos = r['grasp_position']
                f.write(f"{r['trial_id']},{1 if r['success'] else 0},{r['execution_time']:.1f},{pos['x']:.3f},{pos['y']:.3f},{pos['z']:.3f}\n")
    
    def finish_experiment(self):
        success_count = sum(1 for r in self.results if r['success'])
        self.get_logger().info('=' * 50)
        self.get_logger().info(f'✅ 实验完成！')
        self.get_logger().info(f'   策略: {self.strategy}')
        self.get_logger().info(f'   总次数: {self.trial_count}')
        self.get_logger().info(f'   成功次数: {success_count}')
        self.get_logger().info(f'   成功率: {success_count/self.trial_count*100:.1f}%')
        self.get_logger().info(f'   日志目录: {self.experiment_dir}')
        self.get_logger().info('=' * 50)
        rclpy.shutdown()


def main():
    rclpy.init()
    node = TaskContainer()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info('用户中断')
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()