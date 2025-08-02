#!/usr/bin/env python3
"""
優化的多用戶推送實作範例
"""

import requests
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")

def send_to_single_user(chat_id, message):
    """發送訊息給單一用戶"""
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": message,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True
        }
        resp = requests.post(url, data=payload, timeout=10)
        return {
            "chat_id": chat_id,
            "success": resp.status_code == 200,
            "status_code": resp.status_code
        }
    except Exception as e:
        return {
            "chat_id": chat_id,
            "success": False,
            "error": str(e)
        }

def send_to_multiple_users_parallel(chat_ids, message, max_workers=5):
    """並行發送訊息給多個用戶"""
    results = []
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # 提交所有任務
        future_to_chat = {
            executor.submit(send_to_single_user, chat_id, message): chat_id 
            for chat_id in chat_ids
        }
        
        # 收集結果
        for future in as_completed(future_to_chat):
            result = future.result()
            results.append(result)
    
    return results

def send_to_multiple_users_sequential(chat_ids, message):
    """順序發送訊息給多個用戶"""
    results = []
    
    for chat_id in chat_ids:
        result = send_to_single_user(chat_id, message)
        results.append(result)
        # 避免觸發 API 限制
        time.sleep(0.1)
    
    return results

# 使用範例
if __name__ == "__main__":
    # 測試用的 Chat IDs（請替換為實際的 ID）
    test_chat_ids = [
        "5140400544",  # 你的 Chat ID
        # "另一個用戶的 Chat ID",
        # "第三個用戶的 Chat ID",
    ]
    
    test_message = "🧪 多用戶推送測試訊息"
    
    print("=== 並行推送測試 ===")
    start_time = time.time()
    parallel_results = send_to_multiple_users_parallel(test_chat_ids, test_message)
    parallel_time = time.time() - start_time
    
    print(f"並行推送完成，耗時: {parallel_time:.2f} 秒")
    for result in parallel_results:
        status = "✅ 成功" if result['success'] else "❌ 失敗"
        print(f"  用戶 {result['chat_id']}: {status}")