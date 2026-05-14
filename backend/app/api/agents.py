"""
Agent 监控 API
"""

from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.services.repositories import AgentExecutionRepository
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


class AgentExecutionResponse(BaseModel):
    """Agent 执行记录响应"""
    id: str
    task_id: str
    agent_type: str
    agent_name: str
    status: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    execution_time_ms: Optional[int] = None
    token_usage: Optional[int] = None


class AgentExecutionDetailResponse(AgentExecutionResponse):
    """Agent 执行详情响应"""
    input_data: dict = {}
    output_data: dict = {}
    execution_logs: Optional[str] = None


class AgentExecutionListResponse(BaseModel):
    """Agent 执行列表响应"""
    total: int
    items: List[AgentExecutionResponse]


@router.get("/task/{task_id}", response_model=AgentExecutionListResponse)
async def get_task_executions(
    task_id: str,
    agent_type: Optional[str] = None,
    status: Optional[str] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100)
):
    """获取任务的 Agent 执行记录"""
    execution_repo = AgentExecutionRepository()
    
    filters = {"task_id": task_id}
    if agent_type:
        filters["agent_type"] = agent_type
    if status:
        filters["status"] = status
    
    executions = await execution_repo.get_by_filters(filters, {"page": page, "size": size})
    total = await execution_repo.count(filters)
    
    items = []
    for execution in executions:
        items.append(AgentExecutionResponse(
            id=str(execution.id),
            task_id=str(execution.task_id),
            agent_type=execution.agent_type,
            agent_name=execution.agent_name,
            status=execution.status.value if hasattr(execution.status, 'value') else execution.status,
            started_at=execution.started_at.isoformat() if execution.started_at else None,
            completed_at=execution.completed_at.isoformat() if execution.completed_at else None,
            execution_time_ms=execution.execution_time_ms,
            token_usage=execution.token_usage,
        ))
    
    return AgentExecutionListResponse(total=total, items=items)


@router.get("/{execution_id}", response_model=AgentExecutionDetailResponse)
async def get_execution_detail(execution_id: str):
    """获取 Agent 执行详情"""
    execution_repo = AgentExecutionRepository()
    execution = await execution_repo.get_by_id(execution_id)
    
    if not execution:
        raise HTTPException(status_code=404, detail="执行记录不存在")
    
    return AgentExecutionDetailResponse(
        id=str(execution.id),
        task_id=str(execution.task_id),
        agent_type=execution.agent_type,
        agent_name=execution.agent_name,
        status=execution.status.value if hasattr(execution.status, 'value') else execution.status,
        started_at=execution.started_at.isoformat() if execution.started_at else None,
        completed_at=execution.completed_at.isoformat() if execution.completed_at else None,
        execution_time_ms=execution.execution_time_ms,
        token_usage=execution.token_usage,
        input_data=execution.input_data or {},
        output_data=execution.output_data or {},
        execution_logs=execution.execution_logs,
    )


@router.get("/{execution_id}/logs")
async def get_execution_logs(execution_id: str):
    """获取 Agent 执行日志"""
    execution_repo = AgentExecutionRepository()
    execution = await execution_repo.get_by_id(execution_id)
    
    if not execution:
        raise HTTPException(status_code=404, detail="执行记录不存在")
    
    return {
        "execution_id": execution_id,
        "logs": execution.execution_logs or "",
    }
