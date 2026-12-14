# Bale Tech Bot

ربات پشتیبانی فنی شبکه/کامپیوتر روی **بله** — مناسب **تله‌ران**.

## تله‌ران (telerun.ir)

**فایل اصلی: `main.py`**

### 1) Sync از این ریپو
```
https://github.com/Hosna2022/bale-tech-bot.git
```

### 2) متغیرهای محیطی (در تنظیمات تله‌ران یا فایل `.env`)

```
BALE_BOT_TOKEN=توکن_ربات_بله
OFM_BASE_URL=https://api.deepseek.com
OFM_API_KEY=کلید_دیپ‌سیک
OFM_MODEL=deepseek-chat
DAILY_CREDIT_LIMIT=30
MAX_TOKENS_PER_REPLY=800
SPECIALIST_BALE_ID=1685147654
SPECIALIST_USERNAME=trincoo
DATA_DIR=persistent
```

- `BALE_BOT_TOKEN` و `OFM_API_KEY` را **حتماً** در پنل تله‌ران پر کنید (در گیت خالی می‌مانند).
- کلید مدل: https://platform.deepseek.com

### 3) اجرا
لاگ موفق:
```
Bot online: @...
Polling...
```

## فایل‌ها

| فایل | نقش |
|------|-----|
| `main.py` | نقطه ورود تله‌ران |
| `requirements.txt` | httpx |
| `.env.example` | نمونه متغیرها |
| `main.js` | نسخه Node (اختیاری) |

**هرگز توکن را در گیت کامیت نکنید.**
