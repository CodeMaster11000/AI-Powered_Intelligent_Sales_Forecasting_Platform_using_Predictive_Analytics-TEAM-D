FROM python:3.13-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY requirements.txt ./
COPY db/requirements.txt ./db/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py app.py alembic.ini ./
COPY .streamlit ./.streamlit
COPY alembic ./alembic
COPY api ./api
COPY db ./db
COPY ui ./ui

EXPOSE 8001 8501

CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
