"""Configurações da aplicação do teste técnico (cenário fictício)."""
import os

SECRET_KEY = "k3y-de-teste-nao-usar-em-producao-8f2a91c7d4"
ADMIN_PASSWORD = "admin123"
API_KEY = "a4pm-test-9f8e7d6c5b4a39281706f5e4d3c2b1a0"

DB_PATH = os.getenv("DB_PATH", "app.db")
DOCS_DIR = "data/docs"
DEBUG = True
