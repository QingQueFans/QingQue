#!/usr/bin/env python3
"""
场景管理 Stage 基类
"""
from typing import Dict, Any

from ..base import Stage


class SceneManagerStage(Stage):
    """场景管理 Stage 基类"""
    
    def __init__(self, name: str = None):
        super().__init__(name)
        self._resources = []  # 记录需要清理的资源
    
    def cleanup(self):
        """
        清理资源
        子类可以重写此方法释放资源
        """
        self._log_info("清理场景资源")
        self._resources.clear()
    
    def _register_resource(self, resource: Any, name: str = None) -> None:
        """
        注册需要清理的资源
        
        Args:
            resource: 资源对象（进程、订阅、发布器等）
            name: 资源名称
        """
        self._resources.append({
            'resource': resource,
            'name': name or str(resource)
        })
        self._log_data("注册资源", name or str(resource))
    
    def _cleanup_resources(self) -> None:
        """清理所有已注册的资源"""
        for res in self._resources:
            try:
                if hasattr(res['resource'], 'terminate'):
                    res['resource'].terminate()
                elif hasattr(res['resource'], 'destroy'):
                    res['resource'].destroy()
                self._log_info(f"清理资源: {res['name']}")
            except Exception as e:
                self._log_warn(f"清理资源失败 {res['name']}: {e}")
        
        self._resources.clear()
    
    def on_success(self, context: Dict[str, Any]) -> None:
        """成功回调"""
        self._log_success("场景管理完成")
    
    def on_failure(self, context: Dict[str, Any]) -> None:
        """失败回调"""
        self._log_error("场景管理失败")
        self.cleanup()