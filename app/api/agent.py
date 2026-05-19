"""
智能体相关 API 路由
"""
import time
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.task_log import TaskLog, TaskStatus
from app.schemas.agent import AgentRunRequest, AgentRunResponse
from app.agents.base import CoordinatorAgent, AgentType
from app.utils.security import get_current_user
from app.utils.helpers import generate_session_id

router = APIRouter(prefix="/agent", tags=["智能体"])


@router.post("/run", response_model=AgentRunResponse)
async def run_agent(
    request: AgentRunRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    执行智能体任务

    - **task**: 用户输入的任务描述
    - **context**: 可选的上下文数据
    - **session_id**: 可选的会话ID（不提供则自动生成）
    """
    start_time = time.time()

    # 生成或使用提供的会话ID
    session_id = request.session_id or generate_session_id(current_user.id)

    # 获取用户配置
    from app.models.user_config import UserConfig
    configs = db.query(UserConfig).filter(
        UserConfig.user_id == current_user.id,
        UserConfig.enabled == True
    ).all()

    user_configs = [
        {
            "platform": config.platform.value,
            "enabled": config.enabled,
            "config_data": config.config_data
        }
        for config in configs
    ]

    # 构建执行上下文
    context = {
        "user_id": current_user.id,
        "username": current_user.username,
        "session_id": session_id,
        "user_configs": user_configs
    }

    # 如果请求中有上下文，合并
    if request.context:
        context.update(request.context)

    # 创建协调器
    coordinator = CoordinatorAgent()

    # 创建任务日志
    task_log = TaskLog(
        user_id=current_user.id,
        session_id=session_id,
        task_type="agent_run",
        task_input={"task": request.task, "context": context},
        status=TaskStatus.RUNNING
    )
    db.add(task_log)
    db.commit()
    db.refresh(task_log)

    try:
        # 执行任务
        response = await coordinator.execute(request.task, context=context)

        # 更新任务日志
        task_log.status = TaskStatus.SUCCESS if response.success else TaskStatus.FAILED
        task_log.task_output = {
            "result": response.result,
            "agent_type": response.agent_type.value,
            "message": response.message
        }
        task_log.completed_at = task_log.created_at
        db.commit()

        execution_time = time.time() - start_time

        return AgentRunResponse(
            success=response.success,
            result=response.result or "任务执行完成",
            agent=response.agent_type.value,
            session_id=session_id,
            execution_time=round(execution_time, 2),
            details=response.metadata
        )

    except Exception as e:
        # 更新任务日志
        task_log.status = TaskStatus.FAILED
        task_log.error_message = str(e)
        db.commit()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"任务执行失败: {str(e)}"
        )


@router.get("/history")
async def get_history(
    session_id: str = None,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取任务执行历史

    - **session_id**: 可选的会话ID筛选
    - **limit**: 返回记录数限制
    """
    query = db.query(TaskLog).filter(TaskLog.user_id == current_user.id)

    if session_id:
        query = query.filter(TaskLog.session_id == session_id)

    logs = query.order_by(TaskLog.created_at.desc()).limit(limit).all()

    return {
        "success": True,
        "logs": [log.to_dict() for log in logs]
    }


@router.get("/status/{task_id}")
async def get_task_status(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取任务状态

    - **task_id**: 任务ID
    """
    task_log = db.query(TaskLog).filter(
        TaskLog.id == task_id,
        TaskLog.user_id == current_user.id
    ).first()

    if not task_log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )

    return task_log.to_dict()