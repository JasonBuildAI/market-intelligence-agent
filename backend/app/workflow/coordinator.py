"""
Agent 协调器和工作流编排

实现完整工作流：Research → Analysis → Writing → Review → (Feedback Loop)
"""

import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum

from app.agents.research_agent import ResearchAgent
from app.agents.analysis_agent import AnalysisAgent
from app.agents.writer_agent import WriterAgent
from app.agents.reviewer_agent import ReviewerAgent
from app.utils.logger import get_logger

logger = get_logger(__name__)


class WorkflowStage(str, Enum):
    RESEARCH = "research"
    ANALYSIS = "analysis"
    WRITING = "writing"
    REVIEW = "review"
    FEEDBACK = "feedback"
    COMPLETE = "complete"


@dataclass
class StageResult:
    stage: WorkflowStage
    success: bool
    data: Any = None
    error: Optional[str] = None
    execution_time_ms: Optional[int] = None
    agent_execution_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class WorkflowContext:
    task_id: str
    competitors: List[str] = field(default_factory=list)
    analysis_dimensions: List[str] = field(default_factory=list)
    data_sources: List[str] = field(default_factory=list)

    current_stage: WorkflowStage = WorkflowStage.RESEARCH
    research_result: Optional[StageResult] = None
    analysis_result: Optional[StageResult] = None
    writing_result: Optional[StageResult] = None
    review_result: Optional[StageResult] = None

    max_revision_iterations: int = 3
    quality_threshold: float = 70.0
    revision_count: int = 0
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None


class AgentCoordinator:
    """Agent 协调器，编排完整工作流"""

    def __init__(self, task_id: str):
        self.task_id = task_id
        self.context = WorkflowContext(task_id=task_id)

    async def run_full_workflow(
        self,
        competitors: List[str],
        analysis_dimensions: List[str],
        data_sources: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """运行完整工作流"""
        self.context.competitors = competitors
        self.context.analysis_dimensions = analysis_dimensions
        self.context.data_sources = data_sources or ["official", "github", "social"]
        self.context.start_time = datetime.utcnow()

        logger.info("开始执行完整工作流", task_id=self.task_id, competitors=competitors)

        try:
            # 阶段1: 数据采集
            research_result = await self._run_research_phase()
            if not research_result.success:
                raise Exception(f"数据采集失败: {research_result.error}")

            # 阶段2: 数据分析
            analysis_result = await self._run_analysis_phase()
            if not analysis_result.success:
                raise Exception(f"数据分析失败: {analysis_result.error}")

            # 阶段3: 报告撰写
            writing_result = await self._run_writing_phase()
            if not writing_result.success:
                raise Exception(f"报告撰写失败: {writing_result.error}")

            # 阶段4: 质量审查
            review_result = await self._run_review_phase()

            # 反馈循环
            if not review_result.success and review_result.metadata.get("can_revise"):
                await self._run_feedback_loop()

            self.context.current_stage = WorkflowStage.COMPLETE
            self.context.end_time = datetime.utcnow()

            return {
                "success": True,
                "task_id": self.task_id,
                "competitors": self.context.competitors,
                "research_data": research_result.data,
                "analysis_data": analysis_result.data,
                "report": writing_result.data,
                "review": review_result.data,
                "revision_count": self.context.revision_count,
                "execution_time_ms": (
                    int((self.context.end_time - self.context.start_time).total_seconds() * 1000)
                    if self.context.start_time and self.context.end_time else None
                ),
            }

        except Exception as e:
            logger.error("工作流执行失败", task_id=self.task_id, error=str(e))
            return {"success": False, "task_id": self.task_id, "error": str(e)}

    async def _run_research_phase(self) -> StageResult:
        start_time = datetime.utcnow()
        try:
            agent = ResearchAgent(task_id=self.task_id, llm_model="deepseek-chat")
            result = await agent.execute({
                "competitors": self.context.competitors,
                "analysis_dimensions": self.context.analysis_dimensions,
                "data_sources": self.context.data_sources,
            })

            stage_result = StageResult(
                stage=WorkflowStage.RESEARCH,
                success=result.success,
                data=result.data,
                execution_time_ms=result.execution_time_ms,
                agent_execution_id=result.execution_id,
            )
            self.context.research_result = stage_result
            return stage_result
        except Exception as e:
            return StageResult(stage=WorkflowStage.RESEARCH, success=False, error=str(e))

    async def _run_analysis_phase(self) -> StageResult:
        start_time = datetime.utcnow()
        try:
            agent = AnalysisAgent(task_id=self.task_id, llm_model="deepseek-chat")
            result = await agent.execute({
                "competitors": self.context.competitors,
                "collected_data": (
                    self.context.research_result.data.get("collected_data", [])
                    if self.context.research_result else []
                ),
                "analysis_types": ["feature_comparison", "pricing_analysis", "swot", "insights"],
            })

            stage_result = StageResult(
                stage=WorkflowStage.ANALYSIS,
                success=result.success,
                data=result.data,
                execution_time_ms=result.execution_time_ms,
                agent_execution_id=result.execution_id,
            )
            self.context.analysis_result = stage_result
            return stage_result
        except Exception as e:
            return StageResult(stage=WorkflowStage.ANALYSIS, success=False, error=str(e))

    async def _run_writing_phase(self, is_revision: bool = False, feedback: List[str] = None) -> StageResult:
        start_time = datetime.utcnow()
        try:
            agent = WriterAgent(task_id=self.task_id, llm_model="deepseek-chat")
            result = await agent.execute({
                "competitors": self.context.competitors,
                "analysis_results": (
                    self.context.analysis_result.data
                    if self.context.analysis_result else {}
                ),
                "is_revision": is_revision,
                "revision_feedback": feedback,
            })

            stage_result = StageResult(
                stage=WorkflowStage.WRITING,
                success=result.success,
                data=result.data,
                execution_time_ms=result.execution_time_ms,
                agent_execution_id=result.execution_id,
            )
            self.context.writing_result = stage_result
            return stage_result
        except Exception as e:
            return StageResult(stage=WorkflowStage.WRITING, success=False, error=str(e))

    async def _run_review_phase(self) -> StageResult:
        start_time = datetime.utcnow()
        try:
            agent = ReviewerAgent(task_id=self.task_id, llm_model="deepseek-chat")
            result = await agent.execute({
                "report_content": (
                    self.context.writing_result.data.get("report_content", "")
                    if self.context.writing_result else ""
                ),
                "report_id": (
                    self.context.writing_result.data.get("report_id", "")
                    if self.context.writing_result else ""
                ),
                "collected_data": (
                    self.context.research_result.data.get("collected_data", [])
                    if self.context.research_result else []
                ),
                "analysis_results": (
                    self.context.analysis_result.data
                    if self.context.analysis_result else {}
                ),
            })

            review_data = result.data
            passed = review_data.get("passed", False)
            overall_score = review_data.get("overall_score", 0)

            stage_result = StageResult(
                stage=WorkflowStage.REVIEW,
                success=passed,
                data=review_data,
                execution_time_ms=result.execution_time_ms,
                agent_execution_id=result.execution_id,
                metadata={
                    "overall_score": overall_score,
                    "can_revise": not passed and self.context.revision_count < self.context.max_revision_iterations,
                }
            )
            self.context.review_result = stage_result
            return stage_result
        except Exception as e:
            return StageResult(stage=WorkflowStage.REVIEW, success=False, error=str(e))

    async def _run_feedback_loop(self) -> None:
        """反馈循环：Reviewer → Writer"""
        while (
            self.context.revision_count < self.context.max_revision_iterations
            and self.context.review_result
            and not self.context.review_result.success
        ):
            self.context.revision_count += 1
            self.context.current_stage = WorkflowStage.FEEDBACK

            suggestions = self.context.review_result.data.get("suggestions", [])
            suggestion_texts = [s["suggestion"] for s in suggestions]

            logger.info(f"第 {self.context.revision_count} 轮修订", task_id=self.task_id)

            try:
                await self._run_writing_phase(is_revision=True, feedback=suggestion_texts)
                new_review = await self._run_review_phase()

                if new_review.success:
                    logger.info("修订后通过审查", task_id=self.task_id)
                    break
            except Exception as e:
                logger.error("修订失败", task_id=self.task_id, error=str(e))
                break

        if self.context.revision_count >= self.context.max_revision_iterations:
            logger.warning("达到最大修订次数", task_id=self.task_id)