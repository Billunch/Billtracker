#!/bin/bash

# 獲取當前時間的下一分鐘
NEXT_MINUTE=$(date -v+1M "+%M %H * * *")

echo "設定最終測試任務在下一分鐘執行: $NEXT_MINUTE"

# 創建測試 crontab（包含原有任務）
cat > /tmp/final_test_crontab << EOF
# 混合式法案追蹤系統 - 使用簡化版追蹤器
0 9 * * * /usr/bin/python3 /Users/billmini/Desktop/BillTracker-Cursor/simple_tracker.py >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
0 18 * * * /usr/bin/python3 /Users/billmini/Desktop/BillTracker-Cursor/simple_tracker.py >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
0 22 * * * /usr/bin/python3 /Users/billmini/Desktop/BillTracker-Cursor/simple_tracker.py >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
0 2 */5 * * /usr/bin/python3 /Users/billmini/Desktop/BillTracker-Cursor/clear_sent_bills.py >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1

# 最終測試任務
$NEXT_MINUTE /usr/bin/python3 /Users/billmini/Desktop/BillTracker-Cursor/simple_tracker.py >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
EOF

# 安裝測試 crontab
crontab /tmp/final_test_crontab

echo "最終測試任務已設定"
echo "請等待約2分鐘後檢查結果"

rm /tmp/final_test_crontab