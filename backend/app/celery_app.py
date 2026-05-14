"""
Celery 应用配置

提供异步任务队列支持
"""

from celery import Celery
from app.config import settings

# 创建 Celery 应用
celery_app = Celery(
    "competitor_analysis",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.tasks.analysis_tasks",
    ],
)

# Celery 配置
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 任务超时时间 1 小时
    worker_prefetch_multiplier=1,  # 每次只预取一个任务
)


@celery_app.task(bind=True)
def debug_task(self):
    """调试任务"""
    print(f"Request: {self.request!r}")
