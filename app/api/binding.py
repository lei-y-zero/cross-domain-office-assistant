"""
用户绑定 API - 微信OpenID与各平台配置绑定
"""
import json
from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user_binding import UserBinding
from app.schemas.binding import (
    UserBindingSubmit,
    UserBindingUpdate,
    UserBindingResponse,
    UserBindingDetailResponse,
    BindingLinkRequest,
    BindingLinkResponse
)
from app.utils.security import encrypt_field, decrypt_field

router = APIRouter(prefix="/binding", tags=["用户绑定"])

# 前端页面基础URL（部署时需要配置为实际的服务器URL）
FRONTEND_BASE_URL = "http://162.211.183.231:8001"


def _get_binding_link(openid: str, expire_minutes: int = 30) -> str:
    """生成绑定链接"""
    expire_at = datetime.utcnow() + timedelta(minutes=expire_minutes)
    # 简单签名：Base64(openid|expire_at)
    token_data = f"{openid}|{expire_at.isoformat()}"
    import base64
    token = base64.urlsafe_b64encode(token_data.encode()).decode()
    return f"{FRONTEND_BASE_URL}/binding.html?token={token}"


@router.post("/submit", summary="提交用户配置绑定")
async def submit_binding(
    binding: UserBindingSubmit,
    db: Session = Depends(get_db)
):
    """
    接收表单提交数据，基于微信OpenID绑定各平台API配置

    敏感字段（AppSecret、Token等）加密存储
    """
    try:
        # 查找或创建用户绑定记录
        user_binding = db.query(UserBinding).filter(
            UserBinding.wechat_openid == binding.wechat_openid
        ).first()

        if user_binding is None:
            user_binding = UserBinding(wechat_openid=binding.wechat_openid)
            db.add(user_binding)

        # 更新飞书配置
        if binding.feishu:
            user_binding.feishu_app_key = encrypt_field(binding.feishu.app_key)
            user_binding.feishu_app_secret = encrypt_field(binding.feishu.app_secret)

        # 更新钉钉配置
        if binding.dingtalk:
            user_binding.dingtalk_app_key = encrypt_field(binding.dingtalk.app_key)
            user_binding.dingtalk_app_secret = encrypt_field(binding.dingtalk.app_secret)

        # 更新企微配置
        if binding.wecom:
            user_binding.wecom_corp_id = encrypt_field(binding.wecom.corp_id)
            user_binding.wecom_agent_id = encrypt_field(binding.wecom.agent_id)
            user_binding.wecom_agent_secret = encrypt_field(binding.wecom.agent_secret)

        # 更新微软配置
        if binding.microsoft:
            user_binding.microsoft_client_id = encrypt_field(binding.microsoft.client_id)
            user_binding.microsoft_client_secret = encrypt_field(binding.microsoft.client_secret)
            user_binding.microsoft_tenant_id = encrypt_field(binding.microsoft.tenant_id)

        # 更新 OneDrive 设置
        if binding.oneDrive:
            if binding.oneDrive.root_folder_id:
                user_binding.oneDrive_root_folder_id = binding.oneDrive.root_folder_id
            if binding.oneDrive.allowed_folder_ids:
                user_binding.allowed_folder_ids = json.dumps(binding.oneDrive.allowed_folder_ids)

        # 更新绑定状态
        user_binding.is_bound = True
        user_binding.bound_at = datetime.utcnow()
        user_binding.updated_at = datetime.utcnow()

        db.commit()
        db.refresh(user_binding)

        return {
            "success": True,
            "message": "配置绑定成功",
            "data": user_binding.to_public_dict()
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"绑定失败: {str(e)}"
        )


@router.get("/status/{wechat_openid}", summary="查询用户绑定状态")
async def get_binding_status(
    wechat_openid: str,
    db: Session = Depends(get_db)
):
    """查询用户的配置绑定状态（公开信息）"""
    user_binding = db.query(UserBinding).filter(
        UserBinding.wechat_openid == wechat_openid
    ).first()

    if user_binding is None:
        return {
            "success": True,
            "is_bound": False,
            "wechat_openid": wechat_openid,
            "feishu_configured": False,
            "dingtalk_configured": False,
            "wecom_configured": False,
            "microsoft_configured": False
        }

    return {
        "success": True,
        "data": {
            "wechat_openid": user_binding.wechat_openid,
            "is_bound": user_binding.is_bound,
            "bound_at": user_binding.bound_at.isoformat() if user_binding.bound_at else None,
            "feishu_configured": user_binding.has_feishu_config(),
            "dingtalk_configured": user_binding.has_dingtalk_config(),
            "wecom_configured": user_binding.has_wecom_config(),
            "microsoft_configured": user_binding.has_microsoft_config(),
            "oneDrive_root_folder_id": user_binding.oneDrive_root_folder_id
        }
    }


@router.get("/config/{wechat_openid}", summary="获取用户完整配置（内部使用）")
async def get_user_config(
    wechat_openid: str,
    db: Session = Depends(get_db)
):
    """
    获取用户的完整配置（解密后，仅内部服务调用）
    返回给 ToolAgent 进行 API 调用
    """
    user_binding = db.query(UserBinding).filter(
        UserBinding.wechat_openid == wechat_openid
    ).first()

    if user_binding is None or not user_binding.is_bound:
        return None

    return {
        "feishu": user_binding.get_feishu_config(),
        "dingtalk": user_binding.get_dingtalk_config(),
        "wecom": user_binding.get_wecom_config(),
        "microsoft": user_binding.get_microsoft_config(),
        "oneDrive_root_folder_id": user_binding.oneDrive_root_folder_id,
        "allowed_folder_ids": json.loads(user_binding.allowed_folder_ids) if user_binding.allowed_folder_ids else []
    }


@router.post("/update", summary="更新用户配置")
async def update_binding(
    update: UserBindingUpdate,
    wechat_openid: str,
    db: Session = Depends(get_db)
):
    """更新用户的平台配置"""
    user_binding = db.query(UserBinding).filter(
        UserBinding.wechat_openid == wechat_openid
    ).first()

    if user_binding is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户绑定记录不存在"
        )

    try:
        # 更新飞书配置
        if update.feishu:
            user_binding.feishu_app_key = encrypt_field(update.feishu.app_key)
            user_binding.feishu_app_secret = encrypt_field(update.feishu.app_secret)

        # 更新钉钉配置
        if update.dingtalk:
            user_binding.dingtalk_app_key = encrypt_field(update.dingtalk.app_key)
            user_binding.dingtalk_app_secret = encrypt_field(update.dingtalk.app_secret)

        # 更新企微配置
        if update.wecom:
            user_binding.wecom_corp_id = encrypt_field(update.wecom.corp_id)
            user_binding.wecom_agent_id = encrypt_field(update.wecom.agent_id)
            user_binding.wecom_agent_secret = encrypt_field(update.wecom.agent_secret)

        # 更新微软配置
        if update.microsoft:
            user_binding.microsoft_client_id = encrypt_field(update.microsoft.client_id)
            user_binding.microsoft_client_secret = encrypt_field(update.microsoft.client_secret)
            user_binding.microsoft_tenant_id = encrypt_field(update.microsoft.tenant_id)

        # 更新 OneDrive 设置
        if update.oneDrive:
            if update.oneDrive.root_folder_id:
                user_binding.oneDrive_root_folder_id = update.oneDrive.root_folder_id
            if update.oneDrive.allowed_folder_ids:
                user_binding.allowed_folder_ids = json.dumps(update.oneDrive.allowed_folder_ids)

        user_binding.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(user_binding)

        return {
            "success": True,
            "message": "配置更新成功",
            "data": user_binding.to_public_dict()
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新失败: {str(e)}"
        )


@router.delete("/delete/{wechat_openid}", summary="删除用户绑定")
async def delete_binding(
    wechat_openid: str,
    db: Session = Depends(get_db)
):
    """删除用户的配置绑定（清除所有敏感信息）"""
    user_binding = db.query(UserBinding).filter(
        UserBinding.wechat_openid == wechat_openid
    ).first()

    if user_binding is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户绑定记录不存在"
        )

    try:
        # 清除所有敏感字段
        user_binding.feishu_app_key = None
        user_binding.feishu_app_secret = None
        user_binding.feishu_token = None
        user_binding.dingtalk_app_key = None
        user_binding.dingtalk_app_secret = None
        user_binding.dingtalk_token = None
        user_binding.wecom_corp_id = None
        user_binding.wecom_agent_id = None
        user_binding.wecom_agent_secret = None
        user_binding.wecom_token = None
        user_binding.microsoft_client_id = None
        user_binding.microsoft_client_secret = None
        user_binding.microsoft_access_token = None
        user_binding.microsoft_refresh_token = None
        user_binding.oneDrive_root_folder_id = None
        user_binding.allowed_folder_ids = None

        user_binding.is_bound = False
        user_binding.bound_at = None
        user_binding.updated_at = datetime.utcnow()

        db.commit()

        return {
            "success": True,
            "message": "绑定已解除"
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除失败: {str(e)}"
        )


@router.post("/link", summary="获取配置绑定链接")
async def get_binding_link(
    request: BindingLinkRequest,
    db: Session = Depends(get_db)
):
    """获取配置绑定页面链接（新用户首次交互时调用）"""
    expire_minutes = 30
    expire_at = datetime.utcnow() + timedelta(minutes=expire_minutes)

    # 生成简单 token（openid|expire_at）
    import base64
    token_data = f"{request.wechat_openid}|{expire_at.isoformat()}"
    token = base64.urlsafe_b64encode(token_data.encode()).decode()

    link = f"{FRONTEND_BASE_URL}/binding.html?token={token}"

    return {
        "success": True,
        "url": link,
        "expire_at": expire_at
    }


@router.get("/page/{token}", summary="验证绑定页面Token")
async def verify_binding_token(
    token: str,
    db: Session = Depends(get_db)
):
    """验证绑定页面Token并返回OpenID"""
    try:
        import base64
        decoded = base64.urlsafe_b64decode(token.encode()).decode()
        parts = decoded.split("|")
        if len(parts) != 2:
            raise HTTPException(status_code=400, detail="无效的Token")

        openid, expire_iso = parts[0], parts[1]
        expire_at = datetime.fromisoformat(expire_iso)

        if datetime.utcnow() > expire_at:
            raise HTTPException(status_code=400, detail="Token已过期")

        # 检查用户是否已绑定
        user_binding = db.query(UserBinding).filter(
            UserBinding.wechat_openid == openid
        ).first()

        return {
            "success": True,
            "openid": openid,
            "is_bound": user_binding.is_bound if user_binding else False,
            "expired": False
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Token验证失败: {str(e)}")