#!/usr/bin/env python3
"""
抓取生成 Stage 基类
"""
from abc import abstractmethod
from typing import Dict, Any, Optional
from geometry_msgs.msg import PoseStamped

from ..base import Stage


class GraspStage(Stage):
    """抓取生成 Stage 基类"""
    
    def __init__(self, name: str = None):
        super().__init__(name)
        self.grasp_pose: Optional[PoseStamped] = None
    
    @abstractmethod
    def execute(self, context: Dict[str, Any]) -> bool:
        pass
    
    def _validate_grasp_pose(self, pose: PoseStamped) -> bool:
        """验证抓取位姿是否有效"""
        if pose is None:
            self._log_error("抓取位姿为空")
            self.error_message = "抓取位姿为空"
            return False
        
        # 检查位置是否合理
        pos = pose.pose.position
        if abs(pos.x) > 1.0 or abs(pos.y) > 1.0 or pos.z < 0 or pos.z > 1.0:
            self._log_warn(f"抓取位姿可能不合理: ({pos.x:.3f}, {pos.y:.3f}, {pos.z:.3f})")
        
        return True
    
    def _log_grasp_pose(self, pose: PoseStamped, prefix: str = "") -> None:
        """打印抓取位姿信息"""
        if pose is not None:
            pos = pose.pose.position
            ori = pose.pose.orientation
            self._log_data(f"{prefix}抓取位置", f"({pos.x:.3f}, {pos.y:.3f}, {pos.z:.3f})")
            self._log_data(f"{prefix}抓取姿态", f"({ori.x:.2f}, {ori.y:.2f}, {ori.z:.2f}, {ori.w:.2f})")