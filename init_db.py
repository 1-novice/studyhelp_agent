#!/usr/bin/env python3
"""
初始化MySQL数据库和表结构
"""
import pymysql
import sys

DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "yln050906",
}

DATABASE_NAME = "studyhelp"

TABLES = {
    "jobs": """
    CREATE TABLE IF NOT EXISTS jobs (
        job_id VARCHAR(100) PRIMARY KEY,
        student_id VARCHAR(50) NOT NULL,
        subject VARCHAR(50) NOT NULL,
        grade VARCHAR(20),
        job_type VARCHAR(50),
        status VARCHAR(30) NOT NULL,
        file_path TEXT,
        file_type VARCHAR(20),
        questions_data JSON,
        total_score FLOAT,
        max_total_score FLOAT,
        parsing_time FLOAT,
        parsing_accuracy FLOAT,
        error_message TEXT,
        pending_review_items JSON,
        job_metadata JSON,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        INDEX idx_student_id (student_id),
        INDEX idx_subject (subject)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """,
    "evaluations": """
    CREATE TABLE IF NOT EXISTS evaluations (
        evaluation_id VARCHAR(100) PRIMARY KEY,
        job_id VARCHAR(100) NOT NULL,
        scores JSON,
        total_score FLOAT,
        max_score FLOAT,
        question_results JSON,
        error_analysis JSON,
        knowledge_gaps JSON,
        suggestions JSON,
        evaluation_time FLOAT,
        model_used VARCHAR(50),
        confidence FLOAT,
        statistics JSON,
        log JSON,
        pending_review BOOLEAN DEFAULT FALSE,
        review_notes TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        INDEX idx_job_id (job_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """,
    "feedbacks": """
    CREATE TABLE IF NOT EXISTS feedbacks (
        feedback_id VARCHAR(100) PRIMARY KEY,
        job_id VARCHAR(100) NOT NULL,
        student_id VARCHAR(50) NOT NULL,
        feedback_type VARCHAR(20),
        overall_comment TEXT,
        summary TEXT,
        text_content TEXT,
        text_length INT,
        question_feedback JSON,
        improvement_suggestions JSON,
        practice_recommendations JSON,
        error_annotations JSON,
        visual_feedback_data JSON,
        voice_feedback_data JSON,
        student_profile_snapshot JSON,
        learning_style VARCHAR(30),
        feedback_format VARCHAR(20),
        voice_path VARCHAR(200),
        generation_time FLOAT,
        feedback_metadata JSON,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        INDEX idx_job_id (job_id),
        INDEX idx_student_id (student_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """,
    "students": """
    CREATE TABLE IF NOT EXISTS students (
        student_id VARCHAR(50) PRIMARY KEY,
        name VARCHAR(100),
        grade VARCHAR(20),
        learning_style VARCHAR(30),
        strengths JSON,
        weaknesses JSON,
        common_mistakes JSON,
        preferred_feedback_type VARCHAR(20),
        total_jobs_completed INT DEFAULT 0,
        average_score FLOAT,
        error_stats JSON,
        weak_knowledge JSON,
        student_metadata JSON,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """,
    "trace_logs": """
    CREATE TABLE IF NOT EXISTS trace_logs (
        id INT PRIMARY KEY AUTO_INCREMENT,
        trace_id VARCHAR(100) NOT NULL,
        agent_name VARCHAR(50),
        action VARCHAR(100),
        status VARCHAR(20),
        details JSON,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        INDEX idx_trace_id (trace_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """,
    "evaluation_statistics": """
    CREATE TABLE IF NOT EXISTS evaluation_statistics (
        id INT PRIMARY KEY AUTO_INCREMENT,
        evaluation_id VARCHAR(100),
        total_questions INT,
        correct_count INT,
        error_count INT,
        error_type_distribution JSON,
        knowledge_point_coverage JSON,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        INDEX idx_evaluation_id (evaluation_id),
        FOREIGN KEY (evaluation_id) REFERENCES evaluations(evaluation_id) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """
}


def init_database():
    print("=" * 60)
    print("  StudyHelp Agent - 数据库初始化")
    print("=" * 60)

    try:
        print(f"\n正在连接 MySQL ({DB_CONFIG['host']}:{DB_CONFIG['port']})...")
        conn = pymysql.connect(**DB_CONFIG)
        cursor = conn.cursor()
        print("✓ 连接成功")

        print(f"\n正在创建数据库 '{DATABASE_NAME}'...")
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DATABASE_NAME} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        print(f"✓ 数据库 '{DATABASE_NAME}' 创建成功")

        cursor.execute(f"USE {DATABASE_NAME}")
        print(f"✓ 使用数据库 '{DATABASE_NAME}'")

        print("\n正在创建表结构...")
        for table_name, create_sql in TABLES.items():
            cursor.execute(create_sql)
            print(f"  ✓ 表 '{table_name}' 创建成功")

        conn.commit()
        cursor.close()
        conn.close()

        print("\n" + "=" * 60)
        print("  ✓ 数据库初始化完成！")
        print("=" * 60)
        return True

    except pymysql.Error as e:
        print(f"\n✗ 数据库初始化失败: {e}")
        print("\n请确保:")
        print("  1. MySQL 服务已启动")
        print("  2. 配置正确的用户名和密码")
        print("  3. 用户有创建数据库的权限")
        return False


if __name__ == "__main__":
    success = init_database()
    sys.exit(0 if success else 1)
