#!/usr/bin/env python3
"""测试 PointNet++ 在 YCB 点云上的分类"""
import numpy as np
import torch
import sys
import os
import open3d as o3d

sys.path.append('/home/qingque_love_fuxuan/clean_ws/src/Pointnet_Pointnet2_pytorch/models')
from pointnet2_cls_ssg import get_model

CLASS_NAMES = [
    'airplane', 'bathtub', 'bed', 'bench', 'bookshelf',
    'bottle', 'bowl', 'car', 'chair', 'cone', 'cup', 'curtain',
    'desk', 'door', 'dresser', 'flower_pot', 'glass_box', 'guitar',
    'keyboard', 'lamp', 'laptop', 'mantel', 'monitor', 'night_stand',
    'person', 'piano', 'plant', 'radio', 'range_hood', 'sink',
    'sofa', 'stairs', 'stool', 'table', 'tent', 'toilet',
    'tv_stand', 'vase', 'wardrobe', 'xbox'
]

def load_point_cloud(filepath):
    pcd = o3d.io.read_point_cloud(filepath)
    points = np.asarray(pcd.points)
    return points

def classify_point_cloud(points, model):
    if len(points) > 1024:
        idx = np.random.choice(len(points), 1024, replace=False)
        points = points[idx]
    else:
        idx = np.random.choice(len(points), 1024, replace=True)
        points = points[idx]
    
    center = np.mean(points, axis=0)
    points = points - center
    points = torch.from_numpy(points).float().transpose(0, 1).unsqueeze(0)
    
    with torch.no_grad():
        pred, _ = model(points)
        pred_class = torch.argmax(pred, dim=1).item()
    
    return pred_class

def main():
    model_path = '/home/qingque_love_fuxuan/clean_ws/src/Pointnet_Pointnet2_pytorch/log/classification/full_train/checkpoints/best_model.pth'
    model = get_model(num_class=40, normal_channel=False)
    
    if os.path.exists(model_path):
        checkpoint = torch.load(model_path, map_location='cpu', weights_only=False)
        if 'model_state_dict' in checkpoint:
            model.load_state_dict(checkpoint['model_state_dict'])
        else:
            model.load_state_dict(checkpoint)
        model.eval()
        print(f'✅ 模型加载成功')
    else:
        print(f'❌ 模型不存在: {model_path}')
        return
    
    ycb_dir = '/home/qingque_love_fuxuan/clean_ws/src/YCB_pointclouds'
    
    # 测试三个代表性物体
    test_objects = [
        ('003_cracker_box', 'google_16k/nontextured.ply'),
        ('004_sugar_box', 'google_16k/nontextured.ply'),
        ('005_tomato_soup_can', 'google_16k/nontextured.ply')
    ]
    
    for obj_name, ply_path in test_objects:
        filepath = os.path.join(ycb_dir, obj_name, ply_path)
        if os.path.exists(filepath):
            points = load_point_cloud(filepath)
            pred_class = classify_point_cloud(points, model)
            print(f'{obj_name}: 识别为 {CLASS_NAMES[pred_class]} (类别 {pred_class})')
        else:
            print(f'{obj_name}: 文件不存在 - {filepath}')

if __name__ == '__main__':
    main()
