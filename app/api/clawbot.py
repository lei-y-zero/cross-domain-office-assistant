"""
微信桥接 API 路由 - ClawBot 入口
"""
import time
import uuid
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.models.user import User
from app.models.user_binding import UserBinding
from app.models.user_config import UserConfig
from app.schemas.clawbot import ClawBotMessage, ClawBotResponse
from app.agents.base import CoordinatorAgent
from app.utils.helpers import generate_session_id
from app.redis_client import get_redis

router = APIRouter(prefix="/clawbot", tags=["微信桥接"])


def _get_binding_link(wechat_openid: str) -> str:
    """生成绑定链接"""
    import base64
    from datetime import datetime, timedelta

    expire_at = datetime.utcnow() + timedelta(minutes=30)
    token_data = f"{wechat_openid}|{expire_at.isoformat()}"
    token = base64.urlsafe_b64encode(token_data.encode()).decode()

    # FRONTEND_BASE_URL - 部署时需要配置为实际的服务器URL
    from app.config import settings
    frontend_base = getattr(settings, 'FRONTEND_BASE_URL', 'http://162.211.183.231:8001')
    return f"{frontend_base}/binding.html?token={token}"


@router.post("/receive", response_model=ClawBotResponse)
async def receive_message(
    request: ClawBotMessage,
    db: Session = Depends(get_db)
):
    """
    接收微信桥接工具转发的消息（核心入口）

    接收格式（来自 ClawBot 桥接工具）：
    ```json
    {
        "from_user": "用户微信OpenID",
        "content": "用户发送的消息内容"
    }
    ```

    返回格式（给 ClawBot 桥接工具）：
    ```json
    {
        "reply": "AI 助手的回复内容"
    }
    ```

    处理流程：
    1. 通过 from_user（微信OpenID）识别用户
    2. 检查是否已绑定配置
    3. 未绑定则自动推送配置链接
    4. 已绑定则进入多智能体流程
    5. 返回执行结果
    """
    wechat_openid = request.from_user
    content = request.content.strip()

    # 如果没有提供 session_id，生成一个
    session_id = request.session_id or f"wechat:{wechat_openid}"

    # 查找用户绑定记录
    user_binding = db.query(UserBinding).filter(
        UserBinding.wechat_openid == wechat_openid
    ).first()

    # 检查是否已绑定配置
    if user_binding is None or not user_binding.is_bound:
        # 未绑定配置，自动推送绑定链接
        binding_link = _get_binding_link(wechat_openid)

        # 创建未绑定用户记录（用于后续绑定）
        if user_binding is None:
            user_binding = UserBinding(wechat_openid=wechat_openid, is_bound=False)
            db.add(user_binding)
            db.commit()

        welcome_message = """您好！欢迎使用 哈基办公智能助手。

检测到您还未完成平台配置绑定，请点击下方链接完成配置：

{binding_link}

配置完成后即可使用以下功能：
• 飞书消息发送与查询
• 钉钉消息发送与查询
• 企业微信消息发送与查询
• OneDrive/SharePoint 文件操作（Excel/Word）
• 跨平台数据同步与协作

如有问题，请联系管理员。""".format(binding_link=binding_link)

        return ClawBotResponse(
            reply=welcome_message,
            session_id=session_id
        )

    # 已绑定：获取用户配置，构建执行上下文
    user_configs = []

    # 加载用户的平台配置（老式 UserConfig 兼容）
    if user_binding.is_bound:
        # 获取 User 对象（如果有的话）
        # 注意：新的架构中用户直接通过 OpenID 识别，不需要 user_id 映射

        # 尝试加载 UserConfig（兼容老式配置）
        try:
            # 从 Redis 获取 user_id 绑定（如果有的话）
            redis = get_redis()
            bind_key = f"emoa:bind:{wechat_openid}"
            user_id_str = redis.get(bind_key)

            if user_id_str:
                user_id = int(user_id_str)
                configs = db.query(UserConfig).filter(
                    UserConfig.user_id == user_id,
                    UserConfig.enabled == True
                ).all()

                user_configs = [
                    {
                        "platform": config.platform.value,
                        "enabled": config.enabled,
                        "config_data": config.config_data
                    }
                    for config in configs
                ]
        except Exception:
            pass

    # 构建执行上下文（包含 wechat_openid 用于动态加载用户配置）
    context = {
        "wechat_openid": wechat_openid,  # 核心：微信OpenID标识
        "session_id": session_id,
        "user_configs": user_configs,
        "platform": "wechat",
        "from_user": wechat_openid
    }

    # 保存用户消息到记忆（使用 OpenID 作为 key 一部分）
    redis = get_redis()
    history_key = f"emoa:openid:{wechat_openid}:history"
    redis.rpush(history_key, f'{{"role":"user","content":{_escape_json(content)},"timestamp":{int(time.time())}}}')
    redis.ltrim(history_key, -20, -1)  # 滑动窗口
    redis.expire(history_key, 30 * 60)  # 30分钟过期

    try:
        # 创建协调器并执行
        coordinator = CoordinatorAgent()
        response = await coordinator.execute(content, context=context)

        # 保存助手回复到记忆
        reply_content = response.result if response.success else f"抱歉，哈基办公智能助手处理出现问题: {response.message}"
        redis.rpush(history_key, f'{{"role":"assistant","content":{_escape_json(reply_content)},"timestamp":{int(time.time())}}}')

        return ClawBotResponse(
            reply=reply_content,
            session_id=session_id
        )

    except Exception as e:
        error_reply = f"抱歉，哈基办公智能助手服务出现异常: {str(e)[:50]}"
        return ClawBotResponse(
            reply=error_reply,
            session_id=session_id
        )


@router.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "service": "ClawBot Bridge API",
        "timestamp": int(time.time())
    }


@router.get("/status/{wechat_openid}")
async def check_user_status(
    wechat_openid: str,
    db: Session = Depends(get_db)
):
    """检查用户绑定状态"""
    user_binding = db.query(UserBinding).filter(
        UserBinding.wechat_openid == wechat_openid
    ).first()

    if user_binding is None:
        return {
            "success": True,
            "is_bound": False,
            "wechat_openid": wechat_openid
        }

    return {
        "success": True,
        "is_bound": user_binding.is_bound,
        "bound_at": user_binding.bound_at.isoformat() if user_binding.bound_at else None,
        "has_feishu": user_binding.has_feishu_config(),
        "has_dingtalk": user_binding.has_dingtalk_config(),
        "has_wecom": user_binding.has_wecom_config(),
        "has_microsoft": user_binding.has_microsoft_config()
    }


@router.post("/bind")
async def bind_wechat_user(
    from_user: str,
    user_id: int,
    db: Session = Depends(get_db)
):
    """
    绑定微信用户到系统账号（兼容老接口）

    - **from_user**: 微信用户 OpenID
    - **user_id**: 系统用户ID
    """
    # 检查用户是否存在
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )

    # 将绑定关系存入 Redis
    redis = get_redis()
    bind_key = f"emoa:bind:{from_user}"
    redis.set(bind_key, str(user_id), expire=365 * 24 * 3600)  # 1年过期

    return {"success": True, "message": "绑定成功"}


@router.delete("/unbind/{from_user}")
async def unbind_wechat_user(
    from_user: str,
    db: Session = Depends(get_db)
):
    """
    解绑微信用户

    - **from_user**: 微信用户 OpenID
    """
    redis = get_redis()
    bind_key = f"emoa:bind:{from_user}"
    redis.delete(bind_key)

    return {"success": True, "message": "解绑成功"}


def _escape_json(text: str) -> str:
    """转义 JSON 字符串"""
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r")