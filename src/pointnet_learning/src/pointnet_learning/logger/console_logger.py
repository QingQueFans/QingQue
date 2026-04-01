#!/usr/bin/env python3
"""
控制台日志实现
"""
import time
from datetime import datetime
from .base import BaseLogger


class ConsoleLogger(BaseLogger):
    """控制台日志实现 - 打印到终端"""
    
    def __init__(self, verbose: bool = True):
        self.verbose = verbose
        self._start_time = None
    
    def _timestamp(self) -> str:
        """获取时间戳"""
        return datetime.now().strftime("%H:%M:%S")
    
    def _print(self, icon: str, msg: str):
        """统一打印"""
        if self.verbose:
            print(f"[{self._timestamp()}] {icon} {msg}")
    
    def info(self, msg: str):
        self._print("📝", msg)
    
    def success(self, msg: str):
        self._print("✅", msg)
    
    def error(self, msg: str):
        self._print("❌", msg)
    
    def warn(self, msg: str):
        self._print("⚠️", msg)
    
    def debug(self, msg: str):
        if self.verbose:
            self._print("🔍", msg)
    
    def data(self, key: str, value):
        self._print("📊", f"{key}: {value}")
    
    def stage_start(self, name: str):
        self._print("▶️", f"开始 Stage: {name}")
    
    def stage_end(self, name: str, success: bool, duration: float):
        icon = "✅" if success else "❌"
        self._print(icon, f"{name} 完成 - {duration:.2f}s")
        if not success:
            self._print("❌", f"{name} 失败")
    
    def container_start(self, name: str):
        self._print("▶️", f"开始容器: {name}")
        self._start_time = time.time()
    
    def container_end(self, name: str, success: bool, duration: float):
        icon = "✅" if success else "❌"
        self._print(icon, f"容器 {name} 完成 - {duration:.2f}s")
    
    def task_start(self, name: str):
        self._print("🚀", f"开始任务: {name}")
        self._start_time = time.time()
    
    def task_end(self, name: str, success: bool, duration: float):
        icon = "✅" if success else "❌"
        self._print(icon, f"任务 {name} 完成 - {duration:.2f}s")
    
    def separator(self, char: str = '=', length: int = 60):
        if self.verbose:
            print(char * length)