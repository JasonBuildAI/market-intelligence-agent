"""
AI 驱动竞品分析 Agent 协作系统 - 数据模型包

本模块包含所有数据库模型和 Pydantic 模式定义
"""

from .database import (
    Base,
    AnalysisTask,
    AgentExecution,
    CollectedData,
    AnalysisResult,
    GeneratedReport,
    ReviewRecord,
    TraceabilityLink,
    WorkflowNode,
    TaskStatus,
    AgentType,
    AgentStatus,
    DataDimension,
    SourceType,
    AnalysisType,
    NodeType,
    NodeStatus,
)

from .schemas import (
    # 任务相关
    AnalysisTaskCreate,
    AnalysisTaskUpdate,
    AnalysisTaskResponse,
    AnalysisTaskList,
    # Agent 执行相关
    AgentExecutionCreate,
    AgentExecutionUpdate,
    AgentExecutionResponse,
    AgentExecutionList,
    # 采集数据相关
    CollectedDataCreate,
    CollectedDataResponse,
    CollectedDataList,
    # 分析结果相关
    AnalysisResultCreate,
    AnalysisResultResponse,
    AnalysisResultList,
    # 报告相关
    GeneratedReportCreate,
    GeneratedReportUpdate,
    GeneratedReportResponse,
    GeneratedReportList,
    # 质检记录相关
    ReviewRecordCreate,
    ReviewRecordResponse,
    ReviewRecordList,
    # 溯源链路相关
    TraceabilityLinkCreate,
    TraceabilityLinkResponse,
    TraceabilityLinkList,
    # 工作流节点相关
    WorkflowNodeCreate,
    WorkflowNodeUpdate,
    WorkflowNodeResponse,
    WorkflowNodeList,
    # 通用响应
    PaginatedResponse,
    ErrorResponse,
    SuccessResponse,
)

__all__ = [
    # 数据库模型
    "Base",
    "AnalysisTask",
    "AgentExecution",
    "CollectedData",
    "AnalysisResult",
    "GeneratedReport",
    "ReviewRecord",
    "TraceabilityLink",
    "WorkflowNode",
    # 枚举类型
    "TaskStatus",
    "AgentType",
    "AgentStatus",
    "DataDimension",
    "SourceType",
    "AnalysisType",
    "NodeType",
    "NodeStatus",
    # Pydantic 模式
    "AnalysisTaskCreate",
    "AnalysisTaskUpdate",
    "AnalysisTaskResponse",
    "AnalysisTaskList",
    "AgentExecutionCreate",
    "AgentExecutionUpdate",
    "AgentExecutionResponse",
    "AgentExecutionList",
    "CollectedDataCreate",
    "CollectedDataResponse",
    "CollectedDataList",
    "AnalysisResultCreate",
    "AnalysisResultResponse",
    "AnalysisResultList",
    "GeneratedReportCreate",
    "GeneratedReportUpdate",
    "GeneratedReportResponse",
    "GeneratedReportList",
    "ReviewRecordCreate",
    "ReviewRecordResponse",
    "ReviewRecordList",
    "TraceabilityLinkCreate",
    "TraceabilityLinkResponse",
    "TraceabilityLinkList",
    "WorkflowNodeCreate",
    "WorkflowNodeUpdate",
    "WorkflowNodeResponse",
    "WorkflowNodeList",
    "PaginatedResponse",
    "ErrorResponse",
    "SuccessResponse",
]
