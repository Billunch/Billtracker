#!/bin/bash

echo "🏛️ === 美國國會法案追蹤系統狀態 ==="
echo "檢查時間: $(date)"
echo ""

echo "📱 === Flask 應用程式狀態 ==="
if curl -s http://localhost:10000/ > /dev/null; then
    echo "✅ Flask 應用程式正常運行"
    echo "   URL: http://localhost:10000"
    if [ -f billtracker.pid ]; then
        PID=$(cat billtracker.pid)
        echo "   PID: $PID"
    fi
else
    echo "❌ Flask 應用程式未運行"
fi
echo ""

echo "⏰ === Crontab 設定 ==="
echo "定時任務："
crontab -l | grep -v "^#" | grep -v "^$"
echo ""

echo "🧪 === 功能測試 ==="
echo "測試 /trigger 端點："
RESPONSE=$(curl -s http://localhost:10000/trigger)
echo "回應: $RESPONSE"
echo ""

echo "📊 === 統計資訊 ==="
if [ -f sent_bills.txt ]; then
    BILL_COUNT=$(wc -l < sent_bills.txt)
    echo "已發送法案數量: $BILL_COUNT"
    echo "最近發送的法案:"
    tail -3 sent_bills.txt | sed 's/^/  - /'
else
    echo "尚未發送任何法案"
fi
echo ""

echo "📝 === 最近日誌 ==="
if [ -f app.log ]; then
    echo "App 日誌 (最近3行):"
    tail -3 app.log | sed 's/^/  /'
fi

if [ -f cron.log ] && [ -s cron.log ]; then
    echo "Cron 日誌 (最近3行):"
    tail -3 cron.log | sed 's/^/  /'
else
    echo "Cron 日誌: 無內容（正常）"
fi
echo ""

echo "🔄 === 下次執行時間 ==="
echo "下次自動檢查："
echo "  - 今天下午 6:00 (18:00)"
echo "  - 今天晚上 10:00 (22:00)" 
echo "  - 明天上午 9:00"
echo ""

echo "✅ === 系統狀態總結 ==="
if curl -s http://localhost:10000/ > /dev/null; then
    echo "🟢 系統正常運行，會自動推送新法案通知"
else
    echo "🔴 系統異常，需要重新啟動"
fi