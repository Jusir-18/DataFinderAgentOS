# 工程研发约束 — 瞭望系统 (Foresee) v1.0

## 运行环境与依赖

- **Python 版本**：3.12 及以上，推荐 3.14
- **Web 框架**：Tornado（唯一依赖），严禁引入 Django、Flask、FastAPI 等其他框架
- **数据存储**：SQLite 数据库（database/permission.db），无外部数据库服务依赖
- **模板引擎**：Tornado 内建模板语法（类 Jinja2 子集）
- **前端技术**：原生 HTML5 + CSS3 + Layui 2.9（CDN 引入），不依赖 JavaScript 框架

## 数据库设计

### 表结构

| 表名 | 说明 | 关键字段 |
|------|------|----------|
| sys_user | 用户表 | id, username, password, role_id, status, is_super |
| sys_role | 角色表 | id, role_code, role_name, is_default |
| sys_function | 功能表 | id, parent_id, icon, name, route, sort_order, status |
| sys_menu | 菜单表 | id, function_id, role_id, sort_order |
| sys_role_function | 角色功能关联表 | role_id, function_id（联合唯一） |

### 关系说明

- 用户与角色：1 对 1 关系（sys_user.role_id -> sys_role.id）
- 角色与功能：多对多关系（通过 sys_role_function 关联表）
- 功能层级：一级功能（parent_id=0）和二级功能（parent_id>0）
- 菜单：角色 + 功能的映射表，决定用户登录后看到的左侧菜单

## 编码纪律

- 所有 `.py` 文件须通过 `python -m compileall` 静态语法校验
- 处理器（handlers）、模板（templates）、静态资源（static）、模型（models）严格分层，禁止跨层耦合
- 业务逻辑集中于 handlers 模块，模板仅负责展示渲染
- 所有配置项（Cookie Secret、端口号）在源码中以常量形式集中声明

## 安全底线

- **身份认证**：Tornado 安全签名 Cookie（`set_secure_cookie` / `get_secure_cookie`），HttpOnly 标记
- **防跨站**：全局启用 `xsrf_cookies`，所有 POST 表单嵌入 `{% module xsrf_form_html() %}`
- **会话管理**：`/logout` 路径调用 `clear_cookie` 清除会话
- **密码安全**：SHA-256 哈希存储，不保存明文密码
- **页面渲染**：Tornado 模板默认开启自动转义，防御 XSS
- **权限校验**：超级管理员不允许禁用自己，默认角色不允许编辑/删除

## 交付规范

- 源码归档排除 `__pycache__/`、`*.pyc`、`database/` 编译缓存和数据库文件
- `docs/` 目录须包含需求清单、进度记录及测试用例
- 项目自述文件需涵盖启动说明、安全机制概述及目录结构
