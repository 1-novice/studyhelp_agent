import pytest
from datetime import datetime
from src.models.job import Job, JobStatus, Question, QuestionType
from src.models.student import Student, StudentProfile
from src.models.evaluation import EvaluationResult, ScoreDimension
from src.models.feedback import Feedback, FeedbackType
from src.core.state import create_initial_state, update_state, SystemState


class TestJobModel:
    def test_job_creation(self):
        job = Job(
            job_id="TEST-001",
            student_id="S001",
            subject="数学",
            status=JobStatus.PENDING
        )
        assert job.job_id == "TEST-001"
        assert job.student_id == "S001"
        assert job.subject == "数学"
        assert job.status == JobStatus.PENDING

    def test_job_with_questions(self):
        questions = [
            Question(
                question_id="Q001",
                type=QuestionType.CHOICE,
                content="1+1=?",
                options={"A": "1", "B": "2", "C": "3"},
                student_answer="B",
                answer_confidence=0.95
            ),
            Question(
                question_id="Q002",
                type=QuestionType.FILL_BLANK,
                content="2+2=__",
                student_answer="4",
                answer_confidence=0.90
            )
        ]
        job = Job(
            job_id="TEST-002",
            student_id="S001",
            subject="数学",
            questions=questions
        )
        assert len(job.questions) == 2
        assert job.questions[0].type == QuestionType.CHOICE


class TestStudentModel:
    def test_student_creation(self):
        profile = StudentProfile(
            student_id="S001",
            name="张三",
            grade="初一",
            learning_style="视觉型",
            strengths=["数学", "逻辑思维"],
            weaknesses=["英语听力"]
        )
        student = Student(student_id="S001", name="张三", profile=profile)
        assert student.student_id == "S001"
        assert student.profile.learning_style == "视觉型"


class TestEvaluationResult:
    def test_evaluation_creation(self):
        evaluation = EvaluationResult(
            job_id="TEST-001",
            total_score=85.0,
            max_score=100.0,
            scores={
                ScoreDimension.ACCURACY: 90.0,
                ScoreDimension.COMPLETENESS: 80.0,
                ScoreDimension.STANDARDIZATION: 85.0
            }
        )
        assert evaluation.total_score == 85.0
        assert evaluation.scores[ScoreDimension.ACCURACY] == 90.0


class TestFeedback:
    def test_feedback_creation(self):
        feedback = Feedback(
            job_id="TEST-001",
            student_id="S001",
            feedback_type=FeedbackType.TEXT,
            content="作业完成得很好，继续保持！",
            summary="表现优秀"
        )
        assert feedback.feedback_type == FeedbackType.TEXT
        assert "优秀" in feedback.summary


class TestSystemState:
    def test_create_initial_state(self):
        state = create_initial_state(
            job_id="TEST-001",
            student_id="S001",
            subject="数学",
            trace_id="trace-001"
        )
        assert state["job_id"] == "TEST-001"
        assert state["student_id"] == "S001"
        assert state["status"] == JobStatus.PENDING.value
        assert state["trace_id"] == "trace-001"

    def test_update_state(self):
        state = create_initial_state(
            job_id="TEST-001",
            student_id="S001",
            subject="数学",
            trace_id="trace-001"
        )
        updated = update_state(
            state,
            status=JobStatus.PARSED.value,
            metadata={"test_key": "test_value"}
        )
        assert updated["status"] == JobStatus.PARSED.value
        assert updated["metadata"]["test_key"] == "test_value"
