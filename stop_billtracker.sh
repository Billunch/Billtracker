#!/bin/bash

cd /Users/billmini/Desktop/BillTracker-Cursor

if [ -f billtracker.pid ]; then
    PID=$(cat billtracker.pid)
    if kill -0 $PID 2>/dev/null; then
        kill $PID
        echo "BillTracker (PID: $PID) stopped"
        rm billtracker.pid
    else
        echo "Process not running"
        rm billtracker.pid
    fi
else
    echo "PID file not found. Trying to find and kill python app.py process..."
    pkill -f "python.*app.py"
    echo "Done"
fi
