"""
辅助函数
"""
import uuid
import hashlib
import time
from typing import Optional


def generate_session_id(user_id: int, platform: str = "wechat") -> str:
    """生成会话ID"""
    timestamp = str(int(time.time()))
    random_str = str(uuid.uuid4())[:8]
    raw = f"{user_id}:{platform}:{timestamp}:{random_str}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def generate_uuid() -> str:
    """生成 UUID"""
    return str(uuid.uuid4())


def mask_sensitive(text: str, visible_chars: int = 4) -> str:
    """脱敏敏感信息"""
    if len(text) <= visible_chars:
        return "*" * len(text)
    return text[:visible_chars] + "*" * (len(text) - visible_chars)


def mask_config(config: dict, sensitive_keys: list = None) -> dict:
    """脱敏配置中的敏感信息"""
    if sensitive_keys is None:
        sensitive_keys = ["app_secret", "client_secret", "secret", "password", "token"]

    masked = config.copy()
    for key in config:
        if any(sk in key.lower() for sk in sensitive_keys):
            if isinstance(config[key], str) and config[key]:
                masked[key] = mask_sensitive(config[key])
    return masked


def format_timestamp(timestamp: int) -> str:
    """格式化时间戳"""
    from datetime import datetime
    dt = datetime.fromtimestamp(timestamp)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def safe_json_loads(text: str, default=None):
    """安全的 JSON 解析"""
    import json
    try:
        return json.loads(text)
    except Exception:
        return default


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """截断文本"""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix