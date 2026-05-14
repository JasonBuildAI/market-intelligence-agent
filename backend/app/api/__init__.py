"""
API 路由模块
"""

from fastapi import APIRouter

from . import tasks, agents, reports, traceability, llm_configs, observability

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(tasks.router, prefix="/tasks", tags=["tasks"])
api_router.include_router(agents.router, prefix="/agents", tags=["agents"])
api_router.include_router(reports.router, prefix="/reports", tags=["reports"])
api_router.include_router(traceability.router, prefix="/traceability", tags=["traceability"])
api_router.include_router(llm_configs.router, prefix="/llm-configs", tags=["llm-configs"])
api_router.include_router(observability.router, prefix="/observability", tags=["observability"])
