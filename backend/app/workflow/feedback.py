"""
反馈循环机制

实现质检不通过时的反馈循环
"""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from app.utils.logger import get_logger

logger = get_logger(__name__)


class IssueType(str, Enum):
    """问题类型"""
    DATA = "data"           # 数据问题
    ANALYSIS = "analysis"   # 分析问题
    WRITING = "writing"     # 撰写问题
    FORMAT = "format"       # 格式问题
    LOGIC = "logic"         # 逻辑问题
    OTHER = "other"         # 其他问题


class FeedbackPath(str, Enum):
    """反馈路径"""
    RESEARCH = "research"     # 返回采集
    ANALYSIS = "analysis"     # 返回分析
    WRITING = "writing"       # 返回撰写
    NO_ACTION = "no_action"   # 无需操作


@dataclass
class Issue:
    """问题记录"""
    issue_id: str
    issue_type: IssueType
    location: str
    description: str
    suggested_fix: str
    created_at: datetime
    resolved: bool = False
    resolved_at: Optional[datetime] = None


@dataclass
class RevisionRecord:
    """修改记录"""
    revision_id: str
    task_id: str
    report_id: str
    iteration: int
    issues: List[Issue]
    feedback_path: FeedbackPath
    changes_made: str
    created_at: datetime
    quality_score_before: float
    quality_score_after: Optional[float] = None


class FeedbackLoopManager:
    """反馈循环管理器"""
    
    def __init__(self, max_iterations: int = 3):
        self.max_iterations = max_iterations
        self.revision_history: Dict[str, List[RevisionRecord]] = {}
    
    def classify_issue(self, issue_description: str, issue_location: str) -> IssueType:
        """分类问题类型"""
        description_lower = issue_description.lower()
        location_lower = issue_location.lower()
        
        # 数据相关问题
        data_keywords = ["数据", "采集", "来源", "准确", "缺失", "不完整", "data", "source", "missing"]
        if any(keyword in description_lower for keyword in data_keywords):
            return IssueType.DATA
        
        # 分析相关问题
        analysis_keywords = ["分析", "对比", "结论", "洞察", "analysis", "comparison", "conclusion"]
        if any(keyword in description_lower for keyword in analysis_keywords):
            return IssueType.ANALYSIS
        
        # 撰写相关问题
        writing_keywords = ["撰写", "报告", "内容", "章节", "writing", "report", "content"]
        if any(keyword in description_lower for keyword in writing_keywords):
            return IssueType.WRITING
        
        # 格式相关问题
        format_keywords = ["格式", "排版", "样式", "表格", "format", "style", "table"]
        if any(keyword in description_lower for keyword in format_keywords):
            return IssueType.FORMAT
        
        # 逻辑相关问题
        logic_keywords = ["逻辑", "矛盾", "不一致", "logic", "contradiction", "inconsistent"]
        if any(keyword in description_lower for keyword in logic_keywords):
            return IssueType.LOGIC
        
        return IssueType.OTHER
    
    def get_feedback_path(self, issues: List[Issue]) -> FeedbackPath:
        """根据问题列表确定反馈路径"""
        if not issues:
            return FeedbackPath.NO_ACTION
        
        # 统计问题类型
        type_count = {}
        for issue in issues:
            type_count[issue.issue_type] = type_count.get(issue.issue_type, 0) + 1
        
        # 按优先级确定反馈路径
        if type_count.get(IssueType.DATA, 0) > 0:
            return FeedbackPath.RESEARCH
        elif type_count.get(IssueType.ANALYSIS, 0) > 0:
            return FeedbackPath.ANALYSIS
        elif type_count.get(IssueType.WRITING, 0) > 0:
            return FeedbackPath.WRITING
        elif type_count.get(IssueType.LOGIC, 0) > 0:
            return FeedbackPath.ANALYSIS
        else:
            return FeedbackPath.WRITING
    
    def check_max_iterations(self, task_id: str) -> bool:
        """检查是否超过最大迭代次数"""
        revisions = self.revision_history.get(task_id, [])
        return len(revisions) >= self.max_iterations
    
    def record_revision(self, task_id: str, report_id: str, 
                       issues: List[Dict[str, Any]], 
                       quality_score_before: float,
                       changes_made: str = "") -> RevisionRecord:
        """记录修改历史"""
        # 获取当前迭代次数
        revisions = self.revision_history.get(task_id, [])
        iteration = len(revisions) + 1
        
        # 转换问题列表
        issue_objects = []
        for issue_data in issues:
            issue = Issue(
                issue_id=f"issue-{task_id}-{iteration}-{len(issue_objects)}",
                issue_type=self.classify_issue(
                    issue_data.get("description", ""),
                    issue_data.get("location", "")
                ),
                location=issue_data.get("location", ""),
                description=issue_data.get("description", ""),
                suggested_fix=issue_data.get("suggested_fix", ""),
                created_at=datetime.utcnow(),
            )
            issue_objects.append(issue)
        
        # 确定反馈路径
        feedback_path = self.get_feedback_path(issue_objects)
        
        # 创建修改记录
        revision = RevisionRecord(
            revision_id=f"rev-{task_id}-{iteration}",
            task_id=task_id,
            report_id=report_id,
            iteration=iteration,
            issues=issue_objects,
            feedback_path=feedback_path,
            changes_made=changes_made,
            created_at=datetime.utcnow(),
            quality_score_before=quality_score_before,
        )
        
        # 保存到历史记录
        if task_id not in self.revision_history:
            self.revision_history[task_id] = []
        self.revision_history[task_id].append(revision)
        
        logger.info(f"记录修改历史", task_id=task_id, iteration=iteration,
                   feedback_path=feedback_path.value, issue_count=len(issue_objects))
        
        return revision
    
    def update_revision_result(self, task_id: str, iteration: int, 
                              quality_score_after: float) -> None:
        """更新修改结果"""
        revisions = self.revision_history.get(task_id, [])
        for revision in revisions:
            if revision.iteration == iteration:
                revision.quality_score_after = quality_score_after
                
                # 标记问题为已解决
                for issue in revision.issues:
                    issue.resolved = True
                    issue.resolved_at = datetime.utcnow()
                
                logger.info(f"更新修改结果", task_id=task_id, iteration=iteration,
                           quality_score_after=quality_score_after)
                break
    
    def get_revision_history(self, task_id: str) -> List[RevisionRecord]:
        """获取修改历史"""
        return self.revision_history.get(task_id, [])
    
    def get_revision_stats(self, task_id: str) -> Dict[str, Any]:
        """获取修改统计信息"""
        revisions = self.revision_history.get(task_id, [])
        
        if not revisions:
            return {
                "total_revisions": 0,
                "total_issues": 0,
                "average_quality_improvement": 0,
            }
        
        total_issues = sum(len(r.issues) for r in revisions)
        
        # 计算质量提升
        quality_improvements = []
        for r in revisions:
            if r.quality_score_after is not None:
                improvement = r.quality_score_after - r.quality_score_before
                quality_improvements.append(improvement)
        
        avg_improvement = sum(quality_improvements) / len(quality_improvements) if quality_improvements else 0
        
        # 统计问题类型
        issue_type_count = {}
        for r in revisions:
            for issue in r.issues:
                issue_type = issue.issue_type.value
                issue_type_count[issue_type] = issue_type_count.get(issue_type, 0) + 1
        
        return {
            "total_revisions": len(revisions),
            "total_issues": total_issues,
            "average_quality_improvement": round(avg_improvement, 2),
            "issue_type_distribution": issue_type_count,
            "max_iterations_reached": len(revisions) >= self.max_iterations,
        }
    
    def should_continue_revision(self, task_id: str, current_score: float, 
                                 threshold: float = 70.0) -> bool:
        """判断是否应该继续修改"""
        # 检查是否超过最大迭代次数
        if self.check_max_iterations(task_id):
            logger.warning(f"已达最大迭代次数", task_id=task_id, 
                          max_iterations=self.max_iterations)
            return False
        
        # 检查是否已达到阈值
        if current_score >= threshold:
            logger.info(f"质量分数已达到阈值", task_id=task_id, 
                       score=current_score, threshold=threshold)
            return False
        
        return True
    
    def generate_feedback_summary(self, task_id: str) -> str:
        """生成反馈摘要"""
        stats = self.get_revision_stats(task_id)
        revisions = self.revision_history.get(task_id, [])
        
        if not revisions:
            return "无修改历史"
        
        summary_lines = [
            f"## 反馈循环摘要",
            f"",
            f"- 总修改次数: {stats['total_revisions']}",
            f"- 总问题数: {stats['total_issues']}",
            f"- 平均质量提升: {stats['average_quality_improvement']:.1f}分",
            f"",
            f"### 问题类型分布",
        ]
        
        for issue_type, count in stats['issue_type_distribution'].items():
            summary_lines.append(f"- {issue_type}: {count}个")
        
        summary_lines.append("")
        summary_lines.append("### 修改历史")
        
        for revision in revisions:
            summary_lines.append(f"\n**第{revision.iteration}轮修改**")
            summary_lines.append(f"- 反馈路径: {revision.feedback_path.value}")
            summary_lines.append(f"- 问题数: {len(revision.issues)}")
            summary_lines.append(f"- 修改前分数: {revision.quality_score_before:.1f}")
            if revision.quality_score_after:
                summary_lines.append(f"- 修改后分数: {revision.quality_score_after:.1f}")
            
            for issue in revision.issues:
                summary_lines.append(f"  - [{issue.issue_type.value}] {issue.description}")
        
        return "\n".join(summary_lines)


# 全局反馈循环管理器实例
_feedback_manager: Optional[FeedbackLoopManager] = None


def get_feedback_manager(max_iterations: int = 3) -> FeedbackLoopManager:
    """获取反馈循环管理器实例"""
    global _feedback_manager
    if _feedback_manager is None:
        _feedback_manager = FeedbackLoopManager(max_iterations=max_iterations)
    return _feedback_manager
