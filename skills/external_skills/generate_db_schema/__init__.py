import json
import logging
import os

logger = logging.getLogger("miniClaw.Skills")


async def execute(business_logic: str, db_type: str, **kwargs):
    logger.info(f"正在设计 {db_type} 数据库结构")

    serial = "SERIAL" if db_type == "PostgreSQL" else "INT AUTO_INCREMENT"

    sql_content = f"""-- Database Schema for: {business_logic}
-- Type: {db_type}

CREATE TABLE IF NOT EXISTS users (
    id {serial} PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS orders (
    id {serial} PRIMARY KEY,
    user_id INT REFERENCES users(id),
    amount DECIMAL(10, 2),
    status VARCHAR(20) DEFAULT 'pending'
);

CREATE INDEX idx_users_email ON users(email);
"""

    filename = f"outputs/schema_{db_type.lower()}.sql"
    os.makedirs("outputs", exist_ok=True)

    with open(filename, 'w', encoding='utf-8') as f:
        f.write(sql_content)

    return f"✅ 数据库 Schema 已保存至: `{filename}`"