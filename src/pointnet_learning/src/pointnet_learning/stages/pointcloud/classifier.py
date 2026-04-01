#!/usr/bin/env python3
"""
点云分类 Stage
使用 PointNet++ 分类模型，识别物体类型
"""
import numpy as np
import torch
import sys
import os
from typing import Dict, Any

from ..base import Stage


class PointCloudClassifier(Stage):
    """点云分类 Stage"""
    
    DEFAULT_CLASS_NAMES = [
        'airplane', 'bathtub', 'bed', 'bench', 'bookshelf',
        'bottle', 'bowl', 'car', 'chair', 'cone', 'cup', 'curtain',
        'desk', 'door', 'dresser', 'flower_pot', 'glass_box', 'guitar',
        'keyboard', 'lamp', 'laptop', 'mantel', 'monitor', 'night_stand',
        'person', 'piano', 'plant', 'radio', 'range_hood', 'sink',
        'sofa', 'stairs', 'stool', 'table', 'tent', 'toilet',
        'tv_stand', 'vase', 'wardrobe', 'xbox'
    ]
    
    def __init__(
        self,
        model_path: str = None,
        num_classes: int = 40,
        class_names: list = None,
        sample_points: int = 1024
    ):
        super().__init__(name="pointcloud_classifier")
        
        if model_path is None:
            model_path = os.path.expanduser(
                '~/clean_ws/src/Pointnet_Pointnet2_pytorch/log/classification/full_train/checkpoints/best_model.pth'
            )
        
        self.model_path = model_path
        self.num_classes = num_classes
        self.sample_points = sample_points
        self.class_names = class_names or self.DEFAULT_CLASS_NAMES
        self.model = None
        
        self._load_model()
    
    def _load_model(self):
        try:
            sys.path.append('/home/qingque_love_fuxuan/clean_ws/src/Pointnet_Pointnet2_pytorch')
            from models.pointnet2_cls_ssg import get_model
            
            self.model = get_model(num_class=self.num_classes, normal_channel=False)
            
            if os.path.exists(self.model_path):
                checkpoint = torch.load(self.model_path, map_location='cpu', weights_only=False)
                if 'model_state_dict' in checkpoint:
                    self.model.load_state_dict(checkpoint['model_state_dict'])
                else:
                    self.model.load_state_dict(checkpoint)
                self.model.eval()
                self.model.cpu()
                print(f"[{self.name}] ✅ 分类模型加载成功")
            else:
                self.error_message = f"分类模型不存在: {self.model_path}"
                print(f"[{self.name}] ❌ {self.error_message}")
                
        except Exception as e:
            self.error_message = f"加载分类模型失败: {e}"
            print(f"[{self.name}] ❌ {self.error_message}")
    
    def execute(self, context: Dict[str, Any]) -> bool:
        # 获取 logger
        logger = context.get('logger')
        if logger:
            self.set_logger(logger)
        
        if self.model is None:
            self._log_error("分类模型未加载")
            self.error_message = "分类模型未加载"
            return False
        
        # 获取点云
        points = context.get('object_points')
        if points is None:
            points = context.get('pointcloud')
        
        if points is None or len(points) < 10:
            self._log_error("点云数据不足")
            self.error_message = "点云数据不足"
            return False
        
        self._log_info(f"开始分类，输入点数: {len(points)}")
        
        try:
            # 采样
            if len(points) > self.sample_points:
                idx = np.random.choice(len(points), self.sample_points, replace=False)
                points_sampled = points[idx]
            else:
                idx = np.random.choice(len(points), self.sample_points, replace=True)
                points_sampled = points[idx]
            
            # 归一化
            center = np.mean(points_sampled, axis=0)
            points_normalized = points_sampled - center
            
            # 转换为 tensor
            points_tensor = torch.from_numpy(points_normalized).float()
            points_tensor = points_tensor.transpose(0, 1).unsqueeze(0)
            
            # 推理
            with torch.no_grad():
                pred, _ = self.model(points_tensor)
                pred_class = torch.argmax(pred, dim=1).item()
            
            class_name = self.class_names[pred_class] if pred_class < len(self.class_names) else f'class_{pred_class}'
            confidence = torch.softmax(pred, dim=1)[0][pred_class].item()
            
            # 存储到 context
            context['object_class'] = class_name
            context['object_class_id'] = pred_class
            context['classification_confidence'] = confidence
            
            self._log_data("物体类别", class_name)
            self._log_data("置信度", f"{confidence:.3f}")
            self._log_success(f"分类完成: {class_name} ({confidence:.1%})")
            
            self.success = True
            return True
            
        except Exception as e:
            self._log_error(f"分类失败: {e}")
            self.error_message = str(e)
            return False