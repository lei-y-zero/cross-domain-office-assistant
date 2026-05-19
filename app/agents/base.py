"""
智能体基类
"""
from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Dict, Optional, List
from pydantic import BaseModel, Field
from app.services.llm import get_llm_service, LLMService


class AgentType(str, Enum):
    """智能体类型枚举"""
    PLANNER = "planner"
    TOOL = "tool"
    ANALYZER = "analyzer"
    MEMORY = "memory"
    COORDINATOR = "coordinator"


class AgentResponse(BaseModel):
    """智能体响应模型"""
    success: bool = True
    result: Any = Field(..., description="执行结果")
    agent_type: AgentType = Field(..., description="智能体类型")
    message: str = Field(default="", description="消息/说明")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="附加数据")


class BaseAgent(ABC):
    """智能体抽象基类"""

    def __init__(self):
        self.llm: LLMService = get_llm_service()

    @abstractmethod
    async def execute(self, input_data: Any, context: Optional[Dict[str, Any]] = None) -> AgentResponse:
        """
        执行智能体任务

        Args:
            input_data: 输入数据
            context: 执行上下文（包含用户信息、会话信息等）

        Returns:
            AgentResponse: 智能体响应
        """
        pass

    @property
    @abstractmethod
    def agent_type(self) -> AgentType:
        """返回智能体类型"""
        pass

    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """返回系统提示词"""
        pass

    async def think(self, prompt: str, system: Optional[str] = None) -> str:
        """
        调用 LLM 进行推理

        Args:
            prompt: 用户提示
            system: 系统提示（可选，默认为智能体自己的系统提示）

        Returns:
            LLM 生成的回复
        """
        return await self.llm.chat(
            messages=[{"role": "user", "content": prompt}],
            system=system or self.system_prompt
        )

    async def think_structured(
        self,
        prompt: str,
        schema: Dict[str, Any],
        system: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        调用 LLM 生成结构化输出

        Args:
            prompt: 用户提示
            schema: 期望的 JSON Schema
            system: 系统提示

        Returns:
            结构化的响应数据
        """
        return await self.llm.generate_structured(
            prompt=prompt,
            schema=schema,
            system=system or self.system_prompt
        )


class CoordinatorAgent:
    """协调器 Agent - 负责调度其他 Agent"""

    def __init__(self):
        self.planner = PlannerAgent()
        self.tool = ToolAgent()
        self.analyzer = AnalyzerAgent()
        self.memory = MemoryAgent()
        self.llm = get_llm_service()

    @property
    def agent_type(self) -> AgentType:
        return AgentType.COORDINATOR

    async def execute(self, task: str, context: Optional[Dict[str, Any]] = None) -> AgentResponse:
        """
        协调执行任务

        Args:
            task: 用户输入的任务
            context: 执行上下文

        Returns:
            AgentResponse
        """
        if context is None:
            context = {}

        try:
            # 1. 记忆 Agent - 获取上下文
            memory_response = await self.memory.execute(
                {"action": "get_context", "task": task},
                context=context
            )
            if memory_response.success and memory_response.result:
                # 合并历史上下文
                history = memory_response.result.get("history", [])
                if history:
                    context["history"] = history

            # 2. 规划 Agent - 任务拆解
            plan_response = await self.planner.execute(task, context=context)
            if not plan_response.success:
                return plan_response

            plan = plan_response.result
            context["plan"] = plan

            # 3. 执行子任务
            final_result = ""
            execution_details = {"steps": []}

            for i, subtask in enumerate(plan.get("subtasks", [])):
                step_detail = {"step": i + 1, "task": subtask}

                # 根据任务类型调用不同的 Agent
                task_type = subtask.get("type", "general")

                if task_type == "tool":
                    # 工具 Agent
                    tool_response = await self.tool.execute(subtask, context=context)
                    step_detail["result"] = tool_response.result
                    step_detail["success"] = tool_response.success
                    if tool_response.success:
                        final_result += f"\n{tool_response.result}"
                    else:
                        final_result += f"\n[执行失败] {tool_response.message}"

                elif task_type == "analyze":
                    # 分析 Agent
                    analyzer_response = await self.analyzer.execute(subtask, context=context)
                    step_detail["result"] = analyzer_response.result
                    step_detail["success"] = analyzer_response.success
                    if analyzer_response.success:
                        final_result += f"\n{analyzer_response.result}"
                    else:
                        final_result += f"\n[分析失败] {analyzer_response.message}"

                else:
                    # 通用任务 - 直接用 LLM 处理
                    result = await self.think(subtask.get("description", subtask.get("type")))
                    step_detail["result"] = result
                    step_detail["success"] = True
                    final_result += f"\n{result}"

                execution_details["steps"].append(step_detail)

            # 4. 分析 Agent - 结果整理
            if final_result:
                analysis = await self.analyzer.execute(
                    {"type": "summarize", "content": final_result},
                    context=context
                )
                if analysis.success:
                    final_result = analysis.result.get("summary", final_result)

            # 5. 记忆 Agent - 保存上下文
            await self.memory.execute(
                {
                    "action": "save_context",
                    "task": task,
                    "response": final_result
                },
                context=context
            )

            return AgentResponse(
                success=True,
                result=final_result.strip(),
                agent_type=self.agent_type,
                message="任务执行成功",
                metadata=execution_details
            )

        except Exception as e:
            return AgentResponse(
                success=False,
                result=None,
                agent_type=self.agent_type,
                message=f"执行出错: {str(e)}"
            )

    async def think(self, prompt: str) -> str:
        """通用推理"""
        return await self.llm.chat(
            messages=[{"role": "user", "content": prompt}],
            system="你是一个专业的办公助手，请简洁准确地回答用户问题。"
        )