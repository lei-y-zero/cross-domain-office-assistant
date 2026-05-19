"""
微信桥接相关 Pydantic 模型
"""
from pydantic import BaseModel, Field
from typing import Optional, Literal


class ClawBotMessage(BaseModel):
    """ClawBot 接收的消息格式"""
    from_user: str = Field(..., description="发送者用户ID")
    content: str = Field(..., description="消息内容")
    session_id: Optional[str] = Field(default=None, description="会话ID")
    timestamp: Optional[int] = Field(default=None, description="时间戳")


class ClawBotResponse(BaseModel):
    """ClawBot 响应格式"""
    reply: str = Field(..., description="回复内容")
    session_id: Optional[str] = Field(default=None, description="会话ID")


class WeChatMessage(BaseModel):
    """微信消息格式（扩展）"""
    msg_id: Optional[str] = Field(default=None, description="消息ID")
    from_user: str = Field(..., description="发送者")
    to_user: Optional[str] = Field(default=None, description="接收者")
    content: str = Field(..., description="内容")
    msg_type: Optional[str] = Field(default="text", description="消息类型")
    timestamp: Optional[int] = Field(default=None, description="时间戳")