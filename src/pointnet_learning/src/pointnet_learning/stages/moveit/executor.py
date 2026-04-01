#!/usr/bin/env python3
"""
MoveIt 执行器 Stage
发送抓取位姿到 MoveIt 并等待执行完成
"""
import rclpy
import time
from rclpy.action import ActionClient
from geometry_msgs.msg import PoseStamped
from moveit_msgs.action import MoveGroup
from moveit_msgs.msg import MotionPlanRequest, Constraints, PositionConstraint
from shape_msgs.msg import SolidPrimitive
from typing import Dict, Any

from ..base import Stage


class MoveItExecutor(Stage):
    """MoveIt 执行器 Stage"""
    
    def __init__(
        self,
        group_name: str = 'panda_arm',
        link_name: str = 'panda_link8',
        planner_id: str = 'RRTConnectkConfigDefault',
        timeout: float = 60.0
    ):
        super().__init__(name="moveit_executor")
        self.group_name = group_name
        self.link_name = link_name
        self.planner_id = planner_id
        self.timeout = timeout
        self._action_client = None
        self._execution_complete = False
        self._execution_success = False
    
    def execute(self, context: Dict[str, Any]) -> bool:
        # 获取 logger
        logger = context.get('logger')
        if logger:
            self.set_logger(logger)
        
        # 获取节点
        node = context.get('node')
        if node is None:
            self._log_error("context 中缺少 'node'")
            self.error_message = "context 中缺少 'node'"
            return False
        
        # 获取抓取位姿
        grasp_pose = context.get('grasp_pose')
        if grasp_pose is None:
            self._log_error("缺少抓取位姿")
            self.error_message = "缺少抓取位姿"
            return False
        
        # 获取或创建 Action 客户端
        if self._action_client is None:
            self._action_client = ActionClient(node, MoveGroup, '/move_action')
            self._log_info("等待 MoveGroup Action 服务器...")
            if not self._action_client.wait_for_server(timeout_sec=10.0):
                self._log_error("MoveGroup Action 服务器未响应")
                self.error_message = "MoveGroup Action 服务器未响应"
                return False
        
        pos = grasp_pose.pose.position
        self._log_info(f"执行抓取: ({pos.x:.3f}, {pos.y:.3f}, {pos.z:.3f})")
        
        # 重置标记
        self._execution_complete = False
        self._execution_success = False
        
        # 构造并发送目标
        goal = self._build_move_group_goal(grasp_pose)
        future = self._action_client.send_goal_async(goal)
        future.add_done_callback(self._goal_response_callback)
        
        # 等待执行完成
        start_time = time.time()
        while not self._execution_complete and (time.time() - start_time) < self.timeout:
            rclpy.spin_once(node, timeout_sec=0.1)
        
        if not self._execution_complete:
            self._log_error(f"执行超时 ({self.timeout}s)")
            self.error_message = "执行超时"
            return False
        
        if self._execution_success:
            self._log_success("抓取执行成功")
        else:
            self._log_error("抓取执行失败")
        
        context['execution_success'] = self._execution_success
        self.success = self._execution_success
        return self._execution_success
    
    def _build_move_group_goal(self, pose_msg: PoseStamped) -> MoveGroup.Goal:
        goal = MoveGroup.Goal()
        
        request = MotionPlanRequest()
        request.group_name = self.group_name
        request.num_planning_attempts = 1
        request.allowed_planning_time = 10.0
        request.planner_id = self.planner_id
        
        constraint = Constraints()
        constraint.name = "goal_pose"
        
        position_constraint = PositionConstraint()
        position_constraint.header = pose_msg.header
        position_constraint.link_name = self.link_name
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
    
    def _goal_response_callback(self, future):
        goal_handle = future.result()
        
        if not goal_handle.accepted:
            self._execution_success = False
            self._execution_complete = True
            return
        
        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(self._result_callback)
    
    def _result_callback(self, future):
        result = future.result().result
        
        if result.error_code.val == result.error_code.SUCCESS:
            self._execution_success = True
        else:
            self._execution_success = False
        
        self._execution_complete = True