# Bale Tech Bot

ربات پشتیبانی فنی شبکه/کامپیوتر روی **بله** — مناسب **تله‌ران** (`main.js`) و VPS.

## تله‌ران (telerun.ir)

1. در تله‌ران پروژه را از این ریپو Clone کنید **یا** فقط `main.js` را در ریشه آپلود کنید.
2. متغیرهای محیطی:

```
BALE_BOT_TOKEN=
OFM_BASE_URL=https://api.deepseek.com
OFM_API_KEY=
OFM_MODEL=deepseek-chat
DAILY_CREDIT_LIMIT=30
DATA_DIR=persistent
```

3. Entrypoint باید `main.js` باشد.
4. اجرا → در لاگ: `Bot online: @...`

## فایل‌ها

| فایل | نقش |
|------|-----|
| `main.js` | نقطه ورود تله‌ران (الزامی) |
| `package.json` | متادیتای Node |
| `.env.example` | نمونه متغیرها |

**هرگز توکن را در گیت کامیت نکنید.**

## دستورات ربات

- `/start` — راهنما
- `/credit` — اعتبار روزانه
- متن آزاد — پاسخ فنی با مدل
