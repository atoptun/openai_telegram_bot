# === Base image ===
FROM python:3.12-slim AS base

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl build-essential && \
    rm -rf /var/lib/apt/lists/*

ENV POETRY_VIRTUALENVS_IN_PROJECT=true \
    POETRY_NO_INTERACTION=1 \
    POETRY_CACHE_DIR=/tmp/poetry_cache
RUN curl -sSL https://install.python-poetry.org | python3 - \
    && poetry --version
ENV PATH="/root/.local/bin:$PATH"

WORKDIR /app
COPY pyproject.toml poetry.lock ./

# --- Prod dependencies ---
RUN poetry install --no-root --only main

COPY . .

# === Development stage ===
FROM base AS dev
RUN poetry install --no-root --with dev
CMD ["poetry", "run", "python", "-m", "src"]

# === Test stage ===
FROM dev AS test
CMD ["poetry", "run", "pytest", "-v", "--cov=src", "--cov-report=term-missing"]

# === Production stage ===
FROM base AS prod
CMD ["poetry", "run", "python", "-m", "src"]
