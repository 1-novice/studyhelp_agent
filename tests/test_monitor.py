import pytest
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.core.monitor import monitor, AgentExecutionRecord
from src.core.evaluator import evaluator


class TestMonitor:
    def test_monitor_singleton(self):
        from src.core.monitor import Monitor
        instance1 = Monitor()
        instance2 = Monitor()
        assert instance1 is instance2

    def test_log_agent_execution(self):
        record = monitor.log_agent_start("TestAgent", trace_id="test-123")
        assert record.agent_name == "TestAgent"
        assert record.status == "running"
        assert record.trace_id == "test-123"
        
        monitor.log_agent_end(record, status="completed")
        assert record.status == "completed"
        assert record.duration is not None

    def test_log_llm_call(self):
        monitor.log_llm_call(
            model="qwen-max",
            prompt_tokens=100,
            completion_tokens=200,
            latency=1.5,
            success=True,
            trace_id="test-123"
        )
        metrics = monitor.get_llm_metrics()
        assert metrics["total_calls"] >= 1
        assert metrics["total_tokens"] >= 300

    def test_log_api_request(self):
        monitor.log_api_request(
            endpoint="/test",
            method="GET",
            status_code=200,
            latency=0.1,
            success=True
        )
        metrics = monitor.get_api_metrics()
        assert metrics["total_requests"] >= 1
        assert metrics["success_rate"] >= 0

    def test_log_failed_task(self):
        monitor.log_failed_task(
            task_id="task-1",
            job_id="job-1",
            error_type="TestError",
            error_message="Test error message",
            trace_id="test-123"
        )
        tasks = monitor.get_failed_tasks()
        assert len(tasks) >= 1

    def test_get_system_status(self):
        status = monitor.get_system_status()
        assert "healthy" in status
        assert "timestamp" in status
        assert "agent_stats" in status
        assert "llm_metrics" in status
        assert "api_metrics" in status

    def test_get_agent_status(self):
        status = monitor.get_agent_status()
        assert isinstance(status, dict)


class TestEvaluator:
    def test_evaluator_singleton(self):
        from src.core.evaluator import Evaluator
        instance1 = Evaluator()
        instance2 = Evaluator()
        assert instance1 is instance2

    def test_log_evaluation(self):
        evaluator.log_evaluation(
            job_id="test-job-1",
            subject="math",
            total_score=85,
            max_score=100,
            questions_total=10,
            questions_correct=8,
            questions_incorrect=2,
            knowledge_points=["代数", "几何"],
            errors_found=["计算错误"],
            confidence=0.9
        )
        summary = evaluator.get_evaluation_summary(days=1)
        assert summary["total_evaluations"] >= 1

    def test_log_agent_performance(self):
        evaluator.log_agent_performance(
            agent_name="TestAgent",
            execution_time=5.0,
            success=True,
            job_id="test-job-1"
        )
        performance = evaluator.get_agent_performance()
        assert "TestAgent" in performance

    def test_generate_report(self):
        report = evaluator.generate_report(days=7)
        assert "report_id" in report
        assert "generated_at" in report
        assert "overall" in report
        assert "agent_performance" in report
        assert "insights" in report

    def test_get_evaluation_summary(self):
        summary = evaluator.get_evaluation_summary(days=7)
        assert "period" in summary
        assert "total_evaluations" in summary
        assert "avg_accuracy" in summary

    def test_get_agent_performance(self):
        performance = evaluator.get_agent_performance()
        assert isinstance(performance, dict)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
