"""
配置管理模块
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings


class LLMSettings(BaseSettings):
    """LLM 相关配置"""
    model: str = "deepseek-chat"
    api_key: Optional[str] = None
    base_url: str = "https://api.deepseek.com"
    temperature: float = 0.7
    max_tokens: int = 2000

    class Config:
        env_prefix = "LLM_"
        env_file = ".env"


class DatabaseSettings(BaseSettings):
    """数据库配置"""
    url: str = "mysql+aiomysql://root:root123@localhost:3306/competitor_analysis"
    pool_size: int = 10
    max_overflow: int = 20

    class Config:
        env_prefix = "DATABASE_"
        env_file = ".env"


class ChromaDBSettings(BaseSettings):
    """ChromaDB 配置"""
    host: str = "localhost"
    port: int = 8001

    class Config:
        env_prefix = "CHROMA_"
        env_file = ".env"


class RedisSettings(BaseSettings):
    """Redis 配置"""
    url: str = "redis://localhost:6379/0"

    class Config:
        env_prefix = "REDIS_"
        env_file = ".env"


class CelerySettings(BaseSettings):
    """Celery 配置"""
    broker_url: str = "redis://localhost:6379/1"
    result_backend: str = "redis://localhost:6379/2"

    class Config:
        env_prefix = "CELERY_"
        env_file = ".env"


class Settings(BaseSettings):
    """全局配置"""
    app_name: str = "Competitor Analysis Agent System"
    app_version: str = "0.2.0"
    debug: bool = True
    log_level: str = "INFO"
    log_format: str = "console"
    cors_origins: list = ["http://localhost:3000", "http://localhost:8000"]

    deepseek_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None

    llm: LLMSettings = LLMSettings()
    database: DatabaseSettings = DatabaseSettings()
    chromadb: ChromaDBSettings = ChromaDBSettings()
    redis: RedisSettings = RedisSettings()
    celery: CelerySettings = CelerySettings()

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()