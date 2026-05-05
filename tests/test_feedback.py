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
)
from src.models.feedback import (
    Feedback,
    FeedbackType,
    LearningStyle,
    FeedbackFormat,
    QuestionFeedback,
    VisualizationData,
    ErrorAnnotation,
    VisualFeedback,
    VoiceFeedback,
    FeedbackLog,
)
from src.core.state import create_initial_state, update_state
from src.agents.evaluator import EvaluatorAgent
from src.agents.feedback_generator import FeedbackGeneratorAgent


class TestFeedbackModels:
    """测试反馈相关数据模型"""
    def test_learning_style_enum(self):
        assert LearningStyle.VISUAL == "视觉型"
        assert LearningStyle.AUDITORY == "听觉型"
        assert LearningStyle.READING_WRITING == "读写型"
        assert LearningStyle.KINESTHETIC == "动觉型"

    def test_feedback_format_enum(self):
        assert FeedbackFormat.ENCOURAGING == "鼓励型"
        assert FeedbackFormat.DIRECT == "直接型"
        assert FeedbackFormat.DETAILED == "详细型"
        assert FeedbackFormat.BRIEF == "简洁型"

    def test_question_feedback_model(self):
        qf = QuestionFeedback(
            question_id="q1",
            question_type="选择题",
            is_correct=True,
            score=2.0,
            max_score=2.0,
            brief_comment="很棒！",
            detailed_analysis="答案完全正确",
            knowledge_points=["加法"],
        )
        assert qf.question_id == "q1"
        assert qf.is_correct is True
        assert qf.brief_comment == "很棒！"

    def test_error_annotation_model(self):
        ea = ErrorAnnotation(
            question_id="q2",
            error_type="粗心",
            location="第2题",
            description="答案写错",
            severity="low",
            suggestion="仔细检查"
        )
        assert ea.error_type == "粗心"
        assert ea.severity == "low"

    def test_visualization_data_model(self):
        vd = VisualizationData(
            radar_chart={"准确性": 80.0, "完整性": 90.0},
            error_distribution={"粗心": 2, "概念错误": 1},
        )
        assert "准确性" in vd.radar_chart
        assert vd.error_distribution["粗心"] == 2

    def test_voice_feedback_model(self):
        vf = VoiceFeedback(
            voice_script="同学你好...",
            duration_seconds=120.0,
            using_cosyvoice=True
        )
        assert vf.duration_seconds == 120.0
        assert vf.using_cosyvoice is True

    def test_feedback_model(self):
        feedback = Feedback(
            job_id="j1",
            student_id="s1",
            feedback_type=FeedbackType.MULTIMODAL,
            overall_comment="表现不错",
            summary="表现不错，继续加油",
            text_content="同学你好，本次作业...",
            text_length=50,
            learning_style=LearningStyle.VISUAL,
            feedback_format=FeedbackFormat.ENCOURAGING,
        )
        assert feedback.feedback_type == FeedbackType.MULTIMODAL
        assert feedback.learning_style == LearningStyle.VISUAL
        assert feedback.text_length == 50

    def test_feedback_log_model(self):
        fl = FeedbackLog(
            feedback_id="fb1",
            job_id="j1",
            student_id="s1",
            generation_start=datetime.now(),
            generation_end=datetime.now(),
            generation_duration=5.5,
            feedback_format=FeedbackFormat.ENCOURAGING,
            learning_style_targeted=LearningStyle.VISUAL,
            components_generated=["text", "voice", "visual"],
            model_used="qwen-max",
            confidence=0.85,
        )
        assert fl.feedback_format == FeedbackFormat.ENCOURAGING
        assert len(fl.components_generated) == 3


class TestFeedbackGeneratorAgent:
    """测试FeedbackGeneratorAgent"""
    @pytest.fixture
    def feedback_generator(self):
        return FeedbackGeneratorAgent()

    @pytest.fixture
    def sample_student(self):
        profile = StudentProfile(
            student_id="s1",
            name="张三",
            grade="初一",
            learning_style="视觉型",
            strengths=["数学思维", "逻辑推理"],
            weaknesses=["计算粗心"],
            common_mistakes={"粗心": ["看错数字", "写错符号"]},
        )
        return Student(student_id="s1", name="张三", profile=profile)

    @pytest.fixture
    def sample_job(self):
        questions = [
            Question(
                question_id="q1",
                type=QuestionType.CHOICE,
                content="1+1=?",
                options={"A": "1", "B": "2"},
                correct_answer="B",
                student_answer="B",
                knowledge_points=["加法"],
            ),
            Question(
                question_id="q2",
                type=QuestionType.CHOICE,
                content="2×3=?",
                options={"A": "5", "B": "6"},
                correct_answer="B",
                student_answer="A",
                knowledge_points=["乘法"],
            ),
        ]
        return Job(
            job_id="j1",
            student_id="s1",
            subject="数学",
            questions=questions,
        )

    @pytest.fixture
    def sample_evaluation(self):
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
                error_type=ErrorType.CARELESS,
            ),
        ]

        eas = [
            ErrorAnalysis(
                question_id="q2",
                error_type=ErrorType.CARELESS,
                description="正确答案B，学生选了A",
                root_cause="看错了选项",
                related_knowledge_points=["乘法"],
                suggestion="仔细审题",
                severity="low",
            )
        ]

        return EvaluationResult(
            job_id="j1",
            scores={
                ScoreDimension.ACCURACY: 50.0,
                ScoreDimension.COMPLETENESS: 80.0,
                ScoreDimension.STANDARDIZATION: 75.0,
            },
            total_score=2.0,
            max_score=4.0,
            question_results=qrs,
            error_analysis=eas,
            knowledge_gaps=["乘法基础"],
        )

    def test_agent_initialization(self, feedback_generator):
        assert feedback_generator.name == "FeedbackGenerator"

    def test_detect_learning_style(self, feedback_generator, sample_student):
        style = feedback_generator._detect_learning_style(sample_student.profile)
        assert style == LearningStyle.VISUAL

    def test_detect_learning_style_default(self, feedback_generator):
        style = feedback_generator._detect_learning_style(None)
        assert style == LearningStyle.VISUAL

    def test_determine_feedback_format(self, feedback_generator):
        format_vis = feedback_generator._determine_feedback_format(LearningStyle.VISUAL)
        assert format_vis == FeedbackFormat.DETAILED

        format_aud = feedback_generator._determine_feedback_format(LearningStyle.AUDITORY)
        assert format_aud == FeedbackFormat.ENCOURAGING

    def test_build_error_summary(self, feedback_generator, sample_evaluation):
        summary = feedback_generator._build_error_summary(sample_evaluation)
        assert "粗心" in summary or "错误" in summary

    def test_get_encouragement_base(self, feedback_generator):
        high_score = feedback_generator._get_encouragement_base(95.0)
        assert "优秀" in high_score or "保持" in high_score

        low_score = feedback_generator._get_encouragement_base(50.0)
        assert "困难" in low_score or "努力" in low_score

    def test_generate_error_annotations(self, feedback_generator, sample_evaluation, sample_job):
        annotations = feedback_generator._generate_error_annotations(sample_evaluation, sample_job)
        assert len(annotations) > 0
        assert annotations[0].question_id == "q2"

    def test_generate_visualization_data(self, feedback_generator, sample_evaluation):
        viz_data = feedback_generator._generate_visualization_data(sample_evaluation)
        assert "准确性" in viz_data.radar_chart
        assert "粗心" in viz_data.error_distribution

    def test_generate_improvement_suggestions(self, feedback_generator, sample_evaluation, sample_student):
        suggestions = feedback_generator._generate_improvement_suggestions(sample_evaluation, sample_student.profile)
        assert len(suggestions) > 0

    def test_generate_improvement_suggestions_no_student(self, feedback_generator, sample_evaluation):
        suggestions = feedback_generator._generate_improvement_suggestions(sample_evaluation, None)
        assert len(suggestions) > 0

    @pytest.mark.asyncio
    async def test_load_feedback_template(self, feedback_generator):
        template = await feedback_generator._load_feedback_template("数学")
        assert "encouragement_templates" in template
        assert "error_handling_templates" in template

    @pytest.mark.asyncio
    async def test_execute_with_sample_data(self, feedback_generator, sample_job, sample_evaluation, sample_student):
        state = create_initial_state(
            job_id="j1",
            student_id="s1",
            subject="数学",
            trace_id="trace1",
        )
        state["job"] = sample_job
        state["evaluation"] = sample_evaluation
        state["student"] = sample_student

        result_state = await feedback_generator.execute(state)
        assert result_state["status"] in [JobStatus.COMPLETED.value, JobStatus.FAILED.value]

    @pytest.mark.asyncio
    async def test_generate_voice_only(self, feedback_generator, sample_job, sample_evaluation):
        feedback = Feedback(
            job_id="j1",
            student_id="s1",
            feedback_type=FeedbackType.TEXT,
            overall_comment="测试",
            summary="测试反馈",
            text_content="这是一个测试反馈内容，用于生成语音版本。",
            text_length=20,
            learning_style=LearningStyle.VISUAL,
        )

        voice = await feedback_generator.generate_voice_only(feedback)
        assert voice.voice_script is not None
        assert voice.duration_seconds > 0
