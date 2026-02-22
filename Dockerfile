# ── Arkaplan Kaldırıcı — Production Dockerfile ──────────────────────────────
FROM python:3.11-slim

# Sistem bağımlılıkları (rembg/onnxruntime için libgomp gerekli)
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgomp1 \
        libglib2.0-0 \
        libgl1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Önce sadece requirements — Docker layer cache için
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
 && pip install --no-cache-dir -r requirements.txt

# Uygulama dosyaları
COPY app.py .
COPY templates/ templates/
COPY static/ static/

# Model önbelleği için dizin (volume ile mount edilecek)
RUN mkdir -p /root/.u2net

# Gunicorn: 2 worker, 120s timeout
CMD ["gunicorn", "app:app", \
     "--workers", "2", \
     "--timeout", "120", \
     "--bind", "0.0.0.0:5001", \
     "--log-level", "info", \
     "--access-logfile", "-", \
     "--error-logfile", "-"]
