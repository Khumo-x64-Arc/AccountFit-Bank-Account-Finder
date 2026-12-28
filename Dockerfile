# ---- 1. Build the Angular app ----
FROM node:24-slim AS web
ENV NG_CLI_ANALYTICS=false CI=1
WORKDIR /src/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
# angular.json writes the result to ../backend/web
RUN npm run build

# ---- 2. Django, with the built app inside it ----
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
RUN useradd --system --no-create-home app
COPY backend/requirements.txt ./
RUN pip install -r requirements.txt
COPY backend/ ./
COPY --from=web /src/backend/web ./web
# Runs in development mode with a throwaway key, so the image needs no secrets to build.
RUN export DJANGO_DEBUG=1 DJANGO_SECRET_KEY=build-only \
    && python manage.py collectstatic --noinput

ENV DJANGO_DEBUG=0
USER app
EXPOSE 10000
# One process with threads keeps memory low, and keeps the login limit exact because it's counted in memory.
CMD ["sh", "-c", "python manage.py migrate --noinput && exec gunicorn config.wsgi --bind 0.0.0.0:${PORT:-10000} --workers 1 --threads 8 --timeout 120 --access-logfile - --no-control-socket"]
