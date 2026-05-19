"""
文件协同服务 - 使用 Office 365 API 操作云端文件
"""
import base64
from typing import Dict, Any, List, Optional
from datetime import datetime

from app.config import settings
from app.services.microsoft_graph import MicrosoftGraphService, get_graph_service


class FileSyncService:
    """文件协同服务 - 基于 Microsoft Graph API"""

    def __init__(
        self,
        feishu_config: Optional[Dict] = None,
        dingtalk_config: Optional[Dict] = None,
        wecom_config: Optional[Dict] = None,
        graph_service: Optional[MicrosoftGraphService] = None
    ):
        self.feishu_config = feishu_config
        self.dingtalk_config = dingtalk_config
        self.wecom_config = wecom_config
        self.graph_service = graph_service or get_graph_service()

    # ==================== Excel 云端操作 ====================

    async def cloud_read_excel(
        self,
        file_id: str,
        sheet_name: str = "Sheet1",
        range_address: str = "A1:Z100"
    ) -> Dict[str, Any]:
        """
        读取云端 Excel 文件

        Args:
            file_id: OneDrive 文件 ID
            sheet_name: 工作表名称
            range_address: 范围地址

        Returns:
            Excel 数据
        """
        try:
            result = await self.graph_service.read_excel_range(file_id, sheet_name, range_address)
            parsed = self.graph_service.parse_excel_response(result)
            return {
                "success": True,
                "data": parsed["data"],
                "columns": parsed["columns"],
                "row_count": parsed["row_count"],
                "column_count": parsed["column_count"]
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"读取云端Excel失败: {str(e)}"
            }

    async def cloud_write_excel(
        self,
        file_id: str,
        sheet_name: str,
        range_address: str,
        values: List[List[Any]]
    ) -> Dict[str, Any]:
        """
        写入云端 Excel 数据

        Args:
            file_id: OneDrive 文件 ID
            sheet_name: 工作表名称
            range_address: 范围地址
            values: 要写入的值

        Returns:
            写入结果
        """
        try:
            result = await self.graph_service.write_excel_range(file_id, sheet_name, range_address, values)
            return {
                "success": True,
                "message": "数据已写入云端Excel"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"写入云端Excel失败: {str(e)}"
            }

    async def cloud_calc_excel(
        self,
        file_id: str,
        sheet_name: str,
        formula: str
    ) -> Dict[str, Any]:
        """
        执行云端 Excel 公式计算

        Args:
            file_id: OneDrive 文件 ID
            sheet_name: 工作表名称
            formula: 公式名称

        Returns:
            计算结果
        """
        try:
            result = await self.graph_service.calculate_excel(file_id, formula, sheet_name)
            return {
                "success": True,
                "result": result
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Excel计算失败: {str(e)}"
            }

    async def cloud_list_worksheets(self, file_id: str) -> Dict[str, Any]:
        """
        列出云端 Excel 工作表

        Args:
            file_id: OneDrive 文件 ID

        Returns:
            工作表列表
        """
        try:
            worksheets = await self.graph_service.list_excel_worksheets(file_id)
            return {
                "success": True,
                "worksheets": [w.get("name") for w in worksheets],
                "count": len(worksheets)
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"列出工作表失败: {str(e)}"
            }

    # ==================== Word 云端操作 ====================

    async def cloud_read_word(self, file_id: str) -> Dict[str, Any]:
        """
        读取云端 Word 文档

        Args:
            file_id: OneDrive 文件 ID

        Returns:
            文档内容
        """
        try:
            doc = await self.graph_service.read_word_document(file_id)
            paragraphs = await self.graph_service.read_word_paragraphs(file_id)
            tables = await self.graph_service.read_word_tables(file_id)

            content = []
            for para in paragraphs:
                text = para.get("text", "")
                if text.strip():
                    content.append(text)

            return {
                "success": True,
                "content": "\n".join(content),
                "paragraphs_count": len(paragraphs),
                "tables_count": len(tables)
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"读取云端Word失败: {str(e)}"
            }

    async def cloud_replace_word(
        self,
        file_id: str,
        search_text: str,
        replace_text: str
    ) -> Dict[str, Any]:
        """
        替换云端 Word 文档文本

        Args:
            file_id: OneDrive 文件 ID
            search_text: 要搜索的文本
            replace_text: 替换后的文本

        Returns:
            替换结果
        """
        try:
            result = await self.graph_service.replace_text(file_id, search_text, replace_text)
            return {
                "success": True,
                "message": f"已替换文本: {search_text} -> {replace_text}"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"替换文本失败: {str(e)}"
            }

    async def cloud_insert_word(self, file_id: str, text: str) -> Dict[str, Any]:
        """
        向云端 Word 文档插入段落

        Args:
            file_id: OneDrive 文件 ID
            text: 要插入的文本

        Returns:
            插入结果
        """
        try:
            result = await self.graph_service.insert_paragraph(file_id, text)
            return {
                "success": True,
                "message": "段落已插入"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"插入段落失败: {str(e)}"
            }

    # ==================== 文件管理 ====================

    async def cloud_list_files(self, folder_id: str = "root") -> Dict[str, Any]:
        """
        列出 OneDrive 文件夹内容

        Args:
            folder_id: 文件夹 ID

        Returns:
            文件列表
        """
        try:
            items = await self.graph_service.list_drive_items(folder_id)
            return {
                "success": True,
                "items": items,
                "count": len(items)
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"列出文件失败: {str(e)}"
            }

    async def cloud_search_files(self, query: str, file_type: Optional[str] = None) -> Dict[str, Any]:
        """
        搜索 OneDrive 文件

        Args:
            query: 搜索关键词
            file_type: 文件类型

        Returns:
            搜索结果
        """
        try:
            files = await self.graph_service.search_drive_files(query, file_type)
            return {
                "success": True,
                "files": files,
                "count": len(files)
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"搜索文件失败: {str(e)}"
            }

    async def cloud_upload_file(
        self,
        folder_id: str,
        file_name: str,
        content_base64: str
    ) -> Dict[str, Any]:
        """
        上传文件到 OneDrive

        Args:
            folder_id: 目标文件夹 ID
            file_name: 文件名
            content_base64: 文件内容（Base64 编码）

        Returns:
            上传结果
        """
        try:
            content = base64.b64decode(content_base64)
            result = await self.graph_service.upload_file(folder_id, file_name, content)
            return {
                "success": True,
                "file_id": result.get("id"),
                "name": result.get("name")
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"上传文件失败: {str(e)}"
            }

    async def cloud_download_file(self, file_id: str) -> Dict[str, Any]:
        """
        从 OneDrive 下载文件

        Args:
            file_id: 文件 ID

        Returns:
            文件内容（Base64 编码）
        """
        try:
            content = await self.graph_service.download_file(file_id)
            return {
                "success": True,
                "content_base64": base64.b64encode(content).decode(),
                "size": len(content)
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"下载文件失败: {str(e)}"
            }

    async def cloud_create_folder(self, parent_folder_id: str, folder_name: str) -> Dict[str, Any]:
        """
        在 OneDrive 创建文件夹

        Args:
            parent_folder_id: 父文件夹 ID
            folder_name: 文件夹名称

        Returns:
            创建结果
        """
        try:
            result = await self.graph_service.create_folder(parent_folder_id, folder_name)
            return {
                "success": True,
                "folder_id": result.get("id"),
                "name": result.get("name")
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"创建文件夹失败: {str(e)}"
            }

    # ==================== 兼容旧接口（保留用于飞书/钉钉同步） ====================

    async def excel_to_feishu(
        self,
        file_id: str,
        bitable_id: str,
        sheet_name: str = "Sheet1"
    ) -> Dict[str, Any]:
        """Excel 数据同步到飞书（需要飞书 API）"""
        # 先读取云端 Excel
        excel_data = await self.cloud_read_excel(file_id, sheet_name)
        if not excel_data.get("success"):
            return excel_data

        if not self.feishu_config:
            return {
                "success": True,
                "message": "Excel数据已读取，请配置飞书API进行同步",
                "data_rows": excel_data.get("row_count", 0),
                "bitable_id": bitable_id
            }

        return {"success": True, "message": "请配置飞书多维表格API"}

    async def feishu_to_excel(
        self,
        bitable_id: str,
        table_id: str,
        output_file_id: str,
        sheet_name: str = "Sheet1"
    ) -> Dict[str, Any]:
        """飞书多维表格导出到 Excel"""
        if not self.feishu_config:
            return {"success": False, "error": "未配置飞书API"}

        return {"success": True, "message": "请配置飞书多维表格读取权限"}

    async def excel_to_dingtalk(
        self,
        file_id: str,
        sheet_id: str
    ) -> Dict[str, Any]:
        """Excel 数据同步到钉钉"""
        excel_data = await self.cloud_read_excel(file_id, sheet_id)
        if not excel_data.get("success"):
            return excel_data

        if not self.dingtalk_config:
            return {"success": False, "error": "未配置钉钉API"}

        return {"success": True, "message": "请配置钉钉表格写入权限"}

    async def word_to_feishu(
        self,
        file_id: str,
        doc_title: str = ""
    ) -> Dict[str, Any]:
        """Word 文档同步到飞书"""
        word_data = await self.cloud_read_word(file_id)
        if not word_data.get("success"):
            return word_data

        if not self.feishu_config:
            return {"success": False, "error": "未配置飞书API"}

        return {"success": True, "message": "请配置飞书文档写入权限"}

    async def feishu_doc_to_word(
        self,
        doc_id: str,
        output_file_id: str
    ) -> Dict[str, Any]:
        """飞书文档导出为 Word"""
        if not self.feishu_config:
            return {"success": False, "error": "未配置飞书API"}

        return {"success": True, "message": "请配置飞书文档读取权限"}


# 全局实例
_file_sync_service: Optional[FileSyncService] = None


def get_file_sync_service(
    feishu_config: Optional[Dict] = None,
    dingtalk_config: Optional[Dict] = None,
    wecom_config: Optional[Dict] = None
) -> FileSyncService:
    """获取文件协同服务实例"""
    global _file_sync_service
    _file_sync_service = FileSyncService(feishu_config, dingtalk_config, wecom_config)
    return _file_sync_service