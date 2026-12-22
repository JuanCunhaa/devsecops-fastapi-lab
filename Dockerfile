FROM python:3.14-alpine@sha256:9d944bbbe74e157fd2489f44c5217fdf29c5edde90a11f1a99626570ae0ce193

WORKDIR /app

RUN apk upgrade --no-cache

COPY . .

RUN pip install --no-cache-dir -r requirements.txt -r requirements-dev.txt && pip uninstall -y pip

ENV APP_ENV=teste

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
