#!/bin/bash

# 創建原本的 crontab 設定
cat > /tmp/original_crontab << 'EOF'
# 原本的 Flask 方案 - 呼叫 HTTP 端點
0 9 * * * curl -s http://localhost:10000/trigger >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
0 18 * * * curl -s http://localhost:10000/trigger >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
0 22 * * * curl -s http://localhost:10000/trigger >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1

# 清理已發送記錄（每5天）
0 2 */5 * * python3 /Users/billmini/Desktop/BillTracker-Cursor/clear_sent_bills.py >> /Users/billmini/Desktop/BillTracker-Cursor/cron.log 2>&1
EOF

# 安裝原本的 crontab
crontab /tmp/original_crontab

echo "✅ 已恢復原本的 Flask + Cron 方案"
echo "Flask 應用程式運行在 http://localhost:10000"
echo "Cron 會定時呼叫 /trigger 端點"

# 清理臨時檔案
rm /tmp/original_crontab

# 顯示新的 crontab
echo ""
echo "恢復的 crontab 設定："
crontab -l