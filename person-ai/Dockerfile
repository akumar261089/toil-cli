FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY pyproject.toml ./
RUN pip install --no-cache-dir -e ".[dev]"

# Copy application code
COPY . .

# Create non-root user
RUN useradd -m -u 1000 aios && chown -R aios:aios /app
USER aios

EXPOSE 8000

CMD ["uvicorn", "ai_os.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
