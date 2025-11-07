@echo off
chcp 65001 >nul
echo ========================================
echo 弱网测试代理服务器启动脚本
echo ========================================
echo.

REM 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python，请先安装Python 3.7+
    pause
    exit /b 1
)

REM 检查依赖包
echo 检查依赖包...
pip show flask >nul 2>&1
if errorlevel 1 (
    echo 安装Flask...
    pip install flask
)

echo 启动弱网测试代理服务器...
echo 代理端口: 8888
echo Web管理界面: http://127.0.0.1:8889
echo.
echo 主要功能:
echo - 支持HTTP/HTTPS代理协议
echo - 完整的弱网测试功能
echo - 实时网络条件控制
echo - Web管理界面
echo - MTU动态设置
echo.
echo 按 Ctrl+C 停止服务器
echo ========================================
echo.

python %~dp0weak_network_proxy.py --port 8888

pause
