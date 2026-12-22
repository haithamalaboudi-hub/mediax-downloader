
import os
import asyncio
import tempfile
from pathlib import Path

import yt_dlp
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters
)

TOKEN = os.environ.get("BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "أهلاً بك في MediaX Downloader 🎬\n\n"
        "أرسل رابط الفيديو حتى نجهزه للتحميل."
    )

async def receive_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()

    if not url.startswith(("https://", "http://")):
        await update.message.reply_text("أرسل رابطاً صحيحاً من فضلك.")
        return

    context.user_data["url"] = url

    keyboard = [
        [InlineKeyboardButton("360p", callback_data="360"),
         InlineKeyboardButton("480p", callback_data="480")],
        [InlineKeyboardButton("720p HD", callback_data="720"),
         InlineKeyboardButton("1080p Full HD", callback_data="1080")],
        [InlineKeyboardButton("أعلى جودة متاحة", callback_data="best")]
    ]

    await update.message.reply_text(
        "🎬 اختر دقة الفيديو:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

def download_video(url, quality, folder):
    height = None if quality == "best" else int(quality)

    if height:
        fmt = (
            f"bestvideo[height<={height}]+bestaudio/"
            f"best[height<={height}]/best"
        )
    else:
        fmt = "bestvideo+bestaudio/best"

    options = {
        "format": fmt,
        "outtmpl": str(Path(folder) / "video.%(ext)s"),
        "merge_output_format": "mp4",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "socket_timeout": 25,
        "max_filesize": 45 * 1024 * 1024,
    }

    with yt_dlp.YoutubeDL(options) as ydl:
        ydl.download([url])

    files = list(Path(folder).glob("video.*"))
    if not files:
        raise Exception("لم يتم العثور على ملف الفيديو.")

    return str(files[0])

async def choose_quality(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    quality = query.data
    url = context.user_data.get("url")

    if not url:
        await query.edit_message_text("أرسل الرابط من جديد.")
        return

    await query.edit_message_text("⏳ جاري تجهيز الفيديو...")

    try:
        with tempfile.TemporaryDirectory() as folder:
            file_path = await asyncio.to_thread(
                download_video, url, quality, folder
            )

            await query.message.reply_video(
                video=open(file_path, "rb"),
                caption="✅ MediaX Downloader"
            )

    except Exception:
        await query.message.reply_text(
            "تعذر تحميل الفيديو. قد تكون المنصة غير مدعومة "
            "أو الرابط غير متاح أو الملف كبيراً."
        )

async def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN غير مضبوط")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(choose_quality))
    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND, receive_link
    ))

    print("MediaX Downloader is running...")
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())
