# 🚀 Быстрое разворачивание новых проектов

Есть **4 способа** переиспользовать этот шаблон для новых ботов:

---

## 📋 Оглавление
1. [Скрипт автоматизации](#1-скрипт-автоматизации-самый-быстрый)
2. [GitHub Template](#2-github-template)
3. [Docker образ](#3-docker-образ)
4. [Ручное копирование](#4-ручное-копирование)

---

## 1. 🤖 Скрипт автоматизации (САМЫЙ БЫСТРЫЙ)

### Использование:

```bash
# Запусти интерактивный скрипт
python create_new_bot.py
```

### Что он спросит:

```
📝 Введите информацию о новом проекте:

Название проекта [my_telegram_bot]: tech_news_bot
Описание проекта: Bot for tech news aggregation

🤖 Настройки Telegram бота:
Bot Token: 987654321:ABCxyz...
ID или username канала: @tech_news_channel
ID группы: -1009876543210
ID модераторов: 111222333,444555666

⚙️  Дополнительные настройки:
Использовать webhook режим? [y/N]: n
Использовать PostgreSQL? [y/N]: n
Создать Docker конфигурацию? [Y/n]: y
```

### Результат:

```
✅ Проект успешно создан!

📁 Расположение: ./tech_news_bot

📋 Следующие шаги:
1. cd tech_news_bot
2. python -m venv venv
3. source venv/bin/activate
4. pip install -r requirements.txt
5. python src/main.py

🎉 Готово! Удачи с новым ботом!
```

---

## 2. 📦 GitHub Template

### Шаг 1: Создай репозиторий-шаблон

```bash
# 1. Загрузи этот проект на GitHub
git init
git add .
git commit -m "Initial commit: Telegram bot template"
git remote add origin https://github.com/yourusername/telegram-bot-template.git
git push -u origin main

# 2. В GitHub: Settings → Template repository ✅
```

### Шаг 2: Создавай новые проекты

```bash
# На GitHub нажми "Use this template" → "Create a new repository"

# Или через CLI:
gh repo create new-bot-project --template yourusername/telegram-bot-template
```

### Шаг 3: Настрой новый проект

```bash
git clone https://github.com/yourusername/new-bot-project.git
cd new-bot-project

# Отредактируй .env
cp config/.env.example .env
nano .env

# Запусти
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python src/main.py
```

---

## 3. 🐳 Docker образ (для одинаковых ботов)

### Создание базового образа:

```dockerfile
# Dockerfile.base
FROM python:3.11-slim

RUN apt-get update && apt-get install -y gcc && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/
COPY config/ ./config/

CMD ["python", "src/main.py"]
```

### Сборка базового образа:

```bash
docker build -f Dockerfile.base -t telegram-bot-base:latest .
docker push yourusername/telegram-bot-base:latest
```

### Использование для новых проектов:

```yaml
# docker-compose.yml (для нового бота)
version: '3.8'

services:
  bot:
    image: yourusername/telegram-bot-base:latest
    environment:
      - BOT_TOKEN=новый_токен
      - CHANNEL_ID=@новый_канал
      - GROUP_ID=-100новая_группа
      - MODERATOR_IDS=новые_id
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
```

```bash
# Запуск нового бота - 1 команда!
docker-compose up -d
```

---

## 4. 🔧 Ручное копирование + конфигурация

### Bash скрипт для копирования:

```bash
#!/bin/bash
# deploy_new_bot.sh

PROJECT_NAME=$1
BOT_TOKEN=$2
CHANNEL_ID=$3
GROUP_ID=$4

if [ -z "$PROJECT_NAME" ]; then
    echo "Usage: ./deploy_new_bot.sh <project_name> <bot_token> <channel_id> <group_id>"
    exit 1
fi

# Копируем шаблон
cp -r telegram_content_bot $PROJECT_NAME
cd $PROJECT_NAME

# Создаём .env
cat > .env << EOF
BOT_TOKEN=$BOT_TOKEN
CHANNEL_ID=$CHANNEL_ID
GROUP_ID=$GROUP_ID
MODERATOR_IDS=your_id_here
DATABASE_URL=sqlite+aiosqlite:///./data/bot.db
PARSE_INTERVAL_MINUTES=30
MAX_POSTS_PER_SOURCE=5
LOG_LEVEL=INFO
LOG_FILE=logs/bot.log
EOF

# Создаём venv и устанавливаем зависимости
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

echo "✅ Проект $PROJECT_NAME создан!"
echo "Для запуска: cd $PROJECT_NAME && source venv/bin/activate && python src/main.py"
```

### Использование:

```bash
chmod +x deploy_new_bot.sh

./deploy_new_bot.sh \
  "crypto_news_bot" \
  "123456:ABCdef..." \
  "@crypto_channel" \
  "-1001234567890"
```

---

## 🎯 Сравнение методов

| Метод | Скорость | Автоматизация | Сложность | Когда использовать |
|-------|----------|---------------|-----------|-------------------|
| **Скрипт Python** | ⚡⚡⚡ | ✅ | ⭐ | **Лучший для начала** |
| **GitHub Template** | ⚡⚡ | 🔶 | ⭐⭐ | Работа в команде, версионность |
| **Docker образ** | ⚡⚡⚡ | ✅ | ⭐⭐⭐ | Много одинаковых ботов |
| **Bash скрипт** | ⚡⚡ | 🔶 | ⭐⭐ | CI/CD, автоматизация на сервере |

---

## 💡 Рекомендуемый workflow

### Для 1-3 ботов:
```bash
python create_new_bot.py
# Отвечай на вопросы → готово!
```

### Для 3-10 ботов:
```bash
# Создай GitHub template один раз
# Потом для каждого нового бота:
gh repo create new-bot --template yourname/bot-template
```

### Для 10+ ботов:
```bash
# Создай Docker образ один раз
docker build -t bot-base .
docker push yourusername/bot-base

# Для каждого нового бота только docker-compose.yml:
docker-compose up -d
```

---

## 📝 Чек-лист при создании нового бота

- [ ] Создал бота через @BotFather
- [ ] Получил токен
- [ ] Создал канал и добавил бота как админа
- [ ] Создал группу с темами
- [ ] Получил ID группы через getUpdates
- [ ] Добавил темы в группе
- [ ] Получил свой Telegram ID (@userinfobot)
- [ ] Запустил create_new_bot.py
- [ ] Настроил .env
- [ ] Добавил источники через /add_source
- [ ] Протестировал модерацию

---

## 🔄 Обновление шаблона

Если ты улучшил код в одном проекте и хочешь применить к другим:

```bash
# 1. Обнови базовый шаблон
cd telegram_content_bot
git pull origin main

# 2. В каждом проекте:
cd my_bot_project
git remote add template https://github.com/yourname/telegram-bot-template.git
git fetch template
git merge template/main --allow-unrelated-histories

# 3. Разреши конфликты если есть
```

---

## 🚀 Массовое разворачивание

### Для 10 ботов сразу (bash):

```bash
#!/bin/bash
# deploy_multiple.sh

BOTS=(
  "crypto_bot:TOKEN1:@crypto_ch:-1001"
  "tech_bot:TOKEN2:@tech_ch:-1002"
  "news_bot:TOKEN3:@news_ch:-1003"
)

for bot_config in "${BOTS[@]}"; do
  IFS=':' read -r name token channel group <<< "$bot_config"
  
  ./deploy_new_bot.sh "$name" "$token" "$channel" "$group"
  
  # Запускаем в фоне
  cd "$name"
  source venv/bin/activate
  nohup python src/main.py > bot.log 2>&1 &
  cd ..
  
  echo "✅ $name запущен"
done
```

---

## 📚 Дополнительные советы

### Переменные окружения в одном месте:

Создай `bots_config.yaml`:

```yaml
bots:
  - name: crypto_news_bot
    token: "123456:ABC..."
    channel: "@crypto_news"
    group: "-1001234"
    moderators: [111222, 333444]
    
  - name: tech_news_bot
    token: "789012:XYZ..."
    channel: "@tech_news"
    group: "-1005678"
    moderators: [111222, 555666]
```

И скрипт для чтения:

```python
import yaml

with open('bots_config.yaml') as f:
    config = yaml.safe_load(f)

for bot in config['bots']:
    create_bot_project(bot)
```

---

## 🎁 Бонус: Makefile для быстрых команд

```makefile
# Makefile

.PHONY: new-bot deploy start stop logs

new-bot:
	@python create_new_bot.py

deploy:
	@echo "Деплой на сервер..."
	@scp -r . user@server:/opt/bots/$(PROJECT_NAME)

start:
	@source venv/bin/activate && python src/main.py

stop:
	@pkill -f "python src/main.py"

logs:
	@tail -f logs/bot.log
```

Использование:
```bash
make new-bot          # Создать нового бота
make start            # Запустить
make logs             # Смотреть логи
```

---

**Вопросы?** Начни с `python create_new_bot.py` - это самый простой способ! 🚀
