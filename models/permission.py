import hashlib
import json
import os
from models.db import get_connection, init_db


def hash_password(password):
    """密码加密"""
    return hashlib.sha256(password.encode('utf-8')).hexdigest()


def seed_data():
    """初始化种子数据"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # 禁用外键检查以便批量插入数据
    cursor.execute("PRAGMA foreign_keys = OFF")

    # 检查是否已有种子数据
    cursor.execute("SELECT COUNT(*) FROM sys_user")
    if cursor.fetchone()[0] > 0:
        cursor.execute("PRAGMA foreign_keys = ON")
        conn.close()
        return

    # 插入默认用户（admin 超级管理员）
    cursor.execute(
        "INSERT INTO sys_user (username, password, nickname, is_super, status) VALUES (?, ?, ?, ?, ?)",
        ("admin", hash_password("admin123"), "超级管理员", 1, 1)
    )

    # 插入默认角色
    cursor.execute(
        "INSERT INTO sys_role (role_code, role_name, description, is_default, status) VALUES (?, ?, ?, ?, ?)",
        ("admin", "系统管理员", "后台管理系统超级管理员", 1, 1)
    )
    admin_role_id = cursor.lastrowid

    cursor.execute(
        "INSERT INTO sys_role (role_code, role_name, description, is_default, status) VALUES (?, ?, ?, ?, ?)",
        ("user", "普通用户", "前台用户侧普通用户", 1, 1)
    )
    user_role_id = cursor.lastrowid

    # 将 admin 用户关联到 admin 角色
    cursor.execute("UPDATE sys_user SET role_id = ? WHERE username = ?", (admin_role_id, "admin"))

    # 插入默认功能（一级 + 二级）
    functions = [
        (0, "fa-solid fa-users", "用户管理", "/admin/user", 1),
        (0, "fa-solid fa-user-tag", "角色管理", "/admin/role", 2),
        (0, "fa-solid fa-layer-group", "功能管理", "/admin/function", 3),
        (0, "fa-solid fa-bars", "菜单管理", "/admin/menu", 4),
        (0, "fa-solid fa-chart-line", "数据概览", "/admin/dashboard", 5),
        (0, "fa-solid fa-gear", "系统设置", "/admin/settings", 6),
        # 二级功能
        (1, "", "用户列表", "/admin/user/list", 1),
        (1, "", "新增用户", "/admin/user/create", 2),
        (1, "", "编辑用户", "/admin/user/edit", 3),
        (2, "", "角色列表", "/admin/role/list", 1),
        (2, "", "角色权限", "/admin/role/permissions", 2),
        (3, "", "功能列表", "/admin/function/list", 1),
        (4, "", "菜单排序", "/admin/menu/sort", 1),
    ]

    func_ids = []
    for parent_id, icon, name, route, sort_order in functions:
        if parent_id == 0:
            cursor.execute(
                "INSERT INTO sys_function (parent_id, icon, name, route, sort_order, status) VALUES (?, ?, ?, ?, ?, ?)",
                (parent_id, icon, name, route, sort_order, 1)
            )
            func_ids.append(cursor.lastrowid)
        else:
            cursor.execute(
                "INSERT INTO sys_function (parent_id, icon, name, route, sort_order, status) VALUES (?, ?, ?, ?, ?, ?)",
                (parent_id, icon, name, route, sort_order, 1)
            )
            func_ids.append(cursor.lastrowid)

    # 插入默认菜单（admin 角色关联所有一级功能）
    level1_func_ids = [func_ids[i] for i in range(6)]  # 前6个是一级功能
    for func_id in level1_func_ids:
        cursor.execute(
            "INSERT INTO sys_menu (function_id, role_id, sort_order) VALUES (?, ?, ?)",
            (func_id, admin_role_id, level1_func_ids.index(func_id) + 1)
        )

    cursor.execute("PRAGMA foreign_keys = ON")
    
    conn.commit()
    conn.close()


def seed_watch_data():
    """初始化瞭望源种子数据（每次启动都检查）"""
    conn = get_connection()
    cursor = conn.cursor()

    # 检查是否已有百度新闻瞭望源
    cursor.execute("SELECT COUNT(*) FROM watch_sources WHERE name = ?", ("百度新闻",))
    if cursor.fetchone()[0] == 0:
        baidu_headers = json.dumps({
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Encoding": "gzip, deflate, br, zstd",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Host": "www.baidu.com",
            "Pragma": "no-cache",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Upgrade-Insecure-Requests": "1",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
            "sec-ch-ua": '"Not)A;Brand";v="8", "Chromium";v="138"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"'
        }, ensure_ascii=False)
        cursor.execute(
            "INSERT INTO watch_sources (name, url, method, headers, description, status) VALUES (?, ?, ?, ?, ?, ?)",
            ("百度新闻", "https://www.baidu.com/s?rtt=1&bsst=1&cl=2&tkn=news&rsv_dl=ns_pc&word={keyword}&pn={pn}",
             "GET", baidu_headers, "百度新闻搜索采集源，支持关键词和分页参数", 1)
        )
        conn.commit()
        print("[Seed] 百度新闻瞭望源已落库")
    else:
        print("[Seed] 百度新闻瞭望源已存在，跳过")

    conn.close()


def init_all():
    """初始化数据库和种子数据"""
    # 确保 database 目录存在
    db_dir = os.path.join(os.path.dirname(__file__), '..', 'database')
    db_dir = os.path.abspath(db_dir)
    os.makedirs(db_dir, exist_ok=True)
    
    # 更新 DB_PATH
    import models.db
    models.db.DB_PATH = os.path.join(db_dir, 'permission.db')
    
    models.db.init_db()
    seed_data()
    seed_watch_data()
    
    # 初始化数字员工
    from models.digital_employee import init_digital_employee_table, seed_digital_employees
    init_digital_employee_table()
    seed_digital_employees()
