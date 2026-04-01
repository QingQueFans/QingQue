#!/usr/bin/env python3
"""
Stage 基类
所有任务阶段的基类，定义统一的接口，集成 logger
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional


class Stage(ABC):
    """任务阶段基类"""
    
    def __init__(self, name: str = None):
        """
        初始化 Stage
        
        Args:
            name: Stage 名称，用于调试和日志
        """
        self.name = name or self.__class__.__name__
        self.success = False
        self.result: Any = None
        self.error_message: Optional[str] = None
        self._logger = None
    
    def set_logger(self, logger) -> None:
        """设置日志器"""
        self._logger = logger
    
    def get_logger(self):
        """获取日志器"""
        return self._logger
    
    def _log_info(self, msg: str) -> None:
        """打印信息日志"""
        if self._logger:
            self._logger.info(f"[{self.name}] {msg}")
    
    def _log_success(self, msg: str) -> None:
        """打印成功日志"""
        if self._logger:
            self._logger.success(f"[{self.name}] {msg}")
    
    def _log_error(self, msg: str) -> None:
        """打印错误日志"""
        if self._logger:
            self._logger.error(f"[{self.name}] {msg}")
    
    def _log_warn(self, msg: str) -> None:
        """打印警告日志"""
        if self._logger:
            self._logger.warn(f"[{self.name}] {msg}")
    
    def _log_data(self, key: str, value) -> None:
        """打印数据日志"""
        if self._logger:
            self._logger.data(key, value)
    
    @abstractmethod
    def execute(self, context: Dict[str, Any]) -> bool:
        """
        执行 Stage
        
        Args:
            context: 任务上下文，用于在 Stage 之间传递数据
            
        Returns:
            bool: True 表示成功，False 表示失败
        """
        pass
    
    def on_success(self, context: Dict[str, Any]) -> None:
        """
        成功回调（可选重写）
        
        Args:
            context: 任务上下文
        """
        pass
    
    def on_failure(self, context: Dict[str, Any]) -> None:
        """
        失败回调（可选重写）
        
        Args:
            context: 任务上下文
        """
        pass
    
    def reset(self) -> None:
        """重置 Stage 状态"""
        self.success = False
        self.result = None
        self.error_message = None
    
    def get_name(self) -> str:
        """获取 Stage 名称"""
        return self.name
    
    def get_result(self) -> Any:
        """获取执行结果"""
        return self.result
    
    def is_success(self) -> bool:
        """检查是否成功"""
        return self.success