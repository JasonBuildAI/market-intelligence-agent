"""
DeepSeek LLM 服务模块

提供与 DeepSeek API 的交互能力，支持普通对话和流式输出，
包含 Token 使用统计和重试机制。
"""

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, AsyncGenerator, Dict, List, Optional, Union
from datetime import datetime

import structlog
from openai import AsyncOpenAI
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import settings

logger = structlog.get_logger(__name__)


@dataclass
class TokenUsage:
    """Token 使用统计"""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0

    def to_dict(self) -> Dict[str, int]:
        return {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
        }


@dataclass
class LLMResponse:
    """LLM 响应结果"""
    content: str
    model: str
    token_usage: TokenUsage
    finish_reason: Optional[str] = None
    response_time_ms: Optional[float] = None
    raw_response: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "content": self.content,
            "model": self.model,
            "token_usage": self.token_usage.to_dict(),
            "finish_reason": self.finish_reason,
            "response_time_ms": self.response_time_ms,
        }


@dataclass
class StreamingChunk:
    """流式输出块"""
    content: str
    is_finished: bool = False
    finish_reason: Optional[str] = None


class BaseLLMService(ABC):
    """LLM 服务抽象基类"""

    @abstractmethod
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> LLMResponse:
        """执行普通对话完成"""
        pass

    @abstractmethod
    async def chat_completion_stream(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AsyncGenerator[StreamingChunk, None]:
        """执行流式对话完成"""
        pass


class DeepSeekLLMService(BaseLLMService):
    """
    DeepSeek LLM 服务实现

    使用 OpenAI SDK 与 DeepSeek API 交互，支持：
    - 普通对话完成
    - 流式输出
    - Token 使用统计
    - 自动重试机制
    """

    DEFAULT_BASE_URL = "https://api.deepseek.com"
    DEFAULT_MODEL = "deepseek-chat"
    DEFAULT_TEMPERATURE = 0.7
    DEFAULT_MAX_TOKENS = 2000
    MAX_RETRIES = 3

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
    ):
        """
        初始化 DeepSeek LLM 服务

        Args:
            api_key: DeepSeek API Key，默认从 settings 读取
            base_url: API 基础 URL，默认为 https://api.deepseek.com
            model: 模型名称，默认为 deepseek-chat
        """
        self.api_key = api_key or settings.llm.api_key or "sk-2eb4e3299d2643f78e479a33c1419303"
        self.base_url = base_url or self.DEFAULT_BASE_URL
        self.model = model or settings.llm.model or self.DEFAULT_MODEL

        self._client: Optional[AsyncOpenAI] = None
        self._logger = logger.bind(service="deepseek_llm")

    @property
    def client(self) -> AsyncOpenAI:
        """获取或创建 OpenAI 客户端"""
        if self._client is None:
            self._client = AsyncOpenAI(
                api_key=self.api_key,
                base_url=self.base_url,
            )
        return self._client

    def _build_messages(
        self,
        system_prompt: Optional[str] = None,
        user_prompt: str = "",
        history: Optional[List[Dict[str, str]]] = None,
    ) -> List[Dict[str, str]]:
        """
        构建消息列表

        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            history: 历史对话记录

        Returns:
            格式化的消息列表
        """
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        if history:
            messages.extend(history)

        messages.append({"role": "user", "content": user_prompt})

        return messages

    @retry(
        retry=retry_if_exception_type((Exception,)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> LLMResponse:
        """
        执行普通对话完成

        Args:
            messages: 消息列表，格式为 [{"role": "user", "content": "..."}, ...]
            model: 模型名称，默认使用初始化时设置的模型
            temperature: 温度参数，默认 0.7
            max_tokens: 最大 Token 数，默认 2000
            **kwargs: 其他参数

        Returns:
            LLMResponse 对象

        Raises:
            Exception: API 调用失败时抛出
        """
        start_time = datetime.utcnow()
        model = model or self.model
        temperature = temperature if temperature is not None else self.DEFAULT_TEMPERATURE
        max_tokens = max_tokens or self.DEFAULT_MAX_TOKENS

        self._logger.info(
            "chat_completion_start",
            model=model,
            message_count=len(messages),
            temperature=temperature,
            max_tokens=max_tokens,
        )

        try:
            response = await self.client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )

            end_time = datetime.utcnow()
            response_time_ms = (end_time - start_time).total_seconds() * 1000

            content = response.choices[0].message.content or ""
            usage = response.usage

            token_usage = TokenUsage(
                prompt_tokens=usage.prompt_tokens if usage else 0,
                completion_tokens=usage.completion_tokens if usage else 0,
                total_tokens=usage.total_tokens if usage else 0,
            )

            result = LLMResponse(
                content=content,
                model=model,
                token_usage=token_usage,
                finish_reason=response.choices[0].finish_reason,
                response_time_ms=response_time_ms,
                raw_response=response.model_dump() if hasattr(response, "model_dump") else None,
            )

            self._logger.info(
                "chat_completion_success",
                model=model,
                token_usage=token_usage.to_dict(),
                response_time_ms=response_time_ms,
                finish_reason=result.finish_reason,
            )

            return result

        except Exception as e:
            self._logger.error(
                "chat_completion_error",
                error=str(e),
                error_type=type(e).__name__,
                model=model,
            )
            raise

    @retry(
        retry=retry_if_exception_type((Exception,)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def chat_completion_stream(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AsyncGenerator[StreamingChunk, None]:
        """
        执行流式对话完成

        Args:
            messages: 消息列表，格式为 [{"role": "user", "content": "..."}, ...]
            model: 模型名称，默认使用初始化时设置的模型
            temperature: 温度参数，默认 0.7
            max_tokens: 最大 Token 数，默认 2000
            **kwargs: 其他参数

        Yields:
            StreamingChunk 对象

        Raises:
            Exception: API 调用失败时抛出
        """
        model = model or self.model
        temperature = temperature if temperature is not None else self.DEFAULT_TEMPERATURE
        max_tokens = max_tokens or self.DEFAULT_MAX_TOKENS

        self._logger.info(
            "chat_completion_stream_start",
            model=model,
            message_count=len(messages),
            temperature=temperature,
            max_tokens=max_tokens,
        )

        try:
            stream = await self.client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
                **kwargs
            )

            async for chunk in stream:
                delta = chunk.choices[0].delta
                finish_reason = chunk.choices[0].finish_reason

                content = delta.content or ""
                is_finished = finish_reason is not None

                yield StreamingChunk(
                    content=content,
                    is_finished=is_finished,
                    finish_reason=finish_reason,
                )

            self._logger.info(
                "chat_completion_stream_end",
                model=model,
                finish_reason=finish_reason,
            )

        except Exception as e:
            self._logger.error(
                "chat_completion_stream_error",
                error=str(e),
                error_type=type(e).__name__,
                model=model,
            )
            raise

    async def generate_with_system_prompt(
        self,
        system_prompt: str,
        user_prompt: str,
        history: Optional[List[Dict[str, str]]] = None,
        **kwargs
    ) -> LLMResponse:
        """
        使用系统提示词生成回复

        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            history: 历史对话记录
            **kwargs: 其他参数

        Returns:
            LLMResponse 对象
        """
        messages = self._build_messages(system_prompt, user_prompt, history)
        return await self.chat_completion(messages, **kwargs)

    async def generate_json(
        self,
        messages: List[Dict[str, str]],
        json_schema: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Union[Dict[str, Any], LLMResponse]:
        """
        生成 JSON 格式的响应

        Args:
            messages: 消息列表
            json_schema: JSON Schema 用于验证
            **kwargs: 其他参数

        Returns:
            解析后的 JSON 字典或 LLMResponse
        """
        response_format = {"type": "json_object"}

        response = await self.chat_completion(
            messages=messages,
            response_format=response_format,
            **kwargs
        )

        try:
            json_content = json.loads(response.content)
            return json_content
        except json.JSONDecodeError as e:
            self._logger.error(
                "json_parse_error",
                content=response.content,
                error=str(e),
            )
            return response

    def get_token_usage_stats(self) -> Dict[str, Any]:
        """
        获取 Token 使用统计

        Returns:
            Token 使用统计信息
        """
        return {
            "service": "deepseek",
            "model": self.model,
            "base_url": self.base_url,
        }


# 全局 LLM 服务实例
_llm_service: Optional[DeepSeekLLMService] = None


def get_llm_service() -> DeepSeekLLMService:
    """
    获取全局 LLM 服务实例（单例模式）

    Returns:
        DeepSeekLLMService 实例
    """
    global _llm_service
    if _llm_service is None:
        _llm_service = DeepSeekLLMService()
    return _llm_service


def create_llm_service(
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    model: Optional[str] = None,
) -> DeepSeekLLMService:
    """
    创建新的 LLM 服务实例

    Args:
        api_key: API Key
        base_url: API 基础 URL
        model: 模型名称

    Returns:
        新的 DeepSeekLLMService 实例
    """
    return DeepSeekLLMService(
        api_key=api_key,
        base_url=base_url,
        model=model,
    )
