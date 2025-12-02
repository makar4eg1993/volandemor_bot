#!/usr/bin/env python3
"""
🚀 Быстрое разворачивание нового Telegram бота
"""
import os
import subprocess
import sys
from pathlib import Path


def print_header():
    print("""
    ╔══════════════════════════════════════════════╗
    ║   🤖 Telegram Bot Project Generator          ║
    ║   Быстрое создание нового проекта            ║
    ╚══════════════════════════════════════════════╝
    """)


def get_input(prompt, default=""):
    """Получить ввод от пользователя"""
    if default:
        user_input = input(f"{prompt} [{default}]: ").strip()
        return user_input if user_input else default
    return input(f"{prompt}: ").strip()


def get_yes_no(prompt, default=True):
    """Получить yes/no ответ"""
    default_str = "Y/n" if default else "y/N"
    response = input(f"{prompt} [{default_str}]: ").strip().lower()
    
    if not response:
        return default
    
    return response in ['y', 'yes', 'да']


def create_project():
    """Создать новый проект бота"""
    print_header()
    
    # Собираем информацию
    print("📝 Введите информацию о новом проекте:\n")
    
    project_name = get_input("Название проекта", "my_telegram_bot")
    description = get_input("Описание проекта", "Telegram bot for content moderation")
    
    print("\n🤖 Настройки Telegram бота:")
    bot_token = get_input("Bot Token (от @BotFather)")
    channel_id = get_input("ID или username канала", "@my_channel")
    group_id = get_input("ID группы", "-1001234567890")
    moderator_ids = get_input("ID модераторов (через запятую)", "123456789")
    
    print("\n⚙️  Дополнительные настройки:")
    use_webhook = get_yes_no("Использовать webhook режим?", False)
    use_postgresql = get_yes_no("Использовать PostgreSQL вместо SQLite?", False)
    use_docker = get_yes_no("Создать Docker конфигурацию?", True)
    
    # Создаём директорию проекта
    project_path = Path.cwd() / project_name
    
    if project_path.exists():
        print(f"\n❌ Директория {project_name} уже существует!")
        if not get_yes_no("Перезаписать?", False):
            print("Отменено.")
            return
    
    print(f"\n🔨 Создаю проект в {project_path}...")
    
    # Копируем шаблон
    template_path = Path(__file__).parent / "template"
    
    if not template_path.exists():
        print("❌ Шаблон не найден!")
        return
    
    # Копируем все файлы
    import shutil
    if project_path.exists():
        shutil.rmtree(project_path)
    shutil.copytree(template_path, project_path)
    
    # Создаём .env файл
    env_content = f"""# Telegram Bot Configuration
BOT_TOKEN={bot_token}
CHANNEL_ID={channel_id}
GROUP_ID={group_id}
MODERATOR_IDS={moderator_ids}

# Database
DATABASE_URL={'postgresql+asyncpg://user:password@localhost/dbname' if use_postgresql else 'sqlite+aiosqlite:///./data/bot.db'}

# API Keys
YOUTUBE_API_KEY=

# Parser Settings
PARSE_INTERVAL_MINUTES=30
MAX_POSTS_PER_SOURCE=5

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/bot.log
"""
    
    if use_webhook:
        env_content += """
# Webhook settings
WEBHOOK_BASE_URL=https://yourdomain.com
WEBAPP_HOST=0.0.0.0
WEBAPP_PORT=8080
"""
    
    with open(project_path / ".env", "w") as f:
        f.write(env_content)
    
    # Создаём README
    readme_content = f"""# {project_name}

{description}

## 🚀 Быстрый старт

### Установка зависимостей
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
pip install -r requirements.txt
```

### Запуск бота
```bash
{'python src/main_webhook.py' if use_webhook else 'python src/main.py'}
```

## 📚 Документация

- [Руководство по настройке](SETUP_GUIDE.md)
- [Webhook настройка](WEBHOOK_GUIDE.md)

## ⚙️  Конфигурация

Все настройки в файле `.env`
"""
    
    with open(project_path / "README.md", "w") as f:
        f.write(readme_content)
    
    # Удаляем ненужные файлы
    if not use_docker:
        for file in ["Dockerfile", "docker-compose.yml", "nginx.conf"]:
            (project_path / file).unlink(missing_ok=True)
    
    if not use_webhook:
        (project_path / "src" / "main_webhook.py").unlink(missing_ok=True)
        (project_path / "WEBHOOK_GUIDE.md").unlink(missing_ok=True)
    
    print("\n✅ Проект успешно создан!")
    print(f"\n📁 Расположение: {project_path}")
    
    print("\n📋 Следующие шаги:")
    print(f"1. cd {project_name}")
    print("2. python -m venv venv")
    print("3. source venv/bin/activate")
    print("4. pip install -r requirements.txt")
    print(f"5. {'python src/main_webhook.py' if use_webhook else 'python src/main.py'}")
    
    print("\n🎉 Готово! Удачи с новым ботом!")


if __name__ == "__main__":
    try:
        create_project()
    except KeyboardInterrupt:
        print("\n\n❌ Прервано пользователем")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        sys.exit(1)
