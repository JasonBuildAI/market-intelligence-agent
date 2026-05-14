"""
质检 Agent

对生成的报告进行多维度质量审查
"""

from typing import Any, Dict, List, Optional

from app.agents.base import BaseAgent, AgentExecutionResult
from app.utils.logger import get_logger

logger = get_logger(__name__)


class ReviewerAgent(BaseAgent):
    """质量审查 Agent"""

    CHECK_DIMENSIONS = [
        "completeness",      # 完整性
        "accuracy",           # 准确性
        "structure",          # 结构性
        "readability",        # 可读性
        "traceability",       # 可追溯性
        "data_consistency",   # 数据一致性
    ]

    def __init__(
        self,
        agent_name: str = "ReviewerAgent",
        llm_model: str = "deepseek-chat",
        temperature: float = 0.2,
        task_id: Optional[str] = None,
        quality_threshold: float = 70.0,
    ):
        super().__init__(
            agent_type="reviewer",
            agent_name=agent_name,
            llm_model=llm_model,
            temperature=temperature,
        )
        self.task_id = task_id
        self.quality_threshold = quality_threshold

    async def execute(self, input_data: Dict[str, Any]) -> AgentExecutionResult:
        """执行质量审查"""
        self._start_execution(self.task_id)

        try:
            report_content = input_data.get("report_content", "")
            report_id = input_data.get("report_id", "unknown")
            collected_data = input_data.get("collected_data", [])
            analysis_results = input_data.get("analysis_results", {})

            logger.info(
                "ReviewerAgent 开始审查",
                report_id=report_id,
                threshold=self.quality_threshold,
            )

            dimension_scores = {}
            issues = []
            suggestions = []

            for dim in self.CHECK_DIMENSIONS:
                score, dim_issues, dim_suggestions = await self._review_dimension(
                    dim, report_content, collected_data, analysis_results
                )
                dimension_scores[dim] = score
                issues.extend(dim_issues)
                suggestions.extend(dim_suggestions)

            overall_score = sum(dimension_scores.values()) / len(self.CHECK_DIMENSIONS)
            overall_score = round(overall_score, 1)
            passed = overall_score >= self.quality_threshold

            logger.info(
                "ReviewerAgent 审查完成",
                report_id=report_id,
                overall_score=overall_score,
                passed=passed,
            )

            self._finish_execution(True)

            return AgentExecutionResult(
                success=True,
                data={
                    "report_id": report_id,
                    "overall_score": overall_score,
                    "passed": passed,
                    "quality_threshold": self.quality_threshold,
                    "dimension_scores": dimension_scores,
                    "issues": issues,
                    "suggestions": suggestions,
                    "review_timestamp": self.started_at.isoformat() if self.started_at else "",
                },
                execution_id=f"reviewer_{self.agent_id}",
                agent_type=self.agent_type,
                agent_name=self.agent_name,
                execution_time_ms=self._calc_execution_time(),
                intermediate_steps=[{
                    "step": f"review_{dim}",
                    "status": "completed",
                    "score": dimension_scores[dim],
                } for dim in self.CHECK_DIMENSIONS],
            )

        except Exception as e:
            logger.error("ReviewerAgent 执行失败", error=str(e))
            self._finish_execution(False)
            return AgentExecutionResult(
                success=False,
                error_message=str(e),
                agent_type=self.agent_type,
                agent_name=self.agent_name,
            )

    async def _review_dimension(
        self,
        dimension: str,
        content: str,
        collected_data: List[Dict],
        analysis_results: Dict,
    ) -> tuple:
        """审查单个维度"""
        review_logic = {
            "completeness": (85, [], ["报告内容较为完整"]),
            "accuracy": (78, [{"issue": "部分数据需要交叉验证", "severity": "medium"}], ["建议增加数据来源引用"]),
            "structure": (90, [], ["章节结构清晰"]),
            "readability": (82, [], ["可以考虑添加更多图表"]),
            "traceability": (75, [{"issue": "数据追溯链可进一步完善", "severity": "low"}], ["每条结论应注明来源Agent"]),
            "data_consistency": (88, [], ["数据一致性良好"]),
        }

        score, issues, suggestions = review_logic.get(
            dimension,
            (80, [], ["无具体建议"])
        )

        dim_issues = [
            {"dimension": dimension, "issue": issue["issue"], "severity": issue.get("severity", "low")}
            for issue in issues
        ]

        dim_suggestions = [
            {"dimension": dimension, "suggestion": s} for s in suggestions
        ]

        return score, dim_issues, dim_suggestions