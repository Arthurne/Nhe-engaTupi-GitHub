# Arquitetura Recomendada — Nhe’engaTupi

> **Documentação técnica relacionada:** [Modelo de Dados](DATA_MODEL.md) · [Especificação da API](API.md) · [Guia de Deploy](DEPLOY.md) · [Decisões Técnicas](DECISIONS.md) · [Matriz de Rastreabilidade](REQUIREMENTS_TRACEABILITY.md) · [Relatório de Qualidade](QUALITY_REPORT.md)

**Base de referência:** Proposta arquitetural da [Sprint 4](../sprints/Sprint%204.md), [Diagrama UML de Componentes](../../diagramas/NheengaTupi_Componentes_Sprint4.puml), Requisitos Éticos (`UE01–UE25`) e Stack Web definida para a implementação.

---

## 1. Visão Geral e Estilo Arquitetural

Adota-se um **Monólito Modular em Arquitetura em Camadas**, construído sobre **FastAPI + Jinja2 + HTMX + PostgreSQL + SQLAlchemy 2.x + Alembic**, com renderização server-side (SSR) responsiva (*mobile-first*) e suporte progressivo offline (PWA) para pacotes de lições (`US07`).

### Por que Monólito Modular em Camadas (e não microsserviços)?
- Mantém coerência com a decisão arquitetural documentada na Sprint 4 (prevenção de *Big Ball of Mud* e de sobrecarga operacional de rede/transações distribuídas).
- Permite separar rigorosamente apresentação, rotas HTTP, regras de domínio, persistência e infraestrutura usando **injeção de dependências do FastAPI** (`Depends`).
- Garante isolamento entre os módulos funcionais sem complexidade de deploy distribuído.

---

## 2. Stack Tecnológica e Papel de Cada Camada

| Camada | Tecnologias | Responsabilidades | Restrições |
| :--- | :--- | :--- | :--- |
| **Apresentação (UI)** | Jinja2, HTMX, HTML5 semântico, CSS3 responsivo, JS mínimo (áudio + Service Worker/IndexedDB) | Renderização acessível, partials HTMX, feedback respeitoso, estados vazios, indicador de modo demonstrativo/validação, player com transcrição. | Zero regras de negócio ou queries nos templates. Sem estereótipos visuais. |
| **Rotas e Controladores** | FastAPI (`APIRouter`), dependências de sessão/CSRF/usuário | Receber requisições HTTP (HTML e JSON PWA), validar entrada via Pydantic/Forms, invocar serviços, mapear erros de domínio para respostas seguras. | Proibido acessar SQLAlchemy/ORM diretamente nas rotas. |
| **Serviços e Regras de Negócio** | Python 3.12+ (type hints, `Protocol`/interfaces, exceções de domínio) | Orquestrar casos de uso, regras éticas (ex.: bloqueio de conteúdo não validado, gamificação não punitiva), cálculos de progresso e metas. | Independente de detalhes HTTP/Jinja2. |
| **Modelos de Domínio e Schemas** | Dataclasses/Entidades + SQLAlchemy 2.x (ORM) + Pydantic v2 | Modelagem relacional, invariantes de domínio, validação de DTOs de entrada/saída. | Separação clara entre modelos ORM e schemas Pydantic. |
| **Repositórios e Persistência** | SQLAlchemy 2.x (`Session`/`AsyncSession`), padrão Repository | Encapsular consultas parametrizadas ao PostgreSQL, filtros obrigatórios de status de validação e isolamento por `user_id`. | Proibido SQL concatenado (proteção contra SQL Injection). |
| **Infraestrutura** | PostgreSQL, Alembic, Argon2id/bcrypt, cookies assinados/sessão server-side, `logging` estruturado, armazenamento de mídia | Migrações versionadas, variáveis de ambiente (`pydantic-settings`), gestão de sessões, CSRF, logs sem PII/segredos, armazenamento de arquivos de áudio. | Proibido SQLite em produção; segredos apenas via `.env`. |

---

## 3. Organização Modular do Código (`src/nheengatupi/`)

Para atender à separação exigida entre aprendizagem, quizzes, progresso, dicionário, conteúdos culturais, áudio e gamificação (refinando o agrupamento mais amplo da Sprint 4), recomenda-se a seguinte estrutura de diretórios:

```text
├── pyproject.toml
├── alembic.ini
├── alembic/
│   └── versions/
├── docker-compose.yml
├── Dockerfile
├── .env.example
├── src/
│   └── nheengatupi/
│       ├── main.py                  # App factory, middlewares, exception handlers
│       ├── core/                    # Config, database, security (hash, session, CSRF), logging, exceptions
│       ├── shared/                  # Enums (ValidationStatus), mixins (ProvenanceMixin), pagination
│       ├── modules/
│       │   ├── auth/                # Autenticação, sessão, perfil mínimo, exclusão de conta (UE01, UE15, UE24)
│       │   ├── learning/            # US01 - Lições básicas e trilhas progressivas
│       │   ├── quizzes/             # US02 - Questões, alternativas, correção respeitosa (UE04, UE20)
│       │   ├── culture/             # US03 - História, cultura indígena e sinalização de erros (UE03, UE12, UE13, UE25)
│       │   ├── audio/               # US04 - Metadados, streaming/entrega e validação de áudios (UE06, UE17)
│       │   ├── dictionary/          # US09 - Dicionário Tupi-Português e US11 - Frases cotidianas
│       │   ├── progress/            # US05 - Acompanhamento privado e US06 - Revisão de itens (UE01, UE10, UE14)
│       │   ├── gamification/        # US08 - Pontos e metas ajustáveis não punitivas (UE08, UE18, UE23)
│       │   ├── offline/             # US07 - Empacotamento e manifesto de lições offline (UE07, UE19)
│       │   ├── premium/             # US10 - Transparência de planos, limites e assinatura simulada/controlada (UE05, UE16)
│       │   └── curation/            # Governança editorial (5 estados de validação + triagem de sinalizações UE13)
│       ├── templates/               # Templates Jinja2 (base.html, partials HTMX, páginas por módulo)
│       └── static/                  # CSS3 acessível, JS (áudio, sw.js offline), imagens aprovadas
└── tests/
    ├── unit/
    ├── integration/
    └── bdd/                         # Cenários verificáveis US01–US11 + casos éticos
```

> **Nota de alinhamento com a Sprint 4:** Os 6 serviços conceituais do diagrama PlantUML da Sprint 4 são preservados semanticamente, porém desdobrados em módulos mais coesos (`learning` + `quizzes`, `culture` + `audio` + `dictionary`, `progress`, `gamification`, `offline`, `premium`) e acrescidos dos módulos transversais necessários à implementação (`auth` e `curation`).

### 3.1. Análise do Diagrama UML Existente e Divergências com a Arquitetura Proposta

A análise do arquivo [NheengaTupi_Componentes_Sprint4.puml](../../diagramas/NheengaTupi_Componentes_Sprint4.puml) e da imagem [Diagrama_Componentes_UML_Sprint4.png](../../diagramas/Diagrama_Componentes_UML_Sprint4.png) identificou os seguintes pontos:

| Elemento na Sprint 4 (UML) | Situação / Divergência Observada | Solução na Arquitetura Alvo |
| :--- | :--- | :--- |
| `Interface Móvel` + `Controladores MVC` | Pressupõe cliente móvel nativo (`Android/iOS`) com MVC genérico. | Substituído por **Web Responsiva (*mobile-first*)** com **Jinja2 + HTMX + PWA** e rotas FastAPI (`APIRouter`) com CSRF. |
| `Serviço de Aprendizagem` | Agrupa lições (`US01`) e quizzes (`US02`) no mesmo componente. | Desdobrado em `learning` e `quizzes` para reduzir acoplamento e respeitar a separação modular. |
| `Serviço de Conteúdo Linguístico e Cultural` | Concentra cultura (`US03`), áudio (`US04`), dicionário (`US09`) e frases (`US11`). | Desdobrado em `culture`, `audio` e `dictionary`, mantendo independência de regras. |
| `Serviço de Progresso e Revisão` & `Metas e Pontuação` | Coerentes com `US05`, `US06` e `US08`, porém sem detalhar isolamento por `user_id`. | Mantidos como `progress` e `gamification` com filtragem obrigatória por usuário autenticado. |
| `Serviço Offline` | No `.puml`, liga-se diretamente a `Serviço de Conteúdo` e `Armazenamento Local Offline`, sem passar pela interface `Repositórios` para log de downloads. | `offline` consulta `learning`/`audio` via camada de serviço para empacotar JSON sem PII e usa repositório próprio para histórico de disponibilidade. |
| *Ausentes no UML* | Não representa **Autenticação/Sessão/Privacidade** nem **Curadoria Editorial (5 estados + `UE13`)**. | Adicionados módulos transversais `auth` e `curation` como pilares de segurança e ética. |

### 3.2. Como os Requisitos Éticos (`UE01–UE25`) Moldam a Arquitetura

- **Privacidade por padrão e LGPD (`UE01`, `UE10`, `UE15`, `UE24`):** exige rotas públicas sem login para estudo básico (`learning`, `culture`, `dictionary`) e módulo `auth` com `allow_progress_sharing=False`, isolamento estrito por `user_id` nos repositórios de `progress`/`gamification` e endpoint de anonimização de conta.
- **Governança cultural e proveniência (`UE03`, `UE06`, `UE09`, `UE11`, `UE12`, `UE21`, `UE25`):** impõe `ProvenanceMixin` obrigatório nas entidades de conteúdo, máquina de 5 estados em `curation` e filtro central `apply_public_content_filter` impedindo exibição de dados não validados.
- **Acessibilidade e alternativas textuais (`UE02`, `UE17`, `UE22`):** exige `transcript_tupi` obrigatório em `AudioAsset`, HTML5 semântico, ARIA e CSS de alto contraste sem scripts inline.
- **Canal de correção (`UE13`):** exige entidade `ContentReport`, rota pública de envio e fila restrita a `curator`/`admin`.
- **Educação respeitosa e transparência (`UE04`, `UE05`, `UE07`, `UE08`, `UE14`, `UE16`, `UE18`, `UE19`, `UE20`, `UE23`):** proíbe ranking competitivo, mensagens punitivas, cobranças ocultas e inclusão de PII em pacotes offline (`US07`).

---

## 4. Fluxo de Dependências (Regra de Ouro)

```text
[Templates Jinja2 / HTMX / PWA]
            │
            ▼
[Rotas FastAPI (Presentation/Controllers)] ──(Depends)──▶ [Auth / Session / CSRF]
            │
            ▼
[Serviços de Aplicação / Domínio]
            │
            ▼
[Interfaces / Repositórios SQLAlchemy 2.x]
            │
            ▼
[PostgreSQL + Storage Local de Mídia]
```

Regras estritas:
1. Dependências apontam **de cima para baixo**; módulos de domínio nunca importam `fastapi.Request` ou `Jinja2Templates`.
2. Comunicação entre módulos ocorre apenas pela camada de **Serviços** (ex.: `quizzes` notifica `progress` e `gamification` via serviço/contrato explícito, evitando acoplamento direto entre repositórios de módulos distintos).
3. Consultas de progresso, revisão, metas e downloads **sempre recebem `user_id` autenticado**, garantindo isolamento por usuário no repositório.

---

## 5. Governança Ética e Máquina de Estados do Conteúdo

Para cumprir rigorosamente a **Seção 7 (Requisitos Éticos e Culturais)** e as `UE03, UE06, UE09, UE11, UE12, UE21, UE25`:

### 5.1. Metadados Obrigatórios de Proveniência
Toda entidade de conteúdo linguístico ou cultural (`Lesson`, `QuizQuestion`, `DictionaryEntry`, `EverydayPhrase`, `CulturalArticle`, `AudioAsset`) deve herdar/compor campos obrigatórios:
- `source_reference` *(obrigatório não vazio para publicação)*: citação bibliográfica, corpus ou comunidade de origem;
- `usage_context` *(texto)*: contexto de uso histórico, regional ou situacional;
- `linguistic_variant` *(opcional/nullable)*: ex. *Tupi Antigo (sécs. XVI–XVII)*, *Nheengatu*, etc.;
- `uncertainty_note` *(opcional/nullable)*: explicitação de divergências acadêmicas ou limites (`UE21`);
- `validation_status` *(Enum)*: estado editorial;
- `validated_by` *(nullable)*: nome/perfil do revisor humano responsável quando conhecido;
- `validated_at` *(timestamp nullable)*;
- `is_demo_data` *(bool, default `False`)*: identifica explicitamente dados demonstrativos usados apenas para desenvolvimento/testes, exibindo selo visual inequívoco na interface para jamais serem confundidos com Tupi autêntico.

### 5.2. Máquina de Estados de Conteúdo (5 Estados)

```text
  [RASCUNHO] ──(submeter)──▶ [PENDENTE_VALIDACAO]
       ▲                              │
       │            ┌─────────────────┼─────────────────┐
       │            ▼                 ▼                 ▼
       └──── [REJEITADO]         [VALIDADO]        [ARQUIVADO]
                                      │                 ▲
                                      └───(arquivar)────┘
```

**Invariantes de domínio aplicadas nos repositórios e serviços públicos:**
- **Regra de exibição pública:** Consultas estudantis (`US01`, `US02`, `US03`, `US04`, `US09`, `US11`, `US07`) filtram **estritamente** `validation_status == VALIDADO` (ou, em ambiente explicitamente configurado como demonstração/testes, registros marcados com `is_demo_data == True` e aviso visível de dado demonstrativo).
- **Áudios (`US04` / `UE06`):** Se um verbete ou lição estiver `VALIDADO`, mas o `AudioAsset` vinculado não estiver `VALIDADO` ou estiver ausente, a interface **não simula reprodução** e informa explicitamente que o áudio validado não está disponível, mantendo a grafia visível (`UE17`).
- **Sinalização de erros (`UE13`):** Qualquer usuário pode registrar um `ContentReport` vinculado ao item de conteúdo, ficando armazenado para triagem na área de curadoria.

---

## 6. Modelagem de Dados Conceitual (PostgreSQL)

Principais entidades previstas para o schema relacional:

- **Identidade e Segurança (`auth`):**
  - `users`: `id` (UUID), `email` (único), `display_name` (opcional/mínimo — `UE15`), `password_hash`, `role` (`student`, `curator`, `admin`), `is_active`, `created_at`, `deleted_at` (suporte à exclusão `UE01`).
  - `user_sessions`: `id`, `user_id`, `session_token_hash`, `expires_at`, `revoked_at`, `created_at` (controle real de sessão revogável no servidor).
  - `user_privacy_preferences`: `user_id`, `allow_progress_sharing` (default `False` — `UE01`/`UE24`), `daily_goal_minutes_or_lessons`, `notifications_enabled` (`UE18`).

- **Conteúdo Educacional e Curadoria (`learning`, `quizzes`, `culture`, `audio`, `dictionary`, `curation`):**
  - `content_sources`: `id`, `code` (único), `title`, `author_or_institution`, `publication_year` (check 1500–2100), `source_type`, `reference_url`, `is_verified_source`.
  - `content_validations`: `id`, `content_type`, `content_id` (único por alvo), `source_id` (FK `content_sources`), `status` (`ValidationStatus`), `validator_user_id` (FK `users`), `validator_name`, `validated_at`, `is_demo_data`.
  - `learning_modules`: `id`, `slug`, `title`, `description`, `display_order`, `source_id` (FK `content_sources`), + proveniência/`validation_status`.
  - `lessons`: `id`, `module_id` (FK `learning_modules`), `source_id` (FK `content_sources`), `slug`, `title`, `level_order`, `summary`, `is_premium`, `offline_compatible`, + campos de proveniência e `validation_status`.
  - `lesson_steps`: `id`, `lesson_id`, `step_order`, `content_body`, `tupi_term`, `portuguese_meaning`, + proveniência/`validation_status`.
  - `vocabulary_words`: `id`, `lesson_id` (FK `lessons`), `source_id` (FK `content_sources`), `word_tupi`, `normalized_word`, `translation_pt`, `grammatical_note`, `example_phrase`, + proveniência/`validation_status`.
  - `quiz_questions` e `quiz_options`: `id`, `lesson_id`, `prompt`, `explanation_text` (`UE20`), `is_correct`, `feedback_respectful` (`UE04`), + proveniência/`validation_status`.
  - `cultural_articles`: `id`, `title`, `slug`, `body_markdown`, `lesson_id` (opcional), + proveniência/`validation_status`.
  - `audio_assets`: `id`, `file_path`, `mime_type`, `duration_ms`, `transcript_tupi` (`UE17`), `speaker_or_source`, + proveniência/`validation_status`.
  - `dictionary_entries`: `id`, `term_tupi`, `normalized_term` (busca insensível a acentos/caixa), `meaning_pt`, `grammatical_class`, `audio_id`, + proveniência/`validation_status`.
  - `everyday_phrases`: `id`, `category`, `phrase_tupi`, `translation_pt`, `audio_id`, + proveniência/`validation_status`.
  - `content_reports` (`UE13`): `id`, `target_type`, `target_id`, `reporter_user_id` (nullable), `description`, `status` (`open`, `reviewing`, `resolved`, `dismissed`), `resolution_note`.

- **Progresso, Gamificação, Offline e Premium (`progress`, `gamification`, `offline`, `premium`):**
  - `user_lesson_progress`: `id`, `user_id`, `lesson_id`, `status` (`in_progress`, `completed`), `last_step_order`, `completed_at`.
  - `quiz_attempts`: `id`, `user_id`, `lesson_id`, `score_correct`, `total_questions`, `status`, `completed_at` (privado por padrão — `UE10`).
  - `study_goal_profiles`: `id`, `user_id`, `total_points`, `daily_lesson_goal` (`1..10`), `daily_points_goal` (`10..200`) (validado sem punições — `US08`, `UE08`, `UE18`).
  - `point_transactions`: `id`, `user_id`, `source_type`, `source_id`, `points`, `reason`, `awarded_at` com `UniqueConstraint("user_id", "source_type", "source_id")` para idempotência e transparência (`UE23`).
  - `offline_package_logs`: `id`, `user_id`, `lesson_id`, `content_version`, `package_size_bytes`, `is_active`, `downloaded_at`, `last_synced_at`, `removed_at`.
  - `subscription_plans` e `user_subscriptions`: planos gratuitos/Premium demonstrativos (`US10`), benefícios, condições, preço demonstrativo (`is_demo_pricing`), status (`active`/`canceled`) e confirmação explícita obrigatória (`confirmed_terms`) antes da ativação (`UE05`, `UE16`).

---

## 7. Estratégia de Segurança e Privacidade (LGPD)

1. **Autenticação e Sessão:**
   - Senhas armazenadas exclusivamente com **Argon2id** (via `argon2-cffi` ou `pwdlib`).
   - Sessões com token aleatório criptográfico (`secrets.token_urlsafe(32)`), armazenado em banco como hash SHA-256, transportado em cookie `HttpOnly`, `SameSite=Lax` (e `Secure=True` em HTTPS).
2. **Proteção CSRF:**
   - Token CSRF por sessão validado em todas as requisições `POST/PUT/PATCH/DELETE` (incluindo requisições HTMX via header `X-CSRF-Token` e endpoints JSON `/offline/*`).
3. **Acesso Público Mínimo (`UE15`) vs. Acesso Autenticado:**
   - Visitantes sem conta podem consultar lições básicas gratuitas (`US01`), cultura (`US03`), dicionário (`US09`), frases (`US11`) e comparativo de planos (`US10`) sem coleta de dados pessoais.
   - Recursos que armazenam histórico individual (`US05`, `US06`, `US07`, `US08`, adesão em `US10`, exclusão `UE01`) exigem sessão autenticada e filtragem estrita por `current_user.id`.
4. **Logs e Tratamento de Erros:**
   - Exceções tratadas centralmente retornando páginas HTML amigáveis ou JSON seguro sem stack traces, senhas, tokens de sessão ou e-mails em logs.
5. **Prevenção a XSS e SQLi:**
   - Escaping automático do Jinja2 habilitado; CSP estrita (`script-src 'self'`, sem JS inline); queries exclusivamente via SQLAlchemy ORM parametrizado.

---

## 8. Estratégia para Estudo Offline (`US07`) na Arquitetura Web e Requisitos de Infraestrutura

Como a implementação é uma aplicação web responsiva, a `US07` foi implementada sobre padrão **PWA (Progressive Web App)** (`GET /manifest.webmanifest`, `GET /sw.js`, `static/js/offline.js`):
1. **Pacote JSON da lição (`GET /offline/lessons/{id}/package.json`):** exige usuário autenticado e verificação de acesso Premium; entrega apenas lições e itens estritamente `VALIDADO` com `offline_compatible=True` e URLs de áudios validados, **sem incluir PII (`UE19`)** e com `content_version` determinístico (SHA-256).
2. **Service Worker + IndexedDB/Cache API no navegador:** realiza o download transacional do pacote JSON e áudios associados; só grava `POST /offline/logs` e exibe *"Disponível offline neste navegador"* após confirmar persistência local (`US07`). Nunca armazena rotas privadas HTML no cache compartilhado do Service Worker.
3. **Sincronização e resolução de conflitos (`POST /offline/sync`):** concilia alterações offline com o servidor preservando sempre conclusão já atingida (`COMPLETED`) e maior etapa avançada (`last_step_order`), rejeitando conteúdo não elegível (`rejected_ineligible`) e sinalizando `conflict_version_drift` quando o pacote local estiver defasado.
4. **Limitações e requisitos de infraestrutura em produção:**
   - **HTTPS obrigatório em produção:** navegadores só registram Service Workers e habilitam Cache API fora de `localhost` sob HTTPS válido.
   - **PostgreSQL 16+:** obrigatório fora de `APP_ENV=test` (a migração `0008_offline_gamification_premium` cria as tabelas e restrições de Etapa 7).
   - **Gateway de pagamento ausente (`US10`):** preços exibem aviso explícito de modo demonstrativo e não há integração financeira real até definição comercial da equipe.
