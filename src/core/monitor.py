import json
import os
import asyncio
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from threading import Lock
from sqlalchemy import select
from src.core.config import settings
from src.services.database import get_db, AgentExecution, LLMCall, APIRequest, FailedTask

def run_async(coro):
    try:
        loop = asyncio.get_running_loop()
        return asyncio.ensure_future(coro)
    except RuntimeError:
        return asyncio.run(coro)


@dataclass
class AgentExecutionRecord:
    agent_name: str
    start_time: datetime
    end_time: Optional[datetime] = None
    status: str = "running"
    duration: Optional[float] = None
    error: Optional[str] = None
    input_data: Optional[Dict] = None
    output_data: Optional[Dict] = None
    trace_id: Optional[str] = None

    def complete(self, status: str = "completed", error: Optional[str] = None, output_data: Optional[Dict] = None):
        self.end_time = datetime.now()
        self.status = status
        self.error = error
        self.output_data = output_data
        if self.start_time and self.end_time:
            self.duration = (self.end_time - self.start_time).total_seconds()


@dataclass
class LLMCallRecord:
    timestamp: datetime
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency: float
    success: bool
    error: Optional[str] = None
    trace_id: Optional[str] = None


@dataclass
class APIRequestRecord:
    timestamp: datetime
    endpoint: str
    method: str
    status_code: int
    latency: float
    success: bool
    error: Optional[str] = None
    request_id: Optional[str] = None


@dataclass
class FailedTaskRecord:
    task_id: str
    job_id: str
    error_type: str
    error_message: str
    timestamp: datetime
    trace_id: Optional[str] = None


class Monitor:
    _instance = None
    _lock = Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        self.agent_records: List[AgentExecutionRecord] = []
        self.llm_records: List[LLMCallRecord] = []
        self.api_records: List[APIRequestRecord] = []
        self.failed_tasks: List[FailedTaskRecord] = []
        self._lock = Lock()

    def log_agent_start(self, agent_name: str, trace_id: Optional[str] = None, input_data: Optional[Dict] = None) -> AgentExecutionRecord:
        record = AgentExecutionRecord(
            agent_name=agent_name,
            start_time=datetime.now(),
            trace_id=trace_id,
            input_data=input_data
        )
        with self._lock:
            self.agent_records.append(record)
        return record

    def log_agent_end(self, record: AgentExecutionRecord, status: str = "completed", error: Optional[str] = None, output_data: Optional[Dict] = None):
        record.complete(status, error, output_data)
        self._save_agent_to_db(record)

    def _save_agent_to_db(self, record: AgentExecutionRecord):
        try:
            async def save():
                async for db in get_db():
                    db_record = AgentExecution(
                        agent_name=record.agent_name,
                        start_time=record.start_time,
                        end_time=record.end_time,
                        status=record.status,
                        duration=record.duration,
                        error=record.error,
                        input_data=record.input_data,
                        output_data=record.output_data,
                        trace_id=record.trace_id
                    )
                    db.add(db_record)
                    await db.commit()
                    return
            run_async(save())
        except Exception as e:
            print(f"Failed to save agent execution: {e}")

    def log_llm_call(self, model: str, prompt_tokens: int, completion_tokens: int, latency: float, 
                     success: bool, error: Optional[str] = None, trace_id: Optional[str] = None):
        record = LLMCallRecord(
            timestamp=datetime.now(),
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            latency=latency,
            success=success,
            error=error,
            trace_id=trace_id
        )
        with self._lock:
            self.llm_records.append(record)
        self._save_llm_to_db(record)

    def _save_llm_to_db(self, record: LLMCallRecord):
        try:
            async def save():
                async for db in get_db():
                    db_record = LLMCall(
                        timestamp=record.timestamp,
                        model=record.model,
                        prompt_tokens=record.prompt_tokens,
                        completion_tokens=record.completion_tokens,
                        total_tokens=record.total_tokens,
                        latency=record.latency,
                        success=1 if record.success else 0,
                        error=record.error,
                        trace_id=record.trace_id
                    )
                    db.add(db_record)
                    await db.commit()
                    return
            run_async(save())
        except Exception as e:
            print(f"Failed to save LLM call: {e}")

    def log_api_request(self, endpoint: str, method: str, status_code: int, latency: float, 
                       success: bool, error: Optional[str] = None, request_id: Optional[str] = None):
        record = APIRequestRecord(
            timestamp=datetime.now(),
            endpoint=endpoint,
            method=method,
            status_code=status_code,
            latency=latency,
            success=success,
            error=error,
            request_id=request_id
        )
        with self._lock:
            self.api_records.append(record)
        self._save_api_to_db(record)

    def _save_api_to_db(self, record: APIRequestRecord):
        try:
            async def save():
                async for db in get_db():
                    db_record = APIRequest(
                        timestamp=record.timestamp,
                        endpoint=record.endpoint,
                        method=record.method,
                        status_code=record.status_code,
                        latency=record.latency,
                        success=1 if record.success else 0,
                        error=record.error,
                        request_id=record.request_id
                    )
                    db.add(db_record)
                    await db.commit()
                    return
            run_async(save())
        except Exception as e:
            print(f"Failed to save API request: {e}")

    def log_failed_task(self, task_id: str, job_id: str, error_type: str, error_message: str, trace_id: Optional[str] = None):
        record = FailedTaskRecord(
            task_id=task_id,
            job_id=job_id,
            error_type=error_type,
            error_message=error_message,
            timestamp=datetime.now(),
            trace_id=trace_id
        )
        with self._lock:
            self.failed_tasks.append(record)
        self._save_failed_task_to_db(record)

    def _save_failed_task_to_db(self, record: FailedTaskRecord):
        try:
            async def save():
                async for db in get_db():
                    db_record = FailedTask(
                        task_id=record.task_id,
                        job_id=record.job_id,
                        error_type=record.error_type,
                        error_message=record.error_message,
                        timestamp=record.timestamp,
                        trace_id=record.trace_id
                    )
                    db.add(db_record)
                    await db.commit()
                    return
            run_async(save())
        except Exception as e:
            print(f"Failed to save failed task: {e}")

    def _record_to_dict(self, record) -> Dict[str, Any]:
        result = asdict(record)
        for key, value in result.items():
            if isinstance(value, datetime):
                result[key] = value.isoformat()
        return result

    async def _get_agent_status_async(self) -> Dict[str, Any]:
        records = []
        try:
            async for db in get_db():
                result = await db.execute(
                    select(AgentExecution).order_by(AgentExecution.start_time.desc()).limit(100)
                )
                records = result.scalars().all()
        except Exception as e:
            print(f"Failed to get agent status from DB: {e}")
            records = []
        
        with self._lock:
            in_memory_records = self.agent_records.copy()
        
        all_records = []
        for r in records:
            record = AgentExecutionRecord(
                agent_name=r.agent_name,
                start_time=r.start_time,
                end_time=r.end_time,
                status=r.status,
                duration=r.duration,
                error=r.error,
                input_data=r.input_data,
                output_data=r.output_data,
                trace_id=r.trace_id
            )
            all_records.append(record)
        
        all_records.extend(in_memory_records)
        
        agent_stats = {}
        for record in all_records:
            agent_name = record.agent_name
            if agent_name not in agent_stats:
                agent_stats[agent_name] = {
                    "total_executions": 0,
                    "success_count": 0,
                    "failed_count": 0,
                    "avg_duration": 0,
                    "min_duration": 0,
                    "max_duration": 0,
                    "last_execution": None,
                    "status": "running" if record.status == "running" else "idle"
                }
            
            agent_stats[agent_name]["total_executions"] += 1
            agent_stats[agent_name]["last_execution"] = record.start_time.isoformat()
            
            if record.status == "completed":
                agent_stats[agent_name]["success_count"] += 1
                if record.duration:
                    agent_stats[agent_name]["avg_duration"] += record.duration
                    if agent_stats[agent_name]["min_duration"] == 0:
                        agent_stats[agent_name]["min_duration"] = record.duration
                    else:
                        agent_stats[agent_name]["min_duration"] = min(agent_stats[agent_name]["min_duration"], record.duration)
                    agent_stats[agent_name]["max_duration"] = max(agent_stats[agent_name]["max_duration"], record.duration)
            elif record.status == "failed":
                agent_stats[agent_name]["failed_count"] += 1
        
        for agent, stats in agent_stats.items():
            if stats["success_count"] > 0:
                stats["avg_duration"] = stats["avg_duration"] / stats["success_count"]
            else:
                stats["avg_duration"] = 0
        
        return agent_stats
    
    def get_agent_status(self) -> Dict[str, Any]:
        try:
            loop = asyncio.get_running_loop()
            return loop.run_until_complete(self._get_agent_status_async())
        except RuntimeError:
            return asyncio.run(self._get_agent_status_async())

    async def _get_llm_metrics_async(self) -> Dict[str, Any]:
        records = []
        try:
            async for db in get_db():
                result = await db.execute(select(LLMCall))
                records = result.scalars().all()
        except Exception as e:
            print(f"Failed to get LLM metrics from DB: {e}")
            records = []
        
        with self._lock:
            in_memory_records = self.llm_records.copy()
        
        all_records = []
        for r in records:
            record = LLMCallRecord(
                timestamp=r.timestamp,
                model=r.model,
                prompt_tokens=r.prompt_tokens,
                completion_tokens=r.completion_tokens,
                total_tokens=r.total_tokens,
                latency=r.latency,
                success=True if r.success == 1 else False,
                error=r.error,
                trace_id=r.trace_id
            )
            all_records.append(record)
        
        all_records.extend(in_memory_records)
        
        total_calls = len(all_records)
        success_calls = sum(1 for r in all_records if r.success)
        total_tokens = sum(r.total_tokens for r in all_records)
        prompt_tokens = sum(r.prompt_tokens for r in all_records)
        completion_tokens = sum(r.completion_tokens for r in all_records)
        avg_latency = sum(r.latency for r in all_records) / total_calls if total_calls > 0 else 0
        
        today = datetime.now().date()
        today_records = [r for r in all_records if r.timestamp.date() == today]
        
        return {
            "total_calls": total_calls,
            "today_calls": len(today_records),
            "success_rate": (success_calls / total_calls * 100) if total_calls > 0 else 0,
            "total_tokens": total_tokens,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "avg_tokens_per_call": total_tokens / total_calls if total_calls > 0 else 0,
            "avg_latency": avg_latency
        }
    
    def get_llm_metrics(self) -> Dict[str, Any]:
        try:
            loop = asyncio.get_running_loop()
            return loop.run_until_complete(self._get_llm_metrics_async())
        except RuntimeError:
            return asyncio.run(self._get_llm_metrics_async())

    async def _get_api_metrics_async(self) -> Dict[str, Any]:
        records = []
        try:
            async for db in get_db():
                result = await db.execute(select(APIRequest))
                records = result.scalars().all()
        except Exception as e:
            print(f"Failed to get API metrics from DB: {e}")
            records = []
        
        with self._lock:
            in_memory_records = self.api_records.copy()
        
        all_records = []
        for r in records:
            record = APIRequestRecord(
                timestamp=r.timestamp,
                endpoint=r.endpoint,
                method=r.method,
                status_code=r.status_code,
                latency=r.latency,
                success=True if r.success == 1 else False,
                error=r.error,
                request_id=r.request_id
            )
            all_records.append(record)
        
        all_records.extend(in_memory_records)
        
        total_requests = len(all_records)
        success_requests = sum(1 for r in all_records if r.success)
        avg_latency = sum(r.latency for r in all_records) / total_requests if total_requests > 0 else 0
        
        status_counts = {}
        for r in all_records:
            status_counts[r.status_code] = status_counts.get(r.status_code, 0) + 1
        
        endpoint_stats = {}
        for r in all_records:
            if r.endpoint not in endpoint_stats:
                endpoint_stats[r.endpoint] = {
                    "count": 0,
                    "success": 0,
                    "avg_latency": 0
                }
            endpoint_stats[r.endpoint]["count"] += 1
            if r.success:
                endpoint_stats[r.endpoint]["success"] += 1
            endpoint_stats[r.endpoint]["avg_latency"] += r.latency
        
        for endpoint, stats in endpoint_stats.items():
            stats["avg_latency"] = stats["avg_latency"] / stats["count"]
        
        return {
            "total_requests": total_requests,
            "success_rate": (success_requests / total_requests * 100) if total_requests > 0 else 0,
            "avg_latency": avg_latency,
            "status_counts": status_counts,
            "endpoint_stats": endpoint_stats
        }
    
    def get_api_metrics(self) -> Dict[str, Any]:
        try:
            loop = asyncio.get_running_loop()
            return loop.run_until_complete(self._get_api_metrics_async())
        except RuntimeError:
            return asyncio.run(self._get_api_metrics_async())

    async def _get_failed_tasks_async(self, limit: int = 20) -> List[Dict[str, Any]]:
        records = []
        try:
            async for db in get_db():
                result = await db.execute(
                    select(FailedTask).order_by(FailedTask.timestamp.desc()).limit(limit)
                )
                records = result.scalars().all()
        except Exception as e:
            print(f"Failed to get failed tasks from DB: {e}")
            records = []
        
        result = []
        for r in records:
            result.append({
                "task_id": r.task_id,
                "job_id": r.job_id,
                "error_type": r.error_type,
                "error_message": r.error_message,
                "timestamp": r.timestamp.isoformat(),
                "trace_id": r.trace_id
            })
        
        with self._lock:
            in_memory_tasks = self.failed_tasks.copy()
        
        for task in in_memory_tasks[-limit:]:
            result.append(self._record_to_dict(task))
        
        return result[:limit]
    
    def get_failed_tasks(self, limit: int = 20) -> List[Dict[str, Any]]:
        try:
            loop = asyncio.get_running_loop()
            return loop.run_until_complete(self._get_failed_tasks_async(limit))
        except RuntimeError:
            return asyncio.run(self._get_failed_tasks_async(limit))

    async def _get_system_status_async(self) -> Dict[str, Any]:
        agent_stats = await self._get_agent_status_async()
        llm_metrics = await self._get_llm_metrics_async()
        api_metrics = await self._get_api_metrics_async()
        
        healthy = True
        issues = []
        
        if llm_metrics["success_rate"] < 90:
            healthy = False
            issues.append("LLM调用成功率低于90%")
        
        if api_metrics["success_rate"] < 95:
            healthy = False
            issues.append("API请求成功率低于95%")
        
        for agent, stats in agent_stats.items():
            if stats["failed_count"] > stats["success_count"]:
                healthy = False
                issues.append(f"{agent}失败率过高")
        
        return {
            "healthy": healthy,
            "issues": issues,
            "agent_stats": agent_stats,
            "llm_metrics": llm_metrics,
            "api_metrics": api_metrics,
            "timestamp": datetime.now().isoformat()
        }
    
    def get_system_status(self) -> Dict[str, Any]:
        try:
            loop = asyncio.get_running_loop()
            return loop.run_until_complete(self._get_system_status_async())
        except RuntimeError:
            return asyncio.run(self._get_system_status_async())

    def clear_cache(self):
        with self._lock:
            self.agent_records = []
            self.llm_records = []
            self.api_records = []
            self.failed_tasks = []
    
    def load_from_files(self):
        pass


monitor = Monitor()
