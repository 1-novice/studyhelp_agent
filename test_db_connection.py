#!/usr/bin/env python3
"""测试数据库连接"""
import asyncio
import sys

sys.path.insert(0, '.')

from src.services.database import engine

async def test_connection():
    try:
        print("Testing MySQL 连接数据库...")
        async with engine.connect() as conn:
            result = await conn.execute("SELECT 1")
            print("✓ MySQL 连接成功！")
        return True
    except Exception as e:
        print(f"✗ MySQL 连接失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    asyncio.run(test_connection())
