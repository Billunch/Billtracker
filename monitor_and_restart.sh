#!/bin/bash

# 監控並自動重啟 BillTracker 的腳本
cd /Users/billmini/Desktop/BillTracker-Cursor

# 檢查應用程式是否運行
if ! curl -s http://localhost:10000/ > /dev/null 2>&1; then
    echo "$(date): BillTracker 未運行，正在重啟..." >> monitor.log
    
    # 停止舊進程（如果存在）
    ./stop_billtracker.sh >> monitor.log 2>&1
    
    # 等待一下
    sleep 2
    
    # 重新啟動
    ./start_billtracker.sh >> monitor.log 2>&1
    
    echo "$(date): BillTracker 已重啟" >> monitor.log
else
    echo "$(date): BillTracker 運行正常" >> monitor.log
fi