@echo off
chcp 65001 >nul
cd /d %~dp0
echo 起名助手正在启动…（关闭本窗口即停止）
start "" http://127.0.0.1:8765/index.html
python -m http.server 8765
