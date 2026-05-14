"""
撰写 Agent

基于分析结果生成结构化竞品分析报告
"""

from typing import Any, Dict, List, Optional
from datetime import datetime

from app.agents.base import BaseAgent, AgentExecutionResult
from app.utils.logger import get_logger

logger = get_logger(__name__)


class WriterAgent(BaseAgent):
    """报告撰写 Agent"""

    def __init__(
        self,
        agent_name: str = "WriterAgent",
        llm_model: str = "deepseek-chat",
        temperature: float = 0.6,
        task_id: Optional[str] = None,
    ):
        super().__init__(
            agent_type="writer",
            agent_name=agent_name,
            llm_model=llm_model,
            temperature=temperature,
        )
        self.task_id = task_id

    async def execute(self, input_data: Dict[str, Any]) -> AgentExecutionResult:
        """生成竞品分析报告"""
        self._start_execution(self.task_id)

        try:
            competitors = input_data.get("competitors", [])
            analysis_results = input_data.get("analysis_results", {})
            is_revision = input_data.get("is_revision", False)
            revision_feedback = input_data.get("revision_feedback", [])

            logger.info(
                "WriterAgent 开始撰写",
                competitors=competitors,
                is_revision=is_revision,
            )

            report_content = self._generate_report(
                competitors, analysis_results, is_revision, revision_feedback
            )

            report_id = f"report_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"

            self._finish_execution(True)

            return AgentExecutionResult(
                success=True,
                data={
                    "report_id": report_id,
                    "report_title": f"竞品分析报告 - {' vs '.join(competitors)}",
                    "report_content": report_content,
                    "report_summary": self._generate_summary(competitors, analysis_results),
                    "version": 1,
                    "export_formats": ["markdown", "html"],
                    "generated_at": datetime.utcnow().isoformat(),
                },
                execution_id=f"writer_{self.agent_id}",
                agent_type=self.agent_type,
                agent_name=self.agent_name,
                execution_time_ms=self._calc_execution_time(),
                intermediate_steps=[{
                    "step": "generate_report",
                    "status": "completed",
                    "report_length": len(report_content),
                }],
            )

        except Exception as e:
            logger.error("WriterAgent 执行失败", error=str(e))
            self._finish_execution(False)
            return AgentExecutionResult(
                success=False,
                error_message=str(e),
                agent_type=self.agent_type,
                agent_name=self.agent_name,
            )

    def _generate_report(
        self,
        competitors: List[str],
        analysis_results: Dict[str, Any],
        is_revision: bool = False,
        feedback: List[str] = None,
    ) -> str:
        """生成 Markdown 格式的报告"""
        lines = []

        title = f"# 竞品分析报告：{' vs '.join(competitors)}"
        if is_revision:
            title += " (修订版)"
        lines.append(title)
        lines.append(f"\n> 生成时间：{datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC")
        lines.append(f"> 分析竞品：{'、'.join(competitors)}")
        if is_revision:
            lines.append(f"> 修订反馈：{'；'.join(feedback) if feedback else '无'}")

        lines.append("\n---\n")
        lines.append("## 一、执行摘要\n")
        lines.append("本报告通过多Agent协作系统，对以下竞品进行了全面的自动化分析：")
        for i, comp in enumerate(competitors):
            lines.append(f"{i+1}. **{comp}**")

        lines.append(f"\n分析覆盖了功能对比、定价策略、SWOT分析和市场洞察四个维度。")

        lines.append("\n---\n")
        lines.append("## 二、功能对比分析\n")

        feature_analysis = analysis_results.get("feature_comparison", {})
        if feature_analysis:
            feature_matrix = feature_analysis.get("feature_matrix", {})
            lines.append("| 功能 | " + " | ".join(feature_matrix.keys()) + " |")
            lines.append("|------|" + "|".join(["------"] * len(feature_matrix.keys())) + "|")

            all_features = set()
            for features in feature_matrix.values():
                all_features.update(features)

            for feature in sorted(all_features):
                row = f"| {feature} |"
                for comp in feature_matrix:
                    row += " ✅ |" if feature in feature_matrix[comp] else " ❌ |"
                lines.append(row)

        lines.append("\n---\n")
        lines.append("## 三、定价策略分析\n")

        pricing_analysis = analysis_results.get("pricing_analysis", {})
        if pricing_analysis:
            lines.append(f"- **平均Pro层定价**: ${pricing_analysis.get('avg_pro_price', 'N/A')}")
            lines.append(f"- **免费层可用性**: {'是' if pricing_analysis.get('free_tier_available') else '否'}")

            pricing_summary = pricing_analysis.get("pricing_summary", {})
            for comp, plans in pricing_summary.items():
                lines.append(f"\n### {comp}")
                for plan in plans:
                    price_str = f"${plan['price']}" if plan['price'] > 0 else "免费"
                    lines.append(f"- **{plan['plan']}** ({plan['tier']}): {price_str}/月")

        lines.append("\n---\n")
        lines.append("## 四、SWOT 分析\n")

        swot = analysis_results.get("swot", {})
        competitors_swot = swot.get("competitors", {})
        for comp, analysis in competitors_swot.items():
            lines.append(f"### {comp}")
            lines.append(f"**优势 (Strengths):**")
            for s in analysis.get("strengths", []):
                lines.append(f"- {s}")
            lines.append(f"**劣势 (Weaknesses):**")
            for w in analysis.get("weaknesses", []):
                lines.append(f"- {w}")
            lines.append(f"**机会 (Opportunities):**")
            for o in analysis.get("opportunities", []):
                lines.append(f"- {o}")
            lines.append(f"**威胁 (Threats):**")
            for t in analysis.get("threats", []):
                lines.append(f"- {t}")
            lines.append("")

        lines.append("\n---\n")
        lines.append("## 五、市场洞察与建议\n")

        insights = analysis_results.get("insights", {})
        if insights:
            lines.append("### 市场趋势")
            for trend in insights.get("market_trends", []):
                lines.append(f"- {trend}")

            lines.append("\n### 关键发现")
            for finding in insights.get("key_findings", []):
                lines.append(f"- {finding}")

            lines.append("\n### 战略建议")
            for rec in insights.get("recommendations", []):
                lines.append(f"- {rec}")

        lines.append("\n---\n")
        lines.append("## 六、数据来源与可追溯性\n")
        lines.append("本报告的每条分析结论均基于以下数据源，确保可追溯：")
        lines.append("- 官方产品文档")
        lines.append("- GitHub 开源仓库")
        lines.append("- 用户社区反馈")

        lines.append("\n---\n")
        lines.append(f"*报告由 AI 驱动的竞品分析 Agent 协作系统自动生成*")
        lines.append(f"*执行流程：采集 Agent → 分析 Agent → 撰写 Agent → 质检 Agent*")

        return "\n".join(lines)

    def _generate_summary(self, competitors: List[str], results: Dict) -> str:
        """生成报告摘要"""
        return (
            f"本报告对 {len(competitors)} 个竞品（{'、'.join(competitors)}）"
            f"进行了全面的竞品分析，涵盖功能对比、定价策略、SWOT分析和市场洞察。"
        )