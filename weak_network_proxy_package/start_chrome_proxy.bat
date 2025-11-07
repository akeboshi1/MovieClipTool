@echo off
chcp 65001 >nul
echo ========================================
echo 启动Chrome浏览器 - 弱网测试模式
echo ========================================
echo.

REM 检查代理服务器是否运行
netstat -an | findstr 8888 >nul
if errorlevel 1 (
    echo 错误: 代理服务器未运行
    echo 请先运行 start_proxy.bat 启动代理服务器
    pause
    exit /b 1
)

echo 代理服务器正在运行...
echo 启动Chrome浏览器，使用代理: 127.0.0.1:8888
echo.

REM 启动Chrome浏览器
start chrome.exe --proxy-server=http://127.0.0.1:8888

echo Chrome已启动！
echo.
echo 现在可以测试弱网环境:
echo 1. 访问 http://127.0.0.1:8889 打开管理界面
echo 2. 设置网络参数（如2G网络模拟）
echo 3. 访问其他网站测试效果
echo.
echo 测试完成后，关闭Chrome浏览器即可
pause
