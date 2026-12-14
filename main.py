"""
Bale Tech Support Bot — نسخه تله‌ران (Python)
اجرا: main.py را در تله‌ران Start کنید.
متغیرها: تنظیمات پنل تله‌ران یا فایل .env در ریشه پروژه
"""

from __future__ import annotations

import json
import os
import time
import traceback
from pathlib import Path

import httpx


def load_dotenv(path: str = ".env") -> None:
    p = Path(path)
    if not p.is_file():
        return
    try:
        for raw in p.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val
    except Exception:
        pass


load_dotenv(".env")
load_dotenv("env")

BALE_TOKEN = os.environ.get("BALE_BOT_TOKEN", "").strip()
OFM_BASE_URL = os.environ.get("OFM_BASE_URL", "https://api.deepseek.com").rstrip("/")
OFM_API_KEY = os.environ.get("OFM_API_KEY", "").strip()
OFM_MODEL = os.environ.get("OFM_MODEL", "deepseek-chat").strip()
DAILY_LIMIT = int(os.environ.get("DAILY_CREDIT_LIMIT", "30"))
MAX_TOKENS = int(os.environ.get("MAX_TOKENS_PER_REPLY", "800"))
SPECIALIST_ID = os.environ.get("SPECIALIST_BALE_ID", "").strip()
SPECIALIST_USER = os.environ.get("SPECIALIST_USERNAME", "").strip().lstrip("@")
LLM_TIMEOUT = float(os.environ.get("LLM_TIMEOUT", "90"))
LLM_RETRIES = int(os.environ.get("LLM_RETRIES", "3"))

DATA_DIR = Path(os.environ.get("DATA_DIR", "persistent"))
if not DATA_DIR.exists():
    DATA_DIR = Path("data")
DATA_DIR.mkdir(parents=True, exist_ok=True)
OFFSET_FILE = DATA_DIR / "offset.json"
CREDITS_FILE = DATA_DIR / "credits.json"

BALE_API = f"https://tapi.bale.ai/bot{BALE_TOKEN}"

SYSTEM_PROMPT = """تو یک دستیار فنی متخصص در شبکه‌های ارتباطی و رایانه هستی.
حوزه‌ها: TCP/IP، مسیریابی، سوییچینگ، وای‌فای، سرور لینوکس/ویندوز، عیب‌یابی شبکه، DNS، DHCP، فایروال، کابل‌کشی، تجهیزات سیسکو/میکروتیک/یوبی‌کویتی و مشکلات رایج دسکتاپ.

قوانین پاسخ:
- فارسی روان و دقیق جواب بده.
- مرحله‌به‌مرحله و عملی راهنمایی کن.
- اگر اطلاعات کافی نیست، سوال شفاف بپرس.
- از حدس بی‌اساس پرهیز کن.
- اگر مشکل پیچیده یا نیاز به دسترسی فیزیکی/دسترسی راه دور داشت، کاربر را به متخصص ارجاع بده.
- پاسخ را مختصر و کاربردی نگه دار (مگر کاربر جزئیات بیشتر بخواهد).
"""


def log(*args):
    print(*args, flush=True)


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def save_json(path: Path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")


def load_offset() -> int:
    return int(load_json(OFFSET_FILE, {"offset": 0}).get("offset") or 0)


def save_offset(offset: int):
    save_json(OFFSET_FILE, {"offset": offset})


def credits_today_key():
    return time.strftime("%Y-%m-%d")


def get_remaining(user_id) -> int:
    data = load_json(CREDITS_FILE, {})
    day = credits_today_key()
    used = int(data.get(day, {}).get(str(user_id), 0))
    return max(0, DAILY_LIMIT - used)


def consume(user_id) -> bool:
    data = load_json(CREDITS_FILE, {})
    day = credits_today_key()
    data.setdefault(day, {})
    uid = str(user_id)
    used = int(data[day].get(uid, 0))
    if used >= DAILY_LIMIT:
        return False
    data[day][uid] = used + 1
    for k in list(data.keys()):
        if k != day:
            data.pop(k, None)
    save_json(CREDITS_FILE, data)
    return True


def referral_suffix() -> str:
    if SPECIALIST_USER:
        return f"\n\n───\nبرای بررسی عمیق‌تر: @{SPECIALIST_USER}"
    if SPECIALIST_ID:
        return "\n\n───\nبرای بررسی عمیق‌تر با پشتیبانی تخصصی هماهنگ می‌شود."
    return ""


def bale_call(method: str, payload: dict | None = None, timeout: float = 60.0) -> dict:
    url = f"{BALE_API}/{method}"
    with httpx.Client(timeout=timeout) as client:
        if payload is None:
            r = client.get(url)
        else:
            r = client.post(url, json=payload)
        r.raise_for_status()
        data = r.json()
        if not data.get("ok"):
            raise RuntimeError(data.get("description") or str(data))
        return data["result"]


def send_message(chat_id, text: str):
    text = (text or "")[:4000]
    return bale_call("sendMessage", {"chat_id": chat_id, "text": text})


def send_typing(chat_id):
    try:
        bale_call("sendChatAction", {"chat_id": chat_id, "action": "typing"}, timeout=10)
    except Exception:
        pass


def chat_llm(user_text: str) -> str:
    url = f"{OFM_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {OFM_API_KEY}",
        "Content-Type": "application/json",
    }
    body = {
        "model": OFM_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_text},
        ],
        "max_tokens": MAX_TOKENS,
        "temperature": 0.4,
    }
    last_err: Exception | None = None
    for attempt in range(1, LLM_RETRIES + 1):
        try:
            timeout = httpx.Timeout(LLM_TIMEOUT, connect=20.0)
            with httpx.Client(timeout=timeout) as client:
                r = client.post(url, headers=headers, json=body)
                if r.status_code >= 400:
                    raise RuntimeError(f"LLM {r.status_code}: {r.text[:300]}")
                data = r.json()
                content = (data.get("choices") or [{}])[0].get("message", {}).get("content", "").strip()
                if not content:
                    raise RuntimeError("LLM empty response")
                return content
        except Exception as e:
            last_err = e
            log(f"LLM attempt {attempt}/{LLM_RETRIES} failed: {e}")
            if attempt < LLM_RETRIES:
                time.sleep(2 * attempt)
    raise RuntimeError(str(last_err) if last_err else "LLM failed")


def handle_message(msg: dict):
    chat_id = msg["chat"]["id"]
    user_id = (msg.get("from") or {}).get("id") or chat_id
    text = (msg.get("text") or msg.get("caption") or "").strip()

    if not text:
        send_message(chat_id, "لطفاً سوال فنی را به صورت متن ارسال کنید.")
        return

    if text in ("/start", "/help"):
        send_message(
            chat_id,
            "سلام 👋\nمن دستیار فنی شبکه و کامپیوتر هستم.\n\n"
            "• سوالات شبکه، سرور، وای‌فای، لینوکس و عیب‌یابی را بپرسید\n"
            f"• اعتبار روزانه: {DAILY_LIMIT} پرسش\n"
            f"• باقیمانده امروز شما: {get_remaining(user_id)}\n\n"
            "برای شروع فقط سوالتان را بنویسید.",
        )
        return

    if text in ("/credit", "/اعتبار"):
        send_message(
            chat_id,
            f"اعتبار باقیمانده امروز: {get_remaining(user_id)} از {DAILY_LIMIT}",
        )
        return

    if not consume(user_id):
        send_message(
            chat_id,
            f"اعتبار روزانه تمام شده ({DAILY_LIMIT} پرسش).\nفردا دوباره می‌توانید استفاده کنید."
            + referral_suffix(),
        )
        return

    send_typing(chat_id)
    try:
        answer = chat_llm(text) or "پاسخی دریافت نشد. دوباره تلاش کنید."
        send_message(chat_id, answer + referral_suffix())
    except Exception as e:
        err = str(e).lower()
        log("LLM/send error:", e)
        if "timeout" in err or "timed out" in err or "connect" in err:
            user_msg = (
                "⏱️ ارتباط با سرویس هوش مصنوعی قطع یا کند است.\n"
                "معمولاً به‌خاطر محدودیت شبکه سرور تله‌ران با api.deepseek.com است.\n"
                "لطفاً چند لحظه بعد دوباره بپرسید."
            )
        elif "401" in err or "403" in err or "auth" in err:
            user_msg = "🔑 کلید مدل نامعتبر است. OFM_API_KEY را در تنظیمات بررسی کنید."
        else:
            user_msg = "خطا در پردازش. لطفاً کمی بعد دوباره بپرسید."
        try:
            send_message(chat_id, user_msg)
        except Exception:
            pass


def main():
    log("=== Bale Tech Bot (Telerun / Python) ===")
    if not BALE_TOKEN:
        log("ERROR: BALE_BOT_TOKEN تنظیم نشده")
        return
    if not OFM_API_KEY:
        log("ERROR: OFM_API_KEY تنظیم نشده")
        return

    me = bale_call("getMe", timeout=20)
    log(f"Bot online: @{me.get('username')} id={me.get('id')}")
    log(f"Model: {OFM_BASE_URL} / {OFM_MODEL}")
    log(f"Data dir: {DATA_DIR.resolve()}")

    # تست سریع دسترسی به مدل
    try:
        with httpx.Client(timeout=httpx.Timeout(15.0, connect=10.0)) as client:
            r = client.get(
                f"{OFM_BASE_URL}/models",
                headers={"Authorization": f"Bearer {OFM_API_KEY}"},
            )
            log(f"LLM reachability: HTTP {r.status_code}")
    except Exception as e:
        log(f"WARNING: cannot reach LLM API: {e}")
        log("اگر تایم‌اوت تکرار شد، از VPS خارج/با پروکسی یا مدل در دسترس ایران استفاده کنید.")

    offset = load_offset()
    log("Polling... offset =", offset)

    while True:
        try:
            updates = bale_call(
                "getUpdates",
                {
                    "offset": offset,
                    "timeout": 25,
                    "allowed_updates": ["message"],
                },
                timeout=40,
            )
            for u in updates or []:
                uid = int(u["update_id"])
                if uid + 1 > offset:
                    offset = uid + 1
                    save_offset(offset)
                msg = u.get("message")
                if not msg:
                    continue
                text = (msg.get("text") or "")[:60]
                log(f"[msg] chat={msg.get('chat', {}).get('id')} text={text}")
                try:
                    handle_message(msg)
                    log("[done]")
                except Exception:
                    log("[fail]", traceback.format_exc())
        except Exception as e:
            log("Poll error:", e)
            time.sleep(3)


if __name__ == "__main__":
    main()
