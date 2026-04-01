#!/usr/bin/env python3
"""
串行容器
按顺序执行所有 Stage，遇到失败立即停止
"""
import time
from typing import Dict, Any
from ..core.container import Container


class SerialContainer(Container):
    """串行容器"""
    
    def __init__(self, name: str = None):
        super().__init__(name)
    
    def execute(self, context: Dict[str, Any]) -> bool:
        """
        串行执行所有 Stage
        
        Args:
            context: 任务上下文
            
        Returns:
            bool: 全部成功返回 True，否则返回 False
        """
        self._log_start(context)
        start_time = time.time()
        
        # 获取 task（用于记录结果）
        task = context.get('_task')
        
        for stage in self.stages:
            self._log_stage_start(context, stage.name)
            stage_start = time.time()
            
            success = stage.execute(context)
            
            stage_elapsed = time.time() - stage_start
            self._log_stage_end(context, stage.name, success, stage_elapsed)
            
            # 记录 Stage 结果到 Solution
            if task and hasattr(task, 'add_stage_result'):
                # 收集 Stage 数据
                data = {}
                if hasattr(stage, 'get_result'):
                    data = stage.get_result() or {}
                elif hasattr(stage, 'result'):
                    data = stage.result or {}
                
                task.add_stage_result(
                    name=stage.name,
                    success=success,
                    duration=stage_elapsed,
                    data=data,
                    error=stage.error_message if not success else None
                )
            
            if not success:
                self._log_end(context, False, time.time() - start_time)
                return False
        
        self._log_end(context, True, time.time() - start_time)
        return True