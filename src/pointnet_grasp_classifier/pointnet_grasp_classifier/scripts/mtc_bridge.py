#!/usr/bin/env python3
"""
桥接节点：订阅 /grasp_pose，调用 MTC demo 的服务
"""
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import PoseStamped
from std_srvs.srv import Trigger
import subprocess
import threading

class MTCBridge(Node):
    def __init__(self):
        super().__init__('mtc_bridge')
        self.sub = self.create_subscription(
            PoseStamped,
            '/grasp_pose',
            self.grasp_callback,
            10
        )
        self.get_logger().info('MTC 桥接节点已启动')
        self.current_grasp = None
    
    def grasp_callback(self, msg):
        self.current_grasp = msg
        self.get_logger().info(f'收到抓取位姿: ({msg.pose.position.x:.3f}, {msg.pose.position.y:.3f}, {msg.pose.position.z:.3f})')
        
        # 启动 MTC demo（后台运行）
        if not hasattr(self, '_mtc_process'):
            self._mtc_process = subprocess.Popen(
                ['ros2', 'launch', 'moveit_task_constructor_demo', 'run.launch.py', 'exe:=pick_place_demo'],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            self.get_logger().info('MTC demo 已启动')

def main(args=None):
    rclpy.init(args=args)
    node = MTCBridge()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
