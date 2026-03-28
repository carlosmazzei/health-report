FROM python:3.13-slim

WORKDIR /app

# Install uv and system deps
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
RUN apt-get update && apt-get install -y --no-install-recommends gcc && rm -rf /var/lib/apt/lists/*

# Copy project files
COPY pyproject.toml uv.lock /app/
COPY health_report/ /app/health_report/
COPY api/ /app/api/

# Install Python dependencies (core + api extras)
RUN uv sync --frozen --no-dev --extra api

EXPOSE 8000

ENV PYTHONPATH=/app
ENV DATA_DIR=/app/data

CMD ["uv", "run", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
