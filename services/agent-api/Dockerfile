FROM python:3.12-slim AS base

# --------------------------------------------------
# 1. Base stage (shared deps)
# --------------------------------------------------
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    vim \
    tree \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
RUN pip install --no-cache-dir --default-timeout=100 --retries=5 --upgrade pip

COPY requirements.txt .
RUN pip install --no-cache-dir --default-timeout=100 --retries=5 -r requirements.txt

# -----------------------------
# 2. Test stage
# -----------------------------
FROM base AS test

COPY requirements-test.txt .
RUN pip install --no-cache-dir --default-timeout=100 --retries=5 -r requirements-test.txt

COPY app ./app
COPY scripts ./scripts
COPY tests ./tests
COPY pytest.ini ./

ENV PYTHONPATH=/app

CMD ["pytest", "-vv"]

# -----------------------------
# 3. Runtime stage (clean image)
# -----------------------------
FROM base AS runtime

COPY app ./app

ENV PYTHONPATH=/app

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
