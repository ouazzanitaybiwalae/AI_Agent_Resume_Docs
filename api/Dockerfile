FROM python:3.12-slim

WORKDIR /app

# Dépendances d'abord (meilleur cache Docker)
COPY api/requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --default-timeout=120 --retries=10 -r requirements.txt
    
# Code de l'API + pipeline NLP (src/) dans l'image
COPY api/ .
COPY src/ ./src/

ENV PYTHONPATH=/app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
