#!/bin/bash
# 运行 first_grasp 任务

echo "=========================================="
echo "设置环境变量..."
echo "=========================================="

# 加载 ROS2
source /opt/ros/humble/setup.bash

# 添加 conda torch 路径
export PYTHONPATH=/home/qingque_love_fuxuan/miniconda3/envs/pointnet2/lib/python3.8/site-packages:$PYTHONPATH

# 添加 PointNet++ 项目路径
export PYTHONPATH=/home/qingque_love_fuxuan/clean_ws/src/Pointnet_Pointnet2_pytorch:$PYTHONPATH
export PYTHONPATH=/home/qingque_love_fuxuan/clean_ws/src/Pointnet_Pointnet2_pytorch/models:$PYTHONPATH

# 添加项目路径
cd ~/clean_ws/src/pointnet_learning
export PYTHONPATH=$PWD/src:$PYTHONPATH

echo "✅ 环境变量已设置"
echo "   PYTHONPATH: $PYTHONPATH"
echo ""

echo "=========================================="
echo "运行 first_grasp 任务..."
echo "=========================================="

# 运行
python3 scripts/first_grasp.py

echo ""
echo "=========================================="
echo "任务完成"
echo "=========================================="