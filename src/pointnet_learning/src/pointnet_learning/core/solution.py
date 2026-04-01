#!/usr/bin/env python3
"""
解决方案基类
记录一次任务执行的完整结果
"""
from datetime import datetime
from typing import Dict, Any, List, Optional
import json


class Solution:
    """解决方案 - 记录执行结果"""
    
    def __init__(self, task_name: str = None):
        """
        初始化解决方案
        
        Args:
            task_name: 任务名称
        """
        self.task_name = task_name
        self.success: bool = False
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
        self.duration: float = 0.0
        
        # 阶段记录
        self.stage_results: List[Dict[str, Any]] = []
        
        # 任务数据
        self.data: Dict[str, Any] = {}
        
        # 错误信息
        self.errors: List[str] = []
        
        # 元数据
        self.metadata: Dict[str, Any] = {}
    
    def start(self) -> None:
        """开始记录"""
        self.start_time = datetime.now()
    
    def finish(self, success: bool) -> None:
        """
        结束记录
        
        Args:
            success: 是否成功
        """
        self.end_time = datetime.now()
        self.duration = (self.end_time - self.start_time).total_seconds()
        self.success = success
    
    def add_stage_result(
        self,
        name: str,
        success: bool,
        duration: float,
        data: Dict[str, Any] = None,
        error: str = None
    ) -> None:
        """
        添加 Stage 执行结果
        
        Args:
            name: Stage 名称
            success: 是否成功
            duration: 执行时间（秒）
            data: Stage 产生的数据（点云数、位姿等）
            error: 错误信息（如果失败）
        """
        result = {
            'name': name,
            'success': success,
            'duration': duration,
            'timestamp': datetime.now().isoformat()
        }
        
        if data:
            result['data'] = data
        if error:
            result['error'] = error
        
        self.stage_results.append(result)
    
    def add_data(self, key: str, value: Any) -> None:
        """
        添加任务数据
        
        Args:
            key: 数据键
            value: 数据值
        """
        self.data[key] = value
    
    def add_error(self, error: str) -> None:
        """
        添加错误信息
        
        Args:
            error: 错误信息
        """
        self.errors.append(error)
    
    def add_metadata(self, key: str, value: Any) -> None:
        """
        添加元数据
        
        Args:
            key: 元数据键
            value: 元数据值
        """
        self.metadata[key] = value
    
    def get_stage_result(self, stage_name: str) -> Optional[Dict[str, Any]]:
        """获取指定 Stage 的结果"""
        for result in self.stage_results:
            if result['name'] == stage_name:
                return result
        return None
    
    def get_success_rate(self) -> float:
        """获取 Stage 成功率"""
        if not self.stage_results:
            return 0.0
        success_count = sum(1 for r in self.stage_results if r['success'])
        return success_count / len(self.stage_results) * 100
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'task_name': self.task_name,
            'success': self.success,
            'duration': self.duration,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'stage_results': self.stage_results,
            'data': self.data,
            'errors': self.errors,
            'metadata': self.metadata,
            'success_rate': self.get_success_rate()
        }
    
    def to_json(self, indent: int = 2) -> str:
        """转换为 JSON 字符串"""
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)
    
    def save(self, filepath: str) -> None:
        """
        保存到文件
        
        Args:
            filepath: 文件路径
        """
        with open(filepath, 'w') as f:
            f.write(self.to_json())
    
    def print_summary(self) -> None:
        """打印摘要"""
        print("=" * 60)
        print(f"解决方案摘要: {self.task_name}")
        print("=" * 60)
        print(f"  结果: {'✅成功' if self.success else '❌失败'}")
        print(f"  耗时: {self.duration:.2f}s")
        print(f"  Stage 数: {len(self.stage_results)}")
        print(f"  Stage 成功率: {self.get_success_rate():.1f}%")
        
        if self.stage_results:
            print("\n  Stage 详情:")
            for r in self.stage_results:
                status = "✅" if r['success'] else "❌"
                print(f"    [{status}] {r['name']} - {r['duration']:.2f}s")
                if 'data' in r and r['data']:
                    for k, v in r['data'].items():
                        print(f"        {k}: {v}")
        
        if self.errors:
            print(f"\n  错误 ({len(self.errors)}):")
            for e in self.errors[:5]:  # 只显示前5条
                print(f"    - {e}")
        
        print("=" * 60)
    
    def __repr__(self) -> str:
        return f"Solution(task='{self.task_name}', success={self.success}, duration={self.duration:.2f}s)"