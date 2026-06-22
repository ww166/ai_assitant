FROM python:3.12-slim

WORKDIR /app

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
        gcc g++ curl \
    && rm -rf /var/lib/apt/lists/*

# Install uv
RUN pip install --no-cache-dir uv

# Copy project files
COPY pyproject.toml README.md ./
COPY src ./src
COPY scripts ./scripts
COPY hermes_plugins ./hermes_plugins
COPY config ./config

# Install dependencies
RUN uv pip install --system -e .

# Create data and log directories
RUN mkdir -p /data /app/logs

# Set Python path
ENV PYTHONPATH=/app/src

# Default: start dashboard
EXPOSE 8765
CMD ["python", "scripts/start_dashboard.py", "--host", "0.0.0.0", "--port", "8765"]
