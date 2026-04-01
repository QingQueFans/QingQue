#!/usr/bin/env python3
import numpy as np
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import PointCloud2
from std_msgs.msg import String
import sensor_msgs_py.point_cloud2 as pc2
import torch
import sys
import os

sys.path.append('/home/qingque_love_fuxuan/clean_ws/src/Pointnet_Pointnet2_pytorch/models')
sys.path.append('/home/qingque_love_fuxuan/clean_ws/src/Pointnet_Pointnet2_pytorch')
from models.pointnet2_cls_ssg import get_model

CLASS_NAMES = [
    'airplane', 'bathtub', 'bed', 'bench', 'bookshelf',
    'bottle', 'bowl', 'car', 'chair', 'cone', 'cup', 'curtain',
    'desk', 'door', 'dresser', 'flower_pot', 'glass_box', 'guitar',
    'keyboard', 'lamp', 'laptop', 'mantel', 'monitor', 'night_stand',
    'person', 'piano', 'plant', 'radio', 'range_hood', 'sink',
    'sofa', 'stairs', 'stool', 'table', 'tent', 'toilet',
    'tv_stand', 'vase', 'wardrobe', 'xbox'
]

class GazeboClassifier(Node):
    def __init__(self):
        super().__init__('gazebo_classifier')
        
        # 订阅点云
        self.sub = self.create_subscription(
            PointCloud2,
            '/camera/points',
            self.cloud_callback,
            10
        )
        
        # 发布分类结果
        self.class_pub = self.create_publisher(String, '/object_class', 10)
        
        # 加载模型
        model_path = '/home/qingque_love_fuxuan/clean_ws/src/Pointnet_Pointnet2_pytorch/log/classification/full_train/checkpoints/best_model.pth'
        self.model = get_model(num_class=40, normal_channel=False)
        
        if os.path.exists(model_path):
            checkpoint = torch.load(model_path, map_location='cpu', weights_only=False)
            if 'model_state_dict' in checkpoint:
                self.model.load_state_dict(checkpoint['model_state_dict'])
            else:
                self.model.load_state_dict(checkpoint)
            self.model.eval()
            self.get_logger().info(f'✅ 分类模型加载成功')
        else:
            self.get_logger().error(f'❌ 模型不存在')
            self.model = None
        
        self.get_logger().info('📷 等待点云...')
    
    def cloud_callback(self, msg):
        if self.model is None:
            return
        
        try:
            # 读取点云
            points = pc2.read_points(msg, skip_nans=True, field_names=("x", "y", "z"))
            points = np.array([[p[0], p[1], p[2]] for p in points], dtype=np.float32)
            
            if len(points) < 100:
                return
            
            # 采样到 1024 点
            if len(points) > 1024:
                idx = np.random.choice(len(points), 1024, replace=False)
                points = points[idx]
            else:
                idx = np.random.choice(len(points), 1024, replace=True)
                points = points[idx]
            
            # 归一化
            center = np.mean(points, axis=0)
            points = points - center
            
            # 转换为 tensor
            points_tensor = torch.from_numpy(points).float().transpose(0, 1).unsqueeze(0)
            
            # 推理
            with torch.no_grad():
                pred, _ = self.model(points_tensor)
                pred_class = torch.argmax(pred, dim=1).item()
            
            class_name = CLASS_NAMES[pred_class] if pred_class < len(CLASS_NAMES) else f'class_{pred_class}'
            
            # 发布分类结果
            self.class_pub.publish(String(data=class_name))
            self.get_logger().info(f'🎯 发布分类: {class_name}')
            
        except Exception as e:
            self.get_logger().error(f'处理失败: {e}')

def main(args=None):
    rclpy.init(args=args)
    node = GazeboClassifier()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()