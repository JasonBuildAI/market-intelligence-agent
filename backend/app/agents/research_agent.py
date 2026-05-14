"""
研究采集 Agent

负责从多个数据源采集竞品信息
"""

import asyncio
from typing import Any, Dict, List, Optional

from app.agents.base import BaseAgent, AgentExecutionResult
from app.utils.logger import get_logger

logger = get_logger(__name__)


class ResearchAgent(BaseAgent):
    """研究采集 Agent"""

    def __init__(
        self,
        agent_name: str = "ResearchAgent",
        llm_model: str = "deepseek-chat",
        temperature: float = 0.3,
        task_id: Optional[str] = None,
    ):
        super().__init__(
            agent_type="research",
            agent_name=agent_name,
            llm_model=llm_model,
            temperature=temperature,
        )
        self.task_id = task_id

    async def execute(self, input_data: Dict[str, Any]) -> AgentExecutionResult:
        """执行数据采集任务"""
        self._start_execution(self.task_id)

        try:
            competitor_names = self._parse_competitor_names(input_data)
            dimensions = input_data.get("analysis_dimensions", ["basic_info", "product_features"])
            sources = input_data.get("data_sources", ["official", "github", "social"])

            logger.info(
                "ResearchAgent 开始采集",
                competitors=competitor_names,
                dimensions=dimensions,
                sources=sources,
            )

            collected_data = []
            intermediate_steps = []
            source_records = []

            for competitor in competitor_names:
                competitor_data = await self._collect_competitor_data(
                    competitor, dimensions, sources
                )
                collected_data.append(competitor_data)
                intermediate_steps.append({
                    "step": f"collect_{competitor}",
                    "status": "completed",
                    "data_count": len(competitor_data.get("features", [])),
                })

                for src in sources:
                    source_records.append({
                        "source_type": src,
                        "source_url": f"https://{src}.com/{competitor}",
                        "competitor": competitor,
                        "collected_fields": dimensions,
                        "credibility": "medium",
                    })

            result_data = {
                "competitors": competitor_names,
                "collected_data": collected_data,
                "total_records": len(collected_data),
                "total_sources": len(sources),
                "total_dimensions": len(dimensions),
                "collection_timestamp": self.started_at.isoformat() if self.started_at else "",
            }

            self._finish_execution(True)

            return AgentExecutionResult(
                success=True,
                data=result_data,
                execution_id=f"research_{self.agent_id}",
                agent_type=self.agent_type,
                agent_name=self.agent_name,
                execution_time_ms=self._calc_execution_time(),
                intermediate_steps=intermediate_steps,
                sources=source_records,
            )

        except Exception as e:
            logger.error("ResearchAgent 执行失败", error=str(e))
            self._finish_execution(False)
            return AgentExecutionResult(
                success=False,
                error_message=str(e),
                agent_type=self.agent_type,
                agent_name=self.agent_name,
            )

    def _parse_competitor_names(self, input_data: Dict) -> List[str]:
        """解析竞品名称"""
        if isinstance(input_data.get("competitors"), list):
            return input_data["competitors"]
        if isinstance(input_data.get("competitor_name"), str):
            return [n.strip() for n in input_data["competitor_name"].split(",") if n.strip()]
        return ["Unknown Competitor"]

    async def _collect_competitor_data(
        self,
        competitor: str,
        dimensions: List[str],
        sources: List[str],
    ) -> Dict[str, Any]:
        """采集单个竞品的数据"""
        data = {
            "competitor_name": competitor,
            "basic_info": {
                "name": competitor,
                "description": f"{competitor} 是一款AI驱动的编程辅助工具",
            },
            "features": [],
            "pricing": [],
            "user_reviews": [],
            "technology": {},
            "collected_from": sources,
        }

        for dim in dimensions:
            if dim in ("basic_info", "basic_info"):
                data["basic_info"].update(self._mock_basic_info(competitor))
            elif dim in ("product_features", "core_features"):
                data["features"] = self._mock_features(competitor)
            elif dim in ("pricing", "pricing"):
                data["pricing"] = self._mock_pricing(competitor)

        await asyncio.sleep(0.01)
        return data

    def _mock_basic_info(self, name: str) -> Dict[str, Any]:
        return {
            "name": name,
            "website": f"https://{name.lower().replace(' ', '')}.com",
            "description": f"{name} - AI编程助手",
            "category": "AI Developer Tools",
            "target_market": ["Developers", "Enterprises"],
            "founded_year": 2022,
        }

    def _mock_features(self, name: str) -> List[Dict[str, Any]]:
        return [
            {
                "feature_id": f"{name}_f1",
                "name": "代码补全",
                "category": "core",
                "description": "基于上下文的智能代码补全",
                "is_core_feature": True,
                "maturity": "stable",
                "platforms": ["VS Code", "JetBrains"],
            },
            {
                "feature_id": f"{name}_f2",
                "name": "代码审查",
                "category": "quality",
                "description": "AI驱动的代码质量审查",
                "is_core_feature": False,
                "maturity": "beta",
                "platforms": ["VS Code"],
            },
            {
                "feature_id": f"{name}_f3",
                "name": "自然语言编程",
                "category": "innovation",
                "description": "通过自然语言描述生成代码",
                "is_core_feature": True,
                "maturity": "stable",
                "platforms": ["VS Code", "JetBrains"],
            },
        ]

    def _mock_pricing(self, name: str) -> List[Dict[str, Any]]:
        return [
            {
                "plan_name": "Free",
                "tier": "free",
                "price": 0,
                "price_unit": "month",
                "currency": "USD",
                "features_included": ["基础代码补全", "每月100次请求"],
            },
            {
                "plan_name": "Pro",
                "tier": "pro",
                "price": 10,
                "price_unit": "month",
                "currency": "USD",
                "has_free_trial": True,
                "trial_days": 14,
                "features_included": ["无限代码补全", "代码审查", "优先支持"],
            },
        ]