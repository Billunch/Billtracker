#!/bin/bash

# 獲取當前時間的下一分鐘
NEXT_MINUTE=$(date -v+1M "+%M %H * * *")

echo "設定測試任務在下一分鐘執行: $NEXT_MINUTE"

# 創建測試 crontab（包含原有任務）
cat > /tmp/flask_test_crontab << EOF
# 原本的 Flask 方案 - 呼叫 HTTP 端點
0 9 * * * curl -s http://localhost:10000/trigger >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
0 18 * * * curl -s http://localhost:10000/trigger >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
0 22 * * * curl -s http://localhost:10000/trigger >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
0 2 */5 * * python3 /Users/billmini/Desktop/BillTracker-Cursor/clear_sent_bills.py >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1

# Flask 測試任務
$NEXT_MINUTE curl -s http://localhost:10000/trigger >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
EOF

# 安裝測試 crontab
crontab /tmp/flask_test_crontab

echo "Flask 測試任務已設定"
echo "將測試 cron 呼叫 Flask /trigger 端點"
echo "請等待約90秒後檢查結果"

rm /tmp/flask_test_crontab