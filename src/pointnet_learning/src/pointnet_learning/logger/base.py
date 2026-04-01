#!/usr/bin/env python3
"""
日志基类
"""
from abc import ABC, abstractmethod


class BaseLogger(ABC):
    """日志基类 - 定义日志接口"""
    
    @abstractmethod
    def info(self, msg: str):
        """普通信息"""
        pass
    
    @abstractmethod
    def success(self, msg: str):
        """成功信息"""
        pass
    
    @abstractmethod
    def error(self, msg: str):
        """错误信息"""
        pass
    
    @abstractmethod
    def warn(self, msg: str):
        """警告信息"""
        pass
    
    @abstractmethod
    def debug(self, msg: str):
        """调试信息"""
        pass
    
    @abstractmethod
    def data(self, key: str, value):
        """数据信息"""
        pass
    
    @abstractmethod
    def stage_start(self, name: str):
        """Stage 开始"""
        pass
    
    @abstractmethod
    def stage_end(self, name: str, success: bool, duration: float):
        """Stage 结束"""
        pass
    
    @abstractmethod
    def container_start(self, name: str):
        """容器开始"""
        pass
    
    @abstractmethod
    def container_end(self, name: str, success: bool, duration: float):
        """容器结束"""
        pass
    
    @abstractmethod
    def task_start(self, name: str):
        """任务开始"""
        pass
    
    @abstractmethod
    def task_end(self, name: str, success: bool, duration: float):
        """任务结束"""
        pass
    
    @abstractmethod
    def separator(self, char: str = '=', length: int = 60):
        """分隔线"""
        pass