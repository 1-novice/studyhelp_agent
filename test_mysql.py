import pymysql

DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "yln050906",  # 确认这里是纯半角英文+数字，没有隐藏字符
    "charset": "utf8mb4"      # 关键：指定字符集
}

try:
    conn = pymysql.connect(**DB_CONFIG)
    print("✅ 连接成功!")
    conn.close()
except pymysql.Error as e:
    print(f"❌ 连接失败: {e}")