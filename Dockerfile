# syntax=docker/dockerfile:1.6
# ---- base image ----------------------------------------------------------
FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# OS deps for lightgbm/xgboost
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgomp1 build-essential curl \
    && rm -rf /var/lib/apt/lists/*

# ---- python deps (cached layer) -----------------------------------------
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# ---- application --------------------------------------------------------
COPY . .

# Keep artifacts outside the image; mount at runtime.
VOLUME ["/app/artifacts", "/app/data"]

# ---- API stage ----------------------------------------------------------
FROM base AS api
EXPOSE 8000
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]

# ---- Dashboard stage ----------------------------------------------------
FROM base AS dashboard
EXPOSE 8501
CMD ["streamlit", "run", "dashboard/app.py", \
     "--server.port=8501", "--server.address=0.0.0.0", \
     "--server.headless=true"]

# ---- Training stage -----------------------------------------------------
FROM base AS train
CMD ["python", "-m", "scripts.train"]
