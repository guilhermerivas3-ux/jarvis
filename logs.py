import os
from datetime import datetime

LOG_FILE = "jarvis_logs.txt"

def log_action(user_input, action, result):
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"""
[{datetime.now().strftime('%d/%m %H:%M')}]
USER: {user_input}
ACTION: {action}
RESULT: {result}
----------------------------------
""")