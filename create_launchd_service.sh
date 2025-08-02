#!/bin/bash

# 創建 launchd 服務配置目錄
mkdir -p ~/Library/LaunchAgents

# 創建法案追蹤服務配置
cat > ~/Library/LaunchAgents/com.billtracker.schedule.plist << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.billtracker.schedule</string>
    
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/python3</string>
        <string>/Users/billmini/Desktop/BillTracker-Cursor/simple_tracker.py</string>
    </array>
    
    <key>StartCalendarInterval</key>
    <array>
        <dict>
            <key>Hour</key>
            <integer>9</integer>
            <key>Minute</key>
            <integer>0</integer>
        </dict>
        <dict>
            <key>Hour</key>
            <integer>18</integer>
            <key>Minute</key>
            <integer>0</integer>
        </dict>
        <dict>
            <key>Hour</key>
            <integer>22</integer>
            <key>Minute</key>
            <integer>0</integer>
        </dict>
    </array>
    
    <key>StandardOutPath</key>
    <string>/Users/billmini/Desktop/BillTracker-Cursor/launchd.log</string>
    
    <key>StandardErrorPath</key>
    <string>/Users/billmini/Desktop/BillTracker-Cursor/launchd_error.log</string>
    
    <key>WorkingDirectory</key>
    <string>/Users/billmini/Desktop/BillTracker-Cursor</string>
    
    <key>RunAtLoad</key>
    <false/>
</dict>
</plist>
EOF

# 載入服務
launchctl load ~/Library/LaunchAgents/com.billtracker.schedule.plist

echo "✅ LaunchD 服務已創建並載入"
echo "服務將在每天 9:00, 18:00, 22:00 自動執行"
echo "日誌檔案："
echo "  - 標準輸出: /Users/billmini/Desktop/BillTracker-Cursor/launchd.log"
echo "  - 錯誤輸出: /Users/billmini/Desktop/BillTracker-Cursor/launchd_error.log"
echo ""
echo "檢查服務狀態："
launchctl list | grep billtracker