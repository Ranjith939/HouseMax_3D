# syntax=docker/dockerfile:1

FROM python:3.13-slim AS build
ENV PIP_NO_CACHE_DIR=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt .
RUN python -m venv /venv && /venv/bin/pip install -r requirements.txt
COPY . .
# Compile Tailwind (django-tailwind-cli downloads the standalone binary) and collect static files.
RUN DEBUG=False SECRET_KEY=build-only DATABASE_URL=sqlite:////tmp/build.db \
    /venv/bin/python manage.py tailwind build \
 && DEBUG=False SECRET_KEY=build-only DATABASE_URL=sqlite:////tmp/build.db \
    /venv/bin/python manage.py collectstatic --noinput

FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/venv/bin:$PATH" LOG_DIR=/app/logs
RUN useradd --create-home --uid 1000 housemax
WORKDIR /app
COPY --from=build /venv /venv
COPY --from=build --chown=housemax:housemax /app /app
USER housemax
EXPOSE 8000
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py createcachetable && gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers ${WEB_CONCURRENCY:-3} --access-logfile -"]
