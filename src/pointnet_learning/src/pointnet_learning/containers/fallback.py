#!/usr/bin/env python3
"""
回退容器
依次尝试执行 Stage，第一个成功的就停止
"""
import time
from typing import Dict, Any
from ..core.container import Container


class FallbackContainer(Container):
    """回退容器"""
    
    def __init__(self, name: str = None):
        super().__init__(name)
    
    def execute(self, context: Dict[str, Any]) -> bool:
        """
        依次尝试执行 Stage，第一个成功即返回
        
        Args:
            context: 任务上下文
            
        Returns:
            bool: 有任何一个 Stage 成功返回 True，否则返回 False
        """
        self._log_start(context)
        start_time = time.time()
        
        # 获取 task（用于记录结果）
        task = context.get('_task')
        
        for i, stage in enumerate(self.stages):
            self._log_stage_start(context, stage.name)
            stage_start = time.time()
            
            success = stage.execute(context)
            
            stage_elapsed = time.time() - stage_start
            self._log_stage_end(context, stage.name, success, stage_elapsed)
            
            # 记录 Stage 结果到 Solution
            if task and hasattr(task, 'add_stage_result'):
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
            
            if success:
                self._log_end(context, True, time.time() - start_time)
                return True
            else:
                # 记录失败，继续尝试下一个
                logger = self.get_logger(context)
                if logger:
                    logger.warn(f"回退: {stage.name} 失败，尝试下一个")
        
        self._log_end(context, False, time.time() - start_time)
        return False