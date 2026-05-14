"""
竞品知识 Schema 定义模块

定义标准化的竞品数据结构，确保各 Agent 之间的数据一致性
"""

from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum
from dataclasses import dataclass, field


class CompetitorDimension(str, Enum):
    """竞品分析维度"""
    BASIC_INFO = "basic_info"              # 基本信息
    PRODUCT_FEATURES = "product_features"   # 产品功能
    PRICING = "pricing"                     # 定价策略
    TECHNOLOGY = "technology"               # 技术架构
    MARKET_POSITION = "market_position"     # 市场定位
    USER_FEEDBACK = "user_feedback"         # 用户反馈
    COMPANY_INFO = "company_info"           # 公司信息
    SALES_MARKETING = "sales_marketing"     # 销售与营销
    COMPETITIVE_ADVANTAGE = "competitive_advantage"  # 竞争优势


class DataConfidence(str, Enum):
    """数据可信度等级"""
    HIGH = "high"       # 高可信度（官方数据、权威报告）
    MEDIUM = "medium"   # 中等可信度（第三方分析、用户反馈）
    LOW = "low"         # 低可信度（推测、非官方信息）


@dataclass
class DataSource:
    """数据来源"""
    source_type: str                          # 来源类型
    source_url: Optional[str] = None          # 来源URL
    source_title: Optional[str] = None        # 来源标题
    accessed_at: Optional[datetime] = None    # 访问时间
    credibility: DataConfidence = DataConfidence.MEDIUM


@dataclass
class CompetitorDataPoint:
    """竞品数据点"""
    dimension: CompetitorDimension            # 分析维度
    attribute: str                            # 属性名称
    value: Any                                # 属性值
    competitor_name: str                      # 竞品名称
    source: DataSource                        # 数据来源
    collected_at: datetime = field(default_factory=datetime.utcnow)
    verified: bool = False                    # 是否已验证
    tags: List[str] = field(default_factory=list)


@dataclass
class CompetitorProfile:
    """竞品档案"""
    name: str                                 # 竞品名称
    company: Optional[str] = None             # 所属公司
    website: Optional[str] = None             # 官网
    description: Optional[str] = None         # 产品描述
    founded_year: Optional[int] = None        # 成立年份
    headquarters: Optional[str] = None        # 总部位置
    employees: Optional[str] = None           # 员工规模
    funding: Optional[str] = None             # 融资情况
    
    # 各维度数据
    features: List[Dict[str, Any]] = field(default_factory=list)
    pricing: List[Dict[str, Any]] = field(default_factory=list)
    technology: List[Dict[str, Any]] = field(default_factory=list)
    market_position: List[Dict[str, Any]] = field(default_factory=list)
    user_feedback: List[Dict[str, Any]] = field(default_factory=list)
    
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class FeatureComparison:
    """功能对比项"""
    feature_name: str                         # 功能名称
    category: str                             # 功能分类
    description: Optional[str] = None         # 功能描述
    
    # 各竞品的功能支持情况
    competitor_status: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    # 格式: {competitor_name: {supported: bool, details: str, maturity: str}}
    
    importance: str = "medium"                # 重要程度
    notes: Optional[str] = None               # 备注


@dataclass
class PricingTier:
    """定价层级"""
    tier_name: str                            # 层级名称
    price: Optional[str] = None               # 价格
    billing_cycle: Optional[str] = None       # 计费周期
    features: List[str] = field(default_factory=list)
    limitations: List[str] = field(default_factory=list)
    target_users: Optional[str] = None        # 目标用户


@dataclass
class PricingComparison:
    """定价对比"""
    competitor_name: str                      # 竞品名称
    pricing_model: Optional[str] = None       # 定价模式
    currency: str = "CNY"                     # 货币
    tiers: List[PricingTier] = field(default_factory=list)
    free_tier: bool = False                   # 是否有免费版
    free_trial: bool = False                  # 是否有试用
    enterprise_pricing: bool = False          # 是否有企业定价
    notes: Optional[str] = None               # 备注


@dataclass
class SWOTItem:
    """SWOT 分析项"""
    category: str                             # 类别: strength/weakness/opportunity/threat
    content: str                              # 内容
    confidence: float = 0.5                   # 置信度
    evidence: List[str] = field(default_factory=list)
    impact: str = "medium"                    # 影响程度


@dataclass
class SWOTAnalysis:
    """SWOT 分析"""
    competitor_name: str                      # 竞品名称
    strengths: List[SWOTItem] = field(default_factory=list)
    weaknesses: List[SWOTItem] = field(default_factory=list)
    opportunities: List[SWOTItem] = field(default_factory=list)
    threats: List[SWOTItem] = field(default_factory=list)
    summary: Optional[str] = None             # 总结


@dataclass
class MarketInsight:
    """市场洞察"""
    insight_type: str                         # 洞察类型
    title: str                                # 标题
    content: str                              # 内容
    confidence: float = 0.5                   # 置信度
    evidence: List[str] = field(default_factory=list)
    impact: str = "medium"                    # 影响程度
    urgency: str = "medium"                   # 紧迫程度
    action_items: List[str] = field(default_factory=list)


@dataclass
class CompetitiveAnalysisResult:
    """竞品分析结果"""
    task_id: str                              # 任务ID
    competitors: List[str] = field(default_factory=list)
    
    # 分析结果
    feature_comparison: List[FeatureComparison] = field(default_factory=list)
    pricing_comparison: List[PricingComparison] = field(default_factory=list)
    swot_analysis: List[SWOTAnalysis] = field(default_factory=list)
    insights: List[MarketInsight] = field(default_factory=list)
    
    # 元数据
    generated_at: datetime = field(default_factory=datetime.utcnow)
    analysis_version: str = "1.0"
    overall_confidence: float = 0.0


@dataclass
class TraceabilityLink:
    """溯源链路"""
    conclusion_id: str                        # 结论ID
    conclusion_text: str                      # 结论文本
    source_type: str                          # 来源类型
    source_id: Optional[str] = None           # 来源ID
    source_url: Optional[str] = None          # 来源URL
    agent_execution_id: Optional[str] = None  # Agent执行ID
    confidence: float = 0.0                   # 关联置信度
    created_at: datetime = field(default_factory=datetime.utcnow)


# Schema 验证规则
SCHEMA_VALIDATION_RULES = {
    CompetitorDimension.BASIC_INFO: {
        "required_fields": ["name"],
        "optional_fields": ["company", "website", "description", "founded_year"],
    },
    CompetitorDimension.PRODUCT_FEATURES: {
        "required_fields": ["feature_name"],
        "optional_fields": ["category", "description", "supported", "maturity"],
    },
    CompetitorDimension.PRICING: {
        "required_fields": ["tier_name"],
        "optional_fields": ["price", "billing_cycle", "features"],
    },
    CompetitorDimension.TECHNOLOGY: {
        "required_fields": ["tech_name"],
        "optional_fields": ["category", "description", "maturity", "advantages"],
    },
    CompetitorDimension.MARKET_POSITION: {
        "required_fields": ["position_type"],
        "optional_fields": ["target_market", "market_share", "growth_rate"],
    },
}


def validate_data_point(data_point: CompetitorDataPoint) -> tuple[bool, list[str]]:
    """
    验证数据点是否符合 Schema
    
    Returns:
        (是否有效, 错误信息列表)
    """
    errors = []
    
    # 检查必填字段
    if not data_point.competitor_name:
        errors.append("竞品名称不能为空")
    
    if not data_point.attribute:
        errors.append