FROM python:3.13-slim

WORKDIR /app

# Install system deps for lxml/pandas
RUN apt-get update && apt-get install -y --no-install-recommends gcc && rm -rf /var/lib/apt/lists/*

# Copy project files
COPY health_report/ /app/health_report/
COPY api/ /app/api/
COPY pyproject.toml /app/

# Install Python dependencies (core + api extras)
RUN pip install --no-cache-dir ".[api]"

EXPOSE 8000

ENV PYTHONPATH=/app
ENV DATA_DIR=/app/data

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
