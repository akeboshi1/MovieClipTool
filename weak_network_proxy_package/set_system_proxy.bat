@echo off
chcp 65001 >nul
echo ========================================
echo 设置系统代理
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
echo.

echo 设置系统代理...
echo 代理地址: 127.0.0.1:8888
echo.

REM 设置系统代理
reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings" /v ProxyEnable /t REG_DWORD /d 1 /f
reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings" /v ProxyServer /t REG_SZ /d "127.0.0.1:8888" /f

echo 系统代理已设置！
echo.

echo 现在所有浏览器都会使用代理
echo 测试步骤:
echo 1. 打开任意浏览器
echo 2. 访问: http://httpbin.org/ip
echo 3. 访问: http://127.0.0.1:8889 设置弱网参数
echo 4. 访问您的项目: http://localhost:7456/
echo.

echo 测试完成后，运行 remove_system_proxy.bat 移除代理设置
echo.

pause
