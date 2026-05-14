"""
AI 驱动竞品分析 Agent 协作系统 - SQLAlchemy 数据库模型

使用 SQLAlchemy 2.0 语法定义所有数据库表结构
"""

import enum
from datetime import datetime
from typing import List, Optional, Any

from sqlalchemy import (
    String,
    Text,
    Integer,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Enum as SQLEnum,
    JSON,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
)


class Base(DeclarativeBase):
    """SQLAlchemy 基础模型类"""
    pass


# ==================== 枚举类型定义 ====================

class TaskStatus(str, enum.Enum):
    """任务状态枚举"""
    PENDING = "pending"           # 待处理
    RUNNING = "running"           # 运行中
    PAUSED = "paused"             # 已暂停
    COMPLETED = "completed"       # 已完成
    FAILED = "failed"             # 失败
    CANCELLED = "cancelled"       # 已取消


class AgentType(str, enum.Enum):
    """Agent 类型枚举"""
    DATA_COLLECTOR = "data_collector"       # 数据采集 Agent
    DATA_ANALYZER = "data_analyzer"         # 数据分析 Agent
    REPORT_GENERATOR = "report_generator"   # 报告生成 Agent
    QUALITY_REVIEWER = "quality_reviewer"   # 质检 Agent
    COORDINATOR = "coordinator"             # 协调 Agent


class AgentStatus(str, enum.Enum):
    """Agent 执行状态枚举"""
    PENDING = "pending"           # 待执行
    RUNNING = "running"           # 执行中
    COMPLETED = "completed"       # 已完成
    FAILED = "failed"             # 失败
    TIMEOUT = "timeout"           # 超时
    RETRYING = "retrying"         # 重试中


class DataDimension(str, enum.Enum):
    """数据维度枚举"""
    PRODUCT_FEATURES = "product_features"       # 产品功能
    PRICING = "pricing"                         # 定价策略
    MARKET_POSITIONING = "market_positioning"   # 市场定位
    USER_REVIEWS = "user_reviews"               # 用户评价
    TECHNOLOGY = "technology"                   # 技术架构
    MARKETING = "marketing"                     # 营销策略
    SALES_CHANNELS = "sales_channels"           # 销售渠道
    CUSTOMER_SERVICE = "customer_service"       # 客户服务
    COMPANY_INFO = "company_info"               # 公司信息
    FINANCIAL = "financial"                     # 财务数据


class SourceType(str, enum.Enum):
    """数据来源类型枚举"""
    OFFICIAL_WEBSITE = "official_website"       # 官方网站
    APP_STORE = "app_store"                     # 应用商店
    SOCIAL_MEDIA = "social_media"               # 社交媒体
    NEWS = "news"                               # 新闻报道
    FORUM = "forum"                             # 论坛社区
    THIRD_PARTY = "third_party"                 # 第三方平台
    REPORT = "report"                           # 行业报告
    API = "api"                                 # API 接口


class AnalysisType(str, enum.Enum):
    """分析类型枚举"""
    COMPETITIVE_POSITION = "competitive_position"   # 竞争定位
    SWOT = "swot"                                   # SWOT 分析
    FEATURE_COMPARISON = "feature_comparison"       # 功能对比
    PRICE_ANALYSIS = "price_analysis"               # 价格分析
    TREND_PREDICTION = "trend_prediction"           # 趋势预测
    SENTIMENT_ANALYSIS = "sentiment_analysis"       # 情感分析
    GAP_ANALYSIS = "gap_analysis"                   # 差距分析


class NodeType(str, enum.Enum):
    """工作流节点类型枚举"""
    START = "start"                             # 开始节点
    DATA_COLLECTION = "data_collection"         # 数据采集节点
    DATA_PROCESSING = "data_processing"         # 数据处理节点
    ANALYSIS = "analysis"                       # 分析节点
    REPORT_GENERATION = "report_generation"     # 报告生成节点
    QUALITY_CHECK = "quality_check"             # 质量检查节点
    HUMAN_REVIEW = "human_review"               # 人工审核节点
    END = "end"                                 # 结束节点


class NodeStatus(str, enum.Enum):
    """工作流节点状态枚举"""
    PENDING = "pending"           # 待执行
    RUNNING = "running"           # 执行中
    COMPLETED = "completed"       # 已完成
    FAILED = "failed"             # 失败
    SKIPPED = "skipped"           # 已跳过
    WAITING = "waiting"           # 等待中


# ==================== 数据库表定义 ====================

class AnalysisTask(Base):
    """
    分析任务表
    
    存储竞品分析任务的基本信息和状态
    """
    __tablename__ = "analysis_tasks"
    __table_args__ = (
        Index("idx_task_status", "status"),
        Index("idx_task_created_at", "created_at"),
        Index("idx_task_name", "task_name"),
        {"comment": "分析任务表"},
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="任务ID"
    )
    task_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="任务名称"
    )
    status: Mapped[TaskStatus] = mapped_column(
        SQLEnum(TaskStatus),
        nullable=False,
        default=TaskStatus.PENDING,
        comment="任务状态"
    )
    competitors: Mapped[list] = mapped_column(
        JSON,
        nullable=False,
        default=list,
        comment="竞品列表，JSON数组格式"
    )
    analysis_dimensions: Mapped[list] = mapped_column(
        JSON,
        nullable=False,
        default=list,
        comment="分析维度，JSON数组格式"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        comment="更新时间"
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True,
        comment="完成时间"
    )
    error_message: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="错误信息"
    )

    # 关系定义
    agent_executions: Mapped[List["AgentExecution"]] = relationship(
        "AgentExecution",
        back_populates="task",
        cascade="all, delete-orphan"
    )
    collected_data: Mapped[List["CollectedData"]] = relationship(
        "CollectedData",
        back_populates="task",
        cascade="all, delete-orphan"
    )
    analysis_results: Mapped[List["AnalysisResult"]] = relationship(
        "AnalysisResult",
        back_populates="task",
        cascade="all, delete-orphan"
    )
    generated_reports: Mapped[List["GeneratedReport"]] = relationship(
        "GeneratedReport",
        back_populates="task",
        cascade="all, delete-orphan"
    )
    review_records: Mapped[List["ReviewRecord"]] = relationship(
        "ReviewRecord",
        back_populates="task",
        cascade="all, delete-orphan"
    )
    traceability_links: Mapped[List["TraceabilityLink"]] = relationship(
        "TraceabilityLink",
        back_populates="task",
        cascade="all, delete-orphan"
    )
    workflow_nodes: Mapped[List["WorkflowNode"]] = relationship(
        "WorkflowNode",
        back_populates="task",
        cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<AnalysisTask(id={self.id}, name='{self.task_name}', status='{self.status.value}')>"


class AgentExecution(Base):
    """
    Agent 执行记录表
    
    记录每个 Agent 的执行过程和结果
    """
    __tablename__ = "agent_executions"
    __table_args__ = (
        Index("idx_exec_task_id", "task_id"),
        Index("idx_exec_agent_type", "agent_type"),
        Index("idx_exec_status", "status"),
        Index("idx_exec_started_at", "started_at"),
        {"comment": "Agent执行记录表"},
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="执行ID"
    )
    task_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("analysis_tasks.id", ondelete="CASCADE"),
        nullable=False,
        comment="关联任务ID"
    )
    agent_type: Mapped[AgentType] = mapped_column(
        SQLEnum(AgentType),
        nullable=False,
        comment="Agent类型"
    )
    agent_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Agent名称"
    )
    status: Mapped[AgentStatus] = mapped_column(
        SQLEnum(AgentStatus),
        nullable=False,
        default=AgentStatus.PENDING,
        comment="执行状态"
    )
    input_data: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
        comment="输入数据，JSON格式"
    )
    output_data: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
        comment="输出数据，JSON格式"
    )
    execution_logs: Mapped[Optional[list]] = mapped_column(
        JSON,
        nullable=True,
        default=list,
        comment="执行日志，JSON数组格式"
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True,
        comment="开始时间"
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True,
        comment="完成时间"
    )
    execution_time_ms: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="执行耗时(毫秒)"
    )
    token_usage: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Token使用量"
    )

    # 关系定义
    task: Mapped["AnalysisTask"] = relationship("AnalysisTask", back_populates="agent_executions")
    collected_data: Mapped[List["CollectedData"]] = relationship(
        "CollectedData",
        back_populates="agent_execution",
        cascade="all, delete-orphan"
    )
    analysis_results: Mapped[List["AnalysisResult"]] = relationship(
        "AnalysisResult",
        back_populates="agent_execution",
        cascade="all, delete-orphan"
    )
    generated_reports: Mapped[List["GeneratedReport"]] = relationship(
        "GeneratedReport",
        back_populates="agent_execution",
        cascade="all, delete-orphan"
    )
    review_records: Mapped[List["ReviewRecord"]] = relationship(
        "ReviewRecord",
        back_populates="agent_execution",
        cascade="all, delete-orphan"
    )
    traceability_links: Mapped[List["TraceabilityLink"]] = relationship(
        "TraceabilityLink",
        back_populates="agent_execution",
        cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<AgentExecution(id={self.id}, agent='{self.agent_name}', status='{self.status.value}')>"


class CollectedData(Base):
    """
    采集数据表
    
    存储从各种来源采集的原始数据
    """
    __tablename__ = "collected_data"
    __table_args__ = (
        Index("idx_data_task_id", "task_id"),
        Index("idx_data_execution_id", "execution_id"),
        Index("idx_data_competitor", "competitor_name"),
        Index("idx_data_dimension", "data_dimension"),
        Index("idx_data_source_type", "source_type"),
        Index("idx_data_collected_at", "collected_at"),
        {"comment": "采集数据表"},
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="数据ID"
    )
    task_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("analysis_tasks.id", ondelete="CASCADE"),
        nullable=False,
        comment="关联任务ID"
    )
    execution_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("agent_executions.id", ondelete="CASCADE"),
        nullable=False,
        comment="关联执行ID"
    )
    competitor_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="竞品名称"
    )
    data_dimension: Mapped[DataDimension] = mapped_column(
        SQLEnum(DataDimension),
        nullable=False,
        comment="数据维度"
    )
    data_value: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        comment="数据值，JSON格式"
    )
    source_url: Mapped[Optional[str]] = mapped_column(
        String(2048),
        nullable=True,
        comment="数据来源URL"
    )
    source_type: Mapped[SourceType] = mapped_column(
        SQLEnum(SourceType),
        nullable=False,
        comment="数据来源类型"
    )
    credibility: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=1.0,
        comment="数据可信度(0-1)"
    )
    collected_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        comment="采集时间"
    )
    raw_content: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="原始内容"
    )

    # 关系定义
    task: Mapped["AnalysisTask"] = relationship("AnalysisTask", back_populates="collected_data")
    agent_execution: Mapped["AgentExecution"] = relationship("AgentExecution", back_populates="collected_data")

    def __repr__(self) -> str:
        return f"<CollectedData(id={self.id}, competitor='{self.competitor_name}', dimension='{self.data_dimension.value}')>"


class AnalysisResult(Base):
    """
    分析结果表
    
    存储 AI 分析生成的结果和洞察
    """
    __tablename__ = "analysis_results"
    __table_args__ = (
        Index("idx_result_task_id", "task_id"),
        Index("idx_result_execution_id", "execution_id"),
        Index("idx_result_analysis_type", "analysis_type"),
        Index("idx_result_confidence", "confidence_score"),
        {"comment": "分析结果表"},
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="结果ID"
    )
    task_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("analysis_tasks.id", ondelete="CASCADE"),
        nullable=False,
        comment="关联任务ID"
    )
    execution_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("agent_executions.id", ondelete="CASCADE"),
        nullable=False,
        comment="关联执行ID"
    )
    analysis_type: Mapped[AnalysisType] = mapped_column(
        SQLEnum(AnalysisType),
        nullable=False,
        comment="分析类型"
    )
    analysis_content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="分析内容"
    )
    insights: Mapped[list] = mapped_column(
        JSON,
        nullable=False,
        default=list,
        comment="洞察列表，JSON数组格式"
    )
    confidence_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
        comment="置信度分数(0-1)"
    )

    # 关系定义
    task: Mapped["AnalysisTask"] = relationship("AnalysisTask", back_populates="analysis_results")
    agent_execution: Mapped["AgentExecution"] = relationship("AgentExecution", back_populates="analysis_results")

    def __repr__(self) -> str:
        return f"<AnalysisResult(id={self.id}, type='{self.analysis_type.value}', confidence={self.confidence_score})>"


class GeneratedReport(Base):
    """
    报告表
    
    存储生成的竞品分析报告
    """
    __tablename__ = "generated_reports"
    __table_args__ = (
        Index("idx_report_task_id", "task_id"),
        Index("idx_report_execution_id", "execution_id"),
        Index("idx_report_is_final", "is_final"),
        Index("idx_report_quality_score", "quality_score"),
        Index("idx_report_created_at", "created_at"),
        {"comment": "报告表"},
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="报告ID"
    )
    task_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("analysis_tasks.id", ondelete="CASCADE"),
        nullable=False,
        comment="关联任务ID"
    )
    execution_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("agent_executions.id", ondelete="CASCADE"),
        nullable=False,
        comment="关联执行ID"
    )
    report_title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="报告标题"
    )
    report_content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="报告内容"
    )
    report_summary: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="报告摘要"
    )
    quality_score: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
        comment="质量评分(0-100)"
    )
    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        comment="版本号"
    )
    is_final: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="是否为最终版本"
    )
    file_path: Mapped[Optional[str]] = mapped_column(
        String(512),
        nullable=True,
        comment="文件存储路径"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        comment="创建时间"
    )

    # 关系定义
    task: Mapped["AnalysisTask"] = relationship("AnalysisTask", back_populates="generated_reports")
    agent_execution: Mapped["AgentExecution"] = relationship("AgentExecution", back_populates="generated_reports")
    review_records: Mapped[List["ReviewRecord"]] = relationship(
        "ReviewRecord",
        back_populates="report",
        cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<GeneratedReport(id={self.id}, title='{self.report_title}', version={self.version}, is_final={self.is_final})>"


class ReviewRecord(Base):
    """
    质检记录表
    
    存储报告质量检查结果
    """
    __tablename__ = "review_records"
    __table_args__ = (
        Index("idx_review_task_id", "task_id"),
        Index("idx_review_execution_id", "execution_id"),
        Index("idx_review_report_id", "report_id"),
        Index("idx_review_passed", "passed"),
        Index("idx_review_created_at", "created_at"),
        {"comment": "质检记录表"},
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="记录ID"
    )
    task_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("analysis_tasks.id", ondelete="CASCADE"),
        nullable=False,
        comment="关联任务ID"
    )
    execution_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("agent_executions.id", ondelete="CASCADE"),
        nullable=False,
        comment="关联执行ID"
    )
    report_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("generated_reports.id", ondelete="CASCADE"),
        nullable=False,
        comment="关联报告ID"
    )
    overall_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        comment="总体评分(0-100)"
    )
    dimension_scores: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
        comment="各维度评分，JSON格式"
    )
    issues: Mapped[list] = mapped_column(
        JSON,
        nullable=False,
        default=list,
        comment="问题列表，JSON数组格式"
    )
    passed: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="是否通过质检"
    )
    feedback: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="反馈信息"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        comment="创建时间"
    )

    # 关系定义
    task: Mapped["AnalysisTask"] = relationship("AnalysisTask", back_populates="review_records")
    agent_execution: Mapped["AgentExecution"] = relationship("AgentExecution", back_populates="review_records")
    report: Mapped["GeneratedReport"] = relationship("GeneratedReport", back_populates="review_records")

    def __repr__(self) -> str:
        return f"<ReviewRecord(id={self.id}, score={self.overall_score}, passed={self.passed})>"


class TraceabilityLink(Base):
    """
    溯源链路表
    
    存储分析结论与数据源的关联关系
    """
    __tablename__ = "traceability_links"
    __table_args__ = (
        Index("idx_trace_task_id", "task_id"),
        Index("idx_trace_conclusion_id", "conclusion_id"),
        Index("idx_trace_source_type", "source_type"),
        Index("idx_trace_agent_exec_id", "agent_execution_id"),
        Index("idx_trace_created_at", "created_at"),
        {"comment": "溯源链路表"},
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="链路ID"
    )
    task_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("analysis_tasks.id", ondelete="CASCADE"),
        nullable=False,
        comment="关联任务ID"
    )
    conclusion_id: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        comment="结论唯一标识"
    )
    conclusion_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="结论文本"
    )
    source_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="来源类型"
    )
    source_id: Mapped[Optional[str]] = mapped_column(
        String(64),
        nullable=True,
        comment="来源ID"
    )
    source_url: Mapped[Optional[str]] = mapped_column(
        String(2048),
        nullable=True,
        comment="来源URL"
    )
    agent_execution_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("agent_executions.id", ondelete="CASCADE"),
        nullable=False,
        comment="关联Agent执行ID"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        comment="创建时间"
    )

    # 关系定义
    task: Mapped["AnalysisTask"] = relationship("AnalysisTask", back_populates="traceability_links")
    agent_execution: Mapped["AgentExecution"] = relationship("AgentExecution", back_populates="traceability_links")

    def __repr__(self) -> str:
        return f"<TraceabilityLink(id={self.id}, conclusion_id='{self.conclusion_id}', source_type='{self.source_type}')>"


class WorkflowNode(Base):
    """
    工作流节点表
    
    存储工作流执行过程中的节点状态
    """
    __tablename__ = "workflow_nodes"
    __table_args__ = (
        Index("idx_node_task_id", "task_id"),
        Index("idx_node_node_id", "node_id"),
        Index("idx_node_type", "node_type"),
        Index("idx_node_status", "status"),
        Index("idx_node_started_at", "started_at"),
        {"comment": "工作流节点表"},
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="节点记录ID"
    )
    task_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("analysis_tasks.id", ondelete="CASCADE"),
        nullable=False,
        comment="关联任务ID"
    )
    node_id: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        comment="节点唯一标识"
    )
    node_type: Mapped[NodeType] = mapped_column(
        SQLEnum(NodeType),
        nullable=False,
        comment="节点类型"
    )
    status: Mapped[NodeStatus] = mapped_column(
        SQLEnum(NodeStatus),
        nullable=False,
        default=NodeStatus.PENDING,
        comment="节点状态"
    )
    input_data: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
        comment="输入数据，JSON格式"
    )
    output_data: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
        comment="输出数据，JSON格式"
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True,
        comment="开始时间"
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True,
        comment="完成时间"
    )
    retry_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="重试次数"
    )
    error_message: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="错误信息"
    )

    # 关系定义
    task: Mapped["AnalysisTask"] = relationship("AnalysisTask", back_populates="workflow_nodes")

    def __repr__(self) -> str:
        return f"<WorkflowNode(id={self.id}, node_id='{self.node_id}', type='{self.node_type.value}', status='{self.status.value}')>"
