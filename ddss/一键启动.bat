@echo off
REM 彻底修复闪退问题：由于您的路径中含有单引号和空格，且 %~dp0 末尾带斜杠，会导致引号转义错误。
REM 使用以下特殊写法来规避该问题：
set "BASE_DIR=%~dp0"
if "%BASE_DIR:~-1%"=="\" set "BASE_DIR=%BASE_DIR:~0,-1%"

cd /d "%BASE_DIR%"

chcp 65001 > nul
title 词频统计启动助手

REM 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    py --version >nul 2>&1
    if errorlevel 1 goto :NoPy
    set "PY_CMD=py"
) else (
    set "PY_CMD=python"
)

REM 检查依赖
%PY_CMD% -c "import flask" >nul 2>&1
if errorlevel 1 goto :Install

REM 直接调用 Python 启动脚本
%PY_CMD% start.py
goto :EOF

:Install
echo 正在安装必要组件，请稍候...
%PY_CMD% -m pip install -r requirements.txt
if errorlevel 1 goto :InstallErr
%PY_CMD% start.py
goto :EOF

:NoPy
echo [错误] 未检测到 Python 环境。请安装 Python 并勾选 "Add to PATH"。
pause
exit /b

:InstallErr
echo [错误] 依赖组件安装失败，请检查网络连接。
pause
exit /b

:EOF
exit /b
