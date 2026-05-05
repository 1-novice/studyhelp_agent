from typing import TypedDict, Optional, List, Dict, Any
from datetime import datetime
from src.models.job import Job, JobStatus
from src.models.student import Student, StudentProfile
from src.models.evaluation import EvaluationResult
from src.models.feedback import Feedback


class SystemState(TypedDict):
    job_id: str
    student_id: str
    subject: str
    status: str
    job: Optional[Job]
    student: Optional[Student]
    evaluation: Optional[EvaluationResult]
    feedback: Optional[Feedback]
    error: Optional[str]
    current_agent: Optional[str]
    logs: List[str]
    metadata: Dict[str, Any]
    trace_id: str
    created_at: str
    updated_at: str


def create_initial_state(
    job_id: str,
    student_id: str,
    subject: str,
    trace_id: str
) -> SystemState:
    return SystemState(
        job_id=job_id,
        student_id=student_id,
        subject=subject,
        status=JobStatus.PENDING.value,
        job=None,
        student=None,
        evaluation=None,
        feedback=None,
        error=None,
        current_agent=None,
        logs=[],
        metadata={},
        trace_id=trace_id,
        created_at=datetime.now().isoformat(),
        updated_at=datetime.now().isoformat()
    )


def update_state(state: SystemState, **kwargs) -> SystemState:
    state.update(kwargs)
    state["updated_at"] = datetime.now().isoformat()
    return state
