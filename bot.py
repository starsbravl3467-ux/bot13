"""
Telegram Bot для скачивания видео и аудио из различных платформ
Поддерживаемые платформы: YouTube, TikTok, Instagram, Twitter/X, Facebook и другие
Использует yt-dlp для скачивания контента
Работает через WebHook на Vercel с FastAPI
"""

import os
import json
import logging
import tempfile
import subprocess
from pathlib import Path
from typing import Optional, Dict, Tuple
from datetime import datetime
from urllib.parse import urlparse

from fastapi import FastAPI, Request
from telegram import Update, Chat, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, ContextTypes, CallbackQueryHandler
import yt_dlp
import requests
from dotenv import load_dotenv

# Загрузка переменных окружения
load_dotenv()

# Конфигурация логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==================== КОНФИГУРАЦИЯ ====================
BOT_TOKEN = os.getenv("TOKEN")
if not BOT_TOKEN:
    raise ValueError("⚠️ Переменная окружения TOKEN не установлена!")

# В локальной разработке используем WEBHOOK_URL, в Vercel берем из окружения
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "https://your-project.vercel.app/api/bot")
WEBHOOK_PATH = "/api/bot"

# Максимальные размеры файлов (Telegram лимит 50 МБ)
MAX_VIDEO_SIZE = 50 * 1024 * 1024  # 50 МБ
MAX_AUDIO_SIZE = 50 * 1024 * 1024  # 50 МБ

# Таймауты
DOWNLOAD_TIMEOUT = 300  # 5 минут
UPLOAD_TIMEOUT = 300   # 5 минут

# ==================== ИНИЦИАЛИЗАЦИЯ ====================
app = FastAPI()
application = Application.builder().token(BOT_TOKEN).build()

# ==================== ОБРАБОТЧИКИ CALLBACK ====================
async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработка нажатия на inline-кнопки (Видео/Аудио)"""
    query = update.callback_query
    await query.answer()
    
    # Получаем режим (video или audio)
    mode = query.data.split("_")[1]
    
    # Получаем URL из context
    url = context.user_data.get("last_url")
    
    if not url:
        await query.edit_message_text(text="❌ Ошибка: ссылка потеряна. Отправьте ссылку заново.")
        return
    
    await query.edit_message_text(text="⏳ Обработка...\n🔄 Получение информации о видео...")
    
    # Скачиваем в выбранном режиме
    await download_and_send(update, context, url, mode)


# ==================== ОСНОВНЫЕ ФУНКЦИИ ====================

def get_platform(url: str) -> str:
    """
    Определяет платформу по URL
    
    Args:
        url: URL для анализа
        
    Returns:
        Название платформы
    """
    url_lower = url.lower()
    
    platforms = {
        "youtube.com": "YouTube",
        "youtu.be": "YouTube",
        "tiktok.com": "TikTok",
        "vm.tiktok.com": "TikTok",
        "vt.tiktok.com": "TikTok",
        "instagram.com": "Instagram",
        "twitter.com": "Twitter/X",
        "x.com": "Twitter/X",
        "facebook.com": "Facebook",
        "fb.watch": "Facebook",
    }
    
    for domain, platform in platforms.items():
        if domain in url_lower:
            return platform
    
    return "Unknown"


def validate_url(url: str) -> Tuple[bool, str]:
    """
    Проверяет валидность URL
    
    Args:
        url: URL для проверки
        
    Returns:
        Tuple (валидна ли ссылка, сообщение об ошибке)
    """
    try:
        result = urlparse(url)
        if not all([result.scheme, result.netloc]):
            return False, "❌ Невалидный формат URL. Используйте полный URL (https://...)"
        
        if result.scheme not in ["http", "https"]:
            return False, "❌ Поддерживаются только http и https ссылки"
        
        return True, ""
    except Exception as e:
        logger.error(f"Ошибка валидации URL: {e}")
        return False, f"❌ Ошибка при проверке URL: {str(e)}"


def download_video(url: str, output_path: str, mode: str = "video") -> Tuple[Optional[str], Optional[str]]:
    """
    Скачивает видео или аудио с помощью yt-dlp
    
    Args:
        url: URL видео
        output_path: Путь для сохранения
        mode: "video" или "audio"
        
    Returns:
        Tuple (путь к файлу, сообщение об ошибке или None)
    """
    try:
        logger.info(f"Начинаю скачивание {mode} с {url}")
        
        # Конфигурация yt-dlp
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'socket_timeout': DOWNLOAD_TIMEOUT,
            'http_chunk_size': 1024 * 1024,
            'format': 'best[filesize<?50M]' if mode == "video" else 'bestaudio[filesize<?50M]',
            'outtmpl': os.path.join(output_path, '%(title)s.%(ext)s'),
            'postprocessors': [],
            'max_filesize': MAX_VIDEO_SIZE if mode == "video" else MAX_AUDIO_SIZE,
            'restrictfilenames': True,
            'quiet': False,
            'no_warnings': False,
        }
        
        # Если режим аудио, добавляем постпроцессор
        if mode == "audio":
            ydl_opts['postprocessors'] = [
                {
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }
            ]
            ydl_opts['format'] = 'bestaudio/best'
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            
            # Получаем путь к скачанному файлу
            if mode == "audio":
                # Для аудио yt-dlp конвертирует в mp3
                filename = ydl.prepare_filename(info)
                # Заменяем расширение на mp3
                file_path = os.path.splitext(filename)[0] + '.mp3'
            else:
                file_path = ydl.prepare_filename(info)
            
            # Проверяем размер файла
            file_size = os.path.getsize(file_path)
            max_size = MAX_AUDIO_SIZE if mode == "audio" else MAX_VIDEO_SIZE
            
            if file_size > max_size:
                os.remove(file_path)
                return None, f"❌ Размер файла ({file_size // (1024*1024)} МБ) превышает лимит ({max_size // (1024*1024)} МБ)"
            
            logger.info(f"Успешно скачан {mode}: {file_path} ({file_size // (1024*1024)} МБ)")
            return file_path, None
            
    except yt_dlp.utils.DownloadError as e:
        logger.error(f"Ошибка yt-dlp: {e}")
        return None, "❌ Видео недоступно (приватное, удалено или заблокировано)"
    except Exception as e:
        logger.error(f"Ошибка при скачивании: {e}")
        return None, f"❌ Ошибка скачивания: {str(e)[:100]}"


def cleanup_file(file_path: Optional[str]) -> None:
    """
    Удаляет временный файл
    
    Args:
        file_path: Путь к файлу
    """
    if file_path and os.path.exists(file_path):
        try:
            os.remove(file_path)
            logger.info(f"Удален временный файл: {file_path}")
        except Exception as e:
            logger.error(f"Ошибка при удалении файла {file_path}: {e}")


# ==================== ОБРАБОТЧИК СКАЧИВАНИЯ И ОТПРАВКИ ====================

async def download_and_send(update: Update, context: ContextTypes.DEFAULT_TYPE, url: str, mode: str = "video") -> None:
    """
    Скачивает видео/аудио и отправляет пользователю
    
    Args:
        update: Update от Telegram
        context: Контекст
        url: URL видео
        mode: "video" или "audio"
    """
    chat_id = update.effective_chat.id
    message_id = update.effective_message.message_id if update.effective_message else None
    
    # Создаем временную директорию
    temp_dir = tempfile.mkdtemp()
    file_path = None
    
    try:
        # Проверяем валидность URL
        is_valid, error_msg = validate_url(url)
        if not is_valid:
            await context.bot.send_message(chat_id=chat_id, text=error_msg)
            return
        
        platform = get_platform(url)
        
        # Обновляем статус
        status_msg = f"⏳ Обработка ({platform})...\n🔄 Получение информации о видео..."
        if message_id:
            await context.bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                text=status_msg
            )
        else:
            await context.bot.send_message(chat_id=chat_id, text=status_msg)
        
        # Скачиваем файл
        file_path, error = download_video(url, temp_dir, mode)
        
        if error:
            await context.bot.send_message(chat_id=chat_id, text=error)
            return
        
        # Обновляем статус
        status_msg = f"⏳ Загрузка на Telegram...\n📤 Это может занять время"
        if message_id:
            await context.bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                text=status_msg
            )
        
        # Получаем информацию о файле
        file_size = os.path.getsize(file_path)
        file_name = os.path.basename(file_path)
        
        # Отправляем файл
        if mode == "audio":
            with open(file_path, 'rb') as f:
                await context.bot.send_audio(
                    chat_id=chat_id,
                    audio=f,
                    title=file_name,
                    timeout=UPLOAD_TIMEOUT
                )
        else:
            with open(file_path, 'rb') as f:
                await context.bot.send_video(
                    chat_id=chat_id,
                    video=f,
                    timeout=UPLOAD_TIMEOUT
                )
        
        # Успешно
        success_msg = f"✅ Готово!\n📁 {file_name}\n📊 Размер: {file_size // (1024*1024)} МБ"
        if message_id:
            await context.bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                text=success_msg
            )
        else:
            await context.bot.send_message(chat_id=chat_id, text=success_msg)
        
        logger.info(f"Файл успешно отправлен пользователю {chat_id}")
        
    except requests.exceptions.Timeout:
        await context.bot.send_message(
            chat_id=chat_id,
            text="⏱️ Истекло время загрузки. Попробуйте файл меньшего размера"
        )
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
        await context.bot.send_message(
            chat_id=chat_id,
            text=f"❌ Критическая ошибка: {str(e)[:100]}"
        )
    finally:
        # Очищаем временные файлы
        if file_path:
            cleanup_file(file_path)
        try:
            os.rmdir(temp_dir)
        except:
            pass


# ==================== WEBHOOK ОБРАБОТЧИК ====================

@app.post(WEBHOOK_PATH)
async def webhook(request: Request) -> dict:
    """
    Обработчик WebHook от Telegram
    Получает JSON с обновлением и обрабатывает его
    """
    try:
        data = await request.json()
        update = Update.de_json(data, application.bot)
        
        if update.message and update.message.text:
            chat_id = update.effective_chat.id
            user_text = update.message.text.strip()
            
            logger.info(f"Получено сообщение от {chat_id}: {user_text[:50]}")
            
            # Обработка команд
            if user_text.startswith("/start"):
                welcome_text = (
                    "👋 Добро пожаловать!\n\n"
                    "Я помогу тебе скачать видео и аудио из:\n"
                    "🎥 YouTube (включая Shorts)\n"
                    "🎬 TikTok (без водяных знаков)\n"
                    "📸 Instagram (Reels, Posts)\n"
                    "🐦 Twitter/X\n"
                    "📱 Facebook\n\n"
                    "💡 Просто отправь ссылку на видео, и я помогу скачать его!"
                )
                await application.bot.send_message(chat_id=chat_id, text=welcome_text)
                return {"ok": True}
            
            elif user_text.startswith("/help"):
                help_text = (
                    "📖 Инструкция:\n\n"
                    "1️⃣ Отправьте ссылку на видео\n"
                    "2️⃣ Выберите формат (видео или аудио)\n"
                    "3️⃣ Подождите, пока я скачаю файл\n"
                    "4️⃣ Получите файл в формате MP4 или MP3\n\n"
                    "⚠️ Ограничения:\n"
                    "• Максимальный размер: 50 МБ\n"
                    "• Время обработки: до 5 минут\n"
                    "• Поддерживаются только публичные видео"
                )
                await application.bot.send_message(chat_id=chat_id, text=help_text)
                return {"ok": True}
            
            # Проверяем, это ли URL
            elif user_text.startswith(("http://", "https://")):
                # Сохраняем URL в контексте пользователя
                context_obj = application.user_data[chat_id] = {}
                context_obj["last_url"] = user_text
                
                # Создаем inline-кнопки для выбора режима
                keyboard = [
                    [
                        InlineKeyboardButton("🎥 Видео", callback_data="mode_video"),
                        InlineKeyboardButton("🎵 Аудио (MP3)", callback_data="mode_audio")
                    ]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                platform = get_platform(user_text)
                message_text = f"📌 {platform}\n\nВыберите формат скачивания:"
                
                await application.bot.send_message(
                    chat_id=chat_id,
                    text=message_text,
                    reply_markup=reply_markup
                )
                return {"ok": True}
            
            else:
                error_text = (
                    "❌ Ошибка: введите ссылку\n\n"
                    "Поддерживаемые платформы:\n"
                    "• youtube.com\n"
                    "• tiktok.com\n"
                    "• instagram.com\n"
                    "• twitter.com / x.com\n"
                    "• facebook.com\n\n"
                    "📝 Пример: https://www.youtube.com/watch?v=..."
                )
                await application.bot.send_message(chat_id=chat_id, text=error_text)
                return {"ok": True}
        
        # Обработка callback-кнопок
        elif update.callback_query:
            await button_callback(update, application.context)
        
        return {"ok": True}
        
    except Exception as e:
        logger.error(f"Ошибка в webhook: {e}")
        return {"ok": False, "error": str(e)}


# ==================== ИНИЦИАЛИЗАЦИЯ ====================

@app.on_event("startup")
async def startup():
    """Инициализация при запуске"""
    try:
        # Добавляем обработчик callback-кнопок
        application.add_handler(CallbackQueryHandler(button_callback))
        
        # Устанавливаем WebHook
        await application.bot.set_webhook(
            url=WEBHOOK_URL,
            allowed_updates=["message", "callback_query"],
            drop_pending_updates=True
        )
        logger.info(f"✅ WebHook установлен: {WEBHOOK_URL}")
        
        # Получаем информацию о боте
        bot_info = await application.bot.get_me()
        logger.info(f"✅ Бот запущен: @{bot_info.username}")
        
    except Exception as e:
        logger.error(f"❌ Ошибка при инициализации: {e}")


@app.on_event("shutdown")
async def shutdown():
    """Очистка при завершении"""
    await application.bot.delete_webhook()
    logger.info("⏹️ WebHook удален, бот остановлен")


@app.get("/health")
async def health_check():
    """Проверка здоровья приложения"""
    return {"status": "ok", "timestamp": datetime.now().isoformat()}


# ==================== ТОЧКА ВХОДА ====================

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
