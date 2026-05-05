from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import time
from src.core.logger import TraceLogger
from src.core.state import SystemState
from src.services.dashscope_service import dashscope_service


class BaseAgent(ABC):
    def __init__(self, name: str):
        self.name = name
        self.llm = dashscope_service
        self._system_prompt = self._get_system_prompt()

    @abstractmethod
    def _get_system_prompt(self) -> str:
        pass

    @abstractmethod
    async def execute(self, state: SystemState) -> SystemState:
        pass

    def _log(self, state: SystemState, action: str, status: str, **kwargs):
        trace_id = state.get("trace_id", "unknown")
        logger = TraceLogger(trace_id)
        logger.log_agent_action(self.name, action, status, **kwargs)

    def _add_log(self, state: SystemState, message: str) -> SystemState:
        logs = state.get("logs", [])
        logs.append(f"[{self.name}] {message}")
        state["logs"] = logs
        return state

    def _time_execution(self, func):
        async def wrapper(*args, **kwargs):
            start = time.time()
            result = await func(*args, **kwargs)
            elapsed = time.time() - start
            return result, elapsed
        return wrapper
