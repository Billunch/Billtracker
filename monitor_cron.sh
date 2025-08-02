#!/bin/bash

echo "=== Cron 監控腳本 ==="
echo "當前時間: $(date)"
echo ""

echo "=== Crontab 設定 ==="
crontab -l
echo ""

echo "=== Cron 日誌 (最近10行) ==="
if [ -f "cron.log" ]; then
    tail -10 cron.log
else
    echo "cron.log 檔案不存在"
fi
echo ""

echo "=== 混合追蹤器日誌 (最近5行) ==="
if [ -f "hybrid_tracker.log" ]; then
    tail -5 hybrid_tracker.log
else
    echo "hybrid_tracker.log 檔案不存在"
fi
echo ""

echo "=== 已發送法案數量 ==="
if [ -f "sent_bills.txt" ]; then
    wc -l sent_bills.txt
else
    echo "sent_bills.txt 檔案不存在"
fi