"""
钉钉 API 服务
"""
import httpx
import time
import hashlib
import base64
from typing import Optional, Dict, Any, List
from app.config import settings


class DingTalkService:
    """钉钉服务"""

    def __init__(self, client_id: str, client_secret: str):
        self.client_id = client_id
        self.client_secret = client_secret
        self.api_base = settings.DINGTALK_API_BASE
        self._access_token: Optional[str] = None
        self._token_expires_at: float = 0

    async def _get_access_token(self) -> str:
        """获取 access_token"""
        # 检查缓存的 token 是否有效
        if self._access_token and time.time() < self._token_expires_at:
            return self._access_token

        url = f"{self.api_base}/gettoken"
        params = {
            "appkey": self.client_id,
            "appsecret": self.client_secret
        }

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

            if data.get("errcode") != 0:
                raise ValueError(f"获取钉钉 access_token 失败: {data.get('errmsg')}")

            self._access_token = data["access_token"]
            # 提前 5 分钟过期
            self._token_expires_at = time.time() + data.get("expire_in", 7200) - 300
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

        if params is None:
            params = {}
        params["access_token"] = token

        async with httpx.AsyncClient(timeout=30) as client:
            if method.upper() == "GET":
                response = await client.get(url, params=params)
            elif method.upper() == "POST":
                response = await client.post(url, params=params, json=data)
            else:
                raise ValueError(f"不支持的 HTTP 方法: {method}")

            response.raise_for_status()
            result = response.json()

            if result.get("errcode") != 0:
                raise ValueError(f"钉钉 API 错误: {result.get('errmsg')}")

            return result

    async def send_message(
        self,
        user_ids: Optional[List[str]] = None,
        dept_ids: Optional[List[int]] = None,
        all: bool = False
    ) -> Dict[str, Any]:
        """发送消息（需要配合消息通知 API）"""
        # 注意：钉钉发送消息需要使用单独的消息接口
        # 这里仅提供用户/部门 ID 列表的获取方法
        return {
            "user_ids": user_ids or [],
            "dept_ids": dept_ids or [],
            "all": all
        }

    async def send_text_message(self, to_users: List[str], content: str) -> Dict[str, Any]:
        """
        发送文本消息

        Args:
            to_users: 接收人的 userid 列表（最多 20 人）
            content: 消息内容

        Returns:
            发送结果
        """
        path = "/topapi/message/corpconversation_asyncsend"
        payload = {
            "agent_id": self.client_id,  # 注意：实际使用时需要使用实际的 agent_id
            "userids": to_users,
            "msg": {
                "msgtype": "text",
                "text": {
                    "content": content
                }
            }
        }
        return await self._request("POST", path, data=payload)

    async def get_user_info(self, user_id: str) -> Dict[str, Any]:
        """获取用户信息"""
        path = "/topapi/v2/user/get"
        payload = {"userid": user_id}
        return await self._request("POST", path, data=payload)

    async def get_user_list_by_dept(self, dept_id: int, page_size: int = 100) -> List[Dict[str, Any]]:
        """获取部门用户列表"""
        path = "/topapi/user/listid"
        payload = {
            "dept_id": dept_id
        }
        data = await self._request("POST", path, data=payload)
        return data.get("list", [])

    async def create_calendar_event(
        self,
        calendar_id: str,
        event: Dict[str, Any]
    ) -> Dict[str, Any]:
        """创建日历事件"""
        path = "/topapi/calendar/create"
        payload = {
            "calendar_id": calendar_id,
            "event": event
        }
        return await self._request("POST", path, data=payload)

    @classmethod
    def from_config(cls, config: Dict[str, Any]) -> "DingTalkService":
        """从配置创建服务实例"""
        return cls(
            client_id=config["client_id"],
            client_secret=config["client_secret"]
        )