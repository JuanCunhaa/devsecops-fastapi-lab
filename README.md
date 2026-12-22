# Teste Técnico DevSecOps — Aplicação-alvo

API em **Python + FastAPI + SQLite** que simula um cadastro de pacientes e alunos.
Todos os dados são **fictícios**.

> **Atenção:** esta aplicação contém falhas de segurança **propositais**, criadas para avaliação técnica.
> Não use em produção, não exponha na internet e não insira dados reais.

As instruções completas do teste (o que fazer, níveis Júnior/Pleno, entrega) estão no documento
**Teste Técnico DevSecOps**, enviado junto com este repositório.

## Subir o ambiente local

Assume Windows 11 + PowerShell + Docker Desktop. Em Linux/macOS use bash/zsh e `cp .env.example .env`.

```powershell
Copy-Item .env.example .env
docker compose up --build -d
```

## Acessar a aplicação

| O que | Endereço |
|---|---|
| Interface web (tela de login) | <http://localhost:8000/> |
| Documentação interativa da API (Swagger) | <http://localhost:8000/docs> |

Usuário de teste (fictício): `atendente` / `atendente1`.

Para usar a administração, defina `ADMIN_PASSWORD` no `.env` antes de subir a aplicação e entre com o usuário `admin`.
Sem essa variável, o usuário `admin` não é criado. Sem `SECRET_KEY`, a aplicação gera uma chave nova a cada início.

A interface tem três telas:

- **Login:** autentica na API e guarda a sessão no navegador.
- **Painel:** lista, busca, cria, edita, vê e exclui cadastros de pacientes e alunos fictícios.
- **Administração:** ferramentas internas (diagnóstico de DNS, importação YAML, prévia de relatório, verificação de URL e leitura de documentos).

## Como verificar que sua mudança não quebrou a aplicação

Depois de qualquer correção (atualizar dependência, alterar Dockerfile, mudar código), confira:

1. **Testes automatizados** (12 testes de regressão):

   ```powershell
   docker compose run --rm app pytest
   ```

2. **Smoke test** com a aplicação no ar:

   ```powershell
   .\scripts\smoke.ps1
   ```

   Em Linux/macOS: `bash scripts/smoke.sh`.

3. **Checklist manual pela interface:**
   - Entrar em <http://localhost:8000/> com o usuário de teste.
   - No Painel: o contador de cadastros aparece, a busca por "Ficticio" retorna resultados, é possível criar, editar e excluir um cadastro.
   - Na Administração: o diagnóstico de DNS com `localhost` retorna resultado e a leitura do documento `leiame.txt` funciona.

Se algum desses passos falhar após a sua correção, registre no relatório o que quebrou e como tratou.

Parar o ambiente:

```powershell
docker compose down
```

Rodar os testes automatizados:

```powershell
docker compose run --rm app pytest
```

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `app/` | Código da API |
| `app/static/` | Interface web (HTML, CSS e JavaScript) |
| `tests/` | Testes automatizados |
| `scripts/` | Smoke tests (`smoke.ps1` e `smoke.sh`) |
| `data/docs/` | Documentos de exemplo servidos pela API |
| `Dockerfile`, `docker-compose.yml` | Build e execução local |
| `k8s/` | Manifesto de exemplo para Kubernetes |

Não há pipeline de CI neste repositório. Criar o pipeline na plataforma de sua escolha
(GitHub Actions, GitLab CI/CD ou Azure DevOps) faz parte do teste.
