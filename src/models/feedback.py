from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class FeedbackType(str, Enum):
    TEXT = "文字"
    VOICE = "语音"
    MULTIMODAL = "多模态"


class LearningStyle(str, Enum):
    VISUAL = "视觉型"
    AUDITORY = "听觉型"
    READING_WRITING = "读写型"
    KINESTHETIC = "动觉型"


class FeedbackFormat(str, Enum):
    ENCOURAGING = "鼓励型"
    DIRECT = "直接型"
    DETAILED = "详细型"
    BRIEF = "简洁型"


class QuestionFeedback(BaseModel):
    question_id: str
    question_type: str
    is_correct: bool
    score: float
    max_score: float
    brief_comment: str
    detailed_analysis: Optional[str] = None
    error_type: Optional[str] = None
    error_description: Optional[str] = None
    improvement_suggestion: Optional[str] = None
    knowledge_points: List[str] = Field(default_factory=list)


class VisualizationData(BaseModel):
    radar_chart: Dict[str, float]
    error_distribution: Dict[str, int]
    score_progression: Optional[List[float]] = None
    knowledge_coverage: Optional[Dict[str, float]] = None


class ErrorAnnotation(BaseModel):
    question_id: str
    error_type: str
    location: str
    description: str
    severity: str
    suggestion: str


class VisualFeedback(BaseModel):
    error_annotations: List[ErrorAnnotation] = Field(default_factory=list)
    radar_chart_path: Optional[str] = None
    radar_chart_data: Optional[VisualizationData] = None
    error_distribution_chart_path: Optional[str] = None
    summary_image_path: Optional[str] = None


class VoiceFeedback(BaseModel):
    voice_script: str
    voice_path: Optional[str] = None
    duration_seconds: Optional[float] = None
    using_cosyvoice: bool = False


class FeedbackLog(BaseModel):
    feedback_id: str
    job_id: str
    student_id: str
    generation_start: datetime
    generation_end: datetime
    generation_duration: float
    feedback_format: FeedbackFormat
    learning_style_targeted: Optional[LearningStyle] = None
    components_generated: List[str] = Field(default_factory=list)
    model_used: Optional[str] = None
    confidence: float


class Feedback(BaseModel):
    feedback_id: str = Field(default_factory=lambda: f"FB-{datetime.now().strftime('%Y%m%d%H%M%S')}")
    job_id: str
    student_id: str
    feedback_type: FeedbackType = FeedbackType.MULTIMODAL

    overall_comment: str
    summary: str

    text_content: str
    text_length: int = 0

    question_feedback: List[QuestionFeedback] = Field(default_factory=list)

    improvement_suggestions: List[str] = Field(default_factory=list)
    practice_recommendations: List[Dict] = Field(default_factory=list)

    error_annotations: List[ErrorAnnotation] = Field(default_factory=list)
    visual_feedback: Optional[VisualFeedback] = None
    voice_feedback: Optional[VoiceFeedback] = None

    student_profile_snapshot: Optional[Dict] = None

    learning_style: Optional[LearningStyle] = None
    feedback_format: FeedbackFormat = FeedbackFormat.ENCOURAGING

    created_at: datetime = Field(default_factory=datetime.now)
    generation_time: float = 0.0
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        use_enum_values = True
