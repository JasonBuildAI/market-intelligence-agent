"""
Agent 模块

提供采集、分析、撰写、质检四个专职 Agent
"""

from app.agents.base import BaseAgent, AgentExecutionResult, AgentType, AgentStatus
from app.agents.research_agent import ResearchAgent
from app.agents.analysis_agent import AnalysisAgent
from app.agents.writer_agent import WriterAgent
from app.agents.reviewer_agent import ReviewerAgent

__all__ = [
    "BaseAgent",
    "AgentExecutionResult",
    "AgentType",
    "AgentStatus",
    "ResearchAgent",
    "AnalysisAgent",
    "WriterAgent",
    "ReviewerAgent",
]