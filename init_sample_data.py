#!/usr/bin/env python3
"""
初始化示例数据，确保项目可以正常运行
"""
import asyncio
import sys
import uuid
from datetime import datetime

sys.path.insert(0, '.')

from src.services.database import AsyncSessionLocal, StudentTable, JobTable, EvaluationTable, FeedbackTable
from sqlalchemy import select


async def init_sample_data():
    print("=" * 60)
    print("  StudyHelp Agent - 示例数据初始化")
    print("=" * 60)

    async with AsyncSessionLocal() as session:
        try:
            # 1. 创建示例学生
            print("\n正在创建示例学生...")
            student_id = "S001"
            result = await session.execute(select(StudentTable).where(StudentTable.student_id == student_id))
            existing_student = result.scalar_one_or_none()

            if not existing_student:
                student = StudentTable(
                    student_id=student_id,
                    name="张三",
                    grade="初一",
                    learning_style="视觉型",
                    strengths=["计算能力", "几何图形"],
                    weaknesses=["应用题理解", "代数变换"],
                    common_mistakes=["粗心大意", "审题不清"],
                    preferred_feedback_type="详细",
                    total_jobs_completed=0,
                    average_score=0.0,
                    error_stats={"粗心": 15, "概念混淆": 8, "方法错误": 5, "理解偏差": 3},
                    weak_knowledge=["一元二次方程求解", "正比例与反比例函数", "几何证明"],
                    student_metadata={}
                )
                session.add(student)
                print("  ✓ 学生 '张三' 创建成功")
            else:
                print("  - 学生 '张三' 已存在，跳过")

            # 2. 创建另一个示例学生
            student_id_2 = "S002"
            result = await session.execute(select(StudentTable).where(StudentTable.student_id == student_id_2))
            existing_student_2 = result.scalar_one_or_none()

            if not existing_student_2:
                student_2 = StudentTable(
                    student_id=student_id_2,
                    name="李四",
                    grade="初二",
                    learning_style="听觉型",
                    strengths=["阅读理解", "代数运算"],
                    weaknesses=["几何证明", "空间想象"],
                    common_mistakes=["符号错误", "计算失误"],
                    preferred_feedback_type="简洁",
                    total_jobs_completed=0,
                    average_score=0.0,
                    error_stats={"计算错误": 12, "符号错误": 10, "概念误解": 6},
                    weak_knowledge=["勾股定理应用", "相似三角形证明"],
                    student_metadata={}
                )
                session.add(student_2)
                print("  ✓ 学生 '李四' 创建成功")
            else:
                print("  - 学生 '李四' 已存在，跳过")

            await session.commit()

            print("\n" + "=" * 60)
            print("  ✓ 示例数据初始化完成！")
            print("=" * 60)
            print("\n现在你可以使用以下数据进行测试:")
            print("  - 学生ID: S001 (张三), S002 (李四)")
            print("  - 支持学科: 数学, 语文, 英语")
            print("\n下一步: 启动服务，上传你的作业文件进行测试！")

        except Exception as e:
            await session.rollback()
            print(f"\n✗ 初始化失败: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(init_sample_data())
