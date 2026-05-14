"""
Agent 基类

提供所有 Agent 的统一接口和通用功能
"""

import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from datetime import datetime
from enum import Enum


class AgentType(str, Enum):
    """Agent 类型"""
    RESEARCH = "research"
    ANALYSIS = "analysis"
    WRITER = "writer"
    REVIEWER = "reviewer"


class AgentStatus(str, Enum):
    """Agent 状态"""
    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class AgentExecutionResult:
    """Agent 执行结果"""
    success: bool
    data: Any = None
    error_message: Optional[str] = None
    execution_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    agent_type: str = ""
    agent_name: str = ""
    execution_time_ms: int = 0
    token_usage: int = 0
    intermediate_steps: List[Dict[str, Any]] = field(default_factory=list)
    sources: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "data": self.data,
            "error_message": self.error_message,
            "execution_id": self.execution_id,
            "agent_type": self.agent_type,
            "agent_name": self.agent_name,
            "execution_time_ms": self.execution_time_ms,
            "token_usage": self.token_usage,
            "intermediate_steps": self.intermediate_steps,
            "sources": self.sources,
        }


class BaseAgent(ABC):
    """Agent 基类"""

    def __init__(
        self,
        agent_type: str = "generic",
        agent_name: str = "Base Agent",
        llm_model: str = "deepseek-chat",
        temperature: float = 0.7,
    ):
        self.agent_id = str(uuid.uuid4())
        self.agent_type = agent_type
        self.agent_name = agent_name
        self.llm_model = llm_model
        self.temperature = temperature
        self.status: AgentStatus = AgentStatus.IDLE
        self.current_task_id: Optional[str] = None
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None

    @abstractmethod
    async def execute(self, input_data: Any) -> AgentExecutionResult:
        """执行 Agent 任务"""
        pass

    def _start_execution(self, task_id: Optional[str] = None) -> None:
        """标记开始执行"""
        self.status = AgentStatus.RUNNING
        self.current_task_id = task_id
        self.started_at = datetime.utcnow()

    def _finish_execution(self, success: bool) -> None:
        """标记执行完成"""
        self.status = AgentStatus.COMPLETED if success else AgentStatus.FAILED
        self.completed_at = datetime.utcnow()

    def _calc_execution_time(self) -> int:
        """计算执行时间（毫秒）"""
        if self.started_at and self.completed_at:
            return int((self.completed_at - self.started_at).total_seconds() * 1000)
        return 0

    def get_status(self) -> Dict[str, Any]:
        """获取 Agent 状态"""
        return {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "agent_name": self.agent_name,
            "status": self.status.value,
            "current_task_id": self.current_task_id,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }