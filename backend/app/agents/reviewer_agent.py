"""
AI 驱动竞品分析 Agent 协作系统 - 质检 Agent

负责对撰写 Agent 生成的报告进行质量检查
"""

import re
from datetime import datetime
from typing import Dict, List, Any, Optional
from difflib import SequenceMatcher
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import (
    AgentType,
    AgentStatus,
    ReviewRecord,
    GeneratedReport,
)
from app.models.schemas import (
    AgentExecutionCreate,
    AgentExecutionUpdate,
)
from app.services.repositories import (
    AgentExecutionRepository,
    ReviewRecordRepository,
    ReportRepository,
    CollectedDataRepository,
    AnalysisResultRepository,
)
from app.config import settings
from app.agents.base_agent import BaseAgent


class ReviewerAgent(BaseAgent):
    """
    质检 Agent
    
    核心功能:
    - 读取撰写 Agent 生成的报告
    - 进行准确性检查（核实数据是否与原始数据一致）
    - 进行完整性检查（是否覆盖所有分析维度）
    - 进行一致性检查（逻辑是否自洽）
    - 进行可读性检查（语言是否清晰）
    - 进行可追溯性检查（每个结论是否有数据来源）
    - 生成质量评分（0-100分）
    - 生成修改建议
    - 判断是否通过质检
    - 将质检记录存入数据库
    """
    
    def __init__(self, session: AsyncSession, task_id: int):
        super().__init__(
            session=session,
            agent_type=AgentType.QUALITY_REVIEWER,
            agent_name="ReviewerAgent",
            task_id=task_id
        )
        self.review_repository = ReviewRecordRepository(session)
        self.report_repository = ReportRepository(session)
        self.collected_data_repository = CollectedDataRepository(session)
        self.analysis_result_repository = AnalysisResultRepository(session)
        
        self.quality_threshold = 70.0
        
    async def execute(self, review_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行质检
        
        Args:
            review_data: 质检数据，包含:
                - report_id: 报告ID
                - report_content: 报告内容
                - collected_data: 原始采集数据
                - analysis_results: 分析结果
                - expected_dimensions: 预期分析维度
        
        Returns:
            质检结果
        """
        self.logger.info("开始执行质检 Agent")
        
        execution = await self._create_execution({
            "input_data": review_data
        })
        
        try:
            await self._update_execution(execution.id, {
                "status": AgentStatus.RUNNING,
                "started_at": datetime.utcnow()
            })
            
            self._add_log(execution.id, "开始加载报告数据")
            
            report_id = review_data.get("report_id")
            report_content = review_data.get("report_content", "")
            collected_data = review_data.get("collected_data", [])
            analysis_results = review_data.get("analysis_results", [])
            expected_dimensions = review_data.get("expected_dimensions", [])
            
            if not report_content and report_id:
                report = await self.report_repository.get_by_id(report_id)
                if report:
                    report_content = report.report_content
            
            self._add_log(execution.id, f"已加载报告，长度: {len(report_content)} 字符")
            
            accuracy_check = self._check_accuracy(report_content, collected_data)
            self._add_log(execution.id, f"准确性检查完成，得分: {accuracy_check['score']:.1f}")
            
            completeness_check = self._check_completeness(
                report_content, expected_dimensions, collected_data
            )
            self._add_log(execution.id, f"完整性检查完成，得分: {completeness_check['score']:.1f}")
            
            consistency_check = self._check_consistency(report_content)
            self._add_log(execution.id, f"一致性检查完成，得分: {consistency_check['score']:.1f}")
            
            readability_check = self._check_readability(report_content)
            self._add_log(execution.id, f"可读性检查完成，得分: {readability_check['score']:.1f}")
            
            traceability_check = self._check_traceability(
                report_content, collected_data, analysis_results
            )
            self._add_log(execution.id, f"可追溯性检查完成，得分: {traceability_check['score']:.1f}")
            
            overall_score = self._calculate_overall_score([
                accuracy_check,
                completeness_check,
                consistency_check,
                readability_check,
                traceability_check,
            ])
            
            dimension_scores = {
                "accuracy": accuracy_check['score'],
                "completeness": completeness_check['score'],
                "consistency": consistency_check['score'],
                "readability": readability_check['score'],
                "traceability": traceability_check['score'],
            }
            
            all_issues = (
                accuracy_check.get('issues', []) +
                completeness_check.get('issues', []) +
                consistency_check.get('issues', []) +
                readability_check.get('issues', []) +
                traceability_check.get('issues', [])
            )
            
            passed = overall_score >= self.quality_threshold
            
            suggestions = self._generate_suggestions(all_issues, dimension_scores)
            
            feedback = self._generate_feedback(
                overall_score, passed, dimension_scores, all_issues
            )
            
            review_record = await self.review_repository.create({
                "task_id": self.task_id,
                "execution_id": execution.id,
                "report_id": report_id,
                "overall_score": overall_score,
                "dimension_scores": dimension_scores,
                "issues": all_issues,
                "passed": passed,
                "feedback": feedback,
            })
            
            self._add_log(execution.id, f"质检完成，总体得分: {overall_score:.1f}，{'通过' if passed else '未通过'}")
            
            execution_time = (datetime.utcnow() - execution.started_at).total_seconds() * 1000
            
            await self._update_execution(execution.id, {
                "status": AgentStatus.COMPLETED,
                "output_data": {
                    "review_id": review_record.id,
                    "overall_score": overall_score,
                    "passed": passed,
                    "dimension_scores": dimension_scores,
                    "issue_count": len(all_issues),
                },
                "completed_at": datetime.utcnow(),
                "execution_time_ms": int(execution_time),
            })
            
            self.logger.info(f"质检 Agent 执行完成，得分: {overall_score:.1f}")
            
            return {
                "success": True,
                "review_id": review_record.id,
                "overall_score": overall_score,
                "passed": passed,
                "dimension_scores": dimension_scores,
                "issues": all_issues,
                "suggestions": suggestions,
                "feedback": feedback,
            }
            
        except Exception as e:
            self.logger.error(f"质检 Agent 执行失败: {str(e)}")
            
            await self._update_execution(execution.id, {
                "status": AgentStatus.FAILED,
                "completed_at": datetime.utcnow(),
            })
            
            return {
                "success": False,
                "error": str(e),
            }
    
    def _check_accuracy(
        self,
        report_content: str,
        collected_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        准确性检查
        
        核实报告中的数据是否与原始采集数据一致
        
        Args:
            report_content: 报告内容
            collected_data: 原始采集数据
        
        Returns:
            检查结果
        """
        issues = []
        verified_count = 0
        unverified_count = 0
        
        data_values = []
        for data in collected_data:
            value = data.get("data_value", {})
            if isinstance(value, dict):
                for k, v in value.items():
                    data_values.append(str(v))
            else:
                data_values.append(str(value))
        
        number_pattern = r'\b(\d+(?:\.\d+)?(?:\s*%|\s*元|\s*万|\s*亿)?)\b'
        numbers_in_report = re.findall(number_pattern, report_content)
        
        for num in numbers_in_report[:20]:
            num_clean = re.sub(r'[^\d.]', '', num)
            if num_clean:
                found_match = False
                for data_val in data_values:
                    if num_clean in data_val:
                        similarity = SequenceMatcher(None, num_clean, data_val).ratio()
                        if similarity > 0.8:
                            found_match = True
                            break
                
                if found_match:
                    verified_count += 1
                else:
                    unverified_count += 1
        
        if not collected_data:
            issues.append({
                "type": "warning",
                "message": "缺少原始数据，无法进行准确性验证",
                "severity": "medium",
            })
        
        if unverified_count > 5:
            issues.append({
                "type": "accuracy",
                "message": f"发现 {unverified_count} 个数据点无法与原始数据匹配",
                "severity": "high",
                "suggestion": "请核实报告中的数据是否与采集数据一致",
            })
        
        total_checks = verified_count + unverified_count
        if total_checks > 0:
            accuracy_rate = verified_count / total_checks
            score = min(100, accuracy_rate * 100)
        else:
            score = 50.0
        
        return {
            "dimension": "accuracy",
            "score": score,
            "verified_count": verified_count,
            "unverified_count": unverified_count,
            "issues": issues,
        }
    
    def _check_completeness(
        self,
        report_content: str,
        expected_dimensions: List[str],
        collected_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        完整性检查
        
        检查报告是否覆盖所有预期的分析维度
        
        Args:
            report_content: 报告内容
            expected_dimensions: 预期分析维度
            collected_data: 采集数据
        
        Returns:
            检查结果
        """
        issues = []
        
        required_sections = [
            "执行摘要",
            "市场概览",
            "竞品介绍",
            "功能对比",
            "定价分析",
            "SWOT",
            "结论",
        ]
        
        missing_sections = []
        for section in required_sections:
            if section not in report_content:
                missing_sections.append(section)
        
        if missing_sections:
            issues.append({
                "type": "completeness",
                "message": f"报告缺少以下章节: {', '.join(missing_sections)}",
                "severity": "high",
                "suggestion": f"请补充 {missing_sections[0]} 章节",
            })
        
        covered_dimensions = set()
        for data in collected_data:
            dimension = data.get("data_dimension", "")
            if dimension and dimension in report_content:
                covered_dimensions.add(dimension)
        
        if expected_dimensions:
            uncovered = set(expected_dimensions) - covered_dimensions
            if uncovered:
                issues.append({
                    "type": "completeness",
                    "message": f"以下分析维度未在报告中体现: {', '.join(uncovered)}",
                    "severity": "medium",
                    "suggestion": "请确保所有预期的分析维度都有相应内容",
                })
        
        content_length = len(report_content)
        if content_length < 1000:
            issues.append({
                "type": "completeness",
                "message": f"报告内容较短 ({content_length} 字符)，可能不够详细",
                "severity": "low",
                "suggestion": "建议增加更多分析内容和数据支撑",
            })
        
        section_count = len([s for s in required_sections if s in report_content])
        section_coverage = section_count / len(required_sections)
        
        score = min(100, section_coverage * 100)
        
        if issues:
            score = max(0, score - len(issues) * 10)
        
        return {
            "dimension": "completeness",
            "score": score,
            "section_coverage": section_coverage,
            "missing_sections": missing_sections,
            "issues": issues,
        }
    
    def _check_consistency(self, report_content: str) -> Dict[str, Any]:
        """
        一致性检查
        
        检查报告中的逻辑是否自洽
        
        Args:
            report_content: 报告内容
        
        Returns:
            检查结果
        """
        issues = []
        
        contradictions = [
            (r"优势.*劣势", r"劣势.*优势"),
            (r"增长.*下降", r"下降.*增长"),
            (r"领先.*落后", r"落后.*领先"),
        ]
        
        for pattern1, pattern2 in contradictions:
            match1 = re.search(pattern1, report_content)
            match2 = re.search(pattern2, report_content)
            if match1 and match2:
                issues.append({
                    "type": "consistency",
                    "message": "报告可能存在逻辑矛盾",
                    "severity": "medium",
                    "suggestion": "请检查报告中的逻辑一致性",
                })
                break
        
        sections = re.findall(r'##\s+(.+?)\n', report_content)
        
        for i, section in enumerate(sections):
            section_start = report_content.find(f"## {section}")
            if i < len(sections) - 1:
                section_end = report_content.find(f"## {sections[i+1]}")
            else:
                section_end = len(report_content)
            
            section_content = report_content[section_start:section_end]
            
            if len(section_content) < 50:
                issues.append({
                    "type": "consistency",
                    "message": f"章节 '{section}' 内容过短，可能不完整",
                    "severity": "low",
                    "suggestion": f"请补充 '{section}' 章节的内容",
                })
        
        score = 100.0
        for issue in issues:
            if issue["severity"] == "high":
                score -= 20
            elif issue["severity"] == "medium":
                score -= 10
            else:
                score -= 5
        
        score = max(0, score)
        
        return {
            "dimension": "consistency",
            "score": score,
            "issues": issues,
        }
    
    def _check_readability(self, report_content: str) -> Dict[str, Any]:
        """
        可读性检查
        
        检查报告的语言是否清晰、专业
        
        Args:
            report_content: 报告内容
        
        Returns:
            检查结果
        """
        issues = []
        
        avg_sentence_length = self._calculate_avg_sentence_length(report_content)
        if avg_sentence_length > 30:
            issues.append({
                "type": "readability",
                "message": f"平均句长较长 ({avg_sentence_length:.1f} 字)，可能影响可读性",
                "severity": "low",
                "suggestion": "建议适当拆分长句，提高可读性",
            })
        
        informal_words = ["我觉得", "我认为", "可能", "大概", "差不多"]
        found_informal = []
        for word in informal_words:
            if word in report_content:
                found_informal.append(word)
        
        if found_informal:
            issues.append({
                "type": "readability",
                "message": f"发现非专业表达: {', '.join(found_informal)}",
                "severity": "low",
                "suggestion": "建议使用更专业的表达方式",
            })
        
        markdown_elements = {
            "headers": len(re.findall(r'^#{1,6}\s+', report_content, re.MULTILINE)),
            "tables": len(re.findall(r'\|.*\|.*\|', report_content)),
            "lists": len(re.findall(r'^\s*[-*+]\s+', report_content, re.MULTILINE)),
        }
        
        if markdown_elements["headers"] < 3:
            issues.append({
                "type": "readability",
                "message": "报告结构不够清晰，建议增加更多标题层级",
                "severity": "medium",
                "suggestion": "使用 Markdown 标题层级组织报告结构",
            })
        
        score = 100.0
        for issue in issues:
            if issue["severity"] == "high":
                score -= 20
            elif issue["severity"] == "medium":
                score -= 10
            else:
                score -= 5
        
        score = max(0, score)
        
        return {
            "dimension": "readability",
            "score": score,
            "avg_sentence_length": avg_sentence_length,
            "markdown_elements": markdown_elements,
            "issues": issues,
        }
    
    def _check_traceability(
        self,
        report_content: str,
        collected_data: List[Dict[str, Any]],
        analysis_results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        可追溯性检查
        
        检查每个结论是否有数据来源
        
        Args:
            report_content: 报告内容
            collected_data: 采集数据
            analysis_results: 分析结果
        
        Returns:
            检查结果
        """
        issues = []
        
        conclusion_patterns = [
            r'[表明|显示|说明|证明|得出|总结].*?[结论|结果|发现]',
            r'[^。]*?(?:优势|劣势|机会|威胁)[^。]*?',
            r'[^。]*?(?:领先|落后|优势|劣势)[^。]*?',
        ]
        
        conclusions = []
        for pattern in conclusion_patterns:
            matches = re.findall(pattern, report_content)
            conclusions.extend(matches)
        
        conclusions = list(set(conclusions))
        
        source_indicators = [
            "数据来源", "根据", "基于", "来自", "采集于",
            "调查显示", "数据表明", "分析显示",
        ]
        
        conclusions_with_source = 0
        conclusions_without_source = 0
        
        for conclusion in conclusions[:20]:
            has_source = any(indicator in conclusion for indicator in source_indicators)
            if has_source:
                conclusions_with_source += 1
            else:
                conclusions_without_source += 1
        
        if conclusions_without_source > conclusions_with_source:
            issues.append({
                "type": "traceability",
                "message": f"发现 {conclusions_without_source} 个结论缺少数据来源标注",
                "severity": "high",
                "suggestion": "请为每个结论添加数据来源引用",
            })
        
        if not collected_data and not analysis_results:
            issues.append({
                "type": "traceability",
                "message": "缺少原始数据和分析结果，无法验证结论来源",
                "severity": "medium",
                "suggestion": "请确保报告基于实际采集和分析的数据",
            })
        
        total_conclusions = conclusions_with_source + conclusions_without_source
        if total_conclusions > 0:
            traceability_rate = conclusions_with_source / total_conclusions
            score = min(100, traceability_rate * 100)
        else:
            score = 50.0
        
        return {
            "dimension": "traceability",
            "score": score,
            "conclusions_with_source": conclusions_with_source,
            "conclusions_without_source": conclusions_without_source,
            "total_conclusions": total_conclusions,
            "issues": issues,
        }
    
    def _calculate_overall_score(self, check_results: List[Dict[str, Any]]) -> float:
        """
        计算总体质量评分
        
        Args:
            check_results: 各维度检查结果
        
        Returns:
            总体评分 (0-100)
        """
        if not check_results:
            return 0.0
        
        weights = {
            "accuracy": 0.30,
            "completeness": 0.25,
            "consistency": 0.20,
            "readability": 0.15,
            "traceability": 0.10,
        }
        
        total_score = 0.0
        total_weight = 0.0
        
        for result in check_results:
            dimension = result.get("dimension", "")
            score = result.get("score", 0.0)
            weight = weights.get(dimension, 0.2)
            
            total_score += score * weight
            total_weight += weight
        
        if total_weight > 0:
            overall_score = total_score / total_weight
        else:
            overall_score = 0.0
        
        return round(overall_score, 1)
    
    def _generate_suggestions(
        self,
        issues: List[Dict[str, Any]],
        dimension_scores: Dict[str, float]
    ) -> List[str]:
        """
        生成修改建议
        
        Args:
            issues: 问题列表
            dimension_scores: 各维度评分
        
        Returns:
            修改建议列表
        """
        suggestions = []
        
        low_score_dimensions = [
            dim for dim, score in dimension_scores.items()
            if score < 70
        ]
        
        if "accuracy" in low_score_dimensions:
            suggestions.append("核实报告中的所有数据，确保与原始采集数据一致")
        
        if "completeness" in low_score_dimensions:
            suggestions.append("补充缺失的章节内容，确保覆盖所有分析维度")
        
        if "consistency" in low_score_dimensions:
            suggestions.append("检查报告中的逻辑一致性，避免矛盾表述")
        
        if "readability" in low_score_dimensions:
            suggestions.append("优化语言表达，使用更专业的术语，适当拆分长句")
        
        if "traceability" in low_score_dimensions:
            suggestions.append("为每个结论添加数据来源标注，增强可追溯性")
        
        for issue in issues[:5]:
            suggestion = issue.get("suggestion", "")
            if suggestion and suggestion not in suggestions:
                suggestions.append(suggestion)
        
        return suggestions
    
    def _generate_feedback(
        self,
        overall_score: float,
        passed: bool,
        dimension_scores: Dict[str, float],
        issues: List[Dict[str, Any]]
    ) -> str:
        """
        生成质检反馈
        
        Args:
            overall_score: 总体评分
            passed: 是否通过
            dimension_scores: 各维度评分
            issues: 问题列表
        
        Returns:
            反馈文本
        """
        feedback_lines = []
        
        if passed:
            feedback_lines.append(f"✅ 报告质检通过，总体评分: {overall_score:.1f}/100")
        else:
            feedback_lines.append(f"❌ 报告质检未通过，总体评分: {overall_score:.1f}/100")
            feedback_lines.append(f"需要达到 {self.quality_threshold} 分才能通过质检")
        
        feedback_lines.append("\n**各维度评分:**")
        for dimension, score in dimension_scores.items():
            status = "✅" if score >= 70 else "⚠️" if score >= 50 else "❌"
            feedback_lines.append(f"- {status} {dimension}: {score:.1f}/100")
        
        if issues:
            feedback_lines.append("\n**发现的问题:**")
            for issue in issues[:10]:
                severity = issue.get("severity", "low")
                icon = "🔴" if severity == "high" else "🟡" if severity == "medium" else "🟢"
                feedback_lines.append(f"{icon} [{severity.upper()}] {issue.get('message', '')}")
        
        return "\n".join(feedback_lines)
    
    def _calculate_avg_sentence_length(self, text: str) -> float:
        """
        计算平均句长
        
        Args:
            text: 文本内容
        
        Returns:
            平均句长
        """
        sentences = re.split(r'[。！？.!?]', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if not sentences:
            return 0.0
        
        total_length = sum(len(s) for s in sentences)
        return total_length / len(sentences)
