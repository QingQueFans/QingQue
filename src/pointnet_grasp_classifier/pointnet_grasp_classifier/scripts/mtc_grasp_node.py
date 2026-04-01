#!/usr/bin/env python3
"""
MTC 抓取节点 - 订阅 /grasp_pose，调用 MTC Action 执行抓取
"""
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from geometry_msgs.msg import PoseStamped
from moveit_task_constructor_msgs.action import ExecuteTaskSolution
from moveit_task_constructor_msgs.msg import TaskDescription, StageDescription, Solution

class MTCGraspNode(Node):
    def __init__(self):
        super().__init__('mtc_grasp_node')
        self.sub = self.create_subscription(
            PoseStamped,
            '/grasp_pose',
            self.grasp_callback,
            10
        )
        self.mtc_client = ActionClient(
            self,
            ExecuteTaskSolution,
            '/execute_task_solution'
        )
        self.get_logger().info('MTC 抓取节点已启动，等待 MTC 服务...')
    
    def grasp_callback(self, msg):
        self.get_logger().info(f'收到抓取位姿: ({msg.pose.position.x:.3f}, {msg.pose.position.y:.3f}, {msg.pose.position.z:.3f})')
        
        # 创建 Solution 对象
        solution = Solution()
        # TODO: 填充 solution 内容（需要根据你的机器人配置）
        
        # 发送任务请求
        goal = ExecuteTaskSolution.Goal()
        goal.solution = solution
        
        self.mtc_client.wait_for_server()
        future = self.mtc_client.send_goal_async(goal)
        future.add_done_callback(self.goal_response_callback)
    
    def goal_response_callback(self, future):
        goal_handle = future.result()
        if not goal_handle.accepted:
            self.get_logger().error('MTC 任务被拒绝')
            return
        
        self.get_logger().info('MTC 任务已接受，等待执行...')
        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(self.result_callback)
    
    def result_callback(self, future):
        result = future.result().result
        self.get_logger().info('MTC 任务执行完成')

def main(args=None):
    rclpy.init(args=args)
    node = MTCGraspNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
