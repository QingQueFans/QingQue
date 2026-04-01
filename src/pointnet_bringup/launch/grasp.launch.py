from launch import LaunchDescription
from launch.actions import ExecuteProcess
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        # 启动 Gazebo
        ExecuteProcess(
            cmd=['/usr/bin/gzserver', '/home/qingque_love_fuxuan/clean_ws/src/pointnet_bringup/worlds/simple.world', '--verbose'],
            output='screen'
        ),
        
        # 启动 Gazebo 图形界面
        ExecuteProcess(
            cmd=['gzclient'],
            output='screen'
        ),
        
        # 桥接相机1
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            arguments=['/camera/points@sensor_msgs/msg/PointCloud2[gz.msgs.PointCloudPacked'],
            output='screen'
        ),
        
        # 桥接相机2
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            arguments=['/camera2/points@sensor_msgs/msg/PointCloud2[gz.msgs.PointCloudPacked'],
            output='screen'
        ),
        
        # 静态 TF（相机1）
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            arguments=['0.8', '0', '0.6', '-1.5708', '0', '-1.5708', 'world', 'camera_link_optical'],
            output='screen'
        ),
        
        # 静态 TF（相机2）
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            arguments=['0.5', '-0.5', '0.6', '-1.5708', '0', '-1.5708', 'world', 'camera2_link_optical'],
            output='screen'
        ),
    ])