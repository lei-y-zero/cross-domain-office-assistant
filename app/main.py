"""
FastAPI 主应用入口
"""
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import init_db
from app.api import auth_router, user_router, agent_router, clawbot_router, binding_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    print(f"[START] {settings.APP_NAME} v{settings.APP_VERSION}")

    # 初始化数据库表
    try:
        init_db()
        print("[OK] Database tables initialized")
    except Exception as e:
        print(f"[WARN] Database initialization warning: {e}")

    yield

    # 关闭时执行
    print("[STOP] Shutting down...")


# 创建 FastAPI 应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
## 企业级多智能体办公自动化助手

### 核心功能
- 🤖 多智能体协作（规划、工具、分析、记忆）
- 💬 微信入口（通过 ClawBot 桥接）
- 📱 飞书/钉钉/企业微信 API 集成
- 🔐 JWT 认证与用户数据隔离
- 🧠 上下文记忆与滑动窗口

### 架构
- **规划 Agent**: 接收用户指令 → 拆解任务 → 编排执行顺序
- **工具 Agent**: 执行飞书/钉钉/企微 API 调用
- **分析 Agent**: 数据校验、逻辑推理、结果整理
- **记忆 Agent**: 管理上下文、用户状态、长期记忆
    """,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 请求日志中间件
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """记录所有请求的日志"""
    start_time = time.time()

    # 跳过日志记录的路径
    skip_paths = ["/health", "/metrics", "/docs", "/redoc", "/openapi.json"]
    if request.url.path in skip_paths:
        return await call_next(request)

    response = await call_next(request)

    # 计算处理时间
    process_time = time.time() - start_time

    # 记录日志
    print(
        f"[HTTP] {request.method} {request.url.path} "
        f"- Status: {response.status_code} "
        f"- Time: {process_time:.3f}s"
    )

    # 添加处理时间头
    response.headers["X-Process-Time"] = str(process_time)

    return response


# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理器"""
    print(f"[ERROR] Unhandled exception: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "detail": "服务器内部错误",
            "path": str(request.url.path)
        }
    )


# 注册路由
app.include_router(auth_router, prefix="/api/v1")
app.include_router(user_router, prefix="/api/v1")
app.include_router(agent_router, prefix="/api/v1")
app.include_router(clawbot_router, prefix="/api/v1")
app.include_router(binding_router, prefix="/api/v1")


# 静态页面路由
from fastapi.responses import FileResponse
from fastapi import Request


@app.get("/binding.html", include_in_schema=False)
async def serve_binding_page():
    """服务配置绑定页面"""
    import os
    template_path = os.path.join(os.path.dirname(__file__), "templates", "binding.html")
    return FileResponse(template_path)


# 根路径
@app.get("/", tags=["首页"])
async def root():
    """应用根路径"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs",
        "redoc": "/redoc"
    }


# 健康检查
@app.get("/health", tags=["健康检查"])
async def health_check():
    """健康检查端点"""
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "timestamp": int(time.time())
    }


# 就绪检查
@app.get("/ready", tags=["健康检查"])
async def readiness_check():
    """就绪检查（检查依赖服务）"""
    checks = {
        "api": True,
        "database": False,
        "redis": False
    }

    from sqlalchemy import text

    # 检查数据库
    try:
        from app.database import engine
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        checks["database"] = True
    except Exception as e:
        print(f"Database check failed: {e}")

    # 检查 Redis
    try:
        from app.redis_client import get_redis
        redis = get_redis()
        redis.ping()
        checks["redis"] = True
    except Exception as e:
        print(f"Redis check failed: {e}")

    all_healthy = all(checks.values())

    return {
        "ready": all_healthy,
        "checks": checks
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="info"
    )