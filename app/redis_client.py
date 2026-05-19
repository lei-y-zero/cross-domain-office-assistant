"""
Redis 客户端管理
"""
import json
import redis
from typing import Optional, Any
from app.config import settings


class RedisClient:
    """Redis 客户端封装"""

    def __init__(self):
        password = settings.REDIS_PASSWORD if settings.REDIS_PASSWORD else None
        self.client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            password=password,
            db=settings.REDIS_DB,
            decode_responses=True
        )

    def get(self, key: str) -> Optional[str]:
        """获取值"""
        return self.client.get(key)

    def set(self, key: str, value: str, expire: Optional[int] = None) -> bool:
        """设置值"""
        if expire:
            return self.client.setex(key, expire, value)
        return self.client.set(key, value)

    def delete(self, key: str) -> int:
        """删除键"""
        return self.client.delete(key)

    def exists(self, key: str) -> bool:
        """检查键是否存在"""
        return self.client.exists(key) > 0

    def get_json(self, key: str) -> Optional[Any]:
        """获取 JSON 格式的值"""
        value = self.get(key)
        if value:
            return json.loads(value)
        return None

    def set_json(self, key: str, value: Any, expire: Optional[int] = None) -> bool:
        """设置 JSON 格式的值"""
        return self.set(key, json.dumps(value, ensure_ascii=False), expire)

    def lpush(self, key: str, *values: str) -> int:
        """左侧插入"""
        return self.client.lpush(key, *values)

    def rpush(self, key: str, *values: str) -> int:
        """右侧插入"""
        return self.client.rpush(key, *values)

    def lrange(self, key: str, start: int = 0, end: int = -1) -> list:
        """获取列表范围"""
        return self.client.lrange(key, start, end)

    def ltrim(self, key: str, start: int, end: int) -> bool:
        """修剪列表"""
        return self.client.ltrim(key, start, end)

    def expire(self, key: str, seconds: int) -> bool:
        """设置过期时间"""
        return self.client.expire(key, seconds)

    def ttl(self, key: str) -> int:
        """获取剩余生存时间"""
        return self.client.ttl(key)

    def scan_iter(self, match: str = "*") -> list:
        """扫描所有匹配的键"""
        keys = []
        for key in self.client.scan_iter(match=match):
            keys.append(key)
        return keys

    def mget(self, keys: list) -> list:
        """批量获取"""
        return self.client.mget(keys)


# 全局 Redis 客户端实例
redis_client = RedisClient()


def get_redis() -> RedisClient:
    """获取 Redis 客户端"""
    return redis_client