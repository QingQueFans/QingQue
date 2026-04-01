#!/usr/bin/env python3
"""
容器基类
定义所有容器的公共接口
"""
from abc import ABC, abstractmethod
from typing import List, Any, Dict, Optional


class Container(ABC):
    """容器基类"""
    
    def __init__(self, name: Optional[str] = None):
        """
        初始化容器
        
        Args:
            name: 容器名称，用于日志输出
        """
        self.name = name or self.__class__.__name__
        self.stages: List[Any] = []
        self._context: Optional[Dict] = None
    
    def add(self, stage: Any) -> 'Container':
        """
        添加 Stage
        
        Args:
            stage: 要添加的 Stage 实例
            
        Returns:
            self，支持链式调用
        """
        self.stages.append(stage)
        return self
    
    def add_all(self, stages: List[Any]) -> 'Container':
        """
        批量添加 Stage
        
        Args:
            stages: Stage 列表
            
        Returns:
            self，支持链式调用
        """
        self.stages.extend(stages)
        return self
    
    def get_stages(self) -> List[Any]:
        """获取所有 Stage"""
        return self.stages
    
    def clear(self) -> None:
        """清空所有 Stage"""
        self.stages.clear()
    
    def get_logger(self, context: Dict) -> Optional[Any]:
        """从 context 获取 logger"""
        return context.get('logger')
    
    def _log_start(self, context: Dict) -> None:
        """打印容器开始日志"""
        logger = self.get_logger(context)
        if logger:
            logger.container_start(self.name)
    
    def _log_end(self, context: Dict, success: bool, duration: float) -> None:
        """打印容器结束日志"""
        logger = self.get_logger(context)
        if logger:
            logger.container_end(self.name, success, duration)
    
    def _log_stage_start(self, context: Dict, stage_name: str) -> None:
        """打印 Stage 开始日志"""
        logger = self.get_logger(context)
        if logger:
            logger.stage_start(stage_name)
    
    def _log_stage_end(self, context: Dict, stage_name: str, success: bool, duration: float) -> None:
        """打印 Stage 结束日志"""
        logger = self.get_logger(context)
        if logger:
            logger.stage_end(stage_name, success, duration)
    
    @abstractmethod
    def execute(self, context: Dict) -> bool:
        """
        执行容器
        
        Args:
            context: 任务上下文，用于 Stage 间传递数据
            
        Returns:
            bool: True 表示成功，False 表示失败
        """
        pass
    
    def __len__(self) -> int:
        """返回 Stage 数量"""
        return len(self.stages)
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name='{self.name}', stages={len(self.stages)})"