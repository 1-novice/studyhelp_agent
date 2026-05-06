from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime
from src.core.config import settings
from typing import Optional

DATABASE_URL = f"mysql+pymysql://{settings.MYSQL_USER}:{settings.MYSQL_PASSWORD}@{settings.MYSQL_HOST}:{settings.MYSQL_PORT}/{settings.MYSQL_DB}"

engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=300)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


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


class EvaluationRecord(Base):
    __tablename__ = "evaluations"
    
    id = Column(Integer, primary_key=True, index=True)
    total_jobs = Column(Integer)
    accuracy = Column(Float)
    error_detection_rate = Column(Float)
    knowledge_match_rate = Column(Float)
    created_at = Column(DateTime, default=datetime.now)


class AgentPerformance(Base):
    __tablename__ = "agent_performance"
    
    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String(100), index=True)
    avg_duration = Column(Float)
    success_rate = Column(Float)
    timeout_count = Column(Integer)
    total_executions = Column(Integer)
    created_at = Column(DateTime, default=datetime.now)


def get_db() -> Session:
    try:
        db = SessionLocal()
        yield db
    except Exception as e:
        print(f"Database connection failed: {e}")
        yield None
    finally:
        try:
            db.close()
        except:
            pass


def init_db():
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    init_db()
    print("Database tables created successfully!")
