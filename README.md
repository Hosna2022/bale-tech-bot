# Bale Tech Bot

ربات پشتیبانی فنی شبکه/کامپیوتر روی **بله** — مناسب **تله‌ران**.

## تله‌ران (telerun.ir)

**فایل اصلی: `main.py`**

1. پروژه را از این ریپو Sync/Clone کنید.
2. متغیرهای محیطی در تنظیمات تله‌ران:

```
BALE_BOT_TOKEN=
OFM_BASE_URL=https://api.deepseek.com
OFM_API_KEY=
OFM_MODEL=deepseek-chat
DAILY_CREDIT_LIMIT=30
DATA_DIR=persistent
```

3. اجرا → در لاگ باید ببینید: `Bot online: @...`

## فایل‌ها

| فایل | نقش |
|------|-----|
| `main.py` | نقطه ورود تله‌ران (الزامی برای نسخه پایتون) |
| `requirements.txt` | وابستگی httpx |
| `main.js` | نسخه Node (اختیاری) |

**توکن را در گیت کامیت نکنید.**
