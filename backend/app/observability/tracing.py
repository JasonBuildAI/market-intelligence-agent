"""
链路追踪管理器

实现分布式追踪能力，记录请求的完整调用链路
"""

import uuid
import time
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime
from dataclasses import dataclass, field
from contextvars import ContextVar
from functools import wraps
import asyncio


trace_id_context: ContextVar[str] = ContextVar("trace_id", default="")
span_id_context: ContextVar[str] = ContextVar("span_id", default="")


@dataclass
class Span:
    """追踪跨度"""
    trace_id: str
    span_id: str
    parent_span_id: Optional[str]
    operation_name: str
    service_name: str
    
    start_time: datetime = field(default_factory=datetime.utcnow)
    end_time: Optional[datetime] = None
    duration_ms: Optional[int] = None
    
    tags: Dict[str, str] = field(default_factory=dict)
    logs: List[Dict[str, Any]] = field(default_factory=list)
    
    status: str = "ok"  # ok, error
    error_message: Optional[str] = None
    
    def finish(self):
        """结束跨度"""
        self.end_time = datetime.utcnow()
        self.duration_ms = int(
            (self.end_time - self.start_time).total_seconds() * 1000
        )
    
    def add_tag(self, key: str, value: str) -> None:
        """添加标签"""
        self.tags[key] = value
    
    def add_log(self, event: str, **kwargs) -> None:
        """添加日志事件"""
        self.logs.append({
            "timestamp": datetime.utcnow().isoformat(),
            "event": event,
            **kwargs
        })
    
    def set_error(self, error: Exception) -> None:
        """设置错误"""
        self.status = "error"
        self.error_message = str(error)
        self.add_tag("error", "true")
        self.add_tag("error.type", type(error).__name__)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "operation_name": self.operation_name,
            "service_name": self.service_name,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_ms": self.duration_ms,
            "tags": self.tags,
            "logs": self.logs,
            "status": self.status,
            "error_message": self.error_message,
        }


class TraceManager:
    """
    链路追踪管理器
    
    提供分布式追踪能力，支持：
    - 创建和传播 trace_id
    - 创建和管理 span
    - 自动记录调用关系
    - 异步支持
    """
    
    def __init__(self, service_name: str = "competitor-analysis"):
        self.service_name = service_name
        self._spans: Dict[str, Span] = {}
        self._active_spans: Dict[str, Span] = {}
        self._lock = asyncio.Lock()
    
    def generate_trace_id(self) -> str:
        """生成 trace ID"""
        return str(uuid.uuid4())
    
    def generate_span_id(self) -> str:
        """生成 span ID"""
        return str(uuid.uuid4())[:16]
    
    async def start_span(
        self,
        operation_name: str,
        trace_id: Optional[str] = None,
        parent_span_id: Optional[str] = None,
        tags: Optional[Dict[str, str]] = None
    ) -> Span:
        """
        开始一个追踪跨度
        
        Args:
            operation_name: 操作名称
            trace_id: trace ID (如果为 None，会自动生成或从上下文获取)
            parent_span_id: 父 span ID
            tags: 初始标签
            
        Returns:
            创建的 Span 对象
        """
        if trace_id is None:
            trace_id = trace_id_context.get() or self.generate_trace_id()
        
        parent_span_id = parent_span_id or span_id_context.get()
        
        span = Span(
            trace_id=trace_id,
            span_id=self.generate_span_id(),
            parent_span_id=parent_span_id,
            operation_name=operation_name,
            service_name=self.service_name,
            tags=tags or {}
        )
        
        async with self._lock:
            self._spans[span.span_id] = span
            self._active_spans[span.span_id] = span
        
        trace_id_context.set(trace_id)
        span_id_context.set(span.span_id)
        
        return span
    
    async def end_span(self, span: Span) -> None:
        """结束追踪跨度"""
        span.finish()
        
        async with self._lock:
            if span.span_id in self._active_spans:
                del self._active_spans[span.span_id]
    
    async def get_trace(self, trace_id: str) -> List[Dict[str, Any]]:
        """获取完整链路"""
        async with self._lock:
            spans = [
                s for s in self._spans.values()
                if s.trace_id == trace_id
            ]
            return [s.to_dict() for s in sorted(spans, key=lambda x: x.start_time)]
    
    async def get_active_spans(self) -> List[Dict[str, Any]]:
        """获取当前活跃的跨度"""
        async with self._lock:
            return [
                s.to_dict()
                for s in self._active_spans.values()
            ]
    
    def traced(
        self,
        operation_name: Optional[str] = None,
        tags: Optional[Dict[str, str]] = None
    ) -> Callable:
        """
        装饰器：自动追踪函数
        
        Usage:
            @trace_manager.traced("my_operation")
            async def my_function():
                pass
        """
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            async def wrapper(*args, **kwargs):
                name = operation_name or f"{func.__module__}.{func.__name__}"
                span = await self.start_span(name, tags=tags)
                
                try:
                    result = await func(*args, **kwargs)
                    return result
                except Exception as e:
                    span.set_error(e)
                    raise
                finally:
                    await self.end_span(span)
            
            return wrapper
        return decorator
    
    async def trace_async_context(
        self,
        operation_name: str,
        tags: Optional[Dict[str, str]] = None
    ):
        """
        异步上下文管理器：追踪代码块
        
        Usage:
            async with trace_manager.trace_async_context("my_operation"):
                await do_something()
        """
        span = await self.start_span(operation_name, tags=tags)
        
        class SpanContextManager:
            async def __aenter__(self):
                return span
            
            async def __aexit__(self, exc_type, exc_val, exc_tb):
                if exc_val:
                    span.set_error(exc_val)
                await self.end_span(span)
        
        return SpanContextManager()


_trace_manager: Optional[TraceManager] = None


def get_trace_manager() -> TraceManager:
    """获取追踪管理器单例"""
    global _trace_manager
    if _trace_manager is None:
        _trace_manager = TraceManager()
    return _trace_manager
