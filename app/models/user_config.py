"""
用户配置模型
"""
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Enum, func, ForeignKey
from sqlalchemy.dialects.mysql import JSON
from sqlalchemy.orm import relationship
import enum
from app.database import Base


class PlatformType(str, enum.Enum):
    """平台类型枚举"""
    FEISHU = "feishu"
    DINGTALK = "dingtalk"
    WECOM = "wecom"


class UserConfig(Base):
    """用户配置表 - 存储飞书/钉钉/企微配置"""
    __tablename__ = "user_configs"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    platform = Column(Enum(PlatformType), nullable=False)
    config_data = Column(JSON, nullable=False)  # 存储各平台的配置信息
    enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关系
    user = relationship("User", back_populates="configs")

    def __repr__(self):
        return f"<UserConfig(id={self.id}, user_id={self.user_id}, platform='{self.platform}')>"

    def get_config(self) -> dict:
        """获取配置数据"""
        return self.config_data

    def is_enabled(self) -> bool:
        """检查是否启用"""
        return self.enabled