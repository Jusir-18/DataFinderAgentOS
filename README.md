# 智能瞭望与智能问数系统 v0.3

基于 Tornado 框架构建的企业级后台管理系统，集成瞭望采集、模型引擎、数据仓库、数字员工等核心能力模块。

## 系统架构

```
├── app.py                 # 应用入口 & 路由注册
├── config/                # 应用配置模块
│   ├── app.py             # 应用基础配置
│   ├── openai.py          # OpenAI 模型配置
│   └── security.py        # 安全配置
├── handlers/              # 业务处理器
│   ├── auth.py            # 认证登录（用户端 + 管理端）
│   ├── admin.py           # 后台仪表盘
│   ├── user.py            # 用户管理 CRUD
│   ├── role.py            # 角色管理 & 功能授权
│   ├── function.py        # 功能管理（树形结构）
│   ├── menu.py            # 菜单配置 & 预览
│   ├── watch_source.py    # 瞭望源管理
│   ├── watch.py           # 瞭望采集 & 结果管理
│   ├── model_engine.py    # 模型引擎（含 SSE 流式对话）
│   ├── data_warehouse.py  # 数据仓库（含 SSE 流式查询）
│   ├── digital_employee.py# 数字员工（含文件上传、CRUD、SSE 测试）
│   └── user_chat.py       # 用户对话管理
├── models/                # 数据模型 & 数据库
│   ├── db.py              # 数据库连接 & 基础操作
│   ├── permission.py      # 权限模型（用户/角色/功能/菜单）
│   └── digital_employee.py# 数字员工数据模型
├── templates/             # Jinja2 模板
│   ├── admin/             # 管理端首页 & 登录
│   ├── login.html         # 用户端登录
│   ├── register.html      # 用户注册
│   ├── digital_employee.html
│   ├── watch_manage.html
│   ├── model_engine.html
│   ├── data_warehouse.html
│   └── ...
├── static/                # 静态资源
│   └── css/style.css      # 全局样式
├── utils/                 # 工具模块
│   ├── scraper.py         # 通用爬虫引擎
│   └── deep_collect.py    # 深度采集模块
├── database/              # SQLite 数据库文件
├── data/                  # 数据目录
└── docs/                  # 项目文档
```

## 核心功能

### 1. 权限管理子系统（RBAC）
- 用户管理 — 查询、新增、编辑、禁用、分页搜索
- 角色管理 — CRUD + 树形功能授权绑定
- 功能管理 — 二级功能树形结构，支持启用/禁用
- 菜单管理 — 按角色配置菜单布局，支持实时预览
- 基于 Cookie 的会话认证 + XSRF 防护

### 2. 瞭望采集系统
- 瞭望源管理 — 管理数据源和采集配置
- 瞭望采集 — 运行采集任务，查看采集结果

### 3. 模型引擎
- 模型管理 — 管理 AI 模型配置
- SSE 流式对话 — 支持实时流式输出
- 模型统计 — 使用情况统计面板

### 4. 数据仓库
- 数据源管理 — 注册和管理数据源
- 流式查询 — SSE 实时查询结果推送

### 5. 数字员工
- 数字员工管理 — CRUD + 文件上传
- SSE 流式测试 — 实时对话测试接口

### 6. 用户端
- 用户注册/登录
- 对话管理 — 多轮对话记录与历史
- SSE 流式聊天接口

## 快速启动

### 环境要求
- Python 3.10+
- 依赖：`tornado`, `openai`, `crawl4ai`, `pillow`

### 安装 & 运行

```bash
# 克隆仓库
git clone https://github.com/Jusir-18/DataFinderAgentOS.git
cd DataFinderAgentOS

# 安装依赖
pip install tornado openai crawl4ai pillow

# 启动服务
python app.py
```

服务默认运行在 `http://localhost:8888`。

### 默认管理员

| 账号 | 密码 |
|------|------|
| `admin` | `admin123` |

## 页面路由

| 路径 | 说明 |
|------|------|
| `/login` | 用户端登录 |
| `/register` | 用户注册 |
| `/admin` | 管理后台仪表盘 |
| `/admin/user` | 用户管理 |
| `/admin/role` | 角色管理 |
| `/admin/function` | 功能管理 |
| `/admin/menu` | 菜单配置 |
| `/admin/watch-source` | 瞭望源管理 |
| `/admin/watch` | 瞭望采集 |
| `/admin/model-engine` | 模型引擎 |
| `/admin/data-warehouse` | 数据仓库 |
| `/admin/digital-employee` | 数字员工 |
| `/user-chat` | 用户智能对话 |

## 技术栈

- **后端框架**: Tornado
- **数据库**: SQLite（自带 `database/permission.db`）
- **模板引擎**: Tornado 内置模板
- **前端 UI**: Layui + 自定义 CSS
- **认证方式**: Cookie + XSRF Token
- **AI 集成**: OpenAI API（支持 SSE 流式输出）
- **数据采集**: Crawl4AI

## 项目状态

当前版本：**v0.3** — 实训交付版本，已完成基础 RBAC 权限管理、瞭望采集、模型引擎、数据仓库和数字员工模块，迭代中。
