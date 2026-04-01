#!/usr/bin/env python3
"""
并行容器
同时执行所有 Stage，等待全部完成
"""
import time
import threading
from typing import Dict, Any, List
from ..core.container import Container


class ParallelContainer(Container):
    """并行容器"""
    
    def __init__(self, name: str = None):
        super().__init__(name)
    
    def execute(self, context: Dict[str, Any]) -> bool:
        """
        并行执行所有 Stage
        
        Args:
            context: 任务上下文
            
        Returns:
            bool: 全部成功返回 True，否则返回 False
        """
        self._log_start(context)
        start_time = time.time()
        
        # 获取 task（用于记录结果）
        task = context.get('_task')
        
        # 存储每个 Stage 的执行结果
        results: List[bool] = [False] * len(self.stages)
        errors: List[str] = [None] * len(self.stages)
        
        def run_stage(idx: int, stage):
            """在线程中执行 Stage"""
            stage_start = time.time()
            
            try:
                success = stage.execute(context)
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
                        success=success,
                        duration=stage_elapsed,
                        data=data,
                        error=stage.error_message if not success else None
                    )
                
                results[idx] = success
            except Exception as e:
                errors[idx] = str(e)
                results[idx] = False
                
                if task and hasattr(task, 'add_stage_result'):
                    task.add_stage_result(
                        name=stage.name,
                        success=False,
                        duration=time.time() - stage_start,
                        error=str(e)
                    )
        
        # 创建并启动线程
        threads = []
        for i, stage in enumerate(self.stages):
            t = threading.Thread(target=run_stage, args=(i, stage))
            t.start()
            threads.append(t)
        
        # 等待所有线程完成
        for t in threads:
            t.join()
        
        # 检查是否有错误
        for i, error in enumerate(errors):
            if error:
                self._log_end(context, False, time.time() - start_time)
                return False
        
        # 检查是否全部成功
        all_success = all(results)
        self._log_end(context, all_success, time.time() - start_time)
        return all_success