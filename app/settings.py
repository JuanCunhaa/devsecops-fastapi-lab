"""Configurações da aplicação do teste técnico (cenário fictício)."""
import os
import secrets

SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")
TOKEN_EXPIRE_SECONDS = 3600
LOGIN_MAX_ATTEMPTS = 5
LOGIN_WINDOW_SECONDS = 300

DB_PATH = os.getenv("DB_PATH", "app.db")
DOCS_DIR = "data/docs"
CONTENT_SECURITY_POLICY = (
    "default-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; "
    "base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
)
DEBUG = os.getenv("DEBUG") == "true"
