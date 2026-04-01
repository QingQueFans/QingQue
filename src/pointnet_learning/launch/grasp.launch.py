#!/usr/bin/env python3
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        # Gazebo 服务器
        Node(
            package='gazebo_ros',
            executable='gzserver',
            arguments=['/home/qingque_love_fuxuan/clean_ws/src/simple.world'],
            output='screen'
        ),
        
        # ROS-Gazebo 桥接
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            arguments=['/camera/points@sensor_msgs/msg/PointCloud2[gz.msgs.PointCloudPacked'],
            output='screen'
        ),
        
        # 静态 TF
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            arguments=['0.8', '0', '0.6', '-1.5708', '0', '-1.5708', 'world', 'camera_link_optical'],
            output='screen'
        ),
        
        # 你的抓取节点
        Node(
            package='pointnet_learning',
            executable='first_grasp.py',
            output='screen'
        ),
    ])