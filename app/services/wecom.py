"""
企业微信 API 服务
"""
import httpx
import time
import xml.etree.ElementTree as ET
from typing import Optional, Dict, Any, List
from app.config import settings


class WeComService:
    """企业微信服务"""

    def __init__(self, corp_id: str, agent_id: str, secret: str):
        self.corp_id = corp_id
        self.agent_id = agent_id
        self.secret = secret
        self.api_base = settings.WECOM_API_BASE
        self._access_token: Optional[str] = None
        self._token_expires_at: float = 0

    async def _get_access_token(self) -> str:
        """获取 access_token"""
        # 检查缓存的 token 是否有效
        if self._access_token and time.time() < self._token_expires_at:
            return self._access_token

        url = f"{self.api_base}/cgi-bin/gettoken"
        params = {
            "corpid": self.corp_id,
            "corpsecret": self.secret
        }

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

            if data.get("errcode") != 0:
                raise ValueError(f"获取企微 access_token 失败: {data.get('errmsg')}")

            self._access_token = data["access_token"]
            # 提前 5 分钟过期
            self._token_expires_at = time.time() + data.get("expires_in", 7200) - 300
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
                raise ValueError(f"企微 API 错误: {result.get('errmsg')}")

            return result

    async def send_text_message(self, to_user: str, content: str, agent_id: Optional[int] = None) -> Dict[str, Any]:
        """
        发送文本消息

        Args:
            to_user: 接收人的 userid（多个用 | 分隔）
            content: 消息内容
            agent_id: 应用 agent_id（默认为初始化时的 agent_id）

        Returns:
            发送结果
        """
        path = "/cgi-bin/message/send"
        payload = {
            "touser": to_user,
            "msgtype": "text",
            "agentid": agent_id or int(self.agent_id),
            "text": {
                "content": content
            }
        }
        return await self._request("POST", path, data=payload)

    async def send_message(
        self,
        to_user: str,
        msg_type: str,
        content: Dict[str, Any],
        agent_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        发送消息

        Args:
            to_user: 接收人
            msg_type: 消息类型 (text, image, voice, video, file, textcard, news, mpnews, markdown)
            content: 消息内容
            agent_id: 应用 agent_id

        Returns:
            发送结果
        """
        path = "/cgi-bin/message/send"
        payload = {
            "touser": to_user,
            "msgtype": msg_type,
            "agentid": agent_id or int(self.agent_id),
            msg_type: content
        }
        return await self._request("POST", path, data=payload)

    async def get_user_info(self, user_id: str) -> Dict[str, Any]:
        """获取用户信息"""
        path = "/cgi-bin/user/get"
        params = {"userid": user_id}
        return await self._request("GET", path, params=params)

    async def get_user_list(self, department_id: int, fetch_child: bool = True) -> List[Dict[str, Any]]:
        """获取部门用户列表"""
        path = "/cgi-bin/user/simplelist"
        params = {
            "department_id": department_id,
            "fetch_child": 1 if fetch_child else 0
        }
        data = await self._request("GET", path, params=params)
        return data.get("userlist", [])

    async def create_calendar_event(
        self,
        calendar_id: str,
        event: Dict[str, Any]
    ) -> Dict[str, Any]:
        """创建日历事件"""
        path = "/cgi-bin/calendar/add"
        payload = {
            "calendar": {
                "cal_id": calendar_id
            },
            "event": event
        }
        return await self._request("POST", path, data=payload)

    async def get_department_list(self, parent_id: int = 1) -> List[Dict[str, Any]]:
        """获取部门列表"""
        path = "/cgi-bin/department/list"
        params = {"id": parent_id}
        data = await self._request("GET", path, params=params)
        return data.get("department", [])

    @classmethod
    def from_config(cls, config: Dict[str, Any]) -> "WeComService":
        """从配置创建服务实例"""
        return cls(
            corp_id=config["corp_id"],
            agent_id=config["agent_id"],
            secret=config["secret"]
        )