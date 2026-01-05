# Multi-stage Dockerfile optimized for FastAPI + UV + Cloud Run
# Best practices: security, caching, minimal size

# ============================================
# Stage 1: Builder (instala dependencias)
# ============================================
FROM python:3.13-slim AS builder

# Metadatos del build
ARG BUILD_DATE
ARG VCS_REF
ARG VERSION

# Instalar dependencias del sistema para compilación
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copiar UV desde imagen oficial (más rápido que instalar)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Configurar UV para que no pregunte por confirmaciones
ENV UV_SYSTEM_PYTHON=1

# Set working directory
WORKDIR /app

# Copiar SOLO archivos de dependencias primero (mejor cache)
COPY pyproject.toml uv.lock* ./

# Crear virtualenv y instalar dependencias (sin dev)
# --frozen: usa exactamente lo que está en uv.lock
# --no-dev: no instala dependencias de desarrollo
RUN uv sync --frozen --no-dev

# ============================================
# Stage 2: Runtime (imagen final mínima)
# ============================================
FROM python:3.13-slim

# Metadatos OCI (estándar para imágenes)
LABEL org.opencontainers.image.created="${BUILD_DATE}" \
      org.opencontainers.image.revision="${VCS_REF}" \
      org.opencontainers.image.version="${VERSION}" \
      org.opencontainers.image.title="mk-api-apification" \
      org.opencontainers.image.description="FastAPI service for MaxiKash apification" \
      org.opencontainers.image.vendor="MaxiKash"

# Instalar solo runtime dependencies (curl para healthcheck)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Crear usuario no-root para seguridad
# UID 1000 es estándar, GID también
RUN groupadd -r -g 1000 appuser && \
    useradd -r -u 1000 -g appuser -m -s /bin/bash appuser

# Set working directory
WORKDIR /app

# Copiar UV desde builder (opcional, pero útil para debugging)
COPY --from=builder /usr/local/bin/uv /usr/local/bin/uv

# Copiar virtualenv desde builder
COPY --from=builder --chown=appuser:appuser /app/.venv /app/.venv

# Copiar código de la aplicación
COPY --chown=appuser:appuser ./app ./app

# Variables de entorno para producción
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH" \
    PORT=8080 \
    WORKERS=1 \
    LOG_LEVEL=info

# Cambiar a usuario no-root
USER appuser

# Exponer puerto (Cloud Run usa 8080)
EXPOSE 8080

# Health check (usa curl que ya instalamos)
HEALTHCHECK --interval=30s --timeout=3s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8080/health || exit 1

# Comando de inicio con configuración optimizada para Cloud Run
# --host 0.0.0.0: escucha en todas las interfaces
# --port 8080: puerto estándar de Cloud Run
# --workers 1: Cloud Run maneja concurrencia externamente
# --log-level info: suficiente logging sin exceso
CMD ["uvicorn", "app.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8080", \
     "--workers", "1", \
     "--log-level", "info", \
     "--no-access-log"]
