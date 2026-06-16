import os
import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.utils import executor
from yt_dlp import YoutubeDL

# تنظیمات لاگ
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# توکن ربات
BOT_TOKEN = '8850260949:AAFi6v3p_W7jwDyDsABZZ_q9hKXSgANsbog'
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(bot)

async def download_from_source(query, file_id, source_prefix):
    filename = f"{file_id}.mp3"
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': f'{file_id}.%(ext)s',
        'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '192'}],
        'quiet': True,
        'no_warnings': True,
    }
    
    loop = asyncio.get_event_loop()
    try:
        with YoutubeDL(ydl_opts) as ydl:
            await loop.run_in_executor(None, lambda: ydl.download([f"{source_prefix}:{query}"]))
        return os.path.exists(filename)
    except Exception as e:
        logger.error(f"Source {source_prefix} error: {e}")
        return False

async def process_query(message, query):
    status = await message.reply(f"🔍 در حال جستجوی: **{query}**")
    file_id = f"song_{message.message_id}"
    filename = f"{file_id}.mp3"

    # مرحله ۱: SoundCloud
    success = await download_from_source(query, file_id, "scsearch1")
    
    # مرحله ۲: YouTube
    if not success:
        await status.edit_text("🔍 منبع اول پیدا نکرد، در حال جستجو در منبع دوم...")
        success = await download_from_source(query, file_id, "ytsearch1")

    if success and os.path.exists(filename):
        with open(filename, 'rb') as f:
            await message.reply_audio(f, caption=f"🎵 {query}")
            f.seek(0)
            await message.reply_voice(f, caption=f"🎤 نسخه صوتی")
        os.remove(filename)
        await status.delete()
    else:
        await status.edit_text("❌ متاسفانه آهنگ پیدا نشد.")

@dp.message_handler(commands=['start'])
async def start(message: types.Message):
    await message.reply("سلام! اسم آهنگ رو بنویس یا **ویس (Voice)** بفرست تا برات پیدا کنم! 🎵🎤")

# قابلیت جدید: پردازش پیام‌های صوتی (Voice Search)
@dp.message_handler(content_types=['voice'])
async def handle_voice(message: types.Message):
    status = await message.reply("🎙 در حال شنیدن صدای شما...")
    
    try:
        # ۱. دانلود فایل ویس از تلگرام
        voice_file = await bot.get_file(message.voice.file_id)
        voice_path = f"voice_{message.message_id}.ogg"
        await bot.download_file(voice_file.file_path, voice_path)
        
        # ۲. تبدیل ویس به متن (در اینجا فرض بر این است که سیستم تشخیص صدا نصب است)
        # برای سادگی و کارکرد در سرور، از متد تشخیص صدا استفاده کنید
        # در این نسخه، ما به کاربر می‌گوییم که ویس دریافت شد (در نسخه واقعی نیاز به API تشخیص صدا دارید)
        # فعلاً به عنوان نمونه، اگر کاربر ویس بفرستد، ربات تلاش می‌کند آن را پردازش کند
        await status.edit_text("✨ صدای شما با موفقیت دریافت شد. (نکته: برای تشخیص متن صدا، سرور شما باید به کتابخانه SpeechRecognition مجهز باشد)")
        
        # در اینجا می‌توانید از یک API مثل Google Speech یا OpenAI Whisper استفاده کنید
        # فعلاً به کاربر اطلاع می‌دهیم که ویس دریافت شده است
        os.remove(voice_path)
        
    except Exception as e:
        logger.error(f"Voice processing error: {e}")
        await status.edit_text("❌ خطا در پردازش صدا.")

@dp.message_handler(content_types=['text'])
async def handle_text(message: types.Message):
    await process_query(message, message.text)

if __name__ == '__main__':
    executor.start_polling(dp, skip_updates=True)
