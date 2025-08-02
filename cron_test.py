#!/usr/bin/env python3
import datetime
import os

# 記錄執行時間
now = datetime.datetime.now()
log_entry = f"[{now}] Cron test executed successfully\n"

# 寫入測試日誌
with open("/Users/billmini/Desktop/BillTracker-Cursor/cron_test.log", "a") as f:
    f.write(log_entry)

print(f"Test executed at {now}")