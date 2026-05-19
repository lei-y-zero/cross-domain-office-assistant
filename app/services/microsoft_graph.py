"""
Microsoft Graph API 服务 - Office 365 文件操作
支持 OneDrive、SharePoint 上的 Excel、Word 文件
"""
import json
import httpx
import base64
from typing import Dict, Any, List, Optional
from datetime import datetime
from app.config import settings


class MicrosoftGraphService:
    """Microsoft Graph API 服务"""

    def __init__(self, client_id: str, client_secret: str, tenant_id: str):
        self.client_id = client_id
        self.client_secret = client_secret
        self.tenant_id = tenant_id
        self.base_url = "https://graph.microsoft.com/v1.0"
        self._access_token: Optional[str] = None
        self._token_expires_at: float = 0

    async def _get_access_token(self) -> str:
        """获取访问令牌"""
        import time

        if self._access_token and time.time() < self._token_expires_at:
            return self._access_token

        url = f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/token"

        data = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "scope": "https://graph.microsoft.com/.default",
            "grant_type": "client_credentials"
        }

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(url, data=data)
            response.raise_for_status()
            result = response.json()

            self._access_token = result["access_token"]
            # 提前 5 分钟过期
            self._token_expires_at = time.time() + result.get("expires_in", 3600) - 300
            return self._access_token

    async def _request(
        self,
        method: str,
        path: str,
        data: Optional[Dict] = None,
        params: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """发送 API 请求"""
        url = f"{self.base_url}{path}"
        token = await self._get_access_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

        async with httpx.AsyncClient(timeout=60) as client:
            if method.upper() == "GET":
                response = await client.get(url, headers=headers, params=params)
            elif method.upper() == "POST":
                response = await client.post(url, headers=headers, json=data)
            elif method.upper() == "PATCH":
                response = await client.patch(url, headers=headers, json=data)
            elif method.upper() == "PUT":
                response = await client.put(url, headers=headers, json=data)
            elif method.upper() == "DELETE":
                response = await client.delete(url, headers=headers)
            else:
                raise ValueError(f"不支持的 HTTP 方法: {method}")

            response.raise_for_status()

            if response.status_code == 204:
                return {"success": True}

            return response.json()

    # ==================== Excel API ====================

    async def get_excel_file_info(self, item_id: str) -> Dict[str, Any]:
        """获取 Excel 文件信息"""
        return await self._request("GET", f"/me/drive/items/{item_id}")

    async def list_excel_worksheets(self, item_id: str) -> List[Dict[str, Any]]:
        """列出所有工作表"""
        result = await self._request("GET", f"/me/drive/items/{item_id}/workbook/worksheets")
        return result.get("value", [])

    async def read_excel_range(
        self,
        item_id: str,
        sheet_name: str,
        range_address: str = "A1:Z100"
    ) -> Dict[str, Any]:
        """
        读取 Excel 范围

        Args:
            item_id: 文件 ID
            sheet_name: 工作表名称
            range_address: 范围地址，如 "A1:B10" 或 named range
        """
        encoded_sheet = sheet_name.replace("'", "%27")
        result = await self._request(
            "GET",
            f"/me/drive/items/{item_id}/workbook/worksheets/{encoded_sheet}/range(address='{range_address}')"
        )
        return result

    async def read_excel_table(
        self,
        item_id: str,
        table_name: str
    ) -> Dict[str, Any]:
        """读取 Excel 表"""
        result = await self._request(
            "GET",
            f"/me/drive/items/{item_id}/workbook/tables/{table_name}/rows"
        )
        return result

    async def write_excel_range(
        self,
        item_id: str,
        sheet_name: str,
        range_address: str,
        values: List[List[Any]]
    ) -> Dict[str, Any]:
        """
        写入 Excel 范围

        Args:
            item_id: 文件 ID
            sheet_name: 工作表名称
            range_address: 范围地址
            values: 要写入的值 [[row1], [row2], ...]
        """
        encoded_sheet = sheet_name.replace("'", "%27")
        result = await self._request(
            "PATCH",
            f"/me/drive/items/{item_id}/workbook/worksheets/{encoded_sheet}/range(address='{range_address}')",
            data={"values": values}
        )
        return result

    async def calculate_excel(
        self,
        item_id: str,
        formula: str,
        sheet_name: str
    ) -> Dict[str, Any]:
        """
        执行 Excel 公式

        Args:
            item_id: 文件 ID
            formula: 公式名称（如 "sum", "average"）
            sheet_name: 工作表名称
        """
        encoded_sheet = sheet_name.replace("'", "%27")
        result = await self._request(
            "POST",
            f"/me/drive/items/{item_id}/workbook/worksheets/{encoded_sheet}/usedRange",
            data={"operator": formula.upper()}
        )
        return result

    async def create_excel_worksheet(
        self,
        item_id: str,
        sheet_name: str
    ) -> Dict[str, Any]:
        """创建新工作表"""
        result = await self._request(
            "POST",
            f"/me/drive/items/{item_id}/workbook/worksheets",
            data={"name": sheet_name}
        )
        return result

    # ==================== Word API ====================

    async def read_word_document(self, item_id: str) -> Dict[str, Any]:
        """
        读取 Word 文档内容

        Returns:
            包含段落和表格的文档结构
        """
        result = await self._request("GET", f"/me/drive/items/{item_id}/word/document")
        return result

    async def read_word_paragraphs(self, item_id: str) -> List[Dict[str, Any]]:
        """读取文档所有段落"""
        result = await self._request("GET", f"/me/drive/items/{item_id}/word/document/paragraphs")
        return result.get("value", [])

    async def read_word_tables(self, item_id: str) -> List[Dict[str, Any]]:
        """读取文档所有表格"""
        result = await self._request("GET", f"/me/drive/items/{item_id}/word/document/tables")
        return result.get("value", [])

    async def insert_paragraph(
        self,
        item_id: str,
        text: str,
        position: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        插入段落

        Args:
            item_id: 文件 ID
            text: 段落文本
            position: 位置（可选，默认为末尾）
        """
        data = {"text": text}
        result = await self._request(
            "POST",
            f"/me/drive/items/{item_id}/word/document/paragraphs",
            data=data
        )
        return result

    async def replace_text(
        self,
        item_id: str,
        search_text: str,
        replace_text: str
    ) -> Dict[str, Any]:
        """
        替换文档中的文本

        Args:
            item_id: 文件 ID
            search_text: 要搜索的文本
            replace_text: 替换后的文本
        """
        result = await self._request(
            "POST",
            f"/me/drive/items/{item_id}/word/document/replaceAll",
            data={
                "searchText": search_text,
                "replaceText": replace_text
            }
        )
        return result

    async def create_word_paragraph(
        self,
        item_id: str,
        text: str
    ) -> Dict[str, Any]:
        """创建新段落（追加到文档末尾）"""
        return await self.insert_paragraph(item_id, text)

    # ==================== Drive API ====================

    async def list_drive_items(
        self,
        folder_id: str = "root",
        filter_query: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        列出文件夹内容

        Args:
            folder_id: 文件夹 ID（默认为根目录）
            filter_query: OData 过滤查询
        """
        params = {}
        if filter_query:
            params["$filter"] = filter_query

        result = await self._request(
            "GET",
            f"/me/drive/items/{folder_id}/children",
            params=params
        )
        return result.get("value", [])

    async def search_drive_files(
        self,
        query: str,
        file_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        搜索文件

        Args:
            query: 搜索关键词
            file_type: 文件类型过滤（如 "xlsx", "docx"）
        """
        filter_query = f"name contains '{query}'"
        if file_type:
            filter_query += f" and file/mimeType eq 'application/vnd.openxmlformats-officedocument.{file_type}'"

        result = await self._request(
            "GET",
            "/me/drive/root/search(q='" + query + "')",
            params={"filter": filter_query}
        )
        return result.get("value", [])

    async def upload_file(
        self,
        folder_id: str,
        file_name: str,
        content: bytes
    ) -> Dict[str, Any]:
        """
        上传文件到 OneDrive

        Args:
            folder_id: 目标文件夹 ID
            file_name: 文件名
            content: 文件内容（字节）
        """
        url = f"{self.base_url}/me/drive/items/{folder_id}:/{file_name}:/content"
        token = await self._get_access_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/octet-stream"
        }

        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.put(url, headers=headers, content=content)
            response.raise_for_status()
            return response.json()

    async def download_file(self, item_id: str) -> bytes:
        """下载文件内容"""
        url = f"{self.base_url}/me/drive/items/{item_id}/content"
        token = await self._get_access_token()
        headers = {"Authorization": f"Bearer {token}"}

        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            return response.content

    async def create_folder(
        self,
        parent_folder_id: str,
        folder_name: str
    ) -> Dict[str, Any]:
        """创建文件夹"""
        result = await self._request(
            "POST",
            f"/me/drive/items/{parent_folder_id}/children",
            data={
                "name": folder_name,
                "folder": {},
                "@microsoft.graph.conflictBehavior": "rename"
            }
        )
        return result

    async def get_shared_files(self) -> List[Dict[str, Any]]:
        """获取共享给我的文件"""
        result = await self._request("GET", "/me/drive/sharedWithMe")
        return result.get("value", [])

    # ==================== 工具方法 ====================

    def parse_excel_response(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """解析 Excel API 响应为易用格式"""
        values = response.get("values", [])
        if not values:
            return {"data": [], "columns": []}

        # 第一行通常为表头
        columns = values[0] if values else []
        data = values[1:] if len(values) > 1 else []

        return {
            "columns": columns,
            "data": data,
            "row_count": len(data),
            "column_count": len(columns)
        }

    def format_document_content(self, response: Dict[str, Any]) -> str:
        """格式化 Word 文档内容为纯文本"""
        paragraphs = response.get("paragraphs", [])
        sections = response.get("sections", [])

        content = []
        for para in paragraphs:
            text = para.get("text", "")
            if text.strip():
                content.append(text)

        return "\n".join(content)

    @classmethod
    def from_config(cls, config: Dict[str, Any]) -> "MicrosoftGraphService":
        """从配置创建服务实例"""
        return cls(
            client_id=config["client_id"],
            client_secret=config["client_secret"],
            tenant_id=config["tenant_id"]
        )


# 全局实例
_graph_service: Optional[MicrosoftGraphService] = None


def get_graph_service(config: Optional[Dict] = None) -> MicrosoftGraphService:
    """获取 Microsoft Graph 服务实例"""
    global _graph_service

    if config:
        _graph_service = MicrosoftGraphService.from_config(config)
    elif _graph_service is None:
        # 从配置获取默认配置
        from app.config import settings
        if hasattr(settings, 'MICROSOFT_CLIENT_ID') and settings.MICROSOFT_CLIENT_ID:
            _graph_service = MicrosoftGraphService(
                client_id=settings.MICROSOFT_CLIENT_ID,
                client_secret=settings.MICROSOFT_CLIENT_SECRET,
                tenant_id=settings.MICROSOFT_TENANT_ID
            )

    return _graph_service