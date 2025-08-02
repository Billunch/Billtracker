#!/bin/bash

# 智能觸發腳本：檢查應用程式狀態，如果沒運行就啟動，然後觸發
cd /Users/billmini/Desktop/BillTracker-Cursor

# 檢查應用程式是否運行
if ! curl -s http://localhost:10000/ > /dev/null 2>&1; then
    echo "$(date): 應用程式未運行，正在啟動..." >> trigger.log
    
    # 停止舊進程（如果存在）
    ./stop_billtracker.sh >> trigger.log 2>&1
    
    # 等待一下
    sleep 3
    
    # 重新啟動
    ./start_billtracker.sh >> trigger.log 2>&1
    
    # 等待應用程式完全啟動
    sleep 5
fi

# 觸發法案檢查
echo "$(date): 觸發法案檢查" >> trigger.log
curl -s http://localhost:10000/trigger >> trigger.log 2>&1