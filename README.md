# 跨域办公智能助手

基于大语言模型的企业级多智能体办公自动化助手，通过微信作为统一入口，实现跨平台办公集成。

## 功能介绍

### 🤖 核心能力

- **多平台消息统一管理**：通过微信收发消息，同时支持飞书、钉钉、企业微信
- **智能任务编排**：多智能体协作，自动规划并执行复杂任务
- **记忆与上下文**：基于 Redis 的会话记忆，维持跨对话上下文
- **敏感数据安全**：使用 Fernet 加密存储 API 密钥等敏感配置

### 📦 支持的平台

| 平台 | 状态 | 功能 |
|------|------|------|
| 飞书 | ✅ 已集成 | 消息发送与查询 |
| 钉钉 | ✅ 已集成 | 消息发送与查询 |
| 企业微信 | ✅ 已集成 | 消息发送与查询 |
| Microsoft 365 (OneDrive/SharePoint) | 🔜 开发中 | 文件操作 |

### 🔧 技术架构

微信客户端 ←→ wx-clawbot 桥接 ←→ FastAPI 后端 ←→ 多智能体编排 ←→ 各平台 API
↓
MySQL 数据库
Redis 缓存
MiniMax LLM



### 🧠 智能体模块

- **CoordinatorAgent** - 任务协调器，分析用户意图并分发任务
- **PlannerAgent** - 任务规划器，制定执行计划
- **AnalyzerAgent** - 数据分析器，处理结构化数据
- **ToolAgent** - 工具执行器，调用各平台 API

---

## 用户使用教程

### 📋 前提条件

###可免部署直接找管理员要二维码使用测试，模型apikey用我的，环境都在云端配好了，联系方式在下面

- Node.js 20+
- Docker 与 Docker Compose
- 微信账号（用于机器人）
- 各平台 API 凭证（飞书 App ID/Secret 等）

### 🚀 快速部署

#### 1. 克隆代码

```bash
git clone https://github.com/lei-y-zero/cross-domain-office-assistant.git
cd cross-domain-office-assistant
2. 配置环境

cp .env.example .env
# 编辑 .env 文件，填入必要的配置
关键配置项：


# 大模型配置
LLM_API_KEY=your_minimax_api_key
LLM_BASE_URL=https://api.minimax.chat/v1
LLM_MODEL=MiniMax-Text-01

# 数据库配置（Docker Compose 会自动设置）
MYSQL_HOST=emoa-mysql
MYSQL_PASSWORD=emoa123456
3. 一键启动

docker-compose up -d
服务将在以下端口运行：

8001 - API 服务
3306 - MySQL 数据库
6379 - Redis 缓存
4. 配置微信机器人

cd ../clawbot
node bridge.mjs
扫码登录微信，机器人即可上线。

💬 使用流程
步骤 1：收到绑定链接
首次使用，向机器人发送任意消息，会收到绑定链接：


您好！欢迎使用哈基办公智能助手。

检测到您还未完成平台配置绑定，请点击下方链接完成配置：

http://你的服务器IP:8001/binding.html?token=xxx

配置完成后即可使用以下功能：
• 飞书消息发送与查询
• 钉钉消息发送与查询
• 企业微信消息发送与查询
• OneDrive/SharePoint 文件操作（Excel/Word）
• 跨平台数据同步与协作
步骤 2：打开绑定页面
复制链接到浏览器打开
填入要绑定的平台凭证
飞书配置：

App ID：飞书应用的 App ID
App Secret：飞书应用的 App Secret
钉钉配置：

App Key：钉钉应用的 App Key
App Secret：钉钉应用的 App Secret
企业微信配置：

Corp ID：企业 ID
Secret：应用 Secret
步骤 3：开始使用
绑定成功后，直接发送指令即可，例如：


给张三发一条飞书消息，说下午三点开会
查询钉钉群里昨天的消息
🛠️ 本地开发

# 安装依赖
pip install -r requirements.txt

# 运行开发服务器
uvicorn app.main:app --reload --port 8001

# 运行测试
pytest tests/
🔒 安全说明
API 密钥使用 Fernet 对称加密存储
建议生产环境启用 HTTPS
定期更换 API 密钥
❓ 常见问题
Q: 机器人无响应？

检查微信是否已扫码登录
确认服务器端口 8001 可访问
查看后端日志：docker logs emoa-api
Q: 绑定链接过期？

链接有效期 30 分钟
重新发送消息获取新链接
Q: 如何查看日志？


# API 日志
docker logs -f emoa-api

# 数据库日志
docker logs -f emoa-mysql

# Redis 日志
docker logs -f emoa-redis
📞 联系方式
wx:13974809518 


