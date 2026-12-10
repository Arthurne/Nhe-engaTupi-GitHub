# Guia de Implantação (Deploy) em Produção — Nhe’engaTupi

Este guia descreve os requisitos e passos para implantar o **Nhe’engaTupi** em um servidor compatível com **FastAPI** e **PostgreSQL**, preservando privacidade, segurança e suporte ao modo offline PWA (`US07`).

---

## 1. Requisitos de Infraestrutura

- **Servidor de aplicação:** Container Docker ou VM Linux executando `uvicorn nheengatupi.main:app` atrás de proxy reverso TLS (**Nginx**, **Caddy** ou **Traefik**).
- **Banco de dados:** **PostgreSQL 16+** dedicado, com backups automáticos e conexão autenticada via `DATABASE_URL` (`postgresql+psycopg://...`).
- **Armazenamento de mídia:** volume persistente montado em `/app/media/audio` (configurado por `AUDIO_STORAGE_DIR`) para arquivos de áudio validados.
- **HTTPS obrigatório em produção:**
  - Exigido pelos navegadores para registro de **Service Worker** (`/sw.js`), `Cache API` e instalação PWA (`US07`) fora de `localhost`;
  - Exigido para tráfego seguro dos cookies `HttpOnly` com `SESSION_COOKIE_SECURE=true`.

---

## 2. Configuração Segura de Produção (`.env`)

Antes de iniciar em produção, valide todas as regras verificadas por `Settings` (`src/nheengatupi/core/config.py`):

```ini
APP_NAME=Nhe'engaTupi
APP_ENV=production
DEBUG=false

# Gere com: python -c "import secrets; print(secrets.token_urlsafe(48))"
SECRET_KEY=<chave-aleatoria-com-pelo-menos-48-caracteres>

DATABASE_URL=postgresql+psycopg://<usuario>:<senha-forte>@<host-db>:5432/nheengatupi
SESSION_COOKIE_NAME=nheengatupi_session
CSRF_COOKIE_NAME=nheengatupi_csrf
SESSION_TTL_HOURS=168
SESSION_COOKIE_SECURE=true

AUDIO_STORAGE_DIR=/app/media/audio

DEMO_MODE_BANNER=false
ENABLE_DEMO_CONTENT=false
```

**Travamentos automáticos de segurança:**
- `APP_ENV=production` bloqueia inicialização se `DATABASE_URL` iniciar com `sqlite`, se `DEBUG=true`, ou se `SECRET_KEY` contiver `"change-me"` ou tiver menos de 8 caracteres distintos.

---

## 3. Execução das Migrações e Inicialização

1. Construa e suba o ambiente com a imagem fornecida em [`Dockerfile`](../../Dockerfile) (que roda como usuário não-root `appuser` e aplica migrações antes do Uvicorn):
   ```bash
   alembic upgrade head
   uvicorn nheengatupi.main:app --host 0.0.0.0 --port 8000 --workers 2 --proxy-headers --forwarded-allow-ips="127.0.0.1"
   ```
   > Ajuste `--forwarded-allow-ips` para o IP/sub-rede do seu proxy reverso em vez de `'*'` em ambientes multi-tenant.
2. Verifique o endpoint de saúde:
   - `GET /health` retorna HTTP `200` (`{"status": "ok", "database": "connected"}`) quando o banco responde `SELECT 1`, ou `503` se indisponível.

---

## 4. Proxy Reverso HTTPS (Exemplo Nginx)

- Termine o TLS no Nginx/Caddy com certificado válido (Let's Encrypt / ACME) e encaminhe `X-Forwarded-Proto: https` e `X-Forwarded-For`.
- Configure **rate limiting** nas rotas públicas sensíveis (`/auth/login`, `/auth/register`, `/curation/report`) — ex.: `limit_req_zone` no Nginx — como proteção complementar contra força bruta e spam.
- Adicione cabeçalho `Strict-Transport-Security: max-age=31536000; includeSubDomains` no proxy reverso após validar o certificado HTTPS.

---

## 5. Logs, Monitoramento e Backup

- **Logs:** a aplicação registra eventos estruturados no `stdout`/`stderr` com `SensitiveDataFilter` mascarando automaticamente e-mails, tokens `Bearer`, senhas em querystring e payloads JSON; nunca encaminhe `stdout` para repositórios públicos.
- **Monitoramento:** configure probes HTTP em `GET /health` a cada 30 segundos (já incluído no `HEALTHCHECK` do `Dockerfile` e `docker-compose.yml`).
- **Backup do banco PostgreSQL:** execute `pg_dump` diário criptografado fora do servidor da aplicação e teste restaurações periodicamente:
  ```bash
  pg_dump --format=custom --no-owner --no-privileges "$DATABASE_URL" > "backup_nheengatupi_$(date +%F).dump"
  ```
- **Backup de mídia:** inclua o volume `media_data` (`/app/media/audio`) na mesma política de retenção.

---

## 6. Checklist Pré-Lançamento

- [ ] `.env` criado com `APP_ENV=production`, `DEBUG=false`, `SESSION_COOKIE_SECURE=true` e `SECRET_KEY` exclusiva.
- [ ] PostgreSQL acessível, migrações aplicadas (`alembic current` na revisão `0008_offline_gamification_premium`).
- [ ] HTTPS ativo e `GET /health` respondendo `200 OK`.
- [ ] Rate limiting ativo no proxy reverso para `/auth/*` e `/curation/report`.
- [ ] Rotina automatizada de backup (`pg_dump` + volume de áudio) validada.
- [ ] Conteúdos linguísticos reais validados por curadores antes de publicar (`ENABLE_DEMO_CONTENT=false`).
