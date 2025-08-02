#!/bin/bash

# 創建新的 crontab 設定
cat > /tmp/fixed_crontab << 'EOF'
# 混合式法案追蹤系統 - 使用腳本執行
0 9 * * * /Users/billmini/Desktop/BillTracker-Cursor/run_tracker.sh >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
0 18 * * * /Users/billmini/Desktop/BillTracker-Cursor/run_tracker.sh >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
0 22 * * * /Users/billmini/Desktop/BillTracker-Cursor/run_tracker.sh >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1

# 清理已發送記錄（每5天）
0 2 */5 * * /usr/bin/python3 /Users/billmini/Desktop/BillTracker-Cursor/clear_sent_bills.py >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
EOF

# 安裝新的 crontab
crontab /tmp/fixed_crontab

echo "Crontab 已更新為使用腳本執行"
echo "新的執行方式應該可以解決權限問題"

# 清理臨時檔案
rm /tmp/fixed_crontab

# 顯示新的 crontab
echo ""
echo "新的 crontab 設定："
crontab -l