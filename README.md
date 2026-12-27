# AI Update

هر روز کاری یک روش کار تازه با هوش مصنوعی برای تیم‌های مالی و مالیاتی، به‌علاوه خبرهای حوزه و سؤال برای گفتگو.

- `index.html`: صفحه سایت
- `issues.json`: فهرست شماره‌ها برای آرشیو و جستجو
- `issues/`: محتوای کامل هر روز

## ارسال به تلگرام

- `scripts/make_pdf.py`: ساخت PDF از صفحه سایت
- `scripts/send_telegram.py`: ارسال PDF با بات تلگرام
- `.github/workflows/telegram.yml`: اجرای هر دو با انتشار شماره تازه

دو مقدار `TELEGRAM_BOT_TOKEN` و `TELEGRAM_CHAT_ID` باید در Settings، Secrets and variables، Actions ثبت شوند. توکن را در هیچ فایلی ننویسید.
