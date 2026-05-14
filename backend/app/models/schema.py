"""
竞品知识 Schema 定义

定义标准化的竞品数据结构，用于规范数据采集、存储和分析流程
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum


class DataSource(str, Enum):
    """数据来源类型"""
    OFFICIAL_WEBSITE = "official_website"
    GITHUB = "github"
    SOCIAL_MEDIA = "social_media"
    NEWS = "news"
    FORUM = "forum"
    APP_STORE = "app_store"
    THIRD_PARTY_REPORT = "third_party_report"
    USER_REVIEW = "user_review"
    API = "api"


class Credibility(str, Enum):
    """数据可信度等级"""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class CompetitorSchema(BaseModel):
    """竞品基础信息 Schema"""
    competitor_id: str = Field(..., description="竞品唯一标识")
    name: str = Field(..., description="竞品名称")
    name_en: Optional[str] = Field(None, description="英文名称")
    website: Optional[str] = Field(None, description="官网地址")
    github: Optional[str] = Field(None, description="GitHub 地址")
    description: Optional[str] = Field(None, description="一句话描述")
    category: str = Field(..., description="产品类别")
    target_market: List[str] = Field(default_factory=list, description="目标市场")
    founded_year: Optional[int] = Field(None, description="成立年份")
    headquarters: Optional[str] = Field(None, description="总部所在地")
    employee_count: Optional[str] = Field(None, description="员工规模")
    funding_status: Optional[str] = Field(None, description="融资状态")
    total_funding: Optional[str] = Field(None, description="融资金额")
    last_updated: datetime = Field(default_factory=datetime.utcnow)


class ProductFeaturesSchema(BaseModel):
    """产品功能 Schema"""
    feature_id: str = Field(..., description="功能唯一标识")
    competitor_id: str = Field(..., description="竞品 ID")
    
    # 功能基本信息
    name: str = Field(..., description="功能名称")
    name_en: Optional[str] = Field(None, description="英文名称")
    category: str = Field(..., description="功能分类")
    description: str = Field(..., description="功能描述")
    
    # 功能详情
    is_core_feature: bool = Field(False, description="是否核心功能")
    is_unique: bool = Field(False, description="是否独特功能")
    maturity: str = Field("stable", description="成熟度: alpha/beta/stable")
    
    # 支持情况
    platforms: List[str] = Field(default_factory=list, description="支持平台")
    languages: List[str] = Field(default_factory=list, description="支持语言")
    integrations: List[str] = Field(default_factory=list, description="集成能力")
    
    # 技术细节
    tech_stack: Optional[List[str]] = Field(None, description="技术栈")
    deployment: Optional[str] = Field(None, description="部署方式: cloud/self-hosted/hybrid")
    
    # 评分
    user_rating: Optional[float] = Field(None, ge=0, le=5, description="用户评分")
    review_count: Optional[int] = Field(0, description="评论数")
    
    # 数据来源
    sources: List[Dict[str, Any]] = Field(default_factory=list, description="数据来源列表")
    credibility: Credibility = Field(Credibility.MEDIUM)
    collected_at: datetime = Field(default_factory=datetime.utcnow)


class PricingSchema(BaseModel):
    """定价策略 Schema"""
    pricing_id: str = Field(..., description="定价方案唯一标识")
    competitor_id: str = Field(..., description="竞品 ID")
    
    # 基本信息
    plan_name: str = Field(..., description="套餐名称")
    tier: str = Field(..., description="层级: free/basic/pro/enterprise")
    
    # 价格信息
    price: Optional[float] = Field(None, description="价格（数值）")
    price_unit: str = Field("month", description="计价单位: month/year/user/month")
    currency: str = Field("USD", description="货币类型")
    has_free_trial: bool = Field(False, description="是否有免费试用")
    trial_days: Optional[int] = Field(None, description="试用天数")
    
    # 功能限制
    features_included: List[str] = Field(default_factory=list, description="包含功能列表")
    features_excluded: List[str] = Field(default_factory=list, description="不包含功能列表")
    usage_limits: Dict[str, Any] = Field(default_factory=dict, description="使用限制")
    
    # 折扣信息
    has_discount: bool = Field(False, description="是否有折扣")
    discount_info: Optional[str] = Field(None, description="折扣信息")
    annual_discount: Optional[float] = Field(None, description="年付折扣比例")
    
    # 数据来源
    sources: List[Dict[str, Any]] = Field(default_factory=list)
    credibility: Credibility = Field(Credibility.HIGH)
    collected_at: datetime = Field(default_factory=datetime.utcnow)


class MarketPositioningSchema(BaseModel):
    """市场定位 Schema"""
    positioning_id: str = Field(..., description="定位唯一标识")
    competitor_id: str = Field(..., description="竞品 ID")
    
    # 市场定位
    market_segment: str = Field(..., description="市场细分")
    target_audience: List[str] = Field(default_factory=list, description="目标用户群体")
    value_proposition: str = Field(..., description="价值主张")
    tagline: Optional[str] = Field(None, description="品牌标语")
    
    # 竞争优势
    key_differentiators: List[str] = Field(default_factory=list, description="关键差异化点")
    competitive_advantages: List[str] = Field(default_factory=list, description="竞争优势")
    competitive_disadvantages: List[str] = Field(default_factory=list, description="竞争劣势")
    
    # 市场份额
    estimated_market_share: Optional[float] = Field(None, ge=0, le=100, description="预估市场份额(%)")
    growth_rate: Optional[str] = Field(None, description="增长率")
    
    # 数据来源
    sources: List[Dict[str, Any]] = Field(default_factory=list)
    credibility: Credibility = Field(Credibility.MEDIUM)
    collected_at: datetime = Field(default_factory=datetime.utcnow)


class UserReviewSchema(BaseModel):
    """用户评价 Schema"""
    review_id: str = Field(..., description="评价唯一标识")
    competitor_id: str = Field(..., description="竞品 ID")
    
    # 评论来源
    platform: str = Field(..., description="评论平台")
    platform_url: Optional[str] = Field(None, description="原文链接")
    
    # 用户信息
    reviewer_name: Optional[str] = Field(None, description="评论者名称")
    is_verified_purchase: bool = Field(False, description="是否认证购买")
    reviewer_type: str = Field("individual", description="评论者类型: individual/business")
    
    # 评论内容
    rating: float = Field(..., ge=0, le=5, description="评分")
    title: Optional[str] = Field(None, description="评论标题")
    content: str = Field(..., description="评论内容")
    pros: List[str] = Field(default_factory=list, description="优点")
    cons: List[str] = Field(default_factory=list, description="缺点")
    
    # 分析结果
    sentiment: str = Field("neutral", description="情感倾向: positive/negative/neutral")
    key_topics: List[str] = Field(default_factory=list, description="关键话题")
    
    # 元数据
    helpful_count: int = Field(0, description="点赞数")
    reply_count: int = Field(0, description="回复数")
    review_date: Optional[datetime] = Field(None, description="评论日期")
    collected_at: datetime = Field(default_factory=datetime.utcnow)


class TechnologySchema(BaseModel):
    """技术架构 Schema"""
    tech_id: str = Field(..., description="技术信息唯一标识")
    competitor_id: str = Field(..., description="竞品 ID")
    
    # 技术栈
    programming_languages: List[str] = Field(default_factory=list, description="编程语言")
    frameworks: List[str] = Field(default_factory=list, description="框架")
    databases: List[str] = Field(default_factory=list, description="数据库")
    cloud_providers: List[str] = Field(default_factory=list, description="云服务商")
    
    # 架构特点
    architecture_type: str = Field("saas", description="架构类型: saas/on-premise/hybrid")
    scalability: str = Field("medium", description="可扩展性: low/medium/high")
    microservices: bool = Field(False, description="是否微服务架构")
    ai_ml_enabled: bool = Field(False, description="是否启用AI/ML")
    
    # 安全认证
    security_certifications: List[str] = Field(default_factory=list, description="安全认证")
    compliance: List[str] = Field(default_factory=list, description="合规标准")
    
    # API
    has_api: bool = Field(False, description="是否有API")
    api_docs_quality: str = Field("basic", description="API文档质量: basic/medium/comprehensive")
    rest_api: bool = Field(False, description="是否REST API")
    graphql_api: bool = Field(False, description="是否GraphQL API")
    
    # 数据来源
    sources: List[Dict[str, Any]] = Field(default_factory=list)
    credibility: Credibility = Field(Credibility.MEDIUM)
    collected_at: datetime = Field(default_factory=datetime.utcnow)


class MarketingSchema(BaseModel):
    """营销策略 Schema"""
    marketing_id: str = Field(..., description="营销信息唯一标识")
    competitor_id: str = Field(..., description="竞品 ID")
    
    # 营销渠道
    channels: List[str] = Field(default_factory=list, description="营销渠道")
    primary_channel: Optional[str] = Field(None, description="主要渠道")
    
    # 内容营销
    blog_active: bool = Field(False, description="是否活跃博客")
    content_frequency: Optional[str] = Field(None, description="内容发布频率")
    
    # 社交媒体
    social_media: Dict[str, str] = Field(default_factory=dict, description="社交媒体账号")
    
    # SEO
    estimated_monthly_traffic: Optional[int] = Field(None, description="预估月访问量")
    domain_authority: Optional[float] = Field(None, ge=0, le=100)
    organic_keywords: Optional[int] = Field(None, description="有机关键词数")
    
    # 合作伙伴
    partnerships: List[str] = Field(default_factory=list, description="合作伙伴")
    
    # 数据来源
    sources: List[Dict[str, Any]] = Field(default_factory=list)
    credibility: Credibility = Field(Credibility.LOW)
    collected_at: datetime = Field(default_factory=datetime.utcnow)


class AnalysisDimensionSchema(BaseModel):
    """分析维度定义"""
    dimension_id: str = Field(..., description="维度唯一标识")
    name: str = Field(..., description="维度名称")
    name_en: str = Field(..., description="英文名称")
    category: str = Field(..., description="维度分类")
    description: str = Field(..., description="维度描述")
    priority: int = Field(1, description="优先级")
    is_required: bool = Field(True, description="是否必需")
    schema_definition: Dict[str, Any] = Field(default_factory=dict, description="Schema定义")


class DataCollectionConfig(BaseModel):
    """数据采集配置"""
    config_id: str = Field(..., description="配置唯一标识")
    competitor_id: str = Field(..., description="竞品 ID")
    
    # 采集来源
    data_sources: List[DataSource] = Field(default_factory=list, description="数据来源")
    priority_sources: List[DataSource] = Field(default_factory=list, description="优先采集来源")
    
    # 采集参数
    max_pages_per_source: int = Field(10, description="每个来源最大页数")
    scrape_timeout: int = Field(30, description="超时时间(秒)")
    content_max_length: int = Field(10000, description="内容最大长度")
    
    # 采集范围
    dimensions: List[str] = Field(default_factory=list, description="需要采集的维度")
    frequency: str = Field("weekly", description="采集频率: daily/weekly/monthly")
    
    # 过滤规则
    exclude_domains: List[str] = Field(default_factory=list, description="排除的域名")
    keywords_filter: List[str] = Field(default_factory=list, description="关键词过滤")
    
    # 认证信息
    github_token: Optional[str] = Field(None, description="GitHub Token")
    scrape_api_keys: Dict[str, str] = Field(default_factory=dict, description="其他API密钥")
    
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


# 预设的分析维度配置
PRESET_DIMENSIONS = [
    {
        "dimension_id": "basic_info",
        "name": "基本信息",
        "name_en": "Basic Information",
        "category": "company",
        "description": "公司基本信息、背景、规模",
        "priority": 1,
        "is_required": True,
    },
    {
        "dimension_id": "product_features",
        "name": "产品功能",
        "name_en": "Product Features",
        "category": "product",
        "description": "产品功能特性、优劣势",
        "priority": 1,
        "is_required": True,
    },
    {
        "dimension_id": "pricing",
        "name": "定价策略",
        "name_en": "Pricing Strategy",
        "category": "business",
        "description": "定价方案、套餐、折扣",
        "priority": 1,
        "is_required": True,
    },
    {
        "dimension_id": "market_positioning",
        "name": "市场定位",
        "name_en": "Market Positioning",
        "category": "market",
        "description": "目标市场、价值主张、差异化",
        "priority": 2,
        "is_required": True,
    },
    {
        "dimension_id": "user_reviews",
        "name": "用户评价",
        "name_en": "User Reviews",
        "category": "feedback",
        "description": "用户反馈、评分、评论分析",
        "priority": 2,
        "is_required": False,
    },
    {
        "dimension_id": "technology",
        "name": "技术架构",
        "name_en": "Technology Stack",
        "category": "technical",
        "description": "技术栈、架构特点、安全认证",
        "priority": 3,
        "is_required": False,
    },
    {
        "dimension_id": "marketing",
        "name": "营销策略",
        "name_en": "Marketing Strategy",
        "category": "business",
        "description": "营销渠道、内容策略、合作伙伴",
        "priority": 3,
        "is_required": False,
    },
]


def get_default_schema_definition() -> Dict[str, Any]:
    """获取默认的Schema定义"""
    return {
        "competitor": CompetitorSchema.model_json_schema(),
        "product_features": ProductFeaturesSchema.model_json_schema(),
        "pricing": PricingSchema.model_json_schema(),
        "market_positioning": MarketPositioningSchema.model_json_schema(),
        "user_reviews": UserReviewSchema.model_json_schema(),
        "technology": TechnologySchema.model_json_schema(),
        "marketing": MarketingSchema.model_json_schema(),
    }


def get_analysis_dimensions() -> List[AnalysisDimensionSchema]:
    """获取预设的分析维度列表"""
    return [AnalysisDimensionSchema(**dim) for dim in PRESET_DIMENSIONS]
