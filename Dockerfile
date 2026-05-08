FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Сначала зависимости — слой кешируется отдельно от кода
COPY requirements.txt ./
RUN pip install -r requirements.txt

# Дальше код и ассеты
COPY app ./app
COPY assets ./assets

# Непривилегированный пользователь
RUN useradd --create-home --shell /usr/sbin/nologin botuser \
    && chown -R botuser:botuser /app
USER botuser

# Хранилище SQLite будет внутри /app — пробрасывайте том /app/data, если нужна персистентность
ENV DB_PATH=/app/data/bot.sqlite3
RUN mkdir -p /app/data

CMD ["python", "-m", "app.main"]
