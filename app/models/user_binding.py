"""
用户绑定模型 - 微信OpenID与各平台API配置绑定
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, func
from app.database import Base


class UserBinding(Base):
    """用户绑定表 - 基于微信OpenID存储各平台API配置（加密存储）"""
    __tablename__ = "user_bindings"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    wechat_openid = Column(String(128), unique=True, nullable=False, index=True, comment="微信OpenID")
    is_bound = Column(Boolean, default=False, nullable=False, comment="是否已完成配置绑定")
    bound_at = Column(DateTime, nullable=True, comment="绑定时间")

    # 飞书配置（加密存储）
    feishu_app_key = Column(String(512), nullable=True, comment="飞书AppKey(加密)")
    feishu_app_secret = Column(String(512), nullable=True, comment="飞书AppSecret(加密)")
    feishu_token = Column(Text, nullable=True, comment="飞书调用凭证(加密)")
    feishu_token_expires_at = Column(DateTime, nullable=True, comment="飞书Token过期时间")

    # 钉钉配置（加密存储）
    dingtalk_app_key = Column(String(512), nullable=True, comment="钉钉AppKey(加密)")
    dingtalk_app_secret = Column(String(512), nullable=True, comment="钉钉AppSecret(加密)")
    dingtalk_token = Column(Text, nullable=True, comment="钉钉调用凭证(加密)")
    dingtalk_token_expires_at = Column(DateTime, nullable=True, comment="钉钉Token过期时间")

    # 企业微信配置（加密存储）
    wecom_corp_id = Column(String(256), nullable=True, comment="企微CorpID(加密)")
    wecom_agent_id = Column(String(128), nullable=True, comment="企微AgentID(加密)")
    wecom_agent_secret = Column(String(512), nullable=True, comment="企微AgentSecret(加密)")
    wecom_token = Column(Text, nullable=True, comment="企微调用凭证(加密)")
    wecom_token_expires_at = Column(DateTime, nullable=True, comment="企微Token过期时间")

    # 微软 Graph API 配置（加密存储）
    microsoft_client_id = Column(String(256), nullable=True, comment="微软ClientID(加密)")
    microsoft_client_secret = Column(String(512), nullable=True, comment="微软ClientSecret(加密)")
    microsoft_tenant_id = Column(String(256), nullable=True, comment="微软TenantID(加密)")
    microsoft_access_token = Column(Text, nullable=True, comment="微软AccessToken(加密)")
    microsoft_refresh_token = Column(Text, nullable=True, comment="微软RefreshToken(加密)")
    microsoft_token_expires_at = Column(DateTime, nullable=True, comment="微软Token过期时间")

    # OneDrive 个人文件夹偏好设置
    oneDrive_root_folder_id = Column(String(256), nullable=True, comment="OneDrive根目录ID")
    allowed_folder_ids = Column(Text, nullable=True, comment="允许访问的文件夹ID列表(JSON)")

    # 通用字段
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<UserBinding(id={self.id}, wechat_openid='{self.wechat_openid}', is_bound={self.is_bound})>"

    def has_feishu_config(self) -> bool:
        """检查是否有飞书配置"""
        return bool(self.feishu_app_key and self.feishu_app_secret)

    def has_dingtalk_config(self) -> bool:
        """检查是否有钉钉配置"""
        return bool(self.dingtalk_app_key and self.dingtalk_app_secret)

    def has_wecom_config(self) -> bool:
        """检查是否有企微配置"""
        return bool(self.wecom_corp_id and self.wecom_agent_secret)

    def has_microsoft_config(self) -> bool:
        """检查是否有微软配置"""
        return bool(self.microsoft_client_id and self.microsoft_client_secret)

    def get_feishu_config(self) -> dict:
        """获取飞书配置（解密后）"""
        from app.utils.security import decrypt_field
        return {
            "app_key": decrypt_field(self.feishu_app_key) if self.feishu_app_key else None,
            "app_secret": decrypt_field(self.feishu_app_secret) if self.feishu_app_secret else None,
            "token": decrypt_field(self.feishu_token) if self.feishu_token else None
        }

    def get_dingtalk_config(self) -> dict:
        """获取钉钉配置（解密后）"""
        from app.utils.security import decrypt_field
        return {
            "app_key": decrypt_field(self.dingtalk_app_key) if self.dingtalk_app_key else None,
            "app_secret": decrypt_field(self.dingtalk_app_secret) if self.dingtalk_app_secret else None,
            "token": decrypt_field(self.dingtalk_token) if self.dingtalk_token else None
        }

    def get_wecom_config(self) -> dict:
        """获取企微配置（解密后）"""
        from app.utils.security import decrypt_field
        return {
            "corp_id": decrypt_field(self.wecom_corp_id) if self.wecom_corp_id else None,
            "agent_id": decrypt_field(self.wecom_agent_id) if self.wecom_agent_id else None,
            "agent_secret": decrypt_field(self.wecom_agent_secret) if self.wecom_agent_secret else None,
            "token": decrypt_field(self.wecom_token) if self.wecom_token else None
        }

    def get_microsoft_config(self) -> dict:
        """获取微软配置（解密后）"""
        from app.utils.security import decrypt_field
        return {
            "client_id": decrypt_field(self.microsoft_client_id) if self.microsoft_client_id else None,
            "client_secret": decrypt_field(self.microsoft_client_secret) if self.microsoft_client_secret else None,
            "tenant_id": decrypt_field(self.microsoft_tenant_id) if self.microsoft_tenant_id else None,
            "access_token": decrypt_field(self.microsoft_access_token) if self.microsoft_access_token else None,
            "refresh_token": decrypt_field(self.microsoft_refresh_token) if self.microsoft_refresh_token else None
        }

    def to_public_dict(self) -> dict:
        """转换为公开字典（敏感字段隐藏）"""
        return {
            "wechat_openid": self.wechat_openid,
            "is_bound": self.is_bound,
            "bound_at": self.bound_at.isoformat() if self.bound_at else None,
            "has_feishu": self.has_feishu_config(),
            "has_dingtalk": self.has_dingtalk_config(),
            "has_wecom": self.has_wecom_config(),
            "has_microsoft": self.has_microsoft_config(),
            "oneDrive_root_folder_id": self.oneDrive_root_folder_id
        }