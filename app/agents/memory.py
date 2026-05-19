"""
记忆 Agent - 管理上下文、用户状态、长期记忆、滑动窗口
"""
import json
import time
from typing import Dict, Any, Optional, List
from sqlalchemy.orm import Session
from app.agents.base import BaseAgent, AgentType, AgentResponse
from app.models.chat_memory import ChatMemory, RoleType
from app.redis_client import get_redis, RedisClient
from app.config import settings


class MemoryAgent(BaseAgent):
    """记忆 Agent - 管理会话上下文和用户状态"""

    def __init__(self):
        super().__init__()
        self.window_size = settings.MEMORY_WINDOW_SIZE
        self.session_expire = settings.SESSION_EXPIRE_MINUTES * 60

    @property
    def agent_type(self) -> AgentType:
        return AgentType.MEMORY

    @property
    def system_prompt(self) -> str:
        return """你是一个记忆管理专家。你的职责是：

1. 管理会话上下文 - 维护当前对话的上下文窗口
2. 用户状态管理 - 记住用户的偏好和状态
3. 长期记忆存储 - 将重要信息持久化
4. 滑动窗口维护 - 保持对话连贯性的同时避免上下文膨胀
5. 本地文件上下文 - 记住用户常用的本地目录、模板路径

记忆操作：
- get_context: 获取当前上下文
- save_context: 保存对话到上下文
- clear_context: 清除当前会话
- get_long_term: 获取长期记忆
- save_long_term: 保存长期记忆
- extract_memory: 从对话中提取关键信息
- save_file_context: 保存本地文件操作上下文（如常用目录、最近文件）
- get_file_context: 获取本地文件操作相关的上下文"""

    async def execute(self, task: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> AgentResponse:
        """
        执行记忆任务

        Args:
            task: 任务定义，格式为 {"action": "xxx", ...}
            context: 执行上下文

        Returns:
            记忆操作结果
        """
        if context is None:
            context = {}

        try:
            action = task.get("action", "")

            if action == "get_context":
                result = await self._get_context(context)
            elif action == "save_context":
                result = await self._save_context(task, context)
            elif action == "clear_context":
                result = await self._clear_context(context)
            elif action == "get_long_term":
                result = await self._get_long_term(context)
            elif action == "save_long_term":
                result = await self._save_long_term(task, context)
            elif action == "extract_memory":
                result = await self._extract_memory(task, context)
            elif action == "save_file_context":
                result = await self._save_file_context(task, context)
            elif action == "get_file_context":
                result = await self._get_file_context(context)
            else:
                result = await self._get_context(context)

            return AgentResponse(
                success=True,
                result=result,
                agent_type=self.agent_type,
                message="记忆操作完成"
            )

        except Exception as e:
            return AgentResponse(
                success=False,
                result=None,
                agent_type=self.agent_type,
                message=f"记忆操作失败: {str(e)}"
            )

    async def _get_context(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """获取当前会话上下文"""
        user_id = context.get("user_id")
        session_id = context.get("session_id", f"wechat:{user_id}")

        if not user_id:
            return {"history": [], "session_id": session_id}

        redis = get_redis()

        # 从 Redis 获取最近 N 条对话
        key = f"emoa:{user_id}:{session_id}:history"
        history = redis.lrange(key, 0, self.window_size - 1)

        # 解析历史记录
        parsed_history = []
        for item in history:
            try:
                parsed_history.append(json.loads(item))
            except:
                parsed_history.append({"role": "unknown", "content": item})

        return {
            "history": parsed_history,
            "session_id": session_id,
            "window_size": self.window_size
        }

    async def _save_context(self, task: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """保存对话到上下文"""
        user_id = context.get("user_id")
        session_id = context.get("session_id", f"wechat:{user_id}")
        user_message = task.get("task", "")
        assistant_response = task.get("response", "")

        if not user_id:
            return {"saved": False, "reason": "no user_id"}

        redis = get_redis()
        key = f"emoa:{user_id}:{session_id}:history"

        # 保存用户消息
        if user_message:
            user_msg = json.dumps({
                "role": "user",
                "content": user_message,
                "timestamp": int(time.time())
            }, ensure_ascii=False)
            redis.rpush(key, user_msg)

        # 保存助手回复
        if assistant_response:
            assistant_msg = json.dumps({
                "role": "assistant",
                "content": assistant_response,
                "timestamp": int(time.time())
            }, ensure_ascii=False)
            redis.rpush(key, assistant_msg)

        # 滑动窗口：只保留最近 N 条
        redis.ltrim(key, -self.window_size, -1)

        # 设置过期时间
        redis.expire(key, self.session_expire)

        return {
            "saved": True,
            "session_id": session_id,
            "message_count": redis.llen(key)
        }

    async def _clear_context(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """清除当前会话"""
        user_id = context.get("user_id")
        session_id = context.get("session_id", f"wechat:{user_id}")

        if not user_id:
            return {"cleared": False, "reason": "no user_id"}

        redis = get_redis()
        key = f"emoa:{user_id}:{session_id}:history"
        redis.delete(key)

        return {"cleared": True, "session_id": session_id}

    async def _get_long_term(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """获取长期记忆（从数据库）"""
        user_id = context.get("user_id")
        session_id = context.get("session_id")

        if not user_id:
            return {"memories": [], "reason": "no user_id"}

        # 这里需要数据库会话，但在 Agent 中我们通过 Redis 缓存
        # 实际项目中可以从 MySQL 读取
        redis = get_redis()
        key = f"emoa:{user_id}:long_term"
        memories = redis.get_json(key)

        return {
            "memories": memories or [],
            "user_id": user_id
        }

    async def _save_long_term(self, task: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """保存长期记忆"""
        user_id = context.get("user_id")
        content = task.get("content", "")
        memory_type = task.get("memory_type", "general")

        if not user_id:
            return {"saved": False, "reason": "no user_id"}

        if not content:
            return {"saved": False, "reason": "empty content"}

        redis = get_redis()
        key = f"emoa:{user_id}:long_term"

        # 获取现有记忆
        memories = redis.get_json(key) or []

        # 添加新记忆
        memories.append({
            "type": memory_type,
            "content": content,
            "timestamp": int(time.time())
        })

        # 只保留最近 100 条长期记忆
        memories = memories[-100:]

        # 保存
        redis.set_json(key, memories, expire=30 * 24 * 3600)  # 30 天

        return {
            "saved": True,
            "total_memories": len(memories)
        }

    async def _extract_memory(self, task: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """从对话中提取关键信息存入长期记忆"""
        content = task.get("content", "")

        if not content:
            return {"extracted": False, "reason": "empty content"}

        # 使用 LLM 提取关键信息
        prompt = f"""从以下对话内容中提取需要长期记忆的关键信息（如用户偏好、重要事实等）：

{content}

请以 JSON 格式返回：
{{"memories": [{{"type": "preference|fact|other", "content": "具体内容"}}]}}

如果没有需要记忆的内容，返回空数组。"""

        try:
            result = await self.think(prompt)

            # 解析 JSON
            if "{" in result and "}" in result:
                start = result.find("{")
                end = result.rfind("}") + 1
                extracted = json.loads(result[start:end])
                memories = extracted.get("memories", [])

                # 保存到长期记忆
                for mem in memories:
                    await self._save_long_term({
                        "content": mem.get("content", ""),
                        "memory_type": mem.get("type", "other")
                    }, context)

                return {
                    "extracted": True,
                    "count": len(memories),
                    "memories": memories
                }

        except Exception as e:
            pass

        return {"extracted": False, "reason": str(e)}

    async def save_to_db(
        self,
        db: Session,
        user_id: int,
        session_id: str,
        role: RoleType,
        content: str
    ) -> ChatMemory:
        """保存记忆到数据库（持久化）"""
        memory = ChatMemory(
            user_id=user_id,
            session_id=session_id,
            role=role,
            content=content
        )
        db.add(memory)
        db.commit()
        db.refresh(memory)
        return memory

    async def get_from_db(
        self,
        db: Session,
        user_id: int,
        session_id: str,
        limit: int = 20
    ) -> List[ChatMemory]:
        """从数据库获取记忆"""
        return db.query(ChatMemory).filter(
            ChatMemory.user_id == user_id,
            ChatMemory.session_id == session_id
        ).order_by(ChatMemory.created_at.desc()).limit(limit).all()

    # ==================== 本地文件上下文方法 ====================

    async def _save_file_context(self, task: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """
        保存本地文件操作上下文
        包括：常用目录、最近使用的文件、模板路径等
        """
        user_id = context.get("user_id")

        if not user_id:
            return {"saved": False, "reason": "no user_id"}

        redis = get_redis()
        key = f"emoa:{user_id}:file_context"

        # 获取现有文件上下文
        file_context = redis.get_json(key) or {
            "recent_dirs": [],
            "recent_files": [],
            "templates": {},
            "last_dir": None
        }

        # 更新上下文
        if "recent_dir" in task:
            dir_path = task["recent_dir"]
            if dir_path not in file_context["recent_dirs"]:
                file_context["recent_dirs"].insert(0, dir_path)
                file_context["recent_dirs"] = file_context["recent_dirs"][:10]  # 保留最近10个
            file_context["last_dir"] = dir_path

        if "recent_file" in task:
            file_info = task["recent_file"]
            if isinstance(file_info, str):
                file_info = {"path": file_info}
            if file_info.get("path") not in [f.get("path") for f in file_context["recent_files"]]:
                file_context["recent_files"].insert(0, file_info)
                file_context["recent_files"] = file_context["recent_files"][:20]  # 保留最近20个

        if "template" in task:
            template_name = task["template"].get("name", "default")
            file_context["templates"][template_name] = task["template"]

        # 保存到 Redis，30天过期
        redis.set_json(key, file_context, expire=30 * 24 * 3600)

        return {
            "saved": True,
            "file_context": file_context
        }

    async def _get_file_context(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        获取本地文件操作相关的上下文
        包括：常用目录、最近使用的文件、模板路径等
        """
        user_id = context.get("user_id")

        if not user_id:
            return {
                "recent_dirs": [],
                "recent_files": [],
                "templates": {},
                "last_dir": None
            }

        redis = get_redis()
        key = f"emoa:{user_id}:file_context"
        file_context = redis.get_json(key)

        if not file_context:
            return {
                "recent_dirs": [],
                "recent_files": [],
                "templates": {},
                "last_dir": None
            }

        return file_context