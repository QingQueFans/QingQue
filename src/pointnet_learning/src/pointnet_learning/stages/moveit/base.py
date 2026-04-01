#!/usr/bin/env python3
"""
MoveIt Stage 基类
"""
from abc import abstractmethod
from typing import Dict, Any, Optional
from geometry_msgs.msg import PoseStamped

from ..base import Stage


class MoveItStage(Stage):
    """MoveIt 处理 Stage 基类"""
    
    def __init__(self, name: str = None):
        super().__init__(name)
        self.group_name: Optional[str] = None
        self.grasp_pose: Optional[PoseStamped] = None
    
    @abstractmethod
    def execute(self, context: Dict[str, Any]) -> bool:
        pass
    
    def _validate_pose(self, pose: PoseStamped) -> bool:
        """验证位姿是否有效"""
        if pose is None:
            self._log_error("位姿为空")
            self.error_message = "位姿为空"
            return False
        return True
    
    def _validate_group(self) -> bool:
        """验证规划组是否有效"""
        if not self.group_name:
            self._log_error("规划组名未设置")
            self.error_message = "规划组名未设置"
            return False
        return True