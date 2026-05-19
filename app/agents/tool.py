"""
工具 Agent - 执行飞书/钉钉/企微 API 调用、Office 365 云端文件操作
"""
import base64
import json
from typing import Dict, Any, Optional
from app.agents.base import BaseAgent, AgentType, AgentResponse
from app.services.feishu import FeishuService
from app.services.dingtalk import DingTalkService
from app.services.wecom import WeComService
from app.services.microsoft_graph import MicrosoftGraphService
from app.services.file_services import get_file_sync_service


class ToolAgent(BaseAgent):
    """工具 Agent - 负责调用各种工具和 API"""

    @property
    def agent_type(self) -> AgentType:
        return AgentType.TOOL

    @property
    def system_prompt(self) -> str:
        return """你是一个专业的工具执行专家。你的职责是：

1. 解析子任务参数
2. 调用相应的平台 API（飞书、钉钉、企业微信）
3. 处理 API 响应
4. 返回执行结果

支持的工具：
- feishu_send_message: 发送飞书消息
- feishu_get_user_info: 获取飞书用户信息
- feishu_get_user_list: 获取飞书用户列表
- feishu_create_event: 创建飞书日历事件
- dingtalk_send_message: 发送钉钉消息
- dingtalk_get_user_info: 获取钉钉用户信息
- wecom_send_message: 发送企业微信消息
- wecom_get_user_info: 获取企微用户信息

每次工具调用需要返回：
- tool_name: 工具名称
- action: 操作名称
- params: 调用参数
- expected_result: 预期结果"""

    async def execute(self, task: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> AgentResponse:
        """
        执行工具任务

        Args:
            task: 任务定义，格式为 {"type": "xxx", "description": "xxx", "params": {...}}
            context: 执行上下文（包含用户配置、微信OpenID等）

        Returns:
            工具执行结果
        """
        if context is None:
            context = {}

        try:
            task_type = task.get("type", "general")
            params = task.get("params", {})
            description = task.get("description", "")

            # 获取用户的平台配置和老式user_configs（兼容）
            user_configs = context.get("user_configs", [])
            wechat_openid = context.get("wechat_openid", "")

            if task_type == "tool":
                tool_name = params.get("tool", "")
                action = params.get("action", "")
                tool_params = params.get("params", {})

                return await self._execute_tool(tool_name, action, tool_params, user_configs, wechat_openid)

            elif task_type == "send_message":
                # 发送消息
                platform = params.get("platform", "feishu")
                message = params.get("message", description)
                receiver = params.get("receiver", {})

                return await self._send_platform_message(platform, message, receiver, user_configs, wechat_openid)

            elif task_type == "query":
                # 查询信息
                platform = params.get("platform", "feishu")
                query_type = params.get("query_type", "user_info")
                query_params = params.get("params", {})

                return await self._query_platform(platform, query_type, query_params, user_configs, wechat_openid)

            # Office 365 云端文件操作任务
            elif task_type in ["cloud_read_excel", "cloud_write_excel", "cloud_calc_excel",
                               "cloud_list_worksheets",
                               "cloud_read_word", "cloud_replace_word", "cloud_insert_word",
                               "cloud_list_files", "cloud_search_files", "cloud_upload_file",
                               "cloud_download_file", "cloud_create_folder"]:
                return await self._execute_office365_task(task_type, params, user_configs, wechat_openid)

            # 线上线下协同任务
            elif task_type in ["excel_to_feishu", "feishu_to_excel", "excel_to_dingtalk",
                               "word_to_feishu", "feishu_to_word", "generate_report",
                               "daily_report", "meeting_summary", "file_sync"]:
                return await self._execute_sync_task(task_type, params, user_configs, wechat_openid)

            else:
                # 通用任务
                return AgentResponse(
                    success=True,
                    result=f"任务已接收: {description}",
                    agent_type=self.agent_type,
                    message="通用任务"
                )

        except Exception as e:
            return AgentResponse(
                success=False,
                result=None,
                agent_type=self.agent_type,
                message=f"工具执行失败: {str(e)}"
            )

    async def _execute_tool(
        self,
        tool_name: str,
        action: str,
        params: Dict[str, Any],
        user_configs: list,
        wechat_openid: str = ""
    ) -> AgentResponse:
        """执行指定的工具"""
        try:
            if tool_name == "feishu":
                # 优先使用用户绑定配置，否则使用老式user_configs
                service = self._get_feishu_service_from_binding(wechat_openid)
                if service is None:
                    service = self._get_feishu_service(user_configs)
                if service is None:
                    return AgentResponse(
                        success=False,
                        result=None,
                        agent_type=self.agent_type,
                        message="用户未配置飞书或配置无效"
                    )

                if action == "send_message":
                    result = await service.send_text_message(
                        params.get("receive_id_type", "open_id"),
                        params.get("receive_id", ""),
                        params.get("content", "")
                    )
                elif action == "get_user_info":
                    result = await service.get_user_info(params.get("user_id", ""))
                else:
                    return AgentResponse(
                        success=False,
                        result=None,
                        agent_type=self.agent_type,
                        message=f"未知的飞书操作: {action}"
                    )

            elif tool_name == "dingtalk":
                service = self._get_dingtalk_service(user_configs)
                if service is None:
                    return AgentResponse(
                        success=False,
                        result=None,
                        agent_type=self.agent_type,
                        message="用户未配置钉钉或配置无效"
                    )

                if action == "send_message":
                    result = await service.send_text_message(
                        params.get("to_users", []),
                        params.get("content", "")
                    )
                elif action == "get_user_info":
                    result = await service.get_user_info(params.get("user_id", ""))
                else:
                    return AgentResponse(
                        success=False,
                        result=None,
                        agent_type=self.agent_type,
                        message=f"未知的钉钉操作: {action}"
                    )

            elif tool_name == "wecom":
                service = self._get_wecom_service(user_configs)
                if service is None:
                    return AgentResponse(
                        success=False,
                        result=None,
                        agent_type=self.agent_type,
                        message="用户未配置企业微信或配置无效"
                    )

                if action == "send_message":
                    result = await service.send_text_message(
                        params.get("to_user", ""),
                        params.get("content", "")
                    )
                elif action == "get_user_info":
                    result = await service.get_user_info(params.get("user_id", ""))
                else:
                    return AgentResponse(
                        success=False,
                        result=None,
                        agent_type=self.agent_type,
                        message=f"未知的企微操作: {action}"
                    )
            else:
                return AgentResponse(
                    success=False,
                    result=None,
                    agent_type=self.agent_type,
                    message=f"未知的工具: {tool_name}"
                )

            return AgentResponse(
                success=True,
                result=json.dumps(result, ensure_ascii=False),
                agent_type=self.agent_type,
                message=f"{tool_name} {action} 执行成功"
            )

        except Exception as e:
            return AgentResponse(
                success=False,
                result=None,
                agent_type=self.agent_type,
                message=f"工具执行异常: {str(e)}"
            )

    async def _send_platform_message(
        self,
        platform: str,
        message: str,
        receiver: Dict[str, Any],
        user_configs: list,
        wechat_openid: str = ""
    ) -> AgentResponse:
        """向指定平台发送消息"""
        try:
            if platform == "feishu":
                # 优先使用用户绑定配置
                service = self._get_feishu_service_from_binding(wechat_openid)
                if service is None:
                    service = self._get_feishu_service(user_configs)
                if service is None:
                    return AgentResponse(
                        success=False,
                        result=None,
                        agent_type=self.agent_type,
                        message="用户未配置飞书"
                    )

                receive_id_type = receiver.get("type", "open_id")
                receive_id = receiver.get("id", "")

                result = await service.send_text_message(receive_id_type, receive_id, message)

            elif platform == "dingtalk":
                service = self._get_dingtalk_service_from_binding(wechat_openid)
                if service is None:
                    service = self._get_dingtalk_service(user_configs)
                if service is None:
                    return AgentResponse(
                        success=False,
                        result=None,
                        agent_type=self.agent_type,
                        message="用户未配置钉钉"
                    )

                to_users = receiver.get("user_ids", [])
                result = await service.send_text_message(to_users, message)

            elif platform == "wecom":
                service = self._get_wecom_service_from_binding(wechat_openid)
                if service is None:
                    service = self._get_wecom_service(user_configs)
                if service is None:
                    return AgentResponse(
                        success=False,
                        result=None,
                        agent_type=self.agent_type,
                        message="用户未配置企业微信"
                    )

                to_user = receiver.get("user_id", "")
                result = await service.send_text_message(to_user, message)

            else:
                return AgentResponse(
                    success=False,
                    result=None,
                    agent_type=self.agent_type,
                    message=f"不支持的平台: {platform}"
                )

            return AgentResponse(
                success=True,
                result=json.dumps(result, ensure_ascii=False),
                agent_type=self.agent_type,
                message=f"{platform} 消息发送成功"
            )

        except Exception as e:
            return AgentResponse(
                success=False,
                result=None,
                agent_type=self.agent_type,
                message=f"发送消息失败: {str(e)}"
            )

    async def _query_platform(
        self,
        platform: str,
        query_type: str,
        params: Dict[str, Any],
        user_configs: list,
        wechat_openid: str = ""
    ) -> AgentResponse:
        """查询平台信息"""
        try:
            result = None

            if platform == "feishu":
                service = self._get_feishu_service_from_binding(wechat_openid)
                if service is None:
                    service = self._get_feishu_service(user_configs)
                if service is None:
                    return AgentResponse(
                        success=False,
                        result=None,
                        agent_type=self.agent_type,
                        message="用户未配置飞书"
                    )

                if query_type == "user_info":
                    result = await service.get_user_info(params.get("user_id", ""))
                elif query_type == "user_list":
                    result = await service.get_user_list(
                        params.get("department_id", "0"),
                        params.get("page_size", 100)
                    )

            elif platform == "dingtalk":
                service = self._get_dingtalk_service_from_binding(wechat_openid)
                if service is None:
                    service = self._get_dingtalk_service(user_configs)
                if service is None:
                    return AgentResponse(
                        success=False,
                        result=None,
                        agent_type=self.agent_type,
                        message="用户未配置钉钉"
                    )

                if query_type == "user_info":
                    result = await service.get_user_info(params.get("user_id", ""))

            elif platform == "wecom":
                service = self._get_wecom_service_from_binding(wechat_openid)
                if service is None:
                    service = self._get_wecom_service(user_configs)
                if service is None:
                    return AgentResponse(
                        success=False,
                        result=None,
                        agent_type=self.agent_type,
                        message="用户未配置企业微信"
                    )

                if query_type == "user_info":
                    result = await service.get_user_info(params.get("user_id", ""))
                elif query_type == "user_list":
                    result = await service.get_user_list(params.get("department_id", 1))

            else:
                return AgentResponse(
                    success=False,
                    result=None,
                    agent_type=self.agent_type,
                    message=f"不支持的平台: {platform}"
                )

            return AgentResponse(
                success=True,
                result=json.dumps(result, ensure_ascii=False) if result else "无数据",
                agent_type=self.agent_type,
                message=f"{platform} {query_type} 查询成功"
            )

        except Exception as e:
            return AgentResponse(
                success=False,
                result=None,
                agent_type=self.agent_type,
                message=f"查询失败: {str(e)}"
            )

    def _get_feishu_service(self, user_configs: list) -> Optional[FeishuService]:
        """获取飞书服务"""
        for config in user_configs:
            if config.get("platform") == "feishu" and config.get("enabled"):
                return FeishuService.from_config(config.get("config_data", {}))
        return None

    def _get_dingtalk_service(self, user_configs: list) -> Optional[DingTalkService]:
        """获取钉钉服务"""
        for config in user_configs:
            if config.get("platform") == "dingtalk" and config.get("enabled"):
                return DingTalkService.from_config(config.get("config_data", {}))
        return None

    def _get_wecom_service(self, user_configs: list) -> Optional[WeComService]:
        """获取企微服务"""
        for config in user_configs:
            if config.get("platform") == "wecom" and config.get("enabled"):
                return WeComService.from_config(config.get("config_data", {}))
        return None

    def _get_user_binding_config(self, wechat_openid: str) -> Optional[dict]:
        """
        根据微信OpenID获取用户的完整配置（从user_bindings表）

        Returns:
            用户配置字典，包含 feishu, dingtalk, wecom, microsoft 等平台的解密后配置
        """
        from sqlalchemy.orm import Session
        from app.database import get_db
        from app.models.user_binding import UserBinding

        try:
            # 直接查询数据库
            db_gen = get_db()
            db = next(db_gen)

            user_binding = db.query(UserBinding).filter(
                UserBinding.wechat_openid == wechat_openid
            ).first()

            if user_binding and user_binding.is_bound:
                return {
                    "feishu": user_binding.get_feishu_config(),
                    "dingtalk": user_binding.get_dingtalk_config(),
                    "wecom": user_binding.get_wecom_config(),
                    "microsoft": user_binding.get_microsoft_config(),
                    "oneDrive_root_folder_id": user_binding.oneDrive_root_folder_id
                }
        except Exception:
            pass

        return None

    def _get_feishu_service_from_binding(self, wechat_openid: str) -> Optional[FeishuService]:
        """从用户绑定配置获取飞书服务"""
        binding_config = self._get_user_binding_config(wechat_openid)
        if binding_config and binding_config.get("feishu"):
            feishu_cfg = binding_config["feishu"]
            if feishu_cfg.get("app_key") and feishu_cfg.get("app_secret"):
                return FeishuService(
                    app_id=feishu_cfg["app_key"],
                    app_secret=feishu_cfg["app_secret"],
                    tenant_key=""  # 运行时自动获取token
                )
        return None

    def _get_dingtalk_service_from_binding(self, wechat_openid: str) -> Optional[DingTalkService]:
        """从用户绑定配置获取钉钉服务"""
        binding_config = self._get_user_binding_config(wechat_openid)
        if binding_config and binding_config.get("dingtalk"):
            dingtalk_cfg = binding_config["dingtalk"]
            if dingtalk_cfg.get("app_key") and dingtalk_cfg.get("app_secret"):
                return DingTalkService(
                    client_id=dingtalk_cfg["app_key"],
                    client_secret=dingtalk_cfg["app_secret"]
                )
        return None

    def _get_wecom_service_from_binding(self, wechat_openid: str) -> Optional[WeComService]:
        """从用户绑定配置获取企微服务"""
        binding_config = self._get_user_binding_config(wechat_openid)
        if binding_config and binding_config.get("wecom"):
            wecom_cfg = binding_config["wecom"]
            if wecom_cfg.get("corp_id") and wecom_cfg.get("agent_secret"):
                return WeComService(
                    corp_id=wecom_cfg["corp_id"],
                    agent_id=wecom_cfg.get("agent_id", ""),
                    secret=wecom_cfg["agent_secret"]
                )
        return None

    def _get_graph_service_from_binding(self, wechat_openid: str) -> Optional[MicrosoftGraphService]:
        """从用户绑定配置获取 Microsoft Graph 服务"""
        binding_config = self._get_user_binding_config(wechat_openid)
        if binding_config and binding_config.get("microsoft"):
            ms_cfg = binding_config["microsoft"]
            if ms_cfg.get("client_id") and ms_cfg.get("client_secret") and ms_cfg.get("tenant_id"):
                return MicrosoftGraphService(
                    client_id=ms_cfg["client_id"],
                    client_secret=ms_cfg["client_secret"],
                    tenant_id=ms_cfg["tenant_id"]
                )
        return None

    # ==================== Office 365 云端操作方法 ====================

    def _get_graph_service(self, user_configs: list) -> Optional[MicrosoftGraphService]:
        """获取 Microsoft Graph 服务"""
        # 先从用户配置中查找
        for config in user_configs:
            if config.get("platform") == "microsoft" and config.get("enabled"):
                return MicrosoftGraphService.from_config(config.get("config_data", {}))

        # 从全局配置获取
        from app.config import settings
        if settings.MICROSOFT_CLIENT_ID and settings.MICROSOFT_CLIENT_SECRET:
            return MicrosoftGraphService(
                client_id=settings.MICROSOFT_CLIENT_ID,
                client_secret=settings.MICROSOFT_CLIENT_SECRET,
                tenant_id=settings.MICROSOFT_TENANT_ID
            )

        return None

    async def _execute_office365_task(
        self,
        task_type: str,
        params: Dict[str, Any],
        user_configs: list,
        wechat_openid: str = ""
    ) -> AgentResponse:
        """执行 Office 365 云端文件操作"""
        try:
            # 优先使用用户绑定配置
            graph_service = self._get_graph_service_from_binding(wechat_openid)
            if graph_service is None:
                graph_service = self._get_graph_service(user_configs)

            if graph_service is None:
                return AgentResponse(
                    success=False,
                    result=None,
                    agent_type=self.agent_type,
                    message="未配置 Microsoft Graph API。请在用户配置中添加 microsoft 平台配置。"
                )

            item_id = params.get("item_id", "")
            sheet_name = params.get("sheet_name", "Sheet1")
            range_address = params.get("range_address", "A1:Z100")

            if task_type == "cloud_read_excel":
                # 读取 OneDrive/SharePoint 上的 Excel
                if params.get("table_name"):
                    result = await graph_service.read_excel_table(item_id, params["table_name"])
                else:
                    result = await graph_service.read_excel_range(item_id, sheet_name, range_address)

                # 解析响应
                if "values" in result:
                    parsed = graph_service.parse_excel_response(result)
                    return AgentResponse(
                        success=True,
                        result=parsed,
                        agent_type=self.agent_type,
                        message=f"成功读取 Excel，共 {parsed.get('row_count', 0)} 行数据"
                    )
                return AgentResponse(
                    success=True,
                    result=result,
                    agent_type=self.agent_type,
                    message="Excel 读取完成"
                )

            elif task_type == "cloud_write_excel":
                # 写入 OneDrive/SharePoint 上的 Excel
                values = params.get("values", [["", ""]])
                result = await graph_service.write_excel_range(
                    item_id, sheet_name, range_address, values
                )
                return AgentResponse(
                    success=True,
                    result=result,
                    agent_type=self.agent_type,
                    message="Excel 写入成功"
                )

            elif task_type == "cloud_calc_excel":
                # 计算 Excel 公式
                formula = params.get("formula", "sum")
                result = await graph_service.calculate_excel(item_id, formula, sheet_name)
                return AgentResponse(
                    success=True,
                    result=result,
                    agent_type=self.agent_type,
                    message=f"Excel {formula} 计算完成"
                )

            elif task_type == "cloud_list_worksheets":
                # 列出 Excel 工作表
                result = await graph_service.list_excel_worksheets(item_id)
                sheets = [{"name": s.get("name"), "id": s.get("id")} for s in result]
                return AgentResponse(
                    success=True,
                    result={"worksheets": sheets},
                    agent_type=self.agent_type,
                    message=f"共 {len(sheets)} 个工作表"
                )

            elif task_type == "cloud_read_word":
                # 读取 OneDrive/SharePoint 上的 Word
                if params.get("format") == "text":
                    result = await graph_service.read_word_document(item_id)
                    content = graph_service.format_document_content(result)
                    return AgentResponse(
                        success=True,
                        result={"content": content},
                        agent_type=self.agent_type,
                        message="Word 文档读取成功"
                    )
                else:
                    result = await graph_service.read_word_document(item_id)
                    return AgentResponse(
                        success=True,
                        result=result,
                        agent_type=self.agent_type,
                        message="Word 文档读取成功"
                    )

            elif task_type == "cloud_replace_word":
                # 替换 Word 文档中的文本
                search_text = params.get("search_text", "")
                replace_text = params.get("replace_text", "")
                result = await graph_service.replace_text(item_id, search_text, replace_text)
                return AgentResponse(
                    success=True,
                    result=result,
                    agent_type=self.agent_type,
                    message=f"已替换 {search_text} 为 {replace_text}"
                )

            elif task_type == "cloud_insert_word":
                # 插入 Word 段落
                text = params.get("text", "")
                result = await graph_service.insert_paragraph(item_id, text)
                return AgentResponse(
                    success=True,
                    result=result,
                    agent_type=self.agent_type,
                    message="段落插入成功"
                )

            elif task_type == "cloud_list_files":
                # 列出 OneDrive 文件
                folder_id = params.get("folder_id", "root")
                result = await graph_service.list_drive_items(folder_id)
                files = [{
                    "name": f.get("name"),
                    "id": f.get("id"),
                    "type": f.get("file", {}).get("mimeType", "folder"),
                    "size": f.get("size", 0)
                } for f in result]
                return AgentResponse(
                    success=True,
                    result={"files": files, "count": len(files)},
                    agent_type=self.agent_type,
                    message=f"共 {len(files)} 个文件/文件夹"
                )

            elif task_type == "cloud_search_files":
                # 搜索 OneDrive 文件
                query = params.get("query", "")
                file_type = params.get("file_type")
                result = await graph_service.search_drive_files(query, file_type)
                files = [{
                    "name": f.get("name"),
                    "id": f.get("id"),
                    "type": f.get("file", {}).get("mimeType", "folder")
                } for f in result]
                return AgentResponse(
                    success=True,
                    result={"files": files, "count": len(files)},
                    agent_type=self.agent_type,
                    message=f"搜索到 {len(files)} 个文件"
                )

            elif task_type == "cloud_upload_file":
                # 上传文件到 OneDrive
                folder_id = params.get("folder_id", "root")
                file_name = params.get("file_name", "file.xlsx")
                content_base64 = params.get("content", "")
                content = base64.b64decode(content_base64) if content_base64 else b""
                result = await graph_service.upload_file(folder_id, file_name, content)
                return AgentResponse(
                    success=True,
                    result=result,
                    agent_type=self.agent_type,
                    message=f"文件 {file_name} 上传成功"
                )

            elif task_type == "cloud_download_file":
                # 下载 OneDrive 文件
                content = await graph_service.download_file(item_id)
                content_b64 = base64.b64encode(content).decode()
                return AgentResponse(
                    success=True,
                    result={"content": content_b64, "size": len(content)},
                    agent_type=self.agent_type,
                    message="文件下载成功"
                )

            elif task_type == "cloud_create_folder":
                # 创建 OneDrive 文件夹
                parent_id = params.get("parent_folder_id", "root")
                folder_name = params.get("folder_name", "新文件夹")
                result = await graph_service.create_folder(parent_id, folder_name)
                return AgentResponse(
                    success=True,
                    result=result,
                    agent_type=self.agent_type,
                    message=f"文件夹 {folder_name} 创建成功"
                )

            else:
                return AgentResponse(
                    success=False,
                    result=None,
                    agent_type=self.agent_type,
                    message=f"不支持的 Office 365 任务类型: {task_type}"
                )

        except Exception as e:
            return AgentResponse(
                success=False,
                result=None,
                agent_type=self.agent_type,
                message=f"Office 365 任务执行失败: {str(e)}"
            )

    async def _execute_sync_task(
        self,
        task_type: str,
        params: Dict[str, Any],
        user_configs: list,
        wechat_openid: str = ""
    ) -> AgentResponse:
        """执行线上线下协同任务（使用 Office 365 API）"""
        try:
            # 优先使用用户绑定配置获取各平台服务
            feishu_service = self._get_feishu_service_from_binding(wechat_openid)
            dingtalk_service = self._get_dingtalk_service_from_binding(wechat_openid)
            wecom_service = self._get_wecom_service_from_binding(wechat_openid)
            graph_service = self._get_graph_service_from_binding(wechat_openid)

            # 如果绑定配置不存在，尝试使用老式user_configs
            if feishu_service is None:
                feishu_service = self._get_feishu_service(user_configs)
            if dingtalk_service is None:
                dingtalk_service = self._get_dingtalk_service(user_configs)
            if wecom_service is None:
                wecom_service = self._get_wecom_service(user_configs)
            if graph_service is None:
                graph_service = self._get_graph_service(user_configs)

            # 获取各平台原始配置（用于同步服务）
            feishu_config = None
            dingtalk_config = None
            wecom_config = None

            for config in user_configs:
                platform = config.get("platform")
                if platform == "feishu" and config.get("enabled"):
                    feishu_config = config.get("config_data", {})
                elif platform == "dingtalk" and config.get("enabled"):
                    dingtalk_config = config.get("config_data", {})
                elif platform == "wecom" and config.get("enabled"):
                    wecom_config = config.get("config_data", {})

            sync_service = get_file_sync_service(feishu_config, dingtalk_config, wecom_config)

            if task_type == "excel_to_feishu":
                result = await sync_service.excel_to_feishu(
                    file_id=params.get("file_id", ""),
                    bitable_id=params.get("bitable_id", ""),
                    sheet_name=params.get("sheet_name", "Sheet1")
                )

            elif task_type == "feishu_to_excel":
                result = await sync_service.feishu_to_excel(
                    bitable_id=params.get("bitable_id", ""),
                    table_id=params.get("table_id", ""),
                    output_file_id=params.get("output_file_id", "")
                )

            elif task_type == "excel_to_dingtalk":
                result = await sync_service.excel_to_dingtalk(
                    file_id=params.get("file_id", ""),
                    sheet_id=params.get("sheet_id", "")
                )

            elif task_type == "word_to_feishu":
                result = await sync_service.word_to_feishu(
                    file_id=params.get("file_id", ""),
                    doc_title=params.get("doc_title", "")
                )

            elif task_type == "feishu_to_word":
                result = await sync_service.feishu_doc_to_word(
                    doc_id=params.get("doc_id", ""),
                    output_file_id=params.get("output_file_id", "")
                )

            elif task_type == "generate_report":
                # 需要先生成 Excel，然后上传
                result = {"success": True, "message": "报告生成需要使用云端 Excel 操作"}

            elif task_type == "daily_report":
                result = {"success": True, "message": "请使用 cloud_write_excel 创建日报"}

            elif task_type == "meeting_summary":
                result = {"success": True, "message": "请使用 cloud_insert_word 创建会议纪要"}

            elif task_type == "file_sync":
                result = {"success": True, "message": "文件同步任务已接收"}

            else:
                return AgentResponse(
                    success=False,
                    result=None,
                    agent_type=self.agent_type,
                    message=f"不支持的协同任务类型: {task_type}"
                )

            return AgentResponse(
                success=result.get("success", False),
                result=result,
                agent_type=self.agent_type,
                message=result.get("error", result.get("message", "协同任务执行完成"))
            )

        except Exception as e:
            return AgentResponse(
                success=False,
                result=None,
                agent_type=self.agent_type,
                message=f"协同任务执行失败: {str(e)}"
            )