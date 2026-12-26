"""کد دوم: فایل‌های PDF را با بات تلگرام می‌فرستد.

  python scripts/send_telegram.py pdf/tax-T6-08.pdf
  python scripts/send_telegram.py            همهٔ PDFهای پوشهٔ pdf

دو متغیر محیطی لازم است و هیچ‌کدام نباید داخل کد نوشته شود:
  TELEGRAM_BOT_TOKEN   توکنی که BotFather می‌دهد
  TELEGRAM_CHAT_ID     شناسهٔ عددی چت یا @نام_کانال؛ چند مقصد را با ویرگول جدا کنید
"""
import os
import sys
import time
from pathlib import Path

import requests

LIMIT = 50 * 1024 * 1024  # سقف ارسال فایل برای بات‌ها


def send(token, chat, pdf):
    note = pdf.with_suffix(".txt")
    caption = note.read_text(encoding="utf-8")[:1000] if note.exists() else pdf.stem
    for attempt in range(1, 5):
        try:
            with pdf.open("rb") as file:
                reply = requests.post(
                    f"https://api.telegram.org/bot{token}/sendDocument",
                    data={"chat_id": chat, "caption": caption},
                    files={"document": (pdf.name, file, "application/pdf")},
                    timeout=90,
                )
        except requests.ConnectionError:
            # متن خطای requests نشانی کامل و توکن را دارد، پس چاپ نمی‌شود.
            problem, wait = "اتصال به تلگرام برقرار نشد", 5 * attempt
        except requests.Timeout:
            # شاید پیام رسیده باشد؛ تکرار آن پیام دوباره می‌سازد.
            return "پاسخ تلگرام دیر رسید؛ پیش از ارسال دوباره، چت را ببینید"
        else:
            try:
                body = reply.json()
            except ValueError:
                body = {}
            if body.get("ok"):
                return ""
            problem = body.get("description", f"خطای {reply.status_code}")
            if reply.status_code != 429 and reply.status_code < 500:
                return problem
            wait = body.get("parameters", {}).get("retry_after", 5 * attempt)
        if attempt < 4:
            time.sleep(min(wait, 60))
    return problem


def main():
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chats = [c.strip() for c in os.environ.get("TELEGRAM_CHAT_ID", "").split(",") if c.strip()]
    if not token or not chats:
        sys.exit("TELEGRAM_BOT_TOKEN و TELEGRAM_CHAT_ID تنظیم نشده‌اند.")
    files = [Path(a) for a in sys.argv[1:]] or sorted(Path("pdf").glob("*.pdf"))
    if not files:
        sys.exit("فایل PDF پیدا نشد.")
    failed = False
    for pdf in files:
        if pdf.stat().st_size > LIMIT:
            print(f"{pdf.name}: بزرگ‌تر از ۵۰ مگابایت است و ارسال نشد.")
            failed = True
            continue
        for number, chat in enumerate(chats, 1):
            problem = send(token, chat, pdf)
            print(f"{pdf.name}، مقصد {number}: {problem or 'ارسال شد'}")
            failed = failed or bool(problem)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
