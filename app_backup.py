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

def fetch_latest_enacted_laws():
    url = "https://api.congress.gov/v3/bill"
    params = {
        "api_key": CONGRESS_API_KEY,
        "congress": "118",
        "billType": "hr,s,jres,hres,sres,hconres,sconres",
        "enacted": "true",
        "sort": "latestActionDate:desc",
        "limit": 5
    }
    resp = requests.get(url, params=params)
    resp.raise_for_status()
    data = resp.json()
    return data.get("bills", [])

def fetch_bill_detail(congress, bill_type, bill_number):
    url = f"https://api.congress.gov/v3/bill/{congress}/{bill_type.lower()}/{bill_number}"
    params = {"api_key": CONGRESS_API_KEY}
    resp = requests.get(url, params=params)
    resp.raise_for_status()
    return resp.json()

def fetch_bill_text(congress, bill_type, bill_number):
    url = f"https://api.congress.gov/v3/bill/{congress}/{bill_type.lower()}/{bill_number}/text"
    params = {"api_key": CONGRESS_API_KEY}
    resp = requests.get(url, params=params)
    resp.raise_for_status()
    data = resp.json()
    versions = data.get("textVersions", [])
    if versions:
        latest = versions[0]
        for fmt in latest.get("formats", []):
            if fmt.get("type") == "HTML":
                # 取得 HTML 內容網址
                return fmt.get("url")
    return None

def fetch_bill_fulltext_html(url):
    resp = requests.get(url)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    return soup.get_text(separator="\n")

def summarize_and_translate(text):
    log_debug("[debug] summarize_and_translate called")
    api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    print("DEBUG: OPENROUTER_API_KEY =", repr(api_key))
    if not api_key:
        log_debug("[AI摘要錯誤]: 找不到 OPENROUTER_API_KEY，請確認 .env 檔案或環境變數設定。")
        return "(AI摘要失敗: 未設定 API 金鑰)"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    data = {
        "model": "deepseek/deepseek-chat-v3-0324:free",
        "messages": [
            {
                "role": "user",
                "content": f"請將以下美國國會法案內容翻譯成中文，並以 300 字內摘要重點：\n{text}"
            }
        ]
    }
    log_debug(f"[debug] LLM input length: {len(text)}")
    try:
        resp = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=data, timeout=60)
        result = resp.json()
        ai_content = result["choices"][0]["message"]["content"]
        log_debug(f"[AI原始回傳內容]:\n{ai_content}")
        return ai_content
    except Exception as e:
        err_msg = f"[AI摘要錯誤]: {str(e)}"
        log_debug(err_msg)
        return "(AI摘要失敗)"

def extract_effective_date_from_summary(summary):
    # 嘗試從摘要中找生效日關鍵字
    if not summary:
        return "未明確規定"
    match = re.search(r"(take effect.*?\.|effective date.*?\.)", summary, re.IGNORECASE)
    if match:
        return match.group(0).strip()
    return "未明確規定"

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
    print("缺少欄位，bill number：", bill.get("number"))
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
    print("TG response:", resp.status_code, resp.text)  # 新增這行

def log_debug(msg):
    print(msg)
    try:
        send_telegram_message(msg)
    except Exception:
        pass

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
            log_debug("[debug] bills_raw.json expired and deleted.")
            return []
        return data.get("bills", [])
    except Exception as e:
        log_debug(f"[debug] load_bills_from_local error: {str(e)}")
        return []

@app.route("/")
def index():
    return "US Congress Law Notifier is running!"

@app.route("/trigger", methods=["POST", "GET"])
def trigger():
    try:
        sent_bills = load_sent_bills()
        print("sent_bills:", sent_bills)
        # 恢復自動抓取國會 API
        bills = fetch_latest_enacted_laws()
        save_bills_to_local(bills)
        bills = load_bills_from_local()
        print(f"[debug] bills loaded: {bills}")
        print(f"[debug] bills count: {len(bills)}")
        new_bills = []
        for bill in bills:
            bill_key = get_bill_key(bill)
            print("checking bill_key:", bill_key)
            if bill_key in sent_bills:
                print("already sent:", bill_key)
                continue  # 已發送過，跳過
            print("new bill:", bill_key)
            new_bills.append(bill)
        print(f"[debug] new_bills count: {len(new_bills)}")
        for bill in new_bills:
            title = bill.get("title", "(No Title)")
            summary = bill.get("summary", "")
            zh_summary = summarize_and_translate(summary if summary else title)
            url = get_congress_gov_url(bill)
            msg = (
                "*新法律通過！*\n"
                f"法案名稱: {title}\n"
                f"法案摘要: {summary}\n"
                f"法案網址連結: {url}\n"
                f"\n【AI 中文摘要】\n{zh_summary if zh_summary else '(無)'}\n"
            )
            send_telegram_message(msg)
            save_sent_bill(get_bill_key(bill))
        return jsonify({"status": "ok", "message": f"{len(new_bills)} new bills sent!"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == "__main__":
    print("=== app.py 啟動 ===")
    app.run(host="0.0.0.0", port=10000)
