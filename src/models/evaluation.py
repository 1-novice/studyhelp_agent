from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class ScoreDimension(str, Enum):
    ACCURACY = "准确性"
    COMPLETENESS = "完整性"
    STANDARDIZATION = "规范性"
    CREATIVITY = "创新性"
    LOGIC = "逻辑性"
    EXPRESSION = "表达力"


class ErrorType(str, Enum):
    CARELESS = "粗心"
    CONCEPT = "概念错误"
    METHOD = "方法错误"
    UNDERSTANDING = "理解偏差"
    CALCULATION = "计算错误"
    READING = "审题错误"
    UNKNOWN = "未知错误"


class ErrorLocation(BaseModel):
    question_id: str
    line_number: Optional[int] = None
    position_description: Optional[str] = None
    error_content: Optional[str] = None


class ErrorAnalysis(BaseModel):
    question_id: str
    error_type: ErrorType
    error_location: Optional[ErrorLocation] = None
    description: str
    root_cause: str
    related_knowledge_points: List[str] = Field(default_factory=list)
    suggestion: str
    severity: str = Field(default="medium", description="low/medium/high")


class QuestionResult(BaseModel):
    question_id: str
    question_type: str
    is_correct: bool
    is_subjective: bool
    score: float
    max_score: float
    partial_credit: bool = False
    step_scores: Optional[Dict[str, float]] = None
    analysis: str
    error_type: Optional[ErrorType] = None
    knowledge_points: List[str] = Field(default_factory=list)
    error_analysis: Optional[ErrorAnalysis] = None


class EvaluationStatistics(BaseModel):
    total_questions: int
    correct_count: int
    error_count: int
    error_type_distribution: Dict[ErrorType, int] = Field(default_factory=dict)
    knowledge_point_coverage: List[str] = Field(default_factory=list)


class EvaluationLog(BaseModel):
    evaluation_id: str
    job_id: str
    start_time: datetime
    end_time: datetime
    duration: float
    scoring_rules_used: Dict[str, Any] = Field(default_factory=dict)
    model_used: Optional[str] = None
    confidence: float
    statistics: EvaluationStatistics
    reviewer: Optional[str] = None
    review_timestamp: Optional[datetime] = None
    is_reviewed: bool = False


class EvaluationResult(BaseModel):
    job_id: str
    evaluation_id: str = Field(default_factory=lambda: f"EVT-{datetime.now().strftime('%Y%m%d%H%M%S')}")
    scores: Dict[ScoreDimension, float] = Field(default_factory=dict)
    total_score: float
    max_score: float
    question_results: List[QuestionResult] = Field(default_factory=list)
    error_analysis: List[ErrorAnalysis] = Field(default_factory=list)
    knowledge_gaps: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)
    evaluated_at: datetime = Field(default_factory=datetime.now)
    evaluation_time: float = 0.0
    model_used: Optional[str] = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    statistics: Optional[EvaluationStatistics] = None
    log: Optional[EvaluationLog] = None
    pending_review: bool = False
    review_notes: Optional[str] = None

    class Config:
        use_enum_values = True
