import os

SENT_BILLS_FILE = os.path.join(os.path.dirname(__file__), 'sent_bills.txt')

if os.path.exists(SENT_BILLS_FILE):
    with open(SENT_BILLS_FILE, 'r') as f:
        lines = [line for line in f if line.strip()]
    # 只保留最後5筆
    keep = lines[-5:]
    with open(SENT_BILLS_FILE, 'w') as f:
        f.writelines(keep) 