#!/usr/bin/env python3
"""
手動推送近3篇法案的腳本
"""

import requests
import os
import json
import time
from dotenv import load_dotenv

load_dotenv()

CONGRESS_API_KEY = os.environ.get("CONGRESS_API_KEY")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

def is_truly_enacted(bill):
    """檢查法案是否真正成為法律"""
    latest_action = bill.get("latestAction", {}).get("text", "").lower()
    bill_type = bill.get("type", "").upper()
    
    # 真正成為法律的關鍵字
    enacted_keywords = [
        "became public law",
        "signed by president",
        "became law",
        "public law no.",
        "enrolled bill signed"
    ]
    
    # 檢查是否包含成法關鍵字
    for keyword in enacted_keywords:
        if keyword in latest_action:
            print(f"✅ Truly enacted: {get_bill_key(bill)} - {keyword}")
            return True
    
    # 對於決議案（HRES, SRES, HCONRES, SCONRES），通過即可
    if bill_type in ["HRES", "SRES", "HCONRES", "SCONRES"]:
        if ("agreed to" in latest_action and 
            ("senate" in latest_action or "house" in latest_action)):
            print(f"✅ Resolution passed: {get_bill_key(bill)} - resolution agreed")
            return True
    
    return False

def get_bill_key(bill):
    return f"{bill.get('congress','')}-{bill.get('type','')}-{bill.get('number','')}"

def fetch_latest_enacted_laws():
    """抓取最新的已成法法案"""
    url = "https://api.congress.gov/v3/bill"
    params = {
        "api_key": CONGRESS_API_KEY,
        "congress": "119",
        "billType": "hr,s,jres,hres,sres,hconres,sconres",
        "sort": "latestActionDate:desc",
        "limit": 50  # 增加數量以便篩選
    }
    
    print("正在從 Congress API 抓取法案資料...")
    resp = requests.get(url, params=params)
    resp.raise_for_status()
    data = resp.json()
    bills = data.get("bills", [])
    
    # 篩選真正成為法律的法案
    truly_enacted_bills = []
    for bill in bills:
        if is_truly_enacted(bill):
            truly_enacted_bills.append(bill)
    
    print(f"找到 {len(truly_enacted_bills)} 個已成法的法案")
    return truly_enacted_bills[:3]  # 返回最近3個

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

def summarize_and_translate(text):
    """使用 AI 進行摘要和翻譯"""
    print("正在進行 AI 摘要...")
    api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        print("警告: 找不到 OPENROUTER_API_KEY")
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
        resp = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=data, timeout=60)
        result = resp.json()
        ai_content = result["choices"][0]["message"]["content"].strip()
        
        # 分離摘要和產業影響
        if "產業影響：" in ai_content:
            parts = ai_content.split("產業影響：")
            summary = parts[0].replace("摘要：", "").strip()
            industry_impact = parts[1].strip()
        else:
            summary = ai_content.replace("摘要：", "").strip()
            industry_impact = "(無法分析產業影響)"
        
        return summary, industry_impact
    except Exception as e:
        print(f"AI摘要錯誤: {str(e)}")
        return "(AI摘要失敗)", "(無法分析產業影響)"

def send_telegram_message(text):
    """發送 Telegram 訊息"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True
    }
    resp = requests.post(url, data=payload)
    print(f"Telegram 回應狀態: {resp.status_code}")
    return resp.status_code == 200

def main():
    print("=== 手動推送近3篇法案 ===")
    
    # 1. 清空已發送記錄（可選）
    choice = input("是否要清空已發送記錄？(y/N): ").strip().lower()
    if choice == 'y':
        with open("sent_bills.txt", "w") as f:
            f.write("")
        print("已清空 sent_bills.txt")
    
    # 2. 抓取最新法案
    try:
        bills = fetch_latest_enacted_laws()
        if not bills:
            print("沒有找到符合條件的法案")
            return
        
        # 3. 發送每個法案
        for i, bill in enumerate(bills, 1):
            print(f"\n--- 處理第 {i} 個法案 ---")
            title = bill.get("title", "(No Title)")
            summary = bill.get("summary", "")
            latest_action = bill.get("latestAction", {}).get("text", "")
            
            print(f"法案: {get_bill_key(bill)}")
            print(f"標題: {title[:100]}...")
            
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
                print("✅ 訊息發送成功")
                # 記錄已發送
                with open("sent_bills.txt", "a") as f:
                    f.write(get_bill_key(bill) + "\n")
            else:
                print("❌ 訊息發送失敗")
            
            # 間隔一下避免太快
            if i < len(bills):
                time.sleep(2)
        
        print(f"\n=== 完成！共推送 {len(bills)} 個法案 ===")
        
    except Exception as e:
        print(f"錯誤: {str(e)}")

if __name__ == "__main__":
    main()