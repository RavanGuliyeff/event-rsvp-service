FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000 \
    DATABASE_PATH=/data/rsvp.db \
    LOG_LEVEL=INFO \
    RATE_LIMIT_PER_MINUTE=60 \
    REQUEST_TIMEOUT_SECONDS=5

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/
RUN useradd --create-home --uid 10001 app && mkdir -p /data && chown app /data
USER app

ENV PYTHONPATH=/app/src
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import os,urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/health', timeout=2)"
CMD ["sh", "-c", "uvicorn rsvp.main:app --host 0.0.0.0 --port ${PORT} --no-access-log"]
