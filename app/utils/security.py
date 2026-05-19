"""
安全工具 - 密码哈希、JWT Token、敏感字段加密
"""
import base64
import os
from datetime import datetime, timedelta
from typing import Optional, Union
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
import cryptography.fernet

from app.config import settings
from app.database import get_db
from app.models.user import User

# 密码哈希上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Bearer Token 安全依赖
security = HTTPBearer()

# Fernet 对称加密（用于敏感字段加密存储）
_fernet_key: Optional[bytes] = None


def _get_fernet_key() -> bytes:
    """获取 Fernet 加密密钥（基于 JWT_SECRET_KEY 派生）"""
    global _fernet_key
    if _fernet_key is None:
        # 使用 JWT_SECRET_KEY 的前32字节派生 Fernet 密钥
        key_material = settings.JWT_SECRET_KEY.encode()[:32]
        # 补足32字节并转换为 Fernet 兼容格式
        padded = key_material.ljust(32, b'\0')
        _fernet_key = base64.urlsafe_b64encode(padded)
    return _fernet_key


def encrypt_field(value: Union[str, None]) -> Union[str, None]:
    """
    加密敏感字段

    Args:
        value: 待加密的字符串，None 返回 None

    Returns:
        加密后的 Base64 字符串，None 返回 None
    """
    if value is None:
        return None

    try:
        f = cryptography.fernet.Fernet(_get_fernet_key())
        encrypted = f.encrypt(value.encode('utf-8'))
        return encrypted.decode('utf-8')
    except Exception:
        # 如果加密失败，返回原值（兼容旧数据）
        return value


def decrypt_field(encrypted_value: Union[str, None]) -> Union[str, None]:
    """
    解密敏感字段

    Args:
        encrypted_value: 加密后的 Base64 字符串，None 返回 None

    Returns:
        解密后的原始字符串，None 返回 None
    """
    if encrypted_value is None:
        return None

    try:
        f = cryptography.fernet.Fernet(_get_fernet_key())
        decrypted = f.decrypt(encrypted_value.encode('utf-8'))
        return decrypted.decode('utf-8')
    except Exception:
        # 如果解密失败，返回原值（兼容旧数据）
        return encrypted_value


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """获取密码哈希"""
    return pwd_context.hash(password)


def create_access_token(user_id: int, username: str, expires_delta: Optional[timedelta] = None) -> str:
    """创建访问令牌"""
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode = {
        "sub": str(user_id),
        "username": username,
        "exp": expire,
        "iat": datetime.utcnow()
    }

    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )
    return encoded_jwt


def verify_token(token: str) -> dict:
    """验证并解码 Token"""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的认证凭据",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """获取当前登录用户"""
    token = credentials.credentials
    payload = verify_token(token)

    user_id = int(payload.get("sub"))
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的认证凭据"
        )

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户不存在"
        )

    return user


async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """获取当前用户（可选，不强制认证）"""
    if credentials is None:
        return None

    try:
        token = credentials.credentials
        payload = verify_token(token)
        user_id = int(payload.get("sub"))

        if user_id is None:
            return None

        user = db.query(User).filter(User.id == user_id).first()
        return user
    except Exception:
        return None