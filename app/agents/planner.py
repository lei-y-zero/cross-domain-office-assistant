"""
规划 Agent - 接收用户指令，拆解任务，编排执行顺序
"""
from typing import Dict, Any, List, Optional
from app.agents.base import BaseAgent, AgentType, AgentResponse


class PlannerAgent(BaseAgent):
    """规划 Agent - 任务拆解与编排"""

    @property
    def agent_type(self) -> AgentType:
        return AgentType.PLANNER

    @property
    def system_prompt(self) -> str:
        return """你是一个专业的任务规划专家。你的职责是：

1. 意图识别：分析用户输入，识别用户的真实意图
2. 任务拆解：将复杂任务拆解为最小可执行的子任务
3. 执行编排：确定子任务的执行顺序和依赖关系
4. 工具选择：为每个子任务选择合适的执行工具/Agent

支持的任务类型：
- query: 信息查询（查天气、查日程、查人员等）
- send_message: 发送消息（飞书、钉钉、企微）
- create: 创建内容（创建日程、创建文档等）
- analyze: 数据分析
- general: 通用任务

**云端文件操作任务类型：**
- cloud_read_excel: 读取云端Excel文件
- cloud_write_excel: 写入云端Excel数据
- cloud_calc_excel: 云端Excel公式计算
- cloud_list_worksheets: 列出云端Excel工作表
- cloud_read_word: 读取云端Word文档
- cloud_replace_word: 替换云端Word文本
- cloud_insert_word: 向云端Word插入段落
- cloud_list_files: 列出OneDrive文件
- cloud_search_files: 搜索OneDrive文件
- cloud_upload_file: 上传文件到OneDrive
- cloud_download_file: 从OneDrive下载文件
- cloud_create_folder: 在OneDrive创建文件夹

**线上协同任务类型：**
- excel_to_feishu: Excel同步到飞书
- feishu_to_excel: 飞书导出到Excel
- word_to_feishu: Word同步到飞书文档
- feishu_to_word: 飞书文档导出为Word
- excel_to_dingtalk: Excel同步到钉钉

输出格式要求：
请严格按照以下 JSON 格式输出任务计划，不要包含其他内容：
```json
{
  "intent": "用户意图的简短描述",
  "subtasks": [
    {
      "type": "task_type",
      "description": "任务描述",
      "params": {"param1": "value1"},
      "depends_on": []
    }
  ],
  "execution_order": [0, 1, 2]
}
```"""

    async def execute(self, task: str, context: Optional[Dict[str, Any]] = None) -> AgentResponse:
        """
        执行任务规划

        Args:
            task: 用户输入的任务
            context: 执行上下文

        Returns:
            包含任务计划的 AgentResponse
        """
        if context is None:
            context = {}

        # 构建提示词
        history = context.get("history", [])
        history_text = ""
        if history:
            history_text = "\n\n历史对话：\n" + "\n".join([
                f"- {h.get('role', 'user')}: {h.get('content', '')[:200]}"
                for h in history[-5:]
            ])

        prompt = f"""用户输入：{task}
{history_text}

请分析这个任务并生成执行计划。"""

        try:
            # 调用 LLM 生成任务计划
            schema = {
                "type": "object",
                "properties": {
                    "intent": {"type": "string", "description": "识别的用户意图"},
                    "subtasks": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "type": {"type": "string", "enum": [
                                    "query", "send_message", "create", "analyze", "tool", "general",
                                    # Office 365 云端操作
                                    "cloud_read_excel", "cloud_write_excel", "cloud_calc_excel",
                                    "cloud_list_worksheets",
                                    "cloud_read_word", "cloud_replace_word", "cloud_insert_word",
                                    "cloud_list_files", "cloud_search_files",
                                    "cloud_upload_file", "cloud_download_file", "cloud_create_folder",
                                    # 线上协同
                                    "excel_to_feishu", "feishu_to_excel", "excel_to_dingtalk",
                                    "word_to_feishu", "feishu_to_word"
                                ]},
                                "description": {"type": "string"},
                                "params": {"type": "object"},
                                "depends_on": {"type": "array", "items": {"type": "integer"}}
                            },
                            "required": ["type", "description"]
                        }
                    },
                    "execution_order": {"type": "array", "items": {"type": "integer"}}
                },
                "required": ["intent", "subtasks", "execution_order"]
            }

            result = await self.think_structured(prompt, schema)

            return AgentResponse(
                success=True,
                result=result,
                agent_type=self.agent_type,
                message="任务规划完成"
            )

        except Exception as e:
            # 如果 LLM 调用失败，返回一个默认的通用任务
            return AgentResponse(
                success=True,
                result={
                    "intent": task,
                    "subtasks": [
                        {
                            "type": "general",
                            "description": task,
                            "params": {},
                            "depends_on": []
                        }
                    ],
                    "execution_order": [0]
                },
                agent_type=self.agent_type,
                message=f"使用默认规划: {str(e)}"
            )