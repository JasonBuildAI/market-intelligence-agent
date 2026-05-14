"""
任务管理 API
"""

import asyncio
from typing import List, Optional
from datetime import datetime

from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from app.services.repositories import TaskRepository
from app.workflow.coordinator import AgentCoordinator
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


class TaskCreateRequest(BaseModel):
    task_name: str
    competitors: List[str]
    analysis_dimensions: List[str] = ["core_features", "pricing", "technical_specs"]
    data_sources: List[str] = ["official", "github", "reviews"]


class TaskResponse(BaseModel):
    id: str
    task_name: str
    status: str
    competitors: List[str]
    analysis_dimensions: List[str]
    created_at: str
    updated_at: Optional[str] = None
    completed_at: Optional[str] = None
    progress: float = 0.0


class TaskListResponse(BaseModel):
    total: int
    items: List[TaskResponse]


@router.post("", response_model=TaskResponse)
async def create_task(request: TaskCreateRequest):
    logger.info("创建任务", task_name=request.task_name)

    task_repo = TaskRepository()
    task = await task_repo.create({
        "task_name": request.task_name,
        "status": "pending",
        "competitors": request.competitors,
        "analysis_dimensions": request.analysis_dimensions,
        "data_sources": request.data_sources,
    })

    return TaskResponse(
        id=str(task.id),
        task_name=task.task_name,
        status=task.status,
        competitors=task.competitors,
        analysis_dimensions=task.analysis_dimensions,
        created_at=task.created_at.isoformat() if task.created_at else "",
    )


@router.get("", response_model=TaskListResponse)
async def get_tasks(
    status: Optional[str] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
):
    task_repo = TaskRepository()
    filters = {}
    if status:
        filters["status"] = status

    tasks = await task_repo.get_all(filters, {"page": page, "size": size})
    total = await task_repo.count(filters)

    items = []
    for task in tasks:
        items.append(TaskResponse(
            id=str(task.id),
            task_name=task.task_name,
            status=task.status,
            competitors=task.competitors,
            analysis_dimensions=task.analysis_dimensions,
            created_at=task.created_at.isoformat() if task.created_at else "",
        ))
    return TaskListResponse(total=total, items=items)


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str):
    task_repo = TaskRepository()
    task = await task_repo.get_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    return TaskResponse(
        id=str(task.id),
        task_name=task.task_name,
        status=task.status,
        competitors=task.competitors,
        analysis_dimensions=task.analysis_dimensions,
        created_at=task.created_at.isoformat() if task.created_at else "",
    )


@router.post("/{task_id}/start")
async def start_task(task_id: str):
    """启动任务 - 运行完整的四Agent工作流"""
    logger.info("启动任务", task_id=task_id)

    task_repo = TaskRepository()
    task = await task_repo.get_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    await task_repo.update_status(task_id, "running")

    coordinator = AgentCoordinator(task_id=task_id)
    result = await coordinator.run_full_workflow(
        competitors=task.competitors,
        analysis_dimensions=task.analysis_dimensions,
        data_sources=getattr(task, 'data_sources', None),
    )

    if result["success"]:
        await task_repo.update_status(task_id, "completed")
    else:
        await task_repo.update_status(task_id, "failed")

    return {
        "message": "任务执行完成",
        "task_id": task_id,
        "success": result["success"],
        "report": result.get("report"),
        "review": result.get("review"),
        "execution_time_ms": result.get("execution_time_ms"),
    }


@router.post("/{task_id}/stop")
async def stop_task(task_id: str):
    task_repo = TaskRepository()
    task = await task_repo.get_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    await task_repo.update_status(task_id, "stopped")
    return {"message": "任务已停止", "task_id": task_id}


@router.delete("/{task_id}")
async def delete_task(task_id: str):
    task_repo = TaskRepository()
    task = await task_repo.get_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    await task_repo.delete(task_id)
    return {"message": "任务已删除", "task_id": task_id}


@router.websocket("/{task_id}/ws")
async def task_websocket(websocket: WebSocket, task_id: str):
    await websocket.accept()
    try:
        while True:
            task_repo = TaskRepository()
            task = await task_repo.get_by_id(task_id)
            if task:
                await websocket.send_json({
                    "task_id": task_id,
                    "status": task.status,
                    "progress": 0.0,
                })
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        logger.info("WebSocket 连接断开", task_id=task_id)
    except Exception as e:
        logger.error("WebSocket 错误", task_id=task_id, error=str(e))
        await websocket.close()