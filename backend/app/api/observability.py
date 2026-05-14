"""
可观测性 API

提供系统监控、追踪、日志查询等接口
"""

from typing import Optional
from datetime import datetime, timedelta

from fastapi import APIRouter, Query
from pydantic import BaseModel

from app.observability.metrics import get_metrics_collector
from app.observability.tracing import get_trace_manager
from app.observability.logger_aggregator import LoggerAggregator, LogLevel, get_logger_aggregator

router = APIRouter()


# ========== 响应模型 ==========

class SystemMetricsResponse(BaseModel):
    """系统指标响应"""
    tasks: dict
    agents: dict
    api: dict
    llm: dict
    timestamp: str


class AgentMetricsResponse(BaseModel):
    """Agent 指标响应"""
    executions: list


class TraceResponse(BaseModel):
    """链路追踪响应"""
    trace_id: str
    spans: list


class LogQueryResponse(BaseModel):
    """日志查询响应"""
    logs: list
    total: int


# ========== 指标 API ==========

@router.get("/metrics/system", response_model=SystemMetricsResponse)
async def get_system_metrics():
    """获取系统级指标"""
    collector = get_metrics_collector()
    metrics = await collector.get_system_metrics()
    return metrics


@router.get("/metrics/tasks")
async def get_task_metrics(task_id: Optional[str] = None):
    """获取任务指标"""
    collector = get_metrics_collector()
    return await collector.get_task_metrics(task_id)


@router.get("/metrics/agents", response_model=AgentMetricsResponse)
async def get_agent_metrics(
    agent_type: Optional[str] = Query(None, description="Agent 类型过滤")
):
    """获取 Agent 执行指标"""
    collector = get_metrics_collector()
    executions = await collector.get_agent_metrics(agent_type)
    return {"executions": executions}


# ========== 追踪 API ==========

@router.get("/traces/{trace_id}", response_model=TraceResponse)
async def get_trace(trace_id: str):
    """获取完整链路"""
    trace_manager = get_trace_manager()
    spans = await trace_manager.get_trace(trace_id)
    return {"trace_id": trace_id, "spans": spans}


@router.get("/traces/active")
async def get_active_traces():
    """获取活跃的追踪"""
    trace_manager = get_trace_manager()
    spans = await trace_manager.get_active_spans()
    
    trace_ids = list(set(s["trace_id"] for s in spans))
    return {"active_traces": trace_ids, "active_spans": len(spans)}


# ========== 日志 API ==========

@router.get("/logs", response_model=LogQueryResponse)
async def query_logs(
    level: Optional[str] = Query(None, description="日志级别"),
    task_id: Optional[str] = Query(None, description="任务 ID"),
    agent_name: Optional[str] = Query(None, description="Agent 名称"),
    start_time: Optional[datetime] = Query(None, description="开始时间"),
    end_time: Optional[datetime] = Query(None, description="结束时间"),
    search_text: Optional[str] = Query(None, description="搜索文本"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0)
):
    """查询日志"""
    aggregator = get_logger_aggregator()
    
    log_level = LogLevel(level) if level else None
    
    logs = await aggregator.query(
        level=log_level,
        task_id=task_id,
        agent_name=agent_name,
        start_time=start_time,
        end_time=end_time,
        search_text=search_text,
        limit=limit,
        offset=offset
    )
    
    return {"logs": [l.to_dict() for l in logs], "total": len(logs)}


@router.get("/logs/task/{task_id}")
async def get_task_logs(task_id: str):
    """获取任务相关的日志"""
    aggregator = get_logger_aggregator()
    logs = await aggregator.get_logs_for_task(task_id)
    return {"task_id": task_id, "logs": logs}


@router.get("/logs/agent/{agent_type}/{agent_name}")
async def get_agent_logs(agent_type: str, agent_name: str):
    """获取 Agent 相关的日志"""
    aggregator = get_logger_aggregator()
    logs = await aggregator.get_logs_for_agent(agent_type, agent_name)
    return {"agent_type": agent_type, "agent_name": agent_name, "logs": logs}


@router.get("/logs/errors/summary")
async def get_error_summary(hours: int = Query(24, ge=1, le=168)):
    """获取错误汇总"""
    aggregator = get_logger_aggregator()
    summary = await aggregator.get_error_summary(hours)
    return summary


@router.get("/logs/stats")
async def get_log_stats():
    """获取日志统计"""
    aggregator = get_logger_aggregator()
    stats = await aggregator.get_log_stats()
    return stats


# ========== 健康检查 ==========

@router.get("/health")
async def health_check():
    """健康检查"""
    collector = get_metrics_collector()
    aggregator = get_logger_aggregator()
    
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "metrics_collector": "active",
        "logger_aggregator": "active",
    }
