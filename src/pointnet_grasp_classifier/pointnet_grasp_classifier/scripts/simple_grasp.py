#!/usr/bin/env python3
"""
简单抓取生成器 - 从点云质心生成抓取位姿
订阅 /object_points，发布 /grasp_pose
带实验记录功能
"""
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import PointCloud2
from geometry_msgs.msg import PoseStamped
from std_msgs.msg import Int32
import sensor_msgs_py.point_cloud2 as pc2
import numpy as np
import json
import os
import time
from datetime import datetime

class SimpleGraspGenerator(Node):
    def __init__(self):
        super().__init__('simple_grasp_generator')
        
        # 订阅物体点云
        self.sub = self.create_subscription(
            PointCloud2,
            '/object_points',
            self.cloud_callback,
            10
        )
        
        # 发布抓取位姿
        self.pub = self.create_publisher(PoseStamped, '/grasp_pose', 10)
        
        # 订阅抓取结果
        self.result_sub = self.create_subscription(
            Int32,
            '/grasp_result',
            self.result_callback,
            10
        )
        
        # 实验参数
        self.declare_parameter('num_trials', 50)
        self.num_trials = self.get_parameter('num_trials').value
        
        # 实验记录
        self.trial_count = 0
        self.results = []
        self.result_received = False
        self.last_success = False
        
        # 创建日志目录
        self.log_dir = os.path.expanduser('~/clean_ws/experiment_results')
        os.makedirs(self.log_dir, exist_ok=True)
        self.experiment_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_centroid_simple"
        self.experiment_dir = os.path.join(self.log_dir, self.experiment_id)
        os.makedirs(self.experiment_dir, exist_ok=True)
        
        # 保存配置
        self.save_config()
        
        self.get_logger().info('=' * 50)
        self.get_logger().info(f'📊 简单抓取实验启动（质心）')
        self.get_logger().info(f'   目标次数: {self.num_trials}')
        self.get_logger().info(f'   日志目录: {self.experiment_dir}')
        self.get_logger().info('=' * 50)
    
    def save_config(self):
        """保存实验配置"""
        config = {
            'experiment_id': self.experiment_id,
            'strategy': 'centroid_simple',
            'num_trials': self.num_trials,
            'timestamp': datetime.now().isoformat(),
            'description': '简单质心抓取（无法向量）'
        }
        config_file = os.path.join(self.experiment_dir, 'config.json')
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=2)
    
    def cloud_callback(self, msg):
        if self.trial_count >= self.num_trials:
            self.finish_experiment()
            return
        
        try:
            # 提取点云坐标
            points = pc2.read_points(msg, skip_nans=True, field_names=("x", "y", "z"))
            points = np.array([[p[0], p[1], p[2]] for p in points], dtype=np.float32)
            
            if len(points) < 50:
                return
            
            self.trial_count += 1
            start_time = datetime.now()
            
            # 计算质心
            center = np.mean(points, axis=0)
            
            # 生成抓取位姿
            pose = PoseStamped()
            pose.header = msg.header
            pose.pose.position.x = float(center[0])
            pose.pose.position.y = float(center[1])
            pose.pose.position.z = float(center[2] + 0.15)  # 抬高到 0.15m
            pose.pose.orientation.w = 1.0
            
            # 计算生成时间
            gen_time_ms = (datetime.now() - start_time).total_seconds() * 1000
            
            # 记录实验数据
            result_entry = {
                'trial_id': self.trial_count,
                'strategy': 'centroid_simple',
                'grasp_position': {
                    'x': pose.pose.position.x,
                    'y': pose.pose.position.y,
                    'z': pose.pose.position.z
                },
                'points_count': len(points),
                'gen_time_ms': gen_time_ms,
                'timestamp': datetime.now().isoformat(),
                'success': None
            }
            self.results.append(result_entry)
            
            # 重置标记
            self.result_received = False
            
            # 发布抓取位姿
            self.pub.publish(pose)
            
            self.get_logger().info(
                f'[{self.trial_count}/{self.num_trials}] 发布抓取位姿: '
                f'({center[0]:.3f}, {center[1]:.3f}, {center[2]:.3f})，等待执行结果...'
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
    
    def result_callback(self, msg):
        """接收抓取结果回调"""
        self.result_received = True
        self.last_success = (msg.data == 1)
    
    def save_results(self):
        """保存实验结果"""
        completed = [r for r in self.results if r['success'] is not None]
        success_count = sum(1 for r in completed if r['success'])
        
        summary = {
            'experiment_id': self.experiment_id,
            'strategy': 'centroid_simple',
            'total_trials': self.trial_count,
            'completed_trials': len(completed),
            'success_count': success_count,
            'success_rate': success_count / len(completed) if completed else 0,
            'avg_gen_time_ms': np.mean([r['gen_time_ms'] for r in self.results]) if self.results else 0,
            'timestamp': datetime.now().isoformat(),
            'results': self.results
        }
        
        json_file = os.path.join(self.experiment_dir, 'centroid_simple_results.json')
        with open(json_file, 'w') as f:
            json.dump(summary, f, indent=2)
        
        csv_file = os.path.join(self.experiment_dir, 'centroid_simple_results.csv')
        with open(csv_file, 'w') as f:
            f.write('trial_id,success,gen_time_ms,x,y,z\n')
            for r in self.results:
                if r['success'] is not None:
                    pos = r['grasp_position']
                    f.write(f"{r['trial_id']},{1 if r['success'] else 0},{r['gen_time_ms']:.1f},{pos['x']:.3f},{pos['y']:.3f},{pos['z']:.3f}\n")
    
    def finish_experiment(self):
        """完成实验"""
        completed = [r for r in self.results if r['success'] is not None]
        success_count = sum(1 for r in completed if r['success'])
        
        self.get_logger().info('=' * 50)
        self.get_logger().info(f'✅ 实验完成！')
        self.get_logger().info(f'   策略: centroid_simple')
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
    node = SimpleGraspGenerator()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info('用户中断')
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()