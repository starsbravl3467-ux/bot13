# Telegram Video Downloader Bot

Полнофункциональный Telegram-бот для скачивания видео и аудио из различных платформ социальных сетей.

## 🚀 Особенности

✅ **Поддерживаемые платформы:**
- YouTube (включая Shorts)
- TikTok (без водяных знаков)
- Instagram (Reels, Posts)
- Twitter/X
- Facebook
- И другие (yt-dlp поддерживает 1000+ сайтов)

✅ **Функциональность:**
- Скачивание видео в формате MP4
- Скачивание аудио в формате MP3
- Inline-кнопки для выбора формата
- WebHook вместо polling (экономия ресурсов)
- Автоматическое удаление временных файлов
- Обработка ошибок и валидация URL
- Логирование всех операций
- Ограничение размера файлов (50 МБ)

---

## 📋 Требования

- Python 3.9+
- pip (менеджер пакетов Python)
- Git (для версионирования)
- Аккаунт на Vercel (бесплатно)
- Аккаунт на GitHub (бесплатно)
- Токен Telegram бота (от @BotFather)

---

## 🔑 Получение токена Telegram бота

1. Откройте Telegram и найдите **@BotFather**
2. Отправьте команду `/newbot`
3. Следуйте инструкциям (дайте боту имя и username)
4. Получите HTTP API Token (выглядит как: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)
5. **Сохраните этот токен** — он понадобится при деплое

---

## 🛠️ Локальное тестирование (опционально)

### 1. Клонируйте репозиторий
```bash
git clone https://github.com/your-username/telegram-video-bot.git
cd telegram-video-bot
```

### 2. Создайте виртуальное окружение
```bash
# На Windows:
python -m venv venv
venv\Scripts\activate

# На macOS/Linux:
python3 -m venv venv
source venv/bin/activate
```

### 3. Установите зависимости
```bash
pip install -r requirements.txt
```

### 4. Создайте .env файл
```bash
# На Windows (PowerShell):
New-Item -Path ".env" -ItemType File
# Затем отредактируйте файл и добавьте:

TOKEN=ваш_токен_здесь
WEBHOOK_URL=http://localhost:8000/api/bot
```

```bash
# На macOS/Linux:
echo "TOKEN=ваш_токен_здесь" > .env
echo "WEBHOOK_URL=http://localhost:8000/api/bot" >> .env
```

### 5. Запустите локально
```bash
python -m uvicorn api.bot:app --reload --port 8000
```

Бот будет доступен на `http://localhost:8000`

---

## 🌐 Деплой на Vercel

### Шаг 1: Подготовка GitHub репозитория

1. **Создайте новый репозиторий на GitHub:**
   - Перейдите на https://github.com/new
   - Назовите репозиторий (например: `telegram-video-bot`)
   - Выберите "Public" (для простоты)
   - Нажмите "Create repository"

2. **Инициализируйте Git локально:**
   ```bash
   cd d:\korgazmalar
   git init
   git add .
   git commit -m "Initial commit: Telegram video bot"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/telegram-video-bot.git
   git push -u origin main
   ```

   Замените `YOUR_USERNAME` на ваше имя пользователя GitHub

### Шаг 2: Подключение Vercel

1. **Создайте аккаунт на Vercel (если нет):**
   - Перейдите на https://vercel.com
   - Нажмите "Sign Up"
   - Выберите "Continue with GitHub"
   - Авторизуйтесь в GitHub

2. **Импортируйте проект на Vercel:**
   - После входа перейдите на https://vercel.com/new
   - Найдите ваш репозиторий `telegram-video-bot`
   - Нажмите "Import"

3. **Настройте переменные окружения:**
   - На странице "Configure Project" найдите раздел "Environment Variables"
   - Добавьте переменную:
     - **Name:** `TOKEN`
     - **Value:** Ваш токен от @BotFather
   - Нажмите "Add"

4. **Установите WEBHOOK_URL (опционально):**
   - После первого деплоя Vercel даст вам URL (например: `https://telegram-video-bot-xyz.vercel.app`)
   - Добавьте еще одну переменную:
     - **Name:** `WEBHOOK_URL`
     - **Value:** `https://telegram-video-bot-xyz.vercel.app/api/bot`

5. **Запустите деплой:**
   - Нажмите "Deploy"
   - Дождитесь завершения (это займет 2-3 минуты)
   - Скопируйте URL вашего приложения

### Шаг 3: Регистрация WebHook в Telegram

После успешного деплоя нужно уведомить Telegram API о webhook:

1. **Используя curl (командная строка):**
   ```bash
   curl -X POST "https://api.telegram.org/bot<YOUR_TOKEN>/setWebhook?url=https://your-project.vercel.app/api/bot"
   ```

   Замените:
   - `<YOUR_TOKEN>` на ваш токен от @BotFather
   - `your-project` на название вашего проекта на Vercel

2. **Или через Python скрипт:**
   ```python
   import requests
   
   token = "ваш_токен"
   webhook_url = "https://your-project.vercel.app/api/bot"
   
   url = f"https://api.telegram.org/bot{token}/setWebhook"
   params = {"url": webhook_url}
   
   response = requests.post(url, params=params)
   print(response.json())
   ```

3. **Или открыть в браузере:**
   ```
   https://api.telegram.org/bot<YOUR_TOKEN>/setWebhook?url=https://your-project.vercel.app/api/bot
   ```

---

## ✅ Проверка

1. **Откройте Telegram и найдите вашего бота:**
   - Найдите бота по username, который вы создали (@your_bot_username)

2. **Отправьте /start:**
   ```
   /start
   ```
   Должно показаться приветственное сообщение

3. **Отправьте ссылку на видео:**
   ```
   https://www.youtube.com/watch?v=dQw4w9WgXcQ
   ```
   Бот должен предложить выбор формата (Видео/Аудио)

4. **Выберите формат:**
   - Нажмите на кнопку "🎥 Видео" или "🎵 Аудио"
   - Дождитесь скачивания и загрузки на Telegram

---

## 📁 Структура проекта

```
telegram-video-bot/
├── api/
│   └── bot.py                 # Основной код бота
├── requirements.txt           # Зависимости Python
├── vercel.json               # Конфигурация для Vercel
├── .gitignore                # Файлы для игнорирования в Git
└── README.md                 # Этот файл
```

---

## 🔧 Переменные окружения

| Переменная | Описание | Пример |
|-----------|---------|--------|
| `TOKEN` | Токен Telegram бота (обязательно) | `123456789:ABCdef...` |
| `WEBHOOK_URL` | URL вашего webhook (опционально) | `https://your-project.vercel.app/api/bot` |
| `PORT` | Порт сервера (обычно 8000) | `8000` |

---

## ⚙️ Конфигурация в коде

Вы можете отредактировать параметры в `api/bot.py`:

```python
# Максимальный размер видео (50 МБ по лимиту Telegram)
MAX_VIDEO_SIZE = 50 * 1024 * 1024

# Максимальный размер аудио
MAX_AUDIO_SIZE = 50 * 1024 * 1024

# Таймаут скачивания (300 сек = 5 минут)
DOWNLOAD_TIMEOUT = 300

# Таймаут загрузки на Telegram
UPLOAD_TIMEOUT = 300
```

---

## 🚨 Возможные ошибки и решения

### "❌ Переменная окружения TOKEN не установлена!"
**Решение:** Добавьте переменную `TOKEN` в Environment Variables на Vercel с вашим токеном

### "❌ Невалидный формат URL"
**Решение:** Убедитесь, что ссылка полная и начинается с `https://`

### "❌ Видео недоступно (приватное, удалено или заблокировано)"
**Решение:** Видео приватное, удалено или заблокировано в вашем регионе

### "❌ Размер файла превышает лимит"
**Решение:** Telegram ограничивает размер файла до 50 МБ

### Build fails на Vercel
**Решение:** Проверьте, что все зависимости в `requirements.txt` написаны корректно

---

## 📊 Логирование

Бот логирует все операции. Логи можно просмотреть:
- Локально: в консоли при запуске
- На Vercel: в панели управления проекта (Deployments → Logs)

Формат логов:
```
2024-01-31 10:30:45,123 - root - INFO - Получено сообщение от 123456789: https://youtube.com...
2024-01-31 10:30:46,456 - root - INFO - Начинаю скачивание video с https://youtube.com...
2024-01-31 10:31:02,789 - root - INFO - Успешно скачан video: /tmp/tmpXXXXXX/video.mp4 (25 МБ)
```

---

## 🔐 Безопасность

✅ **Что реализовано:**
- Токен хранится в Environment Variables (не в коде)
- Входная валидация URL
- Обработка исключений
- Автоматическое удаление временных файлов
- Логирование всех операций

⚠️ **Рекомендации:**
- Не делитесь своим токеном ни с кем
- Используйте приватный репозиторий на GitHub
- Регулярно проверяйте логи на Vercel

---

## 💡 Дополнительно

### Использование proxy (если нужно)
В `api/bot.py` найдите функцию `download_video` и добавьте:
```python
ydl_opts['proxy'] = 'http://proxy-ip:port'
```

### Ограничение частоты запросов
Можно добавить rate-limiting в обработчик webhook

### Сохранение статистики
Можно добавить запись в БД (например, Supabase или Firebase)

### Расширение под другие платформы
yt-dlp поддерживает 1000+ платформ. Просто отправляйте любой URL!

---

## 📞 Поддержка

Если возникают проблемы:
1. Проверьте логи на Vercel
2. Убедитесь, что переменные окружения установлены
3. Попробуйте пересоздать WebHook через API Telegram
4. Проверьте, что Python версия 3.11+ на Vercel

---

## 📄 Лицензия

MIT License - вольны использовать в личных и коммерческих целях

---

## 🎉 Готово!

Ваш бот работает и готов к использованию. Наслаждайтесь быстрым скачиванием видео! 🚀
