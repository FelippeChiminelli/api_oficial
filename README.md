# api_whatsapp

Serviço FastAPI interno do ADV-CRM responsável pela integração com a
**Meta Cloud API** (WhatsApp Business Platform) via Embedded Signup.

Diferente do [`api_crm/`](../api_crm/) (API pública para devs terceiros, com
autenticação por token `adv_live_*`), este serviço é **interno** e
consumido exclusivamente pelo frontend do CRM, autenticado por **JWT do
Supabase**.

## Funcionalidades

- Troca do `code` retornado pelo Embedded Signup por um access token
  de longa duração.
- Coleta de detalhes do número (`display_phone_number`, `verified_name`).
- Assinatura do webhook no WABA do cliente.
- Registro do número no Cloud API.
- Persistência em `waba_config` (Supabase) com RLS por empresa.

## Endpoints

| Método  | Rota                                              | Descrição                                          |
|---------|---------------------------------------------------|----------------------------------------------------|
| POST    | `/api/v1/whatsapp/connect`                        | Conecta um WABA a partir do code do Embedded Signup |
| GET     | `/api/v1/whatsapp/connections/{empresa_id}`       | Lista conexões oficiais da empresa                 |
| DELETE  | `/api/v1/whatsapp/disconnect/{phone_number_id}`   | Marca conexão como `disconnected`                  |
| GET     | `/health`                                         | Healthcheck                                        |

Todas as rotas (exceto `/health`) exigem `Authorization: Bearer <JWT>` da
sessão Supabase do usuário.

## Variáveis de ambiente

Veja [`.env.example`](./.env.example).

## Desenvolvimento local

```bash
cd api_whatsapp
cp .env.example .env
uv sync
uv run uvicorn app.main:app --reload --port 8001
```

Em modo `development`, o Swagger fica disponível em `/docs`.

## Aplicação da migration

1. Acesse o Supabase: **Project Settings** > **SQL Editor**.
2. Cole o conteúdo de [`migrations/001_create_waba_config.sql`](./migrations/001_create_waba_config.sql).
3. Execute. A migration cria a tabela `waba_config`, índices, RLS e trigger
   de `updated_at`.

## Deploy no EasyPanel/Traefik — passo a passo

### Passo 1 — Criar o repositório no GitHub

Como o EasyPanel faz deploy a partir do Git (mesmo padrão do `api_crm/`,
que vem de `github.com/FelippeChiminelli/aucta-crm-api`), o
`api_whatsapp/` precisa do próprio repositório.

```bash
cd api_whatsapp
git init
git add .
git commit -m "feat: serviço inicial de WhatsApp Cloud API (Embedded Signup)"
# Crie o repo vazio em github.com (ex.: aucta-crm-whatsapp), depois:
git remote add origin git@github.com:FelippeChiminelli/aucta-crm-whatsapp.git
git branch -M main
git push -u origin main
```

> Confirme antes de commitar que `.env` está ignorado (`git status` não deve
> listar ele). O `.gitignore` deste serviço já cuida disso.

### Passo 2 — Criar o app no EasyPanel

1. **EasyPanel → Projects → seu projeto → + Create → App**.
2. **Source** → GitHub → selecionar `aucta-crm-whatsapp` (branch `main`).
3. **Build** → "Dockerfile" (caminho `./Dockerfile`, já está na raiz).
4. **Resources** → manter mínimo (256–512 MB de RAM já basta).
5. **Domains**:
   - Add `whatsapp.advcrm.com.br` apontando para porta interna `8000`.
   - Habilitar **HTTPS (Let's Encrypt)**.
6. **Environment** → adicionar todas as variáveis abaixo (copiar valores
   do seu `.env` local):
   - `META_APP_ID`
   - `META_APP_SECRET`
   - `META_GRAPH_VERSION=v22.0`
   - `META_REGISTER_PIN=000000`
   - `SUPABASE_URL`
   - `SUPABASE_SERVICE_ROLE_KEY`
   - `SUPABASE_JWT_SECRET`
   - `ALLOWED_ORIGINS=https://app.advcrm.com.br,http://localhost:5173,https://localhost:5173`
   - `API_ENV=production`
7. **Deploy** — o EasyPanel constrói a imagem e sobe o container.

### Passo 3 — Configurar DNS

No seu provedor DNS (Cloudflare, Registro.br, etc.), criar registro
**A** ou **CNAME** apontando `whatsapp.advcrm.com.br` para o IP/host do
VPS onde o EasyPanel roda. A propagação leva alguns minutos.

### Passo 4 — Aplicar a migration no Supabase

Vide seção "Aplicação da migration" acima.

### Passo 5 — Validar

```bash
# Healthcheck público (sem JWT)
curl https://whatsapp.advcrm.com.br/health
# Esperado: {"status":"ok","version":"1.0.0"}

# Endpoint autenticado (pegar JWT da sessão Supabase no navegador)
curl https://whatsapp.advcrm.com.br/api/v1/whatsapp/connections/<empresa_id> \
  -H "Authorization: Bearer <jwt-do-supabase>"
# Esperado: [] (lista vazia até a primeira conexão)
```

### Passo 6 — Atualizar o painel Meta com o domínio do CRM

No painel do app Meta (`developers.facebook.com → seu app`):
- **Configurações do app → Básico → Domínios do app**: adicionar
  `app.advcrm.com.br` (e `localhost` se for testar em dev).
- **Login do Facebook → Configurações → URIs de redirecionamento OAuth
  válidos**: garantir que `https://app.advcrm.com.br/` esteja listado.

### Passo 7 — Atualizar o frontend (se necessário)

Se você usou um domínio diferente de `whatsapp.advcrm.com.br`, ajuste
`VITE_WHATSAPP_API_URL` em `crm/.env` (e na configuração de build do
frontend no EasyPanel).

## Padrão de auth

O frontend envia o `access_token` da sessão Supabase no header
`Authorization: Bearer <jwt>`. O serviço valida via `pyjwt` com
`SUPABASE_JWT_SECRET` (HS256, audience=`authenticated`) e resolve o
`empresa_id` em `profiles` pelo `sub` do token.

## TODOs herdados

- Encriptar `access_token` em repouso (pgcrypto/Supabase Vault).
- Implementar webhook de mensagens (`POST /webhooks/meta`) reutilizando
  `waba_service` para buscar `empresa_id` pelo `phone_number_id`.
