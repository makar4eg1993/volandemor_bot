#!/usr/bin/env python3
"""
🚀 Массовое развёртывание нескольких ботов
"""
import yaml
import subprocess
import sys
from pathlib import Path
from typing import List, Dict


BOTS_CONFIG = """
# bots_config.yaml - Конфигурация для нескольких ботов

bots:
  # Бот 1: Новости крипто
  - name: crypto_news_bot
    description: "Bot for cryptocurrency news"
    token: "123456:ABC-DEF..."
    channel_id: "@crypto_news_channel"
    group_id: "-1001234567890"
    moderator_ids: "111222333,444555666"
    webhook_mode: false
    use_docker: true
    
  # Бот 2: Технологические новости
  - name: tech_news_bot
    description: "Bot for tech news"
    token: "789012:XYZ-UVW..."
    channel_id: "@tech_news_channel"
    group_id: "-1009876543210"
    moderator_ids: "111222333"
    webhook_mode: false
    use_docker: true
    
  # Бот 3: Игровые новости
  - name: gaming_news_bot
    description: "Bot for gaming news"
    token: "345678:QRS-TUV..."
    channel_id: "@gaming_news_channel"
    group_id: "-1005432109876"
    moderator_ids: "777888999"
    webhook_mode: true
    webhook_url: "https://gaming.yourdomain.com"
    use_docker: true
"""


def print_header():
    print("""
    ╔════════════════════════════════════════════════╗
    ║   🤖 Multi-Bot Deployment System               ║
    ║   Массовое развёртывание Telegram ботов        ║
    ╚════════════════════════════════════════════════╝
    """)


def create_config_example():
    """Создать пример конфигурации"""
    config_path = Path("bots_config.yaml")
    
    if config_path.exists():
        print(f"⚠️  Файл {config_path} уже существует")
        return
    
    with open(config_path, "w") as f:
        f.write(BOTS_CONFIG)
    
    print(f"✅ Создан пример конфигурации: {config_path}")
    print("📝 Отредактируйте его и запустите снова")


def load_config(config_file: str = "bots_config.yaml") -> List[Dict]:
    """Загрузить конфигурацию ботов"""
    config_path = Path(config_file)
    
    if not config_path.exists():
        print(f"❌ Файл конфигурации {config_file} не найден!")
        print("Создаю пример конфигурации...")
        create_config_example()
        sys.exit(1)
    
    with open(config_path) as f:
        config = yaml.safe_load(f)
    
    return config.get('bots', [])


def deploy_bot(bot_config: Dict, template_path: Path):
    """Развернуть одного бота"""
    name = bot_config['name']
    print(f"\n{'='*60}")
    print(f"🤖 Развёртывание: {name}")
    print(f"{'='*60}")
    
    project_path = Path.cwd() / name
    
    # Проверка существования
    if project_path.exists():
        print(f"⚠️  Директория {name} уже существует")
        response = input("Перезаписать? (y/N): ").strip().lower()
        if response != 'y':
            print(f"⏭️  Пропускаю {name}")
            return False
        
        import shutil
        shutil.rmtree(project_path)
    
    # Копируем шаблон
    print(f"📁 Копирование шаблона...")
    import shutil
    shutil.copytree(template_path, project_path)
    
    # Создаём .env
    print(f"⚙️  Создание .env файла...")
    env_content = f"""# Telegram Bot Configuration
BOT_TOKEN={bot_config['token']}
CHANNEL_ID={bot_config['channel_id']}
GROUP_ID={bot_config['group_id']}
MODERATOR_IDS={bot_config['moderator_ids']}

# Database
DATABASE_URL={bot_config.get('database_url', 'sqlite+aiosqlite:///./data/bot.db')}

# API Keys
YOUTUBE_API_KEY={bot_config.get('youtube_api_key', '')}

# Parser Settings
PARSE_INTERVAL_MINUTES={bot_config.get('parse_interval', 30)}
MAX_POSTS_PER_SOURCE={bot_config.get('max_posts', 5)}

# Logging
LOG_LEVEL={bot_config.get('log_level', 'INFO')}
LOG_FILE=logs/bot.log
"""
    
    if bot_config.get('webhook_mode', False):
        env_content += f"""
# Webhook settings
WEBHOOK_BASE_URL={bot_config.get('webhook_url', '')}
WEBAPP_HOST=0.0.0.0
WEBAPP_PORT={bot_config.get('webhook_port', 8080)}
"""
    
    with open(project_path / ".env", "w") as f:
        f.write(env_content)
    
    # Обновляем README
    readme_content = f"""# {name}

{bot_config['description']}

## 🚀 Запуск

```bash
cd {name}
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
{'python src/main_webhook.py' if bot_config.get('webhook_mode') else 'python src/main.py'}
```

## 📊 Конфигурация

- **Канал:** {bot_config['channel_id']}
- **Группа:** {bot_config['group_id']}
- **Режим:** {'Webhook' if bot_config.get('webhook_mode') else 'Polling'}
"""
    
    with open(project_path / "README.md", "w") as f:
        f.write(readme_content)
    
    # Удаляем ненужные файлы
    if not bot_config.get('use_docker', True):
        for file in ["Dockerfile", "docker-compose.yml", "nginx.conf"]:
            (project_path / file).unlink(missing_ok=True)
    
    if not bot_config.get('webhook_mode', False):
        (project_path / "src" / "main_webhook.py").unlink(missing_ok=True)
    
    print(f"✅ {name} развёрнут успешно!")
    return True


def install_dependencies(bot_name: str):
    """Установить зависимости для бота"""
    print(f"\n📦 Установка зависимостей для {bot_name}...")
    
    project_path = Path.cwd() / bot_name
    
    # Создаём venv
    subprocess.run([
        sys.executable, "-m", "venv", 
        str(project_path / "venv")
    ])
    
    # Устанавливаем зависимости
    pip_path = project_path / "venv" / "bin" / "pip"
    if not pip_path.exists():
        pip_path = project_path / "venv" / "Scripts" / "pip.exe"  # Windows
    
    subprocess.run([
        str(pip_path), "install", "-r",
        str(project_path / "requirements.txt")
    ])
    
    print(f"✅ Зависимости установлены для {bot_name}")


def start_bot(bot_name: str, webhook_mode: bool = False):
    """Запустить бота"""
    print(f"\n🚀 Запуск {bot_name}...")
    
    project_path = Path.cwd() / bot_name
    python_path = project_path / "venv" / "bin" / "python"
    
    if not python_path.exists():
        python_path = project_path / "venv" / "Scripts" / "python.exe"  # Windows
    
    main_file = "main_webhook.py" if webhook_mode else "main.py"
    
    # Запускаем в фоне
    subprocess.Popen([
        str(python_path),
        str(project_path / "src" / main_file)
    ], cwd=str(project_path))
    
    print(f"✅ {bot_name} запущен")


def main():
    """Главная функция"""
    print_header()
    
    # Путь к шаблону
    template_path = Path(__file__).parent
    
    if not template_path.exists():
        print("❌ Шаблон проекта не найден!")
        sys.exit(1)
    
    # Загружаем конфигурацию
    print("📖 Загрузка конфигурации...")
    bots = load_config()
    
    if not bots:
        print("❌ Не найдено ботов в конфигурации!")
        sys.exit(1)
    
    print(f"\n📊 Найдено ботов: {len(bots)}")
    for i, bot in enumerate(bots, 1):
        print(f"  {i}. {bot['name']} - {bot['description']}")
    
    # Спрашиваем что делать
    print("\n🤔 Что делать?")
    print("1. Развернуть все боты")
    print("2. Развернуть + установить зависимости")
    print("3. Развернуть + установить + запустить")
    print("4. Только развернуть выбранного бота")
    
    choice = input("\nВыбор [1-4]: ").strip()
    
    if choice == "4":
        print("\nВыберите бота:")
        for i, bot in enumerate(bots, 1):
            print(f"{i}. {bot['name']}")
        
        bot_idx = int(input("\nНомер бота: ").strip()) - 1
        bots = [bots[bot_idx]]
    
    # Развёртывание
    deployed = []
    for bot in bots:
        if deploy_bot(bot, template_path):
            deployed.append(bot)
    
    if not deployed:
        print("\n❌ Ни один бот не был развёрнут")
        return
    
    # Установка зависимостей
    if choice in ["2", "3"]:
        for bot in deployed:
            install_dependencies(bot['name'])
    
    # Запуск
    if choice == "3":
        for bot in deployed:
            start_bot(bot['name'], bot.get('webhook_mode', False))
    
    # Итоги
    print("\n" + "="*60)
    print("🎉 Развёртывание завершено!")
    print("="*60)
    print(f"\n✅ Развёрнуто ботов: {len(deployed)}")
    
    for bot in deployed:
        print(f"\n📁 {bot['name']}:")
        print(f"   Путь: ./{bot['name']}")
        print(f"   Запуск: cd {bot['name']} && make start")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n❌ Прервано пользователем")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
