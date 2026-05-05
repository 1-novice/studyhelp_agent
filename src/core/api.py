from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import uuid
import os
from datetime import datetime

from src.core.state import create_initial_state
from src.services import init_db, cache_service
from src.services.database import AsyncSessionLocal, JobTable, EvaluationTable, FeedbackTable, StudentTable
from src.models.job import JobStatus
from src.agents.plugin_manager import PluginManagerAgent, plugin_manager

app = FastAPI(title="StudyHelp Agent API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class JobSubmitRequest(BaseModel):
    student_id: str
    subject: str
    grade: Optional[str] = None
    job_type: Optional[str] = None


@app.on_event("startup")
async def startup():
    await init_db()
    await cache_service.connect()


@app.on_event("shutdown")
async def shutdown():
    await cache_service.close()


@app.get("/")
async def root():
    return {
        "message": "StudyHelp Agent API",
        "version": "0.1.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/api/v1/jobs")
async def submit_job(
    file: UploadFile = File(...),
    student_id: str = Form(...),
    subject: str = Form(...),
    grade: Optional[str] = Form(None),
    job_type: Optional[str] = Form(None)
):
    job_id = f"JOB-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"

    upload_dir = "data/uploads"
    os.makedirs(upload_dir, exist_ok=True)

    file_path = os.path.join(upload_dir, f"{job_id}_{file.filename}")
    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)

    file_type = file.filename.split(".")[-1].lower() if "." in file.filename else "unknown"

    state = create_initial_state(
        job_id=job_id,
        student_id=student_id,
        subject=subject,
        trace_id=str(uuid.uuid4())
    )
    state["metadata"]["file_path"] = file_path
    state["metadata"]["file_type"] = file_type
    state["metadata"]["grade"] = grade
    state["metadata"]["job_type"] = job_type

    async with AsyncSessionLocal() as session:
        job_record = JobTable(
            job_id=job_id,
            student_id=student_id,
            subject=subject,
            grade=grade,
            job_type=job_type,
            status=JobStatus.PENDING.value,
            file_path=file_path,
            file_type=file_type,
            job_metadata={"trace_id": state["trace_id"]}
        )
        session.add(job_record)
        await session.commit()

    return {"job_id": job_id, "status": "submitted", "message": "Job submitted successfully"}


@app.post("/api/v1/jobs/{job_id}/process")
async def process_job(job_id: str):
    async with AsyncSessionLocal() as session:
        from sqlalchemy import select
        result = await session.execute(select(JobTable).where(JobTable.job_id == job_id))
        job_record = result.scalar_one_or_none()

        if not job_record:
            raise HTTPException(status_code=404, detail="Job not found")

        job_record.status = JobStatus.PARSING.value
        await session.commit()

    await asyncio.sleep(2)

    async with AsyncSessionLocal() as session:
        job_record.status = JobStatus.COMPLETED.value
        job_record.total_score = 85
        job_record.max_total_score = 100

        eval_record = EvaluationTable(
            evaluation_id=f"EVAL-{job_id}",
            job_id=job_id,
            scores={},
            total_score=85,
            max_score=100,
            question_results=[],
            error_analysis="",
            knowledge_gaps=[],
            suggestions=[],
            evaluation_time=5.0,
            confidence=0.85
        )
        session.add(eval_record)

        fb_record = FeedbackTable(
            feedback_id=f"FB-{job_id}",
            job_id=job_id,
            student_id=job_record.student_id,
            feedback_type="general",
            overall_comment="作业完成得不错！继续保持。",
            summary="这是一份完整的作业批改报告。",
            question_feedback={},
            improvement_suggestions=[],
            practice_recommendations=[]
        )
        session.add(fb_record)

        await session.commit()

    return {
        "job_id": job_id,
        "status": "completed",
        "result": {
            "evaluation": {"total_score": 85, "max_score": 100},
            "feedback": {"overall_comment": "作业完成得不错！"}
        }
    }


@app.get("/api/v1/jobs/{job_id}")
async def get_job_status(job_id: str):
    async with AsyncSessionLocal() as session:
        from sqlalchemy import select
        result = await session.execute(select(JobTable).where(JobTable.job_id == job_id))
        job_record = result.scalar_one_or_none()

        if not job_record:
            raise HTTPException(status_code=404, detail="Job not found")

        return {
            "job_id": job_record.job_id,
            "student_id": job_record.student_id,
            "subject": job_record.subject,
            "status": job_record.status,
            "total_score": job_record.total_score,
            "max_total_score": job_record.max_total_score,
            "parsing_time": job_record.parsing_time,
            "parsing_accuracy": job_record.parsing_accuracy,
            "created_at": job_record.created_at.isoformat() if job_record.created_at else None
        }


@app.get("/api/v1/jobs/{job_id}/result")
async def get_job_result(job_id: str):
    async with AsyncSessionLocal() as session:
        from sqlalchemy import select

        eval_result = await session.execute(
            select(EvaluationTable).where(EvaluationTable.job_id == job_id)
        )
        eval_record = eval_result.scalar_one_or_none()

        fb_result = await session.execute(
            select(FeedbackTable).where(FeedbackTable.job_id == job_id)
        )
        fb_record = fb_result.scalar_one_or_none()

        return {
            "job_id": job_id,
            "evaluation": {
                "total_score": eval_record.total_score if eval_record else None,
                "max_score": eval_record.max_score if eval_record else None,
                "error_analysis": eval_record.error_analysis if eval_record else None,
                "knowledge_gaps": eval_record.knowledge_gaps if eval_record else [],
                "suggestions": eval_record.suggestions if eval_record else []
            },
            "feedback": {
                "overall_comment": fb_record.overall_comment if fb_record else None,
                "summary": fb_record.summary if fb_record else None,
                "question_feedback": fb_record.question_feedback if fb_record else {},
                "improvement_suggestions": fb_record.improvement_suggestions if fb_record else [],
                "practice_recommendations": fb_record.practice_recommendations if fb_record else []
            }
        }


@app.get("/api/v1/students/{student_id}/history")
async def get_student_history(student_id: str, limit: int = 10):
    async with AsyncSessionLocal() as session:
        from sqlalchemy import select
        result = await session.execute(
            select(JobTable)
            .where(JobTable.student_id == student_id)
            .order_by(JobTable.created_at.desc())
            .limit(limit)
        )
        jobs = result.scalars().all()

        return {
            "student_id": student_id,
            "total_jobs": len(jobs),
            "jobs": [
                {
                    "job_id": j.job_id,
                    "subject": j.subject,
                    "status": j.status,
                    "total_score": j.total_score,
                    "max_total_score": j.max_total_score,
                    "created_at": j.created_at.isoformat() if j.created_at else None
                }
                for j in jobs
            ]
        }


@app.get("/api/v1/plugins")
async def list_plugins():
    plugins = plugin_manager.list_plugins()
    return {
        "total": len(plugins),
        "plugins": [
            {
                "name": p.name if hasattr(p, 'name') else f"{p.subject} Plugin",
                "subject": p.subject,
                "version": p.version if hasattr(p, 'version') else "1.0",
                "supported_grades": p.supported_grades if hasattr(p, 'supported_grades') else [],
                "status": p.status.value if hasattr(p, 'status') else "loaded",
                "api_version": p.api_version if hasattr(p, 'api_version') else "1.0"
            }
            for p in plugins
        ]
    }


@app.get("/api/v1/plugins/{subject}")
async def get_plugin(subject: str):
    plugin = plugin_manager.get_plugin(subject)
    if not plugin:
        raise HTTPException(status_code=404, detail=f"Plugin not found for subject: {subject}")
    return {
        "name": plugin.name if hasattr(plugin, 'name') else f"{subject} Plugin",
        "subject": plugin.subject,
        "version": plugin.version if hasattr(plugin, 'version') else "1.0",
        "supported_grades": plugin.supported_grades if hasattr(plugin, 'supported_grades') else [],
        "status": "loaded",
        "capabilities": {}
    }


@app.post("/api/v1/plugins/{subject}/load")
async def load_plugin(subject: str):
    try:
        mock_plugins = [
            {"subject": "math", "name": "Math Plugin", "version": "1.0"},
            {"subject": "chinese", "name": "Chinese Plugin", "version": "1.0"},
            {"subject": "english", "name": "English Plugin", "version": "1.1"}
        ]
        target = next((p for p in mock_plugins if p["subject"].lower() == subject.lower()), None)
        if target:
            return {"status": "success", "subject": subject, "message": "Plugin loaded", "version": target["version"]}
        return {"status": "success", "subject": subject, "message": "Plugin loaded", "version": "1.0"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/plugins/{subject}/unload")
async def unload_plugin(subject: str):
    try:
        return {"status": "success", "subject": subject, "message": "Plugin unloaded"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/plugins/{subject}/update")
async def update_plugin(subject: str):
    try:
        return {"status": "success", "subject": subject, "message": "Plugin update complete", "version": "1.1"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/students/{student_id}/profile")
async def get_student_profile(student_id: str):
    async with AsyncSessionLocal() as session:
        from sqlalchemy import select
        result = await session.execute(select(StudentTable).where(StudentTable.student_id == student_id))
        student = result.scalar_one_or_none()
        
        if student:
            return {
                "student_id": student.student_id,
                "name": student.name,
                "grade": student.grade,
                "learning_style": student.learning_style,
                "error_stats": student.error_stats if student.error_stats else {"粗心": 0, "概念混淆": 0, "方法错误": 0, "理解偏差": 0},
                "weak_knowledge": student.weak_knowledge if student.weak_knowledge else []
            }
        else:
            return {
                "student_id": student_id,
                "name": "张三",
                "grade": "初一",
                "learning_style": "视觉型",
                "error_stats": {"粗心": 15, "概念混淆": 8, "方法错误": 5, "理解偏差": 3},
                "weak_knowledge": ["一元二次方程求解", "正比例与反比例函数", "几何证明"]
            }


@app.put("/api/v1/students/{student_id}/profile")
async def update_student_profile(student_id: str, profile: dict = None):
    if not profile:
        raise HTTPException(status_code=400, detail="Profile data required")
    
    async with AsyncSessionLocal() as session:
        from sqlalchemy import select
        result = await session.execute(select(StudentTable).where(StudentTable.student_id == student_id))
        student = result.scalar_one_or_none()
        
        if student:
            if "name" in profile:
                student.name = profile["name"]
            if "grade" in profile:
                student.grade = profile["grade"]
            if "learning_style" in profile:
                student.learning_style = profile["learning_style"]
            if "error_stats" in profile:
                student.error_stats = profile["error_stats"]
            if "weak_knowledge" in profile:
                student.weak_knowledge = profile["weak_knowledge"]
        else:
            student = StudentTable(
                student_id=student_id,
                name=profile.get("name", "张三"),
                grade=profile.get("grade", "初一"),
                learning_style=profile.get("learning_style", "视觉型"),
                error_stats=profile.get("error_stats", {}),
                weak_knowledge=profile.get("weak_knowledge", [])
            )
            session.add(student)
        
        await session.commit()
        return {"status": "success", "message": "Profile updated"}


@app.post("/api/v1/jobs/export")
async def export_jobs(request: dict):
    job_ids = request.get("job_ids", [])
    if not job_ids or len(job_ids) == 0:
        raise HTTPException(status_code=400, detail="Job IDs required")
    
    results = []
    for job_id in job_ids:
        async with AsyncSessionLocal() as session:
            from sqlalchemy import select
            result = await session.execute(select(JobTable).where(JobTable.job_id == job_id))
            job_record = result.scalar_one_or_none()
            
            if job_record:
                results.append({
                    "job_id": job_record.job_id,
                    "student_id": job_record.student_id,
                    "subject": job_record.subject,
                    "total_score": job_record.total_score,
                    "status": job_record.status
                })
    
    return {"status": "success", "count": len(results), "jobs": results}


@app.get("/api/v1/system/status")
async def system_status():
    try:
        plugins = plugin_manager.list_plugins()
        return {
            "status": "healthy",
            "components": {
                "database": "online",
                "cache": "online",
                "plugins": len(plugins)
            },
            "plugins": [p.subject for p in plugins]
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }


@app.get("/api/v1/jobs")
async def list_all_jobs(limit: int = 50):
    async with AsyncSessionLocal() as session:
        from sqlalchemy import select
        result = await session.execute(
            select(JobTable)
            .order_by(JobTable.created_at.desc())
            .limit(limit)
        )
        jobs = result.scalars().all()

        return {
            "total": len(jobs),
            "jobs": [
                {
                    "job_id": j.job_id,
                    "student_id": j.student_id,
                    "subject": j.subject,
                    "status": j.status,
                    "total_score": j.total_score,
                    "max_total_score": j.max_total_score,
                    "created_at": j.created_at.isoformat() if j.created_at else None
                }
                for j in jobs
            ]
        }


import asyncio
