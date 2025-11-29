# Use Python 3.11 slim base image for smaller size
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies required for fliclib
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    make \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ ./app/

# Copy .env file if it exists (optional, can be overridden by environment variables)
COPY .env* ./ 2>/dev/null || true

# Expose Flask port (default 5000, can be overridden)
EXPOSE 5000

# Set environment variable defaults
ENV FLASK_HOST=0.0.0.0
ENV FLASK_PORT=5000
ENV FLIC_DAEMON_IP=127.0.0.1
ENV FLIC_DAEMON_PORT=5551

# Run the application
CMD ["python", "-u", "app/main.py"]
