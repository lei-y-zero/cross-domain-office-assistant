"""
用户配置相关 API 路由
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.models.user import User
from app.models.user_config import UserConfig, PlatformType
from app.schemas.config import UserConfigUpdate, UserConfigResponse, UserConfigsResponse
from app.utils.security import get_current_user

router = APIRouter(prefix="/user", tags=["用户配置"])


@router.post("/config", response_model=dict)
async def save_config(
    request: UserConfigUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    保存平台配置

    支持三个平台：
    - **feishu**: 飞书配置（app_id, app_secret, tenant_key）
    - **dingtalk**: 钉钉配置（client_id, client_secret）
    - **wecom**: 企业微信配置（corp_id, agent_id, secret）
    """
    # 验证平台类型
    try:
        platform = PlatformType(request.platform)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的平台类型: {request.platform}"
        )

    # 验证配置数据
    if request.platform == "feishu":
        required_keys = ["app_id", "app_secret"]
        for key in required_keys:
            if key not in request.config:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"飞书配置缺少必填字段: {key}"
                )
    elif request.platform == "dingtalk":
        required_keys = ["client_id", "client_secret"]
        for key in required_keys:
            if key not in request.config:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"钉钉配置缺少必填字段: {key}"
                )
    elif request.platform == "wecom":
        required_keys = ["corp_id", "agent_id", "secret"]
        for key in required_keys:
            if key not in request.config:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"企微配置缺少必填字段: {key}"
                )

    # 查询现有配置
    config = db.query(UserConfig).filter(
        UserConfig.user_id == current_user.id,
        UserConfig.platform == platform
    ).first()

    if config:
        # 更新现有配置
        config.config_data = request.config
        config.enabled = request.enabled
    else:
        # 创建新配置
        config = UserConfig(
            user_id=current_user.id,
            platform=platform,
            config_data=request.config,
            enabled=request.enabled
        )
        db.add(config)

    db.commit()

    return {"success": True, "message": f"{request.platform} 配置已保存"}


@router.get("/config", response_model=UserConfigsResponse)
async def get_configs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取用户的所有平台配置

    返回当前用户配置的所有平台设置
    """
    configs = db.query(UserConfig).filter(
        UserConfig.user_id == current_user.id
    ).all()

    # 脱敏处理
    from app.utils.helpers import mask_config

    result = []
    for config in configs:
        result.append(UserConfigResponse(
            id=config.id,
            user_id=config.user_id,
            platform=config.platform.value,
            enabled=config.enabled,
            config_data=mask_config(config.config_data),
            created_at=config.created_at,
            updated_at=config.updated_at
        ))

    return UserConfigsResponse(configs=result)


@router.delete("/config/{platform}", response_model=dict)
async def delete_config(
    platform: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    删除平台配置

    - **platform**: 平台类型（feishu/dingtalk/wecom）
    """
    try:
        platform_enum = PlatformType(platform)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的平台类型: {platform}"
        )

    result = db.query(UserConfig).filter(
        UserConfig.user_id == current_user.id,
        UserConfig.platform == platform_enum
    ).delete()

    db.commit()

    if result == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="配置不存在"
        )

    return {"success": True, "message": f"{platform} 配置已删除"}


@router.put("/config/{platform}/enable", response_model=dict)
async def enable_config(
    platform: str,
    enabled: bool = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    启用/禁用平台配置

    - **platform**: 平台类型
    - **enabled**: 是否启用
    """
    try:
        platform_enum = PlatformType(platform)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的平台类型: {platform}"
        )

    config = db.query(UserConfig).filter(
        UserConfig.user_id == current_user.id,
        UserConfig.platform == platform_enum
    ).first()

    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="配置不存在"
        )

    config.enabled = enabled
    db.commit()

    return {
        "success": True,
        "message": f"{platform} 已{'启用' if enabled else '禁用'}"
    }