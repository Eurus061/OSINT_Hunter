@echo off
chcp 65001 >nul
title OSINT Hunter 后端服务

REM ============================================================
REM  OSINT Hunter — 一键启动后端脚本
REM ============================================================

REM 切换到当前脚本所在目录
cd /d "%~dp0"

echo.
echo ╔══════════════════════════════════════════════╗
echo ║       OSINT Hunter — 威胁情报分析平台       ║
echo ╚══════════════════════════════════════════════╝
echo.

REM —— 检查 uv ——
where uv >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] uv 未安装
    echo 请先安装 uv: pip install uv
    echo 或访问: https://docs.astral.sh/uv/
    pause
    exit /b 1
)
echo [OK] uv 已就绪

REM —— 检查 .env ——
if not exist ".env" (
    echo.
    echo [ERROR] .env 配置文件不存在
    echo 请复制 .env.example 并填入你的 API Key:
    echo   copy .env.example .env
    echo   notepad .env
    pause
    exit /b 1
)
echo [OK] .env 配置已找到

REM —— 安装依赖 (静默) ——
echo [..] 检查依赖...
uv sync --quiet 2>nul
if %errorlevel% neq 0 (
    echo [WARN] uv sync 失败, 尝试继续...
)

REM —— 创建运行时目录 ——
if not exist "data" mkdir data
if not exist "data\logs" mkdir data\logs
if not exist "data\reports" mkdir data\reports
if not exist "data\cache" mkdir data\cache
echo [OK] 运行时目录已就绪

REM —— 获取本机 IP ——
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4"') do set LOCAL_IP=%%a
set LOCAL_IP=%LOCAL_IP: =%

echo.
echo ═══════════════════════════════════════════════
echo   后端地址:    http://localhost:8000
echo   API 文档:    http://localhost:8000/docs
echo   仪表盘:      http://localhost:8000/dashboard
echo   情报列表:    http://localhost:8000/intel
echo   健康检查:    http://localhost:8000/health
echo ═══════════════════════════════════════════════
echo.
echo 按 Ctrl+C 停止服务
echo.

uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload --reload-dir app

pause
