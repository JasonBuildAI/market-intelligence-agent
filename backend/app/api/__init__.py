"""
API 路由模块
"""

from fastapi import APIRouter

from . import tasks, agents, reports, traceability

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(tasks.router, prefix="/tasks", tags=["tasks"])
api_router.include_router(agents.router, prefix="/agents", tags=["agents"])
api_router.include_router(reports.router, prefix="/reports", tags=["reports"])
api_router.include_router(traceability.router, prefix="/traceability", tags=["traceability"])
