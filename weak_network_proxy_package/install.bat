@echo off
chcp 65001 >nul
echo ========================================
echo 弱网测试代理服务器 - 安装脚本
echo ========================================
echo.

REM 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python，请先安装Python 3.7+
    echo 下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo 检测到Python环境:
python --version

echo.
echo 安装依赖包...
pip install -r requirements.txt

if errorlevel 1 (
    echo 依赖包安装失败，请检查网络连接
    pause
    exit /b 1
)

echo.
echo ========================================
echo 安装完成！
echo ========================================
echo.
echo 使用方法:
echo 1. 双击 start_proxy.bat 启动代理服务器
echo 2. 访问 http://127.0.0.1:8889 打开管理界面
echo 3. 在移动设备上设置代理: 您的IP:8888
echo.
echo 获取IP地址: python get_ip.py
echo 测试连接: python test_proxy.py
echo.
pause
