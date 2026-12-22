"""Acesso ao SQLite e carga inicial com dados 100% fictícios."""
import hashlib
import hmac
import secrets
import sqlite3

from app import settings


def get_conn():
    conn = sqlite3.connect(settings.DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str, salt: str = "") -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=salt.encode(), n=2**14, r=8, p=5).hex()
    return f"{salt}${digest}"


def verify_password(password: str, password_hash: str) -> bool:
    salt = password_hash.partition("$")[0]
    return hmac.compare_digest(hash_password(password, salt), password_hash)


def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password_hash TEXT,
            role TEXT
        );
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT,
            cpf TEXT,
            nascimento TEXT,
            responsavel TEXT,
            diagnostico TEXT
        );
        """
    )
    if cur.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        if settings.ADMIN_PASSWORD:
            cur.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                ("admin", hash_password(settings.ADMIN_PASSWORD), "admin"),
            )
        cur.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            ("atendente", hash_password("atendente1"), "user"),
        )
    if cur.execute("SELECT COUNT(*) FROM patients").fetchone()[0] == 0:
        # Todos os dados abaixo são fictícios. CPFs são sequências inválidas de propósito.
        seed = [
            ("Paciente Ficticio 01", "111.111.111-11", "01/01/2000", "", "diagnostico ficticio A"),
            ("Paciente Ficticio 02", "222.222.222-22", "02/02/2001", "", "diagnostico ficticio B"),
            ("Aluno Ficticio 03", "333.333.333-33", "03/03/2012", "Responsavel Ficticio 03", "observacao ficticia C"),
            ("Aluno Ficticio 04", "444.444.444-44", "04/04/2013", "Responsavel Ficticio 04", "observacao ficticia D"),
        ]
        cur.executemany(
            "INSERT INTO patients (nome, cpf, nascimento, responsavel, diagnostico) VALUES (?, ?, ?, ?, ?)",
            seed,
        )
    conn.commit()
    conn.close()
