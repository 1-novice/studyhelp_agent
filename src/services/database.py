from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import Column, String, Text, DateTime, Float, Integer, JSON, Boolean, ForeignKey
from datetime import datetime
from typing import Optional
from src.core.logger import get_logger

logger = get_logger("database")

Base = declarative_base()

DATABASE_URL = "mysql+aiomysql://root:yln050906@localhost:3306/studyhelp"

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
    pool_recycle=3600
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)


class JobTable(Base):
    __tablename__ = "jobs"

    job_id = Column(String(100), primary_key=True)
    student_id = Column(String(50), nullable=False, index=True)
    subject = Column(String(50), nullable=False, index=True)
    grade = Column(String(20))
    job_type = Column(String(50))
    status = Column(String(30), nullable=False)
    file_path = Column(Text)
    file_type = Column(String(20))
    questions_data = Column(JSON)
    total_score = Column(Float)
    max_total_score = Column(Float)
    parsing_time = Column(Float)
    parsing_accuracy = Column(Float)
    error_message = Column(Text)
    pending_review_items = Column(JSON)
    job_metadata = Column(JSON)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class EvaluationTable(Base):
    __tablename__ = "evaluations"

    evaluation_id = Column(String(100), primary_key=True)
    job_id = Column(String(100), nullable=False, index=True)
    scores = Column(JSON)
    total_score = Column(Float)
    max_score = Column(Float)
    question_results = Column(JSON)
    error_analysis = Column(JSON)
    knowledge_gaps = Column(JSON)
    suggestions = Column(JSON)
    evaluation_time = Column(Float)
    model_used = Column(String(50))
    confidence = Column(Float)
    statistics = Column(JSON)
    log = Column(JSON)
    pending_review = Column(Boolean, default=False)
    review_notes = Column(Text)
    created_at = Column(DateTime, default=datetime.now)


class FeedbackTable(Base):
    __tablename__ = "feedbacks"

    feedback_id = Column(String(100), primary_key=True)
    job_id = Column(String(100), nullable=False, index=True)
    student_id = Column(String(50), nullable=False, index=True)
    feedback_type = Column(String(20))

    overall_comment = Column(Text)
    summary = Column(Text)
    text_content = Column(Text)
    text_length = Column(Integer)

    question_feedback = Column(JSON)
    improvement_suggestions = Column(JSON)
    practice_recommendations = Column(JSON)

    error_annotations = Column(JSON)
    visual_feedback_data = Column(JSON)
    voice_feedback_data = Column(JSON)

    student_profile_snapshot = Column(JSON)
    learning_style = Column(String(30))
    feedback_format = Column(String(20))

    voice_path = Column(String(200))
    generation_time = Column(Float)

    feedback_metadata = Column(JSON)
    created_at = Column(DateTime, default=datetime.now)


class StudentTable(Base):
    __tablename__ = "students"

    student_id = Column(String(50), primary_key=True)
    name = Column(String(100))
    grade = Column(String(20))
    learning_style = Column(String(30))
    strengths = Column(JSON)
    weaknesses = Column(JSON)
    common_mistakes = Column(JSON)
    preferred_feedback_type = Column(String(20))
    total_jobs_completed = Column(Integer, default=0)
    average_score = Column(Float)
    error_stats = Column(JSON)
    weak_knowledge = Column(JSON)
    student_metadata = Column(JSON)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class TraceLogTable(Base):
    __tablename__ = "trace_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    trace_id = Column(String(100), nullable=False, index=True)
    agent_name = Column(String(50))
    action = Column(String(100))
    status = Column(String(20))
    details = Column(JSON)
    created_at = Column(DateTime, default=datetime.now)


class EvaluationStatisticsTable(Base):
    __tablename__ = "evaluation_statistics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    evaluation_id = Column(String(100), ForeignKey('evaluations.evaluation_id'), nullable=False, index=True)
    total_questions = Column(Integer)
    correct_count = Column(Integer)
    error_count = Column(Integer)
    error_type_distribution = Column(JSON)
    knowledge_point_coverage = Column(JSON)
    created_at = Column(DateTime, default=datetime.now)


class AgentExecution(Base):
    __tablename__ = "agent_executions"
    
    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String(100), index=True)
    start_time = Column(DateTime)
    end_time = Column(DateTime)
    status = Column(String(50))
    duration = Column(Float)
    error = Column(Text)
    input_data = Column(JSON)
    output_data = Column(JSON)
    trace_id = Column(String(100), index=True)
    created_at = Column(DateTime, default=datetime.now)


class LLMCall(Base):
    __tablename__ = "llm_calls"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime)
    model = Column(String(100))
    prompt_tokens = Column(Integer)
    completion_tokens = Column(Integer)
    total_tokens = Column(Integer)
    latency = Column(Float)
    success = Column(Integer)
    error = Column(Text)
    trace_id = Column(String(100), index=True)
    created_at = Column(DateTime, default=datetime.now)


class APIRequest(Base):
    __tablename__ = "api_requests"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime)
    endpoint = Column(String(200))
    method = Column(String(10))
    status_code = Column(Integer)
    latency = Column(Float)
    success = Column(Integer)
    error = Column(Text)
    request_id = Column(String(100), index=True)
    created_at = Column(DateTime, default=datetime.now)


class FailedTask(Base):
    __tablename__ = "failed_tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(String(100), index=True)
    job_id = Column(String(100), index=True)
    error_type = Column(String(100))
    error_message = Column(Text)
    timestamp = Column(DateTime)
    trace_id = Column(String(100), index=True)
    created_at = Column(DateTime, default=datetime.now)


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created")


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
