"""
智能体相关 Pydantic 模型
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, Literal, List


class AgentTask(BaseModel):
    """智能体任务"""
    type: str = Field(..., description="任务类型")
    description: str = Field(..., description="任务描述")
    params: Dict[str, Any] = Field(default_factory=dict, description="任务参数")


class ExecutionPlan(BaseModel):
    """执行计划"""
    task: str = Field(..., description="原始任务")
    intent: str = Field(..., description="识别到的意图")
    subtasks: List[AgentTask] = Field(default_factory=list, description="子任务列表")
    execution_order: List[int] = Field(default_factory=list, description="执行顺序")


class ToolCall(BaseModel):
    """工具调用"""
    tool: str = Field(..., description="工具名称")
    action: str = Field(..., description="操作名称")
    params: Dict[str, Any] = Field(default_factory=dict, description="调用参数")


class ToolResult(BaseModel):
    """工具执行结果"""
    tool: str
    success: bool
    result: Optional[Any] = None
    error: Optional[str] = None


class AnalysisResult(BaseModel):
    """分析结果"""
    summary: str = Field(..., description="结果摘要")
    details: Dict[str, Any] = Field(default_factory=dict, description="详细信息")
    suggestions: List[str] = Field(default_factory=list, description="建议")


class AgentRunRequest(BaseModel):
    """智能体运行请求"""
    task: str = Field(..., description="任务描述")
    context: Optional[Dict[str, Any]] = Field(default=None, description="上下文数据")
    session_id: Optional[str] = Field(default=None, description="会话ID")


class AgentRunResponse(BaseModel):
    """智能体运行响应"""
    success: bool = True
    result: str = Field(..., description="执行结果")
    agent: Literal["planner", "tool", "analyzer", "memory", "coordinator"] = Field(..., description="执行的Agent类型")
    session_id: str = Field(..., description="会话ID")
    execution_time: float = Field(..., description="执行时间(秒)")
    details: Optional[Dict[str, Any]] = Field(default=None, description="详细信息")