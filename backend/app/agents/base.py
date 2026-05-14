"""
Agent 基类模块

定义所有 Agent 的抽象基类，提供统一的执行接口、日志记录、
状态管理和数据持久化能力。
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from uuid import UUID, uuid4

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.llm_service import DeepSeekLLMService, get_llm_service
from app.services.repositories import AgentExecutionRepository


class AgentStatus(str, Enum):
    """Agent 执行状态枚举"""
    PENDING = "pending"           # 等待执行
    RUNNING = "running"           # 执行中
    COMPLETED = "completed"       # 执行完成
    FAILED = "failed"             # 执行失败
    CANCELLED = "cancelled"       # 已取消
    PAUSED = "paused"             # 已暂停


class AgentType(str, Enum):
    """Agent 类型枚举"""
    DATA_COLLECTION = "data_collection"      # 数据采集 Agent
    DATA_ANALYSIS = "data_analysis"          # 数据分析 Agent
    REPORT_GENERATION = "report_generation"  # 报告生成 Agent
    QUALITY_ASSURANCE = "quality_assurance"  # 质量保证 Agent
    COORDINATION = "coordination"            # 协调 Agent


@dataclass
class AgentExecutionResult:
    """Agent 执行结果"""
    success: bool
    data: Any = None
    error_message: Optional[str] = None
    token_usage: int = 0
    execution_time_ms: Optional[int] = None
    intermediate_outputs: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "success": self.success,
            "data": self.data,
            "error_message": self.error_message,
            "token_usage": self.token_usage,
            "execution_time_ms": self.execution_time_ms,
            "intermediate_outputs": self.intermediate_outputs,
            "metadata": self.metadata,
        }


@dataclass
class LogEntry:
    """日志条目"""
    timestamp: datetime
    level: str
    message: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "timestamp": self.timestamp.isoformat(),
            "level": self.level,
            "message": self.message,
            "metadata": self.metadata,
        }


class BaseAgent(ABC):
    """
    Agent 抽象基类

    所有竞品分析 Agent 的基类，提供：
    - 统一的执行接口
    - 结构化日志记录
    - 中间产物存储
    - 状态管理
    - 执行摘要生成
    - Repository 集成
    - LLM 服务集成
    """

    def __init__(
        self,
        agent_type: AgentType,
        agent_name: str,
        task_id: Union[int, str, UUID],
        execution_id: Optional[Union[int, str, UUID]] = None,
        session: Optional[AsyncSession] = None,
        llm_service: Optional[DeepSeekLLMService] = None,
        config: Optional[Dict[str, Any]] = None,
    ):
        """
        初始化 Agent

        Args:
            agent_type: Agent 类型
            agent_name: Agent 名称
            task_id: 关联任务 ID
            execution_id: 执行记录 ID（可选）
            session: 数据库会话（可选）
            llm_service: LLM 服务实例（可选）
            config: Agent 配置（可选）
        """
        self.agent_id = str(uuid4())
        self.agent_type = agent_type
        self.agent_name = agent_name
        self.task_id = str(task_id)
        self.execution_id = str(execution_id) if execution_id else None

        self._session = session
        self._llm_service = llm_service or get_llm_service()
        self._config = config or {}

        self._status = AgentStatus.PENDING
        self._logs: List[LogEntry] = []
        self._intermediate_outputs: List[Dict[str, Any]] = []
        self._start_time: Optional[datetime] = None
        self._end_time: Optional[datetime] = None
        self._token_usage_total = 0

        self._logger = structlog.get_logger(
            __name__,
            agent_id=self.agent_id,
            agent_type=self.agent_type.value,
            agent_name=self.agent_name,
            task_id=self.task_id,
        )

        self._execution_repo: Optional[AgentExecutionRepository] = None
        if session:
            self._execution_repo = AgentExecutionRepository(session)

    @property
    def status(self) -> AgentStatus:
        """获取当前状态"""
        return self._status

    @property
    def llm_service(self) -> DeepSeekLLMService:
        """获取 LLM 服务"""
        return self._llm_service

    @property
    def session(self) -> Optional[AsyncSession]:
        """获取数据库会话"""
        return self._session

    def _create_execution_record(self) -> Optional[Dict[str, Any]]:
        """
        创建执行记录

        Returns:
            执行记录数据字典
        """
        return {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type.value,
            "agent_name": self.agent_name,
            "task_id": self.task_id,
            "status": self._status.value,
            "started_at": self._start_time,
            "input_data": {},
        }

    async def _persist_execution(self) -> None:
        """持久化执行记录到数据库"""
        if self._execution_repo and not self.execution_id:
            try:
                execution_data = self._create_execution_record()
                execution = await self._execution_repo.create(execution_data)
                self.execution_id = str(execution.id)
                self._logger.info(
                    "execution_record_created",
                    execution_id=self.execution_id,
                )
            except Exception as e:
                self._logger.error(
                    "failed_to_create_execution_record",
                    error=str(e),
                )

    async def _update_execution(self, update_data: Dict[str, Any]) -> None:
        """
        更新执行记录

        Args:
            update_data: 更新数据
        """
        if self._execution_repo and self.execution_id:
            try:
                await self._execution_repo.update(
                    UUID(self.execution_id),
                    update_data
                )
            except Exception as e:
                self._logger.error(
                    "failed_to_update_execution_record",
                    error=str(e),
                    execution_id=self.execution_id,
                )

    def log(
        self,
        message: str,
        level: str = "info",
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        记录执行日志

        Args:
            message: 日志消息
            level: 日志级别 (debug, info, warning, error, critical)
            metadata: 额外元数据
        """
        log_entry = LogEntry(
            timestamp=datetime.utcnow(),
            level=level.upper(),
            message=message,
            metadata=metadata or {},
        )
        self._logs.append(log_entry)

        log_method = getattr(self._logger, level.lower(), self._logger.info)
        log_method(
            message,
            **(metadata or {}),
            log_entry_index=len(self._logs) - 1,
        )

    def store_intermediate(
        self,
        output: Dict[str, Any],
        output_type: Optional[str] = None
    ) -> None:
        """
        存储中间产物

        Args:
            output: 中间产物数据
            output_type: 产物类型
        """
        intermediate = {
            "timestamp": datetime.utcnow().isoformat(),
            "type": output_type or "unknown",
            "data": output,
        }
        self._intermediate_outputs.append(intermediate)
        self.log(
            f"Stored intermediate output: {output_type or 'unknown'}",
            level="debug",
            metadata={"output_type": output_type, "output_size": len(str(output))},
        )

    async def update_status(self, status: AgentStatus) -> None:
        """
        更新执行状态

        Args:
            status: 新状态
        """
        old_status = self._status
        self._status = status

        self.log(
            f"Status changed from {old_status.value} to {status.value}",
            level="info",
            metadata={"old_status": old_status.value, "new_status": status.value},
        )

        if self._execution_repo and self.execution_id:
            await self._update_execution({"status": status.value})

    async def execute(self, input_data: Dict[str, Any]) -> AgentExecutionResult:
        """
        执行 Agent 逻辑（抽象方法）

        子类必须实现此方法，定义具体的 Agent 执行逻辑。

        Args:
            input_data: 输入数据

        Returns:
            AgentExecutionResult 执行结果
        """
        raise NotImplementedError("Subclasses must implement execute()")

    async def run(self, input_data: Dict[str, Any]) -> AgentExecutionResult:
        """
        运行 Agent（包装方法）

        处理执行生命周期：初始化 -> 执行 -> 清理

        Args:
            input_data: 输入数据

        Returns:
            AgentExecutionResult 执行结果
        """
        self._start_time = datetime.utcnow()
        await self.update_status(AgentStatus.RUNNING)

        await self._persist_execution()

        if self._execution_repo and self.execution_id:
            await self._update_execution({"input_data": input_data})

        try:
            result = await self.execute(input_data)

            self._end_time = datetime.utcnow()
            execution_time_ms = int(
                (self._end_time - self._start_time).total_seconds() * 1000
            )
            result.execution_time_ms = execution_time_ms

            if result.success:
                await self.update_status(AgentStatus.COMPLETED)
            else:
                await self.update_status(AgentStatus.FAILED)

            await self._update_execution({
                "status": self._status.value,
                "output_data": result.to_dict(),
                "completed_at": self._end_time,
                "execution_time_ms": execution_time_ms,
                "token_usage": result.token_usage,
                "execution_logs": [log.to_dict() for log in self._logs],
            })

            self.log(
                "Agent execution completed",
                level="info",
                metadata={
                    "success": result.success,
                    "execution_time_ms": execution_time_ms,
                    "token_usage": result.token_usage,
                },
            )

            return result

        except Exception as e:
            self._end_time = datetime.utcnow()
            execution_time_ms = int(
                (self._end_time - self._start_time).total_seconds() * 1000
            )

            await self.update_status(AgentStatus.FAILED)

            error_result = AgentExecutionResult(
                success=False,
                error_message=str(e),
                execution_time_ms=execution_time_ms,
            )

            await self._update_execution({
                "status": AgentStatus.FAILED.value,
                "output_data": error_result.to_dict(),
                "completed_at": self._end_time,
                "execution_time_ms": execution_time_ms,
                "execution_logs": [log.to_dict() for log in self._logs],
            })

            self.log(
                "Agent execution failed",
                level="error",
                metadata={
                    "error": str(e),
                    "error_type": type(e).__name__,
                    "execution_time_ms": execution_time_ms,
                },
            )

            return error_result

    def get_execution_summary(self) -> Dict[str, Any]:
        """
        获取执行摘要

        Returns:
            执行摘要字典
        """
        execution_time_ms = None
        if self._start_time and self._end_time:
            execution_time_ms = int(
                (self._end_time - self._start_time).total_seconds() * 1000
            )
        elif self._start_time:
            execution_time_ms = int(
                (datetime.utcnow() - self._start_time).total_seconds() * 1000
            )

        return {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type.value,
            "agent_name": self.agent_name,
            "task_id": self.task_id,
            "execution_id": self.execution_id,
            "status": self._status.value,
            "start_time": self._start_time.isoformat() if self._start_time else None,
            "end_time": self._end_time.isoformat() if self._end_time else None,
            "execution_time_ms": execution_time_ms,
            "log_count": len(self._logs),
            "intermediate_output_count": len(self._intermediate_outputs),
            "token_usage_total": self._token_usage_total,
        }

    def get_logs(self) -> List[Dict[str, Any]]:
        """
        获取所有日志

        Returns:
            日志列表
        """
        return [log.to_dict() for log in self._logs]

    def get_intermediate_outputs(self) -> List[Dict[str, Any]]:
        """
        获取所有中间产物

        Returns:
            中间产物列表
        """
        return self._intermediate_outputs.copy()

    async def add_token_usage(self, tokens: int) -> None:
        """
        添加 Token 使用量

        Args:
            tokens: Token 数量
        """
        self._token_usage_total += tokens
        self.log(
            "Token usage added",
            level="debug",
            metadata={"tokens": tokens, "total": self._token_usage_total},
        )

    def _build_system_prompt(self, base_prompt: str) -> str:
        """
        构建系统提示词

        Args:
            base_prompt: 基础提示词

        Returns:
            完整的系统提示词
        """
        return f"""You are an AI agent specialized in competitor analysis.
Agent Type: {self.agent_type.value}
Agent Name: {self.agent_name}

{base_prompt}

Please provide accurate, structured, and actionable insights based on the data provided.
"""

    async def call_llm(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        store_output: bool = True,
    ) -> str:
        """
        调用 LLM 服务

        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            temperature: 温度参数
            max_tokens: 最大 Token 数
            store_output: 是否存储输出为中间产物

        Returns:
            LLM 响应内容
        """
        full_system_prompt = self._build_system_prompt(system_prompt)

        response = await self._llm_service.generate_with_system_prompt(
            system_prompt=full_system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        await self.add_token_usage(response.token_usage.total_tokens)

        if store_output:
            self.store_intermediate(
                output={
                    "system_prompt": system_prompt,
                    "user_prompt": user_prompt,
                    "response": response.content,
                    "token_usage": response.token_usage.to_dict(),
                },
                output_type="llm_response",
            )

        return response.content

    def __repr__(self) -> str:
        return (
            f"<{self.__class__.__name__} "
            f"id={self.agent_id[:8]}... "
            f"type={self.agent_type.value} "
            f"name={self.agent_name} "
            f"status={self._status.value}>"
        )
