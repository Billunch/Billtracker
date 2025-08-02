#!/bin/bash

# 創建新的 crontab 設定
cat > /tmp/new_crontab << 'EOF'
# 混合式法案追蹤系統 - 獨立模式
0 9 * * * cd /Users/billmini/Desktop/BillTracker-Cursor && python3 hybrid_bill_tracker.py --mode standalone >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
0 18 * * * cd /Users/billmini/Desktop/BillTracker-Cursor && python3 hybrid_bill_tracker.py --mode standalone >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
0 22 * * * cd /Users/billmini/Desktop/BillTracker-Cursor && python3 hybrid_bill_tracker.py --mode standalone >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1

# 清理已發送記錄（每5天）
0 2 */5 * * python3 /Users/billmini/Desktop/BillTracker-Cursor/clear_sent_bills.py >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
EOF

# 安裝新的 crontab
crontab /tmp/new_crontab

echo "Crontab 已更新，新增了日誌記錄功能"
echo "日誌檔案: /Users/billmini/Desktop/BillTracker-Cursor/cron.log"

# 清理臨時檔案
rm /tmp/new_crontab