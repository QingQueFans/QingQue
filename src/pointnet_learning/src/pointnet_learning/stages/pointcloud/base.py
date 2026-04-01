#!/usr/bin/env python3
"""
点云处理 Stage 基类
"""
from abc import abstractmethod
from typing import Any, Dict, Optional
import numpy as np

from ..base import Stage


class PointCloudStage(Stage):
    """点云处理 Stage 基类"""
    
    def __init__(self, name: str = None):
        super().__init__(name)
        self.pointcloud: Optional[np.ndarray] = None
        self.frame_id: Optional[str] = None
    
    @abstractmethod
    def execute(self, context: Dict[str, Any]) -> bool:
        pass
    
    def _validate_pointcloud(self, points: np.ndarray, min_points: int = 10) -> bool:
        """验证点云是否有效"""
        if points is None:
            self._log_error("点云为空")
            self.error_message = "点云为空"
            return False
        if len(points) < min_points:
            self._log_error(f"点云点数不足: {len(points)} < {min_points}")
            self.error_message = f"点云点数不足: {len(points)} < {min_points}"
            return False
        return True
    
    def _log_pointcloud_info(self, points: np.ndarray, prefix: str = "") -> None:
        """打印点云信息"""
        if points is not None:
            self._log_data(f"{prefix}点云点数", len(points))
            if len(points) > 0:
                center = np.mean(points, axis=0)
                self._log_data(f"{prefix}点云中心", f"({center[0]:.3f}, {center[1]:.3f}, {center[2]:.3f})")