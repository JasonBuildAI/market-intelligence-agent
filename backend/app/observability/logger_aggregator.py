"""
日志聚合器

集中收集和查询系统日志
"""

import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from collections import defaultdict, deque
from enum import Enum


class LogLevel(str, Enum):
    """日志级别"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


@dataclass
class LogEntry:
    """日志条目"""
    timestamp: datetime
    level: LogLevel
    logger_name: str
    message: str
    
    trace_id: Optional[str] = None
    span_id: Optional[str] = None
    
    task_id: Optional[str] = None
    agent_type: Optional[str] = None
    agent_name: Optional[str] = None
    
    metadata: Dict[str, Any] = field(default_factory=dict)
    exception: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "timestamp": self.timestamp.isoformat(),
            "level": self.level.value,
            "logger_name": self.logger_name,
            "message": self.message,
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "task_id": self.task_id,
            "agent_type": self.agent_type,
            "agent_name": self.agent_name,
            "metadata": self.metadata,
            "exception": self.exception,
        }


class LoggerAggregator:
    """
    日志聚合器
    
    集中收集、存储和查询系统日志
    """
    
    def __init__(self, max_entries: int = 10000):
        self.max_entries = max_entries
        self._logs: deque = deque(maxlen=max_entries)
        self._logs_by_level: Dict[LogLevel, deque] = {
            level: deque(maxlen=max_entries) for level in LogLevel
        }
        self._logs_by_task: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self._logs_by_agent: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        
        self._lock = asyncio.Lock()
        self._retention_days = 30
    
    async def add_log(self, entry: LogEntry) -> None:
        """添加日志条目"""
        async with self._lock:
            self._logs.append(entry)
            self._logs_by_level[entry.level].append(entry)
            
            if entry.task_id:
                self._logs_by_task[entry.task_id].append(entry)
            
            if entry.agent_name:
                agent_key = f"{entry.agent_type}:{entry.agent_name}"
                self._logs_by_agent[agent_key].append(entry)
    
    async def query(
        self,
        level: Optional[LogLevel] = None,
        task_id: Optional[str] = None,
        agent_name: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        search_text: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        查询日志
        
        Args:
            level: 日志级别过滤
            task_id: 任务 ID 过滤
            agent_name: Agent 名称过滤
            start_time: 开始时间
            end_time: 结束时间
            search_text: 搜索文本
            limit: 返回数量限制
            offset: 偏移量
            
        Returns:
            匹配的日志条目列表
        """
        async with self._lock:
            logs = list(self._logs)
        
        if level:
            logs = [l for l in logs if l.level == level]
        
        if task_id:
            logs = [l for l in logs if l.task_id == task_id]
        
        if agent_name:
            logs = [l for l in logs if l.agent_name == agent_name]
        
        if start_time:
            logs = [l for l in logs if l.timestamp >= start_time]
        
        if end_time:
            logs = [l for l in logs if l.timestamp <= end_time]
        
        if search_text:
            search_lower = search_text.lower()
            logs = [
                l for l in logs
                if search_lower in l.message.lower()
                or search_lower in str(l.metadata).lower()
            ]
        
        logs = sorted(logs, key=lambda x: x.timestamp, reverse=True)
        
        return logs[offset:offset + limit]
    
    async def get_logs_for_task(self, task_id: str) -> List[Dict[str, Any]]:
        """获取任务相关的所有日志"""
        async with self._lock:
            logs = list(self._logs_by_task.get(task_id, []))
        return [l.to_dict() for l in sorted(logs, key=lambda x: x.timestamp)]
    
    async def get_logs_for_agent(
        self,
        agent_type: str,
        agent_name: str
    ) -> List[Dict[str, Any]]:
        """获取 Agent 相关的所有日志"""
        async with self._lock:
            agent_key = f"{agent_type}:{agent_name}"
            logs = list(self._logs_by_agent.get(agent_key, []))
        return [l.to_dict() for l in sorted(logs, key=lambda x: x.timestamp)]
    
    async def get_error_summary(
        self,
        hours: int = 24
    ) -> Dict[str, Any]:
        """获取错误汇总统计"""
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        async with self._lock:
            error_logs = [
                l for l in self._logs
                if l.level in [LogLevel.ERROR, LogLevel.CRITICAL]
                and l.timestamp >= cutoff_time
            ]
        
        error_by_type: Dict[str, int] = defaultdict(int)
        error_by_task: Dict[str, int] = defaultdict(int)
        
        for log in error_logs:
            error_type = log.metadata.get("error_type", "unknown")
            error_by_type[error_type] += 1
            
            if log.task_id:
                error_by_task[log.task_id] += 1
        
        return {
            "total_errors": len(error_logs),
            "errors_by_type": dict(error_by_type),
            "errors_by_task": dict(error_by_task),
            "time_range": f"{hours}h",
        }
    
    async def get_log_stats(self) -> Dict[str, Any]:
        """获取日志统计信息"""
        async with self._lock:
            return {
                "total_logs": len(self._logs),
                "by_level": {
                    level.value: len(logs)
                    for level, logs in self._logs_by_level.items()
                },
                "by_task_count": len(self._logs_by_task),
                "by_agent_count": len(self._logs_by_agent),
                "oldest_log": (
                    self._logs[0].timestamp.isoformat()
                    if self._logs else None
                ),
                "newest_log": (
                    self._logs[-1].timestamp.isoformat()
                    if self._logs else None
                ),
            }
    
    async def cleanup_old_logs(self) -> int:
        """清理过期日志"""
        cutoff_time = datetime.utcnow() - timedelta(days=self._retention_days)
        
        async with self._lock:
            original_count = len(self._logs)
            
            self._logs = deque(
                (l for l in self._logs if l.timestamp > cutoff_time),
                maxlen=self.max_entries
            )
            
            for level in LogLevel:
                self._logs_by_level[level] = deque(
                    (l for l in self._logs_by_level[level] if l.timestamp > cutoff_time),
                    maxlen=self.max_entries
                )
            
            self._logs_by_task = {
                k: v for k, v in self._logs_by_task.items()
                if v and v[-1].timestamp > cutoff_time
            }
            
            self._logs_by_agent = {
                k: v for k, v in self._logs_by_agent.items()
                if v and v[-1].timestamp > cutoff_time
            }
            
            return original_count - len(self._logs)


_logger_aggregator: Optional[LoggerAggregator] = None


def get_logger_aggregator() -> LoggerAggregator:
    """获取日志聚合器单例"""
    global _logger_aggregator
    if _logger_aggregator is None:
        _logger_aggregator = LoggerAggregator()
    return _logger_aggregator
