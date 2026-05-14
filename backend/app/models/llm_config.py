"""
LLM 模型配置管理模块

支持多模型配置管理，包括 OpenAI、Anthropic、DeepSeek、Azure、智谱AI等主流模型
"""

from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum

from sqlalchemy import String, Text, Boolean, DateTime, Float, JSON, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.models.database import Base


class ProviderType(str, Enum):
    """LLM 提供商类型"""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    DEEPSEEK = "deepseek"
    AZURE = "azure"
    ZHIPU = "zhipu"
    MOONSHOT = "moonshot"
    QIANWEN = "qianwen"
    BAICHUAN = "baichuan"
    CUSTOM = "custom"


class ModelCapability(str, Enum):
    """模型能力"""
    CHAT = "chat"
    COMPLETION = "completion"
    EMBEDDING = "embedding"
    IMAGE = "image"
    CODE = "code"
    ANALYSIS = "analysis"
    REASONING = "reasoning"


class LLMConfig(Base):
    """
    LLM 模型配置表
    
    存储用户配置的各种 LLM 模型信息
    """
    __tablename__ = "llm_configs"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # 基本信息
    name: Mapped[str] = mapped_column(String(100), nullable=False, comment="配置名称")
    provider: Mapped[str] = mapped_column(String(50), nullable=False, comment="提供商类型")
    model: Mapped[str] = mapped_column(String(100), nullable=False, comment="模型名称")
    
    # API 配置（加密存储）
    api_key: Mapped[str] = mapped_column(Text, nullable=False, comment="API Key")
    base_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="自定义 Base URL")
    
    # 模型参数
    temperature: Mapped[float] = mapped_column(Float, nullable=False, default=0.7, comment="温度参数")
    max_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=2000, comment="最大 Token 数")
    top_p: Mapped[float] = mapped_column(Float, nullable=False, default=1.0, comment="Top P")
    
    # 功能配置
    capabilities: Mapped[list] = mapped_column(JSON, nullable=False, default=list, comment="模型能力列表")
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, comment="是否为默认模型")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, comment="是否启用")
    
    # 元数据
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="配置描述")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self, mask_api_key: bool = True) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "name": self.name,
            "provider": self.provider,
            "model": self.model,
            "api_key": self._mask_key(self.api_key) if mask_api_key else self.api_key,
            "base_url": self.base_url,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "top_p": self.top_p,
            "capabilities": self.capabilities,
            "is_default": self.is_default,
            "is_active": self.is_active,
            "description": self.description,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
    
    @staticmethod
    def _mask_key(key: str) -> str:
        """掩码显示 API Key"""
        if len(key) <= 8:
            return "****"
        return key[:4] + "****" + key[-4:]


# 预设模型配置
PRESET_MODELS = [
    {
        "provider": ProviderType.OPENAI,
        "models": [
            {"model": "gpt-4o", "capabilities": ["chat", "analysis", "reasoning", "image"]},
            {"model": "gpt-4o-mini", "capabilities": ["chat", "analysis", "reasoning"]},
            {"model": "gpt-4-turbo", "capabilities": ["chat", "analysis", "reasoning", "image"]},
            {"model": "gpt-3.5-turbo", "capabilities": ["chat", "completion"]},
            {"model": "text-embedding-3-large", "capabilities": ["embedding"]},
        ],
        "base_url": "https://api.openai.com/v1",
    },
    {
        "provider": ProviderType.ANTHROPIC,
        "models": [
            {"model": "claude-3-5-sonnet-20241022", "capabilities": ["chat", "analysis", "reasoning", "image"]},
            {"model": "claude-3-opus-20240229", "capabilities": ["chat", "analysis", "reasoning", "image"]},
            {"model": "claude-3-haiku-20240307", "capabilities": ["chat", "completion"]},
        ],
        "base_url": "https://api.anthropic.com",
    },
    {
        "provider": ProviderType.DEEPSEEK,
        "models": [
            {"model": "deepseek-chat", "capabilities": ["chat", "analysis", "reasoning"]},
            {"model": "deepseek-reasoner", "capabilities": ["chat", "analysis", "reasoning"]},
            {"model": "deepseek-coder", "capabilities": ["chat", "code", "analysis"]},
        ],
        "base_url": "https://api.deepseek.com",
    },
    {
        "provider": ProviderType.AZURE,
        "models": [
            {"model": "gpt-4o", "capabilities": ["chat", "analysis", "reasoning", "image"]},
            {"model": "gpt-4", "capabilities": ["chat", "analysis", "reasoning"]},
            {"model": "gpt-35-turbo", "capabilities": ["chat", "completion"]},
            {"model": "text-embedding-ada-002", "capabilities": ["embedding"]},
        ],
        "base_url": "https://{your-resource}.openai.azure.com",
    },
    {
        "provider": ProviderType.ZHIPU,
        "models": [
            {"model": "glm-4", "capabilities": ["chat", "analysis", "reasoning"]},
            {"model": "glm-4-plus", "capabilities": ["chat", "analysis", "reasoning", "image"]},
            {"model": "glm-4-flash", "capabilities": ["chat", "completion"]},
            {"model": "embedding-2", "capabilities": ["embedding"]},
        ],
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
    },
    {
        "provider": ProviderType.MOONSHOT,
        "models": [
            {"model": "moonshot-v1-8k", "capabilities": ["chat", "completion"]},
            {"model": "moonshot-v1-32k", "capabilities": ["chat", "analysis"]},
            {"model": "moonshot-v1-128k", "capabilities": ["chat", "analysis", "reasoning"]},
        ],
        "base_url": "https://api.moonshot.cn/v1",
    },
    {
        "provider": ProviderType.QIANWEN,
        "models": [
            {"model": "qwen-max", "capabilities": ["chat", "analysis", "reasoning"]},
            {"model": "qwen-plus", "capabilities": ["chat", "analysis"]},
            {"model": "qwen-turbo", "capabilities": ["chat", "completion"]},
        ],
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
    },
    {
        "provider": ProviderType.BAICHUAN,
        "models": [
            {"model": "Baichuan4", "capabilities": ["chat", "analysis", "reasoning"]},
            {"model": "Baichuan3-Turbo", "capabilities": ["chat", "analysis"]},
            {"model": "Baichuan2-Turbo", "capabilities": ["chat", "completion"]},
        ],
        "base_url": "https://api.baichuan-ai.com/v1",
    },
]


def get_preset_providers() -> List[Dict[str, Any]]:
    """获取预设的提供商列表"""
    return [
        {
            "provider": p["provider"],
            "models": [m["model"] for m in p["models"]],
            "base_url": p["base_url"],
            "capabilities": list(set(
                cap for m in p["models"] for cap in m["capabilities"]
            )),
        }
        for p in PRESET_MODELS
    ]


def get_preset_models_by_provider(provider: str) -> List[Dict[str, Any]]:
    """获取指定提供商的预设模型"""
    for p in PRESET_MODELS:
        if p["provider"] == provider:
            return p["models"]
    return []
