# 🌐 Руководство по настройке Webhook

## 📋 Оглавление
1. [Когда использовать Webhook](#когда-использовать-webhook)
2. [Требования](#требования)
3. [Разработка (ngrok)](#разработка-с-ngrok)
4. [Production (VPS + SSL)](#production-vps--ssl)
5. [Docker деплой](#docker-деплой)
6. [Troubleshooting](#troubleshooting)

---

## 🤔 Когда использовать Webhook?

### ✅ **Используй Webhook если:**
- Деплоишь на VPS/облако (AWS, DigitalOcean, Heroku)
- Хочешь экономить ресурсы (меньше запросов)
- Нужна высокая производительность
- Проект в production

### ✅ **Используй Polling если:**
- Разработка на локальном компьютере
- Нет публичного IP/домена
- Простой проект для себя
- Быстрое прототипирование

---

## 📦 Требования для Webhook

1. **Публичный домен** (example.com или поддомен bot.example.com)
2. **SSL сертификат** (Let's Encrypt - бесплатно)
3. **Сервер с публичным IP** (VPS, облако)
4. **Открытый порт** (обычно 80/443)

---

## 🛠️ Способ 1: Разработка с ngrok

### Что такое ngrok?
Ngrok создаёт публичный HTTPS туннель к твоему локальному серверу.

### Установка:

```bash
# macOS
brew install ngrok

# Linux
wget https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-linux-amd64.tgz
tar xvzf ngrok-v3-stable-linux-amd64.tgz
sudo mv ngrok /usr/local/bin/

# Windows
# Скачай с https://ngrok.com/download
```

### Настройка:

1. **Зарегистрируйся на https://ngrok.com**

2. **Получи authtoken:**
   ```bash
   ngrok authtoken YOUR_AUTH_TOKEN
   ```

3. **Настрой .env:**
   ```env
   # Оставь пустым, заполним после запуска ngrok
   WEBHOOK_BASE_URL=
   WEBAPP_HOST=127.0.0.1
   WEBAPP_PORT=8080
   ```

4. **Запусти бота:**
   ```bash
   python src/main_webhook.py
   ```

5. **В другом терминале запусти ngrok:**
   ```bash
   ngrok http 8080
   ```

6. **Скопируй HTTPS URL из ngrok** (например: `https://abc123.ngrok.io`)

7. **Останови бота (Ctrl+C) и обнови .env:**
   ```env
   WEBHOOK_BASE_URL=https://abc123.ngrok.io
   ```

8. **Запусти бота снова:**
   ```bash
   python src/main_webhook.py
   ```

✅ **Готово!** Теперь Telegram будет отправлять обновления через ngrok на твой локальный сервер.

⚠️ **Важно:** При каждом перезапуске ngrok URL меняется (в бесплатной версии)!

---

## 🚀 Способ 2: Production (VPS + SSL)

### Шаг 1: Подготовка сервера

```bash
# Обновление системы
sudo apt update && sudo apt upgrade -y

# Установка зависимостей
sudo apt install -y python3 python3-pip python3-venv git nginx certbot python3-certbot-nginx
```

### Шаг 2: Клонирование проекта

```bash
cd /opt
sudo git clone https://github.com/yourusername/telegram_content_bot.git
cd telegram_content_bot

# Создание виртуального окружения
python3 -m venv venv
source venv/bin/activate

# Установка зависимостей
pip install -r requirements.txt
```

### Шаг 3: Настройка .env

```bash
sudo nano .env
```

```env
BOT_TOKEN=your_bot_token
CHANNEL_ID=@your_channel
GROUP_ID=-1001234567890
MODERATOR_IDS=123456789

DATABASE_URL=sqlite+aiosqlite:///./data/bot.db

WEBHOOK_BASE_URL=https://yourdomain.com
WEBAPP_HOST=127.0.0.1
WEBAPP_PORT=8080
```

### Шаг 4: Получение SSL сертификата

```bash
# Настройка базового nginx
sudo nano /etc/nginx/sites-available/bot

# Добавь:
server {
    listen 80;
    server_name yourdomain.com;
    
    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}

# Активируй конфиг
sudo ln -s /etc/nginx/sites-available/bot /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx

# Получи SSL через Let's Encrypt
sudo certbot --nginx -d yourdomain.com
```

### Шаг 5: Создание systemd сервиса

```bash
sudo nano /etc/systemd/system/telegram-bot.service
```

```ini
[Unit]
Description=Telegram Content Bot
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/telegram_content_bot
Environment="PATH=/opt/telegram_content_bot/venv/bin"
ExecStart=/opt/telegram_content_bot/venv/bin/python src/main_webhook.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### Шаг 6: Запуск

```bash
sudo systemctl daemon-reload
sudo systemctl enable telegram-bot
sudo systemctl start telegram-bot

# Проверка статуса
sudo systemctl status telegram-bot

# Просмотр логов
sudo journalctl -u telegram-bot -f
```

---

## 🐳 Способ 3: Docker деплой

### Локально (с ngrok):

```bash
# 1. Запусти ngrok
ngrok http 8080

# 2. Обнови .env с ngrok URL
WEBHOOK_BASE_URL=https://abc123.ngrok.io

# 3. Запусти через Docker
docker-compose up -d

# 4. Проверь логи
docker-compose logs -f
```

### На VPS (production):

```bash
# 1. Скопируй проект на сервер
scp -r telegram_content_bot user@your-server:/opt/

# 2. Подключись к серверу
ssh user@your-server

# 3. Настрой SSL сертификаты
cd /opt/telegram_content_bot
mkdir -p ssl
# Скопируй cert.pem и key.pem в ssl/

# 4. Обнови .env
nano .env
# WEBHOOK_BASE_URL=https://yourdomain.com

# 5. Обнови nginx.conf
nano nginx.conf
# Замени yourdomain.com на свой домен

# 6. Запусти
docker-compose up -d

# 7. Проверь
docker-compose ps
docker-compose logs -f bot
```

### Полезные команды Docker:

```bash
# Перезапуск
docker-compose restart

# Остановка
docker-compose down

# Просмотр логов
docker-compose logs -f bot

# Пересборка после изменений
docker-compose up -d --build
```

---

## 🔧 Troubleshooting

### Webhook не работает

1. **Проверь webhook статус:**
   ```bash
   curl https://api.telegram.org/bot<YOUR_TOKEN>/getWebhookInfo
   ```

2. **Удали webhook вручную:**
   ```bash
   curl https://api.telegram.org/bot<YOUR_TOKEN>/deleteWebhook
   ```

3. **Установи заново:**
   ```bash
   curl -X POST https://api.telegram.org/bot<YOUR_TOKEN>/setWebhook \
        -d "url=https://yourdomain.com/bot/<YOUR_TOKEN>"
   ```

### SSL ошибки

```bash
# Проверь сертификат
openssl s_client -connect yourdomain.com:443

# Обнови certbot
sudo certbot renew
```

### Порт занят

```bash
# Узнай что использует порт
sudo lsof -i :8080

# Останови процесс
sudo kill -9 <PID>
```

### Логи не появляются

```bash
# Проверь права на директорию
sudo chmod -R 755 /opt/telegram_content_bot/logs

# Проверь systemd логи
sudo journalctl -u telegram-bot -n 50
```

---

## 📊 Сравнение способов

| Способ | Сложность | Стоимость | Скорость | Для разработки | Для production |
|--------|-----------|-----------|----------|----------------|----------------|
| **Polling** | ⭐ | Бесплатно | Средняя | ✅ | ❌ |
| **Ngrok** | ⭐⭐ | Бесплатно* | Быстрая | ✅ | ❌ |
| **VPS** | ⭐⭐⭐ | $5-10/мес | Быстрая | ❌ | ✅ |
| **Docker** | ⭐⭐⭐⭐ | $5-10/мес | Быстрая | ⚠️ | ✅ |

*Ngrok бесплатный, но URL меняется при каждом перезапуске

---

## 🎯 Рекомендации

**Для разработки:**
- Начни с **Polling** (`python src/main.py`)
- Если нужно тестировать webhook → **ngrok**

**Для production:**
- Простой деплой → **VPS + systemd**
- Масштабируемость → **Docker + Docker Compose**
- Много ботов → **Kubernetes**

---

## 📚 Полезные ссылки

- [Telegram Bot API - Webhooks](https://core.telegram.org/bots/webhooks)
- [Let's Encrypt](https://letsencrypt.org/)
- [ngrok](https://ngrok.com/)
- [DigitalOcean VPS](https://www.digitalocean.com/)
- [Docker Docs](https://docs.docker.com/)

---

**Вопросы?** Проверь логи:
```bash
# Polling версия
python src/main.py

# Webhook версия
python src/main_webhook.py

# Docker
docker-compose logs -f
```
