# ربات تلگرام ارسال فایل Google Sheets به صورت Excel یا PDF

این ربات با هر درخواست کاربر، فایل Google Sheets را تازه از گوگل می‌گیرد و همان لحظه به صورت `xlsx` یا `pdf` برای کاربر می‌فرستد.

> نکته مهم: این نسخه برای فایل‌های Google Sheets ساخته شده است. اگر فایل شما یک `.xlsx` معمولی داخل Google Drive است، آن را در Google Drive باز کنید و از مسیر `File > Save as Google Sheets` یا `Open with > Google Sheets` به Google Sheets تبدیل کنید تا خروجی PDF هم درست کار کند.

## 1. ساخت ربات در تلگرام

1. در تلگرام به `@BotFather` پیام بدهید.
2. دستور `/newbot` را بزنید.
3. اسم و username ربات را انتخاب کنید.
4. BotFather یک توکن می‌دهد؛ چیزی شبیه این:

```text
123456789:AAExampleToken...
```

این توکن را نگه دارید.

## 2. آماده کردن فایل Google Sheets

1. فایل اکسل را در Google Drive باز کنید.
2. اگر فایل `.xlsx` است، آن را با Google Sheets باز/تبدیل کنید.
3. از دکمه `Share` دسترسی را روی یکی از این حالت‌ها بگذارید:
   - `Anyone with the link can view`
   - یا اگر نمی‌خواهید عمومی باشد، باید نسخه پیشرفته‌تر با Google Drive API و Service Account بسازید.
4. لینک فایل را کپی کنید. مثال:

```text
https://docs.google.com/spreadsheets/d/1abcDEFghiJKLmnop/edit
```

## 3. نصب Python

اگر Python نصب نیست، نسخه 3.10 یا جدیدتر را نصب کنید:

[https://www.python.org/downloads/](https://www.python.org/downloads/)

بعد در PowerShell بررسی کنید:

```powershell
python --version
```

## 4. نصب پروژه

داخل همین پوشه اجرا کنید:

```powershell
cd "C:\Users\ASUS\Documents\New project\telegram_drive_bot"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

اگر PowerShell اجازه اجرای activate نداد، این دستور را یک بار اجرا کنید:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

سپس دوباره:

```powershell
.\.venv\Scripts\Activate.ps1
```

## 5. تنظیم فایل `.env`

از فایل نمونه یک کپی بسازید:

```powershell
Copy-Item .env.example .env
```

فایل `.env` را باز کنید و این مقدارها را پر کنید:

```env
TELEGRAM_BOT_TOKEN=توکن_ربات_از_BotFather
GOOGLE_SPREADSHEET=لینک_یا_ID_گوگل_شیت
ALLOWED_USER_IDS=
EXCEL_FILENAME=report.xlsx
PDF_FILENAME=report.pdf
```

اگر می‌خواهید فقط کاربران خاصی بتوانند از ربات استفاده کنند، آیدی عددی تلگرام آن‌ها را در `ALLOWED_USER_IDS` بگذارید:

```env
ALLOWED_USER_IDS=123456789,987654321
```

برای پیدا کردن آیدی عددی خودتان می‌توانید به ربات `@userinfobot` پیام بدهید.

## 6. اجرای ربات

قبل از اجرای ربات، دسترسی Google Sheets را تست کنید:

```powershell
python test_google_access.py
```

اگر خروجی شبیه این بود، فایل گوگل درست در دسترس است:

```text
XLSX OK - downloaded ...
PDF OK - downloaded ...
```

اگر خطای `Google Sheets اجازه دانلود فایل را نداد` گرفتید، یعنی فایل هنوز برای لینک عمومی قابل مشاهده نیست.

```powershell
python bot.py
```

اگر همه چیز درست باشد، پیام زیر را می‌بینید:

```text
Bot is running. Press Ctrl+C to stop.
```

حالا در تلگرام به ربات خودتان پیام `/start` بدهید. بعد از آن یک کیبورد دائمی کنار محل تایپ نمایش داده می‌شود که دکمه `گزارش انبار` دارد. با زدن این دکمه، ربات فرمت PDF یا Excel را از کاربر می‌پرسد.

## دستورهای ربات

- `/start` نمایش دکمه‌ها
- دکمه `گزارش انبار` نمایش انتخاب فرمت گزارش
- `/excel` ارسال خروجی اکسل
- `/pdf` ارسال خروجی PDF
- `/help` راهنما

## نکته‌های خطایابی

- اگر PDF یا Excel ارسال نشد، مطمئن شوید فایل Google Sheets با لینک عمومی قابل مشاهده است.
- اگر خطای `TELEGRAM_BOT_TOKEN is missing` گرفتید، فایل `.env` درست ساخته نشده یا توکن داخل آن نیست.
- اگر فایل خیلی بزرگ باشد، تلگرام یا گوگل ممکن است ارسال/دانلود را محدود کند.
- برای اجرای دائمی، باید ربات را روی یک سرور یا VPS روشن بگذارید. روی کامپیوتر شخصی فقط تا وقتی PowerShell باز و برنامه در حال اجراست، ربات کار می‌کند.
