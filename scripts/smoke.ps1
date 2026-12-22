# Teste rápido (smoke test) contra a aplicação em execução. Uso: .\scripts\smoke.ps1 [-Base http://localhost:8000]
param([string]$Base = "http://localhost:8000")

$falhas = 0
function Checa($nome, $ok) {
    if ($ok) { Write-Host "[OK]    $nome" } else { Write-Host "[FALHA] $nome"; $script:falhas++ }
}

function Codigo($url, $headers = @{}) {
    try { (Invoke-WebRequest $url -Headers $headers -UseBasicParsing).StatusCode } catch { $_.Exception.Response.StatusCode.value__ }
}

Checa "GET /health" ((Codigo "$Base/health") -eq 200)
$login = (Invoke-WebRequest "$Base/ui/login.html" -UseBasicParsing).Content
Checa "Tela de login (/ui/login.html)" ($login -match "Entrar")

$token = $null
try {
    $resp = Invoke-RestMethod "$Base/login" -Method Post -ContentType "application/json" `
        -Body '{"username":"atendente","password":"atendente1"}'
    $token = $resp.access_token
} catch {}
Checa "POST /login (atendente)" ([bool]$token)

Checa "GET /me com token" ((Codigo "$Base/me" @{ Authorization = "Bearer $token" }) -eq 200)
Checa "GET /stats" ((Codigo "$Base/stats" @{ Authorization = "Bearer $token" }) -eq 200)
Checa "GET /patients (busca)" ((Codigo "$Base/patients?name=Ficticio" @{ Authorization = "Bearer $token" }) -eq 200)
Checa "Painel (/ui/painel.html)" ((Codigo "$Base/ui/painel.html") -eq 200)

Write-Host ""
if ($falhas -eq 0) { Write-Host "Smoke test: tudo certo." } else { Write-Host "Smoke test: $falhas verificação(ões) falharam." }
exit $falhas
