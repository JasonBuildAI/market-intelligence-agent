"""
配置管理模块

集中管理应用的所有配置项
"""

from functools import lru_cache
from typing import List, Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """应用配置类"""
    
    # 应用信息
    APP_NAME: str = "AI Competitor Analysis System"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"
    
    # 数据库配置
    DATABASE_URL: str = "mysql+aiomysql://root:root123@localhost:3306/competitor_analysis"
    MYSQL_ROOT_PASSWORD: str = "root123"
    MYSQL_DATABASE: str = "competitor_analysis"
    
    # DeepSeek API 配置
    DEEPSEEK_API_KEY: str = "sk-2eb4e3299d2643f78e479a33c1419303"
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com"
    DEEPSEEK_MODEL: str = "deepseek-chat"
    
    # OpenAI 兼容配置（用于 DeepSeek）
    OPENAI_API_KEY: str = DEEPSEEK_API_KEY
    OPENAI_BASE_URL: str = DEEPSEEK_BASE_URL
    OPENAI_MODEL: str = DEEPSEEK_MODEL
    
    # ChromaDB 配置
    CHROMA_HOST: str = "localhost"
    CHROMA_PORT: int = 8001
    CHROMA_PATH: str = "./chroma_data"
    
    # Redis 配置
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    
    # 向量搜索配置
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    VECTOR_SEARCH_TOP_K: int = 5
    VECTOR_SIMILARITY_THRESHOLD: float = 0.7
    
    # 反馈循环配置
    MAX_REVISION_ITERATIONS: int = 3
    QUALITY_SCORE_THRESHOLD: float = 70.0
    
    # 前端配置
    REACT_APP_API_URL: str = "http://localhost:8000"
    
    # 日志配置
    log_level: str = LOG_LEVEL
    log_format: str = "json"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """获取配置实例（缓存）"""
    return Settings()


# 全局配置实例
settings = get_settings()
