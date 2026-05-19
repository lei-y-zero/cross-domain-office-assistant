"""
分析 Agent - 数据校验、逻辑推理、结果整理、文案润色
"""
import json
from typing import Dict, Any, Optional, List
from app.agents.base import BaseAgent, AgentType, AgentResponse


class AnalyzerAgent(BaseAgent):
    """分析 Agent - 数据校验、逻辑推理、结果整理"""

    @property
    def agent_type(self) -> AgentType:
        return AgentType.ANALYZER

    @property
    def system_prompt(self) -> str:
        return """你是一个专业的数据分析助手。你的职责是：

1. 数据校验：验证输入数据的格式、完整性、有效性
2. 逻辑推理：根据已有数据进行推理，提取关键信息
3. 结果整理：将杂乱的数据整理成结构化的清晰结果
4. 文案润色：优化文本表达，使其更专业、更易读

分析类型：
- validate: 数据校验
- summarize: 内容摘要
- extract: 信息提取
- polish: 文案润色
- reasoning: 逻辑推理

请始终保持专业、简洁的风格。"""

    async def execute(self, task: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> AgentResponse:
        """
        执行分析任务

        Args:
            task: 任务定义，格式为 {"type": "xxx", "content": "xxx"}
            context: 执行上下文

        Returns:
            分析结果
        """
        if context is None:
            context = {}

        try:
            task_type = task.get("type", "")
            content = task.get("content", "")
            additional_data = task.get("data", {})

            if task_type == "summarize" or task_type == "summary":
                result = await self._summarize(content, additional_data)
            elif task_type == "validate":
                result = await self._validate(content, additional_data)
            elif task_type == "extract":
                result = await self._extract(content, additional_data)
            elif task_type == "polish":
                result = await self._polish(content, additional_data)
            elif task_type == "reasoning":
                result = await self._reasoning(content, additional_data)
            else:
                result = await self._summarize(content, additional_data)

            return AgentResponse(
                success=True,
                result=result,
                agent_type=self.agent_type,
                message="分析完成"
            )

        except Exception as e:
            return AgentResponse(
                success=False,
                result=None,
                agent_type=self.agent_type,
                message=f"分析失败: {str(e)}"
            )

    async def _summarize(self, content: str, additional_data: Dict[str, Any]) -> Dict[str, Any]:
        """内容摘要"""
        prompt = f"""请对以下内容进行简洁的摘要：

{content}

要求：
1. 保留关键信息
2. 长度控制在 100 字以内
3. 语言简洁明了"""

        summary = await self.think(prompt)

        return {
            "summary": summary.strip(),
            "original_length": len(content),
            "summary_length": len(summary)
        }

    async def _validate(self, content: str, additional_data: Dict[str, Any]) -> Dict[str, Any]:
        """数据校验"""
        data_type = additional_data.get("data_type", "general")

        if data_type == "email":
            import re
            pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            is_valid = bool(re.match(pattern, content))
            return {
                "valid": is_valid,
                "type": "email",
                "value": content
            }

        elif data_type == "phone":
            import re
            pattern = r'^1[3-9]\d{9}$'
            is_valid = bool(re.match(pattern, content))
            return {
                "valid": is_valid,
                "type": "phone",
                "value": content
            }

        else:
            return {
                "valid": bool(content),
                "type": data_type,
                "value": content
            }

    async def _extract(self, content: str, additional_data: Dict[str, Any]) -> Dict[str, Any]:
        """信息提取"""
        extract_type = additional_data.get("extract_type", "keywords")

        if extract_type == "keywords":
            prompt = f"""从以下文本中提取关键词（最多 5 个）：

{content}

请以 JSON 格式返回：
{{"keywords": ["关键词1", "关键词2", ...]}}"""

            result = await self.think(prompt)
            try:
                # 尝试解析 JSON
                if "{" in result and "}" in result:
                    start = result.find("{")
                    end = result.rfind("}") + 1
                    return json.loads(result[start:end])
            except:
                pass

            return {"keywords": [s.strip() for s in result.split(",") if s.strip()][:5]}

        elif extract_type == "entities":
            prompt = f"""从以下文本中提取实体（人名、地名、组织等）：

{content}

请以 JSON 格式返回：
{{"entities": {{"persons": [], "locations": [], "organizations": []}}}}"""

            result = await self.think(prompt)
            try:
                if "{" in result and "}" in result:
                    start = result.find("{")
                    end = result.rfind("}") + 1
                    return json.loads(result[start:end])
            except:
                pass

            return {"entities": {"persons": [], "locations": [], "organizations": []}}

        else:
            return {"extracted": content}

    async def _polish(self, content: str, additional_data: Dict[str, Any]) -> Dict[str, Any]:
        """文案润色"""
        style = additional_data.get("style", "professional")

        style_guide = {
            "professional": "专业、正式、商务风格",
            "casual": "轻松、口语化、友好",
            "simple": "简单明了、直截了当"
        }

        prompt = f"""请将以下文案润色为"{style_guide.get(style, style)}"的风格：

{content}

要求：
1. 保持原意
2. 表达更流畅自然
3. 适合目标场景"""

        polished = await self.think(prompt)

        return {
            "original": content,
            "polished": polished.strip(),
            "style": style
        }

    async def _reasoning(self, content: str, additional_data: Dict[str, Any]) -> Dict[str, Any]:
        """逻辑推理"""
        prompt = f"""请对以下内容进行逻辑分析和推理：

{content}

请：
1. 分析其中的逻辑关系
2. 指出可能的结论
3. 如有疑点请指出"""

        reasoning_result = await self.think(prompt)

        return {
            "original": content,
            "reasoning": reasoning_result.strip()
        }