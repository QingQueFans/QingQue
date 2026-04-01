#!/usr/bin/env python3
"""
替代容器
同时尝试所有 Stage，取第一个成功的
"""
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, Any, Optional
from ..core.container import Container


class AlternativeContainer(Container):
    """替代容器"""
    
    def __init__(self, name: str = None):
        super().__init__(name)
        self._success_stage = None
    
    def execute(self, context: Dict[str, Any]) -> bool:
        """
        并行尝试所有 Stage，取第一个成功的
        
        Args:
            context: 任务上下文
            
        Returns:
            bool: 有任何一个 Stage 成功返回 True，否则返回 False
        """
        self._log_start(context)
        start_time = time.time()
        
        # 获取 task（用于记录结果）
        task = context.get('_task')
        
        result_lock = threading.Lock()
        success = False
        completed = False
        self._success_stage = None
        
        def run_stage(stage):
            nonlocal success, completed, task
            
            if completed:
                return None
            
            stage_start = time.time()
            stage_success = stage.execute(context)
            stage_elapsed = time.time() - stage_start
            
            # 记录 Stage 结果到 Solution
            if task and hasattr(task, 'add_stage_result'):
                data = {}
                if hasattr(stage, 'get_result'):
                    data = stage.get_result() or {}
                elif hasattr(stage, 'result'):
                    data = stage.result or {}
                
                task.add_stage_result(
                    name=stage.name,
                    success=stage_success,
                    duration=stage_elapsed,
                    data=data,
                    error=stage.error_message if not stage_success else None
                )
            
            with result_lock:
                if stage_success and not completed:
                    success = True
                    completed = True
                    self._success_stage = stage.name
                    return stage.name
                elif not stage_success:
                    pass
            
            return None
        
        # 使用线程池并行执行
        with ThreadPoolExecutor(max_workers=len(self.stages)) as executor:
            futures = {executor.submit(run_stage, stage): stage for stage in self.stages}
            
            for future in as_completed(futures):
                result = future.result()
                if result:
                    # 取消其他未完成的任务
                    for f in futures:
                        f.cancel()
                    break
        
        if success:
            logger = self.get_logger(context)
            if logger:
                logger.success(f"替代容器成功，最快 Stage: {self._success_stage}")
            self._log_end(context, True, time.time() - start_time)
            return True
        else:
            self._log_end(context, False, time.time() - start_time)
            return False
    
    def get_success_stage(self) -> Optional[str]:
        """获取成功的 Stage 名称"""
        return self._success_stage