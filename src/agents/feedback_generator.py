import time
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from src.agents.base import BaseAgent
from src.core.state import SystemState, update_state
from src.core.config import settings
from src.models.job import Job, JobStatus
from src.models.evaluation import EvaluationResult, ScoreDimension, ErrorType, ErrorAnalysis
from src.models.feedback import (
    Feedback,
    FeedbackType,
    LearningStyle,
    FeedbackFormat,
    QuestionFeedback,
    VisualizationData,
    ErrorAnnotation,
    VisualFeedback,
    VoiceFeedback,
    FeedbackLog,
)
from src.models.student import Student, StudentProfile
from src.services.dashscope_service import dashscope_service


class FeedbackGeneratorAgent(BaseAgent):
    def __init__(self):
        super().__init__("FeedbackGenerator")

    def _get_system_prompt(self) -> str:
        return """你是反馈生成Agent，负责基于评价结果和学生画像生成个性化反馈。

核心能力：
1. 个性化生成 - 根据学生学习风格和历史表现生成针对性反馈
2. 多模态支持 - 支持文字、语音、可视化图表等多种反馈形式
3. 阶梯式建议 - 提供由浅入深的练习建议
4. 错误标注 - 在原始作业上标注错误位置
5. 正向鼓励 - 在指出问题的同时给予正向鼓励

学习风格适配：
- 视觉型：多用图表、可视化反馈
- 听觉型：支持语音反馈，描述生动
- 读写型：文字详细，结构清晰
- 动觉型：强调实践、操作类反馈

反馈结构：
- 总体评价：整体作业完成情况
- 分题反馈：每道题的详细反馈
- 错误标注：错误位置和类型
- 改进建议：具体的改进方法
- 练习推荐：针对性的练习题目
- 可视化图表：雷达图、错误分布图

注意事项：
- 避免过于严厉的语气
- 强调进步而非仅指出错误
- 语言通俗易懂，适合学生年级
"""

    def _detect_learning_style(self, student_profile: Optional[StudentProfile]) -> LearningStyle:
        """检测学生学习风格"""
        if not student_profile or not student_profile.learning_style:
            return LearningStyle.VISUAL

        style_map = {
            "视觉型": LearningStyle.VISUAL,
            "听觉型": LearningStyle.AUDITORY,
            "读写型": LearningStyle.READING_WRITING,
            "动觉型": LearningStyle.KINESTHETIC,
        }

        return style_map.get(student_profile.learning_style, LearningStyle.VISUAL)

    def _determine_feedback_format(self, learning_style: LearningStyle) -> FeedbackFormat:
        """根据学习风格确定反馈格式"""
        format_map = {
            LearningStyle.VISUAL: FeedbackFormat.DETAILED,
            LearningStyle.AUDITORY: FeedbackFormat.ENCOURAGING,
            LearningStyle.READING_WRITING: FeedbackFormat.DETAILED,
            LearningStyle.KINESTHETIC: FeedbackFormat.BRIEF,
        }
        return format_map.get(learning_style, FeedbackFormat.ENCOURAGING)

    async def _generate_text_feedback(
        self,
        job: Job,
        evaluation: EvaluationResult,
        student_profile: Optional[StudentProfile],
        learning_style: LearningStyle,
        feedback_format: FeedbackFormat
    ) -> str:
        """生成个性化文字反馈"""
        accuracy_score = evaluation.scores.get(ScoreDimension.ACCURACY, 0)
        completeness_score = evaluation.scores.get(ScoreDimension.COMPLETENESS, 0)
        standardization_score = evaluation.scores.get(ScoreDimension.STANDARDIZATION, 0)

        error_summary = self._build_error_summary(evaluation)
        knowledge_gaps = evaluation.knowledge_gaps or []

        student_name = student_profile.name if student_profile else "同学"
        grade = student_profile.grade if student_profile else ""

        style_guidance = self._get_style_guidance(learning_style)
        encouragement_base = self._get_encouragement_base(accuracy_score)

        prompt = f"""{style_guidance}

学生信息：
- 姓名：{student_name}
- 年级：{grade}
- 学习风格：{learning_style.value}
- 常见错误类型：{student_profile.common_mistakes if student_profile else '暂无记录'}

作业信息：
- 学科：{job.subject}
- 总分：{evaluation.total_score}/{evaluation.max_score}
- 得分率：{accuracy_score:.1f}%

各维度表现：
- 准确性：{accuracy_score:.1f}分
- 完整性：{completeness_score:.1f}分
- 规范性：{standardization_score:.1f}分

错误分析：
{error_summary}

知识薄弱点：
{', '.join(knowledge_gaps[:5]) if knowledge_gaps else '暂无明显薄弱点'}

{encouragement_base}

请生成一段符合学生学习风格的个性化反馈，要求：
1. 先肯定优点，再指出不足
2. 重点讲解2-3个典型错误
3. 提供具体改进建议
4. 语气亲切，鼓励为主
5. 避免过于专业的术语
6. 长度适中（200-400字）
"""

        system_prompt = f"""你是一个富有同理心的作业反馈专家，擅长生成鼓励性的个性化反馈。
针对{learning_style.value}学习风格的学生，你应该{'多使用图表描述，多举实例' if learning_style == LearningStyle.VISUAL else '语言生动描述性强' if learning_style == LearningStyle.AUDITORY else '文字条理清晰' if learning_style == LearningStyle.READING_WRITING else '强调实践操作'}。"""

        response = await self.llm.generate(prompt, system_prompt=system_prompt, temperature=0.7)
        return response.strip()

    def _get_style_guidance(self, learning_style: LearningStyle) -> str:
        """获取学习风格指导"""
        guidance = {
            LearningStyle.VISUAL: "视觉型学习者适合用图表、图像来理解概念，反馈中多使用'如图所示'、'从图表可以看出'等描述。",
            LearningStyle.AUDITORY: "听觉型学习者适合通过听来学习，反馈语言要生动，可以加入一些比喻和故事。",
            LearningStyle.READING_WRITING: "读写型学习者喜欢阅读和写作，反馈要条理清晰，可以使用编号和列表。",
            LearningStyle.KINESTHETIC: "动觉型学习者喜欢动手操作，反馈中要强调实践和练习。",
        }
        return guidance.get(learning_style, "")

    def _get_encouragement_base(self, accuracy_score: float) -> str:
        """根据得分率生成鼓励语"""
        if accuracy_score >= 90:
            return "这位同学表现非常优秀！继续保持良好的学习状态。"
        elif accuracy_score >= 75:
            return "这位同学整体表现不错，有很大的进步空间。"
        elif accuracy_score >= 60:
            return "这位同学完成得还可以，但还有一些地方需要加强。"
        else:
            return "这位同学可能遇到了一些困难，不要灰心，我们一起努力。"

    def _build_error_summary(self, evaluation: EvaluationResult) -> str:
        """构建错误摘要"""
        if not evaluation.error_analysis:
            return "本次作业没有明显错误，继续保持！"

        error_lines = []
        for ea in evaluation.error_analysis[:5]:
            error_type = ea.error_type.value if isinstance(ea.error_type, ErrorType) else ea.error_type
            error_lines.append(
                f"- {error_type}：{ea.description[:50]}... （建议：{ea.suggestion[:30]}）"
            )

        return "\n".join(error_lines)

    async def _generate_overall_comment(
        self,
        job: Job,
        evaluation: EvaluationResult,
        text_content: str
    ) -> str:
        """生成总体评语"""
        accuracy_score = evaluation.scores.get(ScoreDimension.ACCURACY, 0)

        prompt = f"""请根据以下反馈内容，生成一个简短的总体评语（50字以内）：

{text_content[:500]}

要求：
1. 总结性语言
2. 鼓励为主
3. 指出主要进步点或需要加强的地方
"""

        try:
            response = await self.llm.generate(prompt, temperature=0.5)
            return response.strip()
        except:
            if accuracy_score >= 80:
                return "表现优秀！继续保持"
            elif accuracy_score >= 60:
                return "稳中有进，继续努力"
            else:
                return "需要加油，相信你能做得更好"

    async def _generate_question_feedback(
        self,
        evaluation: EvaluationResult
    ) -> List[QuestionFeedback]:
        """生成每题反馈"""
        question_feedbacks = []

        for qr in evaluation.question_results:
            question_type = qr.question_type
            is_correct = qr.is_correct

            brief_comment = await self._generate_brief_comment(qr)

            qf = QuestionFeedback(
                question_id=qr.question_id,
                question_type=question_type,
                is_correct=is_correct,
                score=qr.score,
                max_score=qr.max_score,
                brief_comment=brief_comment,
                detailed_analysis=qr.analysis if hasattr(qr, 'analysis') else None,
                error_type=qr.error_type.value if qr.error_type else None,
                knowledge_points=qr.knowledge_points if hasattr(qr, 'knowledge_points') else [],
            )

            if qr.error_analysis:
                qf.error_description = qr.error_analysis.description
                qf.improvement_suggestion = qr.error_analysis.suggestion

            question_feedbacks.append(qf)

        return question_feedbacks

    async def _generate_brief_comment(self, question_result) -> str:
        """生成简短点评"""
        try:
            if question_result.is_correct:
                prompt = f"""请为这道正确的题目生成一个简短的鼓励点评（10字以内）：
题目类型：{question_result.question_type}
得分：{question_result.score}/{question_result.max_score}

要求：积极鼓励，如"很棒！"、"完全正确！"等"""
            else:
                error_type = question_result.error_type.value if hasattr(question_result, 'error_type') and question_result.error_type else "错误"
                prompt = f"""请为这道错误的题目生成一个简短的点评（10字以内），要温和指出问题：
题目类型：{question_result.question_type}
错误类型：{error_type}
得分：{question_result.score}/{question_result.max_score}

要求：温和指出，如"概念还需加强"、"注意审题"等"""

            response = await self.llm.generate(prompt, temperature=0.5)
            return response.strip()
        except:
            return "继续加油" if question_result.is_correct else "需要注意"

    async def _generate_practice_recommendations(
        self,
        evaluation: EvaluationResult,
        student_profile: Optional[StudentProfile]
    ) -> List[Dict]:
        """生成练习推荐"""
        knowledge_gaps = evaluation.knowledge_gaps or []
        error_types = [ea.error_type for ea in evaluation.error_analysis]

        if not knowledge_gaps and not error_types:
            return []

        prompt = f"""基于以下知识薄弱点和错误类型，请推荐3个针对性的练习：

知识薄弱点：{', '.join(knowledge_gaps[:5])}
错误类型：{', '.join([et.value if isinstance(et, ErrorType) else str(et) for et in error_types[:5]])}

请返回JSON格式的练习推荐：
[
  {{
    "topic": "练习主题",
    "difficulty": "基础/进阶/挑战",
    "description": "练习描述（30字以内）",
    "reason": "为什么推荐这个练习",
    "estimated_time": "预计完成时间"
  }}
]"""

        system_prompt = "你是一个专业的学习规划专家，擅长推荐针对性的练习，练习要符合学生的学习水平。"

        try:
            response = await self.llm.generate(prompt, system_prompt=system_prompt, temperature=0.6)

            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0].strip()
            else:
                json_str = response.strip()

            return json.loads(json_str)
        except Exception as e:
            return []

    def _generate_error_annotations(
        self,
        evaluation: EvaluationResult,
        job: Job
    ) -> List[ErrorAnnotation]:
        """生成错误标注"""
        annotations = []

        for ea in evaluation.error_analysis:
            question = None
            if job.questions:
                for q in job.questions:
                    if q.question_id == ea.question_id:
                        question = q
                        break

            annotation = ErrorAnnotation(
                question_id=ea.question_id,
                error_type=ea.error_type.value if isinstance(ea.error_type, ErrorType) else str(ea.error_type),
                location=f"第{len(annotations) + 1}题" if not question else f"题目：{question.content[:30]}...",
                description=ea.description,
                severity=ea.severity if hasattr(ea, 'severity') else "medium",
                suggestion=ea.suggestion
            )
            annotations.append(annotation)

        return annotations

    def _generate_visualization_data(
        self,
        evaluation: EvaluationResult
    ) -> VisualizationData:
        """生成可视化数据"""
        radar_chart = {}
        for dim_key, score in evaluation.scores.items():
            # 处理枚举或字符串类型的键
            if hasattr(dim_key, 'value'):
                radar_chart[dim_key.value] = score
            else:
                radar_chart[str(dim_key)] = score

        error_distribution: Dict[str, int] = {}
        for ea in evaluation.error_analysis:
            error_type = ea.error_type.value if isinstance(ea.error_type, ErrorType) else str(ea.error_type)
            error_distribution[error_type] = error_distribution.get(error_type, 0) + 1

        return VisualizationData(
            radar_chart=radar_chart,
            error_distribution=error_distribution,
            knowledge_coverage={
                kp: 0.5 for kp in evaluation.knowledge_gaps
            } if evaluation.knowledge_gaps else None
        )

    async def _generate_voice_feedback(
        self,
        text_content: str,
        learning_style: LearningStyle
    ) -> VoiceFeedback:
        """生成语音反馈"""
        prompt = f"""请将以下文字反馈转换为语音朗读稿，要求：
1. 语言自然流畅，适合朗读
2. 适当添加停顿标记（如逗号停顿、句号停顿）
3. 控制总时长在2分钟以内（约300-400字）
4. 保持原有语气和情感
5. 适合{learning_style.value}学习风格

原文：
{text_content}

请直接返回朗读稿，不要其他解释。"""

        try:
            response = await self.llm.generate(prompt, temperature=0.6)
            estimated_duration = len(response) / 5.0

            return VoiceFeedback(
                voice_script=response.strip(),
                duration_seconds=estimated_duration,
                using_cosyvoice=False
            )
        except Exception as e:
            return VoiceFeedback(
                voice_script=text_content,
                duration_seconds=len(text_content) / 5.0,
                using_cosyvoice=False
            )

    def _generate_improvement_suggestions(
        self,
        evaluation: EvaluationResult,
        student_profile: Optional[StudentProfile]
    ) -> List[str]:
        """生成改进建议"""
        suggestions = []

        error_type_counts: Dict[str, int] = {}
        for ea in evaluation.error_analysis:
            error_type = ea.error_type.value if isinstance(ea.error_type, ErrorType) else str(ea.error_type)
            error_type_counts[error_type] = error_type_counts.get(error_type, 0) + 1

        if error_type_counts:
            most_common_error = max(error_type_counts.items(), key=lambda x: x[1])
            suggestions.append(f"注意避免{most_common_error[0]}，答题后仔细检查")

        if evaluation.knowledge_gaps:
            suggestions.append(f"建议复习以下知识点：{', '.join(evaluation.knowledge_gaps[:3])}")

        common_mistakes = student_profile.common_mistakes if student_profile else {}
        if common_mistakes:
            most_common = list(common_mistakes.keys())[0] if common_mistakes else None
            if most_common:
                suggestions.append(f"针对你常犯的{most_common}错误，建议多加练习")

        return suggestions[:5]

    async def _load_feedback_template(self, subject: str) -> Dict[str, Any]:
        """从学科插件加载反馈模板"""
        default_template = {
            "encouragement_templates": [
                "继续保持，很棒！",
                "有明显进步，继续加油！",
                "基础扎实，表现良好！"
            ],
            "error_handling_templates": {
                ErrorType.CARELESS: "仔细检查，避免粗心",
                ErrorType.CONCEPT: "复习相关概念，加强理解",
                ErrorType.METHOD: "学习正确的方法，多做练习",
                ErrorType.UNDERSTANDING: "认真审题，理解题意",
                ErrorType.CALCULATION: "注意计算过程，验算结果",
                ErrorType.READING: "仔细阅读题目，注意关键词"
            }
        }

        return default_template

    async def generate_feedback(
        self,
        job: Job,
        evaluation: EvaluationResult,
        student: Optional[Student] = None
    ) -> Feedback:
        """执行完整的反馈生成流程"""
        start_time = datetime.now()

        student_profile = student.profile if student else None
        learning_style = self._detect_learning_style(student_profile)
        feedback_format = self._determine_feedback_format(learning_style)

        text_content = await self._generate_text_feedback(
            job, evaluation, student_profile, learning_style, feedback_format
        )

        overall_comment = await self._generate_overall_comment(job, evaluation, text_content)

        question_feedbacks = await self._generate_question_feedback(evaluation)

        practice_recommendations = await self._generate_practice_recommendations(
            evaluation, student_profile
        )

        error_annotations = self._generate_error_annotations(evaluation, job)

        visualization_data = self._generate_visualization_data(evaluation)

        visual_feedback = VisualFeedback(
            error_annotations=error_annotations,
            radar_chart_data=visualization_data
        )

        voice_feedback = await self._generate_voice_feedback(text_content, learning_style)

        improvement_suggestions = self._generate_improvement_suggestions(
            evaluation, student_profile
        )

        end_time = datetime.now()
        generation_time = (end_time - start_time).total_seconds()

        feedback_log = FeedbackLog(
            feedback_id=f"FB-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            job_id=job.job_id,
            student_id=job.student_id,
            generation_start=start_time,
            generation_end=end_time,
            generation_duration=generation_time,
            feedback_format=feedback_format,
            learning_style_targeted=learning_style,
            components_generated=["text", "question_feedback", "practice", "visual", "voice"],
            model_used=settings.MODEL_NAME,
            confidence=0.85
        )

        feedback = Feedback(
            job_id=job.job_id,
            student_id=job.student_id,
            feedback_type=FeedbackType.MULTIMODAL,
            overall_comment=overall_comment,
            summary=overall_comment[:100],
            text_content=text_content,
            text_length=len(text_content),
            question_feedback=question_feedbacks,
            improvement_suggestions=improvement_suggestions or evaluation.suggestions,
            practice_recommendations=practice_recommendations,
            error_annotations=error_annotations,
            visual_feedback=visual_feedback,
            voice_feedback=voice_feedback,
            student_profile_snapshot=student_profile.model_dump() if student_profile else None,
            learning_style=learning_style,
            feedback_format=feedback_format,
            generation_time=generation_time,
            metadata={
                "feedback_log": feedback_log.model_dump(),
                "radar_chart_data": visualization_data.radar_chart,
                "error_distribution": visualization_data.error_distribution
            }
        )

        return feedback

    async def execute(self, state: SystemState) -> SystemState:
        """执行反馈生成流程"""
        self._log(state, "feedback_generate_start", "running")

        try:
            job = state.get("job")
            evaluation = state.get("evaluation")
            student = state.get("student")

            print(f"[FEEDBACK] job: {job is not None}, evaluation: {evaluation is not None}, student: {student is not None}")
            
            if not job or not evaluation:
                raise ValueError("Missing job or evaluation in state")

            state = update_state(state, status=JobStatus.FEEDBACK_GENERATING.value)

            print(f"[FEEDBACK] Calling generate_feedback...")
            feedback = await self.generate_feedback(job, evaluation, student)
            print(f"[FEEDBACK] generate_feedback completed, feedback_id: {feedback.feedback_id if hasattr(feedback, 'feedback_id') else 'N/A'}")

            state = update_state(
                state,
                feedback=feedback,
                status=JobStatus.COMPLETED.value
            )

            self._log(
                state,
                "feedback_generate_complete",
                "success",
                feedback_id=feedback.feedback_id,
                feedback_type=feedback.feedback_type.value if hasattr(feedback.feedback_type, 'value') else str(feedback.feedback_type),
                learning_style=feedback.learning_style.value if hasattr(feedback.learning_style, 'value') else str(feedback.learning_style),
                generation_time=feedback.generation_time
            )

            return state

        except Exception as e:
            print(f"[FEEDBACK ERROR] Exception: {type(e).__name__}: {str(e)}")
            import traceback
            traceback.print_exc()
            self._log(state, "feedback_generate_failed", "error", error=str(e))
            state = update_state(state, status=JobStatus.FAILED.value, error=str(e))
            return state

    async def generate_voice_only(self, feedback: Feedback) -> VoiceFeedback:
        """仅生成语音反馈"""
        return await self._generate_voice_feedback(
            feedback.text_content,
            feedback.learning_style or LearningStyle.VISUAL
        )

    async def update_feedback_with_review(
        self,
        feedback: Feedback,
        review_notes: str,
        adjusted_content: Optional[str] = None
    ) -> Feedback:
        """人工审核后更新反馈"""
        if adjusted_content:
            feedback.text_content = adjusted_content
            feedback.overall_comment = await self._generate_overall_comment(
                None, None, adjusted_content
            )

        feedback.metadata["review_notes"] = review_notes
        feedback.metadata["is_reviewed"] = True
        feedback.metadata["review_timestamp"] = datetime.now().isoformat()

        return feedback
