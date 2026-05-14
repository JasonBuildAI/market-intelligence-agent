"""
分析 Agent (Analysis Agent)

分析采集 Agent 的数据，生成功能对比矩阵、定价策略分析、SWOT 分析等
"""

import os
import json
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from dataclasses import dataclass, asdict
from enum import Enum

from langchain_core.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_openai import ChatOpenAI

from app.models.database import (
    AnalysisType,
    AgentType,
    AgentStatus,
    DataDimension
)
from app.services.repositories import (
    CollectedDataRepository,
    AnalysisResultRepository,
    AgentExecutionRepository
)
from app.services.vector_service import ChromaDBService


@dataclass
class AnalysisInsight:
    """分析洞察"""
    insight_type: str
    content: str
    confidence: float
    evidence: List[str]
    competitor: Optional[str] = None


@dataclass
class FeatureComparison:
    """功能对比"""
    feature_name: str
    category: str
    competitors: Dict[str, Dict[str, Any]]
    importance: str
    notes: str


@dataclass
class PricingAnalysis:
    """定价分析"""
    competitor: str
    pricing_tiers: List[Dict[str, Any]]
    billing_model: str
    price_range: Dict[str, float]
    value_proposition: str


@dataclass
class SWOTItem:
    """SWOT 分析项"""
    category: str
    content: str
    competitor: str
    confidence: float
    evidence: List[str]


class AnalysisAgent:
    """
    分析 Agent
    
    负责分析采集的数据，生成:
    - 功能对比矩阵
    - 定价策略分析
    - SWOT 分析
    - 洞察和发现
    """
    
    SYSTEM_PROMPT = """你是一个专业的竞品分析专家。你的任务是分析采集的竞品数据，生成深入的分析报告。

你需要:
1. 客观分析数据，避免主观偏见
2. 基于事实和证据得出结论
3. 识别关键差异和竞争优势
4. 提供可操作的洞察

请确保分析结果结构清晰、数据准确、洞察深刻。"""

    FEATURE_COMPARISON_PROMPT = """你是一个产品功能分析专家。请分析以下竞品的功能数据，生成功能对比矩阵。

竞品数据:
{data}

请分析并输出 JSON 格式:
```json
{
    "features": [
        {
            "feature_name": "功能名称",
            "category": "功能分类",
            "competitors": {
                "竞品A": {"has_feature": true, "details": "具体描述", "quality": "高/中/低"},
                "竞品B": {"has_feature": false, "details": "", "quality": "N/A"}
            },
            "importance": "核心/重要/一般",
            "notes": "备注说明"
        }
    ],
    "summary": "功能对比总结",
    "key_differences": ["关键差异1", "关键差异2"],
    "recommendations": ["建议1", "建议2"]
}
```

注意事项:
- 识别所有竞品共有的核心功能
- 找出每个竞品的独特功能
- 评估功能质量和成熟度
- 提供客观的功能对比
"""

    PRICING_ANALYSIS_PROMPT = """你是一个定价策略分析专家。请分析以下竞品的定价数据，生成定价策略分析。

定价数据:
{data}

请分析并输出 JSON 格式:
```json
{
    "pricing_comparison": [
        {
            "competitor": "竞品名称",
            "pricing_tiers": [
                {"tier": "套餐名称", "price": "价格", "features": ["包含功能"]}
            ],
            "billing_model": "计费模式",
            "price_range": {"min": 0, "max": 100},
            "value_proposition": "价值主张"
        }
    ],
    "market_positioning": {
        "premium": ["高端竞品"],
        "mid_market": ["中端竞品"],
        "budget": ["经济型竞品"]
    },
    "pricing_strategy": "定价策略分析",
    "competitive_advantages": ["优势1", "优势2"],
    "recommendations": ["建议1", "建议2"]
}
```

注意事项:
- 比较不同定价层级
- 分析计费模式差异
- 评估性价比
- 识别定价策略特点
"""

    SWOT_ANALYSIS_PROMPT = """你是一个战略分析专家。请基于以下竞品数据，为每个竞品生成 SWOT 分析。

竞品数据:
{data}

请分析并输出 JSON 格式:
```json
{
    "swot_analysis": [
        {
            "competitor": "竞品名称",
            "strengths": [
                {"content": "优势描述", "evidence": ["证据1"], "confidence": 0.85}
            ],
            "weaknesses": [
                {"content": "劣势描述", "evidence": ["证据1"], "confidence": 0.75}
            ],
            "opportunities": [
                {"content": "机会描述", "evidence": ["证据1"], "confidence": 0.70}
            ],
            "threats": [
                {"content": "威胁描述", "evidence": ["证据1"], "confidence": 0.65}
            ]
        }
    ],
    "competitive_landscape": "竞争格局分析",
    "strategic_implications": ["战略启示1", "战略启示2"]
}
```

注意事项:
- 优势/劣势基于内部因素
- 机会/威胁基于外部因素
- 每个结论都需要证据支持
- 评估每个结论的可信度
"""

    INSIGHT_EXTRACTION_PROMPT = """你是一个商业洞察专家。请从以下分析数据中提取关键洞察。

分析数据:
{data}

请提取并输出 JSON 格式:
```json
{
    "insights": [
        {
            "insight_type": "类型 (market_trend/competitive_advantage/threat/opportunity/risk)",
            "title": "洞察标题",
            "content": "洞察内容",
            "confidence": 0.85,
            "evidence": ["证据1", "证据2"],
            "impact": "高/中/低",
            "urgency": "紧急/重要/一般",
            "action_items": ["行动建议1", "行动建议2"]
        }
    ],
    "key_findings": ["关键发现1", "关键发现2"],
    "overall_confidence": 0.80
}
```

注意事项:
- 提取有数据支持的洞察
- 区分事实和推论
- 评估洞察的重要性和紧迫性
- 提供可执行的建议
"""

    def __init__(
        self,
        llm_model: str = "gpt-4o-mini",
        temperature: float = 0.2
    ):
        self.agent_type = AgentType.DATA_ANALYZER
        self.agent_name = "AnalysisAgent"
        self.llm = ChatOpenAI(
            model=llm_model,
            temperature=temperature,
            api_key=os.getenv("OPENAI_API_KEY")
        )
        self.execution_id: Optional[int] = None
        self.task_id: Optional[int] = None
        self.vector_service = ChromaDBService()
        self.parser = JsonOutputParser()
        
        # 初始化 Prompts
        self.feature_prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(self.SYSTEM_PROMPT),
            HumanMessagePromptTemplate.from_template(self.FEATURE_COMPARISON_PROMPT)
        ])
        
        self.pricing_prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(self.SYSTEM_PROMPT),
            HumanMessagePromptTemplate.from_template(self.PRICING_ANALYSIS_PROMPT)
        ])
        
        self.swot_prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(self.SYSTEM_PROMPT),
            HumanMessagePromptTemplate.from_template(self.SWOT_ANALYSIS_PROMPT)
        ])
        
        self.insight_prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(self.SYSTEM_PROMPT),
            HumanMessagePromptTemplate.from_template(self.INSIGHT_EXTRACTION_PROMPT)
        ])
    
    async def log(self, message: str, level: str = "info"):
        """记录执行日志"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": level,
            "message": message
        }
        
        print(f"[{level.upper()}] {self.agent_name}: {message}")
        
        return log_entry
    
    async def execute(
        self,
        task_id: int,
        competitors: List[str],
        analysis_types: Optional[List[str]] = None,
        db_session = None
    ) -> Dict[str, Any]:
        """
        执行分析任务
        
        Args:
            task_id: 任务ID
            competitors: 竞品列表
            analysis_types: 分析类型列表 (feature_comparison, pricing_analysis, swot, insights)
            db_session: 数据库会话
            
        Returns:
            分析结果
        """
        self.task_id = task_id
        
        if analysis_types is None:
            analysis_types = ["feature_comparison", "pricing_analysis", "swot", "insights"]
        
        await self.log(f"开始分析任务，竞品: {competitors}")
        
        execution_logs = []
        results = {}
        
        try:
            # 创建执行记录
            if db_session:
                exec_repo = AgentExecutionRepository(db_session)
                execution = await exec_repo.create({
                    "task_id": task_id,
                    "agent_type": self.agent_type,
                    "agent_name": self.agent_name,
                    "status": AgentStatus.RUNNING,
                    "input_data": {
                        "competitors": competitors,
                        "analysis_types": analysis_types
                    },
                    "started_at": datetime.utcnow()
                })
                self.execution_id = execution.id
            
            # 1. 加载采集数据
            await self.log("加载采集数据")
            collected_data = await self._load_collected_data(db_session, competitors)
            execution_logs.append(await self.log(f"加载完成，共 {len(collected_data)} 条数据"))
            
            if not collected_data:
                raise ValueError("没有找到采集数据，请先执行采集任务")
            
            # 2. 功能对比分析
            if "feature_comparison" in analysis_types:
                await self.log("开始功能对比分析")
                feature_result = await self._analyze_features(collected_data, competitors)
                results["feature_comparison"] = feature_result
                await self._save_analysis_result(
                    db_session, AnalysisType.FEATURE_COMPARISON,
                    feature_result, feature_result.get("overall_confidence", 0.7)
                )
                execution_logs.append(await self.log("功能对比分析完成"))
            
            # 3. 定价策略分析
            if "pricing_analysis" in analysis_types:
                await self.log("开始定价策略分析")
                pricing_result = await self._analyze_pricing(collected_data, competitors)
                results["pricing_analysis"] = pricing_result
                await self._save_analysis_result(
                    db_session, AnalysisType.PRICE_ANALYSIS,
                    pricing_result, pricing_result.get("overall_confidence", 0.7)
                )
                execution_logs.append(await self.log("定价策略分析完成"))
            
            # 4. SWOT 分析
            if "swot" in analysis_types:
                await self.log("开始 SWOT 分析")
                swot_result = await self._analyze_swot(collected_data, competitors)
                results["swot_analysis"] = swot_result
                await self._save_analysis_result(
                    db_session, AnalysisType.SWOT,
                    swot_result, swot_result.get("overall_confidence", 0.7)
                )
                execution_logs.append(await self.log("SWOT 分析完成"))
            
            # 5. 洞察提取
            if "insights" in analysis_types:
                await self.log("开始提取洞察")
                insights_result = await self._extract_insights(results)
                results["insights"] = insights_result
                await self._save_analysis_result(
                    db_session, AnalysisType.COMPETITIVE_POSITION,
                    insights_result, insights_result.get("overall_confidence", 0.7)
                )
                execution_logs.append(await self.log("洞察提取完成"))
            
            # 6. 保存到向量数据库
            await self.log("保存分析结果到向量数据库")
            await self._save_insights_to_vector_db(task_id, results)
            execution_logs.append(await self.log("向量数据保存完成"))
            
            # 更新执行状态
            if db_session and self.execution_id:
                exec_repo = AgentExecutionRepository(db_session)
                await exec_repo.update(self.execution_id, {
                    "status": AgentStatus.COMPLETED,
                    "output_data": {
                        "analysis_types": analysis_types,
                        "competitors": competitors,
                        "results_summary": {k: "completed" for k in results.keys()}
                    },
                    "completed_at": datetime.utcnow()
                })
            
            await self.log("分析任务完成")
            
            return {
                "success": True,
                "task_id": task_id,
                "competitors": competitors,
                "results": results,
                "logs": execution_logs
            }
            
        except Exception as e:
            error_msg = str(e)
            await self.log(f"分析任务失败: {error_msg}", level="error")
            
            if db_session and self.execution_id:
                exec_repo = AgentExecutionRepository(db_session)
                await exec_repo.update(self.execution_id, {
                    "status": AgentStatus.FAILED,
                    "output_data": {"error": error_msg},
                    "completed_at": datetime.utcnow()
                })
            
            return {
                "success": False,
                "error": error_msg,
                "logs": execution_logs
            }
    
    async def _load_collected_data(
        self,
        db_session,
        competitors: List[str]
    ) -> List[Dict[str, Any]]:
        """加载采集数据"""
        if not db_session:
            return []
        
        repo = CollectedDataRepository(db_session)
        all_data = []
        
        for competitor in competitors:
            data = await repo.get_by_competitor(self.task_id, competitor)
            for item in data:
                all_data.append({
                    "competitor": item.competitor_name,
                    "dimension": item.data_dimension.value,
                    "data_value": item.data_value,
                    "source_url": item.source_url,
                    "source_type": item.source_type.value,
                    "credibility": item.credibility,
                    "collected_at": item.collected_at.isoformat() if item.collected_at else None
                })
        
        return all_data
    
    async def _analyze_features(
        self,
        collected_data: List[Dict[str, Any]],
        competitors: List[str]
    ) -> Dict[str, Any]:
        """生成功能对比矩阵"""
        # 筛选产品功能相关数据
        feature_data = [
            d for d in collected_data
            if d["dimension"] in ["PRODUCT_FEATURES", "TECHNOLOGY"]
        ]
        
        if not feature_data:
            return {
                "features": [],
                "summary": "无功能数据",
                "key_differences": [],
                "recommendations": [],
                "overall_confidence": 0.3
            }
        
        # 准备分析数据
        analysis_input = {
            "competitors": competitors,
            "data": feature_data
        }
        
        try:
            chain = self.feature_prompt | self.llm | self.parser
            result = await chain.ainvoke({
                "data": json.dumps(analysis_input, ensure_ascii=False, indent=2)
            })
            
            # 计算整体置信度
            confidences = []
            for feature in result.get("features", []):
                for comp_data in feature.get("competitors", {}).values():
                    if isinstance(comp_data, dict) and "confidence" in comp_data:
                        confidences.append(comp_data["confidence"])
            
            result["overall_confidence"] = sum(confidences) / len(confidences) if confidences else 0.7
            
            return result
            
        except Exception as e:
            await self.log(f"功能分析失败: {str(e)}", level="warning")
            return {
                "features": [],
                "summary": f"分析失败: {str(e)}",
                "key_differences": [],
                "recommendations": [],
                "overall_confidence": 0.3
            }
    
    async def _analyze_pricing(
        self,
        collected_data: List[Dict[str, Any]],
        competitors: List[str]
    ) -> Dict[str, Any]:
        """分析定价策略"""
        # 筛选定价相关数据
        pricing_data = [
            d for d in collected_data
            if d["dimension"] == "PRICING"
        ]
        
        if not pricing_data:
            return {
                "pricing_comparison": [],
                "market_positioning": {},
                "pricing_strategy": "无定价数据",
                "competitive_advantages": [],
                "recommendations": [],
                "overall_confidence": 0.3
            }
        
        analysis_input = {
            "competitors": competitors,
            "data": pricing_data
        }
        
        try:
            chain = self.pricing_prompt | self.llm | self.parser
            result = await chain.ainvoke({
                "data": json.dumps(analysis_input, ensure_ascii=False, indent=2)
            })
            
            # 计算整体置信度
            result["overall_confidence"] = 0.75  # 基于数据完整性评估
            
            return result
            
        except Exception as e:
            await self.log(f"定价分析失败: {str(e)}", level="warning")
            return {
                "pricing_comparison": [],
                "market_positioning": {},
                "pricing_strategy": f"分析失败: {str(e)}",
                "competitive_advantages": [],
                "recommendations": [],
                "overall_confidence": 0.3
            }
    
    async def _analyze_swot(
        self,
        collected_data: List[Dict[str, Any]],
        competitors: List[str]
    ) -> Dict[str, Any]:
        """生成 SWOT 分析"""
        # 按竞品分组数据
        competitor_data = {}
        for d in collected_data:
            comp = d["competitor"]
            if comp not in competitor_data:
                competitor_data[comp] = []
            competitor_data[comp].append(d)
        
        analysis_input = {
            "competitors": competitors,
            "data_by_competitor": competitor_data
        }
        
        try:
            chain = self.swot_prompt | self.llm | self.parser
            result = await chain.ainvoke({
                "data": json.dumps(analysis_input, ensure_ascii=False, indent=2)
            })
            
            # 计算整体置信度
            total_confidence = 0
            count = 0
            for swot in result.get("swot_analysis", []):
                for category in ["strengths", "weaknesses", "opportunities", "threats"]:
                    for item in swot.get(category, []):
                        total_confidence += item.get("confidence", 0.5)
                        count += 1
            
            result["overall_confidence"] = total_confidence / count if count > 0 else 0.6
            
            return result
            
        except Exception as e:
            await self.log(f"SWOT 分析失败: {str(e)}", level="warning")
            return {
                "swot_analysis": [],
                "competitive_landscape": f"分析失败: {str(e)}",
                "strategic_implications": [],
                "overall_confidence": 0.3
            }
    
    async def _extract_insights(
        self,
        analysis_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """提取关键洞察"""
        try:
            chain = self.insight_prompt | self.llm | self.parser
            result = await chain.ainvoke({
                "data": json.dumps(analysis_results, ensure_ascii=False, indent=2)
            })
            
            # 计算整体置信度
            confidences = [i.get("confidence", 0.5) for i in result.get("insights", [])]
            result["overall_confidence"] = sum(confidences) / len(confidences) if confidences else 0.6
            
            return result
            
        except Exception as e:
            await self.log(f"洞察提取失败: {str(e)}", level="warning")
            return {
                "insights": [],
                "key_findings": [],
                "overall_confidence": 0.3
            }
    
    async def _save_analysis_result(
        self,
        db_session,
        analysis_type: AnalysisType,
        result: Dict[str, Any],
        confidence_score: float
    ):
        """保存分析结果到数据库"""
        if not db_session:
            return
        
        repo = AnalysisResultRepository(db_session)
        
        # 提取洞察列表
        insights = []
        if "insights" in result:
            insights = result["insights"]
        elif "key_findings" in result:
            insights = [{"content": f} for f in result["key_findings"]]
        
        await repo.create({
            "task_id": self.task_id,
            "execution_id": self.execution_id,
            "analysis_type": analysis_type,
            "analysis_content": json.dumps(result, ensure_ascii=False),
            "insights": insights,
            "confidence_score": confidence_score
        })
    
    async def _save_insights_to_vector_db(
        self,
        task_id: int,
        results: Dict[str, Any]
    ):
        """保存洞察到向量数据库"""
        # 保存功能对比洞察
        if "feature_comparison" in results:
            fc = results["feature_comparison"]
            for diff in fc.get("key_differences", []):
                self.vector_service.store_insight(
                    task_id=str(task_id),
                    insight_type="feature_difference",
                    content=diff,
                    confidence=fc.get("overall_confidence", 0.7)
            )
        
        # 保存定价洞察
        if "pricing_analysis" in results:
            pa = results["pricing_analysis"]
            for advantage in pa.get("competitive_advantages", []):
                self.vector_service.store_insight(
                    task_id=str(task_id),
                    insight_type="pricing_advantage",
                    content=advantage,
                    confidence=pa.get("overall_confidence", 0.7)
                )
        
        # 保存 SWOT 洞察
        if "swot_analysis" in results:
            swot = results["swot_analysis"]
            for analysis in swot.get("swot_analysis", []):
                competitor = analysis.get("competitor", "unknown")
                for category in ["strengths", "weaknesses", "opportunities", "threats"]:
                    for item in analysis.get(category, []):
                        self.vector_service.store_insight(
                            task_id=str(task_id),
                            insight_type=category,
                            content=item.get("content", ""),
                            competitor_name=competitor,
                            confidence=item.get("confidence", 0.5)
                        )
        
        # 保存综合洞察
        if "insights" in results:
            for insight in results["insights"].get("insights", []):
                self.vector_service.store_insight(
                    task_id=str(task_id),
                    insight_type=insight.get("insight_type", "general"),
                    content=insight.get("content", ""),
                    confidence=insight.get("confidence", 0.5)
                )
    
    def calculate_confidence_score(
        self,
        data_count: int,
        source_credibility: float,
        consistency_score: float
    ) -> float:
        """计算分析置信度分数
        
        Args:
            data_count: 数据条数
            source_credibility: 数据源平均可信度
            consistency_score: 数据一致性分数
            
        Returns:
            置信度分数 (0-1)
        """
        # 数据量权重
        data_weight = min(data_count / 10, 1.0) * 0.3
        
        # 可信度权重
        credibility_weight = source_credibility * 0.4
        
        # 一致性权重
        consistency_weight = consistency_score * 0.3
        
        return min(data_weight + credibility_weight + consistency_weight, 1.0)


# 分析 Prompt 模板常量
ANALYSIS_PROMPT_TEMPLATES = {
    "feature_comparison": AnalysisAgent.FEATURE_COMPARISON_PROMPT,
    "pricing_analysis": AnalysisAgent.PRICING_ANALYSIS_PROMPT,
    "swot_analysis": AnalysisAgent.SWOT_ANALYSIS_PROMPT,
    "insight_extraction": AnalysisAgent.INSIGHT_EXTRACTION_PROMPT,
    "market_positioning": """你是一个市场定位分析专家。请分析以下竞品的市场定位数据。

数据:
{data}

请输出 JSON 格式:
{
    "positioning_map": {
        "x_axis": "价格",
        "y_axis": "功能丰富度",
        "competitors": [
            {"name": "竞品A", "x": 0.8, "y": 0.7}
        ]
    },
    "target_markets": {
        "竞品A": ["中小企业", "初创公司"]
    },
    "value_propositions": {
        "竞品A": "高性价比解决方案"
    },
    "competitive_gaps": ["市场空白1", "市场空白2"]
}""",
    "trend_analysis": """你是一个行业趋势分析专家。请基于以下数据识别市场趋势。

数据:
{data}

请输出 JSON 格式:
{
    "trends": [
        {
            "trend": "趋势描述",
            "direction": "上升/下降/稳定",
            "impact": "高/中/低",
            "timeframe": "短期/中期/长期"
        }
    ],
    "emerging_technologies": ["新技术1", "新技术2"],
    "market_shifts": ["市场变化1",