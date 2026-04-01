#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from geometry_msgs.msg import PoseStamped
from moveit_msgs.action import MoveGroup
from moveit_msgs.msg import MotionPlanRequest, Constraints, PositionConstraint
from shape_msgs.msg import SolidPrimitive
from std_msgs.msg import Int32
import sys
import time

class SimpleMoveIt(Node):
    def __init__(self):
        super().__init__('simple_moveit')
        
        # 订阅抓取位姿话题
        self.subscription = self.create_subscription(
            PoseStamped,
            '/grasp_pose',
            self.callback,
            10
        )
        
        # 发布抓取结果（给实验节点）
        self.result_pub = self.create_publisher(Int32, '/grasp_result', 10)
        
        # 使用 /move_action
        self.action_client = ActionClient(self, MoveGroup, '/move_action')
        
        # 等待 Action 服务器
        self.get_logger().info('等待 MoveGroup Action 服务器...')
        if not self.action_client.wait_for_server(timeout_sec=10.0):
            self.get_logger().error('MoveGroup Action 服务器未响应！')
            sys.exit(1)
        
        self.current_grasp_id = 0
        self.execution_complete = False
        self.execution_success = False
        
        self.get_logger().info('MoveIt2 节点已启动，等待 /grasp_pose 话题...')
    
    def callback(self, msg: PoseStamped):
        """接收到抓取位姿"""
        self.current_grasp_id += 1
        
        self.get_logger().info(
            f'[抓取 {self.current_grasp_id}] 收到位姿: '
            f'x={msg.pose.position.x:.3f}, y={msg.pose.position.y:.3f}, z={msg.pose.position.z:.3f}'
        )
        
        # 重置标记
        self.execution_complete = False
        self.execution_success = False
        
        # 构造并发送目标
        goal = self.build_move_group_goal(msg)
        future = self.action_client.send_goal_async(goal)
        future.add_done_callback(self.goal_response_callback)
        
        # 等待执行完成（60秒超时）
        self.wait_for_execution(timeout=60.0)
        
        # 注意：结果已经在 result_callback 中发布了，这里不再重复发布
        self.get_logger().info(
            f'[抓取 {self.current_grasp_id}] 完成，结果: {"✅成功" if self.execution_success else "❌失败"}'
        )
    
    def wait_for_execution(self, timeout=60.0):
        """等待机械臂执行完成"""
        start = time.time()
        
        while time.time() - start < timeout:
            rclpy.spin_once(self, timeout_sec=0.1)
            if self.execution_complete:
                return
        
        # 超时，发布失败结果
        self.get_logger().warn(f'[抓取 {self.current_grasp_id}] 执行超时')
        self.execution_success = False
        self.execution_complete = True
        
        # 超时也要发布结果
        result_msg = Int32()
        result_msg.data = 0
        self.result_pub.publish(result_msg)
        self.get_logger().info(f'[抓取 {self.current_grasp_id}] 📤 已发布结果（超时）: 失败')
    
    def build_move_group_goal(self, pose_msg: PoseStamped) -> MoveGroup.Goal:
        """构造 MoveGroup Action 目标"""
        goal = MoveGroup.Goal()
        
        request = MotionPlanRequest()
        request.group_name = "panda_arm"
        request.num_planning_attempts = 1
        request.allowed_planning_time = 10.0
        request.planner_id = "RRTConnectkConfigDefault"
        
        constraint = Constraints()
        constraint.name = "goal_pose"
        
        position_constraint = PositionConstraint()
        position_constraint.header = pose_msg.header
        position_constraint.link_name = "panda_link8"
        position_constraint.target_point_offset.x = pose_msg.pose.position.x
        position_constraint.target_point_offset.y = pose_msg.pose.position.y
        position_constraint.target_point_offset.z = pose_msg.pose.position.z
        
        primitive = SolidPrimitive()
        primitive.type = SolidPrimitive.SPHERE
        primitive.dimensions = [0.001]
        
        position_constraint.constraint_region.primitives.append(primitive)
        position_constraint.constraint_region.primitive_poses.append(pose_msg.pose)
        
        constraint.position_constraints.append(position_constraint)
        request.goal_constraints.append(constraint)
        request.path_constraints = Constraints()
        
        goal.request = request
        return goal
    
    def goal_response_callback(self, future):
        """Action 发送后的回调"""
        goal_handle = future.result()
        
        if not goal_handle.accepted:
            self.get_logger().error(f'[抓取 {self.current_grasp_id}] 规划请求被拒绝')
            self.execution_success = False
            self.execution_complete = True
            
            # 立即发布失败结果
            result_msg = Int32()
            result_msg.data = 0
            self.result_pub.publish(result_msg)
            self.get_logger().info(f'[抓取 {self.current_grasp_id}] 📤 已发布结果: 失败')
            return
        
        self.get_logger().info(f'[抓取 {self.current_grasp_id}] 规划请求已接受')
        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(self.result_callback)
    
    def result_callback(self, future):
        """获取规划执行结果 - 立即发布结果"""
        result = future.result().result
        
        result_msg = Int32()
        
        if result.error_code.val == result.error_code.SUCCESS:
            self.get_logger().info(f'[抓取 {self.current_grasp_id}] ✓ 执行成功！')
            self.execution_success = True
            result_msg.data = 1
        else:
            error_msg = self.get_error_message(result.error_code.val)
            self.get_logger().error(f'[抓取 {self.current_grasp_id}] ✗ 执行失败: {error_msg}')
            self.execution_success = False
            result_msg.data = 0
        
        # 立即发布结果
        self.result_pub.publish(result_msg)
        self.get_logger().info(f'[抓取 {self.current_grasp_id}] 📤 已发布结果: {"成功" if result_msg.data == 1 else "失败"}')
        
        self.execution_complete = True
    
    def get_error_message(self, error_code: int) -> str:
        """错误码转文字"""
        error_msgs = {
            1: "SUCCESS", 2: "FAILURE", 3: "PLANNING_FAILED",
            4: "INVALID_MOTION_PLAN", 5: "MOTION_PLAN_INVALIDATED_BY_ENVIRONMENT_CHANGE",
            6: "CONTROL_FAILED", 7: "UNABLE_TO_AQUIRE_SENSOR_DATA", 8: "TIMED_OUT",
            9: "PREEMPTED", 10: "START_STATE_IN_COLLISION",
            11: "START_STATE_VIOLATES_PATH_CONSTRAINTS", 12: "GOAL_IN_COLLISION",
            13: "GOAL_VIOLATES_PATH_CONSTRAINTS", 14: "GOAL_CONSTRAINTS_VIOLATED",
            15: "INVALID_GROUP_NAME", 16: "INVALID_GOAL_CONSTRAINTS",
            17: "INVALID_ROBOT_STATE", 18: "INVALID_LINK_NAME",
            19: "INVALID_OBJECT_NAME", 20: "FRAME_TRANSFORM_FAILURE",
            21: "COLLISION_CHECKING_UNAVAILABLE", 22: "ROBOT_STATE_STALE",
            23: "SENSOR_INFO_STALE", 24: "COMMUNICATION_FAILURE", 25: "NO_INTERFACE",
        }
        return error_msgs.get(error_code, f"未知错误 ({error_code})")

def main():
    rclpy.init()
    node = SimpleMoveIt()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info('用户中断')
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()