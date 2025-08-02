#!/bin/bash

# 獲取當前時間的下一分鐘
NEXT_MINUTE=$(date -v+1M "+%M %H * * *")

echo "設定測試任務在下一分鐘執行: $NEXT_MINUTE"

# 創建測試 crontab（包含原有任務）
cat > /tmp/test_crontab << EOF
# 混合式法案追蹤系統 - 使用腳本執行
0 9 * * * /Users/billmini/Desktop/BillTracker-Cursor/run_tracker.sh >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
0 18 * * * /Users/billmini/Desktop/BillTracker-Cursor/run_tracker.sh >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
0 22 * * * /Users/billmini/Desktop/BillTracker-Cursor/run_tracker.sh >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
0 2 */5 * * /usr/bin/python3 /Users/billmini/Desktop/BillTracker-Cursor/clear_sent_bills.py >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1

# 測試任務
$NEXT_MINUTE /Users/billmini/Desktop/BillTracker-Cursor/run_tracker.sh >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
EOF

# 安裝測試 crontab
crontab /tmp/test_crontab

echo "測試任務已設定，將在下一分鐘執行完整的法案檢查"
echo "請等待約2分鐘後檢查 cron.log 檔案"

rm /tmp/test_crontab