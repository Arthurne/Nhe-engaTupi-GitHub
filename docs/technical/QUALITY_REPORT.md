# Relatório de Auditoria de Qualidade e Segurança — Nhe’engaTupi (Etapa 8)

**Data da auditoria:** 2026-11-30  
**Escopo auditado:** Aplicação web completa (`src/nheengatupi`), migrações (`alembic/versions/0001..0008`), templates Jinja2/HTMX, assets PWA/JS (`static/`), configurações e suíte de testes (`tests/`), comparando contra as histórias `US01–US11` e requisitos éticos `UE01–UE25`.

---

## 1. Resumo Executivo e Parecer de Apresentação

- **Parecer para apresentação acadêmica / MVP demonstrativo controlado:** **APTO**, com todas as 11 histórias de usuário funcionais no fluxo principal, **56/56 testes automatizados aprovados** e **0 alertas no `ruff`**.
- **Impedimentos para produção pública imediata (pré-requisitos obrigatórios de infraestrutura e governança):**
  1. **Banco PostgreSQL e HTTPS:** o ambiente local atual não possui PostgreSQL nem Docker instalados; o `APP_ENV=production` exige PostgreSQL, `SECRET_KEY` forte, `DEBUG=False` e HTTPS válido (necessário para `Service Worker` fora de `localhost` e recomendado para `SESSION_COOKIE_SECURE=True`).
  2. **Conteúdo linguístico/cultural autêntico e curadoria completa:** não há dados indígenas reais pré-carregados por curadores; além disso, embora Dicionário e Frases tenham painel editorial completo (`/dictionary/manage`), Lições, Etapas, Vocabulário, Quizzes e Cultura ainda não possuem tela web para transição de `RASCUNHO -> VALIDADO` ou edição de etapas/áudios.
  3. **Regras comerciais e recuperação de senha:** `US10` opera em modo demonstrativo sem gateway de pagamento (`D08`), e a recuperação de senha por e-mail continua indisponível sem provedor SMTP (`D06`).

---

## 2. Problemas Encontrados na Auditoria

### 2.1. Segurança
| Severidade | Problema Identificado | Localização Original |
| :--- | :--- | :--- |
| **Alta** | **`attempt_id` de quiz sem vínculo com `lesson_id` e sem bloqueio após conclusão (IDOR / adulteração de estado):** usuário autenticado podia enviar `attempt_id` concluído ou de outra lição para alterar respostas e recalcular pontuação/eventos. | `modules/quizzes/repository.py`, `modules/quizzes/service.py` |
| **Alta** | **Service Worker armazenando HTML autenticado (`/offline`) com token CSRF em cache compartilhado + precache quebrado:** `SHELL_ASSETS` apontava para `/static/js/audio-player.js` (404), anulando o precache atômico, e o cache de `/offline` retinha HTML autenticado com CSRF e dados locais entre usuários; `removeLessonPackage` não limpava `AUDIO_CACHE`. | `static/sw.js`, `static/js/offline.js` |
| **Média** | **Bypass de assinatura Premium em streaming de áudio:** `GET /audio/{audio_id}/stream` não verificava se o ativo pertencia exclusivamente a lições `is_premium=True`. | `modules/audio/router.py`, `modules/audio/service.py`, `modules/audio/repository.py` |
| **Média** | **`ValidationError` / `JSONDecodeError` não tratados causando HTTP 500 ou JSON bruto:** falha em `POST /goals` com texto não numérico, `POST /account/privacy`, `POST /premium/subscribe`, `POST /offline/logs` e `POST /offline/sync`; além de `unexpected_error_handler` silencioso sem log. | `modules/gamification/router.py`, `modules/auth/router.py`, `modules/premium/router.py`, `modules/offline/router.py`, `core/exceptions.py` |
| **Média** | **Lacunas de defesa em profundidade (configuração, CSP/HTMX, logs e sessão):** `Settings` permitia `debug=True` e segredos repetitivos em produção; HTMX 2.0.4 injetava `<style>` violando `style-src 'self'`; CSP sem `base-uri 'self'` e `object-src 'none'`; `SensitiveDataFilter` não mascarava `Bearer` nem campos JSON; login omitia verificação dummy Argon2; sessão não checava `deleted_at is None`. | `core/config.py`, `core/logging.py`, `main.py`, `templates/base.html`, `modules/auth/service.py`, `modules/auth/repository.py` |
| **Baixa/Média** | **Operações `GET` que criam registros e ausência de rate limiting:** rotas como `GET /lessons/{slug}/quiz?new=1`, `GET /lessons/{slug}`, `GET /dictionary?q=`, `GET /goals` e `GET /premium` realizam inserts idempotentes/criação inicial em `GET`; endpoints de autenticação não possuem rate limiting na camada da aplicação. | `quizzes/router.py`, `learning/router.py`, `dictionary/router.py`, `gamification/router.py`, `premium/router.py` |

### 2.2. Funcional, Navegação e Regras de Negócio
1. **Regressão de etapa de retomada (`US01`):** `ProgressRepository.upsert_lesson_visit` sobrescrevia `last_step_order` para trás ao revisitar `?step=1`.
2. **Eventos duplicados de conclusão (`US05` / `US07`):** `ProgressService.complete_lesson` criava novo `UserActivityEvent` (`"lesson_completed"`) mesmo quando a lição já estava concluída (diretamente ou na sincronização offline).
3. **Links quebrados para lições arquivadas (`US05` / `US06`):** `list_user_lesson_progress` não filtrava `ValidationStatus`, deixando links 404 em `/progress` e `/review`.
4. **Meta diária de lições ignorada (`US08`):** `daily_lesson_goal` era editável, mas não havia contagem de lições concluídas no dia na tela `/goals`.
5. **Regras e fluxo de curadoria em quizzes (`US02`):** `create_draft_question` chamava `get_lesson_detail(slug)` sem usuário, bloqueando curadores em lições Premium (`403`) ou rascunho (`404`).
6. **Gating visual inconsistente para Premium (`US10` / `US01` / `US02`):** `/lessons` e `/quizzes` exibiam CTA que levava direto a `403` para usuários gratuitos, sem direcionar para `/premium`.
7. **Paginação e cura de curingas no Dicionário/Frases (`US09` / `US11`):** `page > total_pages` exibia lista vazia apesar do rótulo `"página N de N"`; termos com `%` e `_` atuavam como curingas SQL `LIKE`.
8. **Leitor e fila offline (`US07`):** `offline.js` podia sobrescrever `"completed"` para `"in_progress"` ao navegar entre etapas antes de sincronizar, sempre iniciava na etapa 0 em vez de retomar, e omitia áudios/avisos do vocabulário.
9. **N+1 e atomicidade na sincronização offline (`US07`):** `get_offline_overview` recarregava lições em loop e `sync_offline_progress` executava múltiplos `commit()` por item.
10. **Fluxo editorial incompleto na UI web (`US01`, `US02`, `US03`, `US04`):** existe cadastro web de rascunhos para lição, questão e artigo cultural, porém não há UI web de transição `RASCUNHO -> VALIDADO` nem cadastro web de `LessonStep`, `VocabularyWord` ou `AudioAsset` (apenas no Dicionário/Frases em `/dictionary/manage`).

---

## 3. Correções Realizadas na Etapa 8

- **Integridade de Quiz (`quizzes/repository.py`, `quizzes/service.py`):**
  - `get_attempt_for_user` agora exige `lesson_id == lesson.id`;
  - tentativas inexistentes/de outra lição retornam `422 ValidationDomainError` e tentativas já concluídas retornam `409 ConflictError`;
  - `create_draft_question` consulta `LearningRepository.get_by_slug_any_status` diretamente, liberando cadastro de rascunhos por curadores inclusive em lições Premium ou em rascunho.
- **Proteção de Áudio Premium (`audio/repository.py`, `audio/service.py`, `audio/router.py`):**
  - `GET /audio/{audio_id}/stream` verifica `is_exclusively_premium` e exige `PremiumService.user_has_premium_access(user)` (`403` caso contrário), mantendo áudios gratuitos e compartilhados acessíveis normalmente.
- **PWA / Service Worker / Offline (`sw.js`, `offline.js`, `app.js`, `offline/repository.py`, `offline/service.py`):**
  - Corrigido `SHELL_ASSETS` em `sw.js` (removido `audio-player.js`, adicionados `app.js` e `htmx.min.js`) e **removido o cache de HTML autenticado (`/offline`)** do cache compartilhado;
  - `removeLessonPackage` remove mídias órfãs do `AUDIO_CACHE`, e o envio do formulário de logout (`[data-clear-offline-on-submit='true']`) limpa `IndexedDB` e `AUDIO_CACHE` no cliente;
  - `queueOfflineProgress` preserva `"completed"` e `max(last_step_order)`; `openOfflineReader` retoma da etapa local salva e renderiza áudio/aviso do vocabulário;
  - Eliminado o N+1 em `OfflineRepository.list_eligible_lessons` e consolidado o `commit()` único por requisição em `sync_offline_progress` (`commit=False` no `ProgressService`).
- **Progresso, Metas e Navegação (`progress/*`, `gamification/*`, `learning/*`, `quizzes/*`, `dictionary/*`):**
  - `upsert_lesson_visit` usa `max(record.last_step_order, step_order, 1)`;
  - `mark_lesson_completed` evita duplicação de `UserActivityEvent` de conclusão;
  - `list_user_lesson_progress` filtra apenas lições públicas/válidas para evitar links 404 em `/progress` e `/review`;
  - `mark_word_reviewed` valida pertencimento em consulta SQL única;
  - `GamificationService` e `goals.html` passaram a exibir `lessons_today / daily_lesson_goal` e aceitar/validar entradas não inteiras com mensagem HTML amigável (`422`);
  - `learning/list.html` e `quizzes/index.html` exibem badge `Premium` e botão `"Acessar com Premium"` para `/premium` quando bloqueado;
  - `DictionaryRepository` escapa `\`, `%` e `_` no `LIKE`, e `DictionaryService` reconsulta a página ajustada quando `page > total_pages`.
- **Segurança Transversal (`core/config.py`, `core/logging.py`, `core/exceptions.py`, `main.py`, `base.html`, `auth/*`):**
  - `Settings` proíbe `debug=True` e segredos fracos em produção;
  - CSP reforçada (`base-uri 'self'`, `object-src 'none'`), `Permissions-Policy`, `<meta name="htmx-config" content='{"includeIndicatorStyles":false}'>`;
  - `SensitiveDataFilter` mascara `Bearer ...` e segredos em JSON;
  - `DomainError` para HTMX retorna alerta HTML enxuto em vez de layout completo e `unexpected_error_handler` registra `logger.exception`;
  - `AuthService.login` aplica verificação dummy Argon2 contra enumeração temporal e `AuthRepository` checa `User.deleted_at is None`;
  - Validação defensiva contra HTTP 500 adicionada em `/account/privacy`, `/premium/subscribe`, `/offline/logs` e `/offline/sync`.

---

## 4. Testes Executados e Resultados

- **Comando executado após todas as correções:**
  - `.\.venv\Scripts\pytest.exe`
  - `.\.venv\Scripts\ruff.exe check src tests alembic`
- **Resultado observado:**
  - **Pytest:** **56 passed** (0 falhas) cobrindo:
    - Unitários (`tests/unit/`): segurança/configuração/log, máquina de curadoria 5 estados, normalização lexical, tokens HMAC de quiz, gamificação/Premium/offline/conflitos;
    - Integração (`tests/integration/`): fundação, health check 503, migrações Alembic (`0001..0008` `upgrade -> downgrade -> upgrade`), autenticação/sessão/CSRF/IDOR/LGPD, curadoria/denúncias, e nova suíte `test_security_and_qa_audit.py` (7 casos de regressão e segurança da Etapa 8);
    - BDD (`tests/bdd/`): cenários `US01–US11`.
  - **Ruff:** **All checks passed!** (0 violações em `src`, `tests` e `alembic`).

---

## 5. Pendências e Riscos Residuais

| Item | Tipo | Impacto / Mitigação |
| :--- | :--- | :--- |
| **Painel editorial web para `LessonStep`, `VocabularyWord`, `CulturalArticle` (transição) e `AudioAsset`** | Funcionalidade incompleta (UI admin) | Dicionário/Frases já possuem fluxo completo; os demais dependem de operação em banco/script administrativo até a criação de telas dedicadas. |
| **Recuperação de senha (`US` Auth)** | Pendência de infraestrutura | Rota `/auth/forgot-password` informa indisponibilidade de SMTP (`D06`); requer integração com serviço de e-mail para reset seguro. |
| **Gateway de pagamento e preço oficial (`US10`)** | Decisão comercial pendente | Modo demonstrativo transparente ativo (`is_demo_pricing=True`, `D08`), sem cobrança financeira. Restringir auto-ativação demonstrativa em produção quando houver gateway. |
| **Validação real em PostgreSQL e navegador PWA** | Infraestrutura / E2E manual | Suíte validada em SQLite isolado (`APP_ENV=test`) pela ausência local de PostgreSQL/Docker e browser headless. Executar `pytest` com `TEST_DATABASE_URL` apontando para PostgreSQL e validar `sw.js`/`IndexedDB` sob HTTPS no deploy. |
| **Rate limiting e enums/constraints históricas Alembic (`0003`/`0006`/`0008`)** | Hardening operacional | Recomendado rate limiting por IP/conta no proxy reverso (Nginx/Cloudflare) em `/auth/login`, `/auth/register` e `/curation/report`; migrações funcionam em `upgrade/downgrade`, mas padronização de nomes de constraints pode ser consolidada antes de banco de produção legado. |
| **Mutações benignas em `GET` e ordem fixa de alternativas ao criar rascunho de quiz** | Arquitetura / UX | `GET ?new=1`, `GET /lessons/{slug}` e `GET /dictionary?q=` persistem histórico/tentativa por conveniência SSR (migrar `?new=1` para `POST` futuramente); `create_draft_question` insere correta na ordem 1 (embaralhamento na exibição pode ser adicionado na visualização). |

---

## 6. Estado Final de Cada User Story (`US01–US11`)

| ID | História | Estado | Evidência / Observações |
| :--- | :--- | :--- | :--- |
| **US01** | Acessar lições básicas | **Concluída (core + retomada)** | Catálogo, navegação, retomada sem regressão, conclusão idempotente e gate Premium testados (`test_bdd_us01_us02.py`, `test_bdd_us03_us04_learning.py`, `test_security_and_qa_audit.py`). Falta apenas UI web de transição editorial para `Lesson`/`LessonStep`. |
| **US02** | Responder quizzes | **Concluída** | Correção backend, múltiplas tentativas, imutabilidade pós-conclusão, vínculo à lição e rascunho por curador verificados (`test_bdd_us01_us02.py`, `test_bdd_us05_us06_review.py`, `test_security_and_qa_audit.py`). |
| **US03** | Conhecer história e cultura indígena | **Concluída (leitura + rascunho)** | Listagem, leitura, fontes, contexto, incertezas e estado vazio validados (`test_bdd_us03_us04_learning.py`). Falta apenas tela web de aprovação `RASCUNHO -> VALIDADO`. |
| **US04** | Ouvir áudios das palavras em Tupi | **Concluída** | Streaming validado, alternativa escrita, indisponibilidade honesta, anti-traversal e bloqueio Premium verificados (`test_bdd_us03_us04_learning.py`, `test_security_and_qa_audit.py`). |
| **US05** | Acompanhar progresso | **Concluída** | Painel privado, histórico único sem duplicatas, filtragem de lições arquivadas, aviso `UE14` e isolamento por usuário testados (`test_bdd_us05_us06_review.py`, `test_security_and_qa_audit.py`). |
| **US06** | Revisar palavras e lições anteriores | **Concluída** | Revisão privada de lições/palavras sem expor erros antigos e sem links quebrados verificada (`test_bdd_us05_us06_review.py`, `test_security_and_qa_audit.py`). |
| **US07** | Baixar lições para estudar sem internet | **Concluída (backend + cliente PWA estático)** | Pacote `VALIDADO` sem PII, `sw.js` sem cache autenticado, sincronização atômica com conflitos e limpeza de cache local implementados e testados no backend (`test_gamification_offline_premium.py`, `test_bdd_us07_us08_us10.py`, `test_security_and_qa_audit.py`). Testagem em navegador real sob HTTPS pendente em deploy. |
| **US08** | Receber pontos e cumprir metas | **Concluída** | Regras transparentes, idempotência, acompanhamento diário de pontos e lições (`lessons_today / daily_lesson_goal`) e validação amigável sem punição verificados (`test_bdd_us07_us08_us10.py`, `test_security_and_qa_audit.py`). |
| **US09** | Consultar dicionário Tupi-Português | **Concluída** | Busca tolerante a acentos com escape de curingas SQL, detalhes, histórico, curadoria 5 estados e paginação ajustada verificados (`test_bdd_us09_us11_dictionary.py`, `test_security_and_qa_audit.py`). |
| **US10** | Acessar conteúdos Premium | **Concluída (modo demonstrativo)** | Base gratuita preservada, comparativo transparente, confirmação explícita, cancelamento imediato e bloqueio de lições/quizzes/áudios/pacotes offline Premium verificados (`test_bdd_us07_us08_us10.py`, `test_security_and_qa_audit.py`). Pagamento real pendente de decisão comercial. |
| **US11** | Visualizar frases cotidianas | **Concluída** | Categorias, tradução, contexto, fontes, paginação e curadoria 5 estados verificados (`test_bdd_us09_us11_dictionary.py`). |
