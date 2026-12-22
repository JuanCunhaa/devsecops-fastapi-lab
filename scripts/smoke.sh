#!/usr/bin/env bash
# Teste rápido (smoke test) contra a aplicação em execução. Uso: ./scripts/smoke.sh [URL_BASE]
BASE="${1:-http://localhost:8000}"
FALHAS=0

checa() {
  if [ "$2" = "ok" ]; then echo "[OK]    $1"; else echo "[FALHA] $1"; FALHAS=$((FALHAS + 1)); fi
}

status() { curl -s -o /dev/null -w "%{http_code}" "$@"; }

[ "$(status "$BASE/health")" = "200" ] && checa "GET /health" ok || checa "GET /health" falha
curl -s "$BASE/ui/login.html" | grep -q "Entrar" && checa "Tela de login (/ui/login.html)" ok || checa "Tela de login (/ui/login.html)" falha

TOKEN=$(curl -s -X POST "$BASE/login" -H "Content-Type: application/json" \
  -d '{"username":"atendente","password":"atendente1"}' | grep -o '"access_token":"[^"]*"' | cut -d'"' -f4)
[ -n "$TOKEN" ] && checa "POST /login (atendente)" ok || checa "POST /login (atendente)" falha

[ "$(status -H "Authorization: Bearer $TOKEN" "$BASE/me")" = "200" ] && checa "GET /me com token" ok || checa "GET /me com token" falha
[ "$(status -H "Authorization: Bearer $TOKEN" "$BASE/stats")" = "200" ] && checa "GET /stats" ok || checa "GET /stats" falha
[ "$(status -H "Authorization: Bearer $TOKEN" "$BASE/patients?name=Ficticio")" = "200" ] && checa "GET /patients (busca)" ok || checa "GET /patients (busca)" falha
[ "$(status "$BASE/ui/painel.html")" = "200" ] && checa "Painel (/ui/painel.html)" ok || checa "Painel (/ui/painel.html)" falha

echo
if [ "$FALHAS" -eq 0 ]; then echo "Smoke test: tudo certo."; else echo "Smoke test: $FALHAS verificação(ões) falharam."; fi
exit "$FALHAS"
