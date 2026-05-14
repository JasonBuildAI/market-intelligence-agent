"""
AI 驱动竞品分析 Agent 协作系统 - 溯源工具

用于创建结论与数据源的关联，生成完整的溯源链路
"""

import uuid
import hashlib
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import TraceabilityLink
from app.services.repositories import TraceabilityRepository


class SourceType(str, Enum):
    """溯源来源类型"""
    COLLECTED_DATA = "collected_data"
    ANALYSIS_RESULT = "analysis_result"
    LLM_GENERATED = "llm_generated"
    HUMAN_INPUT = "human_input"
    EXTERNAL_REFERENCE = "external_reference"


class ConfidenceLevel(str, Enum):
    """溯源可信度等级"""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNVERIFIED = "unverified"


@dataclass
class SourceNode:
    """溯源节点"""
    source_id: str
    source_type: SourceType
    source_url: Optional[str] = None
    content: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    collected_at: Optional[datetime] = None
    credibility: float = 1.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "source_id": self.source_id,
            "source_type": self.source_type.value,
            "source_url": self.source_url,
            "content": self.content[:200] if self.content else None,
            "metadata": self.metadata,
            "collected_at": self.collected_at.isoformat() if self.collected_at else None,
            "credibility": self.credibility,
        }


@dataclass
class ConclusionNode:
    """结论节点"""
    conclusion_id: str
    conclusion_text: str
    conclusion_type: str
    confidence: float = 0.0
    sources: List[SourceNode] = field(default_factory=list)
    parent_conclusions: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "conclusion_id": self.conclusion_id,
            "conclusion_text": self.conclusion_text[:200],
            "conclusion_type": self.conclusion_type,
            "confidence": self.confidence,
            "source_count": len(self.sources),
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class TraceabilityLink:
    """溯源链路"""
    link_id: str
    conclusion_id: str
    source_id: str
    source_type: SourceType
    relevance_score: float = 0.0
    evidence_text: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "link_id": self.link_id,
            "conclusion_id": self.conclusion_id,
            "source_id": self.source_id,
            "source_type": self.source_type.value,
            "relevance_score": self.relevance_score,
            "evidence_text": self.evidence_text,
            "created_at": self.created_at.isoformat(),
        }


class TraceabilityManager:
    """
    溯源管理器
    
    核心功能:
    - 创建结论与数据源的关联
    - 生成溯源链路
    - 验证结论的可追溯性
    - 生成溯源报告
    """
    
    def __init__(self, session: AsyncSession, task_id: int):
        self.session = session
        self.task_id = task_id
        self.traceability_repository = TraceabilityRepository(session)
        
        self._conclusions: Dict[str, ConclusionNode] = {}
        self._sources: Dict[str, SourceNode] = {}
        self._links: List[TraceabilityLink] = []
    
    def register_source(
        self,
        source_id: str,
        source_type: SourceType,
        content: Optional[str] = None,
        source_url: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        credibility: float = 1.0
    ) -> SourceNode:
        """
        注册数据源
        
        Args:
            source_id: 数据源唯一标识
            source_type: 数据源类型
            content: 数据内容
            source_url: 数据来源URL
            metadata: 元数据
            credibility: 可信度 (0-1)
        
        Returns:
            注册的源节点
        """
        source = SourceNode(
            source_id=source_id,
            source_type=source_type,
            source_url=source_url,
            content=content,
            metadata=metadata or {},
            collected_at=datetime.utcnow(),
            credibility=credibility,
        )
        
        self._sources[source_id] = source
        return source
    
    def register_conclusion(
        self,
        conclusion_text: str,
        conclusion_type: str = "general",
        sources: Optional[List[SourceNode]] = None,
        parent_conclusions: Optional[List[str]] = None,
        confidence: float = 0.0
    ) -> ConclusionNode:
        """
        注册结论
        
        Args:
            conclusion_text: 结论文本
            conclusion_type: 结论类型
            sources: 支撑该结论的源节点列表
            parent_conclusions: 父结论ID列表
            confidence: 置信度
        
        Returns:
            注册的结论节点
        """
        conclusion_id = self._generate_conclusion_id(conclusion_text)
        
        conclusion = ConclusionNode(
            conclusion_id=conclusion_id,
            conclusion_text=conclusion_text,
            conclusion_type=conclusion_type,
            confidence=confidence,
            sources=sources or [],
            parent_conclusions=parent_conclusions or [],
            created_at=datetime.utcnow(),
        )
        
        self._conclusions[conclusion_id] = conclusion
        
        for source in (sources or []):
            self._create_link(conclusion_id, source)
        
        return conclusion
    
    def _create_link(
        self,
        conclusion_id: str,
        source: SourceNode,
        relevance_score: float = 0.8
    ) -> TraceabilityLink:
        """
        创建溯源链路
        
        Args:
            conclusion_id: 结论ID
            source: 源节点
            relevance_score: 关联度分数
        
        Returns:
            创建的链路
        """
        link = TraceabilityLink(
            link_id=str(uuid.uuid4()),
            conclusion_id=conclusion_id,
            source_id=source.source_id,
            source_type=source.source_type,
            relevance_score=relevance_score,
            evidence_text=source.content[:100] if source.content else None,
        )
        
        self._links.append(link)
        return link
    
    def get_traceability_chain(
        self,
        conclusion_id: str,
        max_depth: int = 5
    ) -> List[Dict[str, Any]]:
        """
        获取结论的完整溯源链路
        
        Args:
            conclusion_id: 结论ID
            max_depth: 最大追溯深度
        
        Returns:
            溯源链路列表
        """
        chain = []
        visited = set()
        
        def traverse(current_id: str, depth: int):
            if depth > max_depth or current_id in visited:
                return
            
            visited.add(current_id)
            
            conclusion = self._conclusions.get(current_id)
            if conclusion:
                chain.append({
                    "type": "conclusion",
                    "data": conclusion.to_dict(),
                    "depth": depth,
                })
                
                for source in conclusion.sources:
                    chain.append({
                        "type": "source",
                        "data": source.to_dict(),
                        "depth": depth + 1,
                    })
                
                for parent_id in conclusion.parent_conclusions:
                    traverse(parent_id, depth + 1)
        
        traverse(conclusion_id, 0)
        return chain
    
    def verify_traceability(
        self,
        conclusion_id: str
    ) -> Dict[str, Any]:
        """
        验证结论的可追溯性
        
        Args:
            conclusion_id: 结论ID
        
        Returns:
            验证结果
        """
        conclusion = self._conclusions.get(conclusion_id)
        
        if not conclusion:
            return {
                "conclusion_id": conclusion_id,
                "verified": False,
                "reason": "结论未找到",
                "confidence_level": ConfidenceLevel.UNVERIFIED.value,
            }
        
        if not conclusion.sources:
            return {
                "conclusion_id": conclusion_id,
                "verified": False,
                "reason": "结论缺少数据源",
                "confidence_level": ConfidenceLevel.UNVERIFIED.value,
            }
        
        total_credibility = sum(s.credibility for s in conclusion.sources)
        avg_credibility = total_credibility / len(conclusion.sources)
        
        if avg_credibility >= 0.8 and len(conclusion.sources) >= 2:
            confidence_level = ConfidenceLevel.HIGH
        elif avg_credibility >= 0.5:
            confidence_level = ConfidenceLevel.MEDIUM
        else:
            confidence_level = ConfidenceLevel.LOW
        
        source_types = list(set(s.source_type.value for s in conclusion.sources))
        
        return {
            "conclusion_id": conclusion_id,
            "verified": True,
            "confidence_level": confidence_level.value,
            "source_count": len(conclusion.sources),
            "avg_source_credibility": avg_credibility,
            "source_types": source_types,
            "verification_timestamp": datetime.utcnow().isoformat(),
        }
    
    def generate_traceability_report(
        self,
        conclusion_ids: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        生成溯源报告
        
        Args:
            conclusion_ids: 指定结论ID列表，None则包含所有结论
        
        Returns:
            溯源报告
        """
        target_conclusions = (
            [self._conclusions.get(cid) for cid in conclusion_ids if cid in self._conclusions]
            if conclusion_ids
            else list(self._conclusions.values())
        )
        
        verified_count = 0
        unverified_count = 0
        confidence_distribution = {
            ConfidenceLevel.HIGH.value: 0,
            ConfidenceLevel.MEDIUM.value: 0,
            ConfidenceLevel.LOW.value: 0,
            ConfidenceLevel.UNVERIFIED.value: 0,
        }
        
        conclusion_details = []
        
        for conclusion in target_conclusions:
            if conclusion is None:
                continue
                
            verification = self.verify_traceability(conclusion.conclusion_id)
            
            if verification["verified"]:
                verified_count += 1
            else:
                unverified_count += 1
            
            confidence_level = verification.get("confidence_level", ConfidenceLevel.UNVERIFIED.value)
            confidence_distribution[confidence_level] += 1
            
            conclusion_details.append({
                "conclusion_id": conclusion.conclusion_id,
                "conclusion_type": conclusion.conclusion_type,
                "verification": verification,
                "chain_length": len(self.get_traceability_chain(conclusion.conclusion_id)),
            })
        
        total = verified_count + unverified_count
        verification_rate = verified_count / total if total > 0 else 0
        
        return {
            "report_summary": {
                "total_conclusions": total,
                "verified_count": verified_count,
                "unverified_count": unverified_count,
                "verification_rate": verification_rate,
                "confidence_distribution": confidence_distribution,
                "generated_at": datetime.utcnow().isoformat(),
            },
            "conclusion_details": conclusion_details,
            "source_summary": {
                "total_sources": len(self._sources),
                "source_types": self._get_source_type_distribution(),
            },
        }
    
    def _get_source_type_distribution(self) -> Dict[str, int]:
        """获取数据源类型分布"""
        distribution = {}
        for source in self._sources.values():
            source_type = source.source_type.value
            distribution[source_type] = distribution.get(source_type, 0) + 1
        return distribution
    
    def _generate_conclusion_id(self, text: str) -> str:
        """生成结论ID"""
        hash_input = f"{text}_{datetime.utcnow().timestamp()}"
        return hashlib.md5(hash_input.encode()).hexdigest()[:16]
    
    async def save_to_database(
        self,
        agent_execution_id: int
    ) -> List[TraceabilityLink]:
        """
        将溯源链路保存到数据库
        
        Args:
            agent_execution_id: Agent 执行记录ID
        
        Returns:
            保存的链路列表
        """
        saved_links = []
        
        for link in self._links:
            db_link_data = {
                "task_id": self.task_id,
                "conclusion_id": link.conclusion_id,
                "conclusion_text": self._conclusions.get(link.conclusion_id, ConclusionNode(
                    conclusion_id=link.conclusion_id,
                    conclusion_text="",
                    conclusion_type="unknown"
                )).conclusion_text[:500],
                "source_type": link.source_type.value,
                "source_id": link.source_id,
                "source_url": self._sources.get(link.source_id, SourceNode(
                    source_id=link.source_id,
                    source_type=link.source_type
                )).source_url,
                "agent_execution_id": agent_execution_id,
            }
            
            saved_link = await self.traceability_repository.create(db_link_data)
            saved_links.append(saved_link)
        
        return saved_links
    
    def export_to_markdown(
        self,
        conclusion_ids: Optional[List[str]] = None
    ) -> str:
        """
        导出溯源信息为 Markdown 格式
        
        Args:
            conclusion_ids: 指定结论ID列表
        
        Returns:
            Markdown 格式的溯源报告
        """
        report = self.generate_traceability_report(conclusion_ids)
        
        lines = [
            "# 数据溯源报告\n",
            f"**生成时间**: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}\n",
            "---\n",
        ]
        
        summary = report["report_summary"]
        lines.extend([
            "## 摘要\n\n",
            f"- **结论总数**: {summary['total_conclusions']}\n",
            f"- **已验证**: {summary['verified_count']}\n",
            f"- **未验证**: {summary['unverified_count']}\n",
            f"- **验证率**: {summary['verification_rate']*100:.1f}%\n\n",
        ])
        
        lines.append("### 可信度分布\n\n")
        lines.append("| 可信度等级 | 数量 |\n")
        lines.append("|---|---|\n")
        for level, count in summary['confidence_distribution'].items():
            lines.append(f"| {level} | {count} |\n")
        
        lines.append("\n## 结论详情\n\n")
        for detail in report["conclusion_details"]:
            conclusion_id = detail["conclusion_id"][:8]
            conclusion_type = detail["conclusion_type"]
            verification = detail["verification"]
            
            status = "✅" if verification["verified"] else "❌"
            lines.append(f"### {status} 结论 {conclusion_id} ({conclusion_type})\n\n")
            
            if verification["verified"]:
                lines.append(f"- **可信度**: {verification['confidence_level']}\n")
                lines.append(f"- **数据源数量**: {verification['source_count']}\n")
                lines.append(f"- **平均可信度**: {verification['avg_source_credibility']:.2f}\n")
            else:
                lines.append(f"- **未通过原因**: {verification['reason']}\n")
            
            lines.append("\n")
        
        lines.append("## 数据源摘要\n\n")
        source_summary = report["source_summary"]
        lines.append(f"- **数据源总数**: {source_summary['total_sources']}\n\n")
        
        if source_summary['source_types']:
            lines.append("### 数据源类型分布\n\n")
            lines.append("| 类型 | 数量 |\n")
            lines.append("|---|---|\n")
            for source_type, count in source_summary['source_types'].items():
                lines.append(f"| {source_type} | {count} |\n")
        
        return "".join(lines)
    
    def get_unverified_conclusions(self) -> List[ConclusionNode]:
        """
        获取所有未验证的结论
        
        Returns:
            未验证结论列表
        """
        unverified = []
        for conclusion in self._conclusions.values():
            verification = self.verify_traceability(conclusion.conclusion_id)
            if not verification["verified"]:
                unverified.append(conclusion)
        return unverified
    
    def suggest_sources(
        self,
        conclusion_id: str,
        available_sources: List[SourceNode]
    ) -> List[Tuple[SourceNode, float]]:
        """
        为结论推荐可能的数据源
        
        Args:
            conclusion_id: 结论ID
            available_sources: 可用的数据源列表
        
        Returns:
            (数据源, 相关度分数) 列表
        """
        conclusion = self._conclusions.get(conclusion_id)
        if not conclusion:
            return []
        
        conclusion_text = conclusion.conclusion_text.lower()
        suggestions = []
        
        for source in available_sources:
            if source.source_id in [s.source_id for s in conclusion.sources]:
                continue
            
            source_text = (source.content or "").lower()
            
            conclusion_words = set(conclusion_text.split())
            source_words = set(source_text.split())
            
            if conclusion_words and source_words:
                common_words = conclusion_words & source_words
                relevance = len(common_words) / len(conclusion_words)
            else:
                relevance = 0.0
            
            if relevance > 0.1:
                suggestions.append((source, relevance))
        
        suggestions.sort(key=lambda x: x[1], reverse=True)
        return suggestions[:5]


class TraceabilityValidator:
    """
    溯源验证器
    
    用于验证溯源链路的完整性和有效性
    """
    
    @staticmethod
    def validate_chain_integrity(
        chain: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        验证溯源链路的完整性
        
        Args:
            chain: 溯源链路
        
        Returns:
            验证结果
        """
        if not chain:
            return {
                "valid": False,
                "reason": "溯源链路为空",
            }
        
        has_conclusion = any(item["type"] == "conclusion" for item in chain)
        has_source = any(item["type"] == "source" for item in chain)
        
        if not has_conclusion:
            return {
                "valid": False,
                "reason": "溯源链路缺少结论节点",
            }
        
        if not has_source:
            return {
                "valid": False,
                "reason": "溯源链路缺少数据源节点",
            }
        
        return {
            "valid": True,
            "chain_length": len(chain),
            "conclusion_count": sum(1 for item in chain if item["type"] == "conclusion"),
            "source_count": sum(1 for item in chain if item["type"] == "source"),
        }
    
    @staticmethod
    def calculate_chain_confidence(
        chain: List[Dict[str, Any]]
    ) -> float:
        """
        计算溯源链路的整体可信度
        
        Args:
            chain: 溯源链路
        
        Returns:
            整体可信度 (0-1)
        """
        if not chain:
            return 0.0
        
        source_credibilities = []
        for item in chain:
            if item["type"] == "source":
                credibility = item["data"].get("credibility", 1.0)
                source_credibilities.append(credibility)
        
        if not source_credibilities:
            return 0.0
        
        return sum(source_credibilities) / len(source_credibilities)
