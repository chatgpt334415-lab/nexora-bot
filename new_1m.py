import time
import requests
from datetime import datetime, timezone

# ================== CONFIG ==================

BOT_TOKEN = "8565694718:AAHdDrHKohkMOf0iv4xvTrVnvibFCRyDY7w"

CHANNEL_ID = "-1003104422841"            # Main Channel (Signal + Sticker)
SIGNAL_ONLY_CHANNEL_ID = "6587815012"  # Second Channel (Only Signal)

API_URL = "https://draw.ar-lottery01.com/WinGo/WinGo_1M/GetHistoryIssuePage.json"

WIN_STICKER  = "CAACAgEAAxkBAAEgWZhpSXFsTfLLL2l0-3fOYyD57f2mwgACEAADSSyZT7GvEDht8CMlNgQ"
LOSS_STICKER = ""   # empty থাকলে skip হবে

# ================== MEMORY ==================

last_closed_issue = None        # শেষ closed issue
last_prediction = None          # BIG / SMALL
consecutive_loss = 0

history = []                    # last results store (BIG/SMALL)

# ================== TELEGRAM ==================

def md_escape(text):
    esc = r"_*[]()~`>#+-=|{}.!?"
    for c in esc:
        text = text.replace(c, "\\" + c)
    return text

def send_message(text):
    requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
        json={
            "chat_id": CHANNEL_ID,
            "text": text,
            "parse_mode": "MarkdownV2"
        },
        timeout=10
    )

def send_signal_only_message(text):
    requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
        json={
            "chat_id": SIGNAL_ONLY_CHANNEL_ID,
            "text": text,
            "parse_mode": "MarkdownV2"
        },
        timeout=10
    )

def send_sticker(file_id):
    if not file_id:             # empty হলে skip
        return
    requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendSticker",
        json={
            "chat_id": CHANNEL_ID,
            "sticker": file_id
        },
        timeout=10
    )

# ================== NEXORA-30 CORE ==================

def nexora_predict():
    if len(history) < 4:
        return None

    x1 = history[-1]    # X-1
    x3 = history[-3]    # X-3
    x4 = history[-4]    # X-4

    if x3 == x4:
        return x1
    else:
        return "BIG" if x1 == "SMALL" else "SMALL"

# ================== API ==================

def fetch_latest_closed():
    while True:
        try:
            r = requests.get(API_URL, timeout=10)
            j = r.json()
            return j["data"]["list"][0]
        except Exception:
            time.sleep(1)

# ================== MAIN LOOP ==================

print("BOT STARTED — WinGo 30s | NEXORA-30 AI")

while True:
    latest = fetch_latest_closed()

    issue_full = latest["issueNumber"]
    closed_period = int(issue_full[-4:])
    number = int(latest["number"])
    actual = "BIG" if number >= 5 else "SMALL"

    if issue_full != last_closed_issue:

        # ---------- STORE HISTORY ----------
        history.append(actual)
        if len(history) > 6:
            history.pop(0)

        # ---------- RESULT PHASE ----------
        if last_prediction is not None:
            if actual == last_prediction:
                send_sticker(WIN_STICKER)
                consecutive_loss = 0
            else:
                send_sticker(LOSS_STICKER)
                consecutive_loss += 1

        # ---------- NEXT PERIOD ----------
        next_period = 1 if closed_period == 2880 else closed_period + 1

        # ---------- SIGNAL PHASE ----------
        prediction = nexora_predict()
        if prediction is None:
            last_closed_issue = issue_full
            time.sleep(1)
            continue

        show = "BIGGG" if prediction == "BIG" else "SMALL"
        step = f"STEP_{consecutive_loss + 1}"

        msg = f"{next_period:04d}   {show}   {step}"

        send_message(f"*{md_escape(msg)}*")              # Main Channel
        send_signal_only_message(f"*{md_escape(msg)}*")  # Second Channel (Only Signal)

        # ---------- UPDATE MEMORY ----------
        last_closed_issue = issue_full
        last_prediction = prediction

    time.sleep(1)
