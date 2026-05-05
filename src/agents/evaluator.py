import time
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from src.agents.base import BaseAgent
from src.core.state import SystemState, update_state
from src.core.config import settings
from src.models.job import Job, JobStatus, Question, QuestionType
from src.models.evaluation import (
    EvaluationResult,
    ScoreDimension,
    ErrorType,
    ErrorLocation,
    ErrorAnalysis,
    QuestionResult,
    EvaluationStatistics,
    EvaluationLog,
)
from src.services.dashscope_service import dashscope_service


class EvaluatorAgent(BaseAgent):
    def __init__(self):
        super().__init__("Evaluator")
        self.objective_question_types = {
            QuestionType.CHOICE,
            QuestionType.FILL_BLANK,
            QuestionType.TRUE_FALSE,
        }
        self.subjective_question_types = {
            QuestionType.SHORT_ANSWER,
            QuestionType.CALCULATION,
            QuestionType.PROOF,
            QuestionType.ESSAY,
            QuestionType.TRANSLATION,
            QuestionType.LISTENING,
        }

    def _get_system_prompt(self) -> str:
        return """你是作业评价分析Agent，负责对解析后的作业进行智能评分和错误诊断。

核心能力：
1. 答案评判 - 对比学生答案与标准答案
2. 多维度评分 - 准确性、完整性、规范性、逻辑性、创新性、表达力
3. 错误分析 - 识别错误类型（粗心、概念错误、方法错误、理解偏差、计算错误、审题错误）
4. 知识图谱 - 关联知识点，找出知识薄弱点
5. 评分规则 - 严格遵循各学科自定义评分规则
6. 分题型评价 - 主观题与客观题差异化评价
7. 步骤评分 - 计算题/证明题按步骤给分

评分维度：
- 准确性：正确率
- 完整性：解题步骤完整性
- 规范性：格式、书写规范
- 逻辑性：解题思路逻辑
- 创新性：是否有独特解法
- 表达力：表述清晰程度

错误类型：
- 粗心：计算错误、笔误、看错数字/符号
- 概念错误：未掌握相关知识点，概念混淆
- 方法错误：解题方法选择错误或使用不当
- 理解偏差：对题目理解有误
- 计算错误：数学运算过程出错
- 审题错误：未看清题目要求

输出格式严格遵守要求，确保JSON有效可解析。"""

    async def _load_scoring_rules(self, subject: str) -> Dict[str, Any]:
        """从学科插件加载评分规则"""
        default_rules = {
            "dimensions": {
                ScoreDimension.ACCURACY: {"weight": 0.5, "description": "答案正确性"},
                ScoreDimension.COMPLETENESS: {"weight": 0.2, "description": "解题步骤完整性"},
                ScoreDimension.STANDARDIZATION: {"weight": 0.15, "description": "格式规范"},
                ScoreDimension.LOGIC: {"weight": 0.1, "description": "解题思路"},
                ScoreDimension.EXPRESSION: {"weight": 0.05, "description": "表达清晰程度"},
            },
            "partial_credit": True,
            "step_scoring": True,
            "question_type_scores": {
                QuestionType.CHOICE: 2.0,
                QuestionType.FILL_BLANK: 3.0,
                QuestionType.TRUE_FALSE: 2.0,
                QuestionType.SHORT_ANSWER: 5.0,
                QuestionType.CALCULATION: 8.0,
                QuestionType.PROOF: 10.0,
                QuestionType.ESSAY: 15.0,
                QuestionType.TRANSLATION: 5.0,
                QuestionType.LISTENING: 2.0,
            },
        }

        return default_rules

    def _is_subjective_question(self, question_type: QuestionType) -> bool:
        """判断是否为主观题"""
        return question_type in self.subjective_question_types

    async def _evaluate_objective_question(
        self, question: Question, scoring_rules: Dict[str, Any]
    ) -> QuestionResult:
        """评价客观题"""
        is_correct = self._check_objective_answer(question)
        max_score = question.max_score or scoring_rules.get("question_type_scores", {}).get(
            question.type, 5.0
        )
        score = max_score if is_correct else 0.0

        error_analysis = None
        if not is_correct:
            error_type = await self._determine_error_type(question)
            error_analysis = ErrorAnalysis(
                question_id=question.question_id,
                error_type=error_type,
                error_location=ErrorLocation(
                    question_id=question.question_id,
                    error_content=question.student_answer,
                ),
                description=f"正确答案是：{question.correct_answer}，学生答案是：{question.student_answer}",
                root_cause=await self._analyze_root_cause(question, error_type),
                related_knowledge_points=question.knowledge_points or [],
                suggestion=self._generate_suggestion_for_error(error_type, question),
                severity="low" if error_type == ErrorType.CARELESS else "medium",
            )

        return QuestionResult(
            question_id=question.question_id,
            question_type=question.type,
            is_correct=is_correct,
            is_subjective=False,
            score=score,
            max_score=max_score,
            analysis="回答正确" if is_correct else f"回答错误，正确答案应为：{question.correct_answer}",
            error_type=error_analysis.error_type if error_analysis else None,
            knowledge_points=question.knowledge_points or [],
            error_analysis=error_analysis,
        )

    def _check_objective_answer(self, question: Question) -> bool:
        """检查客观题答案是否正确"""
        if not question.correct_answer or not question.student_answer:
            return False

        normalized_correct = question.correct_answer.strip().lower()
        normalized_student = question.student_answer.strip().lower()

        if normalized_correct == normalized_student:
            return True

        if question.options:
            correct_option = normalized_correct
            student_option = normalized_student
            if correct_option in ["a", "b", "c", "d"] and student_option in ["a", "b", "c", "d"]:
                return correct_option == student_option

        return False

    async def _evaluate_subjective_question(
        self, question: Question, subject: str, scoring_rules: Dict[str, Any]
    ) -> QuestionResult:
        """评价主观题（使用大模型）"""
        max_score = question.max_score or scoring_rules.get("question_type_scores", {}).get(
            question.type, 10.0
        )

        evaluation_result = await self._call_llm_for_subjective_evaluation(
            question, subject, max_score
        )

        return evaluation_result

    async def _call_llm_for_subjective_evaluation(
        self, question: Question, subject: str, max_score: float
    ) -> QuestionResult:
        """调用大模型进行主观题评价"""
        prompt = f"""请对以下{subject}主观题进行详细评价：

题目：{question.content}
标准答案：{question.correct_answer or '无标准答案'}
学生答案：{question.student_answer}
满分：{max_score}分

请按照以下要求进行评价：
1. 判断答案是否正确或部分正确
2. 给出得分（0到{max_score}分）
3. 详细分析答题情况
4. 如果有错误，分析错误类型和原因
5. 关联相关知识点

请返回JSON格式的评价结果：
{{
  "is_correct": true/false,
  "score": 具体得分,
  "partial_credit": true/false,
  "step_scores": {{"步骤1": 分数, "步骤2": 分数}},
  "analysis": "详细分析",
  "error_type": "粗心/概念错误/方法错误/理解偏差/计算错误/审题错误",
  "error_description": "错误描述",
  "root_cause": "错误根源分析",
  "related_knowledge_points": ["知识点1", "知识点2"],
  "suggestion": "改进建议"
}}
"""

        try:
            response = await self.llm.generate(
                prompt, system_prompt=self._get_system_prompt(), temperature=0.3
            )

            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0].strip()
            else:
                json_str = response.strip()

            result = json.loads(json_str)

            error_analysis = None
            if not result.get("is_correct", False):
                error_type = ErrorType(result.get("error_type", ErrorType.UNKNOWN))
                error_analysis = ErrorAnalysis(
                    question_id=question.question_id,
                    error_type=error_type,
                    description=result.get("error_description", "答题错误"),
                    root_cause=result.get("root_cause", "未找到错误根源"),
                    related_knowledge_points=result.get("related_knowledge_points", []),
                    suggestion=result.get("suggestion", "请加强相关知识点学习"),
                    severity="medium",
                )

            return QuestionResult(
                question_id=question.question_id,
                question_type=question.type,
                is_correct=result.get("is_correct", False),
                is_subjective=True,
                score=result.get("score", 0.0),
                max_score=max_score,
                partial_credit=result.get("partial_credit", False),
                step_scores=result.get("step_scores"),
                analysis=result.get("analysis", "完成评价"),
                error_type=error_analysis.error_type if error_analysis else None,
                knowledge_points=result.get("related_knowledge_points", []),
                error_analysis=error_analysis,
            )

        except Exception as e:
            return QuestionResult(
                question_id=question.question_id,
                question_type=question.type,
                is_correct=False,
                is_subjective=True,
                score=0.0,
                max_score=max_score,
                analysis=f"评价过程出错：{str(e)}",
            )

    async def _determine_error_type(self, question: Question) -> ErrorType:
        """确定错误类型"""
        if not question.correct_answer or not question.student_answer:
            return ErrorType.UNKNOWN

        try:
            correct = question.correct_answer.strip().lower()
            student = question.student_answer.strip().lower()

            if len(correct) == len(student) and sum(c1 != c2 for c1, c2 in zip(correct, student)) == 1:
                return ErrorType.CARELESS

            if correct in student or student in correct:
                return ErrorType.CALCULATION

            return ErrorType.CONCEPT

        except:
            return ErrorType.UNKNOWN

    async def _analyze_root_cause(self, question: Question, error_type: ErrorType) -> str:
        """分析错误根源"""
        knowledge_points = question.knowledge_points or ["相关知识点"]

        if error_type == ErrorType.CARELESS:
            return "粗心导致的笔误或计算错误"
        elif error_type == ErrorType.CONCEPT:
            return f"未掌握{', '.join(knowledge_points)}相关概念"
        elif error_type == ErrorType.METHOD:
            return "解题方法选择不当或使用错误"
        elif error_type == ErrorType.UNDERSTANDING:
            return "对题目理解存在偏差"
        elif error_type == ErrorType.CALCULATION:
            return "计算过程出错"
        elif error_type == ErrorType.READING:
            return "未看清题目要求"
        else:
            return "需要进一步分析错误原因"

    def _generate_suggestion_for_error(self, error_type: ErrorType, question: Question) -> str:
        """生成错误改进建议"""
        if error_type == ErrorType.CARELESS:
            return "答题时注意仔细检查，避免笔误"
        elif error_type == ErrorType.CONCEPT:
            return "建议复习相关知识点，加强概念理解"
        elif error_type == ErrorType.METHOD:
            return "学习正确的解题方法，多练习同类题型"
        elif error_type == ErrorType.UNDERSTANDING:
            return "建议仔细审题，理解题目要求后再作答"
        elif error_type == ErrorType.CALCULATION:
            return "注意计算过程的准确性，完成后进行验算"
        elif error_type == ErrorType.READING:
            return "仔细阅读题目，注意题目中的关键词"
        else:
            return "建议复习相关内容，加强练习"

    async def _calculate_dimension_scores(
        self, question_results: List[QuestionResult], scoring_rules: Dict[str, Any]
    ) -> Dict[ScoreDimension, float]:
        """计算各维度得分"""
        total_questions = len(question_results)
        correct_count = sum(1 for qr in question_results if qr.is_correct)
        accuracy = (correct_count / total_questions * 100) if total_questions > 0 else 0.0

        completeness = 0.0
        for qr in question_results:
            if qr.is_subjective and qr.step_scores:
                step_count = len(qr.step_scores)
                completed_steps = sum(1 for s in qr.step_scores.values() if s > 0)
                completeness += (completed_steps / step_count * 100) if step_count > 0 else 80.0
            elif qr.is_subjective:
                completeness += 60.0 if qr.score > 0 else 0.0
            else:
                completeness += 100.0 if qr.is_correct else 0.0
        completeness = completeness / total_questions if total_questions > 0 else 0.0

        return {
            ScoreDimension.ACCURACY: round(accuracy, 1),
            ScoreDimension.COMPLETENESS: round(completeness, 1),
            ScoreDimension.STANDARDIZATION: 75.0,
            ScoreDimension.LOGIC: 70.0,
            ScoreDimension.CREATIVITY: 50.0,
            ScoreDimension.EXPRESSION: 65.0,
        }

    async def _generate_statistics(
        self, question_results: List[QuestionResult]
    ) -> EvaluationStatistics:
        """生成评价统计"""
        total_questions = len(question_results)
        correct_count = sum(1 for qr in question_results if qr.is_correct)
        error_count = total_questions - correct_count

        error_type_distribution: Dict[ErrorType, int] = {}
        knowledge_point_coverage = set()

        for qr in question_results:
            if qr.error_type:
                error_type_distribution[qr.error_type] = (
                    error_type_distribution.get(qr.error_type, 0) + 1
                )
            knowledge_point_coverage.update(qr.knowledge_points)

        return EvaluationStatistics(
            total_questions=total_questions,
            correct_count=correct_count,
            error_count=error_count,
            error_type_distribution=error_type_distribution,
            knowledge_point_coverage=list(knowledge_point_coverage),
        )

    async def _generate_evaluation_log(
        self,
        evaluation_id: str,
        job_id: str,
        start_time: datetime,
        end_time: datetime,
        scoring_rules: Dict[str, Any],
        confidence: float,
        statistics: EvaluationStatistics,
    ) -> EvaluationLog:
        """生成评价日志"""
        duration = (end_time - start_time).total_seconds()

        return EvaluationLog(
            evaluation_id=evaluation_id,
            job_id=job_id,
            start_time=start_time,
            end_time=end_time,
            duration=duration,
            scoring_rules_used=scoring_rules,
            model_used=settings.MODEL_NAME,
            confidence=confidence,
            statistics=statistics,
        )

    async def evaluate(self, job: Job, subject: str) -> EvaluationResult:
        """执行完整的评价流程"""
        start_time = datetime.now()

        scoring_rules = await self._load_scoring_rules(subject)

        question_results: List[QuestionResult] = []
        for question in job.questions:
            if self._is_subjective_question(question.type):
                qr = await self._evaluate_subjective_question(question, subject, scoring_rules)
            else:
                qr = await self._evaluate_objective_question(question, scoring_rules)
            question_results.append(qr)

        total_score = sum(qr.score for qr in question_results)
        max_score = sum(qr.max_score for qr in question_results)

        dimension_scores = await self._calculate_dimension_scores(question_results, scoring_rules)

        error_analysis_list = [
            qr.error_analysis for qr in question_results if qr.error_analysis
        ]

        knowledge_gaps = list(
            set(
                kp
                for qr in question_results
                if not qr.is_correct
                for kp in qr.knowledge_points
            )
        )

        suggestions = self._generate_overall_suggestions(question_results, error_analysis_list)

        statistics = await self._generate_statistics(question_results)

        end_time = datetime.now()
        evaluation_id = f"EVT-{datetime.now().strftime('%Y%m%d%H%M%S')}"

        evaluation_log = await self._generate_evaluation_log(
            evaluation_id,
            job.job_id,
            start_time,
            end_time,
            scoring_rules,
            0.85,
            statistics,
        )

        pending_review = any(qr.is_subjective and not qr.is_correct for qr in question_results)

        return EvaluationResult(
            job_id=job.job_id,
            evaluation_id=evaluation_id,
            scores=dimension_scores,
            total_score=total_score,
            max_score=max_score,
            question_results=question_results,
            error_analysis=error_analysis_list,
            knowledge_gaps=knowledge_gaps,
            suggestions=suggestions,
            evaluation_time=(end_time - start_time).total_seconds(),
            model_used=settings.MODEL_NAME,
            confidence=0.85,
            statistics=statistics,
            log=evaluation_log,
            pending_review=pending_review,
        )

    def _generate_overall_suggestions(
        self, question_results: List[QuestionResult], error_analysis_list: List[ErrorAnalysis]
    ) -> List[str]:
        """生成总体改进建议"""
        suggestions = []

        error_type_counts: Dict[ErrorType, int] = {}
        for ea in error_analysis_list:
            error_type_counts[ea.error_type] = error_type_counts.get(ea.error_type, 0) + 1

        if error_type_counts:
            most_common = max(error_type_counts.items(), key=lambda x: x[1])
            suggestions.append(
                f"主要存在{most_common[0]}问题（共{most_common[1]}处），建议重点改进"
            )

        knowledge_gaps = set()
        for ea in error_analysis_list:
            knowledge_gaps.update(ea.related_knowledge_points)

        if knowledge_gaps:
            suggestions.append(
                f"建议加强以下知识点的学习：{', '.join(list(knowledge_gaps)[:5])}"
            )

        total_questions = len(question_results)
        correct_count = sum(1 for qr in question_results if qr.is_correct)

        if correct_count / total_questions < 0.6:
            suggestions.append("本次作业错误较多，建议复习相关内容后再尝试")
        elif correct_count / total_questions > 0.9:
            suggestions.append("表现优秀！可以挑战更有难度的题目")

        return suggestions

    async def execute(self, state: SystemState) -> SystemState:
        """执行评价流程"""
        self._log(state, "evaluate_start", "running")

        try:
            job = state.get("job")
            if not job:
                raise ValueError("No job found in state")

            subject = state["subject"]

            state = update_state(state, status=JobStatus.EVALUATING.value)

            evaluation = await self.evaluate(job, subject)

            job.total_score = evaluation.total_score
            job.max_total_score = evaluation.max_score

            for q_result in evaluation.question_results:
                for q in job.questions:
                    if q.question_id == q_result.question_id:
                        q.is_correct = q_result.is_correct
                        q.score = q_result.score
                        q.analysis = q_result.analysis
                        q.knowledge_points = q_result.knowledge_points

            state = update_state(
                state,
                job=job,
                evaluation=evaluation,
                status=JobStatus.EVALUATED.value,
            )

            self._log(
                state,
                "evaluate_complete",
                "success",
                total_score=evaluation.total_score,
                accuracy=evaluation.scores.get(ScoreDimension.ACCURACY, 0),
                correct_count=evaluation.statistics.correct_count if evaluation.statistics else 0,
                evaluation_time=evaluation.evaluation_time,
            )

            return state

        except Exception as e:
            self._log(state, "evaluate_failed", "error", error=str(e))
            state = update_state(state, status=JobStatus.FAILED.value, error=str(e))
            return state

    async def apply_scoring_rules(
        self, state: SystemState, rules: Dict[str, Any]
    ) -> SystemState:
        """应用自定义评分规则"""
        evaluation = state.get("evaluation")
        if not evaluation:
            return state

        custom_rules = rules.get("custom_rules", [])
        for rule in custom_rules:
            if rule.get("type") == "partial_credit":
                for q_result in evaluation.question_results:
                    if q_result.question_id == rule.get("question_id"):
                        q_result.score = rule.get("adjusted_score", q_result.score)

        state["evaluation"] = evaluation
        return state

    async def update_evaluation_with_review(
        self, state: SystemState, review_notes: str, adjusted_scores: Optional[Dict[str, float]] = None
    ) -> SystemState:
        """人工审核后更新评价结果"""
        evaluation = state.get("evaluation")
        if not evaluation:
            return state

        evaluation.review_notes = review_notes
        evaluation.pending_review = False

        if evaluation.log:
            evaluation.log.reviewer = "人工"
            evaluation.log.review_timestamp = datetime.now()
            evaluation.log.is_reviewed = True

        if adjusted_scores:
            for q_result in evaluation.question_results:
                if q_result.question_id in adjusted_scores:
                    q_result.score = adjusted_scores[q_result.question_id]

            evaluation.total_score = sum(qr.score for qr in evaluation.question_results)

        state["evaluation"] = evaluation
        return state
