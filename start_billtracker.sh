#!/bin/bash

# 進入專案目錄
cd /Users/billmini/Desktop/BillTracker-Cursor

# 背景執行應用程式，輸出重導向到日誌檔
nohup python3 app.py > app.log 2>&1 &

# 顯示 PID
echo "BillTracker started with PID: $!"
echo $! > billtracker.pid

echo "Application is running in background"
echo "Log file: app.log"
echo "To stop: kill \$(cat billtracker.pid)"
