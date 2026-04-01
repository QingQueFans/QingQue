#!/usr/bin/env python3
"""
抓取生成器 + 对比实验 + 分类引导
"""
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import PointCloud2
from geometry_msgs.msg import PoseStamped
from std_msgs.msg import Int32, String
import sensor_msgs_py.point_cloud2 as pc2
import numpy as np
from scipy.spatial import KDTree
import math
import json
import os
import time
from datetime import datetime

class GraspExperiment(Node):
    def __init__(self):
        super().__init__('grasp_experiment')
        
        # ========== 实验参数 ==========
        self.declare_parameter('strategy', 'normal')
        self.declare_parameter('num_trials', 50)
        
        self.strategy = self.get_parameter('strategy').value
        self.num_trials = self.get_parameter('num_trials').value
        
        # 实验结果根目录
        self.log_dir = os.path.expanduser('~/clean_ws/experiment_results')
        os.makedirs(self.log_dir, exist_ok=True)
        
        # ========== 订阅/发布 ==========
        self.sub = self.create_subscription(
            PointCloud2,
            '/object_points',
            self.cloud_callback,
            10
        )
        self.pub = self.create_publisher(PoseStamped, '/grasp_pose', 10)
        
        # 订阅抓取结果
        self.result_sub = self.create_subscription(
            Int32,
            '/grasp_result',
            self.result_callback,
            10
        )
        
        # ========== 新增：订阅分类结果 ==========
        self.class_sub = self.create_subscription(
            String,
            '/object_class',
            self.class_callback,
            10
        )
        
        # ========== 实验记录 ==========
        self.trial_count = 0
        self.results = []
        self.result_received = False
        self.last_success = False
        self.current_class = "unknown"  # 当前物体类型
        
        # 创建本次实验目录
        self.experiment_id = datetime.now().strftime("%Y%m%d_%H%M%S") + f"_{self.strategy}"
        self.experiment_dir = os.path.join(self.log_dir, self.experiment_id)
        os.makedirs(self.experiment_dir, exist_ok=True)
        
        # 保存实验配置
        self.save_config()
        
        self.get_logger().info('=' * 50)
        self.get_logger().info(f'📊 抓取对比实验启动')
        self.get_logger().info(f'   策略: {self.strategy}')
        self.get_logger().info(f'   目标次数: {self.num_trials}')
        self.get_logger().info(f'   日志目录: {self.experiment_dir}')
        self.get_logger().info('=' * 50)
    
    def save_config(self):
        """保存实验配置"""
        config = {
            'experiment_id': self.experiment_id,
            'strategy': self.strategy,
            'num_trials': self.num_trials,
            'timestamp': datetime.now().isoformat(),
            'description': f'抓取实验 - {self.strategy} 策略'
        }
        config_file = os.path.join(self.experiment_dir, 'config.json')
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=2)
    
    def class_callback(self, msg):
        """接收分类结果"""
        self.current_class = msg.data
        self.get_logger().info(f'🎯 识别物体: {self.current_class}')
    
    def cloud_callback(self, msg):
        """收到物体点云，生成抓取位姿"""
        if self.trial_count >= self.num_trials:
            self.finish_experiment()
            return
        
        try:
            # 读取点云
            points = self.pointcloud_to_numpy(msg)
            if len(points) < 50:
                return
            
            self.trial_count += 1
            start_time = datetime.now()
            
            # 根据策略和分类生成抓取位姿
            grasp = self.generate_grasp(points, msg.header.frame_id)
            
            # 计算生成时间
            gen_time_ms = (datetime.now() - start_time).total_seconds() * 1000
            
            # 记录实验数据
            result_entry = {
                'trial_id': self.trial_count,
                'strategy': self.strategy,
                'object_class': self.current_class,
                'grasp_position': {
                    'x': grasp.pose.position.x,
                    'y': grasp.pose.position.y,
                    'z': grasp.pose.position.z
                },
                'grasp_orientation': {
                    'x': grasp.pose.orientation.x,
                    'y': grasp.pose.orientation.y,
                    'z': grasp.pose.orientation.z,
                    'w': grasp.pose.orientation.w
                },
                'points_count': len(points),
                'gen_time_ms': gen_time_ms,
                'timestamp': datetime.now().isoformat(),
                'success': None
            }
            self.results.append(result_entry)
            
            # 重置结果标记
            self.result_received = False
            
            # 发布抓取位姿
            self.pub.publish(grasp)
            
            self.get_logger().info(
                f'[{self.trial_count}/{self.num_trials}] {self.strategy} | '
                f'物体: {self.current_class} | 发布抓取位姿，等待执行结果...'
            )
            
            # 等待执行结果（60秒超时）
            self.wait_for_result(timeout=60.0)
            
            # 更新结果
            if self.result_received:
                self.results[-1]['success'] = self.last_success
                self.save_results()
                
                completed = [r for r in self.results if r['success'] is not None]
                success_count = sum(1 for r in completed if r['success'])
                success_rate = success_count / len(completed) * 100 if completed else 0
                
                self.get_logger().info(
                    f'📊 结果: {"✅成功" if self.last_success else "❌失败"} | '
                    f'当前成功率: {success_rate:.1f}% ({success_count}/{len(completed)})'
                )
            else:
                self.get_logger().warn(f'⏰ 未收到结果，标记为失败')
                self.results[-1]['success'] = False
                self.save_results()
            
        except Exception as e:
            self.get_logger().error(f'处理失败: {e}')
    
    def wait_for_result(self, timeout=60.0):
        """等待抓取结果"""
        start = time.time()
        
        while time.time() - start < timeout:
            rclpy.spin_once(self, timeout_sec=0.05)
            if self.result_received:
                return
        
        self.get_logger().warn(f'⏰ 等待结果超时')
    
    def generate_grasp(self, points, frame_id):
        """根据策略和分类结果生成抓取位姿"""
        center = np.mean(points, axis=0)
        pose = PoseStamped()
        pose.header.frame_id = frame_id
        
        # ========== 分类引导抓取 ==========
        if self.current_class == "cup":
            # 杯子：抓杯柄位置（偏移）
            pose.pose.position.x = float(center[0] + 0.05)
            pose.pose.position.y = float(center[1])
            pose.pose.position.z = float(center[2] + 0.12)
            pose.pose.orientation.w = 1.0
            self.get_logger().info(f'🍵 杯子策略：抓杯柄')
            
        elif self.current_class == "bowl":
            # 碗：抓边缘
            pose.pose.position.x = float(center[0] + 0.04)
            pose.pose.position.y = float(center[1])
            pose.pose.position.z = float(center[2] + 0.08)
            pose.pose.orientation.w = 1.0
            self.get_logger().info(f'🥣 碗策略：抓边缘')
            
        elif self.current_class == "bottle":
            # 瓶子：抓瓶身
            pose.pose.position.x = float(center[0])
            pose.pose.position.y = float(center[1])
            pose.pose.position.z = float(center[2] + 0.10)
            pose.pose.orientation.w = 1.0
            self.get_logger().info(f'🧴 瓶子策略：抓瓶身')
            
        else:
            # 默认：使用原策略（centroid/normal/random）
            if self.strategy == 'centroid':
                pose.pose.position.x = float(center[0])
                pose.pose.position.y = float(center[1])
                pose.pose.position.z = float(center[2] + 0.15)
                pose.pose.orientation.w = 1.0
                
            elif self.strategy == 'normal':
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
                
                pose.pose.position.x = float(center[0])
                pose.pose.position.y = float(center[1])
                pose.pose.position.z = float(center[2] + 0.15)
                pose.pose.orientation.x = 0.0
                pose.pose.orientation.y = math.sin(angle/2)
                pose.pose.orientation.z = 0.0
                pose.pose.orientation.w = math.cos(angle/2)
                
            elif self.strategy == 'random':
                pose.pose.position.x = float(center[0] + np.random.uniform(-0.1, 0.1))
                pose.pose.position.y = float(center[1] + np.random.uniform(-0.1, 0.1))
                pose.pose.position.z = float(center[2] + np.random.uniform(0.1, 0.2))
                pose.pose.orientation.w = 1.0
            
            self.get_logger().info(f'📌 默认策略：{self.strategy}')
        
        return pose
    
    def result_callback(self, msg):
        """接收抓取结果回调"""
        self.result_received = True
        self.last_success = (msg.data == 1)
    
    def pointcloud_to_numpy(self, msg):
        """ROS 点云转 numpy"""
        points = pc2.read_points(msg, skip_nans=True, field_names=("x", "y", "z"))
        return np.array([[p[0], p[1], p[2]] for p in points], dtype=np.float32)
    
    def save_results(self):
        """保存实验结果"""
        completed = [r for r in self.results if r['success'] is not None]
        success_count = sum(1 for r in completed if r['success'])
        
        summary = {
            'experiment_id': self.experiment_id,
            'strategy': self.strategy,
            'total_trials': self.trial_count,
            'completed_trials': len(completed),
            'success_count': success_count,
            'success_rate': success_count / len(completed) if completed else 0,
            'avg_gen_time_ms': np.mean([r['gen_time_ms'] for r in self.results]) if self.results else 0,
            'results': self.results
        }
        
        json_file = os.path.join(self.experiment_dir, f'{self.strategy}_results.json')
        with open(json_file, 'w') as f:
            json.dump(summary, f, indent=2)
        
        csv_file = os.path.join(self.experiment_dir, f'{self.strategy}_results.csv')
        with open(csv_file, 'w') as f:
            f.write('trial_id,success,object_class,gen_time_ms,x,y,z\n')
            for r in self.results:
                if r['success'] is not None:
                    pos = r['grasp_position']
                    f.write(f"{r['trial_id']},{1 if r['success'] else 0},{r['object_class']},{r['gen_time_ms']:.1f},{pos['x']:.3f},{pos['y']:.3f},{pos['z']:.3f}\n")
    
    def finish_experiment(self):
        """完成实验"""
        completed = [r for r in self.results if r['success'] is not None]
        success_count = sum(1 for r in completed if r['success'])
        
        self.get_logger().info('=' * 50)
        self.get_logger().info(f'✅ 实验完成！')
        self.get_logger().info(f'   策略: {self.strategy}')
        self.get_logger().info(f'   总次数: {self.trial_count}')
        self.get_logger().info(f'   成功次数: {success_count}')
        self.get_logger().info(f'   成功率: {success_count/self.trial_count*100:.1f}%')
        self.get_logger().info(f'   平均生成时间: {np.mean([r["gen_time_ms"] for r in self.results]):.1f}ms')
        self.get_logger().info(f'   日志目录: {self.experiment_dir}')
        self.get_logger().info('=' * 50)
        
        self.save_results()
        rclpy.shutdown()

def main(args=None):
    rclpy.init(args=args)
    node = GraspExperiment()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info('用户中断')
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()