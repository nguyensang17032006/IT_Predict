FROM python:3.11-slim

WORKDIR /app

# Cài đặt các gói hệ thống cần cho Chromium & headless browser
RUN apt-get update && apt-get install -y --no-install-recommends \
    wget \
    curl \
    gnupg \
    ca-certificates \
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libpango-1.0-0 \
    libcairo2 \
    libasound2 \
    fonts-liberation \
    chromium \
    chromium-driver \
    && rm -rf /var/lib/apt/lists/*

# Cài python requirements
COPY crawler_pipeline/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Cài Chromium driver cho Playwright
RUN playwright install --with-deps chromium

# Copy toàn bộ code liên quan đến pipeline & crawlers
COPY crawler_pipeline /app/crawler_pipeline
COPY Itviet /app/Itviet
COPY topcv /app/topcv
COPY Vnwork /app/Vnwork
COPY preprocessing_data /app/preprocessing_data

ENV PYTHONUNBUFFERED=1
ENV PIPELINE_PORT=8000

EXPOSE 8000

CMD ["python", "crawler_pipeline/service.py"]

