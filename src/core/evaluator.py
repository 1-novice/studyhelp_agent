import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from src.core.config import settings


@dataclass
class EvaluationRecord:
    job_id: str
    timestamp: datetime
    subject: str
    total_score: float
    max_score: float
    accuracy: float
    error_detection_rate: float
    knowledge_match_rate: float
    questions_total: int
    questions_correct: int
    questions_incorrect: int
    knowledge_points: List[str]
    errors_found: List[str]
    confidence: float


@dataclass
class AgentPerformanceRecord:
    agent_name: str
    timestamp: datetime
    execution_time: float
    success: bool
    error: Optional[str] = None
    job_id: Optional[str] = None


class Evaluator:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        self.evaluation_records: List[EvaluationRecord] = []
        self.agent_performance_records: List[AgentPerformanceRecord] = []
        self._ensure_log_dir()
        self.load_from_files()

    def _ensure_log_dir(self):
        os.makedirs(settings.EVALUATION_DIR, exist_ok=True)

    def log_evaluation(self, job_id: str, subject: str, total_score: float, max_score: float,
                       questions_total: int, questions_correct: int, questions_incorrect: int,
                       knowledge_points: List[str], errors_found: List[str], confidence: float):
        accuracy = (questions_correct / questions_total) * 100 if questions_total > 0 else 0
        error_detection_rate = ((questions_total - questions_correct) / questions_total) * 100 if questions_total > 0 else 0
        knowledge_match_rate = min(len(knowledge_points) / 10 * 100, 100)

        record = EvaluationRecord(
            job_id=job_id,
            timestamp=datetime.now(),
            subject=subject,
            total_score=total_score,
            max_score=max_score,
            accuracy=accuracy,
            error_detection_rate=error_detection_rate,
            knowledge_match_rate=knowledge_match_rate,
            questions_total=questions_total,
            questions_correct=questions_correct,
            questions_incorrect=questions_incorrect,
            knowledge_points=knowledge_points,
            errors_found=errors_found,
            confidence=confidence
        )
        self.evaluation_records.append(record)
        self._save_evaluation_logs()

    def log_agent_performance(self, agent_name: str, execution_time: float, success: bool,
                             error: Optional[str] = None, job_id: Optional[str] = None):
        record = AgentPerformanceRecord(
            agent_name=agent_name,
            timestamp=datetime.now(),
            execution_time=execution_time,
            success=success,
            error=error,
            job_id=job_id
        )
        self.agent_performance_records.append(record)
        self._save_performance_logs()

    def _save_evaluation_logs(self):
        filepath = os.path.join(settings.EVALUATION_DIR, "evaluations.json")
        with open(filepath, "w", encoding="utf-8") as f:
            data = [self._record_to_dict(r) for r in self.evaluation_records[-1000:]]
            json.dump(data, f, ensure_ascii=False, indent=2)

    def _save_performance_logs(self):
        filepath = os.path.join(settings.EVALUATION_DIR, "agent_performance.json")
        with open(filepath, "w", encoding="utf-8") as f:
            data = [self._record_to_dict(r) for r in self.agent_performance_records[-2000:]]
            json.dump(data, f, ensure_ascii=False, indent=2)

    def _record_to_dict(self, record) -> Dict[str, Any]:
        result = asdict(record)
        for key, value in result.items():
            if isinstance(value, datetime):
                result[key] = value.isoformat()
        return result

    def get_evaluation_summary(self, days: int = 7) -> Dict[str, Any]:
        end_time = datetime.now()
        start_time = end_time - timedelta(days=days)

        filtered_records = [
            r for r in self.evaluation_records
            if start_time <= r.timestamp <= end_time
        ]

        if not filtered_records:
            return {
                "period": f"最近{days}天",
                "total_evaluations": 0,
                "avg_accuracy": 0,
                "avg_error_detection_rate": 0,
                "avg_knowledge_match_rate": 0,
                "avg_confidence": 0,
                "subject_breakdown": {},
                "daily_trend": []
            }

        total_accuracy = sum(r.accuracy for r in filtered_records)
        total_error_detection = sum(r.error_detection_rate for r in filtered_records)
        total_knowledge_match = sum(r.knowledge_match_rate for r in filtered_records)
        total_confidence = sum(r.confidence for r in filtered_records)

        subject_breakdown = {}
        for record in filtered_records:
            subject = record.subject
            if subject not in subject_breakdown:
                subject_breakdown[subject] = {
                    "count": 0,
                    "avg_accuracy": 0,
                    "avg_score": 0
                }
            subject_breakdown[subject]["count"] += 1
            subject_breakdown[subject]["avg_accuracy"] += record.accuracy
            subject_breakdown[subject]["avg_score"] += record.total_score / record.max_score * 100

        for subject, stats in subject_breakdown.items():
            stats["avg_accuracy"] /= stats["count"]
            stats["avg_score"] /= stats["count"]

        daily_trend = {}
        for record in filtered_records:
            date_key = record.timestamp.date().isoformat()
            if date_key not in daily_trend:
                daily_trend[date_key] = {
                    "count": 0,
                    "sum_accuracy": 0
                }
            daily_trend[date_key]["count"] += 1
            daily_trend[date_key]["sum_accuracy"] += record.accuracy

        trend_list = []
        for date_key, stats in sorted(daily_trend.items()):
            trend_list.append({
                "date": date_key,
                "count": stats["count"],
                "avg_accuracy": stats["sum_accuracy"] / stats["count"]
            })

        return {
            "period": f"最近{days}天",
            "total_evaluations": len(filtered_records),
            "avg_accuracy": total_accuracy / len(filtered_records),
            "avg_error_detection_rate": total_error_detection / len(filtered_records),
            "avg_knowledge_match_rate": total_knowledge_match / len(filtered_records),
            "avg_confidence": total_confidence / len(filtered_records),
            "subject_breakdown": subject_breakdown,
            "daily_trend": trend_list
        }

    def get_agent_performance(self) -> Dict[str, Any]:
        agent_stats = {}
        for record in self.agent_performance_records:
            agent_name = record.agent_name
            if agent_name not in agent_stats:
                agent_stats[agent_name] = {
                    "total_executions": 0,
                    "success_count": 0,
                    "failed_count": 0,
                    "avg_execution_time": 0,
                    "min_execution_time": float("inf"),
                    "max_execution_time": 0,
                    "timeout_count": 0
                }

            agent_stats[agent_name]["total_executions"] += 1
            
            if record.success:
                agent_stats[agent_name]["success_count"] += 1
                agent_stats[agent_name]["avg_execution_time"] += record.execution_time
                agent_stats[agent_name]["min_execution_time"] = min(
                    agent_stats[agent_name]["min_execution_time"], 
                    record.execution_time
                )
                agent_stats[agent_name]["max_execution_time"] = max(
                    agent_stats[agent_name]["max_execution_time"], 
                    record.execution_time
                )
            else:
                agent_stats[agent_name]["failed_count"] += 1
                if record.error and "timeout" in record.error.lower():
                    agent_stats[agent_name]["timeout_count"] += 1

        for agent, stats in agent_stats.items():
            if stats["success_count"] > 0:
                stats["avg_execution_time"] = stats["avg_execution_time"] / stats["success_count"]
            else:
                stats["avg_execution_time"] = 0

            stats["success_rate"] = (stats["success_count"] / stats["total_executions"]) * 100 if stats["total_executions"] > 0 else 0

        return agent_stats

    def generate_report(self, days: int = 7) -> Dict[str, Any]:
        eval_summary = self.get_evaluation_summary(days)
        agent_performance = self.get_agent_performance()

        report = {
            "report_id": f"REPORT-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "generated_at": datetime.now().isoformat(),
            "period": eval_summary["period"],
            "overall": {
                "total_jobs": eval_summary["total_evaluations"],
                "avg_accuracy": round(eval_summary["avg_accuracy"], 2),
                "avg_error_detection_rate": round(eval_summary["avg_error_detection_rate"], 2),
                "avg_knowledge_match_rate": round(eval_summary["avg_knowledge_match_rate"], 2),
                "avg_confidence": round(eval_summary["avg_confidence"], 2)
            },
            "agent_performance": agent_performance,
            "subject_breakdown": eval_summary["subject_breakdown"],
            "daily_trend": eval_summary["daily_trend"],
            "insights": self._generate_insights(eval_summary, agent_performance)
        }

        self._save_report(report)
        return report

    def _generate_insights(self, eval_summary: Dict, agent_performance: Dict) -> List[str]:
        insights = []

        if eval_summary["avg_accuracy"] >= 90:
            insights.append(f"作业批改准确率优秀，达到{round(eval_summary['avg_accuracy'], 1)}%")
        elif eval_summary["avg_accuracy"] >= 80:
            insights.append(f"作业批改准确率良好，达到{round(eval_summary['avg_accuracy'], 1)}%")
        else:
            insights.append(f"作业批改准确率需要提升，当前为{round(eval_summary['avg_accuracy'], 1)}%")

        if eval_summary["avg_error_detection_rate"] >= 85:
            insights.append(f"错误识别能力优秀，达到{round(eval_summary['avg_error_detection_rate'], 1)}%")
        else:
            insights.append(f"错误识别能力有待提升，当前为{round(eval_summary['avg_error_detection_rate'], 1)}%")

        slow_agents = [
            agent for agent, stats in agent_performance.items()
            if stats["avg_execution_time"] > 30
        ]
        if slow_agents:
            insights.append(f"以下Agent响应较慢，建议优化: {', '.join(slow_agents)}")

        low_success_agents = [
            agent for agent, stats in agent_performance.items()
            if stats["success_rate"] < 90
        ]
        if low_success_agents:
            insights.append(f"以下Agent成功率较低: {', '.join(low_success_agents)}")

        if eval_summary["total_evaluations"] == 0:
            insights.append("暂无评测数据")

        return insights

    def _save_report(self, report: Dict):
        filename = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        filepath = os.path.join(settings.EVALUATION_DIR, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

    def load_from_files(self):
        filepath = os.path.join(settings.EVALUATION_DIR, "evaluations.json")
        if os.path.exists(filepath):
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for item in data:
                        if "timestamp" in item:
                            item["timestamp"] = datetime.fromisoformat(item["timestamp"])
                        self.evaluation_records.append(EvaluationRecord(**item))
            except Exception:
                pass

        filepath = os.path.join(settings.EVALUATION_DIR, "agent_performance.json")
        if os.path.exists(filepath):
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for item in data:
                        if "timestamp" in item:
                            item["timestamp"] = datetime.fromisoformat(item["timestamp"])
                        self.agent_performance_records.append(AgentPerformanceRecord(**item))
            except Exception:
                pass


evaluator = Evaluator()