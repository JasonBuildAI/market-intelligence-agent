"""
Pydantic 模型定义

用于 API 请求/响应验证
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# ========== 任务相关 ==========

class TaskBase(BaseModel):
    """任务基础模型"""
    task_name: str = Field(..., min_length=1, max_length=255)
    competitors: List[str] = Field(default_factory=list)
    analysis_dimensions: List[str] = Field(default_factory=list)
    data_sources: List[str] = Field(default_factory=list)


class TaskCreate(TaskBase):
    """创建任务请求"""
    pass


class TaskUpdate(BaseModel):
    """更新任务请求"""
    task_name: Optional[str] = None
    status: Optional[str] = None
    competitors: Optional[List[str]] = None
    analysis_dimensions: Optional[List[str]] = None


class TaskResponse(TaskBase):
    """任务响应"""
    id: str
    status: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    
    class Config:
        from_attributes = True


class TaskListResponse(BaseModel):
    """任务列表响应"""
    total: int
    items: List[TaskResponse]


# ========== Agent 执行相关 ==========

class AgentExecutionBase(BaseModel):
    """Agent 执行基础模型"""
    agent_type: str
    agent_name: str
    status: str


class AgentExecutionCreate(AgentExecutionBase):
    """创建执行记录请求"""
    task_id: str
    input_data: Dict[str, Any] = Field(default_factory=dict)


class AgentExecutionResponse(AgentExecutionBase):
    """Agent 执行响应"""
    id: str
    task_id: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    execution_time_ms: Optional[int] = None
    token_usage: Optional[int] = None
    
    class Config:
        from_attributes = True


class AgentExecutionDetailResponse(AgentExecutionResponse):
    """Agent 执行详情响应"""
    input_data: Dict[str, Any] = Field(default_factory=dict)
    output_data: Dict[str, Any] = Field(default_factory=dict)
    execution_logs: Optional[str] = None


class AgentExecutionListResponse(BaseModel):
    """Agent 执行列表响应"""
    total: int
    items: List[AgentExecutionResponse]


# ========== 采集数据相关 ==========

class CollectedDataBase(BaseModel):
    """采集数据基础模型"""
    competitor_name: str
    data_dimension: str
    data_value: str
    source_url: Optional[str] = None
    source_type: Optional[str] = None
    credibility: Optional[str] = None


class CollectedDataCreate(CollectedDataBase):
    """创建采集数据请求"""
    task_id: str
    execution_id: str


class CollectedDataResponse(CollectedDataBase):
    """采集数据响应"""
    id: str
    task_id: str
    execution_id: str
    collected_at: datetime
    
    class Config:
        from_attributes = True


# ========== 分析结果相关 ==========

class AnalysisResultBase(BaseModel):
    """分析结果基础模型"""
    analysis_type: str
    analysis_content: Dict[str, Any] = Field(default_factory=dict)
    insights: List[str] = Field(default_factory=list)
    confidence_score: Optional[float] = None


class AnalysisResultCreate(AnalysisResultBase):
    """创建分析结果请求"""
    task_id: str
    execution_id: str


class AnalysisResultResponse(AnalysisResultBase):
    """分析结果响应"""
    id: str
    task_id: str
    execution_id: str
    
    class Config:
        from_attributes = True


# ========== 报告相关 ==========

class ReportBase(BaseModel):
    """报告基础模型"""
    report_title: str
    report_summary: Optional[str] = None
    report_content: Optional[str] = None


class ReportCreate(ReportBase):
    """创建报告请求"""
    task_id: str
    execution_id: str


class ReportResponse(ReportBase):
    """报告响应"""
    id: str
    task_id: str
    quality_score: Optional[int] = None
    version: int = 1
    is_final: bool = False
    created_at: datetime
    
    class Config:
        from_attributes = True


class ReportDetailResponse(ReportResponse):
    """报告详情响应"""
    report_content: Optional[str] = None


class ReportListResponse(BaseModel):
    """报告列表响应"""
    total: int
    items: List[ReportResponse]


# ========== 质检记录相关 ==========

class ReviewRecordBase(BaseModel):
    """质检记录基础模型"""
    overall_score: Optional[int] = None
    dimension_scores: Dict[str, int] = Field(default_factory=dict)
    issues: List[Dict[str, Any]] = Field(default_factory=list)
    passed: bool = False
    feedback: Optional[str] = None


class ReviewRecordCreate(ReviewRecordBase):
    """创建质检记录请求"""
    task_id: str
    execution_id: str
    report_id: str


class ReviewRecordResponse(ReviewRecordBase):
    """质检记录响应"""
    id: str
    task_id: str
    execution_id: str
    report_id: str
    created_at: datetime
    
    class Config:
        from_attributes = True


# ========== 溯源相关 ==========

class TraceabilitySource(BaseModel):
    """溯源来源"""
    source_type: str
    source_id: Optional[str] = None
    source_url: Optional[str] = None
    agent_execution_id: Optional[str] = None


class TraceabilityConclusion(BaseModel):
    """溯源结论"""
    conclusion_id: str
    conclusion_text: Optional[str] = None
    sources: List[TraceabilitySource] = Field(default_factory=list)


class TraceabilityChainItem(BaseModel):
    """溯源链项目"""
    step: int
    agent_type: str
    output_summary: str
    timestamp: str


class TraceabilityChainResponse(BaseModel):
    """溯源链响应"""
    conclusion_id: str
    trace_chain: List[TraceabilityChainItem] = Field(default_factory=list)


class TraceabilityReportResponse(BaseModel):
    """报告溯源响应"""
    report_id: str
    conclusions: List[TraceabilityConclusion] = Field(default_factory=list)


# ========== 工作流相关 ==========

class WorkflowNodeBase(BaseModel):
    """工作流节点基础模型"""
    node_id: str
    node_type: str
    status: str


class WorkflowNodeResponse(WorkflowNodeBase):
    """工作流节点响应"""
    id: str
    task_id: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    retry_count: int = 0
    error_message: Optional[str] = None
    
    class Config:
        from_attributes = True


class WorkflowStatusResponse(BaseModel):
    """工作流状态响应"""
    task_id: str
    total_nodes: int
    status_count: Dict[str, int]
    progress: float
    nodes: Dict[str, WorkflowNodeResponse]
