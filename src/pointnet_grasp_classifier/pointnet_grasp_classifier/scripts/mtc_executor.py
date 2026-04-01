#!/usr/bin/env python3
"""
MTC 执行节点：订阅 /grasp_pose，调用 MTC 服务执行抓取
"""
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import PoseStamped
import subprocess
import threading

class MTCExecutor(Node):
    def __init__(self):
        super().__init__('mtc_executor')
        self.sub = self.create_subscription(
            PoseStamped,
            '/grasp_pose',
            self.grasp_callback,
            10
        )
        self.get_logger().info('MTC 执行器已启动，等待抓取位姿...')
        self.current_pose = None
    
    def grasp_callback(self, msg):
        self.current_pose = msg
        self.get_logger().info(f'收到抓取位姿: ({msg.pose.position.x:.3f}, {msg.pose.position.y:.3f}, {msg.pose.position.z:.3f})')
        
        # 启动 MTC demo 并传入位姿
        cmd = [
            'ros2', 'launch', 'moveit_task_constructor_demo', 'run.launch.py',
            'exe:=pick_place_demo',
            'execute:=true',
            f'grasp_x:={msg.pose.position.x}',
            f'grasp_y:={msg.pose.position.y}',
            f'grasp_z:={msg.pose.position.z}',
            f'grasp_qx:={msg.pose.orientation.x}',
            f'grasp_qy:={msg.pose.orientation.y}',
            f'grasp_qz:={msg.pose.orientation.z}',
            f'grasp_qw:={msg.pose.orientation.w}'
        ]
        
        self.get_logger().info('启动 MTC 规划...')
        subprocess.Popen(cmd)

def main(args=None):
    rclpy.init(args=args)
    node = MTCExecutor()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
