#!/bin/sh
# Падаем сразу, если любая команда завершилась с ошибкой (в т.ч. миграции).
set -e

# Запускаем Alembic через "python -m", чтобы текущая рабочая директория (/app)
# гарантированно оказалась в sys.path и пакет app был импортируем.
python -m alembic upgrade head

# exec заменяет shell-процесс на uvicorn, чтобы сигналы доходили до приложения.
exec uvicorn app.api:app --host 0.0.0.0 --port 8000
