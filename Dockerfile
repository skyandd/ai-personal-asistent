FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

# Avoid tzdata interactive prompts during install
ENV DEBIAN_FRONTEND=noninteractive \
    TZ=Etc/UTC

# System deps required by Python/pip (zlib, certificates, timezone data)
RUN apt-get update && apt-get install -y --no-install-recommends \
    zlib1g \
    ca-certificates \
    tzdata \
  && rm -rf /var/lib/apt/lists/*

# Install dependencies
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copy project
COPY . /app

# Ensure data directory exists (will be mounted from host)
RUN mkdir -p /app/data

# Run the bot as a module so package imports resolve correctly
CMD ["python", "-m", "bot.main"]

