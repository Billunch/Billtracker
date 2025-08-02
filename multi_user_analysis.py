#!/usr/bin/env python3
"""
多用戶推送耗能分析
"""

import time
import requests
import psutil
import os
from concurrent.futures import ThreadPoolExecutor

def simulate_single_user_push():
    """模擬單用戶推送"""
    start_time = time.time()
    start_cpu = psutil.cpu_percent()
    
    # 模擬 Telegram API 請求
    time.sleep(0.2)  # 模擬網路延遲
    
    end_time = time.time()
    end_cpu = psutil.cpu_percent()
    
    return {
        "time": end_time - start_time,
        "cpu_usage": end_cpu - start_cpu
    }

def simulate_multi_user_push_sequential(user_count):
    """模擬多用戶順序推送"""
    start_time = time.time()
    start_cpu = psutil.cpu_percent()
    
    for i in range(user_count):
        time.sleep(0.2)  # 模擬每個用戶的網路延遲
    
    end_time = time.time()
    end_cpu = psutil.cpu_percent()
    
    return {
        "time": end_time - start_time,
        "cpu_usage": end_cpu - start_cpu,
        "users": user_count
    }

def simulate_multi_user_push_parallel(user_count):
    """模擬多用戶並行推送"""
    start_time = time.time()
    start_cpu = psutil.cpu_percent()
    
    def send_to_user(user_id):
        time.sleep(0.2)  # 模擬網路延遲
        return f"sent to {user_id}"
    
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(send_to_user, i) for i in range(user_count)]
        results = [future.result() for future in futures]
    
    end_time = time.time()
    end_cpu = psutil.cpu_percent()
    
    return {
        "time": end_time - start_time,
        "cpu_usage": end_cpu - start_cpu,
        "users": user_count
    }

if __name__ == "__main__":
    print("=== 多用戶推送耗能分析 ===\n")
    
    # 單用戶測試
    single = simulate_single_user_push()
    print(f"單用戶推送:")
    print(f"  時間: {single['time']:.2f} 秒")
    print(f"  CPU: {single['cpu_usage']:.1f}%\n")
    
    # 多用戶順序測試
    for users in [5, 10, 20, 50]:
        multi_seq = simulate_multi_user_push_sequential(users)
        print(f"{users} 用戶順序推送:")
        print(f"  時間: {multi_seq['time']:.2f} 秒")
        print(f"  CPU: {multi_seq['cpu_usage']:.1f}%")
        print(f"  效率: {multi_seq['time']/single['time']:.1f}x 時間\n")
    
    # 多用戶並行測試
    for users in [5, 10, 20, 50]:
        multi_par = simulate_multi_user_push_parallel(users)
        print(f"{users} 用戶並行推送:")
        print(f"  時間: {multi_par['time']:.2f} 秒")
        print(f"  CPU: {multi_par['cpu_usage']:.1f}%")
        print(f"  效率: {multi_par['time']/single['time']:.1f}x 時間\n")