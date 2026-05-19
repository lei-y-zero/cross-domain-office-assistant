"""
任务日志模型
"""
from sqlalchemy import Column, Integer, String, DateTime, Text, Enum, func, ForeignKey, Index
from sqlalchemy.dialects.mysql import JSON
from sqlalchemy.orm import relationship
import enum
from app.database import Base


class TaskStatus(str, enum.Enum):
    """任务状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"


class TaskLog(Base):
    """任务执行日志表"""
    __tablename__ = "task_logs"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    session_id = Column(String(128), nullable=False, index=True)
    task_type = Column(String(64), nullable=False)
    task_input = Column(JSON, nullable=True)
    task_output = Column(JSON, nullable=True)
    status = Column(Enum(TaskStatus), default=TaskStatus.PENDING, nullable=False)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    completed_at = Column(DateTime, nullable=True)

    # 关系
    user = relationship("User", back_populates="task_logs")

    # 索引
    __table_args__ = (
        Index("idx_user_session_created", "user_id", "session_id", "created_at"),
    )

    def __repr__(self):
        return f"<TaskLog(id={self.id}, user_id={self.user_id}, task_type='{self.task_type}', status='{self.status}')>"

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "session_id": self.session_id,
            "task_type": self.task_type,
            "task_input": self.task_input,
            "task_output": self.task_output,
            "status": self.status.value if self.status else None,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None
        }