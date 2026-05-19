"""
用户配置相关 Pydantic 模型
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, Literal
from datetime import datetime


class PlatformConfig(BaseModel):
    """平台配置基类"""
    enabled: bool = Field(default=True, description="是否启用")


class FeishuConfig(PlatformConfig):
    """飞书配置"""
    app_id: str = Field(..., description="飞书 App ID")
    app_secret: str = Field(..., description="飞书 App Secret")
    tenant_key: str = Field(..., description="飞书 Tenant Key")


class DingTalkConfig(PlatformConfig):
    """钉钉配置"""
    client_id: str = Field(..., description="钉钉 Client ID")
    client_secret: str = Field(..., description="钉钉 Client Secret")


class WeComConfig(PlatformConfig):
    """企业微信配置"""
    corp_id: str = Field(..., description="企微 Corp ID")
    agent_id: str = Field(..., description="企微 Agent ID")
    secret: str = Field(..., description="企微 Secret")


class UserConfigUpdate(BaseModel):
    """用户配置更新请求"""
    platform: Literal["feishu", "dingtalk", "wecom"] = Field(..., description="平台类型")
    config: Dict[str, Any] = Field(..., description="平台配置数据")
    enabled: bool = Field(default=True, description="是否启用")


class UserConfigResponse(BaseModel):
    """用户配置响应"""
    id: int
    user_id: int
    platform: str
    enabled: bool
    config_data: Dict[str, Any]
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class UserConfigsResponse(BaseModel):
    """用户所有配置响应"""
    configs: list[UserConfigResponse]