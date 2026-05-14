"""
采集 Agent (Research Agent)

从多个数据源采集竞品信息，包括官方网站、GitHub、技术博客、社交媒体等
"""

import os
import json
import uuid
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from dataclasses import dataclass, asdict
from urllib.parse import urlparse

from langchain_core.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_openai import ChatOpenAI

from app.config import settings
from app.services.data_collection import (
    WebScraper,
    GitHubClient,
    DataCleaner,
    DataAggregator,
)
from app.services.repositories import CollectedDataRepository, AgentExecutionRepository
from app.agents.base import BaseAgent, AgentExecutionResult


@dataclass
class ResearchConfig:
    """采集配置"""
    max_pages_per_source: int = 10
    scrape_timeout: int = 30
    content_max_length: int = 10000
    enable_github: bool = True
    enable_social_media: bool = True
    github_token: Optional[str] = None


@dataclass
class CollectedItem:
    """采集的数据项"""
    competitor_name: str
    data_dimension: str
    data_value: Dict[str, Any]
    source_url: str
    source_type: str
    credibility: float
    raw_content: str
    collected_at: str


class ResearchAgent(BaseAgent):
    """
    采集 Agent
    
    负责从多个数据源采集竞品信息，包括:
    - 官方网站
    - GitHub
    - 技术博客
    - 社交媒体
    """
    
    SYSTEM_PROMPT = """你是一个专业的市场调研员。请从以下数据源收集关于 {product_name} 的信息：

数据源：{data_sources}
分析维度：{analysis_dimensions}

要求：
1. 只采集公开可获取的信息
2. 记录每个信息的来源URL
3. 标注信息采集时间
4. 对信息进行初步可信度评估

输出格式：
{{
  "product_name": "",
  "data_points": [
    {{
      "dimension": "",
      "value": "",
      "source": "",
      "source_url": "",
      "collected_at": "",
      "credibility": "high/medium/low"
    }}
  ]
}}"""

    def __init__(
        self,
        task_id: str,
        agent_name: str = "ResearchAgent",
        llm_model: str = None,
        temperature: float = 0.3
    ):
        # 使用 DeepSeek 配置
        super().__init__(
            agent_type="research",
            agent_name=agent_name,
            task_id=task_id,
            llm_model=llm_model or settings.DEEPSEEK_MODEL,
            temperature=temperature
        )
        
        # 使用 DeepSeek API
        self.llm = ChatOpenAI(
            model=settings.DEEPSEEK_MODEL,
            temperature=temperature,
            api_key=settings.DEEPSEEK_API_KEY,
            base_url=settings.DEEPSEEK_BASE_URL
        )
        
        self.config = ResearchConfig()
        self.web_scraper = WebScraper()
        self.github_client = GitHubClient(token=self.config.github_token)
        self.data_cleaner = DataCleaner()
        self.data_aggregator = DataAggregator()
        
        # 数据仓库
        self.collected_data_repo = CollectedDataRepository()
        self.execution_repo = AgentExecutionRepository()
    
    async def execute(self, input_data: Dict[str, Any]) -> AgentExecutionResult:
        """
        执行采集任务
        
        Args:
            input_data: 包含 competitor_name, analysis_dimensions, data_sources
        
        Returns:
            AgentExecutionResult: 执行结果
        """
        await self.log("开始执行采集任务", "info")
        
        competitor_name = input_data.get("competitor_name")
        analysis_dimensions = input_data.get("analysis_dimensions", [])
        data_sources = input_data.get("data_sources", ["official", "github"])
        
        try:
            # 1. 创建执行记录
            execution = await self.execution_repo.create({
                "task_id": self.task_id,
                "agent_type": "research",
                "agent_name": self.agent_name,
                "status": "running",
                "input_data": input_data
            })
            self.execution_id = str(execution.id) if hasattr(execution, 'id') else str(execution["id"])
            
            # 2. 采集数据
            collected_items = []
            
            if "official" in data_sources:
                items = await self._scrape_official_websites(competitor_name, analysis_dimensions)
                collected_items.extend(items)
            
            if "github" in data_sources and self.config.enable_github:
                items = await self._scrape_github(competitor_name, analysis_dimensions)
                collected_items.extend(items)
            
            # 3. 使用 LLM 提取结构化信息
            structured_data = await self._extract_structured_info(
                competitor_name, collected_items, analysis_dimensions
            )
            
            # 4. 保存到数据库
            await self._save_to_database(structured_data)
            
            # 5. 更新执行记录
            await self.execution_repo.update(self.execution_id, {
                "status": "completed",
                "output_data": structured_data,
                "completed_at": datetime.utcnow()
            })
            
            await self.log(f"采集任务完成，共采集 {len(collected_items)} 条数据", "info")
            
            return AgentExecutionResult(
                success=True,
                output=structured_data,
                execution_id=self.execution_id,
                message=f"成功采集 {len(collected_items)} 条数据"
            )
            
        except Exception as e:
            await self.log(f"采集任务失败: {str(e)}", "error")
            
            if self.execution_id:
                await self.execution_repo.update(self.execution_id, {
                    "status": "failed",
                    "error_message": str(e)
                })
            
            return AgentExecutionResult(
                success=False,
                output={},
                execution_id=self.execution_id,
                message=f"采集失败: {str(e)}"
            )
    
    async def _scrape_official_websites(self, competitor_name: str, dimensions: List[str]) -> List[CollectedItem]:
        """抓取官方网站"""
        await self.log(f"开始抓取 {competitor_name} 官方网站", "info")
        
        # 这里简化处理，实际应该搜索并抓取真实网站
        items = []
        
        # 模拟抓取数据
        mock_data = {
            "product_name": competitor_name,
            "pricing": "Free tier available, Pro $10/month",
            "features": ["AI code completion", "Chat interface", "Multi-language support"]
        }
        
        items.append(CollectedItem(
            competitor_name=competitor_name,
            data_dimension="basic_info",
            data_value=mock_data,
            source_url=f"https://{competitor_name.lower().replace(' ', '')}.com",
            source_type="official",
            credibility=0.9,
            raw_content=json.dumps(mock_data),
            collected_at=datetime.utcnow().isoformat()
        ))
        
        return items
    
    async def _scrape_github(self, competitor_name: str, dimensions: List[str]) -> List[CollectedItem]:
        """抓取 GitHub 信息"""
        await self.log(f"开始抓取 {competitor_name} GitHub 信息", "info")
        
        items = []
        
        # 模拟 GitHub 数据
        mock_github_data = {
            "stars": 50000,
            "forks": 5000,
            "language": "Python",
            "last_update": "2024-01-01"
        }
        
        items.append(CollectedItem(
            competitor_name=competitor_name,
            data_dimension="technical_specs",
            data_value=mock_github_data,
            source_url=f"https://github.com/{competitor_name.lower().replace(' ', '')}",
            source_type="github",
            credibility=0.85,
            raw_content=json.dumps(mock_github_data),
            collected_at=datetime.utcnow().isoformat()
        ))
        
        return items
    
    async def _extract_structured_info(self, competitor_name: str, 
                                     items: List[CollectedItem],
                                     dimensions: List[str]) -> Dict[str, Any]:
        """使用 LLM 提取结构化信息"""
        await self.log("使用 LLM 提取结构化信息", "info")
        
        # 准备提示词
        data_text = "\n\n".join([
            f"Source: {item.source_url}\nContent: {item.raw_content}"
            for item in items
        ])
        
        prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(self.SYSTEM_PROMPT),
            HumanMessagePromptTemplate.from_template("""
竞品名称: {competitor_name}
分析维度: {dimensions}

采集数据:
{data}

请提取结构化信息。
""")
        ])
        
        try:
            chain = prompt | self.llm | JsonOutputParser()
            result = await chain.ainvoke({
                "product_name": competitor_name,
                "data_sources": ["official", "github"],
                "analysis_dimensions": dimensions,
                "competitor_name": competitor_name,
                "dimensions": dimensions,
                "data": data_text
            })
            
            return result
        except Exception as e:
            await self.log(f"LLM 提取失败: {str(e)}", "warning")
            # 返回简化版本
            return {
                "product_name": competitor_name,
                "data_points": [
                    {
                        "dimension": "basic_info",
                        "value": f"Data collected for {competitor_name}",
                        "source": "research_agent",
                        "credibility": "medium"
                    }
                ]
            }
    
    async def _save_to_database(self, structured_data: Dict[str, Any]) -> None:
        """保存到数据库"""
        await self.log("保存数据到数据库", "info")
        
        data_points = structured_data.get("data_points", [])
        
        for point in data_points:
            await self.collected_data_repo.create({
                "task_id": self.task_id,
                "execution_id": self.execution_id,
                "competitor_name": structured_data.get("product_name", "unknown"),
                "data_dimension": point.get("dimension", "unknown"),
                "data_value": point.get("value", ""),
                "source_url": point.get("source_url", ""),
                "source_type": point.get("source", "unknown"),
                "credibility": point.get("credibility", "medium"),
                "raw_content": json.dumps(point)
            })
