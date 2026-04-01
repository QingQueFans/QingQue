#!/usr/bin/env python3
from launch import LaunchDescription
from launch.actions import ExecuteProcess
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        # 启动 Gazebo 服务器（加载 6 相机世界）
        ExecuteProcess(
            cmd=['/usr/bin/gzserver', '/home/qingque_love_fuxuan/clean_ws/src/pointnet_bringup/worlds/six_cameras.world', '--verbose'],
            output='screen'
        ),
        
        # 启动 Gazebo 图形界面
        ExecuteProcess(
            cmd=['gzclient'],
            output='screen'
        ),
        
        # ========== 桥接 6 个相机的点云话题 ==========
        Node(package='ros_gz_bridge', executable='parameter_bridge',
             arguments=['/camera/front/points@sensor_msgs/msg/PointCloud2[gz.msgs.PointCloudPacked'],
             output='screen'),
        Node(package='ros_gz_bridge', executable='parameter_bridge',
             arguments=['/camera/back/points@sensor_msgs/msg/PointCloud2[gz.msgs.PointCloudPacked'],
             output='screen'),
        Node(package='ros_gz_bridge', executable='parameter_bridge',
             arguments=['/camera/left/points@sensor_msgs/msg/PointCloud2[gz.msgs.PointCloudPacked'],
             output='screen'),
        Node(package='ros_gz_bridge', executable='parameter_bridge',
             arguments=['/camera/right/points@sensor_msgs/msg/PointCloud2[gz.msgs.PointCloudPacked'],
             output='screen'),
        Node(package='ros_gz_bridge', executable='parameter_bridge',
             arguments=['/camera/up/points@sensor_msgs/msg/PointCloud2[gz.msgs.PointCloudPacked'],
             output='screen'),
        Node(package='ros_gz_bridge', executable='parameter_bridge',
             arguments=['/camera/down/points@sensor_msgs/msg/PointCloud2[gz.msgs.PointCloudPacked'],
             output='screen'),
        
        # ========== 静态 TF：6 个相机 ==========
        # 前相机
        Node(package='tf2_ros', executable='static_transform_publisher',
             arguments=['1', '0', '0', '-1.5708', '0', '1.5708', 'world', 'camera_front_link_optical'],
             output='screen'),
        # 后相机
        Node(package='tf2_ros', executable='static_transform_publisher',
             arguments=['-1', '0', '0', '-1.5708', '0', '-1.5708', 'world', 'camera_back_link_optical'],
             output='screen'),
        # 左相机
        Node(package='tf2_ros', executable='static_transform_publisher',
             arguments=['0', '1', '0', '-1.5708', '1.5708', '0', 'world', 'camera_left_link_optical'],
             output='screen'),
        # 右相机
        Node(package='tf2_ros', executable='static_transform_publisher',
             arguments=['0', '-1', '0', '-1.5708', '-1.5708', '0', 'world', 'camera_right_link_optical'],
             output='screen'),
        # 上相机
        Node(package='tf2_ros', executable='static_transform_publisher',
             arguments=['0', '0', '1', '-1.5708', '0', '3.1416', 'world', 'camera_up_link_optical'],
             output='screen'),
        # 下相机
        Node(package='tf2_ros', executable='static_transform_publisher',
             arguments=['0', '0', '-1', '-1.5708', '0', '0', 'world', 'camera_down_link_optical'],
             output='screen'),
    ])