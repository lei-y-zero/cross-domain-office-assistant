"""
飞书 API 服务
"""
import httpx
import json
from typing import Optional, Dict, Any, List
from app.config import settings


class FeishuService:
    """飞书服务"""

    def __init__(self, app_id: str, app_secret: str, tenant_key: str):
        self.app_id = app_id
        self.app_secret = app_secret
        self.tenant_key = tenant_key
        self.api_base = settings.FEISHU_API_BASE
        self._access_token: Optional[str] = None
        self._token_expires_at: float = 0

    async def _get_access_token(self) -> str:
        """获取 tenant_access_token"""
        import time
        # 检查缓存的 token 是否有效
        if self._access_token and time.time() < self._token_expires_at:
            return self._access_token

        url = f"{self.api_base}/auth/v3/tenant_access_token/internal"
        payload = {
            "app_id": self.app_id,
            "app_secret": self.app_secret
        }

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()

            if data.get("code") != 0:
                raise ValueError(f"获取飞书 access_token 失败: {data.get('msg')}")

            self._access_token = data["tenant_access_token"]
            # 提前 5 分钟过期
            self._token_expires_at = time.time() + data.get("expire", 7200) - 300
            return self._access_token

    async def _request(
        self,
        method: str,
        path: str,
        data: Optional[Dict] = None,
        params: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """发送 API 请求"""
        url = f"{self.api_base}{path}"
        token = await self._get_access_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

        async with httpx.AsyncClient(timeout=30) as client:
            if method.upper() == "GET":
                response = await client.get(url, headers=headers, params=params)
            elif method.upper() == "POST":
                response = await client.post(url, headers=headers, json=data)
            elif method.upper() == "PUT":
                response = await client.put(url, headers=headers, json=data)
            elif method.upper() == "DELETE":
                response = await client.delete(url, headers=headers, params=params)
            else:
                raise ValueError(f"不支持的 HTTP 方法: {method}")

            response.raise_for_status()
            result = response.json()

            if result.get("code") != 0:
                raise ValueError(f"飞书 API 错误: {result.get('msg')}")

            return result.get("data", {})

    async def send_message(
        self,
        receive_id_type: str,
        receive_id: str,
        msg_type: str,
        content: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        发送消息

        Args:
            receive_id_type: 接收者类型 (open_id, user_id, union_id, email, chat_id)
            receive_id: 接收者 ID
            msg_type: 消息类型 (text, post, image, file, audio, video, sticker, interactive)
            content: 消息内容

        Returns:
            发送结果
        """
        path = "/im/v1/messages"
        params = {"receive_id_type": receive_id_type}
        payload = {
            "receive_id": receive_id,
            "msg_type": msg_type,
            "content": json.dumps(content)
        }

        return await self._request("POST", path, data=payload, params=params)

    async def send_text_message(self, receive_id_type: str, receive_id: str, text: str) -> Dict[str, Any]:
        """发送文本消息"""
        return await self.send_message(receive_id_type, receive_id, "text", {"text": text})

    async def get_user_info(self, user_id: str) -> Dict[str, Any]:
        """获取用户信息"""
        path = f"/contact/v3/users/{user_id}"
        params = {"user_id_type": "open_id"}
        return await self._request("GET", path, params=params)

    async def get_user_list(self, department_id: str = "0", page_size: int = 100) -> List[Dict[str, Any]]:
        """获取部门用户列表"""
        path = "/contact/v3/users"
        params = {
            "department_id": department_id,
            "page_size": page_size,
            "user_id_type": "open_id"
        }
        data = await self._request("GET", path, params=params)
        return data.get("items", [])

    async def create_calendar_event(
        self,
        summary: str,
        description: str,
        start_time: Dict[str, Any],
        end_time: Dict[str, Any],
        attendee_ability: str = "can_see_others"
    ) -> Dict[str, Any]:
        """创建日历事件"""
        path = "/calendar/v4/calendars/primary/events"
        payload = {
            "summary": summary,
            "description": description,
            "start_time": start_time,
            "end_time": end_time,
            "attendee_ability": attendee_ability
        }
        return await self._request("POST", path, data=payload)

    async def search_messages(
        self,
        query: str,
        page_size: int = 20
    ) -> List[Dict[str, Any]]:
        """搜索消息"""
        path = "/im/v1/messages"
        params = {
            "query": query,
            "page_size": page_size
        }
        data = await self._request("GET", path, params=params)
        return data.get("items", [])

    @classmethod
    def from_config(cls, config: Dict[str, Any]) -> "FeishuService":
        """从配置创建服务实例"""
        return cls(
            app_id=config["app_id"],
            app_secret=config["app_secret"],
            tenant_key=config.get("tenant_key", "")
        )