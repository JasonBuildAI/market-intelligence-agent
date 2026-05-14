"""
LLM 模型配置管理 API

提供模型配置的增删改查、预设模型获取、配置测试等功能
"""

from typing import List, Optional

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field

from app.models.llm_config import (
    LLMConfig, ProviderType, get_preset_providers, get_preset_models_by_provider
)
from app.services.llm_service import create_llm_service
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


# ========== 请求/响应模型 ==========

class LLMConfigCreateRequest(BaseModel):
    """创建 LLM 配置请求"""
    name: str = Field(..., min_length=1, max_length=100)
    provider: str = Field(..., description="提供商类型")
    model: str = Field(..., min_length=1, max_length=100)
    api_key: str = Field(..., min_length=1)
    base_url: Optional[str] = None
    temperature: float = Field(default=0.7, ge=0, le=2)
    max_tokens: int = Field(default=2000, ge=1, le=32000)
    top_p: float = Field(default=1.0, ge=0, le=1)
    capabilities: List[str] = Field(default_factory=list)
    is_default: bool = False
    description: Optional[str] = None


class LLMConfigUpdateRequest(BaseModel):
    """更新 LLM 配置请求"""
    name: Optional[str] = None
    model: Optional[str] = None
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    top_p: Optional[float] = None
    capabilities: Optional[List[str]] = None
    is_default: Optional[bool] = None
    is_active: Optional[bool] = None
    description: Optional[str] = None


class LLMConfigResponse(BaseModel):
    """LLM 配置响应"""
    id: int
    name: str
    provider: str
    model: str
    api_key: str
    base_url: Optional[str]
    temperature: float
    max_tokens: int
    top_p: float
    capabilities: List[str]
    is_default: bool
    is_active: bool
    description: Optional[str]
    created_at: str
    updated_at: str


class TestConfigRequest(BaseModel):
    """测试配置请求"""
    provider: str
    model: str
    api_key: str
    base_url: Optional[str] = None


class TestConfigResponse(BaseModel):
    """测试配置响应"""
    success: bool
    message: str
    latency_ms: Optional[int] = None
    model_info: Optional[dict] = None


class ProviderInfoResponse(BaseModel):
    """提供商信息响应"""
    provider: str
    models: List[str]
    base_url: str
    capabilities: List[str]


# ========== API 路由 ==========

@router.get("/providers", response_model=List[ProviderInfoResponse])
async def get_providers():
    """获取所有预设的 LLM 提供商信息"""
    return get_preset_providers()


@router.get("/providers/{provider}/models")
async def get_provider_models(provider: str):
    """获取指定提供商的预设模型列表"""
    models = get_preset_models_by_provider(provider)
    if not models:
        raise HTTPException(status_code=404, detail="提供商不存在")
    return {
        "provider": provider,
        "models": models,
    }


@router.get("", response_model=List[LLMConfigResponse])
async def get_llm_configs(
    provider: Optional[str] = None,
    is_active: Optional[bool] = None,
):
    """获取 LLM 配置列表"""
    # 使用内存存储（实际应使用数据库）
    configs = _get_all_configs()
    
    if provider:
        configs = [c for c in configs if c["provider"] == provider]
    if is_active is not None:
        configs = [c for c in configs if c["is_active"] == is_active]
    
    return configs


@router.post("", response_model=LLMConfigResponse)
async def create_llm_config(request: LLMConfigCreateRequest):
    """创建 LLM 配置"""
    logger.info("创建 LLM 配置", name=request.name, provider=request.provider)
    
    # 验证提供商
    if request.provider not in [p.value for p in ProviderType]:
        raise HTTPException(status_code=400, detail=f"不支持的提供商: {request.provider}")
    
    # 如果设置为默认，取消其他默认配置
    if request.is_default:
        _clear_default_configs()
    
    config = _save_config({
        "name": request.name,
        "provider": request.provider,
        "model": request.model,
        "api_key": request.api_key,
        "base_url": request.base_url,
        "temperature": request.temperature,
        "max_tokens": request.max_tokens,
        "top_p": request.top_p,
        "capabilities": request.capabilities,
        "is_default": request.is_default,
        "is_active": True,
        "description": request.description,
    })
    
    return config


@router.get("/{config_id}", response_model=LLMConfigResponse)
async def get_llm_config(config_id: int):
    """获取单个 LLM 配置"""
    config = _get_config_by_id(config_id)
    if not config:
        raise HTTPException(status_code=404, detail="配置不存在")
    return config


@router.put("/{config_id}", response_model=LLMConfigResponse)
async def update_llm_config(config_id: int, request: LLMConfigUpdateRequest):
    """更新 LLM 配置"""
    config = _get_config_by_id(config_id)
    if not config:
        raise HTTPException(status_code=404, detail="配置不存在")
    
    # 如果设置为默认，取消其他默认配置
    if request.is_default:
        _clear_default_configs()
    
    update_data = request.dict(exclude_unset=True)
    updated_config = _update_config(config_id, update_data)
    
    return updated_config


@router.delete("/{config_id}")
async def delete_llm_config(config_id: int):
    """删除 LLM 配置"""
    config = _get_config_by_id(config_id)
    if not config:
        raise HTTPException(status_code=404, detail="配置不存在")
    
    _delete_config(config_id)
    return {"message": "配置已删除"}


@router.post("/{config_id}/set-default")
async def set_default_config(config_id: int):
    """设置默认配置"""
    config = _get_config_by_id(config_id)
    if not config:
        raise HTTPException(status_code=404, detail="配置不存在")
    
    _clear_default_configs()
    updated = _update_config(config_id, {"is_default": True})
    return updated


@router.post("/test", response_model=TestConfigResponse)
async def test_llm_config(request: TestConfigRequest):
    """测试 LLM 配置是否可用"""
    import time
    
    logger.info("测试 LLM 配置", provider=request.provider, model=request.model)
    
    try:
        start_time = time.time()
        
        # 创建临时 LLM 服务
        llm_service = create_llm_service(
            api_key=request.api_key,
            base_url=request.base_url,
            model=request.model,
        )
        
        # 发送测试消息
        response = await llm_service.chat_completion(
            messages=[{"role": "user", "content": "Hello, this is a test. Please reply with 'OK'."}],
            model=request.model,
            max_tokens=10,
        )
        
        latency_ms = int((time.time() - start_time) * 1000)
        
        return TestConfigResponse(
            success=True,
            message="配置测试成功",
            latency_ms=latency_ms,
            model_info={
                "model": request.model,
                "response": response.content[:100],
            },
        )
        
    except Exception as e:
        logger.error("LLM 配置测试失败", error=str(e))
        return TestConfigResponse(
            success=False,
            message=f"配置测试失败: {str(e)}",
        )


@router.get("/{config_id}/usage")
async def get_config_usage(config_id: int):
    """获取配置的使用统计"""
    config = _get_config_by_id(config_id)
    if not config:
        raise HTTPException(status_code=404, detail="配置不存在")
    
    # 返回模拟的使用统计
    return {
        "config_id": config_id,
        "total_requests": 0,
        "total_tokens": 0,
        "avg_latency_ms": 0,
        "success_rate": 1.0,
        "last_used": None,
    }


# ========== 内存存储（实际应使用数据库）==========

_config_store: dict = {}
_config_counter: int = 0


def _get_all_configs() -> List[dict]:
    """获取所有配置"""
    return list(_config_store.values())


def _get_config_by_id(config_id: int) -> Optional[dict]:
    """根据 ID 获取配置"""
    return _config_store.get(config_id)


def _save_config(config_data: dict) -> dict:
    """保存配置"""
    global _config_counter
    _config_counter += 1
    config_id = _config_counter
    
    from datetime import datetime
    now = datetime.utcnow().isoformat()
    
    config = {
        "id": config_id,
        **config_data,
        "created_at": now,
        "updated_at": now,
    }
    _config_store[config_id] = config
    return config


def _update_config(config_id: int, update_data: dict) -> Optional[dict]:
    """更新配置"""
    config = _config_store.get(config_id)
    if not config:
        return None
    
    from datetime import datetime
    config.update(update_data)
    config["updated_at"] = datetime.utcnow().isoformat()
    return config


def _delete_config(config_id: int) -> bool:
    """删除配置"""
    if config_id in _config_store:
        del _config_store[config_id]
        return True
    return False


def _clear_default_configs():
    """清除所有默认配置"""
    for config in _config_store.values():
        config["is_default"] = False


def get_default_config() -> Optional[dict]:
    """获取默认配置"""
    for config in _config_store.values():
        if config.get("is_default"):
            return config
    # 返回第一个启用的配置
    for config in _config_store.values():
        if config.get("is_active"):
            return config
    return None
