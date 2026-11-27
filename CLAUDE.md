# CLAUDE.md — 星梦智能助手

## 1. 项目概述

星梦智能助手是一款带登录/注册的 AI 应用，包含两大核心功能：

- **星座分析**：用户填写出生信息，系统按出生日期推算 12 星座类型，并调用 AI 生成性格特点、近期运势、幸运指引等个性化报告。
- **周公解梦**：用户填写梦境信息，系统调用 AI 生成梦境核心寓意、多维解读、现实生活建议与整体评价。

分析/解读结果保存到数据库并关联当前用户，支持历史记录查看（分页 + 删除）。所有功能均需登录后使用。

开发流程采用 spec coding 工程化：需求文档 → 原型 → 接口/数据库设计 → 模块开发 → 测试。

## 2. 技术栈

| 层 | 技术 |
|----|------|
| 前端 | 原生 HTML + CSS + JavaScript（ES6），基于 `原型图/` 中的原型开发 |
| 后端 | Python 3.11+ + FastAPI |
| 数据库 | SQLite（本地文件数据库） |
| AI 模型 | DeepSeek API（OpenAI 兼容接口） |
| 依赖管理 | uv |
| 认证 | JWT（Bearer Token） |

## 3. 目录结构

```
/backend/     后端代码（FastAPI 应用）
/frontend/    前端代码（从原型图复制并完善）
/需求文档/    需求文档、用户故事
/开发文档/    接口文档、数据库设计等开发文档
/原型图/      原型 HTML（01-04）
/test/        测试代码
```

## 4. 环境与运行

### 4.1 环境变量（backend/.env）

```
DEEPSEEK_API_KEY=xxx        # DeepSeek API 密钥
SECRET_KEY=xxx              # JWT 签名密钥
DATABASE_URL=sqlite:///./app.db   # 数据库连接（默认 SQLite）
```

### 4.2 后端启动

```bash
cd backend
uv sync                                    # 安装依赖
uv run uvicorn app.main:app --reload       # 开发启动（默认 http://127.0.0.1:8000）
```

### 4.3 前端运行

前端为纯静态文件（HTML/CSS/JS），通过 `fetch` 调用后端 API。开发时用本地静态服务器或直接打开 `frontend/index.html`，并配置后端地址与 CORS。

## 5. 架构设计

### 5.1 整体架构

前后端分离：前端静态页面通过 HTTP API 与后端通信。后端分层：

```
routers（路由层） → services（服务/业务层） → models + db（数据层） → 外部 AI
```

### 5.2 认证方案

JWT（Bearer Token）。登录成功返回 token，前端存入 localStorage，后续请求头携带 `Authorization: Bearer <token>`。后端通过依赖注入校验登录态。

### 5.3 AI 集成

- 调用 DeepSeek API（OpenAI 兼容接口），密钥从环境变量读取。
- 需结构化输出的字段（如解梦「整体评价」三选一）要求 AI 返回结构化 JSON，后端校验，超出枚举时兜底（整体评价兜底「普通」）。
- 星座类型由出生日期按固定算法推算，不依赖 AI。
- 响应时间要求 < 15 秒。

### 5.4 数据存储

SQLite + SQLAlchemy ORM。数据库文件默认 `backend/app.db`。

## 6. 接口规范

### 6.1 统一响应格式

```json
{ "code": 0, "message": "success", "data": { } }
```

- `code = 0` 成功；非 0 失败。
- `message`：提示信息。
- `data`：业务数据，失败时为 `null`。

### 6.2 错误码（code）

| code | 含义 |
|------|------|
| 0 | 成功 |
| 400 | 参数校验失败 |
| 401 | 未登录或 token 失效 |
| 403 | 无权限（访问他人数据） |
| 404 | 资源不存在 |
| 409 | 冲突（用户名/邮箱已存在） |
| 429 | 登录失败次数过多被锁定 |
| 500 | 服务器内部错误 |
| 502 | AI 服务异常 |

### 6.3 核心接口概览

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/auth/register | 注册 |
| POST | /api/auth/login | 登录 |
| POST | /api/auth/logout | 退出登录 |
| GET | /api/auth/me | 获取当前用户信息 |
| POST | /api/zodiac/analyze | 星座分析 |
| POST | /api/dream/interpret | 周公解梦 |
| GET | /api/records | 历史记录列表（分页） |
| GET | /api/records/{id} | 历史记录详情 |
| DELETE | /api/records/{id} | 删除历史记录 |

完整接口文档见 `开发文档/`。

## 7. 数据库设计约定

- 表名：复数 snake_case（`users`、`records`）。
- 字段名：snake_case。
- 主键：`id` 自增。
- 时间字段：`created_at`（生成时间，历史记录按其倒序排序）。

### 核心表

**users**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | int | 主键 |
| username | str | 用户名，唯一（不区分大小写） |
| password_hash | str | 密码加盐哈希 |
| email | str | 邮箱，唯一（不区分大小写） |
| created_at | datetime | 注册时间 |

**records**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | int | 主键 |
| user_id | int | 外键，归属用户 |
| type | str | 类型：`zodiac` / `dream` |
| title | str | 标题（星座=「{星座名}分析」，解梦=「梦见」+前10字） |
| summary | str | 结果摘要 |
| content | text | 完整报告（JSON 字符串） |
| created_at | datetime | 生成时间 |

## 8. 业务规则与约束

1. 所有分析/解梦/历史记录功能均需登录后使用。
2. **数据隔离**：每个用户只能查看和操作自己的数据，所有查询必须按 `user_id` 过滤，禁止跨用户访问。
3. 密码加盐哈希存储，禁止明文。
4. 用户名、邮箱唯一性均不区分大小写（统一转小写存储与比较）。
5. 登录失败统一提示「用户名或密码错误」，不区分具体原因；连续失败 5 次锁定 30 秒。
6. 所有用户自由文本输入统一做敏感词过滤（本期暂不实现，MVP 范围外）。
7. 星座分析出生年份范围 1940-2020；解梦年龄含「18岁以下」档；未成年人使用时需监护人同意。

## 9. 代码风格

### 9.1 Python

- 变量名 / 函数名：snake_case。
- 遵循 PEP 8；使用类型注解。
- 依赖用 uv 管理。

### 9.2 JavaScript

- ES6 语法。
- 变量名 / 函数名：camelCase。
- 统一用 `fetch` 封装 API 调用，集中处理 `{code, message, data}` 响应。

### 9.3 CSS

- 命名遵循 BEM 规范（block__element--modifier）。
- 沿用原型的深色科幻主题，全站主题风格保持统一。

## 10. 开发约定与流程

1. 需求变更先更新 `需求文档/` 对应文档，再开发。
2. 接口变更同步更新 `开发文档/` 中的接口文档。
3. 后端新增接口需补充测试（pytest，放 `test/`）。
4. 前端在原型基础上完善以下内容：
   - 新增历史记录页面（原型中尚未独立制作）；
   - 登录态管理（token 存储、未登录跳转登录页、登录后回来源页）；
   - API 调用封装与错误提示。
5. 提交前自测：后端接口可跑通，前端页面可正常跳转与调用。
