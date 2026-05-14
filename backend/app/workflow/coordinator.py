"""
Agent 协调器和任务编排器

实现完整的 DAG 工作流，包括 Research → Analysis → Writing → Review 闭环流程
"""

import asyncio
import json
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum

from app.agents.research_agent import ResearchAgent
from app.agents.analysis_agent import AnalysisAgent
from app.agents.writer_agent import WriterAgent
from app.agents.reviewer_agent import ReviewerAgent
from app.models.database import AgentStatus, TaskStatus
from app.services.repositories import TaskRepository, AgentExecutionRepository
from app.workflow.dag import DAGGraph, DAGNode, NodeType, NodeStatus, WorkflowEngine
from app.utils.logger import get_logger

logger = get_logger(__name__)


class WorkflowStage(str, Enum):
    """工作流阶段"""
    RESEARCH = "research"
    ANALYSIS = "analysis"
    WRITING = "writing"
    REVIEW = "review"
    FEEDBACK = "feedback"
    COMPLETE = "complete"


@dataclass
class StageResult:
    """阶段执行结果"""
    stage: WorkflowStage
    success: bool
    data: Any = None
    error: Optional[str] = None
    execution_time_ms: Optional[int] = None
    agent_execution_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class WorkflowContext:
    """工作流执行上下文"""
    task_id: str
    competitors: List[str]
    analysis_dimensions: List[str]
    data_sources: List[str]
    current_stage: WorkflowStage = WorkflowStage.RESEARCH
    
    # 各阶段结果
    research_result: Optional[StageResult] = None
    analysis_result: Optional[StageResult] = None
    writing_result: Optional[StageResult] = None
    review_result: Optional[StageResult] = None
    
    # 配置参数
    max_revision_iterations: int = 3
    quality_threshold: float = 70.0
    
    # 统计信息
    revision_count: int = 0
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "task_id": self.task_id,
            "competitors": self.competitors,
            "analysis_dimensions": self.analysis_dimensions,
            "data_sources": self.data_sources,
            "current_stage": self.current_stage.value,
            "revision_count": self.revision_count,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
        }


class AgentCoordinator:
    """
    Agent 协调器
    
    负责协调多个 Agent 的协作，实现完整的工作流编排
    """
    
    def __init__(self, task_id: str):
        self.task_id = task_id
        self.context = WorkflowContext(
            task_id=task_id,
            competitors=[],
            analysis_dimensions=[],
            data_sources=["official", "github", "social"]
        )
        self.workflow_engine = WorkflowEngine(max_concurrent=3)
        self._setup_workflow_engine()
        
    def _setup_workflow_engine(self):
        """设置工作流引擎"""
        self.workflow_engine.register_executor(NodeType.RESEARCH, self._execute_research_node)
        self.workflow_engine.register_executor(NodeType.ANALYSIS, self._execute_analysis_node)
        self.workflow_engine.register_executor(NodeType.WRITING, self._execute_writing_node)
        self.workflow_engine.register_executor(NodeType.REVIEW, self._execute_review_node)
        
    async def run_full_workflow(
        self,
        competitors: List[str],
        analysis_dimensions: List[str],
        data_sources: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        运行完整工作流
        
        执行 Research → Analysis → Writing → Review → (Feedback Loop) → Complete 流程
        
        Args:
            competitors: 竞品列表
            analysis_dimensions: 分析维度列表
            data_sources: 数据来源列表
            
        Returns:
            工作流执行结果
        """
        self.context.competitors = competitors
        self.context.analysis_dimensions = analysis_dimensions
        if data_sources:
            self.context.data_sources = data_sources
        self.context.start_time = datetime.utcnow()
        
        logger.info(
            "开始执行完整工作流",
            task_id=self.task_id,
            competitors=competitors,
            dimensions=analysis_dimensions
        )
        
        try:
            # 阶段1: 数据采集
            logger.info("阶段1: 开始数据采集", task_id=self.task_id)
            research_result = await self._run_research_phase()
            if not research_result.success:
                raise Exception(f"数据采集失败: {research_result.error}")
            
            # 阶段2: 数据分析
            logger.info("阶段2: 开始数据分析", task_id=self.task_id)
            analysis_result = await self._run_analysis_phase()
            if not analysis_result.success:
                raise Exception(f"数据分析失败: {analysis_result.error}")
            
            # 阶段3: 报告撰写
            logger.info("阶段3: 开始报告撰写", task_id=self.task_id)
            writing_result = await self._run_writing_phase()
            if not writing_result.success:
                raise Exception(f"报告撰写失败: {writing_result.error}")
            
            # 阶段4: 质量审查
            logger.info("阶段4: 开始质量审查", task_id=self.task_id)
            review_result = await self._run_review_phase()
            
            # 反馈循环: 如果审查不通过，重新撰写
            if not review_result.success and review_result.metadata.get("can_revise"):
                await self._run_feedback_loop()
            
            # 阶段5: 完成
            self.context.current_stage = WorkflowStage.COMPLETE
            self.context.end_time = datetime.utcnow()
            
            logger.info(
                "工作流执行完成",
                task_id=self.task_id,
                revision_count=self.context.revision_count
            )
            
            return {
                "success": True,
                "task_id": self.task_id,
                "competitors": self.context.competitors,
                "research_result": self.context.research_result.to_dict() if self.context.research_result else None,
                "analysis_result": self.context.analysis_result.to_dict() if self.context.analysis_result else None,
                "writing_result": self.context.writing_result.to_dict() if self.context.writing_result else None,
                "review_result": self.context.review_result.to_dict() if self.context.review_result else None,
                "revision_count": self.context.revision_count,
                "execution_time_ms": (
                    (self.context.end_time - self.context.start_time).total_seconds() * 1000
                    if self.context.start_time and self.context.end_time else None
                ),
            }
            
        except Exception as e:
            logger.error("工作流执行失败", task_id=self.task_id, error=str(e))
            return {
                "success": False,
                "task_id": self.task_id,
                "error": str(e),
                "current_stage": self.context.current_stage.value,
            }
    
    async def _run_research_phase(self) -> StageResult:
        """执行研究采集阶段"""
        start_time = datetime.utcnow()
        
        try:
            research_agent = ResearchAgent(
                task_id=self.task_id,
                agent_name="ResearchAgent"
            )
            
            result = await research_agent.execute({
                "competitor_name": ", ".join(self.context.competitors),
                "analysis_dimensions": self.context.analysis_dimensions,
                "data_sources": self.context.data_sources
            })
            
            execution_time_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
            
            stage_result = StageResult(
                stage=WorkflowStage.RESEARCH,
                success=result.success,
                data=result.data,
                execution_time_ms=execution_time_ms,
                agent_execution_id=getattr(result, 'execution_id', None)
            )
            
            self.context.research_result = stage_result
            self.context.current_stage = WorkflowStage.ANALYSIS
            
            return stage_result
            
        except Exception as e:
            return StageResult(
                stage=WorkflowStage.RESEARCH,
                success=False,
                error=str(e)
            )
    
    async def _run_analysis_phase(self) -> StageResult:
        """执行分析阶段"""
        start_time = datetime.utcnow()
        
        try:
            analysis_agent = AnalysisAgent(
                llm_model="deepseek-chat"
            )
            
            result = await analysis_agent.execute(
                task_id=int(self.task_id) if self.task_id.isdigit() else 0,
                competitors=self.context.competitors,
                analysis_types=["feature_comparison", "pricing_analysis", "swot", "insights"]
            )
            
            execution_time_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
            
            stage_result = StageResult(
                stage=WorkflowStage.ANALYSIS,
                success=result.get("success", False),
                data=result,
                execution_time_ms=execution_time_ms
            )
            
            self.context.analysis_result = stage_result
            self.context.current_stage = WorkflowStage.WRITING
            
            return stage_result
            
        except Exception as e:
            return StageResult(
                stage=WorkflowStage.ANALYSIS,
                success=False,
                error=str(e)
            )
    
    async def _run_writing_phase(self) -> StageResult:
        """执行报告撰写阶段"""
        start_time = datetime.utcnow()
        
        try:
            writer_agent = WriterAgent(
                session=None,
                task_id=int(self.task_id) if self.task_id.isdigit() else 0
            )
            
            result = await writer_agent.execute({
                "competitors": self.context.competitors,
                "analysis_results": self.context.analysis_result.data.get("results", []) if self.context.analysis_result else [],
                "collected_data": self.context.research_result.data if self.context.research_result else []
            })
            
            execution_time_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
            
            stage_result = StageResult(
                stage=WorkflowStage.WRITING,
                success=result.get("success", False),
                data=result,
                execution_time_ms=execution_time_ms
            )
            
            self.context.writing_result = stage_result
            self.context.current_stage = WorkflowStage.REVIEW
            
            return stage_result
            
        except Exception as e:
            return StageResult(
                stage=WorkflowStage.WRITING,
                success=False,
                error=str(e)
            )
    
    async def _run_review_phase(self) -> StageResult:
        """执行质量审查阶段"""
        start_time = datetime.utcnow()
        
        try:
            reviewer_agent = ReviewerAgent(
                session=None,
                task_id=int(self.task_id) if self.task_id.isdigit() else 0
            )
            
            result = await reviewer_agent.execute({
                "report_id": self.context.writing_result.data.get("report_id") if self.context.writing_result else None,
                "report_content": "",
                "collected_data": [],
                "analysis_results": []
            })
            
            execution_time_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
            
            overall_score = result.get("overall_score", 0)
            passed = result.get("passed", False)
            
            stage_result = StageResult(
                stage=WorkflowStage.REVIEW,
                success=passed,
                data=result,
                execution_time_ms=execution_time_ms,
                metadata={
                    "overall_score": overall_score,
                    "quality_threshold": self.context.quality_threshold,
                    "can_revise": (
                        self.context.revision_count < self.context.max_revision_iterations
                        and not passed
                    )
                }
            )
            
            self.context.review_result = stage_result
            self.context.current_stage = WorkflowStage.COMPLETE
            
            return stage_result
            
        except Exception as e:
            return StageResult(
                stage=WorkflowStage.REVIEW,
                success=False,
                error=str(e)
            )
    
    async def _run_feedback_loop(self) -> None:
        """执行反馈循环: Review → Writer"""
        logger.info(
            "进入反馈循环",
            task_id=self.task_id,
            revision=self.context.revision_count + 1
        )
        
        while (
            self.context.revision_count < self.context.max_revision_iterations
            and self.context.review_result
            and not self.context.review_result.success
        ):
            self.context.revision_count += 1
            self.context.current_stage = WorkflowStage.FEEDBACK
            
            suggestions = self.context.review_result.data.get("suggestions", [])
            
            logger.info(
                "执行第 {0} 轮修订".format(self.context.revision_count),
                task_id=self.task_id,
                suggestions=suggestions
            )
            
            try:
                writer_agent = WriterAgent(
                    session=None,
                    task_id=int(self.task_id) if self.task_id.isdigit() else 0
                )
                
                revision_result = await writer_agent.execute({
                    "competitors": self.context.competitors,
                    "analysis_results": self.context.analysis_result.data.get("results", []) if self.context.analysis_result else [],
                    "collected_data": self.context.research_result.data if self.context.research_result else [],
                    "revision_feedback": suggestions,
                    "is_revision": True
                })
                
                if revision_result.get("success"):
                    self.context.writing_result.data.update(revision_result)
                    self.context.writing_result.success = True
                
                new_review = await self._run_review_phase()
                self.context.review_result = new_review
                
                if new_review.success:
                    logger.info("修订后通过审查", task_id=self.task_id)
                    break
                    
            except Exception as e:
                logger.error("修订失败", task_id=self.task_id, error=str(e))
                break
        
        if self.context.revision_count >= self.context.max_revision_iterations:
            logger.warning(
                "达到最大修订次数",
                task_id=self.task_id,
                revision_count=self.context.revision_count
            )
    
    async def _execute_research_node(self, node: DAGNode, input_data: Dict) -> Dict[str, Any]:
        """执行研究节点"""
        logger.info("执行研究节点", node_id=node.node_id)
        return await self._run_research_phase()
    
    async def _execute_analysis_node(self, node: DAGNode, input_data: Dict) -> Dict[str, Any]:
        """执行分析节点"""
        logger.info("执行分析节点", node_id=node.node_id)
        return await self._run_analysis_phase()
    
    async def _execute_writing_node(self, node: DAGNode, input_data: Dict) -> Dict[str, Any]:
        """执行撰写节点"""
        logger.info("执行撰写节点", node_id=node.node_id)
        return await self._run_writing_phase()
    
    async def _execute_review_node(self, node: DAGNode, input_data: Dict) -> Dict[str, Any]:
        """执行审查节点"""
        logger.info("执行审查节点", node_id=node.node_id)
        return await self._run_review_phase()


class DAGWorkflowBuilder:
    """DAG 工作流构建器"""
    
    @staticmethod
    def build_competitor_analysis_dag(
        competitors: List[str],
        dimensions: List[str]
    ) -> DAGGraph:
        """
        构建竞品分析的 DAG 工作流
        
        Args:
            competitors: 竞品列表
            dimensions: 分析维度
            
        Returns:
            配置好的 DAG 图
        """
        graph = DAGGraph()
        
        # 添加研究节点 (可并行处理多个竞品)
        for i, competitor in enumerate(competitors):
            research_node = DAGNode(
                node_id=f"research_{competitor}",
                node_type=NodeType.RESEARCH,
                name=f"研究 {competitor}",
                agent_type="research",
                dependencies=[]
            )
            graph.add_node(research_node)
        
        # 聚合节点 - 等待所有研究完成
        aggregate_node = DAGNode(
            node_id="aggregate",
            node_type=NodeType.AGGREGATE,
            name="聚合数据",
            agent_type="coordinator",
            dependencies=[f"research_{c}" for c in competitors]
        )
        graph.add_node(aggregate_node)
        
        # 分析节点
        analysis_node = DAGNode(
            node_id="analysis",
            node_type=NodeType.ANALYSIS,
            name="竞品分析",
            agent_type="analysis",
            dependencies=["aggregate"]
        )
        graph.add_node(analysis_node)
        
        # 撰写节点
        writing_node = DAGNode(
            node_id="writing",
            node_type=NodeType.WRITING,
            name="生成报告",
            agent_type="writer",
            dependencies=["analysis"]
        )
        graph.add_node(writing_node)
        
        # 审查节点
        review_node = DAGNode(
            node_id="review",
            node_type=NodeType.REVIEW,
            name="质量审查",
            agent_type="reviewer",
            dependencies=["writing"]
        )
        graph.add_node(review_node)
        
        return graph
