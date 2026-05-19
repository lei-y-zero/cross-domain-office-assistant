"""
文件协同服务 - 本地文件与飞书/钉钉/企微的线上线下同步
"""
from app.services.file_services.file_sync import FileSyncService, get_file_sync_service

__all__ = ["FileSyncService", "get_file_sync_service"]