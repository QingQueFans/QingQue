#!/usr/bin/env python3
"""
点云分割 Stage
使用 PointNet++ 分割模型，从点云中提取物体点云
"""
import numpy as np
import torch
import sys
import os
from typing import Dict, Any, Optional

from ..base import Stage


class PointCloudSegmenter(Stage):
    """点云分割 Stage"""
    
    def __init__(
        self,
        model_path: str = None,
        num_classes: int = 4,
        object_label: int = 1,
        sample_points: int = 1024
    ):
        super().__init__(name="pointcloud_segmenter")
        
        if model_path is None:
            model_path = os.path.expanduser(
                '~/clean_ws/src/Pointnet_Pointnet2_pytorch/log/segmentation/ycb_seg/best_model.pth'
            )
        
        self.model_path = model_path
        self.num_classes = num_classes
        self.object_label = object_label
        self.sample_points = sample_points
        self.model = None
        
        self._load_model()
    
    def _load_model(self):
        try:
            sys.path.append('/home/qingque_love_fuxuan/clean_ws/src/Pointnet_Pointnet2_pytorch')
            from models.pointnet2_sem_seg import get_model
            
            self.model = get_model(num_classes=self.num_classes)
            
            if os.path.exists(self.model_path):
                checkpoint = torch.load(self.model_path, map_location='cpu', weights_only=False)
                if 'model_state_dict' in checkpoint:
                    self.model.load_state_dict(checkpoint['model_state_dict'])
                else:
                    self.model.load_state_dict(checkpoint)
                self.model.eval()
                self.model.cpu()
                print(f"[{self.name}] ✅ 分割模型加载成功")
            else:
                self.error_message = f"分割模型不存在: {self.model_path}"
                print(f"[{self.name}] ❌ {self.error_message}")
                
        except Exception as e:
            self.error_message = f"加载分割模型失败: {e}"
            print(f"[{self.name}] ❌ {self.error_message}")
    
    def execute(self, context: Dict[str, Any]) -> bool:
        # 获取 logger
        logger = context.get('logger')
        if logger:
            self.set_logger(logger)
        
        if self.model is None:
            self._log_error("分割模型未加载")
            self.error_message = "分割模型未加载"
            return False
        
        points = context.get('pointcloud')
        if points is None or len(points) < 10:
            self._log_error("点云数据不足")
            self.error_message = "点云数据不足"
            return False
        
        self._log_info(f"开始分割，输入点数: {len(points)}")
        
        try:
            # 采样
            points_sampled = self._sample_points(points)
            
            # 归一化
            center = np.mean(points_sampled, axis=0)
            points_normalized = points_sampled - center
            
            # 转换为 tensor
            points_tensor = torch.from_numpy(points_normalized).float()
            points_tensor = points_tensor.transpose(0, 1).unsqueeze(0).cpu()
            
            # 推理
            with torch.no_grad():
                pred, _ = self.model(points_tensor)
                pred_labels = torch.argmax(pred, dim=2).squeeze().cpu().numpy()
            
            # 提取物体点云
            object_mask = pred_labels == self.object_label
            object_points = points_sampled[object_mask]
            object_points = object_points + center
            
            # 存储到 context
            context['object_points'] = object_points
            context['segmentation_labels'] = pred_labels
            context['segmentation_center'] = center
            
            self._log_data("物体点数", len(object_points))
            self._log_success(f"分割完成，物体点数: {len(object_points)}/{len(points_sampled)}")
            
            self.success = True
            return True
            
        except Exception as e:
            self._log_error(f"分割失败: {e}")
            self.error_message = str(e)
            return False
    
    def _sample_points(self, points: np.ndarray) -> np.ndarray:
        if len(points) > self.sample_points:
            idx = np.random.choice(len(points), self.sample_points, replace=False)
            return points[idx]
        else:
            idx = np.random.choice(len(points), self.sample_points, replace=True)
            return points[idx]