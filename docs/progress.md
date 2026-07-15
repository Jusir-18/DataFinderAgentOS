# 研发迭代纪实 — 瞭望系统 (Foresee) v1.0

## 2026-07-13 · 模型引擎 UI 优化 (任务4.2)

### 修复内容
- **SSE 测试控制台文字可读性**：`.sse-console` 文字颜色从 `#8b94a8` 改为 `#e6eaf0`，token 输出改为纯白 `#ffffff`，占位提示从 `#5a6378` 改为 `#94a3b8`
- **卡片布局紧凑化**：`.card-body` padding 从 `20px` 缩减为 `16px 18px`，gap 从 `14px` 缩减为 `10px`；`.card-actions` padding 从 `14px 20px` 缩减为 `10px 16px`，消除顶部无效留白

### 限制条件
- 未进行 git 操作

## 2026-07-13 · 数据仓库开发 (任务3.2)

### 本阶段产出

#### C区批量保存功能
- 每条采集结果卡片右上角新增复选框
- 批量操作栏（黄色背景）：全选/取消全选复选框 + 已选计数 + 「存入数据仓库」按钮
- 支持单选、全选当前页、跨页保持选中状态
- 点击卡片任意位置可快速勾选（链接点击不触发选择）
- 批量保存时携带采集关键词，自动按标题+URL去重（已存在记录跳过）

#### 数据仓库模块
- **数据库**：新增 `data_warehouse` 表（title, url, summary, source_name, keyword, raw_data, tags）
- **后端 API**（`handlers/data_warehouse.py`）：
  - `DataWarehouseHandler` — 分页列表 + 批量保存 + 批量删除 + 单条删除
  - `DataWarehouseDetailHandler` — 单条记录详情查询
- **前端**（`templates/data_warehouse.html`）：
  - 搜索栏：支持按标题/来源/关键词模糊检索
  - 数据表格：标题、来源标签、采集关键词标签、摘要、原文链接、入库时间
  - 批量操作：全选/批量删除
  - 详情弹窗：完整字段展示
  - 分页导航 + 数据统计
- **路由**：`/admin/data-warehouse`（页面）、`/admin/data-warehouse/detail`（详情）
- **菜单**：左侧新增 `🗄️ 数据仓库` 入口

### 限制条件
- 未进行 git 操作（转为人类维护）

## 2026-07-13 · 模型引擎开发 (任务4)

### 本阶段产出

#### 模型引擎模块 (Model Engine)
- **数据库**：新增 `model_engines` 表，含完整模型配置字段（name, provider, api_base, api_key, model_name, max_tokens, temperature, is_default）及 Token 统计字段（total_prompt_tokens, total_completion_tokens, request_count）
- **后端 API**（`handlers/model_engine.py`）：
  - `ModelEngineHandler` — 页面渲染 + CRUD（新增/修改/删除/状态切换/设默认/连接测试）
  - `ModelEngineDetailHandler` — 单模型详情查询
  - `ModelEngineSSEHandler` — SSE 流式测试接口（EventSource 推送逐 token 数据）
  - `ModelEngineStatsHandler` — 聚合 Token 统计数据
- **前端**（`templates/model_engine.html`）：
  - 沉浸式暗色风格主题（deep background, glass-like cards, gradient accents）
  - 顶部统计摘要条（模型总数 / 已启用 / Token总消耗 / 请求总数，支持实时刷新）
  - 3 列橱窗卡片网格，每张卡片包含：
    - 提供商彩色渐变标识条
    - 模型名称 + 标签（默认/提供商/运行状态）
    - Token 可视化统计（Prompt/Completion 条形图 + 计数 + 请求次数）
    - 操作区：SSE测试 / 编辑 / 设默认 / 状态切换 / 删除
  - SSE 流式控制台弹窗（实时逐字输出 + Token 计数）
  - 暗色表单弹窗（接入新模型 / 编辑模型）
- **路由**：`/admin/model-engine`（页面）、`/admin/model-engine/sse`（流式）、`/admin/model-engine/stats`（统计）、`/admin/model-engine/detail`（详情）
- **菜单**：左侧新增 `⚙️ 模型引擎` 入口

#### OPENAI API 范式支持
- 统一 `/chat/completions` 端点调用
- 支持 Bearer Token 认证
- 兼容 OpenAI / Azure / DeepSeek / Moonshot / 智谱 / 通义千问 等
- 默认模型标识（is_default），供系统其他模块自动调用

### 限制条件
- 未进行 git 操作（转为人类维护）

## 2026-07-13 · 瞭望采集子系统开发 (任务3.1 优化)

### 本阶段产出

#### 模块更名
- 「瞭望管理」统一更名为「瞭望采集」，涉及文件：
  - `templates/admin.html` 左侧菜单项
  - `templates/watch_manage.html` 页面标题
  - `handlers/watch.py` 类文档字符串
  - `app.py` 路由注释

#### A区优化（搜索输入区）
- 输入框 + 采集按钮实现水平居中排列（`flex + justify-content: center`）
- 最大宽度限制 700px，视觉聚焦
- 新增操作提示文字："输入关键词后点击采集按钮，将通过已启用的采集源规则抓取数据"
- 支持回车键快捷触发采集

#### B区重构（采集源规则配置）
- 从松散的 tag 布局改为专业表格式布局，6 列结构：
  - **规则名称** — 带绿色/灰色圆点状态指示器
  - **URL 模板** — 等宽字体预览（超过50字符截断+tooltip）
  - **请求参数** — 可视化标签：`{keyword}` 蓝色标签 / `{pn}` 粉色标签
  - **分页步长 (pn)** — 每个源独立配置 0/10/20/30/40 五个步长按钮
  - **状态** — 绿色 Toggle 开关（点击切换启用/禁用，整行变灰）
  - **操作** — 查看 RequestHeaders 按钮
- 表头固定大写标签（letter-spacing）
- 禁用行整行灰色褪色处理
- 空状态提示："暂无可用的采集源规则，请先在「瞭望源管理」中添加"

#### 后端增强
- `WatchHandler.get` 查询完整 `watch_sources` 数据（含 URL、headers），供前端展示
- `WatchCollectHandler.post` 新增 `source_pns` 参数支持，每个源使用独立配置的分页步长值

#### 视觉规范
- A/B/C 三区统一 10px 圆角 + 统一阴影
- 三区标题统一使用左侧 4px 渐变色指示条
- C区标题区域 sticky 吸附顶部
- Loading 遮罩改为全屏 fixed 遮罩
- 分页按钮风格统一为圆角 border 样式

### 限制条件
- 未进行 git 操作（转为人类维护）

## 2026-07-12 · 基础框架成型

### 本阶段产出

- 从零搭建基于 Tornado 的轻量级 Web 服务骨架，含路由分发、模板渲染及静态资源托管能力。
- 实现 handlers 分层架构，将认证逻辑（auth）与管理后台逻辑（admin）解耦至独立模块。
- 编写管理员登录与登出的完整认证流，基于 Tornado 安全签名 Cookie 实现会话保持。
- 完成管理中控仪表盘的模板构建，采用顶部深玫红导航栏布局，包含 4 个功能模块入口卡片（用户管理、数据概览、系统设置、操作日志）。
- 引入 XSRF Token 校验机制，所有 POST 表单均注入 `_xsrf` 令牌字段。
- 实现登录页面与仪表盘页面的响应式 CSS 方案，以粉色系（主色 `#e11d48`，亮粉 `#fecaca`）为主视觉，兼容桌面端与移动端视口。
- 配置 Cookie Secret 签名密钥及安全 Cookie 策略。
- 预置管理员凭据：`admin / admin123`。
- 同步产出需求核对清单、测试验收手册、工程约束文档及本进度记录。

### 质量保障

- 全模块 Python 语法编译检查：零错误。
- Tornado 集成冒烟验证：`/login` GET、`/login` POST（合法凭据）、`/login` POST（非法凭据）、`/`（未认证重定向）、`/`（已认证渲染）共 5 条路径均返回预期状态码及页面内容。
- 安全 Cookie 签名验证：篡改后的 Cookie 无法通过 `get_signed_cookie` 校验。
- 交付物排除 `__pycache__`、`*.pyc` 等编译产物。

### 2026-07-12 · UI 主题调整

- 将整体配色从青碧色（Teal）切换为粉玫色系（Rose），主色调 `#e11d48`。
- 将后台布局从侧边栏模式调整为顶部导航栏，深玫红底色 `#881337`，集成品牌标识、功能菜单及用户信息。
- 系统正式定名为「瞭望系统」，英文名 Foresee。
- 登录页背景更新为粉色渐变，与整体视觉体系保持一致。
- 管理员凭据更新为 `admin / admin123`。
- 重新执行全量编译检查及登录冒烟测试，确认零回归问题。

## 2026-07-13 · 权限管理子系统开发

### 本阶段产出

#### 数据库设计
- 设计 5 张核心数据表：`sys_user`（用户表）、`sys_role`（角色表）、`sys_function`（功能表）、`sys_menu`（菜单表）、`sys_role_function`（角色功能关联表）
- 实现 SQLite 数据库自动初始化逻辑（`app/models/db.py`）
- 实现种子数据自动注入（`app/models/permission.py`）：
  - 默认超级管理员用户（admin/admin123）
  - 默认角色（系统管理员 admin、普通用户 user）
  - 默认功能（6 个一级功能 + 7 个二级功能）
  - 默认菜单（admin 角色关联所有一级功能）

#### 认证模块升级
- 重写 `handlers/auth.py`：从内存字典认证升级为数据库认证
- 实现 `BaseHandler` 基类，统一认证检查和权限校验
- 实现 `get_current_user()` 方法：从 Cookie 解析用户 ID 并查询数据库获取完整用户信息
- 实现 `require_admin()` 方法：统一拦截未认证请求和越权访问

#### 用户管理模块（`handlers/user.py`）
- GET `/admin/user`：用户列表页，支持关键词搜索（用户名/昵称/手机号）
- POST `/admin/user`：支持新增、修改、删除、启用/禁用四种操作
- 超级管理员保护：不允许禁用/删除当前登录的超级管理员
- 分页：每页 20 条，自定义分页控件
- 布局：上（搜索 + 批量操作）中（列表）下（分页）三区

#### 角色管理模块（`handlers/role.py`）
- GET `/admin/role`：角色列表页，支持关键词搜索
- POST `/admin/role`：支持新增、修改、删除、绑定功能四种操作
- 默认角色保护：系统默认角色（admin/user）不允许编辑/删除
- 功能树形绑定：通过复选框树形结构关联角色与功能
- API `/admin/role/functions`：获取角色已绑定的功能列表
- API `/admin/role/all-functions`：获取所有功能列表

#### 功能管理模块（`handlers/function.py`）
- GET `/admin/function`：功能列表页（仅显示一级功能），支持关键词搜索
- POST `/admin/function`：支持新增、修改、删除、启用/禁用四种操作
- 层级管理：支持一级功能和二级功能的创建与管理
- 级联删除：删除一级功能时自动删除关联的二级功能、角色绑定和菜单
- API `/admin/function/tree`：获取功能树形结构（含父子关系）

#### 菜单管理模块（`handlers/menu.py`）
- GET `/admin/menu`：菜单配置页，支持角色切换
- POST `/admin/menu`：支持菜单更新和排序两种操作
- 角色菜单配置：为不同角色勾选可见的一级功能
- 菜单预览：实时预览当前角色配置的左侧菜单样式
- API `/admin/menu/preview`：获取角色菜单树形结构

#### 界面重构
- 重写 `templates/admin.html`：从顶部导航栏布局改为左侧菜单 + 顶部导航 + 工作区三栏布局
- 新增 4 个管理页面模板：
  - `user_manage.html`：用户管理页面
  - `role_manage.html`：角色管理页面
  - `function_manage.html`：功能管理页面
  - `menu_manage.html`：菜单管理页面
- 集成 Layui 2.9 UI 框架（CDN 引入）：
  - 表格组件：数据列表展示
  - 表单组件：弹窗新增/编辑
  - 弹窗组件：layer.open 实现各种交互
  - 分页组件：自定义分页控件

#### 路由重构
- 更新 `app.py`：挂载所有新路由和 API 接口
- 路由分组：认证路由、管理页面路由、API 路由
- 数据库初始化：应用启动时自动执行 `init_all()`

### 质量保障

- 全模块 Python 语法编译检查：零错误（`python -m py_compile`）
- 路由覆盖：所有页面路由和 API 路由均已挂载
- 数据库初始化：种子数据自动注入，幂等性保证（重复初始化不报错）
- 文档同步：更新所有 docs/ 目录下的 md 文件

### 待优化事项

- Layui 树组件集成：角色管理的功能绑定目前使用复选框列表，后续可升级为真正的 Layui tree 组件
- 前端 JS 优化：部分页面使用了自定义 jQuery 替代 Layui 组件，可进一步统一
- 错误处理：部分 API 缺少完善的异常捕获和错误码返回
- 前端静态资源：Layui 通过 CDN 引入，离线环境需改为本地部署


## 2026-07-14 ? ???????? + ????.md?? + ???????

### ?? 3.3 ? ??????????
- ?? deep_collected ??? data_warehouse ?
- ?? deep_collection_tasks ? deep_collection_data ?
- ???????????????????/??????
- ?????????????????
- ??????????
- ?????????????????????????????
- ?????????????
- ?????????????????????????
- ?????????????????????

### ?? 3.4 ? crawl4ai ????
- ?? crawl4ai ????????
- ??????????????????
- ?????? urllib ????

### ?? 4.1 ? ????????
- SSE ?????await self.flush() ????
- ??????????

### ?? 5.1 ? ?????? .md ????
- ?? data/dgUser/ ???????????????
- ?? DigitalEmployeeUploadHandler ???? API
- ???????? .md ???? UI
- ????????? .md ?????????? Prompt
- ??????????????
- ?? get_md_list ? delete_md CRUD API

### ?? 6 ? ?????????????
- ?? UserChatHandler ???????
- ?? ChatConversationHandler ???????
- ?? ChatSSEHandler SSE ???????
- ?? chat_conversations ? chat_messages ????
- ?? user_chat.html ChatGPT/????????
- ???????????
- ???????????/??/???
- ?? @ ??????
- ?? / ????????
- ????????
- ???????????????

### ???
- ?? 6.1??? SSE ?????? Token ???@?? 500 ??
- ?? 6.2??????????/Token ???????
- ?? 6.3?AI ????????Echarts ??
- ?? 6.4?????????
- ???? crawl4ai?pip install crawl4ai
