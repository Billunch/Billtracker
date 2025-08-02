#!/bin/bash

# 創建最終的 crontab 設定
cat > /tmp/final_crontab << 'EOF'
# 混合式法案追蹤系統 - 使用簡化版追蹤器
0 9 * * * /usr/bin/python3 /Users/billmini/Desktop/BillTracker-Cursor/simple_tracker.py >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
0 18 * * * /usr/bin/python3 /Users/billmini/Desktop/BillTracker-Cursor/simple_tracker.py >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
0 22 * * * /usr/bin/python3 /Users/billmini/Desktop/BillTracker-Cursor/simple_tracker.py >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1

# 清理已發送記錄（每5天）
0 2 */5 * * /usr/bin/python3 /Users/billmini/Desktop/BillTracker-Cursor/clear_sent_bills.py >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
EOF

# 安裝最終的 crontab
crontab /tmp/final_crontab

echo "✅ Crontab 已更新為最終版本"
echo "使用簡化版追蹤器，應該可以解決所有權限問題"

# 清理臨時檔案
rm /tmp/final_crontab

# 顯示新的 crontab
echo ""
echo "最終的 crontab 設定："
crontab -l