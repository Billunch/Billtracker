from flask import Flask, request, jsonify
import requests
import os
import re
import threading
from dotenv import load_dotenv
load_dotenv()
from bs4 import BeautifulSoup
import json
import time

app = Flask(__name__)

CONGRESS_API_KEY = os.environ.get("CONGRESS_API_KEY")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")
ENABLE_WAITING_NOTIFICATION = os.environ.get("ENABLE_WAITING_NOTIFICATION", "true").lower() == "true"

SENT_BILLS_FILE = "sent_bills.txt"
sent_bills_lock = threading.Lock()

BILLS_RAW_FILE = "bills_raw.json"
BILLS_RAW_TTL = 5 * 24 * 60 * 60  # 5天（秒）

def load_sent_bills():
    if not os.path.exists(SENT_BILLS_FILE):
        return set()
    with open(SENT_BILLS_FILE, "r") as f:
        return set(line.strip() for line in f if line.strip())

def save_sent_bill(bill_key):
    with sent_bills_lock:
        with open(SENT_BILLS_FILE, "a") as f:
            f.write(bill_key + "\n")

def get_bill_key(bill):
    return f"{bill.get('congress','')}-{bill.get('type','')}-{bill.get('number','')}"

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
    
    # 其他情況都不算成法
    print(f"❌ Not enacted: {get_bill_key(bill)} - {latest_action[:50]}...")
    return False

def fetch_latest_enacted_laws():
    url = "https://api.congress.gov/v3/bill"
    params = {
        "api_key": CONGRESS_API_KEY,
        "congress": "119",
        "billType": "hr,s,jres,hres,sres,hconres,sconres",
        "sort": "latestActionDate:desc",
        "limit": 20  # 增加數量以便篩選
    }
    resp = requests.get(url, params=params)
    resp.raise_for_status()
    data = resp.json()
    bills = data.get("bills", [])
    
    # 篩選真正成為法律的法案
    truly_enacted_bills = []
    for bill in bills:
        if is_truly_enacted(bill):
            truly_enacted_bills.append(bill)
    
    return truly_enacted_bills[:5]  # 返回最多5個

def summarize_and_translate(text):
    print("[debug] summarize_and_translate called")
    api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        print("[AI摘要錯誤]: 找不到 OPENROUTER_API_KEY")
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
        
        # 清理內容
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
        print(f"[AI摘要錯誤]: {str(e)}")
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
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True
    }
    resp = requests.post(url, data=payload)
    print("TG response:", resp.status_code)

def get_system_stats():
    """取得系統統計資訊"""
    try:
        # 計算已發送法案總數
        sent_bills = load_sent_bills()
        sent_count = len(sent_bills)
        
        # 取得當前時間
        current_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        
        # 計算下次檢查時間（根據 crontab 設定）
        current_hour = int(time.strftime("%H"))
        if current_hour < 9:
            next_check = "今天上午 9:00"
        elif current_hour < 18:
            next_check = "今天下午 6:00"
        elif current_hour < 22:
            next_check = "今天晚上 10:00"
        else:
            next_check = "明天上午 9:00"
        
        return {
            "current_time": current_time,
            "sent_count": sent_count,
            "next_check": next_check,
            "congress": "119"
        }
    except Exception as e:
        print(f"[統計錯誤]: {str(e)}")
        return {
            "current_time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
            "sent_count": 0,
            "next_check": "下次預定時間",
            "congress": "119"
        }

def send_waiting_notification():
    """發送等待狀態通知"""
    if not ENABLE_WAITING_NOTIFICATION:
        print("[debug] 等待通知已停用")
        return
    
    try:
        stats = get_system_stats()
        
        msg = f"""⏳ *美國國會法案監控狀態*

📅 *檢查時間*
{stats['current_time']}

📊 *監控狀態*
等待法院公布中...

🏛️ *監控範圍*
第 {stats['congress']} 屆美國國會

📈 *統計資訊*
已推送法案：{stats['sent_count']} 個

⏰ *下次檢查*
{stats['next_check']}

━━━━━━━━━━━━━━━━━━━━"""
        
        send_telegram_message(msg)
        print("[debug] 等待狀態通知已發送")
        
    except Exception as e:
        print(f"[等待通知錯誤]: {str(e)}")
        # 發送簡化版本
        try:
            simple_msg = "⏳ *美國國會法案監控*\n\n等待法院公布中...\n\n系統正常運行中"
            send_telegram_message(simple_msg)
            print("[debug] 簡化等待通知已發送")
        except Exception as e2:
            print(f"[簡化通知錯誤]: {str(e2)}")

def save_bills_to_local(bills):
    data = {
        "timestamp": int(time.time()),
        "bills": bills
    }
    with open(BILLS_RAW_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def load_bills_from_local():
    try:
        with open(BILLS_RAW_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        # 自動刪除5天前的暫存資料
        now = int(time.time())
        if now - data.get("timestamp", 0) > BILLS_RAW_TTL:
            os.remove(BILLS_RAW_FILE)
            print("[debug] bills_raw.json expired and deleted.")
            return []
        return data.get("bills", [])
    except Exception as e:
        print(f"[debug] load_bills_from_local error: {str(e)}")
        return []

@app.route("/")
def index():
    return "US Congress Law Notifier is running!"

@app.route("/trigger", methods=["POST", "GET"])
def trigger():
    try:
        sent_bills = load_sent_bills()
        print("sent_bills:", sent_bills)
        
        # 抓取最新法案（已加入嚴格篩選）
        bills = fetch_latest_enacted_laws()
        save_bills_to_local(bills)
        bills = load_bills_from_local()
        print(f"[debug] truly enacted bills loaded: {len(bills)} bills")
        
        new_bills = []
        for bill in bills:
            bill_key = get_bill_key(bill)
            if bill_key in sent_bills:
                print("already sent:", bill_key)
                continue
            print("new bill:", bill_key)
            new_bills.append(bill)
        
        print(f"[debug] new_bills count: {len(new_bills)}")
        
        if new_bills:
            # 有新法案，發送法案通知
            for bill in new_bills:
                title = bill.get("title", "(No Title)")
                summary = bill.get("summary", "")
                latest_action = bill.get("latestAction", {}).get("text", "")
                zh_summary, industry_impact = summarize_and_translate(summary if summary else title)
                url = get_congress_gov_url(bill)
                
                # 新的訊息格式，包含法案狀態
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
                
                send_telegram_message(msg)
                save_sent_bill(get_bill_key(bill))
            
            return jsonify({"status": "ok", "message": f"{len(new_bills)} new laws sent!"})
        else:
            # 沒有新法案，發送等待通知
            print("[debug] 沒有新法案，發送等待通知")
            send_waiting_notification()
            return jsonify({"status": "ok", "message": "No new laws found, waiting notification sent!"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == "__main__":
    print("=== app.py 啟動 ===")
    app.run(host="0.0.0.0", port=10000)
