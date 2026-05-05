import uuid
import asyncio
import time
from datetime import datetime
from typing import Dict, Any, List, Optional, Callable
from enum import Enum

from src.agents.base import BaseAgent
from src.core.state import SystemState, update_state
from src.core.logger import get_logger, TraceLogger
from src.core.config import settings
from src.models.job import Job, JobStatus
from src.models.student import Student, StudentProfile
from src.services.cache_service import cache_service


logger = get_logger("system_coordinator")


class ProcessingStage(str, Enum):
    INITIALIZING = "initializing"
    PARSING = "parsing"
    EVALUATING = "evaluating"
    FEEDBACK_GENERATING = "feedback_generating"
    COMPLETING = "completing"
    COMPLETED = "completed"
    FAILED = "failed"
    PENDING_REVIEW = "pending_review"


class SystemEvent(str, Enum):
    JOB_SUBMITTED = "job_submitted"
    PARSING_STARTED = "parsing_started"
    PARSING_COMPLETED = "parsing_completed"
    EVALUATION_STARTED = "evaluation_started"
    EVALUATION_COMPLETED = "evaluation_completed"
    FEEDBACK_STARTED = "feedback_started"
    FEEDBACK_COMPLETED = "feedback_completed"
    JOB_COMPLETED = "job_completed"
    ERROR_OCCURRED = "error_occurred"
    REVIEW_REQUESTED = "review_requested"


class RetryStrategy:
    def __init__(self, max_retries: int = 3, base_delay: float = 1.0, backoff_factor: float = 2.0):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.backoff_factor = backoff_factor

    def get_delay(self, attempt: int) -> float:
        return self.base_delay * (self.backoff_factor ** attempt)

    def should_retry(self, attempt: int, error: Exception) -> bool:
        if attempt >= self.max_retries:
            return False
        if isinstance(error, (TimeoutError, ConnectionError)):
            return True
        return True


class SystemHealth:
    def __init__(self):
        self.agents_status: Dict[str, str] = {}
        self.plugins_status: Dict[str, str] = {}
        self.last_check: Optional[datetime] = None
        self.overall_status: str = "healthy"

    def update_agent_status(self, agent_name: str, status: str):
        self.agents_status[agent_name] = status
        self._recalculate_overall()

    def update_plugin_status(self, plugin_name: str, status: str):
        self.plugins_status[plugin_name] = status
        self._recalculate_overall()

    def _recalculate_overall(self):
        agent_errors = [s for s in self.agents_status.values() if s == "error"]
        plugin_errors = [s for s in self.plugins_status.values() if s == "error"]

        if agent_errors or plugin_errors:
            self.overall_status = "degraded"
        else:
            self.overall_status = "healthy"

        self.last_check = datetime.now()


class SystemCoordinatorAgent(BaseAgent):
    def __init__(self):
        super().__init__("SystemCoordinator")
        self._retry_strategy = RetryStrategy(max_retries=settings.MAX_RETRIES)
        self._health = SystemHealth()
        self._event_handlers: Dict[SystemEvent, List[Callable]] = {}
        self._fallback_engines: Dict[str, Any] = {}
        self._processing_times: Dict[str, float] = {}

    def _get_system_prompt(self) -> str:
        return """你是作业批改系统的全局协调Agent，负责管理整个作业批改流程。

核心职责：
1. 任务分配 - 根据作业类型、学科信息分配任务给对应智能体
2. 状态管理 - 维护LangGraph共享状态，管理作业处理状态转换
3. 流程控制 - 协调各智能体工作，确保流程闭环
4. 异常处理 - 监控异常，触发重试机制或备用方案
5. 可观测性 - 记录系统日志，支持人工介入

工作流程：
1. PENDING -> PARSING -> PARSED -> EVALUATING -> EVALUATED -> FEEDBACK_GENERATING -> COMPLETED
2. 任何阶段失败 -> FAILED 或 PENDING_REVIEW

状态管理：
- 维护当前处理的Agent信息
- 记录各阶段执行时间和结果
- 处理需要人工审核的情况

当检测到需要人工审核时，将状态设置为PENDING_REVIEW。
当检测到可重试错误时，自动触发重试机制。
"""

    async def initialize_system(self) -> Dict[str, Any]:
        """系统初始化，执行自检"""
        trace_id = str(uuid.uuid4())
        trace_logger = TraceLogger(trace_id)

        trace_logger.info("System initialization started")

        health_status = {
            "agents": {},
            "plugins": {},
            "overall": "healthy"
        }

        trace_logger.info("System initialization completed", health_status=health_status)

        return {
            "trace_id": trace_id,
            "health_status": health_status,
            "initialized_at": datetime.now().isoformat()
        }

    async def initialize_job(
        self,
        student_id: str,
        subject: str,
        file_path: str,
        file_type: str,
        grade: Optional[str] = None,
        job_type: Optional[str] = None
    ) -> SystemState:
        """初始化作业处理状态"""
        trace_id = str(uuid.uuid4())
        job_id = f"JOB-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"

        from src.models.student import Student, StudentProfile
        
        profile = StudentProfile(
            student_id=student_id,
            name=f"学生{student_id}",
            grade=grade or "初一",
            learning_style=None,
            strengths=[],
            weaknesses=[]
        )
        
        student = Student(
            student_id=student_id,
            name=f"学生{student_id}",
            profile=profile
        )
        
        state = SystemState(
            job_id=job_id,
            student_id=student_id,
            subject=subject,
            status=JobStatus.PENDING.value,
            job=None,
            student=student,
            evaluation=None,
            feedback=None,
            error=None,
            current_agent=self.name,
            logs=[],
            metadata={
                "file_path": file_path,
                "file_type": file_type,
                "grade": grade,
                "job_type": job_type,
                "processing_stage": ProcessingStage.INITIALIZING.value,
                "retry_count": 0,
                "start_time": datetime.now().isoformat()
            },
            trace_id=trace_id,
            created_at=datetime.now().isoformat(),
            updated_at=datetime.now().isoformat()
        )

        self._log(state, "job_initialized", "success",
                 job_id=job_id, student_id=student_id, subject=subject)

        await self._emit_event(SystemEvent.JOB_SUBMITTED, state)

        return state

    async def route_next_agent(self, state: SystemState) -> str:
        """根据当前状态路由到下一个Agent"""
        current_status = state.get("status")

        routes = {
            JobStatus.PENDING.value: ("job_parser", ProcessingStage.PARSING.value),
            JobStatus.PARSING.value: ("job_parser", ProcessingStage.PARSING.value),
            JobStatus.PARSED.value: ("evaluator", ProcessingStage.EVALUATING.value),
            JobStatus.EVALUATING.value: ("evaluator", ProcessingStage.EVALUATING.value),
            JobStatus.EVALUATED.value: ("feedback_generator", ProcessingStage.FEEDBACK_GENERATING.value),
            JobStatus.FEEDBACK_GENERATING.value: ("feedback_generator", ProcessingStage.FEEDBACK_GENERATING.value),
            JobStatus.COMPLETED.value: (None, ProcessingStage.COMPLETED.value),
            JobStatus.FAILED.value: (None, ProcessingStage.FAILED.value),
            JobStatus.PENDING_REVIEW.value: (None, ProcessingStage.PENDING_REVIEW.value),
        }

        next_agent, next_stage = routes.get(current_status, (None, ProcessingStage.COMPLETED.value))
        state["current_agent"] = next_agent
        state["metadata"]["processing_stage"] = next_stage

        return next_agent

    async def execute(self, state: SystemState) -> SystemState:
        """执行协调流程"""
        state["current_agent"] = self.name
        state["updated_at"] = datetime.now().isoformat()

        self._log(state, "coordinator_tick", "running",
                 current_status=state.get("status"),
                 processing_stage=state.get("metadata", {}).get("processing_stage"))

        return state

    async def handle_error(self, state: SystemState, error: Exception, retry_count: int = 0) -> SystemState:
        """处理错误，支持重试机制"""
        error_msg = str(error)
        trace_logger = TraceLogger(state.get("trace_id", ""))

        if self._retry_strategy.should_retry(retry_count, error):
            delay = self._retry_strategy.get_delay(retry_count)
            trace_logger.warning(f"Error occurred, will retry in {delay}s",
                              error=error_msg,
                              retry_count=retry_count + 1)

            state["metadata"]["retry_count"] = retry_count + 1
            state["metadata"]["last_error"] = error_msg
            state["metadata"]["retry_delay"] = delay

            await asyncio.sleep(delay)
            return state
        else:
            trace_logger.error(f"Max retries exceeded, marking as failed",
                            error=error_msg,
                            retry_count=retry_count)

            state["status"] = JobStatus.FAILED.value
            state["error"] = error_msg
            state["metadata"]["processing_stage"] = ProcessingStage.FAILED.value
            state["metadata"]["failure_time"] = datetime.now().isoformat()

            await self._emit_event(SystemEvent.ERROR_OCCURRED, state)

            return state

    async def handle_timeout(self, state: SystemState, agent_name: str, timeout_seconds: int) -> SystemState:
        """处理超时情况"""
        trace_logger = TraceLogger(state.get("trace_id", ""))
        trace_logger.warning(f"Agent {agent_name} timeout after {timeout_seconds}s")

        state["metadata"][f"{agent_name}_timeout"] = True
        state["metadata"]["last_timeout"] = agent_name

        return await self.handle_error(state, TimeoutError(f"{agent_name} timeout after {timeout_seconds}s"),
                                     state["metadata"].get("retry_count", 0))

    async def check_completion(self, state: SystemState) -> bool:
        """检查是否完成"""
        return state.get("status") == JobStatus.COMPLETED.value

    async def should_request_review(self, state: SystemState) -> bool:
        """检查是否需要人工审核"""
        job = state.get("job")
        evaluation = state.get("evaluation")

        if job and job.pending_review_items:
            return True

        if evaluation and evaluation.pending_review:
            return True

        if state.get("metadata", {}).get("low_confidence"):
            return True

        return False

    async def request_human_review(self, state: SystemState, reason: str) -> SystemState:
        """请求人工审核"""
        state["status"] = JobStatus.PENDING_REVIEW.value
        state["metadata"]["processing_stage"] = ProcessingStage.PENDING_REVIEW.value
        state["metadata"]["review_reason"] = reason
        state["metadata"]["review_requested_at"] = datetime.now().isoformat()

        self._log(state, "review_requested", "warning", reason=reason)

        await self._emit_event(SystemEvent.REVIEW_REQUESTED, state)

        return state

    async def _emit_event(self, event: SystemEvent, state: SystemState):
        """触发系统事件"""
        handlers = self._event_handlers.get(event, [])
        for handler in handlers:
            try:
                await handler(state)
            except Exception as e:
                logger.error(f"Event handler failed for {event}: {e}")

    def register_event_handler(self, event: SystemEvent, handler: Callable):
        """注册事件处理器"""
        if event not in self._event_handlers:
            self._event_handlers[event] = []
        self._event_handlers[event].append(handler)

    def register_fallback_engine(self, name: str, engine: Any):
        """注册备用引擎"""
        self._fallback_engines[name] = engine

    async def execute_with_fallback(
        self,
        state: SystemState,
        primary_func: Callable,
        fallback_func: Optional[Callable] = None,
        fallback_name: str = "default"
    ) -> SystemState:
        """执行带备用方案的函数"""
        try:
            result = await primary_func(state)
            return result
        except Exception as e:
            trace_logger = TraceLogger(state.get("trace_id", ""))

            if fallback_func and fallback_name in self._fallback_engines:
                trace_logger.warning(f"Primary execution failed, using fallback engine: {fallback_name}",
                                  error=str(e))
                state["metadata"]["fallback_used"] = fallback_name
                return await fallback_func(state)
            else:
                trace_logger.error(f"No fallback available, propagating error",
                                 error=str(e))
                raise

    async def update_processing_time(self, state: SystemState, agent_name: str, duration: float):
        """更新处理时间统计"""
        key = f"{state['job_id']}_{agent_name}"
        self._processing_times[key] = duration

        if "processing_times" not in state["metadata"]:
            state["metadata"]["processing_times"] = {}
        state["metadata"]["processing_times"][agent_name] = duration

    def get_health_status(self) -> Dict[str, Any]:
        """获取系统健康状态"""
        return {
            "overall": self._health.overall_status,
            "agents": self._health.agents_status.copy(),
            "plugins": self._health.plugins_status.copy(),
            "last_check": self._health.last_check.isoformat() if self._health.last_check else None
        }

    async def update_agent_health(self, agent_name: str, status: str):
        """更新Agent健康状态"""
        self._health.update_agent_status(agent_name, status)

    async def update_plugin_health(self, plugin_name: str, status: str):
        """更新插件健康状态"""
        self._health.update_plugin_status(plugin_name, status)

    async def persist_state(self, state: SystemState) -> bool:
        """持久化状态到缓存"""
        try:
            job_id = state.get("job_id")
            if job_id:
                await cache_service.set_job_state(job_id, dict(state))
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to persist state: {e}")
            return False

    async def restore_state(self, job_id: str) -> Optional[SystemState]:
        """从缓存恢复状态"""
        try:
            state_dict = await cache_service.get_job_state(job_id)
            if state_dict:
                return SystemState(**state_dict)
            return None
        except Exception as e:
            logger.error(f"Failed to restore state: {e}")
            return None

    async def get_processing_summary(self, state: SystemState) -> Dict[str, Any]:
        """获取处理摘要"""
        start_time = state.get("metadata", {}).get("start_time")
        end_time = datetime.now().isoformat()

        processing_times = state.get("metadata", {}).get("processing_times", {})

        total_time = sum(processing_times.values()) if processing_times else 0

        return {
            "job_id": state.get("job_id"),
            "student_id": state.get("student_id"),
            "subject": state.get("subject"),
            "status": state.get("status"),
            "trace_id": state.get("trace_id"),
            "start_time": start_time,
            "end_time": end_time,
            "total_processing_time": total_time,
            "stage_times": processing_times,
            "retry_count": state.get("metadata", {}).get("retry_count", 0),
            "fallback_used": state.get("metadata", {}).get("fallback_used"),
            "error": state.get("error"),
            "needs_review": state.get("status") == JobStatus.PENDING_REVIEW.value
        }

    async def notify_completion(self, state: SystemState) -> Dict[str, Any]:
        """通知作业完成"""
        summary = await self.get_processing_summary(state)

        self._log(state, "job_completed", "success",
                  job_id=state.get("job_id"),
                  total_time=summary["total_processing_time"])

        await self._emit_event(SystemEvent.JOB_COMPLETED, state)

        return {
            "notification_type": "job_completed",
            "job_id": state.get("job_id"),
            "student_id": state.get("student_id"),
            "summary": summary,
            "completed_at": datetime.now().isoformat()
        }

    async def notify_error(self, state: SystemState, error: Exception) -> Dict[str, Any]:
        """通知作业失败"""
        summary = await self.get_processing_summary(state)
        summary["error"] = str(error)

        self._log(state, "job_failed", "error",
                  job_id=state.get("job_id"),
                  error=str(error))

        return {
            "notification_type": "job_failed",
            "job_id": state.get("job_id"),
            "student_id": state.get("student_id"),
            "summary": summary,
            "failed_at": datetime.now().isoformat()
        }


system_coordinator = SystemCoordinatorAgent()
