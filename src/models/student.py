from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
import uuid


class StudentProfile(BaseModel):
    student_id: str
    name: Optional[str] = None
    grade: Optional[str] = None
    learning_style: Optional[str] = None
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    common_mistakes: Dict[str, List[str]] = Field(default_factory=dict)
    preferred_feedback_type: str = "文字"
    total_jobs_completed: int = 0
    average_score: Optional[float] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class Student(BaseModel):
    student_id: str = Field(default_factory=lambda: f"S-{uuid.uuid4().hex[:8].upper()}")
    name: Optional[str] = None
    profile: StudentProfile

    class Config:
        use_enum_values = True
