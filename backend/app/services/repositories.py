"""
Repository classes for data access layer.

提供简化的数据访问层实现，用于演示和开发。
实际生产环境应使用完整的数据库连接。
"""

from typing import Any, Dict, List, Optional
from datetime import datetime
from uuid import uuid4, UUID
import asyncio


class TaskRepository:
    """任务仓库 - 内存存储（演示用）"""
    
    _tasks: Dict[str, Any] = {}
    _lock = asyncio.Lock()
    
    async def create(self, task_data: Dict[str, Any]) -> Any:
        """创建任务"""
        task_id = str(uuid4())
        task = {
            "id": task_id,
            "task_name": task_data.get("task_name", "未命名任务"),
            "status": task_data.get("status", "pending"),
            "competitors": task_data.get("competitors", []),
            "analysis_dimensions": task_data.get("analysis_dimensions", []),
            "data_sources": task_data.get("data_sources", []),
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "completed_at": None,
            "error_message": None,
        }
        async with self._lock:
            self._tasks[task_id] = task
        return type('Task', (), task)()
    
    async def get_by_id(self, task_id: str) -> Optional[Any]:
        """根据ID获取任务"""
        async with self._lock:
            task_data = self._tasks.get(task_id)
        if task_data:
            return type('Task', (), task_data)()
        return None
    
    async def get_all(self, filters: Dict = None, pagination: Dict = None) -> List[Any]:
        """获取任务列表"""
        async with self._lock:
            tasks = list(self._tasks.values())
        
        if filters and "status" in filters:
            tasks = [t for t in tasks if t["status"] == filters["status"]]
        
        # 按创建时间倒序
        tasks.sort(key=lambda x: x.get("created_at", datetime.min), reverse=True)
        
        if pagination:
            page = pagination.get("page", 1)
            size = pagination.get("size", 20)
            start = (page - 1) * size
            tasks = tasks[start:start + size]
        
        return [type('Task', (), t)() for t in tasks]
    
    async def count(self, filters: Dict = None) -> int:
        """统计任务数量"""
        async with self._lock:
            return len(self._tasks)
    
    async def update(self, task_id: str, update_data: Dict[str, Any]) -> Optional[Any]:
        """更新任务"""
        async with self._lock:
            if task_id not in self._tasks:
                return None
            self._tasks[task_id].update(update_data)
            self._tasks[task_id]["updated_at"] = datetime.utcnow()
            task_data = self._tasks[task_id].copy()
        return type('Task', (), task_data)()
    
    async def update_status(self, task_id: str, status: str) -> bool:
        """更新任务状态"""
        return await self.update(task_id, {"status": status}) is not None
    
    async def delete(self, task_id: str) -> bool:
        """删除任务"""
        async with self._lock:
            if task_id in self._tasks:
                del self._tasks[task_id]
                return True
            return False


class AgentExecutionRepository:
    """Agent 执行记录仓库 - 内存存储"""
    
    _executions: Dict[str, Any] = {}
    _lock = asyncio.Lock()
    
    async def create(self, execution_data: Dict[str, Any]) -> Any:
        """创建执行记录"""
        execution_id = str(uuid4())
        execution = {
            "id": execution_id,
            "task_id": execution_data.get("task_id"),
            "agent_type": execution_data.get("agent_type", "unknown"),
            "agent_name": execution_data.get("agent_name", "Unknown Agent"),
            "status": execution_data.get("status", "pending"),
            "input_data": execution_data.get("input_data", {}),
            "output_data": execution_data.get("output_data", {}),
            "execution_logs": execution_data.get("execution_logs", ""),
            "started_at": datetime.utcnow(),
            "completed_at": None,
            "execution_time_ms": None,
            "token_usage": 0,
        }
        async with self._lock:
            self._executions[execution_id] = execution
        return type('Execution', (), execution)()
    
    async def get_by_id(self, execution_id: str) -> Optional[Any]:
        """根据ID获取执行记录"""
        async with self._lock:
            execution_data = self._executions.get(execution_id)
        if execution_data:
            return type('Execution', (), execution_data)()
        return None
    
    async def get_by_task_id(self, task_id: str) -> List[Any]:
        """获取任务的执行记录"""
        async with self._lock:
            executions = [e for e in self._executions.values() if e.get("task_id") == task_id]
        executions.sort(key=lambda x: x.get("started_at", datetime.min), reverse=True)
        return [type('Execution', (), e)() for e in executions]
    
    async def get_by_filters(self, filters: Dict, pagination: Dict = None) -> List[Any]:
        """根据条件筛选执行记录"""
        async with self._lock:
            executions = list(self._executions.values())
        
        if "task_id" in filters:
            executions = [e for e in executions if e.get("task_id") == filters["task_id"]]
        if "agent_type" in filters:
            executions = [e for e in executions if e.get("agent_type") == filters["agent_type"]]
        if "status" in filters:
            executions = [e for e in executions if e.get("status") == filters["status"]]
        
        executions.sort(key=lambda x: x.get("started_at", datetime.min), reverse=True)
        return [type('Execution', (), e)() for e in executions]
    
    async def count(self, filters: Dict = None) -> int:
        """统计执行记录数量"""
        async with self._lock:
            return len(self._executions)
    
    async def update(self, execution_id: str, update_data: Dict[str, Any]) -> Optional[Any]:
        """更新执行记录"""
        async with self._lock:
            if execution_id not in self._executions:
                return None
            self._executions[execution_id].update(update_data)
            execution_data = self._executions[execution_id].copy()
        return type('Execution', (), execution_data)()
    
    async def add_logs(self, execution_id: str, logs: str) -> bool:
        """添加执行日志"""
        async with self._lock:
            if execution_id in self._executions:
                current_logs = self._executions[execution_id].get("execution_logs", "")
                self._executions[execution_id]["execution_logs"] = current_logs + "\n" + logs
                return True
            return False


class CollectedDataRepository:
    """采集数据仓库 - 内存存储"""
    
    _data: Dict[str, Any] = {}
    _lock = asyncio.Lock()
    
    async def create(self, data: Dict[str, Any]) -> Any:
        """创建采集数据"""
        data_id = str(uuid4())
        data["id"] = data_id
        data["collected_at"] = datetime.utcnow()
        async with self._lock:
            self._data[data_id] = data
        return type('CollectedData', (), data)()
    
    async def bulk_create(self, data_list: List[Dict[str, Any]]) -> List[Any]:
        """批量创建采集数据"""
        results = []
        for data in data_list:
            result = await self.create(data)
            results.append(result)
        return results
    
    async def get_by_task_id(self, task_id: str) -> List[Any]:
        """获取任务的采集数据"""
        async with self._lock:
            data_list = [d for d in self._data.values() if d.get("task_id") == task_id]
        return [type('CollectedData', (), d)() for d in data_list]
    
    async def get_by_competitor(self, task_id: str, competitor_name: str) -> List[Any]:
        """获取指定竞品的数据"""
        async with self._lock:
            data_list = [
                d for d in self._data.values() 
                if d.get("task_id") == task_id and d.get("competitor_name") == competitor_name
            ]
        return [type('CollectedData', (), d)() for d in data_list]


class ReportRepository:
    """报告仓库 - 内存存储"""
    
    _reports: Dict[str, Any] = {}
    _lock = asyncio.Lock()
    
    async def create(self, report_data: Dict[str, Any]) -> Any:
        """创建报告"""
        report_id = str(uuid4())
        report = {
            "id": report_id,
            "task_id": report_data.get("task_id"),
            "execution_id": report_data.get("execution_id"),
            "report_title": report_data.get("report_title", "未命名报告"),
            "report_content": report_data.get("report_content", ""),
            "report_summary": report_data.get("report_summary", ""),
            "quality_score": report_data.get("quality_score"),
            "version": report_data.get("version", 1),
            "is_final": report_data.get("is_final", False),
            "file_path": report_data.get("file_path"),
            "created_at": datetime.utcnow(),
        }
        async with self._lock:
            self._reports[report_id] = report
        return type('Report', (), report)()
    
    async def get_by_id(self, report_id: str) -> Optional[Any]:
        """根据ID获取报告"""
        async with self._lock:
            report_data = self._reports.get(report_id)
        if report_data:
            return type('Report', (), report_data)()
        return None
    
    async def get_by_task_id(self, task_id: str) -> List[Any]:
        """获取任务的报告列表"""
        async with self._lock:
            reports = [r for r in self._reports.values() if r.get("task_id") == task_id]
        reports.sort(key=lambda x: x.get("created_at", datetime.min), reverse=True)
        return [type('Report', (), r)() for r in reports]
    
    async def update(self, report_id: str, update_data: Dict[str, Any]) -> Optional[Any]:
        """更新报告"""
        async with self._lock:
            if report_id not in self._reports:
                return None
            self._reports[report_id].update(update_data)
            report_data = self._reports[report_id].copy()
        return type('Report', (), report_data)()
    
    async def mark_as_final(self, report_id: str) -> bool:
        """标记为最终报告"""
        result = await self.update(report_id, {"is_final": True})
        return result is not None


class TraceabilityRepository:
    """溯源链路仓库 - 内存存储"""
    
    _links: Dict[str, Any] = {}
    _lock = asyncio.Lock()
    
    async def create(self, link_data: Dict[str, Any]) -> Any:
        """创建溯源链路"""
        link_id = str(uuid4())
        link = {
            "id": link_id,
            "task_id": link_data.get("task_id"),
            "conclusion_id": link_data.get("conclusion_id"),
            "conclusion_text": link_data.get("conclusion_text"),
            "source_type": link_data.get("source_type"),
            "source_id": link_data.get("source_id"),
            "source_url": link_data.get("source_url"),
            "agent_execution_id": link_data.get("agent_execution_id"),
            "created_at": datetime.utcnow(),
        }
        async with self._lock:
            self._links[link_id] = link
        return type('TraceabilityLink', (), link)()
    
    async def get_by_task_id(self, task_id: str) -> List[Any]:
        """获取任务的溯源链路"""
        async with self._lock:
            links = [l for l in self._links.values() if l.get("task_id") == task_id]
        return [type('TraceabilityLink', (), l)() for l in links]
    
    async def get_by_conclusion_id(self, conclusion_id: str) -> List[Any]:
        """获取指定结论的溯源"""
        async with self._lock:
            links = [l for l in self._links.values() if l.get("conclusion_id") == conclusion_id]
        return [type('TraceabilityLink', (), l)() for l in links]
    
    async def get_by_report_id(self, report_id: str) -> List[Any]:
        """获取报告的溯源链路（简化实现）"""
        # 实际应该通过 task_id 关联
        return []
    
    async def get_full_chain(self, conclusion_id: str) -> List[Dict[str, Any]]:
        """获取完整溯源链"""
        links = await self.get_by_conclusion_id(conclusion_id)
        return [
            {
                "agent_type": link.source_type if hasattr(link, 'source_type') else "unknown",
                "output_summary": link.conclusion_text if hasattr(link, 'conclusion_text') else "",
                "timestamp": link.created_at.isoformat() if hasattr(link, 'created_at') and link.created_at else "",
            }
            for link in links
        ]


class ReviewRecordRepository:
    """质检记录仓库 - 内存存储"""
    
    _records: Dict[str, Any] = {}
    _lock = asyncio.Lock()
    
    async def create(self, record_data: Dict[str, Any]) -> Any:
        """创建质检记录"""
        record_id = str(uuid4())
        record = {
            "id": record_id,
            "task_id": record_data.get("task_id"),
            "execution_id": record_data.get("execution_id"),
            "report_id": record_data.get("report_id"),
            "overall_score": record_data.get("overall_score"),
            "dimension_scores": record_data.get("dimension_scores", {}),
            "issues": record_data.get("issues", []),
            "passed": record_data.get("passed", False),
            "feedback": record_data.get("feedback", ""),
            "created_at": datetime.utcnow(),
        }
        async with self._lock:
            self._records[record_id] = record
        return type('ReviewRecord', (), record)()


class AnalysisResultRepository:
    """分析结果仓库 - 内存存储"""
    
    _results: Dict[str, Any] = {}
    _lock = asyncio.Lock()
    
    async def create(self, result_data: Dict[str, Any]) -> Any:
        """创建分析结果"""
        result_id = str(uuid4())
        result = {
            "id": result_id,
            "task_id": result_data.get("task_id"),
            "execution_id": result_data.get("execution_id"),
            "analysis_type": result_data.get("analysis_type"),
            "analysis_content": result_data.get("analysis_content", {}),
            "insights": result_data.get("insights", []),
            "confidence_score": result_data.get("confidence_score"),
        }
        async with self._lock:
            self._results[result_id] = result
        return type('AnalysisResult', (), result)()
