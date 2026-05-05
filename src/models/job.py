from enum import Enum
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field
import uuid


class JobStatus(str, Enum):
    PENDING = "pending"
    PARSING = "parsing"
    PARSED = "parsed"
    EVALUATING = "evaluating"
    EVALUATED = "evaluated"
    FEEDBACK_GENERATING = "feedback_generating"
    COMPLETED = "completed"
    FAILED = "failed"
    PENDING_REVIEW = "pending_review"


class QuestionType(str, Enum):
    CHOICE = "选择题"
    FILL_BLANK = "填空题"
    TRUE_FALSE = "判断题"
    SHORT_ANSWER = "简答题"
    CALCULATION = "计算题"
    PROOF = "证明题"
    ESSAY = "论述题"
    TRANSLATION = "翻译题"
    LISTENING = "听力题"


class Question(BaseModel):
    question_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    type: QuestionType
    content: str
    options: Optional[Dict[str, str]] = None
    correct_answer: Optional[str] = None
    student_answer: Optional[str] = None
    answer_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    is_correct: Optional[bool] = None
    score: Optional[float] = None
    max_score: float = Field(default=10.0)
    analysis: Optional[str] = None
    knowledge_points: List[str] = Field(default_factory=list)
    difficulty: Optional[str] = None
    pending_review: bool = False
    original_image_path: Optional[str] = None
    formula_detected: bool = False
    formula_latex: Optional[str] = None


class Job(BaseModel):
    job_id: str = Field(default_factory=lambda: f"JOB-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}")
    student_id: str
    subject: str
    grade: Optional[str] = None
    job_type: Optional[str] = None
    status: JobStatus = JobStatus.PENDING
    file_path: Optional[str] = None
    file_type: Optional[str] = None
    questions: List[Question] = Field(default_factory=list)
    total_score: Optional[float] = None
    max_total_score: Optional[float] = None
    parsing_time: Optional[float] = None
    parsing_accuracy: Optional[float] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    error_message: Optional[str] = None
    pending_review_items: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        use_enum_values = True
