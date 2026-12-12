import os, json, requests

tg = os.environ.get("TG", "")
print("token_len", len(tg), flush=True)
api = f"https://api.telegram.org/bot{tg}"

def show(label, fn):
    try:
        print(label, json.dumps(fn())[:300], flush=True)
    except Exception as e:
        print(label, "EXC", repr(e), flush=True)

show("getMe", lambda: requests.get(api + "/getMe", timeout=20).json())
show("webhook", lambda: requests.get(api + "/getWebhookInfo", timeout=20).json())
show("delhook", lambda: requests.post(api + "/deleteWebhook", data={"drop_pending_updates": "false"}, timeout=20).json())
show("updates", lambda: requests.get(api + "/getUpdates", params={"timeout": 3}, timeout=25).json())
show("send", lambda: requests.post(api + "/sendMessage", data={"chat_id": "2018174141", "text": "diag: runner can reach Telegram"}, timeout=20).json())
