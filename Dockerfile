FROM python:3.14-alpine@sha256:9d944bbbe74e157fd2489f44c5217fdf29c5edde90a11f1a99626570ae0ce193

WORKDIR /app

RUN apk upgrade --no-cache

COPY . .

RUN pip install --no-cache-dir -r requirements.txt -r requirements-dev.txt && pip uninstall -y pip

RUN adduser -D -u 10001 app && install -d -o app -g app /app/db

ENV APP_ENV=teste
ENV DB_PATH=/app/db/app.db

USER app

EXPOSE 8000

HEALTHCHECK CMD wget -qO /dev/null http://127.0.0.1:8000/health

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
