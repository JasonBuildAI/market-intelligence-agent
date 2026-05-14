"""
AI 驱动竞品分析 Agent 协作系统 - 撰写 Agent

负责读取分析结果，生成完整的 Markdown 格式竞品分析报告
"""

import re
import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import (
    AgentType,
    AgentStatus,
    GeneratedReport,
    ReviewRecord,
)
from app.models.schemas import (
    AgentExecutionCreate,
    AgentExecutionUpdate,
    AnalysisResultResponse,
    CollectedDataResponse,
)
from app.services.repositories import (
    AgentExecutionRepository,
    ReportRepository,
    CollectedDataRepository,
    AnalysisResultRepository,
    TaskRepository,
)
from app.config import settings
from app.agents.base_agent import BaseAgent


class WriterAgent(BaseAgent):
    """
    撰写 Agent
    
    核心功能:
    - 读取分析 Agent 的结果
    - 生成报告大纲
    - 撰写完整的 Markdown 格式竞品分析报告
    - 生成数据可视化建议
    - 支持报告版本管理
    - 将报告存入数据库
    """
    
    def __init__(self, session: AsyncSession, task_id: int):
        super().__init__(
            session=session,
            agent_type=AgentType.REPORT_GENERATOR,
            agent_name="WriterAgent",
            task_id=task_id
        )
        self.report_repository = ReportRepository(session)
        self.collected_data_repository = CollectedDataRepository(session)
        self.analysis_result_repository = AnalysisResultRepository(session)
        self.task_repository = TaskRepository(session)
        
    async def execute(self, analysis_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行报告撰写
        
        Args:
            analysis_data: 分析数据，包含:
                - collected_data: 采集的原始数据
                - analysis_results: 分析结果
                - competitors: 竞品列表
                - analysis_dimensions: 分析维度
        
        Returns:
            执行结果，包含报告ID和内容
        """
        self.logger.info("开始执行撰写 Agent")
        
        execution = await self._create_execution({
            "input_data": analysis_data
        })
        
        try:
            await self._update_execution(execution.id, {
                "status": AgentStatus.RUNNING,
                "started_at": datetime.utcnow()
            })
            
            self._add_log(execution.id, "开始读取分析数据")
            
            competitors = analysis_data.get("competitors", [])
            analysis_results = analysis_data.get("analysis_results", [])
            collected_data = analysis_data.get("collected_data", [])
            
            self._add_log(execution.id, f"已加载 {len(competitors)} 个竞品数据")
            self._add_log(execution.id, f"已加载 {len(analysis_results)} 条分析结果")
            
            outline = self._generate_outline(competitors, analysis_results)
            self._add_log(execution.id, "报告大纲已生成")
            
            report_content = await self._generate_report(
                competitors=competitors,
                collected_data=collected_data,
                analysis_results=analysis_results,
                outline=outline
            )
            
            self._add_log(execution.id, "报告内容已生成")
            
            visualization_suggestions = self._generate_visualization_suggestions(
                competitors, analysis_results
            )
            
            task = await self.task_repository.get_by_id(self.task_id)
            task_name = task.task_name if task else "竞品分析报告"
            
            report = await self.report_repository.create({
                "task_id": self.task_id,
                "execution_id": execution.id,
                "report_title": f"{task_name} - 竞品分析报告",
                "report_content": report_content,
                "report_summary": self._generate_summary(report_content),
                "version": await self._get_next_version(),
                "is_final": False,
            })
            
            self._add_log(execution.id, f"报告已保存，版本: {report.version}")
            
            traceability_data = self._generate_traceability(
                report_content, collected_data, analysis_results
            )
            
            execution_time = (datetime.utcnow() - execution.started_at).total_seconds() * 1000
            
            await self._update_execution(execution.id, {
                "status": AgentStatus.COMPLETED,
                "output_data": {
                    "report_id": report.id,
                    "version": report.version,
                    "traceability_count": len(traceability_data),
                    "visualization_suggestions": visualization_suggestions,
                },
                "completed_at": datetime.utcnow(),
                "execution_time_ms": int(execution_time),
            })
            
            self.logger.info(f"撰写 Agent 执行完成，报告ID: {report.id}")
            
            return {
                "success": True,
                "report_id": report.id,
                "report_title": report.report_title,
                "version": report.version,
                "traceability_data": traceability_data,
                "visualization_suggestions": visualization_suggestions,
            }
            
        except Exception as e:
            self.logger.error(f"撰写 Agent 执行失败: {str(e)}")
            
            await self._update_execution(execution.id, {
                "status": AgentStatus.FAILED,
                "completed_at": datetime.utcnow(),
            })
            
            return {
                "success": False,
                "error": str(e),
            }
    
    def _generate_outline(
        self,
        competitors: List[str],
        analysis_results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        生成报告大纲
        
        Args:
            competitors: 竞品列表
            analysis_results: 分析结果
        
        Returns:
            报告大纲结构
        """
        outline = {
            "sections": [
                {
                    "id": "executive_summary",
                    "title": "一、执行摘要",
                    "description": "报告的核心发现和主要结论",
                    "priority": 1,
                },
                {
                    "id": "market_overview",
                    "title": "二、市场概览",
                    "description": "市场规模、增长趋势、市场格局",
                    "priority": 2,
                },
                {
                    "id": "competitor_introduction",
                    "title": "三、竞品介绍",
                    "description": "各竞品的公司背景、产品定位、核心优势",
                    "priority": 3,
                },
                {
                    "id": "feature_comparison",
                    "title": "四、功能对比分析",
                    "description": "产品功能矩阵对比、差异化功能分析",
                    "priority": 4,
                },
                {
                    "id": "pricing_analysis",
                    "title": "五、定价分析",
                    "description": "定价策略、价格区间、性价比分析",
                    "priority": 5,
                },
                {
                    "id": "swot_analysis",
                    "title": "六、SWOT 分析",
                    "description": "各竞品的优势、劣势、机会、威胁",
                    "priority": 6,
                },
                {
                    "id": "conclusions",
                    "title": "七、结论与建议",
                    "description": "综合分析结论和战略建议",
                    "priority": 7,
                },
                {
                    "id": "appendices",
                    "title": "附录",
                    "description": "数据来源、参考资料",
                    "priority": 8,
                },
            ],
            "competitors": competitors,
            "generated_at": datetime.utcnow().isoformat(),
        }
        
        return outline
    
    async def _generate_report(
        self,
        competitors: List[str],
        collected_data: List[Dict[str, Any]],
        analysis_results: List[Dict[str, Any]],
        outline: Dict[str, Any]
    ) -> str:
        """
        生成完整的 Markdown 报告
        
        Args:
            competitors: 竞品列表
            collected_data: 采集数据
            analysis_results: 分析结果
            outline: 报告大纲
        
        Returns:
            Markdown 格式的报告内容
        """
        prompt = self._build_report_prompt(
            competitors, collected_data, analysis_results, outline
        )
        
        llm_response = await self._call_llm(prompt)
        
        report = llm_response.get("content", "")
        
        if not report or len(report) < 500:
            report = self._generate_report_fallback(
                competitors, collected_data, analysis_results, outline
            )
        
        return report
    
    def _build_report_prompt(
        self,
        competitors: List[str],
        collected_data: List[Dict[str, Any]],
        analysis_results: List[Dict[str, Any]],
        outline: Dict[str, Any]
    ) -> str:
        """
        构建报告生成的 Prompt
        
        Args:
            competitors: 竞品列表
            collected_data: 采集数据
            analysis_results: 分析结果
            outline: 报告大纲
        
        Returns:
            格式化的 Prompt
        """
        competitors_str = ", ".join(competitors)
        
        data_summary = self._summarize_collected_data(collected_data)
        
        results_summary = self._summarize_analysis_results(analysis_results)
        
        prompt = f"""你是专业的竞品分析报告撰写专家。请根据以下信息撰写一份完整的 Markdown 格式竞品分析报告。

## 竞品列表
{competitors_str}

## 采集数据摘要
{data_summary}

## 分析结果摘要
{results_summary}

## 报告大纲
请严格按照以下大纲结构撰写报告:
1. 执行摘要 - 概述报告的核心发现和主要结论
2. 市场概览 - 市场规模、增长趋势、市场格局
3. 竞品介绍 - 各竞品的公司背景、产品定位、核心优势
4. 功能对比分析 - 产品功能矩阵对比、差异化功能分析
5. 定价分析 - 定价策略、价格区间、性价比分析
6. SWOT 分析 - 各竞品的优势、劣势、机会、威胁
7. 结论与建议 - 综合分析结论和战略建议
8. 附录 - 数据来源、参考资料

## 要求
1. 使用专业的 Markdown 格式，包括标题层级、表格、列表等
2. 每个结论都必须有数据支撑，标注数据来源
3. 语言专业、逻辑清晰、数据准确
4. 表格形式展示功能对比和定价对比
5. SWOT 分析使用标准格式呈现
6. 结论与建议要具体可执行

请直接输出完整的报告内容，不需要任何前缀说明。"""
        
        return prompt
    
    def _summarize_collected_data(
        self,
        collected_data: List[Dict[str, Any]]
    ) -> str:
        """汇总采集数据"""
        if not collected_data:
            return "暂无采集数据"
        
        summary_by_dimension = {}
        for data in collected_data:
            dimension = data.get("data_dimension", "unknown")
            if dimension not in summary_by_dimension:
                summary_by_dimension[dimension] = []
            summary_by_dimension[dimension].append({
                "competitor": data.get("competitor_name"),
                "content": str(data.get("data_value", ""))[:200],
            })
        
        lines = []
        for dimension, items in summary_by_dimension.items():
            lines.append(f"\n### {dimension}:")
            for item in items:
                lines.append(f"- {item['competitor']}: {item['content']}...")
        
        return "\n".join(lines)
    
    def _summarize_analysis_results(
        self,
        analysis_results: List[Dict[str, Any]]
    ) -> str:
        """汇总分析结果"""
        if not analysis_results:
            return "暂无分析结果"
        
        lines = []
        for result in analysis_results:
            analysis_type = result.get("analysis_type", "unknown")
            content = result.get("analysis_content", "")
            insights = result.get("insights", [])
            
            lines.append(f"\n### {analysis_type}:")
            lines.append(f"{content[:300]}...")
            
            if insights:
                lines.append("关键洞察:")
                for insight in insights[:3]:
                    lines.append(f"- {insight.get('description', str(insight))}")
        
        return "\n".join(lines)
    
    def _generate_report_fallback(
        self,
        competitors: List[str],
        collected_data: List[Dict[str, Any]],
        analysis_results: List[Dict[str, Any]],
        outline: Dict[str, Any]
    ) -> str:
        """
        生成报告的降级方案
        
        当 LLM 调用失败时使用模板生成基础报告
        """
        report_lines = [
            "# 竞品分析报告\n",
            f"**生成时间**: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}\n",
            "---\n",
        ]
        
        report_lines.append("## 一、执行摘要\n\n")
        report_lines.append(f"本报告对 **{', '.join(competitors)}** 进行了全面的竞品分析。")
        report_lines.append("通过多维度数据采集和分析，得出以下核心结论：\n")
        
        for result in analysis_results[:3]:
            content = result.get("analysis_content", "")
            if content:
                report_lines.append(f"- {content[:200]}...\n")
        
        report_lines.append("\n## 二、市场概览\n\n")
        report_lines.append("本章节基于采集的数据，对市场竞争格局进行了分析。\n")
        
        report_lines.append("\n## 三、竞品介绍\n\n")
        for competitor in competitors:
            report_lines.append(f"### {competitor}\n\n")
            competitor_data = [
                d for d in collected_data
                if d.get("competitor_name") == competitor
            ]
            if competitor_data:
                report_lines.append(f"已采集 {len(competitor_data)} 条相关数据\n\n")
            else:
                report_lines.append("数据采集中...\n\n")
        
        report_lines.append("\n## 四、功能对比分析\n\n")
        report_lines.append("| 功能 | " + " | ".join(competitors) + " |\n")
        report_lines.append("|" + "|".join(["---"] * (len(competitors) + 1)) + "|\n")
        
        report_lines.append("\n## 五、定价分析\n\n")
        report_lines.append("| 竞品 | 定价方案 | 价格区间 | 备注 |\n")
        report_lines.append("|" + "|".join(["---"] * 4) + "|\n")
        
        report_lines.append("\n## 六、SWOT 分析\n\n")
        for competitor in competitors:
            report_lines.append(f"### {competitor}\n\n")
            report_lines.append("| 维度 | 分析 |\n")
            report_lines.append("|---|---|\n")
            report_lines.append("| 优势 (S) | 待分析 |\n")
            report_lines.append("| 劣势 (W) | 待分析 |\n")
            report_lines.append("| 机会 (O) | 待分析 |\n")
            report_lines.append("| 威胁 (T) | 待分析 |\n\n")
        
        report_lines.append("\n## 七、结论与建议\n\n")
        report_lines.append("基于以上分析，提出以下建议：\n\n")
        report_lines.append("1. **产品策略建议**: 待完善\n\n")
        report_lines.append("2. **定价策略建议**: 待完善\n\n")
        report_lines.append("3. **市场定位建议**: 待完善\n\n")
        
        report_lines.append("\n## 附录\n\n")
        report_lines.append("### 数据来源\n\n")
        report_lines.append(f"本次分析共采集 {len(collected_data)} 条数据，涵盖 {len(set(d.get('data_dimension') for d in collected_data))} 个维度。\n")
        
        return "".join(report_lines)
    
    def _generate_summary(self, report_content: str) -> str:
        """
        生成报告摘要
        
        Args:
            report_content: 报告全文
        
        Returns:
            报告摘要
        """
        lines = report_content.split("\n")
        
        summary_lines = []
        in_summary_section = False
        
        for line in lines:
            if "## 一、执行摘要" in line or "## 执行摘要" in line:
                in_summary_section = True
                continue
            elif in_summary_section and line.startswith("## "):
                break
            elif in_summary_section and line.strip():
                summary_lines.append(line.strip())
        
        if summary_lines:
            summary = " ".join(summary_lines)
            return summary[:500] + "..." if len(summary) > 500 else summary
        
        return report_content[:300] + "..."
    
    def _generate_visualization_suggestions(
        self,
        competitors: List[str],
        analysis_results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        生成数据可视化建议
        
        Args:
            competitors: 竞品列表
            analysis_results: 分析结果
        
        Returns:
            可视化建议列表
        """
        suggestions = [
            {
                "type": "feature_matrix",
                "title": "功能对比矩阵",
                "description": "使用表格形式展示各竞品的功能覆盖情况",
                "chart_type": "table",
                "data_requirements": {
                    "competitors": competitors,
                    "features": ["功能1", "功能2", "功能3"],
                },
            },
            {
                "type": "pricing_comparison",
                "title": "定价对比图",
                "description": "使用柱状图展示各竞品的价格区间",
                "chart_type": "bar_chart",
                "data_requirements": {
                    "competitors": competitors,
                    "price_ranges": {},
                },
            },
            {
                "type": "swot_radar",
                "title": "SWOT 雷达图",
                "description": "使用雷达图展示各竞品的SWOT分布",
                "chart_type": "radar_chart",
                "data_requirements": {
                    "competitors": competitors,
                    "swot_dimensions": ["优势", "劣势", "机会", "威胁"],
                },
            },
            {
                "type": "market_positioning",
                "title": "市场定位图",
                "description": "使用散点图展示各竞品的市场定位",
                "chart_type": "scatter_plot",
                "data_requirements": {
                    "competitors": competitors,
                    "dimensions": ["价格", "功能丰富度"],
                },
            },
        ]
        
        return suggestions
    
    def _generate_traceability(
        self,
        report_content: str,
        collected_data: List[Dict[str, Any]],
        analysis_results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        生成溯源数据
        
        Args:
            report_content: 报告内容
            collected_data: 采集数据
            analysis_results: 分析结果
        
        Returns:
            溯源数据列表
        """
        traceability_data = []
        
        data_by_id = {str(d.get("id", "")): d for d in collected_data}
        
        conclusion_pattern = r'\*\*(.*?)\*\*|##\s+(.*?)\n|(?:^|\n)([^-*].*?)(?:\n|$)'
        matches = re.finditer(conclusion_pattern, report_content, re.MULTILINE)
        
        for match in matches:
            conclusion_text = match.group(1) or match.group(2) or match.group(3)
            if conclusion_text and len(conclusion_text) > 10:
                conclusion_id = str(uuid.uuid4())
                
                linked_sources = []
                for data_id, data in data_by_id.items():
                    data_text = str(data.get("data_value", ""))
                    if any(keyword in data_text for keyword in conclusion_text.split()[:5]):
                        linked_sources.append({
                            "source_id": data_id,
                            "source_type": "collected_data",
                            "competitor": data.get("competitor_name"),
                            "dimension": data.get("data_dimension"),
                            "relevance_score": 0.8,
                        })
                
                for result in analysis_results[:3]:
                    result_text = result.get("analysis_content", "")
                    if any(keyword in result_text for keyword in conclusion_text.split()[:3]):
                        linked_sources.append({
                            "source_id": str(result.get("id", "")),
                            "source_type": "analysis_result",
                            "analysis_type": result.get("analysis_type"),
                            "relevance_score": 0.9,
                        })
                
                traceability_data.append({
                    "conclusion_id": conclusion_id,
                    "conclusion_text": conclusion_text[:200],
                    "linked_sources": linked_sources[:5],
                    "confidence": 0.8 if linked_sources else 0.3,
                })
        
        return traceability_data
    
    async def _get_next_version(self) -> int:
        """
        获取下一个版本号
        
        Returns:
            下一个版本号
        """
        existing_reports = await self.report_repository.get_by_task_id(self.task_id)
        
        if not existing_reports:
            return 1
        
        max_version = max(r.version for r in existing_reports)
        return max_version + 1
    
    async def _call_llm(self, prompt: str) -> Dict[str, Any]:
        """
        调用 LLM 生成报告
        
        Args:
            prompt: Prompt 内容
        
        Returns:
            LLM 响应
        """
        try:
            from openai import AsyncOpenAI
            
            client = AsyncOpenAI(api_key=settings.llm.api_key)
            
            response = await client.chat.completions.create(
                model=settings.llm.model,
                messages=[
                    {"role": "system", "content": "你是一位专业的竞品分析报告撰写专家。"},
                    {"role": "user", "content": prompt},
                ],
                temperature=settings.llm.temperature,
                max_tokens=settings.llm.max_tokens,
            )
            
            return {
                "content": response.choices[0].message.content,
                "usage": {
                    "total_tokens": response.usage.total_tokens,
                },
            }
            
        except Exception as e:
            self.logger.warning(f"LLM 调用失败: {str(e)}，使用降级方案")
            return {"content": ""}
