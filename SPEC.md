# EMOA 技术规格书

## 1. 项目概述

### 项目名称
Enterprise Multi-Agent Office Automation Assistant (EMOA)

### 核心定位
- 云服务器单实例部署，所有用户共用一套代码
- 微信作为统一入口，用户无需 Fork/本地部署
- 以微信 OpenID 为全局唯一用户标识，完全数据隔离

### 技术栈
- 后端框架: FastAPI + Uvicorn
- 数据库: MySQL 8.0 + SQLAlchemy
- 缓存/记忆: Redis
- 智能体编排: 模仿 OpenClaw 架构
- 微信入口: ClawBot 桥接工具
- Office 365: Microsoft Graph API (OneDrive/SharePoint)
- 部署: Docker + docker-compose

---

## 2. 用户使用流程

```
用户添加微信Bot
     ↓
给Bot发消息 → 服务端获取 OpenID
     ↓
未绑定配置？ → 自动推送配置链接 → 用户打开网页表单
     ↓
用户在表单填写：飞书AppKey/Secret、钉钉Client ID/Secret、微软Graph凭据、OneDrive文件夹偏好
     ↓
提交后加密入库，以OpenID为维度永久绑定
     ↓
后续用户所有微信指令 → 运行时动态加载用户专属配置 → 各用户API/令牌/文件权限完全隔离
```

---

## 3. 数据库设计

### user_bindings 表（核心新增）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT PK AUTO_INCREMENT | 主键 |
| wechat_openid | VARCHAR(128) UNIQUE | 微信 OpenID（全局唯一标识） |
| is_bound | BOOLEAN | 是否已完成配置绑定 |
| bound_at | DATETIME | 绑定时间 |

#### 飞书配置（加密存储）
| 字段 | 类型 | 说明 |
|------|------|------|
| feishu_app_key | VARCHAR(512) | AppKey（加密） |
| feishu_app_secret | VARCHAR(512) | AppSecret（加密） |
| feishu_token | TEXT | 调用凭证（加密） |
| feishu_token_expires_at | DATETIME | Token 过期时间 |

#### 钉钉配置（加密存储）
| 字段 | 类型 | 说明 |
|------|------|------|
| dingtalk_app_key | VARCHAR(512) | Client ID（加密） |
| dingtalk_app_secret | VARCHAR(512) | Client Secret（加密） |
| dingtalk_token | TEXT | 调用凭证（加密） |
| dingtalk_token_expires_at | DATETIME | Token 过期时间 |

#### 企业微信配置（加密存储）
| 字段 | 类型 | 说明 |
|------|------|------|
| wecom_corp_id | VARCHAR(256) | CorpID（加密） |
| wecom_agent_id | VARCHAR(128) | AgentID（加密） |
| wecom_agent_secret | VARCHAR(512) | AgentSecret（加密） |
| wecom_token | TEXT | 调用凭证（加密） |
| wecom_token_expires_at | DATETIME | Token 过期时间 |

#### 微软 Graph API 配置（加密存储）
| 字段 | 类型 | 说明 |
|------|------|------|
| microsoft_client_id | VARCHAR(256) | Client ID（加密） |
| microsoft_client_secret | VARCHAR(512) | Client Secret（加密） |
| microsoft_tenant_id | VARCHAR(256) | Tenant ID（加密） |
| microsoft_access_token | TEXT | AccessToken（加密） |
| microsoft_refresh_token | TEXT | RefreshToken（加密） |
| microsoft_token_expires_at | DATETIME | Token 过期时间 |

#### OneDrive 设置
| 字段 | 类型 | 说明 |
|------|------|------|
| oneDrive_root_folder_id | VARCHAR(256) | 根目录 Folder ID |
| allowed_folder_ids | TEXT | 允许访问的文件夹 ID 列表（JSON） |

#### 通用字段
| 字段 | 类型 | 说明 |
|------|------|------|
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

---

## 4. API 接口设计

### 微信桥接接口

#### POST /api/v1/clawbot/receive
接收微信消息（核心入口）
- Request: `{"from_user": "微信OpenID", "content": "消息内容", "session_id": "可选"}`
- Response: `{"reply": "AI 助手回复", "session_id": "会话ID"}`

**处理逻辑**：
1. 通过 `from_user`（微信 OpenID）识别用户
2. 检查 `user_bindings` 表中是否存在已绑定记录
3. 未绑定 → 自动生成绑定链接并推送欢迎消息
4. 已绑定 → 加载上下文，执行多智能体流程

#### GET /api/v1/clawbot/status/{wechat_openid}
检查用户绑定状态
- Response: `{"is_bound": true/false, "has_feishu": true/false, ...}`

#### POST /api/v1/clawbot/bind
绑定微信用户到系统账号（兼容老接口）
- Query: `from_user=微信OpenID&user_id=系统用户ID`

---

### 配置绑定接口

#### POST /api/v1/binding/submit
提交用户配置绑定
- Request:
```json
{
  "wechat_openid": "微信OpenID",
  "feishu": {"app_key": "xxx", "app_secret": "xxx"},
  "dingtalk": {"app_key": "xxx", "app_secret": "xxx"},
  "wecom": {"corp_id": "xxx", "agent_id": "xxx", "agent_secret": "xxx"},
  "microsoft": {"client_id": "xxx", "client_secret": "xxx", "tenant_id": "xxx"},
  "oneDrive": {"root_folder_id": "可选"}
}
```
- Response: `{"success": true, "data": {...}}`

敏感字段（AppSecret、Token 等）自动加密存储。

#### GET /api/v1/binding/status/{wechat_openid}
查询用户绑定状态（公开信息）
- Response: `{"is_bound": bool, "feishu_configured": bool, ...}`

#### GET /api/v1/binding/config/{wechat_openid}
获取用户完整配置（内部服务调用，返回解密后数据）

#### POST /api/v1/binding/update
更新用户配置
- Request: 同 `/binding/submit`（部分字段可更新）

#### DELETE /api/v1/binding/delete/{wechat_openid}
删除用户绑定（清除所有敏感信息）

#### POST /api/v1/binding/link
获取配置绑定页面链接
- Request: `{"wechat_openid": "xxx"}`
- Response: `{"url": "http://server:8000/binding.html?token=xxx", "expire_at": "时间"}`

#### GET /api/v1/binding/page/{token}
验证绑定页面 Token
- Response: `{"openid": "xxx", "is_bound": bool, "expired": false}`

---

### 静态页面

#### GET /binding.html
配置绑定 H5 表单页面（适配手机微信打开）
- 功能：飞书密钥录入、钉钉密钥录入、微软授权入口、OneDrive 文件夹偏好设置、提交按钮

---

## 5. 安全机制

### 敏感字段加密
- 使用 Fernet 对称加密
- 加密密钥基于 `JWT_SECRET_KEY` 派生
- 所有 AppSecret、Token 等敏感字段明文存储前自动加密

### 权限隔离
- 所有数据查询严格限定 `wechat_openid`
- 禁止跨用户查询、复用他人配置
- Token 验证 + OpenID 双重校验

---

## 6. 智能体架构（延续）

```
用户消息 (微信)
     ↓
┌─────────────────────────────┐
│    ClawBot 桥接层            │
│  /clawbot/receive           │
└─────────────────────────────┘
     ↓
┌─────────────────────────────┐
│    规划 Agent (Planner)    │
│  - 意图识别                 │
│  - 任务拆解                 │
│  - 执行编排                 │
└─────────────────────────────┘
     ↓
┌─────────────────────────────┐
│    工具 Agent (Tool)        │
│  - 运行时动态加载用户配置    │
│  - 飞书/钉钉/企微 API        │
│  - Office 365 云端文件操作   │
└─────────────────────────────┘
     ↓
┌─────────────────────────────┐
│    分析 Agent (Analyzer)    │
│  - 数据校验                 │
│  - 逻辑推理                 │
│  - 结果整理                 │
└─────────────────────────────┘
     ↓
┌─────────────────────────────┐
│    记忆 Agent (Memory)      │
│  - 会话上下文管理           │
│  - 用户状态管理             │
│  - 滑动窗口维护             │
└─────────────────────────────┘
     ↓
     回复 (微信)
```

---

## 7. 项目结构

```
emoa/
├── app/
│   ├── main.py                 # FastAPI 入口
│   ├── config.py               # 配置管理
│   ├── database.py            # 数据库连接
│   ├── redis_client.py        # Redis 连接
│   ├── models/                # SQLAlchemy 模型
│   │   ├── user.py           # 用户表
│   │   ├── user_config.py    # 老式用户配置（兼容）
│   │   ├── user_binding.py   # 微信OpenID绑定配置（新增）
│   │   ├── chat_memory.py    # 对话记忆
│   │   └── task_log.py       # 任务日志
│   ├── schemas/               # Pydantic 模型
│   │   ├── binding.py        # 绑定相关模型（新增）
│   │   ├── auth.py           # 认证模型
│   │   ├── config.py         # 配置模型
│   │   ├── agent.py          # 智能体模型
│   │   └── clawbot.py        # 微信桥接模型
│   ├── api/                   # API 路由
│   │   ├── binding.py        # 绑定接口（新增）
│   │   ├── auth.py           # 认证接口
│   │   ├── user.py           # 用户接口
│   │   ├── agent.py          # 智能体接口
│   │   └── clawbot.py        # 微信桥接接口
│   ├── agents/                # 智能体实现
│   │   ├── base.py           # 智能体基类
│   │   ├── planner.py        # 规划 Agent
│   │   ├── tool.py           # 工具 Agent（支持动态加载用户配置）
│   │   ├── analyzer.py        # 分析 Agent
│   │   └── memory.py          # 记忆 Agent
│   ├── services/              # 业务服务
│   │   ├── llm.py           # 大模型调用
│   │   ├── feishu.py         # 飞书 API
│   │   ├── dingtalk.py       # 钉钉 API
│   │   ├── wecom.py          # 企微 API
│   │   ├── microsoft_graph.py # Microsoft Graph API（Office 365）
│   │   └── file_services/     # 文件协同服务
│   ├── templates/             # 前端页面
│   │   └── binding.html      # 配置绑定 H5 页面（新增）
│   └── utils/                 # 工具函数
│       └── security.py       # 安全工具（新增加密功能）
├── templates/                 # 前端模板（如有）
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

---

## 8. 部署说明

### 环境变量 (.env)

```env
# 数据库配置
MYSQL_HOST=emoa-mysql
MYSQL_PORT=3306
MYSQL_USER=emoa
MYSQL_PASSWORD=emoa123456
MYSQL_DATABASE=emoa

# Redis配置
REDIS_HOST=emoa-redis
REDIS_PORT=6379
REDIS_PASSWORD=emoa123456

# JWT配置（用于加密用户敏感数据）
JWT_SECRET_KEY=your-production-secret-key
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=1440

# 大模型配置
LLM_PROVIDER=minimax
LLM_API_KEY=your-api-key
LLM_BASE_URL=https://api.minimax.chat/v1
LLM_MODEL=MiniMax-01

# 前端页面基础URL（需配置为实际服务器地址）
FRONTEND_BASE_URL=http://your-server-ip:8000
```

### 数据库初始化

项目启动时自动创建 `user_bindings` 表，无需手动执行。

如需手动创建：
```sql
CREATE TABLE user_bindings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    wechat_openid VARCHAR(128) NOT NULL UNIQUE COMMENT '微信OpenID',
    is_bound BOOLEAN NOT NULL DEFAULT FALSE COMMENT '是否已绑定',
    bound_at DATETIME COMMENT '绑定时间',
    feishu_app_key VARCHAR(512) COMMENT '飞书AppKey(加密)',
    feishu_app_secret VARCHAR(512) COMMENT '飞书AppSecret(加密)',
    dingtalk_app_key VARCHAR(512) COMMENT '钉钉AppKey(加密)',
    dingtalk_app_secret VARCHAR(512) COMMENT '钉钉AppSecret(加密)',
    microsoft_client_id VARCHAR(256) COMMENT '微软ClientID(加密)',
    microsoft_client_secret VARCHAR(512) COMMENT '微软ClientSecret(加密)',
    microsoft_tenant_id VARCHAR(256) COMMENT '微软TenantID(加密)',
    oneDrive_root_folder_id VARCHAR(256) COMMENT 'OneDrive根目录ID',
    allowed_folder_ids TEXT COMMENT '允许访问的文件夹ID列表',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
```

### 启动服务

```bash
# Docker Compose 启动
docker-compose up -d

# 或本地运行
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

---

## 9. 接口路由总览

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/v1/clawbot/receive | 接收微信消息（核心入口） |
| GET | /api/v1/clawbot/status/{openid} | 检查用户绑定状态 |
| POST | /api/v1/binding/submit | 提交配置绑定 |
| GET | /api/v1/binding/status/{openid} | 查询绑定状态 |
| GET | /api/v1/binding/config/{openid} | 获取完整配置（内部） |
| POST | /api/v1/binding/update | 更新配置 |
| DELETE | /api/v1/binding/delete/{openid} | 删除绑定 |
| POST | /api/v1/binding/link | 获取绑定链接 |
| GET | /api/v1/binding/page/{token} | 验证Token |
| GET | /binding.html | 配置绑定页面 |
| GET | / | 服务健康检查 |
| GET | /health | 健康检查 |
| POST | /api/v1/auth/register | 用户注册（兼容） |
| POST | /api/v1/auth/login | 用户登录（兼容） |

---

## 10. 微软 Graph API 权限配置

在 Azure AD 注册应用后，需要配置以下权限：

| 权限 | 说明 |
|------|------|
| Files.ReadWrite.All | 读写 OneDrive/SharePoint 文件 |
| Workbook.ReadWrite.All | 读写 Excel 工作簿 |
| Sites.ReadWrite.All | 读写 SharePoint 站点 |

---

## 11. 微信Bot 交互示例

### 首次交互（新用户）
```
用户: 你好
Bot: 您好！欢迎使用 EMOA 企业智能助手。
     检测到您还未完成平台配置绑定，请点击下方链接完成配置：
     http://server:8000/binding.html?token=xxx

     配置完成后即可使用以下功能：
     • 飞书消息发送与查询
     • 钉钉消息发送与查询
     • 企业微信消息发送与查询
     • OneDrive/SharePoint 文件操作
```

### 已配置用户
```
用户: 给张三发送一条消息
Bot: 已成功发送消息给张三
```