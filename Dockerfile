FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r ./backend/requirements.txt "psycopg[binary]"

COPY data ./data
COPY backend ./backend

WORKDIR /app/backend

EXPOSE 8000

CMD ["sh", "-c", "for i in 1 2 3 4 5; do python -m app.seed && break || sleep 3; done; exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
