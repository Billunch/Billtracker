#!/bin/bash

# 設定工作目錄
cd /Users/billmini/Desktop/BillTracker-Cursor

# 設定 PATH 環境變數
export PATH="/usr/bin:/bin:/usr/sbin:/sbin:/usr/local/bin"

# 執行法案追蹤器
/usr/bin/python3 hybrid_bill_tracker.py --mode standalone

# 記錄執行時間
echo "[$(date)] Script executed" >> script_execution.log