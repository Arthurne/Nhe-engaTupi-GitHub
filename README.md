<!--
Projeto Nhe’engaTupi
Aplicação web educacional para aprendizagem introdutória da língua Tupi com responsabilidade cultural e ética.
-->

<p align="center">
  <img src="imagens/NheengaTupi_Capa.jpg" alt="Identidade visual do projeto Nhe’engaTupi" width="520">
</p>

<h1 align="center">Nhe’engaTupi</h1>

<p align="center">
  Plataforma web educacional progressiva (SSR + HTMX + PWA) para o estudo introdutório da língua Tupi e de seu contexto histórico e cultural, com curadoria editorial de fontes, privacidade por padrão e acessibilidade.
</p>

---

## 1. Descrição do Projeto e Objetivo

O **Nhe’engaTupi** nasceu como projeto acadêmico de Engenharia de Software Ágil e foi implementado como uma aplicação web modular em **FastAPI + PostgreSQL**.

**Objetivo geral:** oferecer um ambiente introdutório, acessível e eticamente responsável para estudar Tupi em etapas curtas, combinando lições, quizzes educativos, leitura cultural contextualizada, áudios validados com alternativa escrita, dicionário Tupi–Português, frases cotidianas, acompanhamento privado de progresso, metas não punitivas e suporte offline via Progressive Web App (PWA).

---

## 2. Funcionalidades Implementadas (`US01–US11` e `UE01–UE25`)

- **Autenticação, Privacidade e LGPD (`auth`):** cadastro mínimo opcional (`UE15`), login com Argon2id, sessão revogável em cookie `HttpOnly`/`SameSite`, proteção CSRF em formulários/HTMX/JSON, perfil, troca de senha, consentimento granular (`allow_progress_sharing = False` por padrão) e exclusão/anonimização de conta (`UE01`).
- **Curadoria e Proveniência Editorial (`curation`):** máquina de 5 estados (`Rascunho -> Pendente de validação -> Validado / Rejeitado -> Arquivado`), exibição obrigatória de fonte/contexto/variante/incerteza (`UE03`, `UE09`, `UE12`, `UE21`, `UE25`) e canal público de sinalização de erros (`UE13`).
- **US01 — Lições Básicas (`learning`):** módulos temáticos, leitura passo a passo sem exigir cadastro prévio, conclusão e retomada automática na etapa mais avançada.
- **US02 — Quizzes Educativos (`quizzes`):** correção exclusiva no backend, múltiplas tentativas, estado assinado HMAC para visitantes, registro privado no banco para autenticados e feedback educativo respeitoso (`UE04`, `UE20`).
- **US03 — História e Cultura Indígena (`culture`):** listagem e leitura de artigos validados com fonte explícita, contexto e notas de incerteza.
- **US04 — Áudios de Pronúncia (`audio`):** streaming validado com proteção contra *path traversal*, restrição de áudios exclusivos Premium e manutenção permanente da grafia escrita e aviso honesto quando indisponível (`UE06`, `UE17`).
- **US05 & US06 — Progresso Privado e Revisão (`progress`):** painel individual com histórico de lições/quizzes/atividades, isolamento estrito por usuário, aviso fixo *Progresso ≠ Fluência* (`UE14`) e área de revisão sem exposição punitiva de erros (`UE10`).
- **US09 & US11 — Dicionário Tupi–Português e Frases Cotidianas (`dictionary`):** busca tolerante a acentuação com normalização NFKD preservando a grafia original, paginação, histórico privado de buscas, frases categorizadas e painel editorial completo em `/dictionary/manage`.
- **US07 — Estudo Offline PWA (`offline`):** manifesto Web App, Service Worker sem cache de HTML autenticado, empacotamento JSON estritamente `VALIDADO` e livre de PII (`UE19`), armazenamento em IndexedDB/Cache API e sincronização com tratamento determinístico de conflitos (`POST /offline/sync`).
- **US08 — Pontos e Metas (`gamification`):** regras transparentes e idempotentes (`+10` lição, `+5` quiz + `+5` acerto integral, `+3` revisão), metas diárias ajustáveis de lições (`1–10`) e pontos (`10–200`), sem rankings comparativos nem penalidades (`UE08`, `UE18`, `UE23`).
- **US10 — Transparência Premium (`premium`):** comparação entre Plano Gratuito e Acesso Premium demonstrativo (sem cobrança real nem gateway conectado), confirmação explícita obrigatória, cancelamento imediato e controle de acesso em lições/quizzes/áudios/pacotes offline marcados como `is_premium` (`UE05`, `UE16`).

---

## 3. Stack Tecnológica

| Camada | Tecnologia |
| :--- | :--- |
| **Backend & API** | Python 3.12+, FastAPI, Uvicorn, Pydantic v2, `pydantic-settings` |
| **Persistência & Migrações** | PostgreSQL 16, SQLAlchemy 2.x, Alembic, `psycopg[binary]` |
| **Frontend & PWA** | Jinja2 (SSR com autoescape), HTMX 2.0.4, HTML5 semântico, CSS3, JavaScript vanilla (Service Worker + IndexedDB + Cache API) |
| **Segurança** | `argon2-cffi` (Argon2id), cookies `HttpOnly` + HMAC-SHA256, double-submit CSRF, `nh3`, headers CSP/Frame/Permissions |
| **Qualidade & Empacotamento** | `pytest`, `httpx`, `ruff`, Docker, Docker Compose |

---

## 4. Arquitetura

A aplicação adota um **monólito modular em 3 camadas** (`Router/Web -> Service -> Repository/ORM`), inspirado no diagrama de componentes da Sprint 4:

- **Apresentação (`routers/`, `templates/`, `static/`):** rotas SSR em HTML + fragmentos HTMX + manifesto/Service Worker PWA e endpoints JSON para sincronização offline.
- **Domínio (`modules/*/service.py`, `schemas.py`):** regras de negócio, curadoria editorial de 5 estados, proteção Premium, cálculo backend de quizzes e reconciliação de conflitos offline.
- **Persistência (`core/database.py`, `modules/*/models.py`, `repository.py`, `alembic/`):** mapeamento ORM SQLAlchemy 2.x compatível com PostgreSQL e migrações versionadas (`0001` a `0008`).

Detalhes completos em [Arquitetura Técnica](docs/technical/ARCHITECTURE.md), [Modelo de Dados](docs/technical/DATA_MODEL.md) e [Especificação da API](docs/technical/API.md).

---

## 5. Estrutura de Pastas

```text
nheenga-tupi/
├── .env.example                 # Modelo de variáveis de ambiente
├── alembic.ini                  # Configuração de migrações Alembic
├── alembic/
│   ├── env.py
│   └── versions/                # Migrações 0001 a 0008
├── docker-compose.yml           # Orquestração PostgreSQL 16 + aplicação FastAPI
├── Dockerfile                   # Imagem Python 3.12 não-root com healthcheck
├── pyproject.toml               # Dependências, empacotamento, Pytest e Ruff
├── docs/
│   ├── technical/               # Arquitetura, Modelo de Dados, API, Decisões, Deploy, Auditoria e QA
│   └── ...                      # Documentação acadêmica original preservada (requisitos, sprints, atas)
├── diagramas/                   # Diagramas UML originais (PlantUML e PNG)
├── media/audio/                 # Diretório local padrão para arquivos de áudio validados
├── src/nheengatupi/
│   ├── main.py                  # App factory, middlewares de segurança, /health e roteadores
│   ├── core/                    # Config, database, security, logging, exceptions, templates
│   ├── shared/                  # Enums (UserRole, ValidationStatus) e mixins (ProvenanceMixin)
│   ├── modules/                 # auth, curation, learning, quizzes, culture, audio, progress,
│   │                            # dictionary, gamification, premium, offline
│   ├── templates/               # Templates Jinja2 + parciais HTMX
│   └── static/                  # CSS, HTMX, JS (app.js, offline.js), sw.js e manifest.webmanifest
└── tests/
    ├── conftest.py              # Suporte a TEST_DATABASE_URL (Postgres) ou SQLite isolado em APP_ENV=test
    ├── unit/                    # Testes unitários de domínio e segurança
    ├── integration/             # Testes de rotas, migrações, segurança e auditoria QA
    └── bdd/                     # Testes baseados nos cenários BDD US01–US11
```

---

## 6. Pré-requisitos

- **Opção A (Docker — recomendada para execução rápida com PostgreSQL):**
  - Docker Engine + Docker Compose v2.
- **Opção B (Execução local em Python):**
  - Python **3.12 ou superior** (testado em 3.14);
  - Banco **PostgreSQL 16+** acessível via rede/localhost (obrigatório fora de `APP_ENV=test`).

---

## 7. Instalação e Configuração

### 7.1. Preparar variáveis de ambiente

```bash
cp .env.example .env
```

Edite `.env` e defina valores reais e seguros (especialmente `SECRET_KEY` com ao menos 32 caracteres aleatórios e `POSTGRES_PASSWORD` / `DATABASE_URL`):

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

### 7.2. Variáveis de Ambiente

| Variável | Obrigatória | Padrão | Descrição |
| :--- | :---: | :--- | :--- |
| `APP_NAME` | Não | `Nhe'engaTupi` | Nome exibido na interface e OpenAPI |
| `APP_ENV` | Sim | `development` | `development`, `test` ou `production` |
| `DEBUG` | Não | `false` | Habilita `/api/docs` e logs `DEBUG` (**proibido `true` em `production`**) |
| `SECRET_KEY` | Sim | *(inseguro dev)* | Chave HMAC/assinatura (`>= 32` chars; `production` rejeita padrão/fraco) |
| `DATABASE_URL` | Sim | `postgresql+psycopg://...` | String de conexão PostgreSQL (**SQLite proibido fora de `APP_ENV=test`**) |
| `SESSION_COOKIE_NAME` | Não | `nheengatupi_session` | Nome do cookie de sessão `HttpOnly` |
| `CSRF_COOKIE_NAME` | Não | `nheengatupi_csrf` | Nome do cookie double-submit CSRF |
| `SESSION_TTL_HOURS` | Não | `168` | Duração da sessão (1 a 720 horas) |
| `SESSION_COOKIE_SECURE` | Não | `false` | Defina **`true` em produção sob HTTPS** |
| `AUDIO_STORAGE_DIR` | Não | `./media/audio` | Pasta raiz dos arquivos de áudio validados |
| `DEMO_MODE_BANNER` | Não | `true` | Exibe aviso de ambiente demonstrativo no topo |
| `ENABLE_DEMO_CONTENT` | Não | `false` | Permite exibir registros marcados `is_demo_data=true` |
| `TEST_DATABASE_URL` | Não | — | URL PostgreSQL opcional para rodar `pytest` contra Postgres |

---

## 8. Execução

### 8.1. Com Docker Compose (PostgreSQL + App + Migrações automáticas)

```bash
cp .env.example .env
# Ajuste SECRET_KEY e senhas em .env antes de subir
docker compose up --build
```

A aplicação ficará acessível em:
- Interface web: `http://localhost:8000`
- Health check: `http://localhost:8000/health`

### 8.2. Execução Local (Virtualenv + PostgreSQL existente)

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1

pip install -e ".[dev]"
alembic upgrade head
uvicorn nheengatupi.main:app --host 127.0.0.1 --port 8000 --reload
```

---

## 9. Banco de Dados e Migrações (Alembic)

O esquema é gerenciado pelo Alembic (`alembic/versions/0001` a `0008`):

- **Aplicar todas as migrações:**
  ```bash
  alembic upgrade head
  ```
- **Verificar versão atual / histórico:**
  ```bash
  alembic current
  alembic history --verbose
  ```
- **Reverter a última migração (se necessário):**
  ```bash
  alembic downgrade -1
  ```

> **Importante:** o repositório **não insere palavras Tupi inventadas** nas migrações. Conteúdos linguísticos e culturais iniciais precisam ser cadastrados e validados editorialmente via painel/curadoria ou scripts autorizados da equipe.

---

## 10. Testes e Verificação Estática

Execute toda a suíte (`tests/unit`, `tests/integration` e `tests/bdd`) e o linter:

```bash
pytest
ruff check src tests alembic
```

Para executar a suíte de testes contra uma instância **PostgreSQL** real:

```bash
# Linux/macOS:
TEST_DATABASE_URL="postgresql+psycopg://nheengatupi:senha@localhost:5432/nheengatupi_test" pytest

# Windows PowerShell:
$env:TEST_DATABASE_URL="postgresql+psycopg://nheengatupi:senha@localhost:5432/nheengatupi_test"; pytest
```

Sem `TEST_DATABASE_URL`, `tests/conftest.py` cria um banco SQLite temporário isolado por teste estritamente em `APP_ENV=test` (permitindo rodar a suíte mesmo em máquinas sem PostgreSQL instalado).

---

## 11. Documentação Técnica e da API

- **Swagger / OpenAPI interativo:** disponível em `/api/docs` **quando `DEBUG=true`** em ambiente de desenvolvimento (desabilitado automaticamente em `DEBUG=false` / `APP_ENV=production`).
- **Documentos técnicos em `docs/technical/`:**
  - [ARCHITECTURE.md](docs/technical/ARCHITECTURE.md) — arquitetura em 3 camadas, segurança, PWA e módulos;
  - [DATA_MODEL.md](docs/technical/DATA_MODEL.md) — entidades ORM, chaves, restrições e migrações `0001..0008`;
  - [API.md](docs/technical/API.md) — catálogo completo de rotas SSR/HTMX/JSON, contratos e códigos HTTP;
  - [REQUIREMENTS_TRACEABILITY.md](docs/technical/REQUIREMENTS_TRACEABILITY.md) — matriz `US01–US11` e `UE01–UE25`;
  - [DECISIONS.md](docs/technical/DECISIONS.md) — decisões técnicas e pendências de negócio;
  - [QUALITY_REPORT.md](docs/technical/QUALITY_REPORT.md) — relatório da auditoria QA e segurança (Etapa 8);
  - [DEPLOY.md](docs/technical/DEPLOY.md) — guia de implantação em produção (HTTPS, backup, logs, health check).

---

## 12. Limitações Conhecidas

1. **Conteúdo linguístico/cultural:** por diretriz ética, o projeto não contém palavras, traduções ou áudios em Tupi inventados por IA; telas iniciais exibem estados vazios até o cadastro/validação pela curadoria.
2. **Fluxo editorial web parcial:** Dicionário e Frases possuem aprovação/rejeição web completa em `/dictionary/manage`; Lições, Etapas, Vocabulário, Quizzes e Cultura possuem cadastro de rascunho na web, mas ainda não possuem UI dedicada de transição editorial para `Validado`.
3. **Plano Premium demonstrativo (`US10`):** nenhum gateway financeiro real foi integrado; preços e ativação operam em modo demonstrativo transparente até decisão comercial da equipe.
4. **Recuperação de senha:** `/auth/forgot-password` informa a indisponibilidade de envio de e-mail por ausência de servidor SMTP configurado.
5. **PWA em produção (`US07`):** o registro do Service Worker e a Cache API fora de `localhost` exigem **HTTPS válido** no servidor de implantação.

---

## 13. Equipe e Origem Acadêmica

| Integrante | E-mail de contato |
| :--- | :--- |
| Arthur Neto Coutinho da Silva | [arthur.coutinho@dcx.ufpb.br](mailto:arthur.coutinho@dcx.ufpb.br) |
| Joao Alisson de Oliveira Freitas | [joao.freitas@dcx.ufpb.br](mailto:joao.freitas@dcx.ufpb.br) |
| Kaany Araújo Feitosa Rolin | [kaany.rolin@dcx.ufpb.br](mailto:kaany.rolin@dcx.ufpb.br) |
| Maria Gabriella de Oliveira Barbosa | [maria.oliveira@dcx.ufpb.br](mailto:maria.oliveira@dcx.ufpb.br) |
| Wesley Kaue da Silva Macedo | [wesley.macedo@dcx.ufpb.br](mailto:wesley.macedo@dcx.ufpb.br) |

Os artefatos acadêmicos originais (visão, personas, histórias, atas, sprints e diagramas UML) permanecem preservados em [`docs/`](docs/README.md) e [`diagramas/`](diagramas/).
