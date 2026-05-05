import pytest
from datetime import datetime
from src.models.job import Job, JobStatus, Question, QuestionType
from src.models.student import Student, StudentProfile
from src.models.evaluation import (
    EvaluationResult,
    ScoreDimension,
    ErrorType,
    ErrorLocation,
    ErrorAnalysis,
    QuestionResult,
    EvaluationStatistics,
    EvaluationLog,
)
from src.core.state import create_initial_state, update_state, SystemState
from src.agents.evaluator import EvaluatorAgent


class TestEvaluationModels:
    """测试评价相关数据模型"""
    def test_error_type_enum(self):
        assert ErrorType.CARELESS == "粗心"
        assert ErrorType.CONCEPT == "概念错误"
        assert ErrorType.METHOD == "方法错误"
        assert ErrorType.UNDERSTANDING == "理解偏差"
        assert ErrorType.CALCULATION == "计算错误"
        assert ErrorType.READING == "审题错误"

    def test_error_location_model(self):
        loc = ErrorLocation(
            question_id="q1",
            line_number=2,
            position_description="第二行中间",
            error_content="2+3=6",
        )
        assert loc.question_id == "q1"
        assert loc.line_number == 2
        assert loc.error_content == "2+3=6"

    def test_error_analysis_model(self):
        ea = ErrorAnalysis(
            question_id="q1",
            error_type=ErrorType.CARELESS,
            description="答案应为5，学生答案是6",
            root_cause="计算错误",
            related_knowledge_points=["加法"],
            suggestion="注意计算准确性",
        )
        assert ea.error_type == ErrorType.CARELESS
        assert "计算" in ea.description

    def test_question_result_model(self):
        qr = QuestionResult(
            question_id="q1",
            question_type=QuestionType.CHOICE,
            is_correct=True,
            is_subjective=False,
            score=2.0,
            max_score=2.0,
            analysis="回答正确",
        )
        assert qr.question_id == "q1"
        assert qr.is_correct is True
        assert qr.score == 2.0

    def test_evaluation_statistics_model(self):
        stats = EvaluationStatistics(
            total_questions=10,
            correct_count=7,
            error_count=3,
            knowledge_point_coverage=["知识点1", "知识点2"],
        )
        assert stats.total_questions == 10
        assert stats.correct_count == 7
        assert len(stats.knowledge_point_coverage) == 2

    def test_evaluation_log_model(self):
        stats = EvaluationStatistics(
            total_questions=5, correct_count=4, error_count=1
        )
        log = EvaluationLog(
            evaluation_id="e1",
            job_id="j1",
            start_time=datetime.now(),
            end_time=datetime.now(),
            duration=5.5,
            scoring_rules_used={},
            statistics=stats,
        )
        assert log.job_id == "j1"
        assert log.duration == 5.5
        assert log.is_reviewed is False

    def test_evaluation_result_model(self):
        qrs = [
            QuestionResult(
                question_id="q1",
                question_type=QuestionType.CHOICE,
                is_correct=True,
                is_subjective=False,
                score=2.0,
                max_score=2.0,
                analysis="正确",
            ),
            QuestionResult(
                question_id="q2",
                question_type=QuestionType.CHOICE,
                is_correct=False,
                is_subjective=False,
                score=0.0,
                max_score=2.0,
                analysis="错误",
            ),
        ]
        eval_result = EvaluationResult(
            job_id="j1",
            scores={
                ScoreDimension.ACCURACY: 50.0},
            total_score=2.0,
            max_score=4.0,
            question_results=qrs,
        )
        assert eval_result.job_id == "j1"
        assert eval_result.total_score == 2.0
        assert eval_result.scores[ScoreDimension.ACCURACY] == 50.0


class TestEvaluatorAgent:
    """测试EvaluatorAgent单元测试"""
    @pytest.fixture
    def evaluator(self):
        return EvaluatorAgent()

    @pytest.fixture
    def sample_job(self):
        questions = [
            Question(
                question_id="q1",
                type=QuestionType.CHOICE,
                content="1+1=?",
                options={"A": "1", "B": "2", "C": "3", "D": "4"},
                correct_answer="B",
                student_answer="B",
                knowledge_points=["加法"],
            ),
            Question(
                question_id="q2",
                type=QuestionType.CHOICE,
                content="2+2=?",
                options={"A": "3", "B": "4", "C": "5", "D": "6"},
                correct_answer="B",
                student_answer="A",
                knowledge_points=["加法"],
            ),
        ]
        return Job(
            job_id="j1",
            student_id="s1",
            subject="数学",
            questions=questions,
        )

    def test_agent_initialization(self, evaluator):
        assert evaluator.name == "Evaluator"
        assert len(evaluator.objective_question_types) > 0
        assert len(evaluator.subjective_question_types) > 0

    def test_is_subjective_question(self, evaluator):
        assert evaluator._is_subjective_question(QuestionType.CHOICE) is False
        assert evaluator._is_subjective_question(QuestionType.ESSAY) is True
        assert evaluator._is_subjective_question(QuestionType.CALCULATION) is True

    def test_check_objective_answer(self, evaluator):
        correct_q = Question(
            question_id="q1",
            type=QuestionType.CHOICE,
            content="1+1=?",
            correct_answer="B",
            student_answer="B",
        )
        assert evaluator._check_objective_answer(correct_q) is True

        wrong_q = Question(
            question_id="q2",
            type=QuestionType.CHOICE,
            content="2+2=?",
            correct_answer="B",
            student_answer="A",
        )
        assert evaluator._check_objective_answer(wrong_q) is False

    @pytest.mark.asyncio
    async def test_determine_error_type(self, evaluator):
        q = Question(
            question_id="q1",
            type=QuestionType.CHOICE,
            content="2+2=?",
            correct_answer="4",
            student_answer="5",
        )
        error_type = await evaluator._determine_error_type(q)
        assert error_type is not None

    def test_generate_suggestion_for_error(self, evaluator):
        q = Question(
            question_id="q1",
            type=QuestionType.CHOICE,
            content="1+1=?",
        )
        suggestion = evaluator._generate_suggestion_for_error(ErrorType.CARELESS, q)
        assert "仔细" in suggestion

    def test_generate_overall_suggestions(self, evaluator):
        qrs = [
            QuestionResult(
                question_id="q1",
                question_type=QuestionType.CHOICE,
                is_correct=True,
                is_subjective=False,
                score=2.0,
                max_score=2.0,
                analysis="正确",
            ),
            QuestionResult(
                question_id="q2",
                question_type=QuestionType.CHOICE,
                is_correct=False,
                is_subjective=False,
                score=0.0,
                max_score=2.0,
                analysis="错误",
            ),
        ]
        eas = [
            ErrorAnalysis(
                question_id="q2",
                error_type=ErrorType.CARELESS,
                description="错误",
                root_cause="粗心",
                related_knowledge_points=["知识点1"],
                suggestion="建议",
            )
        ]
        suggestions = evaluator._generate_overall_suggestions(qrs, eas)
        assert len(suggestions) > 0

    @pytest.mark.asyncio
    async def test_load_scoring_rules(self, evaluator):
        rules = await evaluator._load_scoring_rules("数学")
        assert "dimensions" in rules
        assert "question_type_scores" in rules
        assert ScoreDimension.ACCURACY in rules["dimensions"]

    @pytest.mark.asyncio
    async def test_evaluate_objective_question(self, evaluator):
        q = Question(
            question_id="q1",
            type=QuestionType.CHOICE,
            content="1+1=?",
            options={"A": "1", "B": "2"},
            correct_answer="B",
            student_answer="B",
            max_score=2.0,
        )
        rules = await evaluator._load_scoring_rules("数学")
        result = await evaluator._evaluate_objective_question(q, rules)
        assert result.is_correct is True
        assert result.score == 2.0
        assert result.max_score == 2.0

    @pytest.mark.asyncio
    async def test_execute_with_sample_job(self, evaluator, sample_job):
        state = create_initial_state(
            job_id="j1",
            student_id="s1",
            subject="数学",
            trace_id="trace1",
        )
        state["job"] = sample_job

        result_state = await evaluator.execute(state)
        assert result_state["status"] in [
            JobStatus.EVALUATED.value,
            JobStatus.FAILED.value,
        ]
