"""
结构化日志工具模块

配置和使用 structlog 提供结构化日志记录能力，支持 JSON 格式输出
和上下文绑定，便于日志收集和分析。
"""

import logging
import sys
from typing import Any, Dict, Optional

import structlog
from structlog.processors import TimeStamper, JSONRenderer
from structlog.stdlib import LoggerFactory, add_log_level, filter_by_level

from app.config import settings


def configure_structlog(
    log_level: Optional[str] = None,
    json_format: Optional[bool] = None,
) -> None:
    """
    配置 structlog

    根据应用设置配置结构化日志，支持 JSON 格式或控制台格式输出。

    Args:
        log_level: 日志级别，默认从 settings 读取
        json_format: 是否使用 JSON 格式，默认从 settings 读取
    """
    level = log_level or settings.log_level
    use_json = json_format if json_format is not None else (settings.log_format == "json")

    # 配置标准库 logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, level.upper()),
    )

    # 共享处理器
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.stdlib.ExtraAdder(),
    ]

    if use_json:
        # JSON 格式处理器链
        processors = shared_processors + [
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer(),
        ]
    else:
        # 控制台格式处理器链
        processors = shared_processors + [
            structlog.dev.ConsoleRenderer(
                colors=True,
                exception_formatter=structlog.dev.rich_traceback,
            ),
        ]

    # 配置 structlog
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, level.upper())
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: Optional[str] = None, **context) -> structlog.BoundLogger:
    """
    获取结构化日志记录器

    获取一个配置好的 structlog 日志记录器，可以绑定上下文信息。

    Args:
        name: 记录器名称，通常使用 __name__
        **context: 要绑定的上下文键值对

    Returns:
        配置好的 BoundLogger 实例

    Example:
        >>> logger = get_logger(__name__, service="api", version="1.0")
        >>> logger.info("Request processed", user_id=123, duration_ms=45)
    """
    logger = structlog.get_logger(name)
    if context:
        logger = logger.bind(**context)
    return logger


def bind_context(**context) -> None:
    """
    绑定全局上下文变量

    将键值对绑定到全局上下文中，后续所有日志都会包含这些信息。

    Args:
        **context: 要绑定的上下文键值对

    Example:
        >>> bind_context(request_id="abc123", user_id=456)
        >>> # 后续所有日志都会包含 request_id 和 user_id
    """
    structlog.contextvars.bind_contextvars(**context)


def clear_context() -> None:
    """
    清除所有全局上下文变量

    清除通过 bind_context 绑定的所有上下文变量。
    """
    structlog.contextvars.clear_contextvars()


def unbind_context(*keys) -> None:
    """
    解绑指定的上下文变量

    Args:
        *keys: 要解绑的键名
    """
    structlog.contextvars.unbind_contextvars(*keys)


class LogContext:
    """
    日志上下文管理器

    用于在代码块中临时绑定上下文变量，退出时自动清除。

    Example:
        >>> with LogContext(request_id="abc123", user_id=456):
        ...     logger.info("Processing request")
        ...     # 这里的日志会包含 request_id 和 user_id
        >>> # 退出后上下文自动清除
    """

    def __init__(self, **context):
        self.context = context
        self.bound_keys = list(context.keys())

    def __enter__(self):
        bind_context(**self.context)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        unbind_context(*self.bound_keys)
        return False


class AgentLogAdapter:
    """
    Agent 日志适配器

    为 Agent 提供专门的日志记录能力，自动绑定 Agent 相关信息。
    """

    def __init__(
        self,
        agent_id: str,
        agent_type: str,
        agent_name: str,
        task_id: str,
    ):
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.agent_name = agent_name
        self.task_id = task_id
        self._logger = get_logger(
            "app.agents",
            agent_id=agent_id,
            agent_type=agent_type,
            agent_name=agent_name,
            task_id=task_id,
        )

    def debug(self, message: str, **kwargs) -> None:
        """记录 DEBUG 级别日志"""
        self._logger.debug(message, **kwargs)

    def info(self, message: str, **kwargs) -> None:
        """记录 INFO 级别日志"""
        self._logger.info(message, **kwargs)

    def warning(self, message: str, **kwargs) -> None:
        """记录 WARNING 级别日志"""
        self._logger.warning(message, **kwargs)

    def error(self, message: str, **kwargs) -> None:
        """记录 ERROR 级别日志"""
        self._logger.error(message, **kwargs)

    def critical(self, message: str, **kwargs) -> None:
        """记录 CRITICAL 级别日志"""
        self._logger.critical(message, **kwargs)

    def exception(self, message: str, **kwargs) -> None:
        """记录异常信息"""
        self._logger.exception(message, **kwargs)


class RequestLogAdapter:
    """
    请求日志适配器

    为 HTTP 请求提供专门的日志记录能力，自动绑定请求相关信息。
    """

    def __init__(
        self,
        request_id: str,
        method: str,
        path: str,
        client_ip: Optional[str] = None,
    ):
        self.request_id = request_id
        self.method = method
        self.path = path
        self.client_ip = client_ip

        context = {
            "request_id": request_id,
            "method": method,
            "path": path,
        }
        if client_ip:
            context["client_ip"] = client_ip

        self._logger = get_logger("app.api", **context)

    def log_request_start(self, **kwargs) -> None:
        """记录请求开始"""
        self._logger.info("Request started", **kwargs)

    def log_request_end(
        self,
        status_code: int,
        duration_ms: float,
        **kwargs
    ) -> None:
        """记录请求结束"""
        self._logger.info(
            "Request completed",
            status_code=status_code,
            duration_ms=duration_ms,
            **kwargs
        )

    def log_request_error(self, error: str, **kwargs) -> None:
        """记录请求错误"""
        self._logger.error(
            "Request failed",
            error=error,
            **kwargs
        )


def log_execution_time(logger: Optional[structlog.BoundLogger] = None):
    """
    执行时间日志装饰器

    装饰函数，自动记录函数执行时间。

    Args:
        logger: 可选的日志记录器，默认使用模块级记录器

    Example:
        >>> @log_execution_time()
        ... def my_function():
        ...     pass
    """
    import functools
    import time

    def decorator(func):
        log = logger or get_logger(func.__module__)

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                duration_ms = (time.time() - start_time) * 1000
                log.info(
                    f"Function {func.__name__} executed",
                    function=func.__name__,
                    duration_ms=round(duration_ms, 2),
                    status="success",
                )
                return result
            except Exception as e:
                duration_ms = (time.time() - start_time) * 1000
                log.error(
                    f"Function {func.__name__} failed",
                    function=func.__name__,
                    duration_ms=round(duration_ms, 2),
                    error=str(e),
                    status="failed",
                )
                raise

        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                duration_ms = (time.time() - start_time) * 1000
                log.info(
                    f"Function {func.__name__} executed",
                    function=func.__name__,
                    duration_ms=round(duration_ms, 2),
                    status="success",
                )
                return result
            except Exception as e:
                duration_ms = (time.time() - start_time) * 1000
                log.error(
                    f"Function {func.__name__} failed",
                    function=func.__name__,
                    duration_ms=round(duration_ms, 2),
                    error=str(e),
                    status="failed",
                )
                raise

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return wrapper

    return decorator


# 导入 asyncio 用于检测异步函数
import asyncio

# 初始化配置
configure_structlog()

# 导出公共 API
__all__ = [
    "configure_structlog",
    "get_logger",
    "bind_context",
    "clear_context",
    "unbind_context",
    "LogContext",
    "AgentLogAdapter",
    "RequestLogAdapter",
    "log_execution_time",
]
