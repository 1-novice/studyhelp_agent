from enum import Enum
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class AgentType(str, Enum):
    SYSTEM_COORDINATOR = "system_coordinator"
    JOB_PARSER = "job_parser"
    EVALUATOR = "evaluator"
    FEEDBACK_GENERATOR = "feedback_generator"
    PLUGIN_MANAGER = "plugin_manager"


class AgentRequest(BaseModel):
    agent_type: AgentType
    job_id: str
    student_id: str
    subject: str
    action: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    context: Dict[str, Any] = Field(default_factory=dict)
    callback_url: Optional[str] = None


class AgentResponse(BaseModel):
    agent_type: AgentType
    success: bool
    job_id: str
    data: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None
    execution_time: float = 0.0
    logs: List[str] = Field(default_factory=list)
