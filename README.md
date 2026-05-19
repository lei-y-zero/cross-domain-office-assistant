# 企业级多智能体办公自动化助手 (EMOA)

企业级跨域办公多智能体系统，用户自建微信机器人作为统一入口，后端自动调用飞书/钉钉/Office 365 API。

## 核心定位

- **用户自建机器人**：每位用户自行部署专属微信机器人，分散风控
- **统一云端后端**：开发者仅维护后端服务，不承担微信账号风控
- **微信身份识别**：以 wxid 为全局唯一标识，无需注册密码

## 功能特性

- **多智能体协作**: 规划 Agent、工具 Agent、分析 Agent、记忆 Agent 协同工作
- **微信入口**: 用户自建 ClawBot 机器人，好友列表直接对话
- **多用户支持**: 用户数据完全隔离，独立配置各平台 API
- **平台集成**: 支持飞书、钉钉、Office 365 API
- **上下文记忆**: 多轮对话保持状态，滑动窗口管理
- **统一大模型**: 后端统一调用大模型，用户无需配置

---

## 系统架构

```
                        ┌─────────────────────────────┐
                        │      云服务器 - EMOA 后端      │
                        │                             │
                        │  • 消息接收 /clawbot/receive │
                        │  • 业务处理 /agent/run       │
                        │  • 配置绑定 /binding/submit  │
                        │  • H5 配置页面 /binding.html │
                        └──────────────▲───────────────┘
                                       │
         ┌─────────────────────────────┼─────────────────────────────┐
         │                             │                             │
┌────────┴────────┐          ┌────────┴────────┐          ┌────────┴────────┐
│   用户A 机器人   │          │   用户B 机器人   │          │   用户C 机器人   │
│  闲置微信小号A   │          │  闲置微信小号B   │          │  闲置微信小号C   │
│   + ClawBot    │          │   + ClawBot    │          │   + ClawBot    │
└────────┬────────┘          └────────┬────────┘          └────────┬────────┘
         │                             │                             │
         │  用户A 个人微信 ──► 机器人A 好友                       │
         │  用户B 个人微信 ──► 机器人B 好友                       │
         │  用户C 个人微信 ──► 机器人C 好友                       │
         └─────────────────────────────────────────────────────────┘
```

---

## 快速开始（5分钟部署机器人）

### 第一步：云服务器部署后端

```bash
# 克隆项目
git clone <your-repo>
cd emoa

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env，修改 JWT_SECRET_KEY 和数据库配置

# 启动后端服务
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 第二步：准备微信小号

1. **准备闲置微信号**（必须）
   - 使用不常用的微信小号
   - 建议使用 1 年以上老号
   - 禁止使用日常主力微信

2. **养号建议**
   - 正常使用几天后再挂机器人
   - 避免频繁添加好友
   - 避免大量群发消息

### 第三步：部署 ClawBot 机器人框架

#### 3.1 安装 Node.js 环境

下载并安装：https://nodejs.org/（选择 LTS 版本）

验证安装：
```bash
node --version
npm --version
```

#### 3.2 安装 ClawBot

```bash
npm install -g clawbot
```

#### 3.3 创建配置文件

在用户电脑上创建 `clawbot.json`：

```bash
mkdir -p ~/clawbot && cd ~/clawbot
```

```json
{
  "server": "http://你的服务器IP:8000/api/v1/clawbot/receive",
  "autoReply": false,
  "debug": false,
  "autoLogin": {
    "enable": true,
    "hotReload": true
  }
}
```

**必填配置说明：**

| 配置项 | 说明 | 示例 |
|--------|------|------|
| `server` | 你的云服务端接收地址 | `http://1.2.3.4:8000/api/v1/clawbot/receive` |

#### 3.4 启动机器人

```bash
# 进入目录
cd ~/clawbot

# 启动（显示二维码）
clawbot start --config clawbot.json
```

#### 3.5 扫码登录

终端会显示二维码，用**闲置微信小号**扫码登录。

```
┌─────────────────────────────────┐
│                                 │
│      ████████  ████████        │
│      ████████  ████████        │
│      ████████  ████████        │
│                                 │
│    请使用微信扫描此二维码        │
│                                 │
└─────────────────────────────────┘
```

#### 3.6 后台运行（可选）

```bash
# Linux/Mac 后台运行
nohup clawbot start --config clawbot.json > robot.log 2>&1 &

# 设置开机自启（Linux systemd）
sudo tee /etc/systemd/system/clawbot.service << 'EOF'
[Unit]
Description=ClawBot WeChat Robot
After=network.target

[Service]
Type=simple
ExecStart=/usr/local/bin/clawbot start --config /home/user/clawbot/clawbot.json
Restart=always
RestartSec=10
User=root

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl enable clawbot
sudo systemctl start clawbot
```

### 第四步：添加机器人好友并使用

1. 用**个人日常微信**搜索机器人小号的微信号
2. 添加为好友
3. 给机器人发送消息测试

```
你: 你好
机器人: 您好！欢迎使用 EMOA 企业智能助手。
       检测到您还未完成平台配置绑定，请点击下方链接完成配置：
       http://你的服务器IP:8000/binding.html?token=xxx
```

### 第五步：配置第三方平台

1. 点击机器人推送的链接
2. 填写飞书 AppKey/AppSecret（可选）
3. 填写钉钉 Client ID/Secret（可选）
4. 填写微软 Graph API 凭据（可选）
5. 提交绑定

### 第六步：开始使用

```
你: 给张三发送一条消息，说项目已上线
机器人: 已成功发送消息给张三

你: 读取我 OneDrive 上的项目文档.xlsx
机器人: [文件内容...]
```

---

## 云服务器配置清单

### 环境变量 .env

```env
# 数据库
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=emoa
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=emoa

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=

# JWT（用于加密用户敏感数据，请修改为强密码）
JWT_SECRET_KEY=change-this-to-a-strong-random-key-in-production

# 大模型
LLM_PROVIDER=minimax
LLM_API_KEY=your-api-key
LLM_BASE_URL=https://api.minimax.chat/v1
LLM_MODEL=MiniMax-01

# 前端页面地址（用户访问配置页面用）
FRONTEND_BASE_URL=http://你的服务器IP:8000
```

### 防火墙配置

确保云服务器安全组开放：
- `8000` 端口（后端服务）
- `443` 端口（HTTPS，如启用）

```bash
# Ubuntu/Debian
sudo ufw allow 8000
sudo ufw allow 443

# CentOS
sudo firewall-cmd --permanent --add-port=8000/tcp
sudo firewall-cmd --reload
```

---

## API 接口

### 微信桥接接口

| 接口 | 说明 |
|------|------|
| `POST /api/v1/clawbot/receive` | 接收机器人消息 |
| `GET /api/v1/clawbot/status/{openid}` | 检查用户绑定状态 |

### 配置绑定接口

| 接口 | 说明 |
|------|------|
| `POST /api/v1/binding/submit` | 提交配置绑定 |
| `GET /api/v1/binding/status/{openid}` | 查询绑定状态 |
| `POST /api/v1/binding/update` | 更新配置 |
| `DELETE /api/v1/binding/delete/{openid}` | 删除绑定 |
| `POST /api/v1/binding/link` | 获取配置页面链接 |
| `GET /binding.html` | 配置绑定 H5 页面 |

### 智能体接口

| 接口 | 说明 |
|------|------|
| `POST /api/v1/agent/run` | 执行智能体任务 |
| `GET /health` | 健康检查 |

---

## 数据库表

| 表名 | 说明 |
|------|------|
| `users` | 用户表（兼容老接口） |
| `user_configs` | 用户平台配置表（兼容老接口） |
| `user_bindings` | 微信 OpenID 绑定配置（核心） |
| `chat_memory` | 对话上下文记忆表 |
| `task_logs` | 任务执行日志表 |

---

## 项目结构

```
emoa/
├── app/
│   ├── main.py                 # FastAPI 入口
│   ├── config.py               # 配置管理
│   ├── database.py            # 数据库连接
│   ├── redis_client.py        # Redis 客户端
│   ├── models/                # SQLAlchemy 模型
│   │   ├── user.py           # 用户模型
│   │   ├── user_binding.py    # 微信绑定模型（核心）
│   │   ├── user_config.py    # 平台配置模型
│   │   ├── chat_memory.py    # 对话记忆
│   │   └── task_log.py       # 任务日志
│   ├── schemas/               # Pydantic 模型
│   │   └── binding.py        # 绑定相关模型
│   ├── api/                   # API 路由
│   │   ├── clawbot.py        # 微信桥接接口
│   │   ├── binding.py        # 绑定接口
│   │   ├── auth.py           # 认证接口
│   │   ├── user.py           # 用户接口
│   │   └── agent.py          # 智能体接口
│   ├── agents/                # 智能体实现
│   │   ├── base.py           # 基类
│   │   ├── planner.py        # 规划 Agent
│   │   ├── tool.py           # 工具 Agent
│   │   ├── analyzer.py       # 分析 Agent
│   │   └── memory.py         # 记忆 Agent
│   ├── services/              # 业务服务
│   │   ├── llm.py           # 大模型
│   │   ├── feishu.py         # 飞书 API
│   │   ├── dingtalk.py       # 钉钉 API
│   │   ├── microsoft_graph.py # Microsoft Graph API
│   │   └── file_services/    # 文件服务
│   ├── templates/             # 前端页面
│   │   └── binding.html      # H5 配置页面
│   └── utils/                 # 工具函数
│       └── security.py       # 安全工具
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── SPEC.md                   # 技术规格书
└── README.md                 # 本文档
```

---

## 智能体架构

```
用户消息 (微信)
     ↓
┌─────────────────────────────┐
│   ClawBot 机器人（用户自建） │
│   用户微信 → 机器人小号      │
└─────────────────────────────┘
     ↓
┌─────────────────────────────┐
│    云端接收 /clawbot/receive │
│    识别 wxid，权限校验       │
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
│  - 动态加载用户配置         │
│  - 飞书/钉钉/微软 API 调用  │
│  - Office 365 云端文件操作  │
└─────────────────────────────┘
     ↓
┌─────────────────────────────┐
│    分析 Agent (Analyzer)    │
│  - 数据校验                 │
│  - 结果整理                 │
└─────────────────────────────┘
     ↓
┌─────────────────────────────┐
│    记忆 Agent (Memory)      │
│  - 上下文管理               │
│  - 滑动窗口                 │
└─────────────────────────────┘
     ↓
     回复 (推送至机器人 → 用户微信)
```

---

## 常见问题

### Q: 机器人显示"环境异常"？
微信可能限制了新设备登录。在机器人小号上操作几天后再试。

### Q: 消息发送延迟？
检查云服务器网络延迟，可以增加重试机制。

### Q: 机器人掉线了怎么办？
ClawBot 支持自动重连，如果长时间离线需要手动重启。

### Q: 能否一台服务器部署多个机器人？
可以，每个机器人需要：
- 不同的微信小号
- 不同的 ClawBot 实例（不同端口）

### Q: 用户配置会被其他人看到吗？
不会，每个用户的数据完全隔离，只能通过自己的 wxid 访问。

---

## 部署检查清单

- [ ] 云服务器 8000 端口已开放
- [ ] MySQL 数据库已创建
- [ ] Redis 已启动
- [ ] .env 配置已完成
- [ ] 后端服务已启动
- [ ] ClawBot 已部署并扫码登录
- [ ] 用户已完成配置绑定

---

## License

MIT