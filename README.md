# Telegram Content Bot

Бот для парсинга контента из социальных сетей (YouTube, Instagram, TikTok) с модерацией и автопостингом в Telegram канал и группу.

## Структура проекта

```
telegram_content_bot/
├── src/
│   ├── bot/                    # Telegram бот
│   │   ├── __init__.py
│   │   ├── handlers.py         # Обработчики команд и сообщений
│   │   ├── keyboards.py        # Клавиатуры для бота
│   │   ├── moderation.py       # Логика модерации контента
│   │   └── publisher.py        # Публикация в канал и группу
│   │
│   ├── parsers/                # Парсеры контента
│   │   ├── __init__.py
│   │   ├── base_parser.py      # Базовый класс парсера
│   │   ├── youtube_parser.py   # Парсер YouTube
│   │   ├── instagram_parser.py # Парсер Instagram
│   │   └── tiktok_parser.py    # Парсер TikTok
│   │
│   ├── database/               # Работа с БД
│   │   ├── __init__.py
│   │   ├── models.py           # SQLAlchemy модели
│   │   ├── crud.py             # CRUD операции
│   │   └── connection.py       # Подключение к БД
│   │
│   ├── services/               # Бизнес-логика
│   │   ├── __init__.py
│   │   ├── content_service.py  # Работа с контентом
│   │   ├── scheduler.py        # Планировщик задач
│   │   └── notification.py     # Уведомления
│   │
│   ├── utils/                  # Утилиты
│   │   ├── __init__.py
│   │   ├── logger.py           # Логирование
│   │   ├── validators.py       # Валидаторы
│   │   └── helpers.py          # Вспомогательные функции
│   │
│   └── main.py                 # Точка входа
│
├── config/
│   ├── config.py               # Конфигурация приложения
│   └── .env.example            # Пример переменных окружения
│
├── tests/                      # Тесты
│   ├── __init__.py
│   ├── test_parsers.py
│   ├── test_bot.py
│   └── test_database.py
│
├── logs/                       # Логи
├── data/                       # Временные данные и медиа
├── requirements.txt            # Зависимости Python
├── .env                        # Переменные окружения (не коммитить!)
├── .gitignore
└── README.md
```

## Основные компоненты

### 1. Парсеры
- YouTube Parser: парсинг видео по ключевым словам
- Instagram Parser: парсинг постов и сторис
- TikTok Parser: парсинг видео

### 2. Модерация
- Бот отправляет спарсенный контент модераторам
- Модераторы могут одобрить или отклонить
- Система выбора темы для публикации

### 3. Публикация
- Автопост в Telegram канал
- Автопост в соответствующую тему группы
- Ссылка из канала на обсуждение в группе

## Установка

```bash
# Клонировать репозиторий
git clone <your-repo>
cd telegram_content_bot

# Создать виртуальное окружение
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows

# Установить зависимости
pip install -r requirements.txt

# Настроить переменные окружения
cp config/.env.example .env
# Отредактировать .env файл

# Запустить бота
python src/main.py
```

## Конфигурация

Создайте `.env` файл в корне проекта:

```env
BOT_TOKEN=your_bot_token
CHANNEL_ID=@your_channel
GROUP_ID=-100xxxxxxxxx
MODERATOR_IDS=123456789,987654321

DATABASE_URL=sqlite:///./data/bot.db
# или
# DATABASE_URL=postgresql://user:password@localhost/dbname

YOUTUBE_API_KEY=your_api_key
```

## Использование

1. Запустите бота: `python src/main.py`
2. Настройте темы в группе
3. Добавьте источники для парсинга
4. Контент автоматически парсится и отправляется на модерацию
5. После одобрения публикуется в канал и группу

## Технологии

- **aiogram** - Telegram Bot API
- **SQLAlchemy** - ORM для работы с БД
- **APScheduler** - планировщик задач
- **yt-dlp** - парсинг YouTube
- **instaloader** - парсинг Instagram
- **TikTokApi** - парсинг TikTok
