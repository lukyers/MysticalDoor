"""MysticalDoor FastAPI 应用入口

奇门遁甲 × 股票分析系统 API 服务。
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="MysticalDoor API",
    description="奇门遁甲 × 股票分析系统 API",
    version="0.1.0",
)

# CORS 配置, 允许前端开发服务器
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
from api.routes import qmdj, stock, analysis  # noqa: E402

app.include_router(qmdj.router, prefix="/api/qmdj", tags=["奇门排盘"])
app.include_router(stock.router, prefix="/api/stock", tags=["股票数据"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["回测分析"])


@app.get("/")
def root() -> dict[str, str]:
    """API 根路径, 返回基本信息。"""
    return {"name": "MysticalDoor API", "version": "0.1.0"}


@app.get("/health")
def health() -> dict[str, str]:
    """健康检查。"""
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)
