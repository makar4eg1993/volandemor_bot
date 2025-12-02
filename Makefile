.PHONY: help install start stop restart logs test clean new-bot docker-build docker-up docker-down

# Переменные
PYTHON = python3
VENV = venv
PIP = $(VENV)/bin/pip
PYTHON_VENV = $(VENV)/bin/python

help: ## Показать помощь
	@echo "📚 Доступные команды:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

install: ## Установить зависимости
	@echo "📦 Установка зависимостей..."
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt
	@echo "✅ Зависимости установлены!"

start: ## Запустить бота (polling)
	@echo "🚀 Запуск бота..."
	$(PYTHON_VENV) src/main.py

start-webhook: ## Запустить бота (webhook)
	@echo "🌐 Запуск бота в webhook режиме..."
	$(PYTHON_VENV) src/main_webhook.py

stop: ## Остановить бота
	@echo "🛑 Остановка бота..."
	@pkill -f "python.*main.py" || echo "Бот не запущен"

restart: stop start ## Перезапустить бота

logs: ## Показать логи
	@tail -f logs/bot.log

test: ## Запустить тесты
	@echo "🧪 Запуск тестов..."
	$(PYTHON_VENV) -m pytest tests/ -v

clean: ## Очистить временные файлы
	@echo "🧹 Очистка..."
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete
	@find . -type f -name "*.pyo" -delete
	@find . -type f -name "*.log" -delete
	@rm -rf .pytest_cache
	@rm -rf htmlcov
	@rm -rf .coverage
	@echo "✅ Очищено!"

new-bot: ## Создать новый проект бота
	@echo "🤖 Создание нового бота..."
	$(PYTHON) create_new_bot.py

docker-build: ## Собрать Docker образ
	@echo "🐳 Сборка Docker образа..."
	docker build -t telegram-bot:latest .

docker-up: ## Запустить через Docker Compose
	@echo "🐳 Запуск через Docker..."
	docker-compose up -d
	@echo "✅ Бот запущен в Docker!"

docker-down: ## Остановить Docker контейнеры
	@echo "🐳 Остановка Docker контейнеров..."
	docker-compose down

docker-logs: ## Показать Docker логи
	docker-compose logs -f bot

update: ## Обновить зависимости
	@echo "📦 Обновление зависимостей..."
	$(PIP) install --upgrade -r requirements.txt

env: ## Создать .env из примера
	@if [ ! -f .env ]; then \
		cp config/.env.example .env; \
		echo "✅ Файл .env создан. Отредактируйте его!"; \
	else \
		echo "⚠️  Файл .env уже существует"; \
	fi

db-init: ## Инициализировать базу данных
	@echo "🗄️  Инициализация базы данных..."
	@mkdir -p data
	$(PYTHON_VENV) -c "import asyncio; from src.database.connection import init_db; asyncio.run(init_db())"
	@echo "✅ База данных инициализирована!"

dev: ## Запустить в режиме разработки с перезагрузкой
	@echo "🔧 Режим разработки..."
	$(PIP) install watchdog
	$(PYTHON_VENV) -m watchdog.watchmedo auto-restart \
		--patterns="*.py" \
		--recursive \
		-- $(PYTHON_VENV) src/main.py
