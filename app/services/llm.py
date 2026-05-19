"""
大模型服务 - 统一调用大模型（用户不可见）
"""
import json
import httpx
from typing import Optional, List, Dict, Any
from app.config import settings


class LLMService:
    """大模型服务"""

    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        self.api_key = settings.LLM_API_KEY
        self.base_url = settings.LLM_BASE_URL
        self.model = settings.LLM_MODEL
        self.timeout = settings.LLM_TIMEOUT

    async def chat(
        self,
        messages: List[Dict[str, str]],
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048
    ) -> str:
        """
        发送对话请求到 LLM

        Args:
            messages: 消息列表，格式为 [{"role": "user", "content": "xxx"}, ...]
            system: 系统提示（可选）
            temperature: 温度参数
            max_tokens: 最大 token 数

        Returns:
            LLM 生成的回复文本
        """
        # 构建完整的消息列表
        full_messages = []
        if system:
            full_messages.append({"role": "system", "content": system})
        full_messages.extend(messages)

        # 调用不同的 LLM 提供者
        if self.provider == "openai":
            return await self._chat_openai(full_messages, temperature, max_tokens)
        elif self.provider == "zhipu":
            return await self._chat_zhipu(full_messages, temperature, max_tokens)
        elif self.provider == "doubao":
            return await self._chat_doubao(full_messages, temperature, max_tokens)
        elif self.provider == "minimax":
            return await self._chat_minimax(full_messages, temperature, max_tokens)
        else:
            raise ValueError(f"不支持的 LLM 提供者: {self.provider}")

    async def _chat_openai(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int
    ) -> str:
        """OpenAI API 调用"""
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()

            if "choices" in data and len(data["choices"]) > 0:
                return data["choices"][0]["message"]["content"]
            raise ValueError("LLM 响应格式错误")

    async def _chat_zhipu(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int
    ) -> str:
        """智谱 AI API 调用"""
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()

            if "choices" in data and len(data["choices"]) > 0:
                return data["choices"][0]["message"]["content"]
            raise ValueError("LLM 响应格式错误")

    async def _chat_doubao(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int
    ) -> str:
        """字节豆包 API 调用"""
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()

            if "choices" in data and len(data["choices"]) > 0:
                return data["choices"][0]["message"]["content"]
            raise ValueError("LLM 响应格式错误")

    async def _chat_minimax(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int
    ) -> str:
        """MiniMax API 调用"""
        url = f"{self.base_url}/text/chatcompletion_v2"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()

            if "choices" in data and len(data["choices"]) > 0:
                return data["choices"][0]["message"]["content"]
            raise ValueError("MiniMax LLM 响应格式错误")

    async def generate_structured(
        self,
        prompt: str,
        schema: Dict[str, Any],
        system: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        生成结构化输出

        Args:
            prompt: 用户提示
            schema: 期望的输出结构（JSON Schema）
            system: 系统提示

        Returns:
            解析后的结构化数据
        """
        # 构建提示，让 LLM 输出 JSON
        json_prompt = f"""{prompt}

请严格按照以下 JSON 格式输出，不要包含其他内容：
```json
{json.dumps(schema, ensure_ascii=False, indent=2)}
```"""

        result = await self.chat(
            messages=[{"role": "user", "content": json_prompt}],
            system=system or "你是一个专业的 JSON 生成助手，擅长根据用户需求生成结构化的 JSON 数据。"
        )

        # 提取 JSON
        return self._extract_json(result)

    def _extract_json(self, text: str) -> Dict[str, Any]:
        """从文本中提取 JSON"""
        import re
        # 尝试提取 ```json ... ``` 块
        match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
        if match:
            json_str = match.group(1)
        else:
            # 尝试直接解析整个文本
            json_str = text.strip()

        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            # 尝试找到 JSON 对象的开始和结束
            start = json_str.find("{")
            end = json_str.rfind("}")
            if start != -1 and end != -1:
                try:
                    return json.loads(json_str[start:end + 1])
                except json.JSONDecodeError:
                    pass
            raise ValueError(f"无法解析 JSON: {text[:200]}")


# 全局 LLM 服务实例
_llm_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    """获取 LLM 服务实例"""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service