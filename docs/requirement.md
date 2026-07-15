# 交付需求核对清单 — 瞭望系统 (Foresee) v1.0

> 最后修订：2026-07-13

## 实训交付物

### v0.1 基础框架（已完成）
- [x] day5-1 个人实践：依照项目骨干演示实现 Tornado Web 骨架及后台认证业务编码
- [x] 结合大语言模型辅助完成 Vibe Coding 开发流程
- [x] 落地管理员身份验证与登录模块
- [x] 落地后台管理中控主页
- [x] 主路由挂载：`/`（受认证保护）
- [x] 预置管理员凭据：`admin / admin123`
- [x] 全局 XSRF 防护与安全签名 Cookie
- [x] 顶部导航栏 + 粉色系响应式界面方案
- [x] 针对 OWASP Top 10 常见攻击面加入基本防护手段

### v1.0 权限管理子系统（新增）
- [x] 数据库表结构设计（用户、角色、功能、菜单及关联表）
- [x] SQLite 数据库模型层（app/models/db.py + app/models/permission.py）
- [x] 种子数据初始化（默认用户、角色、功能、菜单）
- [x] 用户管理模块（CRUD + 搜索 + 分页 + 禁用）
- [x] 角色管理模块（CRUD + 树形功能关联）
- [x] 功能管理模块（一级/二级功能 CRUD + 禁用）
- [x] 菜单管理模块（角色菜单配置 + 预览）
- [x] 后台管理界面重构（左侧菜单 + 顶部导航 + 工作区）
- [x] RESTful API 接口（用户详情、功能树、角色功能绑定）
- [x] Layui 前端组件集成（表单、表格、弹窗、树形选择）

## 已上线页面一览

| 访问路径 | 页面用途 |
|----------|----------|
| `/login` | 管理员身份认证入口 |
| `/admin` | 后台仪表盘中控（鉴权拦截） |
| `/admin/user` | 用户管理中心 |
| `/admin/role` | 角色管理中心 |
| `/admin/function` | 功能管理中心 |
| `/admin/menu` | 菜单管理中心 |
| `/admin/watch-source` | 瞭望源管理中心 |
| `/admin/watch` | 瞭望采集中心 |
| `/admin/model-engine` | 模型引擎管理中心 |
| `/admin/data-warehouse` | 数据仓库管理中心 |

## API 接口

| 接口路径 | 方法 | 用途 |
|----------|------|------|
| `/admin/user` | GET/POST | 用户列表/操作 |
| `/admin/user/detail` | GET | 用户详情 |
| `/admin/role` | GET/POST | 角色列表/操作 |
| `/admin/role/functions` | GET | 获取角色功能列表 |
| `/admin/role/all-functions` | GET | 获取所有功能列表 |
| `/admin/function` | GET/POST | 功能列表/操作 |
| `/admin/function/tree` | GET | 获取功能树结构 |
| `/admin/menu` | GET/POST | 菜单配置/操作 |
| `/admin/menu/preview` | GET | 菜单预览 |

## 后续规划方向

- 集成大语言模型真实推理 API 实现自然语言问数
- 构建完整数据源生命周期管理（CRUD）
- 增加异步任务调度与问数结果回调机制
- 扩充可视化图表套件及分析报告导出功能
- 引入细粒度 RBAC 角色权限控制模型（已实现基础版）
- 支持多管理员账户与审计操作链追踪
