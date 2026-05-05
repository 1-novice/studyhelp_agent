import structlog
from datetime import datetime
from typing import Optional
from src.core.config import settings

structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    wrapper_class=structlog.stdlib.BoundLogger,
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)


def get_logger(name: str):
    return structlog.get_logger(name)


class TraceLogger:
    def __init__(self, trace_id: str):
        self.trace_id = trace_id
        self.logger = get_logger("trace")

    def info(self, message: str, **kwargs):
        self.logger.info(message, trace_id=self.trace_id, **kwargs)

    def error(self, message: str, **kwargs):
        self.logger.error(message, trace_id=self.trace_id, **kwargs)

    def warning(self, message: str, **kwargs):
        self.logger.warning(message, trace_id=self.trace_id, **kwargs)

    def debug(self, message: str, **kwargs):
        self.logger.debug(message, trace_id=self.trace_id, **kwargs)

    def log_agent_action(self, agent: str, action: str, status: str, **kwargs):
        self.logger.info(
            f"Agent action: {action}",
            agent=agent,
            action=action,
            status=status,
            trace_id=self.trace_id,
            timestamp=datetime.now().isoformat(),
            **kwargs
        )
