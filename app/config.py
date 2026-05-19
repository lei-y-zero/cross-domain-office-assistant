"""
应用配置管理
"""
import os
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """应用配置"""

    # 应用基础配置
    APP_NAME: str = "Enterprise Multi-Agent Office Automation"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # 数据库配置
    MYSQL_HOST: str = "emoa-mysql"
    MYSQL_PORT: int = 3306
    MYSQL_USER: str = "emoa"
    MYSQL_PASSWORD: str = "emoa123456"
    MYSQL_DATABASE: str = "emoa"

    # Redis 配置
    REDIS_HOST: str = "emoa-redis"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = "emoa123456"
    REDIS_DB: int = 0

    # JWT 配置
    JWT_SECRET_KEY: str = "emoa-secret-key-change-in-production-2024"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24小时

    # 大模型配置（统一在后端，用户不可见）
    LLM_PROVIDER: str = "openai"  # openai / zhipu / doubao
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "")
    LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-4o-mini")
    LLM_TIMEOUT: int = 60

    # 记忆配置
    MEMORY_WINDOW_SIZE: int = 20  # 滑动窗口大小
    SESSION_EXPIRE_MINUTES: int = 30  # 会话过期时间

    # 平台 API 配置
    FEISHU_API_BASE: str = "https://open.feishu.cn/open-apis"
    DINGTALK_API_BASE: str = "https://oapi.dingtalk.com"
    WECOM_API_BASE: str = "https://qyapi.weixin.qq.com"

    # 本地文件安全配置
    ALLOWED_LOCAL_DIRS: str = ""  # 允许访问的本地目录列表（用分号分隔）
    LOCAL_FILE_OUTPUT_DIR: str = ""  # 文件输出目录

    # Microsoft Graph API 配置（OneDrive/SharePoint/Office 365）
    MICROSOFT_CLIENT_ID: str = ""
    MICROSOFT_CLIENT_SECRET: str = ""
    MICROSOFT_TENANT_ID: str = ""

    @property
    def BASE_DIR(self) -> str:
        """获取应用基础目录"""
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def get_allowed_dirs(self) -> list:
        """获取允许的目录列表"""
        if self.ALLOWED_LOCAL_DIRS:
            return self.ALLOWED_LOCAL_DIRS
        # 默认允许应用目录下的 files 子目录
        return [os.path.join(self.BASE_DIR, "files")]

    def get_output_dir(self) -> str:
        """获取输出目录"""
        if self.LOCAL_FILE_OUTPUT_DIR:
            return self.LOCAL_FILE_OUTPUT_DIR
        return os.path.join(self.BASE_DIR, "output")

    @property
    def DATABASE_URL(self) -> str:
        return f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}?charset=utf8mb4"

    @property
    def REDIS_URL(self) -> str:
        return f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """获取单例配置"""
    return Settings()


settings = get_settings()