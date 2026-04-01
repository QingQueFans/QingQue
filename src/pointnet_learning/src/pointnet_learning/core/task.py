#!/usr/bin/env python3
"""
任务基类
定义所有任务的公共接口，集成 Logger 和 Solution
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
import time
from datetime import datetime
import json


class Task(ABC):
    """任务基类"""
    
    def __init__(self, name: Optional[str] = None):
        """
        初始化任务
        
        Args:
            name: 任务名称，用于日志输出
        """
        self.name = name or self.__class__.__name__
        self.context: Dict[str, Any] = {}
        self.results: List[Dict[str, Any]] = []
        
        # 时间记录
        self._start_time: Optional[float] = None
        self._end_time: Optional[float] = None
        self._success: bool = False
        
        # 日志器
        self._logger = None
        
        # 解决方案（记录完整结果）
        self._solution = None
        self._solution_stage_results: List[Dict[str, Any]] = []
    
    # ========== 抽象方法 ==========
    
    @abstractmethod
    def setup(self) -> None:
        """
        设置任务
        子类必须实现此方法，用于：
        - 创建容器
        - 添加 Stage
        - 配置参数
        """
        pass
    
    @abstractmethod
    def run(self) -> bool:
        """
        执行任务
        子类必须实现此方法，用于执行具体的任务逻辑
        
        Returns:
            bool: 成功返回 True，否则 False
        """
        pass
    
    # ========== Logger 相关 ==========
    
    def set_logger(self, logger) -> None:
        """设置日志器"""
        self._logger = logger
        self.context['logger'] = logger
    
    def get_logger(self):
        """获取日志器"""
        return self._logger
    
    def _log(self, level: str, msg: str) -> None:
        """内部日志方法"""
        if self._logger:
            getattr(self._logger, level, self._logger.info)(msg)
    
    def _log_start(self) -> None:
        """打印任务开始日志"""
        if self._logger:
            self._logger.task_start(self.name)
    
    def _log_end(self, success: bool, duration: float) -> None:
        """打印任务结束日志"""
        if self._logger:
            self._logger.task_end(self.name, success, duration)
    
    # ========== Solution 相关 ==========
    
    def create_solution(self, task_name: str = None) -> Any:
        """
        创建解决方案记录
        
        Returns:
            Solution 实例
        """
        from .solution import Solution
        self._solution = Solution(task_name=task_name or self.name)
        return self._solution
    
    def get_solution(self):
        """获取解决方案"""
        return self._solution
    
    def add_stage_result(
        self,
        name: str,
        success: bool,
        duration: float,
        data: Dict[str, Any] = None,
        error: str = None
    ) -> None:
        """
        添加 Stage 执行结果到 solution
        
        Args:
            name: Stage 名称
            success: 是否成功
            duration: 执行时间（秒）
            data: Stage 产生的数据
            error: 错误信息
        """
        if self._solution:
            self._solution.add_stage_result(name, success, duration, data, error)
        
        # 同时记录到 results
        result = {
            'stage': name,
            'success': success,
            'duration': duration,
            'timestamp': datetime.now().isoformat()
        }
        if data:
            result['data'] = data
        if error:
            result['error'] = error
        self.results.append(result)
    
    def add_task_data(self, key: str, value: Any) -> None:
        """添加任务数据到 solution"""
        if self._solution:
            self._solution.add_data(key, value)
    
    def add_task_error(self, error: str) -> None:
        """添加错误信息到 solution"""
        if self._solution:
            self._solution.add_error(error)
        self._log('error', error)
    
    def save_solution(self, filepath: str = None) -> str:
        """
        保存解决方案到文件
        
        Args:
            filepath: 文件路径，默认自动生成
            
        Returns:
            保存的文件路径
        """
        if not self._solution:
            return ""
        
        if filepath is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = f"{self.name}_{timestamp}.json"
        
        self._solution.save(filepath)
        self._log('info', f"解决方案已保存: {filepath}")
        return filepath
    
    # ========== 时间相关 ==========
    
    def start(self) -> None:
        """开始任务"""
        self._start_time = time.time()
        self._log_start()
        if self._solution:
            self._solution.start()
    
    def finish(self, success: bool) -> None:
        """
        结束任务
        
        Args:
            success: 任务是否成功
        """
        self._end_time = time.time()
        self._success = success
        duration = self.get_duration()
        self._log_end(success, duration)
        if self._solution:
            self._solution.finish(success)
    
    def get_duration(self) -> float:
        """获取任务执行时间（秒）"""
        if self._start_time is None:
            return 0.0
        end = self._end_time or time.time()
        return end - self._start_time
    
    def is_success(self) -> bool:
        """检查任务是否成功"""
        return self._success
    
    # ========== 上下文相关 ==========
    
    def get_context(self) -> Dict[str, Any]:
        """获取任务上下文"""
        return self.context
    
    def set_context(self, key: str, value: Any) -> None:
        """
        设置上下文变量
        
        Args:
            key: 变量名
            value: 变量值
        """
        self.context[key] = value
    
    def get_context_value(self, key: str, default: Any = None) -> Any:
        """
        获取上下文变量
        
        Args:
            key: 变量名
            default: 默认值
            
        Returns:
            变量值，不存在时返回 default
        """
        return self.context.get(key, default)
    
    # ========== 结果相关 ==========
    
    def add_result(self, result: Dict[str, Any]) -> None:
        """添加结果记录"""
        self.results.append(result)
    
    def get_results(self) -> List[Dict[str, Any]]:
        """获取所有结果"""
        return self.results
    
    def clear_results(self) -> None:
        """清空结果"""
        self.results.clear()
    
    def get_success_rate(self) -> float:
        """获取 Stage 成功率"""
        if not self.results:
            return 0.0
        success_count = sum(1 for r in self.results if r.get('success', False))
        return success_count / len(self.results) * 100
    
    # ========== 执行流程 ==========
    
    def execute(self) -> bool:
        """
        执行任务的完整流程（setup → start → run → finish）
        
        Returns:
            bool: 任务是否成功
        """
        try:
            self.setup()
            self.start()
            success = self.run()
            self.finish(success)
            return success
        except Exception as e:
            self._log('error', f"任务执行异常: {e}")
            self.add_task_error(str(e))
            self.finish(False)
            return False
    
    # ========== 打印相关 ==========
    
    def print_summary(self) -> None:
        """打印任务总结"""
        if not self._logger:
            return
        
        self._logger.separator()
        self._logger.info(f"任务总结: {self.name}")
        self._logger.info(f"  结果: {'✅成功' if self._success else '❌失败'}")
        self._logger.info(f"  耗时: {self.get_duration():.2f}s")
        self._logger.info(f"  记录数: {len(self.results)}")
        
        if self.results:
            success_count = sum(1 for r in self.results if r.get('success', False))
            self._logger.info(f"  成功率: {success_count}/{len(self.results)} ({success_count/len(self.results)*100:.1f}%)")
        
        self._logger.separator()
        
        # 如果有 solution，也打印其摘要
        if self._solution:
            self._solution.print_summary()
    
    # ========== 批量实验 ==========
    
    def run_batch(self, num_trials: int, reset_context: bool = True) -> List[bool]:
        """
        批量运行任务
        
        Args:
            num_trials: 实验次数
            reset_context: 是否每次重置上下文
            
        Returns:
            每次实验的成功结果列表
        """
        results = []
        
        for i in range(num_trials):
            if self._logger:
                self._logger.info(f"\n--- 实验 {i+1}/{num_trials} ---")
            
            if reset_context:
                # 保留 logger 和 solution
                logger = self._logger
                solution = self._solution
                self.context = {}
                if logger:
                    self.context['logger'] = logger
                if solution:
                    self._solution = solution
            
            success = self.execute()
            results.append(success)
            
            # 每次实验后保存结果
            if self._solution:
                self._solution.save(f"{self.name}_trial_{i+1}.json")
        
        # 打印批量总结
        if self._logger:
            success_count = sum(results)
            self._logger.separator()
            self._logger.info(f"批量实验完成: {num_trials} 次")
            self._logger.info(f"  成功: {success_count} 次")
            self._logger.info(f"  失败: {num_trials - success_count} 次")
            self._logger.info(f"  成功率: {success_count/num_trials*100:.1f}%")
            self._logger.separator()
        
        return results
    
    # ========== 魔法方法 ==========
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name='{self.name}', success={self._success})"