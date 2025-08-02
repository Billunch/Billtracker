#!/bin/bash

# 混合式法案追蹤系統管理腳本

SCRIPT_DIR="/Users/billmini/Desktop/BillTracker-Cursor"
PYTHON_SCRIPT="hybrid_bill_tracker.py"
PID_FILE="hybrid_tracker.pid"
LOG_FILE="hybrid_tracker.log"

cd "$SCRIPT_DIR"

case "$1" in
    "standalone")
        echo "=== 執行獨立模式檢查 ==="
        python3 "$PYTHON_SCRIPT" --mode standalone
        ;;
    
    "start-service")
        echo "=== 啟動服務模式 ==="
        if [ -f "$PID_FILE" ]; then
            PID=$(cat "$PID_FILE")
            if kill -0 "$PID" 2>/dev/null; then
                echo "服務已在運行中 (PID: $PID)"
                exit 1
            fi
        fi
        
        nohup python3 "$PYTHON_SCRIPT" --mode service > "$LOG_FILE" 2>&1 &
        echo $! > "$PID_FILE"
        echo "服務已啟動 (PID: $!)"
        echo "日誌檔案: $LOG_FILE"
        ;;
    
    "stop-service")
        echo "=== 停止服務模式 ==="
        if [ -f "$PID_FILE" ]; then
            PID=$(cat "$PID_FILE")
            if kill -0 "$PID" 2>/dev/null; then
                kill "$PID"
                echo "服務已停止 (PID: $PID)"
                rm "$PID_FILE"
            else
                echo "服務未運行"
                rm "$PID_FILE"
            fi
        else
            echo "找不到 PID 檔案，嘗試強制停止..."
            pkill -f "python.*$PYTHON_SCRIPT"
            echo "完成"
        fi
        ;;
    
    "status")
        echo "=== 系統狀態 ==="
        if [ -f "$PID_FILE" ]; then
            PID=$(cat "$PID_FILE")
            if kill -0 "$PID" 2>/dev/null; then
                echo "✅ 服務運行中 (PID: $PID)"
                echo "📊 狀態檢查："
                curl -s http://localhost:10000/status | python3 -m json.tool 2>/dev/null || echo "無法連接到服務"
            else
                echo "❌ 服務未運行（PID 檔案存在但進程不存在）"
                rm "$PID_FILE"
            fi
        else
            echo "❌ 服務未運行"
        fi
        
        echo ""
        echo "📝 最近日誌："
        if [ -f "$LOG_FILE" ]; then
            tail -5 "$LOG_FILE"
        else
            echo "找不到日誌檔案"
        fi
        ;;
    
    "logs")
        echo "=== 查看日誌 ==="
        if [ -f "$LOG_FILE" ]; then
            tail -f "$LOG_FILE"
        else
            echo "找不到日誌檔案"
        fi
        ;;
    
    "test")
        echo "=== 測試觸發 ==="
        curl -X GET http://localhost:10000/trigger
        echo ""
        ;;
    
    "switch-to-standalone")
        echo "=== 切換到獨立模式 ==="
        # 停止服務
        if [ -f "$PID_FILE" ]; then
            PID=$(cat "$PID_FILE")
            if kill -0 "$PID" 2>/dev/null; then
                kill "$PID"
                echo "已停止服務模式 (PID: $PID)"
                rm "$PID_FILE"
            fi
        fi
        
        # 更新 crontab
        echo "更新 crontab 為獨立模式..."
        (crontab -l | grep -v "curl.*trigger" | grep -v "hybrid_bill_tracker.py") 2>/dev/null
        (crontab -l | grep -v "curl.*trigger" | grep -v "hybrid_bill_tracker.py"; echo "0 9 * * * cd $SCRIPT_DIR && python3 $PYTHON_SCRIPT --mode standalone") | crontab -
        (crontab -l | grep -v "clear_sent_bills.py"; echo "0 2 */5 * * python3 $SCRIPT_DIR/clear_sent_bills.py") | crontab -
        
        echo "✅ 已切換到獨立模式"
        echo "📅 Crontab 設定："
        crontab -l | grep -E "(hybrid_bill_tracker|clear_sent_bills)"
        ;;
    
    "switch-to-service")
        echo "=== 切換到服務模式 ==="
        # 啟動服務
        if [ ! -f "$PID_FILE" ] || ! kill -0 $(cat "$PID_FILE") 2>/dev/null; then
            nohup python3 "$PYTHON_SCRIPT" --mode service > "$LOG_FILE" 2>&1 &
            echo $! > "$PID_FILE"
            echo "已啟動服務模式 (PID: $!)"
        fi
        
        # 更新 crontab
        echo "更新 crontab 為服務模式..."
        (crontab -l | grep -v "hybrid_bill_tracker.py") 2>/dev/null
        (crontab -l | grep -v "hybrid_bill_tracker.py"; echo "0 9 * * * curl http://localhost:10000/trigger") | crontab -
        (crontab -l | grep -v "18.*trigger"; echo "0 18 * * * curl http://localhost:10000/trigger") | crontab -
        (crontab -l | grep -v "22.*trigger"; echo "0 22 * * * curl http://localhost:10000/trigger") | crontab -
        
        echo "✅ 已切換到服務模式"
        echo "📅 Crontab 設定："
        crontab -l | grep -E "(trigger|clear_sent_bills)"
        ;;
    
    *)
        echo "混合式法案追蹤系統管理工具"
        echo ""
        echo "使用方式: $0 [命令]"
        echo ""
        echo "命令："
        echo "  standalone           執行一次獨立檢查"
        echo "  start-service        啟動服務模式"
        echo "  stop-service         停止服務模式"
        echo "  status              查看系統狀態"
        echo "  logs                查看即時日誌"
        echo "  test                測試服務觸發"
        echo "  switch-to-standalone 切換到獨立模式（更新 crontab）"
        echo "  switch-to-service    切換到服務模式（更新 crontab）"
        echo ""
        echo "範例："
        echo "  $0 standalone        # 立即執行一次檢查"
        echo "  $0 start-service     # 啟動 Flask 服務"
        echo "  $0 switch-to-standalone  # 切換到節能的獨立模式"
        ;;
esac