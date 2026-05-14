"""
工作流节点定义

定义竞品分析工作流的所有节点类型
"""

import uuid
from typing import Any, Dict, List, Optional

from app.agents.research_agent import ResearchAgent
from app.agents.analysis_agent import AnalysisAgent
from app.agents.writer_agent import WriterAgent
from app.agents.reviewer_agent import ReviewerAgent
from app.services.repositories import (
    TaskRepository, AgentExecutionRepository, 
    CollectedDataRepository, ReportRepository
)
from app.utils.logger import get_logger

from .dag import DAGNode, NodeType, NodeStatus

logger = get_logger(__name__)


class TaskInitNode:
    """任务初始化节点"""
    
    @staticmethod
    async def execute(node: DAGNode, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """执行任务初始化"""
        task_id = input_data.get("task_id")
        logger.info(f"初始化任务", task_id=task_id)
        
        # 更新任务状态为运行中
        task_repo = TaskRepository()
        await task_repo.update_status(task_id, "running")
        
        return {
            "task_id": task_id,
            "status": "initialized",
            "message": "任务初始化完成",
        }


class ResearchNode:
    """采集节点 - 并行执行多个竞品采集"""
    
    @staticmethod
    async def execute(node: DAGNode, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """执行采集任务"""
        task_id = input_data.get("task_id")
        competitor_name = node.input_data.get("competitor_name")
        analysis_dimensions = node.input_data.get("analysis_dimensions", [])
        
        logger.info(f"开始采集竞品信息", task_id=task_id, competitor=competitor_name)
        
        # 创建采集 Agent
        agent = ResearchAgent(
            task_id=task_id,
            agent_name=f"ResearchAgent-{competitor_name}",
        )
        
        # 执行采集
        result = await agent.execute({
            "competitor_name": competitor_name,
            "analysis_dimensions": analysis_dimensions,
            "data_sources": ["official", "github", "blog", "social"],
        })
        
        return {
            "task_id": task_id,
            "competitor_name": competitor_name,
            "collected_data_count": result.get("data_count", 0),
            "status": "completed",
        }


class DataAggregateNode:
    """数据聚合节点"""
    
    @staticmethod
    async def execute(node: DAGNode, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """执行数据聚合"""
        task_id = input_data.get("task_id")
        logger.info(f"开始聚合数据", task_id=task_id)
        
        # 获取所有采集数据
        data_repo = CollectedDataRepository()
        collected_data = await data_repo.get_by_task_id(task_id)
        
        # 按竞品分组
        competitor_data = {}
        for data in collected_data:
            competitor = data.competitor_name
            if competitor not in competitor_data:
                competitor_data[competitor] = []
            competitor_data[competitor].append({
                "dimension": data.data_dimension,
                "value": data.data_value,
                "source": data.source_url,
                "credibility": data.credibility,
            })
        
        logger.info(f"数据聚合完成", task_id=task_id, 
                   competitor_count=len(competitor_data))
        
        return {
            "task_id": task_id,
            "competitor_data": competitor_data,
            "total_data_points": len(collected_data),
            "status": "completed",
        }


class AnalysisNode:
    """分析节点"""
    
    @staticmethod
    async def execute(node: DAGNode, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """执行分析任务"""
        task_id = input_data.get("task_id")
        competitor_data = input_data.get("competitor_data", {})
        
        logger.info(f"开始分析数据", task_id=task_id)
        
        # 创建分析 Agent
        agent = AnalysisAgent(
            task_id=task_id,
            agent_name="AnalysisAgent",
        )
        
        # 执行分析
        result = await agent.execute({
            "competitor_data": competitor_data,
            "analysis_types": ["feature_comparison", "pricing", "swot"],
        })
        
        return {
            "task_id": task_id,
            "analysis_results": result.get("analysis_results", {}),
            "insights": result.get("insights", []),
            "confidence_score": result.get("confidence_score", 0),
            "status": "completed",
        }


class WritingNode:
    """撰写节点"""
    
    @staticmethod
    async def execute(node: DAGNode, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """执行撰写任务"""
        task_id = input_data.get("task_id")
        analysis_results = input_data.get("analysis_results", {})
        
        logger.info(f"开始撰写报告", task_id=task_id)
        
        # 创建撰写 Agent
        agent = WriterAgent(
            task_id=task_id,
            agent_name="WriterAgent",
        )
        
        # 执行撰写
        result = await agent.execute({
            "analysis_results": analysis_results,
            "report_title": "AI编程助手竞品分析报告",
        })
        
        return {
            "task_id": task_id,
            "report_id": result.get("report_id"),
            "report_title": result.get("report_title"),
            "report_summary": result.get("report_summary"),
            "status": "completed",
        }


class ReviewNode:
    """质检节点"""
    
    @staticmethod
    async def execute(node: DAGNode, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """执行质检任务"""
        task_id = input_data.get("task_id")
        report_id = input_data.get("report_id")
        
        logger.info(f"开始质检报告", task_id=task_id, report_id=report_id)
        
        # 创建质检 Agent
        agent = ReviewerAgent(
            task_id=task_id,
            agent_name="ReviewerAgent",
        )
        
        # 执行质检
        result = await agent.execute({
            "report_id": report_id,
        })
        
        return {
            "task_id": task_id,
            "report_id": report_id,
            "quality_score": result.get("quality_score", 0),
            "passed": result.get("passed", False),
            "issues": result.get("issues", []),
            "status": "completed" if result.get("passed", False) else "failed",
        }


class TaskCompleteNode:
    """任务完成节点"""
    
    @staticmethod
    async def execute(node: DAGNode, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """执行任务完成处理"""
        task_id = input_data.get("task_id")
        report_id = input_data.get("report_id")
        quality_score = input_data.get("quality_score", 0)
        
        logger.info(f"任务完成", task_id=task_id, report_id=report_id)
        
        # 更新任务状态为已完成
        task_repo = TaskRepository()
        await task_repo.update_status(task_id, "completed")
        
        # 标记报告为最终版本
        if report_id:
            report_repo = ReportRepository()
            await report_repo.mark_as_final(report_id)
        
        return {
            "task_id": task_id,
            "report_id": report_id,
            "quality_score": quality_score,
            "status": "completed",
            "message": "竞品分析任务已完成",
        }


# 节点执行器映射
NODE_EXECUTORS = {
    NodeType.INIT: TaskInitNode.execute,
    NodeType.RESEARCH: ResearchNode.execute,
    NodeType.AGGREGATE: DataAggregateNode.execute,
    NodeType.ANALYSIS: AnalysisNode.execute,
    NodeType.WRITING: WritingNode.execute,
    NodeType.REVIEW: ReviewNode.execute,
    NodeType.COMPLETE: TaskCompleteNode.execute,
}
