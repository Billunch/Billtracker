#!/usr/bin/env python3
"""
混合式法案追蹤系統
- 支援獨立執行（節能模式）
- 支援 Flask 服務模式（即時觸發）
- 智能選擇運行模式
"""

import requests
import os
import json
import time
import sys
import argparse
from flask import Flask, request, jsonify
from dotenv import load_dotenv
import re
import threading
from datetime import datetime

load_dotenv()

# 配置
CONGRESS_API_KEY = os.environ.get("CONGRESS_API_KEY")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")
SENT_BILLS_FILE = "sent_bills.txt"
ENABLE_WAITING_NOTIFICATION = os.environ.get("ENABLE_WAITING_NOTIFICATION", "true").lower() == "true"

# Flask 應用程式（僅在服務模式時使用）
app = Flask(__name__)

class BillTracker:
    """法案追蹤核心類別"""
    
    def __init__(self):
        self.sent_bills_lock = threading.Lock()
    
    def log_message(self, message, level="INFO"):
        """統一的日誌記錄"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] [{level}] {message}"
        print(log_entry)
        
        # 寫入日誌檔案
        with open("hybrid_tracker.log", "a", encoding="utf-8") as f:
            f.write(log_entry + "\n")
    
    def load_sent_bills(self):
        """載入已發送法案記錄"""
        if not os.path.exists(SENT_BILLS_FILE):
            return set()
        with open(SENT_BILLS_FILE, "r") as f:
            return set(line.strip() for line in f if line.strip())
    
    def save_sent_bill(self, bill_key):
        """儲存已發送法案記錄"""
        with self.sent_bills_lock:
            with open(SENT_BILLS_FILE, "a") as f:
                f.write(bill_key + "\n")
    
    def get_bill_key(self, bill):
        """生成法案唯一識別碼"""
        return f"{bill.get('congress','')}-{bill.get('type','')}-{bill.get('number','')}"
    
    def is_truly_enacted(self, bill):
        """檢查法案是否真正成為法律"""
        latest_action = bill.get("latestAction", {}).get("text", "").lower()
        bill_type = bill.get("type", "").upper()
        
        enacted_keywords = [
            "became public law",
            "signed by president",
            "became law",
            "public law no.",
            "enrolled bill signed"
        ]
        
        for keyword in enacted_keywords:
            if keyword in latest_action:
                self.log_message(f"✅ Truly enacted: {self.get_bill_key(bill)} - {keyword}")
                return True
        
        if bill_type in ["HRES", "SRES", "HCONRES", "SCONRES"]:
            if ("agreed to" in latest_action and 
                ("senate" in latest_action or "house" in latest_action)):
                self.log_message(f"✅ Resolution passed: {self.get_bill_key(bill)} - resolution agreed")
                return True
        
        return False
    
    def fetch_latest_enacted_laws(self):
        """抓取最新的已成法法案"""
        url = "https://api.congress.gov/v3/bill"
        params = {
            "api_key": CONGRESS_API_KEY,
            "congress": "119",
            "billType": "hr,s,jres,hres,sres,hconres,sconres",
            "sort": "latestActionDate:desc",
            "limit": 20
        }
        
        try:
            self.log_message("正在從 Congress API 抓取法案資料...")
            resp = requests.get(url, params=params, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            bills = data.get("bills", [])
            
            truly_enacted_bills = []
            for bill in bills:
                if self.is_truly_enacted(bill):
                    truly_enacted_bills.append(bill)
            
            self.log_message(f"找到 {len(truly_enacted_bills)} 個已成法法案")
            return truly_enacted_bills[:5]
        except Exception as e:
            self.log_message(f"❌ 抓取法案失敗: {str(e)}", "ERROR")
            return []
    
    def summarize_and_translate(self, text):
        """使用 AI 進行摘要和翻譯"""
        api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
        if not api_key:
            self.log_message("⚠️ 找不到 OPENROUTER_API_KEY", "WARNING")
            return "(AI摘要失敗: 未設定 API 金鑰)", "(無法分析產業影響)"
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        data = {
            "model": "deepseek/deepseek-chat-v3-0324:free",
            "messages": [
                {
                    "role": "user",
                    "content": f"""請分析以下美國國會法案，提供兩個部分的回答：

1. 法案中文摘要（400-500字）：
   - 詳細說明法案的主要內容和條款
   - 包含預算金額、時間範圍、具體措施
   - 說明法案的背景和目的

2. 產業影響分析：
   - 列出可能受到正面或負面影響的產業
   - 提及相關的美國上市公司股票代碼（如果適用）
   - 分析對股市的潛在影響

請用以下格式回答：
摘要：[詳細摘要內容]

產業影響：[產業分析內容]

法案內容：{text}"""
                }
            ]
        }
        
        try:
            resp = requests.post("https://openrouter.ai/api/v1/chat/completions", 
                               headers=headers, json=data, timeout=60)
            
            # 檢查 HTTP 狀態
            if resp.status_code != 200:
                self.log_message(f"❌ AI API HTTP 錯誤: {resp.status_code}", "ERROR")
                self.log_message(f"回應內容: {resp.text}", "ERROR")
                return "(AI摘要失敗: HTTP錯誤)", "(無法分析產業影響)"
            
            result = resp.json()
            
            # 詳細檢查回應結構
            if "choices" not in result:
                self.log_message(f"❌ AI API 回應缺少 choices 欄位", "ERROR")
                self.log_message(f"可用欄位: {list(result.keys())}", "ERROR")
                return "(AI摘要失敗: 回應格式錯誤)", "(無法分析產業影響)"
            
            if not result["choices"]:
                self.log_message(f"❌ AI API choices 陣列為空", "ERROR")
                return "(AI摘要失敗: 空回應)", "(無法分析產業影響)"
            
            if "message" not in result["choices"][0]:
                self.log_message(f"❌ AI API 回應缺少 message 欄位", "ERROR")
                return "(AI摘要失敗: 訊息格式錯誤)", "(無法分析產業影響)"
            
            if "content" not in result["choices"][0]["message"]:
                self.log_message(f"❌ AI API 回應缺少 content 欄位", "ERROR")
                return "(AI摘要失敗: 內容格式錯誤)", "(無法分析產業影響)"
            
            ai_content = result["choices"][0]["message"]["content"].strip()
            
            # 更靈活的內容分割邏輯
            if "產業影響：" in ai_content:
                parts = ai_content.split("產業影響：")
                summary = parts[0].replace("摘要：", "").replace("### 摘要", "").strip()
                industry_impact = parts[1].strip()
            elif "產業影響" in ai_content and "：" in ai_content:
                # 處理其他可能的格式
                parts = ai_content.split("產業影響")
                summary = parts[0].replace("摘要：", "").replace("### 摘要", "").strip()
                industry_impact = parts[1].replace("：", "").strip()
            else:
                # 如果沒有找到分隔符，嘗試其他方式分割
                summary = ai_content.replace("摘要：", "").replace("### 摘要", "").strip()
                
                # 嘗試找到產業相關內容
                if "產業" in ai_content or "股市" in ai_content or "公司" in ai_content:
                    # 簡單的啟發式分割
                    lines = ai_content.split('\n')
                    summary_lines = []
                    impact_lines = []
                    found_impact = False
                    
                    for line in lines:
                        if any(keyword in line for keyword in ["產業", "股市", "公司", "影響"]) and not found_impact:
                            found_impact = True
                        
                        if found_impact:
                            impact_lines.append(line)
                        else:
                            summary_lines.append(line)
                    
                    if impact_lines:
                        summary = '\n'.join(summary_lines).replace("摘要：", "").replace("### 摘要", "").strip()
                        industry_impact = '\n'.join(impact_lines).strip()
                    else:
                        industry_impact = "(無法分析產業影響)"
                else:
                    industry_impact = "(無法分析產業影響)"
            
            # 清理格式
            summary = re.sub(r'\*\*.*?\*\*', '', summary)
            summary = re.sub(r'【.*?】', '', summary)
            summary = re.sub(r'##.*?\n', '', summary)
            summary = re.sub(r'\n+', '\n', summary).strip()
            
            industry_impact = re.sub(r'\*\*.*?\*\*', '', industry_impact)
            industry_impact = re.sub(r'【.*?】', '', industry_impact)
            industry_impact = re.sub(r'##.*?\n', '', industry_impact)
            industry_impact = re.sub(r'\n+', '\n', industry_impact).strip()
            
            return summary, industry_impact
        except Exception as e:
            self.log_message(f"❌ AI摘要錯誤: {str(e)}", "ERROR")
            return "(AI摘要失敗)", "(無法分析產業影響)"
    
    def get_congress_gov_url(self, bill):
        """生成 Congress.gov 連結"""
        congress = bill.get("congress")
        bill_type = bill.get("type")
        bill_number = bill.get("number")
        bill_type_map = {
            "HR": "house-bill",
            "S": "senate-bill",
            "JRES": "joint-resolution",
            "HRES": "house-resolution",
            "SRES": "senate-resolution",
            "HCONRES": "house-concurrent-resolution",
            "SCONRES": "senate-concurrent-resolution"
        }
        bill_type_str = bill_type_map.get(bill_type.upper(), bill_type.lower()) if bill_type else None

        if congress and bill_type_str and bill_number:
            return f"https://www.congress.gov/bill/{congress}th-congress/{bill_type_str}/{bill_number}"
        return "https://www.congress.gov"
    
    def send_telegram_message(self, text):
        """發送 Telegram 訊息"""
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {
            "chat_id": TELEGRAM_CHAT_ID,
            "text": text,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True
        }
        
        try:
            resp = requests.post(url, data=payload, timeout=30)
            if resp.status_code == 200:
                self.log_message("✅ Telegram 訊息發送成功")
                return True
            else:
                self.log_message(f"❌ Telegram 發送失敗: {resp.status_code}", "ERROR")
                return False
        except Exception as e:
            self.log_message(f"❌ Telegram 發送錯誤: {str(e)}", "ERROR")
            return False
    
    def send_waiting_notification(self):
        """發送等待狀態通知"""
        if not ENABLE_WAITING_NOTIFICATION:
            self.log_message("等待通知已停用")
            return False
        
        sent_bills = self.load_sent_bills()
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # 計算下次檢查時間（簡化版本）
        next_times = ["09:00", "18:00", "22:00"]
        current_hour = datetime.now().hour
        next_check = "明天 09:00"
        for time_str in next_times:
            hour = int(time_str.split(":")[0])
            if hour > current_hour:
                next_check = f"今天 {time_str}"
                break
        
        msg = f"""⏳ *系統狀態通知*

🕐 *檢查時間*
{current_time}

📊 *監控狀態*
• 目前監控：第119屆國會
• 已發送法案：{len(sent_bills)} 個
• 系統狀態：正常運行中

⏰ *下次檢查*
{next_check}

💡 *說明*
目前沒有新的已成法法案，系統將持續監控中...

━━━━━━━━━━━━━━━━━━━━"""
        
        if self.send_telegram_message(msg):
            self.log_message("✅ 等待狀態通知發送成功")
            return True
        else:
            self.log_message("❌ 等待狀態通知發送失敗", "ERROR")
            return False
    
    def check_and_notify(self):
        """核心檢查和通知邏輯"""
        self.log_message("=== 開始檢查法案 ===")
        
        try:
            # 載入已發送記錄
            sent_bills = self.load_sent_bills()
            self.log_message(f"已發送法案數量: {len(sent_bills)}")
            
            # 抓取最新法案
            bills = self.fetch_latest_enacted_laws()
            
            if not bills:
                self.log_message("沒有找到符合條件的法案")
                self.send_waiting_notification()
                return {"status": "ok", "message": "0 new laws sent, waiting notification sent!"}
            
            # 檢查新法案
            new_bills = []
            for bill in bills:
                bill_key = self.get_bill_key(bill)
                if bill_key in sent_bills:
                    self.log_message(f"已發送過: {bill_key}")
                    continue
                self.log_message(f"發現新法案: {bill_key}")
                new_bills.append(bill)
            
            if not new_bills:
                self.log_message("沒有新的法案需要推送")
                self.send_waiting_notification()
                return {"status": "ok", "message": "0 new laws sent, waiting notification sent!"}
            
            # 發送新法案
            success_count = 0
            for bill in new_bills:
                title = bill.get("title", "(No Title)")
                summary = bill.get("summary", "")
                latest_action = bill.get("latestAction", {}).get("text", "")
                
                self.log_message(f"正在處理: {self.get_bill_key(bill)}")
                
                # AI 摘要
                zh_summary, industry_impact = self.summarize_and_translate(summary if summary else title)
                url = self.get_congress_gov_url(bill)
                
                # 組成訊息
                msg = f"""🏛️ *美國國會新法律*

📋 *法案名稱*
{title}

⚖️ *法案狀態*
{latest_action}

🔗 *詳細資訊*
{url}

📝 *法案摘要*
{zh_summary if zh_summary else '(無法取得摘要)'}

📈 *產業影響分析*
{industry_impact if industry_impact else '(無法分析產業影響)'}

━━━━━━━━━━━━━━━━━━━━"""
                
                # 發送訊息
                if self.send_telegram_message(msg):
                    self.save_sent_bill(self.get_bill_key(bill))
                    self.log_message(f"✅ 成功推送: {self.get_bill_key(bill)}")
                    success_count += 1
                else:
                    self.log_message(f"❌ 推送失敗: {self.get_bill_key(bill)}", "ERROR")
                
                # 間隔避免太快
                time.sleep(2)
            
            self.log_message(f"=== 完成！共推送 {success_count} 個法案 ===")
            return {"status": "ok", "message": f"{success_count} new laws sent!"}
            
        except Exception as e:
            self.log_message(f"❌ 執行錯誤: {str(e)}", "ERROR")
            return {"status": "error", "message": str(e)}

# 全域追蹤器實例
tracker = BillTracker()

# Flask 路由（服務模式）
@app.route("/")
def index():
    return "Hybrid US Congress Law Notifier is running!"

@app.route("/trigger", methods=["POST", "GET"])
def trigger():
    result = tracker.check_and_notify()
    if result["status"] == "error":
        return jsonify(result), 500
    return jsonify(result)

@app.route("/status")
def status():
    sent_bills = tracker.load_sent_bills()
    return jsonify({
        "status": "running",
        "sent_bills_count": len(sent_bills),
        "waiting_notification_enabled": ENABLE_WAITING_NOTIFICATION,
        "timestamp": datetime.now().isoformat()
    })

def run_standalone():
    """獨立模式執行"""
    result = tracker.check_and_notify()
    if result["status"] == "error":
        sys.exit(1)

def run_service(host="0.0.0.0", port=10000):
    """服務模式執行"""
    tracker.log_message("=== 混合式追蹤器啟動（服務模式）===")
    app.run(host=host, port=port)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="混合式法案追蹤系統")
    parser.add_argument("--mode", choices=["standalone", "service"], default="standalone",
                       help="運行模式：standalone（獨立執行）或 service（Flask 服務）")
    parser.add_argument("--host", default="0.0.0.0", help="服務模式的主機地址")
    parser.add_argument("--port", type=int, default=10000, help="服務模式的端口")
    
    args = parser.parse_args()
    
    if args.mode == "standalone":
        run_standalone()
    else:
        run_service(args.host, args.port)