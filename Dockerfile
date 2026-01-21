# 1. Базовый образ
FROM python:3.11-slim

# 2. Переменные окружения
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# 3. Рабочая директория внутри контейнера
WORKDIR /app

# 4. Устанавливаем системные зависимости (минимум)
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# 5. Копируем зависимости
COPY requirements.txt .

# 6. Устанавливаем Python-зависимости
RUN pip install --no-cache-dir -r requirements.txt

# 7. Копируем весь проект
COPY . .

# 8. Открываем порт
EXPOSE 8000

# 9. Команда запуска
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
