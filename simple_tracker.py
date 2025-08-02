#!/usr/bin/env python3
"""
簡化版法案追蹤器 - 專為 cron 執行設計
"""

import subprocess
import sys
import os

def main():
    try:
        # 切換到正確的目錄
        os.chdir('/Users/billmini/Desktop/BillTracker-Cursor')
        
        # 執行混合追蹤器
        result = subprocess.run([
            sys.executable, 
            'hybrid_bill_tracker.py', 
            '--mode', 
            'standalone'
        ], capture_output=True, text=True, timeout=300)
        
        # 記錄結果
        with open('simple_tracker.log', 'a') as f:
            f.write(f"[{os.popen('date').read().strip()}] Exit code: {result.returncode}\n")
            if result.stdout:
                f.write(f"STDOUT:\n{result.stdout}\n")
            if result.stderr:
                f.write(f"STDERR:\n{result.stderr}\n")
            f.write("-" * 50 + "\n")
        
        print(result.stdout)
        if result.stderr:
            print(result.stderr, file=sys.stderr)
            
        return result.returncode
        
    except Exception as e:
        with open('simple_tracker.log', 'a') as f:
            f.write(f"[{os.popen('date').read().strip()}] ERROR: {str(e)}\n")
        print(f"Error: {e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())