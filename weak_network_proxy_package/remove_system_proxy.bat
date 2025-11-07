@echo off
chcp 65001 >nul
echo ========================================
echo 移除系统代理
echo ========================================
echo.

echo 移除系统代理设置...
echo.

REM 移除系统代理
reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings" /v ProxyEnable /t REG_DWORD /d 0 /f

echo 系统代理已移除！
echo.

echo 现在所有浏览器都会恢复正常网络连接
echo.

pause
