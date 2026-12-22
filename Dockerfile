FROM python:3.9.5-slim-buster

WORKDIR /app

COPY . .

RUN pip install -r requirements.txt -r requirements-dev.txt

ENV APP_ENV=teste
ENV INTERNAL_TOKEN=tok-teste-7c1d9e2b4a6f8031

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
