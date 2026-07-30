import logging
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote


PROJECT_DIR = Path(__file__).resolve().parent

if os.name == "nt":
    VENV_PYTHON = PROJECT_DIR / ".venv" / "Scripts" / "python.exe"

    def ensure_project_python():
        current_python = Path(sys.executable).resolve()
        if VENV_PYTHON.exists() and current_python != VENV_PYTHON.resolve():
            exit_code = subprocess.call([str(VENV_PYTHON), str(Path(__file__).resolve())])
            raise SystemExit(exit_code)

    ensure_project_python()

import requests
from dotenv import load_dotenv
from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    Update,
)
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)


load_dotenv()

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
GOOGLE_SPREADSHEET = os.getenv("GOOGLE_SPREADSHEET", "").strip()
EXCEL_FILENAME = os.getenv("EXCEL_FILENAME", "report.xlsx").strip() or "report.xlsx"
PDF_FILENAME = os.getenv("PDF_FILENAME", "report.pdf").strip() or "report.pdf"
INVENTORY_REPORT_LABEL = "گزارش انبار"


def parse_allowed_user_ids() -> set[int]:
    raw = os.getenv("ALLOWED_USER_IDS", "").strip()
    if not raw:
        return set()

    user_ids: set[int] = set()
    for item in raw.split(","):
        item = item.strip()
        if item:
            user_ids.add(int(item))
    return user_ids


ALLOWED_USER_IDS = parse_allowed_user_ids()


def extract_spreadsheet_id(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("GOOGLE_SPREADSHEET is empty.")

    patterns = [
        r"/spreadsheets/d/([a-zA-Z0-9-_]+)",
        r"^([a-zA-Z0-9-_]{20,})$",
    ]

    for pattern in patterns:
        match = re.search(pattern, value)
        if match:
            return match.group(1)

    raise ValueError(
        "GOOGLE_SPREADSHEET must be a Google Sheets URL or spreadsheet ID."
    )


def is_allowed(update: Update) -> bool:
    if not ALLOWED_USER_IDS:
        return True

    user = update.effective_user
    return bool(user and user.id in ALLOWED_USER_IDS)


def build_main_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [
            [KeyboardButton(INVENTORY_REPORT_LABEL)],
        ],
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder="یک گزینه را انتخاب کنید",
    )


def build_report_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("دریافت Excel", callback_data="download:xlsx"),
                InlineKeyboardButton("دریافت PDF", callback_data="download:pdf"),
            ],
        ]
    )


async def deny_if_needed(update: Update) -> bool:
    if is_allowed(update):
        return False

    message = update.effective_message
    if message:
        await message.reply_text("شما اجازه استفاده از این ربات را ندارید.")
    return True


def export_url(file_format: str) -> str:
    spreadsheet_id = extract_spreadsheet_id(GOOGLE_SPREADSHEET)
    encoded_id = quote(spreadsheet_id, safe="")

    if file_format == "xlsx":
        return (
            f"https://docs.google.com/spreadsheets/d/{encoded_id}"
            "/export?format=xlsx"
        )

    if file_format == "pdf":
        params = (
            "format=pdf"
            "&portrait=false"
            "&fitw=true"
            "&sheetnames=false"
            "&printtitle=false"
            "&pagenumbers=false"
            "&gridlines=false"
            "&fzr=false"
        )
        return f"https://docs.google.com/spreadsheets/d/{encoded_id}/export?{params}"

    raise ValueError(f"Unsupported export format: {file_format}")


def download_export(file_format: str) -> Path:
    url = export_url(file_format)
    suffix = ".xlsx" if file_format == "xlsx" else ".pdf"

    response = requests.get(url, timeout=60)
    if response.status_code in {401, 403}:
        raise RuntimeError(
            "Google Sheets اجازه دانلود فایل را نداد. "
            "فایل را Share کنید و دسترسی را روی "
            "'Anyone with the link can view' بگذارید."
        )
    if response.status_code == 404:
        raise RuntimeError(
            "فایل Google Sheets پیدا نشد. مقدار GOOGLE_SPREADSHEET را بررسی کنید."
        )
    response.raise_for_status()

    content_type = response.headers.get("content-type", "")
    if "text/html" in content_type.lower():
        raise RuntimeError(
            "Google returned an HTML page instead of a file. "
            "Check that the Google Sheet is shared as 'Anyone with the link can view'."
        )

    temp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    try:
        temp.write(response.content)
        return Path(temp.name)
    finally:
        temp.close()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if await deny_if_needed(update):
        return

    await update.message.reply_text(
        "سلام. گزینه مورد نظر را انتخاب کنید:",
        reply_markup=build_main_keyboard(),
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if await deny_if_needed(update):
        return

    await update.message.reply_text(
        "دستورها:\n"
        "/report گزارش انبار\n"
        "/excel دریافت فایل اکسل\n"
        "/pdf دریافت فایل PDF\n"
        "/start نمایش دکمه‌ها"
    )


async def report_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if await deny_if_needed(update):
        return

    await update.message.reply_text(
        "گزارش انبار را با کدام فرمت می‌خواهید؟",
        reply_markup=build_report_keyboard(),
    )


async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if await deny_if_needed(update):
        return

    text = (update.message.text or "").strip()
    if text == INVENTORY_REPORT_LABEL:
        await report_command(update, context)
        return

    await update.message.reply_text(
        "برای دریافت فایل، دکمه گزارش انبار را بزنید.",
        reply_markup=build_main_keyboard(),
    )


async def send_file(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    file_format: str,
) -> None:
    if await deny_if_needed(update):
        return

    message = update.effective_message
    chat = update.effective_chat
    if not message or not chat:
        return

    filename = EXCEL_FILENAME if file_format == "xlsx" else PDF_FILENAME
    status_message = await message.reply_text("در حال آماده‌سازی فایل...")
    await context.bot.send_chat_action(chat_id=chat.id, action=ChatAction.UPLOAD_DOCUMENT)

    file_path: Path | None = None
    try:
        file_path = download_export(file_format)
        with file_path.open("rb") as document:
            await message.reply_document(document=document, filename=filename)
        await status_message.delete()
    except Exception as exc:
        logger.exception("Could not send %s export", file_format)
        await status_message.edit_text(
            "فایل ارسال نشد. تنظیمات لینک Google Sheets یا دسترسی فایل را بررسی کنید.\n"
            f"خطا: {exc}"
        )
    finally:
        if file_path and file_path.exists():
            file_path.unlink(missing_ok=True)


async def excel_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await send_file(update, context, "xlsx")


async def pdf_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await send_file(update, context, "pdf")


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query:
        return

    await query.answer()
    if await deny_if_needed(update):
        return

    data = query.data or ""
    if data == "menu:inventory_report":
        await query.message.reply_text(
            "گزارش انبار را با کدام فرمت می‌خواهید؟",
            reply_markup=build_report_keyboard(),
        )
    elif data == "download:xlsx":
        await send_file(update, context, "xlsx")
    elif data == "download:pdf":
        await send_file(update, context, "pdf")


def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is missing. Add it to your .env file.")
    if not GOOGLE_SPREADSHEET:
        raise RuntimeError("GOOGLE_SPREADSHEET is missing. Add it to your .env file.")

    application = Application.builder().token(BOT_TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("report", report_command))
    application.add_handler(CommandHandler("excel", excel_command))
    application.add_handler(CommandHandler("pdf", pdf_command))
    application.add_handler(CallbackQueryHandler(button_handler))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))

    print("Bot is running. Press Ctrl+C to stop.", flush=True)
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
