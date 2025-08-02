# 混合式法案追蹤系統架構

## 🏗️ 架構概述

這個混合式架構結合了兩種運行模式的優點：
- **獨立模式（Standalone）**：節能，只在需要時執行
- **服務模式（Service）**：即時響應，提供 API 端點

## 📁 檔案結構

```
BillTracker-Cursor/
├── hybrid_bill_tracker.py    # 混合式核心程式
├── hybrid_manager.sh         # 管理腳本
├── app.py                   # 原始 Flask 服務（保留）
├── bill_checker_standalone.py # 原始獨立腳本（保留）
├── .env                     # 環境變數配置
├── sent_bills.txt           # 已發送法案記錄
└── hybrid_tracker.log       # 混合式系統日誌
```

## 🔄 運行模式

### 1. 獨立模式（推薦，節能）

**特點：**
- ✅ 節能：只在 cron 觸發時執行
- ✅ 穩定：減少服務依賴
- ✅ 簡單：直接執行，無需背景服務

**使用方式：**
```bash
# 立即執行一次檢查
./hybrid_manager.sh standalone

# 切換到獨立模式（會自動更新 crontab）
./hybrid_manager.sh switch-to-standalone
```

**Crontab 設定：**
```bash
0 9 * * * cd /Users/billmini/Desktop/BillTracker-Cursor && python3 hybrid_bill_tracker.py --mode standalone
0 18 * * * cd /Users/billmini/Desktop/BillTracker-Cursor && python3 hybrid_bill_tracker.py --mode standalone  
0 22 * * * cd /Users/billmini/Desktop/BillTracker-Cursor && python3 hybrid_bill_tracker.py --mode standalone
```

### 2. 服務模式（即時響應）

**特點：**
- ✅ 即時：提供 HTTP API 端點
- ✅ 靈活：可手動觸發
- ✅ 監控：提供狀態查詢 API
- ❌ 耗能：需要持續運行 Flask 服務

**使用方式：**
```bash
# 啟動服務
./hybrid_manager.sh start-service

# 切換到服務模式（會自動更新 crontab）
./hybrid_manager.sh switch-to-service

# 停止服務
./hybrid_manager.sh stop-service
```

**API 端點：**
- `GET /` - 服務狀態
- `GET /trigger` - 觸發法案檢查
- `GET /status` - 詳細系統狀態

## 🎛️ 管理命令

```bash
# 查看系統狀態
./hybrid_manager.sh status

# 查看即時日誌
./hybrid_manager.sh logs

# 測試服務觸發（僅服務模式）
./hybrid_manager.sh test

# 執行一次獨立檢查
./hybrid_manager.sh standalone
```

## ⚙️ 環境變數配置

在 `.env` 檔案中添加：
```env
# 現有配置
CONGRESS_API_KEY=your_api_key
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
OPENROUTER_API_KEY=your_openrouter_key

# 新增：等待通知功能
ENABLE_WAITING_NOTIFICATION=true
```

## 🔄 模式切換

### 從現有系統切換到混合式

1. **停止現有服務：**
```bash
./stop_billtracker.sh
```

2. **選擇運行模式：**

**選項 A：獨立模式（推薦）**
```bash
./hybrid_manager.sh switch-to-standalone
```

**選項 B：服務模式**
```bash
./hybrid_manager.sh switch-to-service
```

## 🆕 新功能

### 1. 等待通知
當沒有新法案時，系統會發送狀態通知，包含：
- 當前檢查時間
- 已發送法案統計
- 下次檢查時間
- 系統運行狀態

### 2. 統一日誌
所有操作都會記錄到 `hybrid_tracker.log`，包含：
- 時間戳記
- 日誌等級（INFO/WARNING/ERROR）
- 詳細訊息

### 3. 智能模式選擇
可以根據需求在兩種模式間自由切換，無需修改核心邏輯。

## 📊 性能比較

| 特性 | 獨立模式 | 服務模式 | 原始系統 |
|------|----------|----------|----------|
| 記憶體使用 | 低（僅執行時） | 中等（持續） | 中等（持續） |
| CPU 使用 | 低（僅執行時） | 低（待機時） | 低（待機時） |
| 啟動時間 | 快 | 中等 | 中等 |
| 即時響應 | ❌ | ✅ | ✅ |
| 穩定性 | 高 | 中等 | 中等 |
| 節能性 | 最佳 | 一般 | 一般 |

## 🔧 故障排除

### 常見問題

1. **權限問題：**
```bash
chmod +x hybrid_manager.sh
```

2. **端口衝突：**
```bash
# 檢查端口使用
lsof -i :10000

# 使用不同端口
python3 hybrid_bill_tracker.py --mode service --port 10001
```

3. **Crontab 問題：**
```bash
# 檢查 crontab
crontab -l

# 手動編輯
crontab -e
```

## 🎯 建議使用方式

**日常使用（推薦）：**
- 使用獨立模式，節能且穩定
- 定期檢查日誌確認運行狀況

**開發測試：**
- 使用服務模式，方便即時測試
- 利用 API 端點進行調試

**混合使用：**
- 平時使用獨立模式
- 需要即時檢查時臨時啟動服務模式