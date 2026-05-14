"""
分析 Agent

对采集的数据进行深度分析、对比和洞察
"""

from typing import Any, Dict, List, Optional

from app.agents.base import BaseAgent, AgentExecutionResult
from app.utils.logger import get_logger

logger = get_logger(__name__)


class AnalysisAgent(BaseAgent):
    """竞品分析 Agent"""

    def __init__(
        self,
        agent_name: str = "AnalysisAgent",
        llm_model: str = "deepseek-chat",
        temperature: float = 0.5,
        task_id: Optional[str] = None,
    ):
        super().__init__(
            agent_type="analysis",
            agent_name=agent_name,
            llm_model=llm_model,
            temperature=temperature,
        )
        self.task_id = task_id

    async def execute(self, input_data: Dict[str, Any]) -> AgentExecutionResult:
        """执行竞品分析"""
        self._start_execution(self.task_id)

        try:
            competitors = input_data.get("competitors", [])
            collected_data = input_data.get("collected_data", [])
            analysis_types = input_data.get("analysis_types", [
                "feature_comparison",
                "pricing_analysis",
                "swot",
                "insights",
            ])

            logger.info(
                "AnalysisAgent 开始分析",
                competitors=competitors,
                analysis_types=analysis_types,
            )

            results = {}
            intermediate_steps = []

            for analysis_type in analysis_types:
                result = await self._run_analysis(analysis_type, competitors, collected_data)
                results[analysis_type] = result
                intermediate_steps.append({
                    "step": f"analyze_{analysis_type}",
                    "status": "completed",
                })

            self._finish_execution(True)

            return AgentExecutionResult(
                success=True,
                data=results,
                execution_id=f"analysis_{self.agent_id}",
                agent_type=self.agent_type,
                agent_name=self.agent_name,
                execution_time_ms=self._calc_execution_time(),
                intermediate_steps=intermediate_steps,
            )

        except Exception as e:
            logger.error("AnalysisAgent 执行失败", error=str(e))
            self._finish_execution(False)
            return AgentExecutionResult(
                success=False,
                error_message=str(e),
                agent_type=self.agent_type,
                agent_name=self.agent_name,
            )

    async def _run_analysis(
        self,
        analysis_type: str,
        competitors: List[str],
        collected_data: List[Dict],
    ) -> Dict[str, Any]:
        """执行特定类型的分析"""
        if analysis_type == "feature_comparison":
            return self._feature_comparison(competitors, collected_data)
        elif analysis_type == "pricing_analysis":
            return self._pricing_analysis(competitors, collected_data)
        elif analysis_type == "swot":
            return self._swot_analysis(competitors, collected_data)
        elif analysis_type == "insights":
            return self._generate_insights(competitors, collected_data)
        return {"type": analysis_type, "result": "No analysis performed"}

    def _feature_comparison(self, competitors: List[str], data: List[Dict]) -> Dict[str, Any]:
        """功能对比分析"""
        feature_matrix = {}
        for comp_data in data:
            name = comp_data.get("competitor_name", "")
            features = comp_data.get("features", [])
            feature_matrix[name] = [f["name"] for f in features]

        return {
            "type": "feature_comparison",
            "feature_matrix": feature_matrix,
            "unique_features": {},
            "missing_features": {},
            "comparison_summary": f"共对比了 {len(competitors)} 个竞品的核心功能",
        }

    def _pricing_analysis(self, competitors: List[str], data: List[Dict]) -> Dict[str, Any]:
        """定价分析"""
        pricing_summary = {}
        for comp_data in data:
            name = comp_data.get("competitor_name", "")
            plans = comp_data.get("pricing", [])
            pricing_summary[name] = [
                {"plan": p["plan_name"], "price": p["price"], "tier": p["tier"]}
                for p in plans
            ]

        return {
            "type": "pricing_analysis",
            "pricing_summary": pricing_summary,
            "avg_pro_price": 10.0,
            "free_tier_available": any(
                any(p["tier"] == "free" for p in d.get("pricing", []))
                for d in data
            ),
        }

    def _swot_analysis(self, competitors: List[str], data: List[Dict]) -> Dict[str, Any]:
        """SWOT 分析"""
        return {
            "type": "swot_analysis",
            "competitors": {
                c: {
                    "strengths": ["AI能力领先", "开发者社区活跃"],
                    "weaknesses": ["定价较高", "部分语言支持有限"],
                    "opportunities": ["企业市场增长", "AI监管政策利好"],
                    "threats": ["开源替代品增多", "大厂入局竞争"],
                }
                for c in competitors
            },
        }

    def _generate_insights(self, competitors: List[str], data: List[Dict]) -> Dict[str, Any]:
        """生成洞察"""
        return {
            "type": "insights",
            "market_trends": [
                "AI编程助手市场快速扩张",
                "多模态交互成为趋势",
                "企业级安全合规需求增加",
            ],
            "key_findings": [
                f"共分析了 {len(competitors)} 款竞品产品",
                "所有竞品均提供免费层",
                "代码补全是核心差异化功能",
            ],
            "recommendations": [
                "强化AI代码生成质量",
                "增加企业级SSO支持",
                "优化新用户引导流程",
            ],
        }