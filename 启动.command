#!/bin/bash
# 双击本文件即可启动（macOS）。会开一个本地服务器并打开浏览器。
cd "$(dirname "$0")" || exit 1
PORT=8765
echo "起名助手正在启动…（关闭本窗口即停止）"
python3 -m http.server $PORT >/dev/null 2>&1 &
SERVER_PID=$!
sleep 1
open "http://127.0.0.1:$PORT/index.html"
wait $SERVER_PID
