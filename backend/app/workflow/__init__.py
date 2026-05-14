"""
工作流引擎模块

提供 DAG 工作流编排和执行功能
"""

from .dag import DAGNode, DAGGraph, WorkflowEngine
from .nodes import (
    TaskInitNode,
    ResearchNode,
    DataAggregateNode,
    AnalysisNode,
    WritingNode,
    ReviewNode,
    TaskCompleteNode,
)
from .feedback import FeedbackLoopManager

__all__ = [
    "DAGNode",
    "DAGGraph",
    "WorkflowEngine",
    "TaskInitNode",
    "ResearchNode",
    "DataAggregateNode",
    "AnalysisNode",
    "WritingNode",
    "ReviewNode",
    "TaskCompleteNode",
    "FeedbackLoopManager",
]
