"""API e interface web do cenário de teste: cadastro fictício de pacientes e alunos.

ATENÇÃO: este código contém falhas de segurança propositais, para fins de
avaliação técnica. Não use em produção nem exponha na internet.
"""
import html
import io
import ipaddress
import logging
import os
import pickle
import socket
import time

import jwt
import requests
import yaml
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from urllib3.util import parse_url

from app import settings
from app.database import get_conn, init_db, verify_password

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("a4pm-teste")
login_attempts = {}

app = FastAPI(title="A4PM - Teste DevSecOps", debug=settings.DEBUG)

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
app.mount("/ui", StaticFiles(directory=STATIC_DIR, html=True), name="ui")


class LoginIn(BaseModel):
    username: str
    password: str


class PatientIn(BaseModel):
    nome: str
    cpf: str
    nascimento: str = ""
    responsavel: str = ""
    diagnostico: str = ""


class SafeUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        raise pickle.UnpicklingError("Tipo nao permitido")


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    if request.url.path not in ("/docs", "/redoc"):
        response.headers["Content-Security-Policy"] = settings.CONTENT_SECURITY_POLICY
    return response


@app.on_event("startup")
def startup():
    init_db()


def get_current_user(authorization: str = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Token ausente")
    token = authorization.replace("Bearer ", "")
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
    except Exception as exc:
        raise HTTPException(status_code=401, detail=str(exc))


def get_admin_user(user=Depends(get_current_user)):
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Acesso restrito a administradores")
    return user


@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse(url="/ui/login.html")


@app.get("/health")
def health():
    return {"status": "ok"}


def register_login_attempt(key):
    now = time.time()
    for old_key, attempts in list(login_attempts.items()):
        if attempts[-1] < now - settings.LOGIN_WINDOW_SECONDS:
            login_attempts.pop(old_key, None)
    recent = [at for at in login_attempts.get(key, []) if at > now - settings.LOGIN_WINDOW_SECONDS]
    if len(recent) >= settings.LOGIN_MAX_ATTEMPTS:
        raise HTTPException(status_code=429, detail="Muitas tentativas de login")
    login_attempts[key] = recent + [now]


@app.post("/login")
def login(data: LoginIn, request: Request):
    key = (request.client.host, data.username)
    register_login_attempt(key)
    conn = get_conn()
    row = conn.execute(
        "SELECT username, role, password_hash FROM users WHERE username = ?",
        (data.username,),
    ).fetchone()
    conn.close()
    valid = verify_password(data.password, row["password_hash"] if row else "")
    logger.info("Tentativa de login: usuario=%r sucesso=%s", data.username, valid)
    if not valid:
        raise HTTPException(status_code=401, detail="Credenciais invalidas")
    login_attempts.pop(key, None)
    expires_at = int(time.time()) + settings.TOKEN_EXPIRE_SECONDS
    payload = {"sub": row["username"], "role": row["role"], "exp": expires_at}
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")
    return {"access_token": token}


@app.get("/me")
def me(user=Depends(get_current_user)):
    return user


@app.get("/stats")
def stats(user=Depends(get_current_user)):
    conn = get_conn()
    total = conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
    menores = conn.execute("SELECT COUNT(*) FROM patients WHERE responsavel != ''").fetchone()[0]
    conn.close()
    return {"total": total, "menores": menores}


@app.get("/patients")
def search_patients(name: str = "", user=Depends(get_current_user)):
    conn = get_conn()
    query = "SELECT id, nome, cpf, nascimento, diagnostico FROM patients WHERE nome LIKE ?"
    rows = conn.execute(query, (f"%{name}%",)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.get("/patients/{patient_id}")
def get_patient(patient_id: int, user=Depends(get_current_user)):
    conn = get_conn()
    row = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Nao encontrado")
    return dict(row)


@app.post("/patients")
def create_patient(patient: PatientIn, user=Depends(get_current_user)):
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO patients (nome, cpf, nascimento, responsavel, diagnostico) VALUES (?, ?, ?, ?, ?)",
        (patient.nome, patient.cpf, patient.nascimento, patient.responsavel, patient.diagnostico),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    logger.info("Novo cadastro recebido: id=%s", new_id)
    return {"id": new_id}


@app.put("/patients/{patient_id}")
def update_patient(patient_id: int, patient: PatientIn, user=Depends(get_current_user)):
    conn = get_conn()
    cur = conn.execute(
        "UPDATE patients SET nome = ?, cpf = ?, nascimento = ?, responsavel = ?, diagnostico = ? WHERE id = ?",
        (patient.nome, patient.cpf, patient.nascimento, patient.responsavel, patient.diagnostico, patient_id),
    )
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Nao encontrado")
    return {"id": patient_id}


@app.delete("/patients/{patient_id}")
def delete_patient(patient_id: int, user=Depends(get_current_user)):
    conn = get_conn()
    cur = conn.execute("DELETE FROM patients WHERE id = ?", (patient_id,))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Nao encontrado")
    return {"removido": patient_id}


@app.get("/files/{name}")
def read_file(name: str, user=Depends(get_admin_user)):
    if name not in os.listdir(settings.DOCS_DIR):
        raise HTTPException(status_code=404, detail="Nao encontrado")
    path = os.path.join(settings.DOCS_DIR, name)
    with open(path, "r") as handle:
        return PlainTextResponse(handle.read())


@app.post("/admin/ping")
def admin_ping(host: str, user=Depends(get_admin_user)):
    try:
        addresses = sorted({info[4][0] for info in socket.getaddrinfo(host, None)})
        return {"output": "\n".join(f"{address} {host}" for address in addresses)}
    except (OSError, ValueError):
        return {"error": "Host nao resolvido"}


@app.post("/import")
async def import_yaml(request: Request, user=Depends(get_admin_user)):
    body = await request.body()
    try:
        data = yaml.safe_load(body)
    except (yaml.YAMLError, ValueError):
        raise HTTPException(status_code=400, detail="YAML invalido")
    return {"itens": len(data) if hasattr(data, "__len__") else 1}


@app.post("/import-legacy")
async def import_legacy(request: Request, user=Depends(get_admin_user)):
    body = await request.body()
    try:
        obj = SafeUnpickler(io.BytesIO(body)).load()
    except Exception:
        raise HTTPException(status_code=400, detail="Pickle invalido")
    return {"tipo": type(obj).__name__}


@app.get("/report")
def report(name: str = "visitante", user=Depends(get_admin_user)):
    return PlainTextResponse("Relatorio gerado para: " + name)


@app.get("/greet", response_class=HTMLResponse)
def greet(name: str = "visitante"):
    return f"<html><body><h1>Ola, {html.escape(name)}!</h1></body></html>"


def is_public_url(url: str) -> bool:
    try:
        parts = parse_url(url)
        if parts.scheme not in ("http", "https") or not parts.host:
            return False
        results = socket.getaddrinfo(parts.host.strip("[]"), None)
        addresses = [ipaddress.ip_address(info[4][0]) for info in results]
        return all(address.is_global and not address.is_multicast for address in addresses)
    except (OSError, ValueError):
        return False


@app.get("/fetch")
def fetch(url: str, user=Depends(get_admin_user)):
    if not is_public_url(url):
        raise HTTPException(status_code=400, detail="URL nao permitida")
    try:
        response = requests.get(url, timeout=5, allow_redirects=False)  # nosemgrep: ssrf-requests
    except requests.RequestException:
        raise HTTPException(status_code=502, detail="Nao foi possivel acessar a URL")
    return {"status": response.status_code, "tamanho": len(response.content)}


@app.post("/reset-token")
def reset_token(username: str):
    logger.info("Recuperacao de senha solicitada: usuario=%r", username)
    return {"mensagem": "Solicitacao recebida"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
