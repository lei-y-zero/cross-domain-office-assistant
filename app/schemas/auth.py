"""
认证相关 Pydantic 模型
"""
from pydantic import BaseModel, Field, field_validator
from typing import Optional


class UserRegister(BaseModel):
    """用户注册请求"""
    username: str = Field(..., min_length=3, max_length=64, description="用户名")
    password: str = Field(..., min_length=6, max_length=128, description="密码")

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        if not v.replace("_", "").replace("-", "").isalnum():
            raise ValueError("用户名只能包含字母、数字、下划线和横线")
        return v.lower()


class UserLogin(BaseModel):
    """用户登录请求"""
    username: str = Field(..., min_length=3, max_length=64, description="用户名")
    password: str = Field(..., min_length=6, max_length=128, description="密码")


class TokenResponse(BaseModel):
    """Token 响应"""
    success: bool = True
    access_token: str
    token_type: str = "bearer"
    user_id: int


class UserInfo(BaseModel):
    """用户信息"""
    id: int
    username: str
    created_at: Optional[str] = None

    class Config:
        from_attributes = True