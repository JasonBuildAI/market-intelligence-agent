"""
指标收集器

收集和聚合系统运行指标
"""

import time
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from collections import defaultdict
import asyncio


@dataclass
class MetricPoint:
    """指标数据点"""
    name: str
    value: float
    labels: Dict[str, str] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    metric_type: str = "gauge"


@dataclass
class AggregatedMetric:
    """聚合后的指标"""
    name: str
    count: int
    sum: float
    avg: float
    min: float
    max: float
    labels: Dict[str, str] = field(default_factory=dict)


class MetricsCollector:
    """
    指标收集器
    
    收集系统运行时的各类指标：
    - 任务执行指标
    - Agent 执行指标
    - API 调用指标
    - 资源使用指标
    """
    
    def __init__(self):
        self._metrics: List[MetricPoint] = []
        self._counters: Dict[str, float] = defaultdict(float)
        self._gauges: Dict[str, float] = {}
        self._histograms: Dict[str, List[float]] = defaultdict(list)
        self._task_metrics: Dict[str, Dict[str, Any]] = {}
        self._agent_metrics: Dict[str, Dict[str, Any]] = {}
        
        self._lock = asyncio.Lock()
        self._retention_days = 7
        
    async def record_task_start(self, task_id: str, task_type: str) -> None:
        """记录任务开始"""
        async with self._lock:
            self._task_metrics[task_id] = {
                "task_id": task_id,
                "task_type": task_type,
                "status": "running",
                "start_time": datetime.utcnow(),
                "agent_executions": [],
            }
            
            self._counters["tasks_started_total"] += 1
            self._counters["tasks_running"] += 1
            
            await self._add_metric("task_started", 1, {"task_type": task_type})
    
    async def record_task_complete(
        self,
        task_id: str,
        success: bool,
        duration_ms: Optional[int] = None
    ) -> None:
        """记录任务完成"""
        async with self._lock:
            if task_id in self._task_metrics:
                metric = self._task_metrics[task_id]
                metric["status"] = "completed" if success else "failed"
                metric["end_time"] = datetime.utcnow()
                
                if duration_ms:
                    metric["duration_ms"] = duration_ms
                else:
                    start_time = metric.get("start_time")
                    if start_time:
                        metric["duration_ms"] = int(
                            (datetime.utcnow() - start_time).total_seconds() * 1000
                        )
                
                self._task_metrics[task_id] = metric
            
            self._counters["tasks_running"] = max(0, self._counters["tasks_running"] - 1)
            
            if success:
                self._counters["tasks_completed_total"] += 1
            else:
                self._counters["tasks_failed_total"] += 1
            
            await self._add_metric(
                "task_completed",
                1,
                {"success": str(success)}
            )
    
    async def record_agent_execution(
        self,
        task_id: str,
        agent_type: str,
        agent_name: str,
        status: str,
        duration_ms: Optional[int] = None,
        token_usage: Optional[int] = None
    ) -> None:
        """记录 Agent 执行"""
        async with self._lock:
            execution_id = f"{task_id}_{agent_type}_{int(time.time() * 1000)}"
            
            execution_metric = {
                "execution_id": execution_id,
                "task_id": task_id,
                "agent_type": agent_type,
                "agent_name": agent_name,
                "status": status,
                "start_time": datetime.utcnow(),
                "duration_ms": duration_ms,
                "token_usage": token_usage,
            }
            
            if task_id in self._task_metrics:
                self._task_metrics[task_id]["agent_executions"].append(execution_metric)
            
            self._agent_metrics[execution_id] = execution_metric
            
            self._counters[f"agent_executions_total_{agent_type}"] += 1
            
            if duration_ms:
                self._record_histogram(f"agent_duration_ms_{agent_type}", duration_ms)
            
            if token_usage:
                self._record_histogram(f"agent_token_usage_{agent_type}", token_usage)
    
    async def record_api_call(
        self,
        endpoint: str,
        method: str,
        status_code: int,
        duration_ms: int
    ) -> None:
        """记录 API 调用"""
        async with self._lock:
            self._counters[f"api_calls_total_{endpoint}"] += 1
            
            if status_code >= 400:
                self._counters["api_errors_total"] += 1
            
            self._record_histogram("api_duration_ms", duration_ms)
            
            await self._add_metric(
                "api_call",
                1,
                {
                    "endpoint": endpoint,
                    "method": method,
                    "status": str(status_code)
                }
            )
    
    async def record_llm_call(
        self,
        provider: str,
        model: str,
        tokens: int,
        duration_ms: int,
        success: bool
    ) -> None:
        """记录 LLM 调用"""
        async with self._lock:
            self._counters["llm_calls_total"] += 1
            self._counters["llm_tokens_total"] += tokens
            
            if not success:
                self._counters["llm_errors_total"] += 1
            
            self._record_histogram("llm_duration_ms", duration_ms)
            self._record_histogram("llm_tokens", tokens)
    
    async def _add_metric(
        self,
        name: str,
        value: float,
        labels: Optional[Dict[str, str]] = None,
        metric_type: str = "gauge"
    ) -> None:
        """添加指标"""
        point = MetricPoint(
            name=name,
            value=value,
            labels=labels or {},
            metric_type=metric_type
        )
        self._metrics.append(point)
    
    def _record_histogram(self, name: str, value: float) -> None:
        """记录直方图数据"""
        self._histograms[name].append(value)
    
    async def get_system_metrics(self) -> Dict[str, Any]:
        """获取系统指标"""
        async with self._lock:
            return {
                "tasks": {
                    "total_started": self._counters["tasks_started_total"],
                    "running": self._counters["tasks_running"],
                    "completed": self._counters["tasks_completed_total"],
                    "failed": self._counters["tasks_failed_total"],
                },
                "agents": {
                    "total_executions": sum(
                        v for k, v in self._counters.items()
                        if k.startswith("agent_executions_total")
                    ),
                },
                "api": {
                    "total_calls": sum(
                        v for k, v in self._counters.items()
                        if k.startswith("api_calls_total")
                    ),
                    "total_errors": self._counters["api_errors_total"],
                },
                "llm": {
                    "total_calls": self._counters["llm_calls_total"],
                    "total_tokens": self._counters["llm_tokens_total"],
                    "total_errors": self._counters["llm_errors_total"],
                },
                "timestamp": datetime.utcnow().isoformat(),
            }
    
    async def get_task_metrics(self, task_id: Optional[str] = None) -> Dict[str, Any]:
        """获取任务指标"""
        async with self._lock:
            if task_id:
                return self._task_metrics.get(task_id, {})
            return self._task_metrics
    
    async def get_agent_metrics(
        self,
        agent_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """获取 Agent 执行指标"""
        async with self._lock:
            metrics = list(self._agent_metrics.values())
            if agent_type:
                metrics = [m for m in metrics if m["agent_type"] == agent_type]
            return metrics
    
    async def get_histogram_stats(self, name: str) -> AggregatedMetric:
        """获取直方图统计"""
        async with self._lock:
            values = self._histograms.get(name, [])
            if not values:
                return AggregatedMetric(
                    name=name,
                    count=0,
                    sum=0,
                    avg=0,
                    min=0,
                    max=0
                )
            
            return AggregatedMetric(
                name=name,
                count=len(values),
                sum=sum(values),
                avg=sum(values) / len(values),
                min=min(values),
                max=max(values)
            )
    
    async def cleanup_old_metrics(self) -> int:
        """清理过期的指标数据"""
        async with self._lock:
            cutoff_time = datetime.utcnow() - timedelta(days=self._retention_days)
            original_count = len(self._metrics)
            
            self._metrics = [
                m for m in self._metrics
                if m.timestamp > cutoff_time
            ]
            
            return original_count - len(self._metrics)


_metrics_collector: Optional[MetricsCollector] = None


def get_metrics_collector() -> MetricsCollector:
    """获取指标收集器单例"""
    global _metrics_collector
    if _metrics_collector is None:
        _metrics_collector = MetricsCollector()
    return _metrics_collector
