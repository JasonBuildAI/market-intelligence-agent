"""
任务管理 API
"""

import asyncio
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from app.services.repositories import TaskRepository
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


class TaskCreateRequest(BaseModel):
    """创建任务请求"""
    task_name: str
    competitors: List[str]
    analysis_dimensions: List[str] = ["core_features", "pricing", "technical_specs"]
    data_sources: List[str] = ["official", "github", "reviews"]


class TaskResponse(BaseModel):
    """任务响应"""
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
    """任务列表响应"""
    total: int
    items: List[TaskResponse]


@router.post("", response_model=TaskResponse)
async def create_task(request: TaskCreateRequest):
    """创建分析任务"""
    logger.info(f"创建任务", task_name=request.task_name)
    
    task_repo = TaskRepository()
    task = await task_repo.create({
        "task_name": request.task_name,
        "status": "pending",
        "competitors": request.competitors,
        "analysis_dimensions": request.analysis_dimensions,
        "data_sources": request.data_sources,
    })
    
    return TaskResponse(
        id=str(task.id) if hasattr(task, 'id') else str(task["id"]),
        task_name=task.task_name if hasattr(task, 'task_name') else task["task_name"],
        status=task.status if hasattr(task, 'status') else task["status"],
        competitors=task.competitors if hasattr(task, 'competitors') else task["competitors"],
        analysis_dimensions=task.analysis_dimensions if hasattr(task, 'analysis_dimensions') else task["analysis_dimensions"],
        created_at=(task.created_at.isoformat() if hasattr(task, 'created_at') and task.created_at else task["created_at"].isoformat() if isinstance(task["created_at"], datetime) else str(task["created_at"])) if hasattr(task, 'created_at') or isinstance(task, dict) else None,
        updated_at=None,
        completed_at=None,
    )


@router.get("", response_model=TaskListResponse)
async def get_tasks(
    status: Optional[str] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100)
):
    """获取任务列表"""
    task_repo = TaskRepository()
    
    filters = {}
    if status:
        filters["status"] = status
    
    tasks = await task_repo.get_all(filters, {"page": page, "size": size})
    total = await task_repo.count(filters)
    
    items = []
    for task in tasks:
        task_dict = task if isinstance(task, dict) else task.__dict__
        items.append(TaskResponse(
            id=str(task_dict.get("id", "")),
            task_name=task_dict.get("task_name", ""),
            status=task_dict.get("status", ""),
            competitors=task_dict.get("competitors", []),
            analysis_dimensions=task_dict.get("analysis_dimensions", []),
            created_at=task_dict.get("created_at").isoformat() if hasattr(task_dict.get("created_at"), 'isoformat') else str(task_dict.get("created_at", "")),
            updated_at=None,
            completed_at=None,
        ))
    
    return TaskListResponse(total=total, items=items)


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str):
    """获取任务详情"""
    task_repo = TaskRepository()
    task = await task_repo.get_by_id(task_id)
    
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    task_dict = task if isinstance(task, dict) else task.__dict__
    return TaskResponse(
        id=str(task_dict.get("id", "")),
        task_name=task_dict.get("task_name", ""),
        status=task_dict.get("status", ""),
        competitors=task_dict.get("competitors", []),
        analysis_dimensions=task_dict.get("analysis_dimensions", []),
        created_at=task_dict.get("created_at").isoformat() if hasattr(task_dict.get("created_at"), 'isoformat') else str(task_dict.get("created_at", "")),
        updated_at=None,
        completed_at=None,
    )


@router.post("/{task_id}/start")
async def start_task(task_id: str):
    """启动任务"""
    logger.info(f"启动任务", task_id=task_id)
    
    task_repo = TaskRepository()
    task = await task_repo.get_by_id(task_id)
    
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    await task_repo.update_status(task_id, "running")
    
    return {"message": "任务已启动", "task_id": task_id}


@router.post("/{task_id}/stop")
async def stop_task(task_id: str):
    """停止任务"""
    logger.info(f"停止任务", task_id=task_id)
    
    task_repo = TaskRepository()
    task = await task_repo.get_by_id(task_id)
    
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    await task_repo.update_status(task_id, "stopped")
    
    return {"message": "任务已停止", "task_id": task_id}


@router.delete("/{task_id}")
async def delete_task(task_id: str):
    """删除任务"""
    logger.info(f"删除任务", task_id=task_id)
    
    task_repo = TaskRepository()
    task = await task_repo.get_by_id(task_id)
    
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    await task_repo.delete(task_id)
    
    return {"message": "任务已删除", "task_id": task_id}


@router.websocket("/{task_id}/ws")
async def task_websocket(websocket: WebSocket, task_id: str):
    """任务实时状态 WebSocket"""
    await websocket.accept()
    logger.info(f"WebSocket 连接建立", task_id=task_id)
    
    try:
        while True:
            # 获取任务状态
            task_repo = TaskRepository()
            task = await task_repo.get_by_id(task_id)
            
            if task:
                task_dict = task if isinstance(task, dict) else task.__dict__
                await websocket.send_json({
                    "task_id": task_id,
                    "status": task_dict.get("status", "unknown"),
                    "progress": 0.0,  # TODO: 计算实际进度
                })
            
            # 每秒更新一次
            await asyncio.sleep(1)
            
    except WebSocketDisconnect:
        logger.info(f"WebSocket 连接断开", task_id=task_id)
    except Exception as e:
        logger.error(f"WebSocket 错误", task_id=task_id, error=str(e))
        await websocket.close()
