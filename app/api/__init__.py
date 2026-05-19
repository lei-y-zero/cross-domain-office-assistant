"""
API 路由
"""
from app.api.auth import router as auth_router
from app.api.user import router as user_router
from app.api.agent import router as agent_router
from app.api.clawbot import router as clawbot_router
from app.api.binding import router as binding_router

__all__ = [
    "auth_router",
    "user_router",
    "agent_router",
    "clawbot_router",
    "binding_router",
]