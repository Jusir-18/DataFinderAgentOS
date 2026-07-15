import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'database', 'permission.db')


def get_connection():
    """获取数据库连接"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """初始化数据库表结构"""
    conn = get_connection()
    cursor = conn.cursor()

    # 用户表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sys_user (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username VARCHAR(50) UNIQUE NOT NULL,
            password VARCHAR(255) NOT NULL,
            nickname VARCHAR(50),
            phone VARCHAR(20),
            email VARCHAR(100),
            role_id INTEGER DEFAULT 1,
            status INTEGER DEFAULT 1,
            is_super INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 角色表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sys_role (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role_code VARCHAR(50) UNIQUE NOT NULL,
            role_name VARCHAR(100) NOT NULL,
            description VARCHAR(255),
            status INTEGER DEFAULT 1,
            is_default INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 功能表（一级+二级） - 去掉自引用外键以避免插入顺序问题
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sys_function (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            parent_id INTEGER DEFAULT 0,
            icon VARCHAR(50),
            name VARCHAR(100) NOT NULL,
            route VARCHAR(255),
            sort_order INTEGER DEFAULT 0,
            status INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 菜单表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sys_menu (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            function_id INTEGER NOT NULL,
            role_id INTEGER NOT NULL,
            sort_order INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (function_id) REFERENCES sys_function(id),
            FOREIGN KEY (role_id) REFERENCES sys_role(id)
        )
    ''')

    # 角色-功能关联表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sys_role_function (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role_id INTEGER NOT NULL,
            function_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (role_id) REFERENCES sys_role(id),
            FOREIGN KEY (function_id) REFERENCES sys_function(id),
            UNIQUE(role_id, function_id)
        )
    ''')

    # 瞭望源管理表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS watch_sources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(100) NOT NULL,
            url TEXT NOT NULL,
            method VARCHAR(10) DEFAULT 'GET',
            headers TEXT,
            description VARCHAR(255),
            status INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 瞭望采集记录表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS watch_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id INTEGER,
            keyword VARCHAR(200),
            page_num INTEGER DEFAULT 0,
            result_data TEXT,
            status VARCHAR(20) DEFAULT 'success',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (source_id) REFERENCES watch_sources(id)
        )
    ''')

    # 模型引擎表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS model_engines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(100) NOT NULL,
            provider VARCHAR(50) DEFAULT 'openai',
            api_base TEXT NOT NULL,
            api_key VARCHAR(255) NOT NULL,
            model_name VARCHAR(100) NOT NULL,
            description VARCHAR(255),
            is_default INTEGER DEFAULT 0,
            status INTEGER DEFAULT 1,
            max_tokens INTEGER DEFAULT 4096,
            temperature REAL DEFAULT 0.7,
            total_prompt_tokens INTEGER DEFAULT 0,
            total_completion_tokens INTEGER DEFAULT 0,
            request_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 数据仓库表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS data_warehouse (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title VARCHAR(500) NOT NULL,
            url TEXT,
            summary TEXT,
            source_name VARCHAR(100),
           keyword VARCHAR(200),
            deep_collected INTEGER DEFAULT 0,
           raw_data TEXT,
            tags VARCHAR(255),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')


    # 聊天会话表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chat_conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title VARCHAR(200) DEFAULT '新对话',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES sys_user(id)
        )
    ''')

    # 聊天消息表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER NOT NULL,
            role VARCHAR(20) NOT NULL,
            content TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (conversation_id) REFERENCES chat_conversations(id)
        )
    ''')


    cursor.execute('''
        CREATE TABLE IF NOT EXISTS deep_collection_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            warehouse_id INTEGER NOT NULL,
            status VARCHAR(20) DEFAULT 'pending',
            progress INTEGER DEFAULT 0,
            current_step VARCHAR(100),
            employee_name VARCHAR(100),
            employee_id INTEGER,
            log TEXT,
            result_summary TEXT,
            started_at TIMESTAMP,
            completed_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (warehouse_id) REFERENCES data_warehouse(id)
        )
    ''')

    # 深度采集数据详情表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS deep_collection_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER NOT NULL,
            warehouse_id INTEGER NOT NULL,
            title TEXT,
            content TEXT,
            author VARCHAR(200),
            publish_time VARCHAR(100),
            source_url TEXT,
            images TEXT,
            extra_data TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (task_id) REFERENCES deep_collection_tasks(id),
            FOREIGN KEY (warehouse_id) REFERENCES data_warehouse(id)
        )
    ''')

    # 尝试添加 deep_collected 列（兼容已有数据库）
    try:
        cursor.execute("ALTER TABLE data_warehouse ADD COLUMN deep_collected INTEGER DEFAULT 0")
    except Exception:
        pass  # 列已存在
    conn.commit()
    conn.close()
