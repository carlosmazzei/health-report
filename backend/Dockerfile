FROM python:3.13-slim

WORKDIR /app

# Install system deps for lxml/pandas
RUN apt-get update && apt-get install -y --no-install-recommends gcc && rm -rf /var/lib/apt/lists/*

# Copy project files
COPY health_report/ /app/health_report/
COPY backend/ /app/backend/
COPY pyproject.toml /app/

# Install Python dependencies
RUN pip install --no-cache-dir \
    fastapi uvicorn[standard] sqlalchemy aiosqlite python-multipart \
    pandas numpy scipy pydantic pillow pyyaml

EXPOSE 8000

ENV PYTHONPATH=/app
ENV DATA_DIR=/app/data

CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
