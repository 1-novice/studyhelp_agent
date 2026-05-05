import asyncio
from typing import Dict, Any, Literal, Optional, Callable
from langgraph.graph import StateGraph, END
from src.core.state import SystemState, create_initial_state
from src.core.logger import get_logger
from src.models.job import JobStatus
from src.agents.system_coordinator import (
    SystemCoordinatorAgent,
    ProcessingStage,
    RetryStrategy
)
from src.agents.job_parser import JobParserAgent
from src.agents.evaluator import EvaluatorAgent
from src.agents.feedback_generator import FeedbackGeneratorAgent
from src.agents.plugin_manager import PluginManagerAgent

logger = get_logger("workflow")


class JobProcessingWorkflow:
    def __init__(self):
        self.coordinator = SystemCoordinatorAgent()
        self.job_parser = JobParserAgent()
        self.evaluator = EvaluatorAgent()
        self.feedback_generator = FeedbackGeneratorAgent()
        self.plugin_manager = PluginManagerAgent()
        self.retry_strategy = RetryStrategy()

    def _create_workflow_graph(self) -> StateGraph:
        """创建LangGraph工作流图"""
        workflow = StateGraph(SystemState)

        workflow.add_node("coordinator", self._coordinator_node)
        workflow.add_node("plugin_manager", self._plugin_manager_node)
        workflow.add_node("job_parser", self._job_parser_node)
        workflow.add_node("evaluator", self._evaluator_node)
        workflow.add_node("feedback_generator", self._feedback_generator_node)
        workflow.add_node("error_handler", self._error_handler_node)
        workflow.add_node("completion_handler", self._completion_handler_node)

        workflow.set_entry_point("coordinator")

        workflow.add_conditional_edges(
            "coordinator",
            self._should_proceed,
            {
                "plugin_manager": "plugin_manager",
                "job_parser": "job_parser",
                "evaluator": "evaluator",
                "feedback_generator": "feedback_generator",
                "error": "error_handler",
                "complete": "completion_handler",
            }
        )

        workflow.add_edge("plugin_manager", "job_parser")
        workflow.add_edge("job_parser", "error_handler")
        workflow.add_edge("evaluator", "error_handler")
        workflow.add_edge("feedback_generator", "error_handler")

        workflow.add_conditional_edges(
            "error_handler",
            self._should_retry,
            {
                "retry_job_parser": "job_parser",
                "retry_evaluator": "evaluator",
                "retry_feedback_generator": "feedback_generator",
                "fail": END,
            }
        )

        workflow.add_edge("completion_handler", END)

        return workflow.compile()

    def _should_proceed(self, state: SystemState) -> str:
        """判断下一步操作"""
        status = state.get("status")
        metadata = state.get("metadata", {})
        current_agent = metadata.get("current_agent")

        if status == JobStatus.PENDING.value:
            return "plugin_manager"

        if status in [JobStatus.PARSING.value, JobStatus.PARSED.value]:
            return "job_parser" if current_agent != "job_parser" else "evaluator"

        if status in [JobStatus.EVALUATING.value, JobStatus.EVALUATED.value]:
            return "evaluator" if current_agent != "evaluator" else "feedback_generator"

        if status in [JobStatus.FEEDBACK_GENERATING.value]:
            return "feedback_generator"

        if status == JobStatus.COMPLETED.value:
            return "complete"

        if status in [JobStatus.FAILED.value, JobStatus.PENDING_REVIEW.value]:
            return "complete"

        return "complete"

    def _should_retry(self, state: SystemState) -> str:
        """判断是否应该重试"""
        retry_count = state.get("metadata", {}).get("retry_count", 0)
        last_error = state.get("metadata", {}).get("last_error")

        if not last_error:
            return "fail"

        current_agent = state.get("current_agent")

        if retry_count < self.retry_strategy.max_retries:
            if current_agent == "job_parser":
                return "retry_job_parser"
            elif current_agent == "evaluator":
                return "retry_evaluator"
            elif current_agent == "feedback_generator":
                return "retry_feedback_generator"

        return "fail"

    async def _coordinator_node(self, state: SystemState) -> SystemState:
        """协调器节点"""
        return await self.coordinator.execute(state)

    async def _plugin_manager_node(self, state: SystemState) -> SystemState:
        """插件管理器节点"""
        state = await self.plugin_manager.execute(state)
        return state

    async def _job_parser_node(self, state: SystemState) -> SystemState:
        """作业解析节点"""
        start_time = asyncio.get_event_loop().time()

        try:
            state["status"] = JobStatus.PARSING.value
            state = await self.job_parser.execute(state)

            elapsed = asyncio.get_event_loop().time() - start_time
            await self.coordinator.update_processing_time(state, "job_parser", elapsed)

            if state.get("status") == JobStatus.PARSED.value:
                state["status"] = JobStatus.PARSED.value

        except Exception as e:
            state = await self.coordinator.handle_error(state, e)

        return state

    async def _evaluator_node(self, state: SystemState) -> SystemState:
        """评价节点"""
        start_time = asyncio.get_event_loop().time()

        try:
            state["status"] = JobStatus.EVALUATING.value
            state = await self.evaluator.execute(state)

            elapsed = asyncio.get_event_loop().time() - start_time
            await self.coordinator.update_processing_time(state, "evaluator", elapsed)

            if state.get("status") == JobStatus.EVALUATED.value:
                state["status"] = JobStatus.EVALUATED.value

        except Exception as e:
            state = await self.coordinator.handle_error(state, e)

        return state

    async def _feedback_generator_node(self, state: SystemState) -> SystemState:
        """反馈生成节点"""
        start_time = asyncio.get_event_loop().time()

        try:
            state["status"] = JobStatus.FEEDBACK_GENERATING.value
            state = await self.feedback_generator.execute(state)

            elapsed = asyncio.get_event_loop().time() - start_time
            await self.coordinator.update_processing_time(state, "feedback_generator", elapsed)

            if state.get("status") == JobStatus.COMPLETED.value:
                pass

        except Exception as e:
            state = await self.coordinator.handle_error(state, e)

        return state

    async def _error_handler_node(self, state: SystemState) -> SystemState:
        """错误处理节点"""
        if state.get("error"):
            await self.coordinator.handle_error(state, Exception(state["error"]))

        return state

    async def _completion_handler_node(self, state: SystemState) -> SystemState:
        """完成处理节点"""
        if state.get("status") == JobStatus.COMPLETED.value:
            await self.coordinator.notify_completion(state)

        await self.coordinator.persist_state(state)

        return state

    async def process_job(
        self,
        job_id: str,
        student_id: str,
        subject: str,
        file_path: str,
        file_type: str,
        grade: Optional[str] = None,
        job_type: Optional[str] = None
    ) -> SystemState:
        """处理作业的完整流程"""
        state = await self.coordinator.initialize_job(
            student_id=student_id,
            subject=subject,
            file_path=file_path,
            file_type=file_type,
            grade=grade,
            job_type=job_type
        )
        state["job_id"] = job_id

        graph = self._create_workflow_graph()

        final_state = None
        async for state_chunk in graph.astream(state):
            final_state = state_chunk

            if isinstance(state_chunk, dict):
                status = state_chunk.get("status")
                if status in [JobStatus.COMPLETED.value, JobStatus.FAILED.value, JobStatus.PENDING_REVIEW.value]:
                    break

        return final_state or state

    async def process_job_simple(
        self,
        student_id: str,
        subject: str,
        file_path: str,
        file_type: str,
        grade: Optional[str] = None,
        job_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """简化版作业处理流程"""
        print(f"[WORKFLOW] Starting process_job_simple for student {student_id}, subject {subject}, file {file_path}")
        
        state = await self.coordinator.initialize_job(
            student_id=student_id,
            subject=subject,
            file_path=file_path,
            file_type=file_type,
            grade=grade,
            job_type=job_type
        )
        print(f"[WORKFLOW] After initialize_job, status: {state.get('status')}")

        try:
            state = await self.plugin_manager.execute(state)
            print(f"[WORKFLOW] After plugin_manager, status: {state.get('status')}")

            state = await self.job_parser.execute(state)
            print(f"[WORKFLOW] After job_parser, status: {state.get('status')}")

            if state.get("status") == JobStatus.PARSED.value:
                print(f"[WORKFLOW] Calling evaluator...")
                state = await self.evaluator.execute(state)
                print(f"[WORKFLOW] After evaluator, status: {state.get('status')}")

            if state.get("status") == JobStatus.EVALUATED.value:
                print(f"[WORKFLOW] Calling feedback_generator...")
                state = await self.feedback_generator.execute(state)
                print(f"[WORKFLOW] After feedback_generator, status: {state.get('status')}")

            if state.get("status") == JobStatus.COMPLETED.value:
                await self.coordinator.notify_completion(state)
                print(f"[WORKFLOW] Job completed successfully")
            elif state.get("status") == JobStatus.PENDING_REVIEW.value:
                print(f"[WORKFLOW] Job pending review")
            else:
                print(f"[WORKFLOW] Processing failed with status: {state.get('status')}")
                await self.coordinator.notify_error(state, Exception("Processing failed"))

        except Exception as e:
            print(f"[WORKFLOW] Exception occurred: {type(e).__name__}: {str(e)}")
            import traceback
            traceback.print_exc()
            state = await self.coordinator.handle_error(state, e)

        await self.coordinator.persist_state(state)
        
        evaluation = state.get("evaluation")
        feedback = state.get("feedback")
        print(f"[WORKFLOW] Returning - evaluation: {evaluation is not None}, feedback: {feedback is not None}")

        return {
            "job_id": state.get("job_id"),
            "status": state.get("status"),
            "trace_id": state.get("trace_id"),
            "evaluation": state.get("evaluation"),
            "feedback": state.get("feedback"),
            "error": state.get("error")
        }


job_workflow = JobProcessingWorkflow()
