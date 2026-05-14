"""
报告管理 API
"""

from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel

from app.services.repositories import ReportRepository
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


class ReportResponse(BaseModel):
    """报告响应"""
    id: str
    task_id: str
    report_title: str
    report_summary: Optional[str] = None
    quality_score: Optional[int] = None
    version: int
    is_final: bool
    created_at: str


class ReportDetailResponse(ReportResponse):
    """报告详情响应"""
    report_content: Optional[str] = None


class ReportListResponse(BaseModel):
    """报告列表响应"""
    total: int
    items: List[ReportResponse]


@router.get("/task/{task_id}", response_model=ReportListResponse)
async def get_task_reports(
    task_id: str,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100)
):
    """获取任务的报告列表"""
    report_repo = ReportRepository()
    
    reports = await report_repo.get_by_task_id(task_id)
    
    items = []
    for report in reports:
        items.append(ReportResponse(
            id=str(report.id),
            task_id=str(report.task_id),
            report_title=report.report_title,
            report_summary=report.report_summary,
            quality_score=report.quality_score,
            version=report.version,
            is_final=report.is_final,
            created_at=report.created_at.isoformat() if report.created_at else None,
        ))
    
    return ReportListResponse(total=len(items), items=items)


@router.get("/{report_id}", response_model=ReportDetailResponse)
async def get_report(report_id: str):
    """获取报告详情"""
    report_repo = ReportRepository()
    report = await report_repo.get_by_id(report_id)
    
    if not report:
        raise HTTPException(status_code=404, detail="报告不存在")
    
    return ReportDetailResponse(
        id=str(report.id),
        task_id=str(report.task_id),
        report_title=report.report_title,
        report_summary=report.report_summary,
        report_content=report.report_content,
        quality_score=report.quality_score,
        version=report.version,
        is_final=report.is_final,
        created_at=report.created_at.isoformat() if report.created_at else None,
    )


@router.get("/{report_id}/export")
async def export_report(report_id: str, format: str = "markdown"):
    """导出报告
    
    format: markdown, pdf, html
    """
    report_repo = ReportRepository()
    report = await report_repo.get_by_id(report_id)
    
    if not report:
        raise HTTPException(status_code=404, detail="报告不存在")
    
    content = report.report_content or ""
    
    if format == "markdown":
        return Response(
            content=content,
            media_type="text/markdown",
            headers={"Content-Disposition": f"attachment; filename=report_{report_id}.md"}
        )
    
    elif format == "html":
        # 简单的 Markdown 转 HTML
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>{report.report_title}</title>
            <style>
                body {{ font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }}
                h1 {{ color: #333; }}
                h2 {{ color: #666; border-bottom: 1px solid #ddd; padding-bottom: 5px; }}
                table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                th {{ background-color: #f5f5f5; }}
            </style>
        </head>
        <body>
            <h1>{report.report_title}</h1>
            <pre>{content}</pre>
        </body>
        </html>
        """
        return Response(
            content=html_content,
            media_type="text/html",
            headers={"Content-Disposition": f"attachment; filename=report_{report_id}.html"}
        )
    
    elif format == "pdf":
        # TODO: 实现 PDF 导出
        raise HTTPException(status_code=501, detail="PDF 导出功能尚未实现")
    
    else:
        raise HTTPException(status_code=400, detail="不支持的导出格式")
