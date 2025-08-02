#!/bin/bash

# 獲取當前時間的下一分鐘
NEXT_MINUTE=$(date -v+1M "+%M %H * * *")

echo "設定測試 cron 任務在下一分鐘執行: $NEXT_MINUTE"

# 創建臨時 crontab
cat > /tmp/test_crontab << EOF
# 原有的任務
0 9 * * * cd /Users/billmini/Desktop/BillTracker-Cursor && python3 hybrid_bill_tracker.py --mode standalone >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
0 18 * * * cd /Users/billmini/Desktop/BillTracker-Cursor && python3 hybrid_bill_tracker.py --mode standalone >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
0 22 * * * cd /Users/billmini/Desktop/BillTracker-Cursor && python3 hybrid_bill_tracker.py --mode standalone >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
0 2 */5 * * python3 /Users/billmini/Desktop/BillTracker-Cursor/clear_sent_bills.py >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1

# 測試任務
$NEXT_MINUTE echo "Cron test at \$(date)" >> /Users/billmini/Desktop/BillTracker-Cursor/cron_test.log
EOF

# 安裝測試 crontab
crontab /tmp/test_crontab

echo "測試 cron 任務已設定，請等待一分鐘後檢查 cron_test.log"
echo "如果檔案出現，表示 cron 正常運作"

rm /tmp/test_crontab