import pytest
from datetime import datetime
from src.agents.system_coordinator import (
    SystemCoordinatorAgent,
    ProcessingStage,
    SystemEvent,
    RetryStrategy,
    SystemHealth,
)
from src.core.state import create_initial_state, SystemState
from src.models.job import JobStatus


class TestProcessingStage:
    def test_processing_stage_values(self):
        assert ProcessingStage.INITIALIZING.value == "initializing"
        assert ProcessingStage.PARSING.value == "parsing"
        assert ProcessingStage.EVALUATING.value == "evaluating"
        assert ProcessingStage.FEEDBACK_GENERATING.value == "feedback_generating"
        assert ProcessingStage.COMPLETED.value == "completed"
        assert ProcessingStage.FAILED.value == "failed"
        assert ProcessingStage.PENDING_REVIEW.value == "pending_review"


class TestSystemEvent:
    def test_system_event_values(self):
        assert SystemEvent.JOB_SUBMITTED.value == "job_submitted"
        assert SystemEvent.PARSING_STARTED.value == "parsing_started"
        assert SystemEvent.JOB_COMPLETED.value == "job_completed"
        assert SystemEvent.ERROR_OCCURRED.value == "error_occurred"


class TestRetryStrategy:
    def test_retry_strategy_initialization(self):
        strategy = RetryStrategy(max_retries=3, base_delay=1.0, backoff_factor=2.0)
        assert strategy.max_retries == 3
        assert strategy.base_delay == 1.0
        assert strategy.backoff_factor == 2.0

    def test_get_delay(self):
        strategy = RetryStrategy(max_retries=3, base_delay=1.0, backoff_factor=2.0)
        assert strategy.get_delay(0) == 1.0
        assert strategy.get_delay(1) == 2.0
        assert strategy.get_delay(2) == 4.0

    def test_should_retry_timeout(self):
        strategy = RetryStrategy(max_retries=3)
        error = TimeoutError("Test timeout")
        assert strategy.should_retry(0, error) is True
        assert strategy.should_retry(1, error) is True
        assert strategy.should_retry(3, error) is False

    def test_should_retry_connection(self):
        strategy = RetryStrategy(max_retries=3)
        error = ConnectionError("Connection failed")
        assert strategy.should_retry(0, error) is True
        assert strategy.should_retry(3, error) is False

    def test_should_not_retry_after_max(self):
        strategy = RetryStrategy(max_retries=3)
        error = ValueError("Test error")
        assert strategy.should_retry(0, error) is True
        assert strategy.should_retry(2, error) is True
        assert strategy.should_retry(3, error) is False


class TestSystemHealth:
    def test_system_health_initialization(self):
        health = SystemHealth()
        assert health.overall_status == "healthy"
        assert len(health.agents_status) == 0
        assert len(health.plugins_status) == 0

    def test_update_agent_status(self):
        health = SystemHealth()
        health.update_agent_status("JobParser", "active")
        assert health.agents_status["JobParser"] == "active"
        assert health.overall_status == "healthy"

    def test_update_agent_error_status(self):
        health = SystemHealth()
        health.update_agent_status("JobParser", "active")
        health.update_agent_status("Evaluator", "error")
        assert health.overall_status == "degraded"

    def test_update_plugin_status(self):
        health = SystemHealth()
        health.update_plugin_status("MathPlugin", "active")
        assert health.plugins_status["MathPlugin"] == "active"
        assert health.overall_status == "healthy"


class TestSystemCoordinatorAgent:
    @pytest.fixture
    def coordinator(self):
        return SystemCoordinatorAgent()

    @pytest.fixture
    def sample_state(self):
        return create_initial_state(
            job_id="JOB-TEST-001",
            student_id="S001",
            subject="数学",
            trace_id="trace-001"
        )

    @pytest.mark.asyncio
    async def test_initialize_system(self, coordinator):
        result = await coordinator.initialize_system()
        assert "trace_id" in result
        assert "health_status" in result
        assert result["health_status"]["overall"] == "healthy"

    @pytest.mark.asyncio
    async def test_initialize_job(self, coordinator):
        state = await coordinator.initialize_job(
            student_id="S001",
            subject="数学",
            file_path="test.png",
            file_type="png",
            grade="初一",
            job_type="课后作业"
        )
        assert state["student_id"] == "S001"
        assert state["subject"] == "数学"
        assert state["status"] == JobStatus.PENDING.value
        assert state["metadata"]["grade"] == "初一"
        assert state["metadata"]["job_type"] == "课后作业"

    @pytest.mark.asyncio
    async def test_route_next_agent_pending(self, coordinator, sample_state):
        sample_state["status"] = JobStatus.PENDING.value
        next_agent = await coordinator.route_next_agent(sample_state)
        assert next_agent == "job_parser"

    @pytest.mark.asyncio
    async def test_route_next_agent_parsed(self, coordinator, sample_state):
        sample_state["status"] = JobStatus.PARSED.value
        next_agent = await coordinator.route_next_agent(sample_state)
        assert next_agent == "evaluator"

    @pytest.mark.asyncio
    async def test_route_next_agent_evaluated(self, coordinator, sample_state):
        sample_state["status"] = JobStatus.EVALUATED.value
        next_agent = await coordinator.route_next_agent(sample_state)
        assert next_agent == "feedback_generator"

    @pytest.mark.asyncio
    async def test_route_next_agent_completed(self, coordinator, sample_state):
        sample_state["status"] = JobStatus.COMPLETED.value
        next_agent = await coordinator.route_next_agent(sample_state)
        assert next_agent is None

    @pytest.mark.asyncio
    async def test_execute(self, coordinator, sample_state):
        result = await coordinator.execute(sample_state)
        assert result["current_agent"] == "SystemCoordinator"

    @pytest.mark.asyncio
    async def test_handle_error_with_retry(self, coordinator, sample_state):
        sample_state["metadata"]["retry_count"] = 0
        error = TimeoutError("Test timeout")

        result = await coordinator.handle_error(sample_state, error, retry_count=0)
        assert result["metadata"]["retry_count"] == 1
        assert result["metadata"]["last_error"] == "Test timeout"

    @pytest.mark.asyncio
    async def test_handle_error_max_retries(self, coordinator, sample_state):
        sample_state["metadata"]["retry_count"] = 3
        error = ValueError("Test error")

        result = await coordinator.handle_error(sample_state, error, retry_count=3)
        assert result["status"] == JobStatus.FAILED.value
        assert result["error"] == "Test error"

    @pytest.mark.asyncio
    async def test_check_completion_true(self, coordinator, sample_state):
        sample_state["status"] = JobStatus.COMPLETED.value
        result = await coordinator.check_completion(sample_state)
        assert result is True

    @pytest.mark.asyncio
    async def test_check_completion_false(self, coordinator, sample_state):
        sample_state["status"] = JobStatus.PENDING.value
        result = await coordinator.check_completion(sample_state)
        assert result is False

    @pytest.mark.asyncio
    async def test_should_request_review_with_pending_items(self, coordinator, sample_state):
        from src.models.job import Job
        job = Job(job_id="JOB-001", student_id="S001", subject="数学")
        job.pending_review_items = ["q1", "q2"]
        sample_state["job"] = job

        result = await coordinator.should_request_review(sample_state)
        assert result is True

    @pytest.mark.asyncio
    async def test_request_human_review(self, coordinator, sample_state):
        reason = "无法识别的内容"
        result = await coordinator.request_human_review(sample_state, reason)

        assert result["status"] == JobStatus.PENDING_REVIEW.value
        assert result["metadata"]["review_reason"] == reason
        assert "review_requested_at" in result["metadata"]

    @pytest.mark.asyncio
    async def test_get_health_status(self, coordinator):
        status = coordinator.get_health_status()
        assert "overall" in status
        assert "agents" in status
        assert "plugins" in status

    @pytest.mark.asyncio
    async def test_get_processing_summary(self, coordinator, sample_state):
        sample_state["metadata"]["start_time"] = datetime.now().isoformat()
        sample_state["metadata"]["processing_times"] = {
            "job_parser": 5.0,
            "evaluator": 8.0
        }

        summary = await coordinator.get_processing_summary(sample_state)

        assert summary["job_id"] == "JOB-TEST-001"
        assert summary["student_id"] == "S001"
        assert summary["subject"] == "数学"
        assert summary["total_processing_time"] == 13.0
        assert summary["stage_times"]["job_parser"] == 5.0

    @pytest.mark.asyncio
    async def test_notify_completion(self, coordinator, sample_state):
        sample_state["status"] = JobStatus.COMPLETED.value
        notification = await coordinator.notify_completion(sample_state)

        assert notification["notification_type"] == "job_completed"
        assert notification["job_id"] == "JOB-TEST-001"
        assert "summary" in notification

    @pytest.mark.asyncio
    async def test_register_event_handler(self, coordinator):
        async def test_handler(state):
            pass

        coordinator.register_event_handler(SystemEvent.JOB_SUBMITTED, test_handler)
        assert SystemEvent.JOB_SUBMITTED in coordinator._event_handlers

    @pytest.mark.asyncio
    async def test_register_fallback_engine(self, coordinator):
        def test_engine():
            pass

        coordinator.register_fallback_engine("test_engine", test_engine)
        assert "test_engine" in coordinator._fallback_engines

    @pytest.mark.asyncio
    async def test_update_agent_health(self, coordinator):
        await coordinator.update_agent_health("JobParser", "active")
        status = coordinator.get_health_status()
        assert status["agents"]["JobParser"] == "active"

    @pytest.mark.asyncio
    async def test_update_plugin_health(self, coordinator):
        await coordinator.update_plugin_health("MathPlugin", "error")
        status = coordinator.get_health_status()
        assert status["plugins"]["MathPlugin"] == "error"
        assert status["overall"] == "degraded"
