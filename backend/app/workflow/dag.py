"""
DAG 工作流引擎核心

实现有向无环图工作流编排和执行
"""

import asyncio
import uuid
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Callable

from app.utils.logger import get_logger

logger = get_logger(__name__)


class NodeStatus(str, Enum):
    """节点状态"""
    PENDING = "pending"           # 待执行
    RUNNING = "running"           # 执行中
    COMPLETED = "completed"       # 已完成
    FAILED = "failed"             # 失败
    RETRYING = "retrying"         # 重试中
    SKIPPED = "skipped"           # 已跳过


class NodeType(str, Enum):
    """节点类型"""
    INIT = "init"                 # 初始化
    RESEARCH = "research"         # 采集
    AGGREGATE = "aggregate"       # 聚合
    ANALYSIS = "analysis"         # 分析
    WRITING = "writing"           # 撰写
    REVIEW = "review"             # 质检
    COMPLETE = "complete"         # 完成


@dataclass
class DAGNode:
    """DAG 节点"""
    node_id: str
    node_type: NodeType
    name: str
    agent_type: Optional[str] = None
    dependencies: List[str] = field(default_factory=list)
    status: NodeStatus = NodeStatus.PENDING
    input_data: Dict[str, Any] = field(default_factory=dict)
    output_data: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    retry_count: int = 0
    max_retries: int = 3
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "node_id": self.node_id,
            "node_type": self.node_type.value,
            "name": self.name,
            "agent_type": self.agent_type,
            "dependencies": self.dependencies,
            "status": self.status.value,
            "input_data": self.input_data,
            "output_data": self.output_data,
            "error_message": self.error_message,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "retry_count": self.retry_count,
            "max_retries": self.max_retries,
        }


class DAGGraph:
    """DAG 图结构"""
    
    def __init__(self):
        self.nodes: Dict[str, DAGNode] = {}
        self.edges: Dict[str, Set[str]] = {}  # node_id -> set of dependent node_ids
        self.reverse_edges: Dict[str, Set[str]] = {}  # node_id -> set of dependency node_ids
    
    def add_node(self, node: DAGNode) -> None:
        """添加节点"""
        self.nodes[node.node_id] = node
        if node.node_id not in self.edges:
            self.edges[node.node_id] = set()
        if node.node_id not in self.reverse_edges:
            self.reverse_edges[node.node_id] = set()
        
        # 建立依赖关系
        for dep_id in node.dependencies:
            if dep_id not in self.reverse_edges:
                self.reverse_edges[dep_id] = set()
            self.reverse_edges[dep_id].add(node.node_id)
            
            if dep_id in self.edges:
                self.edges[dep_id].add(node.node_id)
    
    def add_edge(self, from_node_id: str, to_node_id: str) -> None:
        """添加边"""
        if from_node_id not in self.edges:
            self.edges[from_node_id] = set()
        self.edges[from_node_id].add(to_node_id)
        
        if to_node_id not in self.reverse_edges:
            self.reverse_edges[to_node_id] = set()
        self.reverse_edges[to_node_id].add(from_node_id)
        
        # 更新节点的依赖关系
        if to_node_id in self.nodes:
            if from_node_id not in self.nodes[to_node_id].dependencies:
                self.nodes[to_node_id].dependencies.append(from_node_id)
    
    def topological_sort(self) -> List[str]:
        """拓扑排序 - Kahn算法"""
        in_degree = {node_id: len(self.reverse_edges.get(node_id, set())) 
                     for node_id in self.nodes}
        
        queue = deque([node_id for node_id, degree in in_degree.items() if degree == 0])
        result = []
        
        while queue:
            node_id = queue.popleft()
            result.append(node_id)
            
            for dependent_id in self.edges.get(node_id, set()):
                in_degree[dependent_id] -= 1
                if in_degree[dependent_id] == 0:
                    queue.append(dependent_id)
        
        if len(result) != len(self.nodes):
            raise ValueError("图中存在环，无法进行拓扑排序")
        
        return result
    
    def get_ready_nodes(self) -> List[str]:
        """获取可执行的节点（依赖都已完成）"""
        ready = []
        for node_id, node in self.nodes.items():
            if node.status != NodeStatus.PENDING:
                continue
            
            # 检查所有依赖是否已完成
            dependencies_completed = all(
                self.nodes[dep_id].status == NodeStatus.COMPLETED
                for dep_id in node.dependencies
                if dep_id in self.nodes
            )
            
            if dependencies_completed:
                ready.append(node_id)
        
        return ready
    
    def get_node_dependencies(self, node_id: str) -> List[str]:
        """获取节点的依赖列表"""
        if node_id not in self.nodes:
            return []
        return self.nodes[node_id].dependencies
    
    def get_dependent_nodes(self, node_id: str) -> List[str]:
        """获取依赖于该节点的节点列表"""
        return list(self.edges.get(node_id, set()))
    
    def has_cycle(self) -> bool:
        """检查图中是否存在环"""
        try:
            self.topological_sort()
            return False
        except ValueError:
            return True


class WorkflowEngine:
    """工作流执行引擎"""
    
    def __init__(self, max_concurrent: int = 5):
        self.max_concurrent = max_concurrent
        self.graph: Optional[DAGGraph] = None
        self.task_id: Optional[str] = None
        self.node_executors: Dict[str, Callable] = {}
        self.on_node_complete: Optional[Callable] = None
        self.on_node_fail: Optional[Callable] = None
        self._semaphore = asyncio.Semaphore(max_concurrent)
    
    def register_executor(self, node_type: NodeType, executor: Callable) -> None:
        """注册节点执行器"""
        self.node_executors[node_type] = executor
    
    def set_callbacks(self, 
                      on_complete: Optional[Callable] = None,
                      on_fail: Optional[Callable] = None) -> None:
        """设置回调函数"""
        self.on_node_complete = on_complete
        self.on_node_fail = on_fail
    
    async def execute_workflow(self, graph: DAGGraph, task_id: str) -> Dict[str, Any]:
        """执行完整工作流"""
        self.graph = graph
        self.task_id = task_id
        
        logger.info(f"开始执行工作流", task_id=task_id, node_count=len(graph.nodes))
        
        # 检查环
        if graph.has_cycle():
            raise ValueError("工作流图中存在环，无法执行")
        
        # 执行节点
        completed_nodes = set()
        failed_nodes = set()
        
        while len(completed_nodes) + len(failed_nodes) < len(graph.nodes):
            # 获取可执行的节点
            ready_nodes = graph.get_ready_nodes()
            
            if not ready_nodes:
                if failed_nodes:
                    logger.error(f"工作流执行失败，有节点失败且无其他可执行节点", 
                               task_id=task_id, failed_nodes=list(failed_nodes))
                    break
                await asyncio.sleep(0.1)
                continue
            
            # 并行执行就绪的节点
            tasks = []
            for node_id in ready_nodes:
                node = graph.nodes[node_id]
                task = asyncio.create_task(
                    self._execute_node_with_semaphore(node)
                )
                tasks.append(task)
            
            # 等待所有任务完成
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 处理结果
            for node_id, result in zip(ready_nodes, results):
                if isinstance(result, Exception):
                    failed_nodes.add(node_id)
                else:
                    completed_nodes.add(node_id)
        
        # 汇总结果
        success = len(failed_nodes) == 0
        result = {
            "task_id": task_id,
            "success": success,
            "completed_nodes": list(completed_nodes),
            "failed_nodes": list(failed_nodes),
            "total_nodes": len(graph.nodes),
        }
        
        logger.info(f"工作流执行完成", task_id=task_id, success=success)
        return result
    
    async def _execute_node_with_semaphore(self, node: DAGNode) -> Any:
        """使用信号量执行节点"""
        async with self._semaphore:
            return await self.execute_node(node)
    
    async def execute_node(self, node: DAGNode) -> Any:
        """执行单个节点"""
        node.status = NodeStatus.RUNNING
        node.started_at = datetime.utcnow()
        
        logger.info(f"开始执行节点", task_id=self.task_id, node_id=node.node_id, 
                   node_type=node.node_type.value)
        
        try:
            # 获取执行器
            executor = self.node_executors.get(node.node_type)
            if not executor:
                raise ValueError(f"未找到节点类型 {node.node_type} 的执行器")
            
            # 收集依赖节点的输出作为输入
            input_data = self._collect_node_input(node)
            node.input_data = input_data
            
            # 执行节点
            output_data = await executor(node, input_data)
            node.output_data = output_data
            
            # 标记完成
            node.status = NodeStatus.COMPLETED
            node.completed_at = datetime.utcnow()
            
            logger.info(f"节点执行完成", task_id=self.task_id, node_id=node.node_id)
            
            # 回调
            if self.on_node_complete:
                await self.on_node_complete(node)
            
            return output_data
            
        except Exception as e:
            logger.error(f"节点执行失败", task_id=self.task_id, node_id=node.node_id, error=str(e))
            
            # 处理失败
            await self.handle_node_failure(node, e)
            
            # 回调
            if self.on_node_fail:
                await self.on_node_fail(node, e)
            
            raise
    
    def _collect_node_input(self, node: DAGNode) -> Dict[str, Any]:
        """收集节点的输入数据"""
        input_data = {"task_id": self.task_id}
        
        # 收集依赖节点的输出
        for dep_id in node.dependencies:
            if dep_id in self.graph.nodes:
                dep_node = self.graph.nodes[dep_id]
                if dep_node.status == NodeStatus.COMPLETED:
                    input_data[dep_id] = dep_node.output_data
        
        return input_data
    
    async def handle_node_failure(self, node: DAGNode, error: Exception) -> None:
        """处理节点失败"""
        node.error_message = str(error)
        node.retry_count += 1
        
        # 检查是否需要重试
        if node.retry_count < node.max_retries:
            node.status = NodeStatus.RETRYING
            logger.warning(f"节点失败，准备重试", task_id=self.task_id, node_id=node.node_id,
                         retry_count=node.retry_count, max_retries=node.max_retries)
            
            # 延迟后重试
            await asyncio.sleep(2 ** node.retry_count)  # 指数退避
            await self.execute_node(node)
        else:
            node.status = NodeStatus.FAILED
            logger.error(f"节点执行失败，已达最大重试次数", task_id=self.task_id, 
                        node_id=node.node_id, retry_count=node.retry_count)
    
    async def retry_node(self, node_id: str) -> Any:
        """重试节点"""
        if not self.graph or node_id not in self.graph.nodes:
            raise ValueError(f"节点 {node_id} 不存在")
        
        node = self.graph.nodes[node_id]
        node.status = NodeStatus.PENDING
        node.error_message = None
        node.retry_count = 0
        
        return await self.execute_node(node)
    
    def get_workflow_status(self) -> Dict[str, Any]:
        """获取工作流状态"""
        if not self.graph:
            return {}
        
        status_count = {
            "pending": 0,
            "running": 0,
            "completed": 0,
            "failed": 0,
            "retrying": 0,
            "skipped": 0,
        }
        
        for node in self.graph.nodes.values():
            status_count[node.status.value] += 1
        
        return {
            "task_id": self.task_id,
            "total_nodes": len(self.graph.nodes),
            "status_count": status_count,
            "progress": status_count["completed"] / len(self.graph.nodes) if self.graph.nodes else 0,
            "nodes": {node_id: node.to_dict() for node_id, node in self.graph.nodes.items()},
        }
