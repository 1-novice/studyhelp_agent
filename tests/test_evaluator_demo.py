"""测试脚本 - 验证EvaluatorAgent功能演示
"""
import sys
import asyncio
from datetime import datetime
from src.models.job import Job, JobStatus, Question, QuestionType
from src.models.evaluation import ScoreDimension, ErrorType
from src.agents.evaluator import EvaluatorAgent
from src.core.state import create_initial_state


async def demo_evaluator():
    """EvaluatorAgent功能演示"""
    print("=" * 60)
    print("StudyHelp Agent - EvaluatorAgent 功能演示")
    print("=" * 60)

    # 创建测试作业
    print("\n1. 创建测试作业")
    questions = [
        Question(
            question_id="q1",
            type=QuestionType.CHOICE,
            content="1 + 1 = ?",
            options={"A": "1", "B": "2", "C": "3", "D": "4"},
            correct_answer="B",
            student_answer="B",
            knowledge_points=["基础加法"],
        ),
        Question(
            question_id="q2",
            type=QuestionType.CHOICE,
            content="2 × 3 = ?",
            options={"A": "5", "B": "6", "C": "7", "D": "8"},
            correct_answer="B",
            student_answer="A",
            knowledge_points=["乘法"],
        ),
        Question(
            question_id="q3",
            type=QuestionType.FILL_BLANK,
            content="圆的面积公式是：____",
            correct_answer="πr²",
            student_answer="2πr",
            knowledge_points=["圆的面积", "周长"],
        ),
    ]

    job = Job(
        job_id="JOB-DEMO-001",
        student_id="S-DEMO-001",
        subject="数学",
        questions=questions,
    )

    print(f"   作业ID: {job.job_id}")
    print(f"   学科: {job.subject}")
    print(f"   题目数: {len(job.questions)}")

    # 创建EvaluatorAgent
    print("\n2. 初始化EvaluatorAgent")
    evaluator = EvaluatorAgent()

    # 执行评价
    print("\n3. 执行作业评价...")
    try:
        evaluation = await evaluator.evaluate(job, "数学")
        print("   ✓ 评价完成")

        # 显示评价结果
        print("\n4. 评价结果")
        print(f"   总分: {evaluation.total_score} / {evaluation.max_score}")
        print(f"   评价时间: {evaluation.evaluation_time:.2f}秒")
        print(f"   置信度: {evaluation.confidence:.2f}")

        print("\n   各维度得分:")
        for dim, score in evaluation.scores.items():
            print(f"   - {dim.value}: {score}")

        print(f"\n   各题结果:")
        for qr in evaluation.question_results:
            status = "✓" if qr.is_correct else "✗"
            print(f"   {status} 题目{qr.question_id} ({qr.question_type}): {qr.score}/{qr.max_score}")

        print(f"\n   错误分析:")
        for ea in evaluation.error_analysis:
            print(f"   - 题目{ea.question_id}:")
            print(f"     类型: {ea.error_type}")
            print(f"     描述: {ea.description}")
            print(f"     根源: {ea.root_cause}")

        print(f"\n   知识薄弱点: {', '.join(evaluation.knowledge_gaps)}")

        print(f"\n   改进建议:")
        for i, suggestion in enumerate(evaluation.suggestions):
            print(f"   {i+1}. {suggestion}")

        if evaluation.statistics:
            print(f"\n   评价统计:")
            print(f"   - 总题数: {evaluation.statistics.total_questions}")
            print(f"   - 正确: {evaluation.statistics.correct_count}")
            print(f"   - 错误: {evaluation.statistics.error_count}")
            if evaluation.statistics.error_type_distribution:
                print(f"   - 错误类型分布:")
                for et, count in evaluation.statistics.error_type_distribution.items():
                    print(f"     {et.value}: {count}")

        print("\n" + "=" * 60)
        print("功能演示完成!")
        print("=" * 60)

        return evaluation

    except Exception as e:
        print(f"   ✗ 评价出错: {e}")
        import traceback
        print(traceback.format_exc())
        return None


if __name__ == "__main__":
    asyncio.run(demo_evaluator())
