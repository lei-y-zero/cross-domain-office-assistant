"""
对话记忆模型
"""
from sqlalchemy import Column, Integer, String, DateTime, Text, Enum, func, ForeignKey, Index
from sqlalchemy.orm import relationship
import enum
from app.database import Base


class RoleType(str, enum.Enum):
    """角色类型枚举"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class ChatMemory(Base):
    """对话上下文记忆表"""
    __tablename__ = "chat_memory"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    session_id = Column(String(128), nullable=False, index=True)
    role = Column(Enum(RoleType), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    # 关系
    user = relationship("User", back_populates="chat_memories")

    # 索引
    __table_args__ = (
        Index("idx_user_session_created", "user_id", "session_id", "created_at"),
    )

    def __repr__(self):
        return f"<ChatMemory(id={self.id}, user_id={self.user_id}, role='{self.role}')>"

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "session_id": self.session_id,
            "role": self.role.value,
            "content": self.content,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }