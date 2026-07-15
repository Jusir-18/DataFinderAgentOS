import os
from models.db import get_connection


def init_digital_employee_table():
    """初始化数字员工表"""
    conn = get_connection()
    cursor = conn.cursor()

    # 数字员工表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS digital_employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(100) NOT NULL,
            type VARCHAR(20) NOT NULL,
            description TEXT,
            
            -- LLM-based 类型字段
            llm_model_name VARCHAR(200),
            llm_api_base TEXT,
            llm_api_key VARCHAR(500),
            llm_prompt TEXT,
            llm_skill VARCHAR(200),
            llm_crawl4ai_config TEXT,
            
            -- API-based 类型字段
            api_url TEXT,
            api_method VARCHAR(10) DEFAULT 'POST',
            api_headers TEXT,
            api_request_template TEXT,
            api_response_parser TEXT,
            
            -- 系统字段
            status INTEGER DEFAULT 1,
            priority INTEGER DEFAULT 0,
            config JSON,
            metadata JSON,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()
    conn.close()


def seed_digital_employees():
    """初始化种子数据"""
    conn = get_connection()
    cursor = conn.cursor()

    # 检查是否已有数据
    cursor.execute("SELECT COUNT(*) FROM digital_employees")
    if cursor.fetchone()[0] > 0:
        conn.close()
        return

    # 插入示例 LLM-based 数字员工
    cursor.execute("""
        INSERT INTO digital_employees 
        (name, type, description, llm_model_name, llm_api_base, llm_api_key, llm_prompt, llm_skill, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "市场调研助手",
        "llm_based",
        "基于大语言模型的市场调研数字员工，可自动分析行业趋势和竞品动态",
        "gpt-4o",
        "https://api.openai.com/v1",
        "sk-demo-key-example",
        "你是一个市场调研专家，请根据提供的信息生成详细的分析报告。重点关注：1.市场趋势 2.主要竞争对手 3.机会点分析",
        "market_analysis,sentiment_analysis",
        1
    ))

    # 插入示例 API-based 数字员工
    cursor.execute("""
        INSERT INTO digital_employees 
        (name, type, description, api_url, api_method, api_headers, api_request_template, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "天气预报员",
        "api_based",
        "通过外部 API 获取实时天气数据的数字员工",
        "https://api.weather.com/v1/current",
        "GET",
        '{"Authorization": "Bearer your-api-key", "Content-Type": "application/json"}',
        '{"city": "{city}", "units": "metric"}',
        1
    ))

    conn.commit()
    conn.close()
