#!/usr/bin/env python3
"""
Gazebo 点云分割器 - 使用 PointNet++ 分割模型
提取物体点云并发布
"""
import numpy as np
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import PointCloud2, PointField
import sensor_msgs_py.point_cloud2 as pc2
import torch
import sys
import os
import struct

sys.path.append('/home/qingque_love_fuxuan/clean_ws/src/Pointnet_Pointnet2_pytorch')
from models.pointnet2_sem_seg import get_model

class GazeboSegmenter(Node):
    def __init__(self):
        super().__init__('gazebo_segmenter')
        
        # 订阅原始点云
        self.sub = self.create_subscription(
            PointCloud2,
            '/camera/points',
            self.cloud_callback,
            10
        )
        
        # 发布分割后的物体点云
        self.pub = self.create_publisher(
            PointCloud2,
            '/object_points',
            10
        )
        
        # 加载分割模型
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
            self.get_logger().info(f'✅ 分割模型加载成功')
        else:
            self.get_logger().error(f'❌ 模型不存在: {model_path}')
            self.model = None
        
        self.get_logger().info('📷 等待 Gazebo 点云...')
    
    def publish_cloud(self, points, frame_id):
        """发布点云"""
        msg = PointCloud2()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = frame_id
        msg.height = 1
        msg.width = len(points)
        msg.is_bigendian = False
        msg.is_dense = True
        msg.fields = [
            PointField(name='x', offset=0, datatype=PointField.FLOAT32, count=1),
            PointField(name='y', offset=4, datatype=PointField.FLOAT32, count=1),
            PointField(name='z', offset=8, datatype=PointField.FLOAT32, count=1),
        ]
        msg.point_step = 12
        msg.row_step = msg.point_step * msg.width
        msg.data = points.astype(np.float32).tobytes()
        self.pub.publish(msg)
    
    def cloud_callback(self, msg):
        try:
            # 提取坐标
            points_list = pc2.read_points(msg, skip_nans=True, field_names=("x", "y", "z"))
            points = np.array([[p[0], p[1], p[2]] for p in points_list], dtype=np.float32)
            
            if len(points) < 100 or self.model is None:
                return
            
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
            
            # 提取标签为 1 的物体点云（物体类别）
            object_mask = pred_labels == 1
            object_points = points_sampled[object_mask]
            
            # 恢复到原始位置
            object_points = object_points + center
            
            # 统计
            self.get_logger().info(f'📊 物体点数: {len(object_points)} / {len(points_sampled)}')
            
            # 发布物体点云
            if len(object_points) > 10:
                self.publish_cloud(object_points, msg.header.frame_id)
                self.get_logger().info(f'📤 发布物体点云: {len(object_points)} 个点')
            
        except Exception as e:
            self.get_logger().error(f'处理失败: {e}')

def main(args=None):
    rclpy.init(args=args)
    node = GazeboSegmenter()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
