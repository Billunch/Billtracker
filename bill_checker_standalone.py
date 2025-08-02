#!/usr/bin/env python3
"""
獨立的法案檢查腳本 - 節能版本
只在需要時執行，不需要持續運行 Flask 服務
"""

import requests
import os
import json
import time
import sys
from dotenv import load_dotenv
import re

load_dotenv()

CONGRESS_API_KEY = os.environ.get("CONGRESS_API_KEY")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")
SENT_BILLS_FILE = "sent_bills.txt"
BILLS_RAW_FILE = "bills_raw.json"
BILLS_RAW_TTL = 5 * 24 * 60 * 60  # 5天

def log_message(message):
    """記錄日誌訊息"""
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {message}")
    
    # 也寫入日誌檔案
    with open("bill_checker.log", "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] {message}\n")

def load_sent_bills():
    if not os.path.exists(SENT_BILLS_FILE):
        return set()
    with open(SENT_BILLS_FILE, "r") as f:
        return set(line.strip() for line in f if line.strip())

def save_sent_bill(bill_key):
    with open(SENT_BILLS_FILE, "a") as f:
        f.write(bill_key + "\n")

def get_bill_key(bill):
    return f"{bill.get('congress','')}-{bill.get('type','')}-{bill.get('number','')}"

def is_truly_enacted(bill):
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
            log_message(f"✅ Truly enacted: {get_bill_key(bill)} - {keyword}")
            return True
    
    if bill_type in ["HRES", "SRES", "HCONRES", "SCONRES"]:
        if ("agreed to" in latest_action and 
            ("senate" in latest_action or "house" in latest_action)):
            log_message(f"✅ Resolution passed: {get_bill_key(bill)} - resolution agreed")
            return True
    
    return False

def fetch_latest_enacted_laws():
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
        resp = requests.get(url, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        bills = data.get("bills", [])
        
        truly_enacted_bills = []
        for bill in bills:
            if is_truly_enacted(bill):
                truly_enacted_bills.append(bill)
        
        return truly_enacted_bills[:5]
    except Exception as e:
        log_message(f"❌ 抓取法案失敗: {str(e)}")
        return []

def summarize_and_translate(text):
    """使用 AI 進行摘要和翻譯"""
    api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        log_message("⚠️ 找不到 OPENROUTER_API_KEY")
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
        result = resp.json()
        ai_content = result["choices"][0]["message"]["content"].strip()
        
        if "產業影響：" in ai_content:
            parts = ai_content.split("產業影響：")
            summary = parts[0].replace("摘要：", "").strip()
            industry_impact = parts[1].strip()
        else:
            summary = ai_content.replace("摘要：", "").strip()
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
        log_message(f"❌ AI摘要錯誤: {str(e)}")
        return "(AI摘要失敗)", "(無法分析產業影響)"

def get_congress_gov_url(bill):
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

def send_telegram_message(text):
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
            log_message("✅ Telegram 訊息發送成功")
            return True
        else:
            log_message(f"❌ Telegram 發送失敗: {resp.status_code}")
            return False
    except Exception as e:
        log_message(f"❌ Telegram 發送錯誤: {str(e)}")
        return False

def main():
    """主要執行函數"""
    log_message("=== 開始檢查法案 ===")
    
    try:
        # 載入已發送記錄
        sent_bills = load_sent_bills()
        log_message(f"已發送法案數量: {len(sent_bills)}")
        
        # 抓取最新法案
        bills = fetch_latest_enacted_laws()
        log_message(f"找到 {len(bills)} 個已成法法案")
        
        if not bills:
            log_message("沒有找到符合條件的法案")
            return
        
        # 檢查新法案
        new_bills = []
        for bill in bills:
            bill_key = get_bill_key(bill)
            if bill_key in sent_bills:
                log_message(f"已發送過: {bill_key}")
                continue
            log_message(f"發現新法案: {bill_key}")
            new_bills.append(bill)
        
        if not new_bills:
            log_message("沒有新的法案需要推送")
            return
        
        # 發送新法案
        for bill in new_bills:
            title = bill.get("title", "(No Title)")
            summary = bill.get("summary", "")
            latest_action = bill.get("latestAction", {}).get("text", "")
            
            log_message(f"正在處理: {get_bill_key(bill)}")
            
            # AI 摘要
            zh_summary, industry_impact = summarize_and_translate(summary if summary else title)
            url = get_congress_gov_url(bill)
            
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
            if send_telegram_message(msg):
                save_sent_bill(get_bill_key(bill))
                log_message(f"✅ 成功推送: {get_bill_key(bill)}")
            else:
                log_message(f"❌ 推送失敗: {get_bill_key(bill)}")
            
            # 間隔避免太快
            time.sleep(2)
        
        log_message(f"=== 完成！共推送 {len(new_bills)} 個法案 ===")
        
    except Exception as e:
        log_message(f"❌ 執行錯誤: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()