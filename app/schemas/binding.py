"""
用户绑定相关 Pydantic 模型 - 微信OpenID与各平台配置绑定
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime


class FeishuBinding(BaseModel):
    """飞书配置绑定"""
    app_key: str = Field(..., description="飞书 AppKey")
    app_secret: str = Field(..., description="飞书 AppSecret")


class DingTalkBinding(BaseModel):
    """钉钉配置绑定"""
    app_key: str = Field(..., description="钉钉 Client ID/AppKey")
    app_secret: str = Field(..., description="钉钉 Client Secret/AppSecret")


class WeComBinding(BaseModel):
    """企业微信配置绑定"""
    corp_id: str = Field(..., description="企微 CorpID")
    agent_id: str = Field(..., description="企微 AgentID")
    agent_secret: str = Field(..., description="企微 AgentSecret")


class MicrosoftBinding(BaseModel):
    """微软 Graph API 配置绑定"""
    client_id: str = Field(..., description="微软 Application Client ID")
    client_secret: str = Field(..., description="微软 Application Client Secret")
    tenant_id: str = Field(..., description="微软 Tenant ID")


class OneDriveSetting(BaseModel):
    """OneDrive 个人文件夹偏好设置"""
    root_folder_id: Optional[str] = Field(None, description="OneDrive 根目录 ID")
    allowed_folder_ids: Optional[List[str]] = Field(None, description="允许访问的文件夹 ID 列表")


class UserBindingSubmit(BaseModel):
    """用户配置绑定提交"""
    wechat_openid: str = Field(..., description="微信 OpenID（从 Bot 消息中获取）")
    feishu: Optional[FeishuBinding] = Field(None, description="飞书配置")
    dingtalk: Optional[DingTalkBinding] = Field(None, description="钉钉配置")
    wecom: Optional[WeComBinding] = Field(None, description="企微配置")
    microsoft: Optional[MicrosoftBinding] = Field(None, description="微软配置")
    oneDrive: Optional[OneDriveSetting] = Field(None, description="OneDrive 设置")


class UserBindingUpdate(BaseModel):
    """用户配置更新提交"""
    feishu: Optional[FeishuBinding] = Field(None, description="飞书配置")
    dingtalk: Optional[DingTalkBinding] = Field(None, description="钉钉配置")
    wecom: Optional[WeComBinding] = Field(None, description="企微配置")
    microsoft: Optional[MicrosoftBinding] = Field(None, description="微软配置")
    oneDrive: Optional[OneDriveSetting] = Field(None, description="OneDrive 设置")


class UserBindingResponse(BaseModel):
    """用户绑定响应（公开信息，敏感字段隐藏）"""
    wechat_openid: str
    is_bound: bool
    bound_at: Optional[datetime] = None
    has_feishu: bool = Field(..., description="是否已绑定飞书")
    has_dingtalk: bool = Field(..., description="是否已绑定钉钉")
    has_wecom: bool = Field(..., description="是否已绑定企微")
    has_microsoft: bool = Field(..., description="是否已绑定微软")
    oneDrive_root_folder_id: Optional[str] = None

    class Config:
        from_attributes = True


class UserBindingDetailResponse(BaseModel):
    """用户绑定详情响应（包含各平台配置状态）"""
    wechat_openid: str
    is_bound: bool
    bound_at: Optional[datetime] = None
    feishu_configured: bool = False
    dingtalk_configured: bool = False
    wecom_configured: bool = False
    microsoft_configured: bool = False
    oneDrive_root_folder_id: Optional[str] = None

    class Config:
        from_attributes = True


class BindingLinkRequest(BaseModel):
    """获取绑定链接请求"""
    wechat_openid: str = Field(..., description="微信 OpenID")


class BindingLinkResponse(BaseModel):
    """获取绑定链接响应"""
    url: str = Field(..., description="配置绑定页面 URL")
    expire_at: datetime = Field(..., description="链接过期时间")