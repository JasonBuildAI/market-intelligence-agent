"""
溯源 API
"""

from typing import List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.repositories import TraceabilityRepository
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


class TraceabilitySourceResponse(BaseModel):
    """溯源来源响应"""
    source_type: str
    source_id: Optional[str] = None
    source_url: Optional[str] = None
    agent_execution_id: Optional[str] = None


class TraceabilityConclusionResponse(BaseModel):
    """溯源结论响应"""
    conclusion_id: str
    conclusion_text: Optional[str] = None
    sources: List[TraceabilitySourceResponse]


class TraceabilityChainItem(BaseModel):
    """溯源链项目"""
    step: int
    agent_type: str
    output_summary: str
    timestamp: str


class TraceabilityChainResponse(BaseModel):
    """溯源链响应"""
    conclusion_id: str
    trace_chain: List[TraceabilityChainItem]


@router.get("/report/{report_id}")
async def get_report_traceability(report_id: str):
    """获取报告的溯源信息"""
    trace_repo = TraceabilityRepository()
    
    # 获取报告的所有溯源链路
    links = await trace_repo.get_by_report_id(report_id)
    
    # 按结论分组
    conclusions = {}
    for link in links:
        conclusion_id = link.conclusion_id
        if conclusion_id not in conclusions:
            conclusions[conclusion_id] = {
                "conclusion_id": conclusion_id,
                "conclusion_text": link.conclusion_text,
                "sources": []
            }
        
        conclusions[conclusion_id]["sources"].append({
            "source_type": link.source_type,
            "source_id": str(link.source_id) if link.source_id else None,
            "source_url": link.source_url,
            "agent_execution_id": str(link.agent_execution_id) if link.agent_execution_id else None,
        })
    
    return {
        "report_id": report_id,
        "conclusions": list(conclusions.values()),
    }


@router.get("/{conclusion_id}", response_model=TraceabilityChainResponse)
async def get_traceability_chain(conclusion_id: str):
    """获取完整溯源链路"""
    trace_repo = TraceabilityRepository()
    
    chain = await trace_repo.get_full_chain(conclusion_id)
    
    if not chain:
        raise HTTPException(status_code=404, detail="溯源链路不存在")
    
    trace_chain = []
    for i, item in enumerate(chain):
        trace_chain.append(TraceabilityChainItem(
            step=i + 1,
            agent_type=item.get("agent_type", "unknown"),
            output_summary=item.get("output_summary", "")[:100] + "...",
            timestamp=item.get("timestamp", ""),
        ))
    
    return TraceabilityChainResponse(
        conclusion_id=conclusion_id,
        trace_chain=trace_chain,
    )
