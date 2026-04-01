#!/usr/bin/env python3
import numpy as np
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import PointCloud2, PointField
import struct

class CloudSimulator(Node):
    def __init__(self):
        super().__init__('cloud_simulator')
        self.pub = self.create_publisher(PointCloud2, '/camera/depth/points', 10)
        
        # 生成随机点云（模拟物体）
        np.random.seed(42)
        points = np.random.randn(1000, 3).astype(np.float32)
        points[:, 2] = np.abs(points[:, 2])  # 让点在平面上方
        self.points = points
        
        self.timer = self.create_timer(2.0, self.publish_cloud)
        self.get_logger().info('📷 模拟点云发布器已启动')
    
    def publish_cloud(self):
        msg = PointCloud2()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'world'
        msg.height = 1
        msg.width = len(self.points)
        msg.is_bigendian = False
        msg.is_dense = True
        msg.fields = [
            PointField(name='x', offset=0, datatype=PointField.FLOAT32, count=1),
            PointField(name='y', offset=4, datatype=PointField.FLOAT32, count=1),
            PointField(name='z', offset=8, datatype=PointField.FLOAT32, count=1),
        ]
        msg.point_step = 12
        msg.row_step = msg.point_step * msg.width
        msg.data = self.points.tobytes()
        self.pub.publish(msg)
        self.get_logger().info(f'📤 发布点云: {len(self.points)} 个点')

def main():
    rclpy.init()
    node = CloudSimulator()
    rclpy.spin(node)

if __name__ == '__main__':
    main()
