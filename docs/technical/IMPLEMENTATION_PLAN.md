# Plano de Implementação — Nhe’engaTupi

**Premissa:** Este plano segue abordagem incremental por etapas verificáveis.  
**Estado atual:** Etapas 0, 1 e 2 concluídas e verificadas; **Etapas 3 a 6 aguardam aprovação antes de qualquer implementação adicional.**

**Distinção documental obrigatória:**
- **Decisões existentes:** especificações do Backlog v2 (`US01–US11`), requisitos éticos (`UE01–UE25`), arquitetura em 3 camadas / monólito modular e preservação do Backlog v1 como histórico.
- **Recomendações técnicas:** implementação Web responsiva + PWA, desdobramento modular (`learning`, `quizzes`, `culture`, `audio`, `dictionary`, `progress`, `gamification`, `offline`, `premium`, `auth`, `curation`) e modo híbrido de autenticação (`UE15`).
- **Pendências de validação:** aprovação formal das `UE01–UE25` pela equipe, fornecimento de acervo Tupi e áudios validados por fontes humanas, regras numéricas de pontuação/metas (`US08`), definição comercial/gateway do Premium (`US10`) e destino definitivo dos itens herdados do Backlog v1.

---

## 1. Critérios para Considerar o MVP Concluído

O MVP do **Nhe’engaTupi** será considerado concluído somente quando **todos** os critérios abaixo forem atendidos e verificados:

1. **Cobertura funcional completa do Backlog v2 (`US01–US11`):** todas as 11 histórias implementadas de ponta a ponta (backend PostgreSQL + serviços + rotas + interface web responsiva), sem telas estáticas simuladas.
2. **Conformidade ética (`UE01–UE25`) garantida por código e testes:**
   - Bloqueio rigoroso na camada de serviço/repositório para que conteúdos em `Rascunho`, `Pendente de validação`, `Rejeitado` ou `Arquivado` não sejam exibidos como autênticos;
   - Dados demonstrativos usados no seed/testes claramente sinalizados (`is_demo_data = True` + aviso visível na UI);
   - Alternativa textual obrigatória para todos os áudios (`UE17`) e ausência de simulação de áudio indisponível (`US04`);
   - Privacidade por padrão (`UE01`, `UE10`, `UE24`), gamificação não punitiva (`UE08`, `UE18`), feedback respeitoso (`UE04`, `UE20`), transparência Premium (`UE05`, `UE16`) e canal de sinalização de erro (`UE13`).
3. **Segurança verificada:** autenticação por sessão segura + hash Argon2id, proteção CSRF em formulários/HTMX, isolamento por `user_id`, variáveis via `.env`, `.env.example` documentado e logs sem dados sensíveis.
4. **Qualidade automatizada:**
   - Suíte `pytest` executada e 100% aprovada (unitários de domínio, integração com banco e testes dos cenários BDD `US01–US11`);
   - Linter/formatador `ruff` sem erros;
   - Migrações `alembic` aplicando e revertendo de forma limpa sobre PostgreSQL.
5. **Acessibilidade e responsividade:** HTML5 semântico, navegação por teclado, contraste adequado, rótulos ARIA em controles de áudio/formulários e layout funcional em viewport mobile e desktop.

---

## 2. Dependências Entre Funcionalidades

```text
[Fase 0: Base, PostgreSQL, Alembic, Config, Segurança/Auth]
           │
           ├──▶ [Fase 1: Curadoria & Proveniência (5 estados + Seed Demo)]
           │           │
           │           ├──▶ [US01 Lições] ──▶ [US02 Quizzes]
           │           │         │                 │
           │           │         ▼                 ▼
           │           ├──▶ [US04 Áudio]     [US05 Progresso] ◀──▶ [US06 Revisão]
           │           │                           │
           │           ├──▶ [US03 Cultura + UE13]  └──▶ [US08 Pontos & Metas]
           │           │
           │           ├──▶ [US09 Dicionário & US11 Frases]
           │           │
           │           └──▶ [US07 Offline PWA] (depende de US01 + US04)
           │
           └──▶ [US10 Premium & Transparência] (depende de Auth + US01)
```

---

## 3. Ordem de Implementação (Fases e Entregas)

### Etapa 0 — Fundação do Projeto, Infraestrutura e Segurança Base *(Concluída)*
- **Objetivo:** Preparar ambiente reproduzível com FastAPI, PostgreSQL, Alembic, Docker Compose, configuração por `.env`, autenticação por sessão/Argon2id, CSRF e layout base acessível.
- **Funcionalidades:** `/health`, `/` (início acessível), cadastro opcional mínimo (`UE15`), login/logout com sessão revogável, preferências de privacidade (`UE18`, `UE24`) e anonimização/exclusão de conta (`UE01`).
- **Arquivos previstos:** `pyproject.toml`, `docker-compose.yml`, `Dockerfile`, `.env.example`, `alembic/`, `src/nheengatupi/main.py`, `src/nheengatupi/core/*`, `src/nheengatupi/shared/*`, `src/nheengatupi/modules/auth/*`, `templates/base.html`, `templates/home.html`, `templates/auth/*`, `static/css/main.css`, `static/js/*`.
- **Dependências:** Compatibilidade Python 3.12+/3.14 e PostgreSQL (ou SQLite isolado apenas em `APP_ENV=test`).
- **Riscos:** Ausência de Docker/PostgreSQL local na máquina atual exige validação posterior em PostgreSQL real.
- **Testes necessários:** Unitários de config/Argon2id/CSRF/redação de logs; integração de ciclo completo de sessão, CSRF e Alembic `upgrade/downgrade`.
- **Critérios de conclusão:** `/health` operacional, autenticação/CSRF/exclusão testados, `pytest` e `ruff` aprovados.

### Etapa 1 — Núcleo de Curadoria Editorial e Sinalização (`curation` + `shared`) *(Concluída)*
- **Objetivo:** Implementar proveniência obrigatória, máquina de 5 estados (`Rascunho`, `Pendente de validação`, `Validado`, `Rejeitado`, `Arquivado`), filtro ético público e canal de reporte de erros (`UE13`).
- **Funcionalidades:** Submissão de sinalização sem login obrigatório (`UE13`, `UE15`), fila de triagem para curadores/admins, trilha de auditoria (`CurationAuditLog`) e utilitário explícito de dados demonstrativos (`is_demo_data=True`).
- **Arquivos previstos:** `src/nheengatupi/modules/curation/*`, `alembic/versions/0002_curation_reports.py`, `templates/curation/*`, `tests/unit/test_curation_workflow.py`, `tests/integration/test_curation_routes.py`.
- **Dependências:** Etapa 0 (`auth` e papéis `student`/`curator`/`admin`).
- **Riscos:** Uso acidental de dados de teste como autênticos; mitigado bloqueando promoção de `is_demo_data=True` para `Validado`.
- **Testes necessários:** Unitários da máquina de estados e bloqueios sem fonte/contexto/validador; integração RBAC `401`/`403` e submissão HTMX.
- **Critérios de conclusão:** Transições inválidas bloqueadas, filtro de publicação validado e fila de curadoria testada.

### Etapa 2 — Núcleo de Aprendizagem e Prática (`US01` Lições + `US02` Quizzes) *(Concluída)*
- **Objetivo:** Implementar catálogo e leitura progressiva de lições básicas (`US01`) e prática por quizzes com feedback respeitoso e explicativo (`US02`).
- **Funcionalidades:** Listagem e navegação por etapas sem login (`UE15`), estado vazio claro, quiz com diferenciação acerto/erro, explicação obrigatória (`UE20`), nova tentativa (`UE04`), resultado final e gravação de `QuizAttempt` privado quando autenticado.
- **Arquivos previstos:** `src/nheengatupi/modules/learning/*`, `src/nheengatupi/modules/quizzes/*`, `alembic/versions/0003_learning_and_quizzes.py`, `templates/learning/*`, `templates/quizzes/*`, `tests/unit/test_learning_and_quizzes.py`, `tests/bdd/test_bdd_us01_us02.py`.
- **Dependências:** Etapas 0 e 1 (`ProvenanceMixin`, `apply_public_content_filter`).
- **Riscos:** Adulteração de estado do quiz no cliente; mitigado com estado assinado por HMAC-SHA256.
- **Testes necessários:** Unitário de assinatura do quiz; BDD/integração de todos os cenários `US01` e `US02` (incluindo estado vazio, rascunho oculto e selo demo).
- **Critérios de conclusão:** Cenários BDD `US01` e `US02` 100% verdes e sem falhas no Ruff.

### Etapa 3 — Conteúdo Cultural, Áudio e Consulta Linguística (`US03`, `US04`, `US09`, `US11`) *(Aguardando aprovação)*
- **Objetivo:** Disponibilizar conteúdos histórico-culturais, suporte auditivo acessível, dicionário Tupi–Português e frases cotidianas por categoria com rigor editorial.
- **Funcionalidades:**
  - `US03`: Artigos histórico-culturais com fonte, contexto e sinalização de incertezas (`UE03`, `UE12`, `UE21`, `UE25`);
  - `US04`: Streaming/player acessível com grafia visível (`UE17`) e aviso honesto quando áudio validado não existir (`UE06`);
  - `US09`: Busca normalizada no dicionário Tupi–Português com variantes, contexto, fonte e estado vazio claro;
  - `US11`: Frases cotidianas filtradas por categoria com tradução, contexto e bloqueio de não validadas.
- **Arquivos previstos:** `src/nheengatupi/modules/audio/*`, `src/nheengatupi/modules/culture/*`, `src/nheengatupi/modules/dictionary/*`, `alembic/versions/0004_culture_audio_dictionary.py`, `templates/culture/*`, `templates/dictionary/*`, `templates/audio/_player.html`, `tests/unit/test_dictionary_and_audio.py`, `tests/bdd/test_bdd_us03_us04_us09_us11.py`.
- **Dependências:** Etapas 1 e 2.
- **Riscos:** Ausência de arquivos de áudio reais e verbetes validados no repositório; exibir estados vazios/indisponíveis honestos e marcar eventuais dados demonstrativos explicitamente.
- **Testes necessários:** Unitários de normalização de busca e validação de áudio; integração/BDD cobrindo buscas com/sem resultado, áudio indisponível sem simulação, incerteza cultural e bloqueio de rascunhos.
- **Critérios de conclusão:** Todos os cenários BDD `US03`, `US04`, `US09` e `US11` aprovados em `pytest` e lint limpo.

### Etapa 4 — Progresso Privado, Revisão e Gamificação Saudável (`US05`, `US06`, `US08`) *(Aguardando aprovação)*
- **Objetivo:** Implementar acompanhamento privado de aprendizagem, revisão de conteúdos estudados e pontos/metas não punitivas integrados às lições e quizzes.
- **Funcionalidades:**
  - `US05`: Painel de progresso privado por padrão (`UE01`), nota clara de que conclusão não equivale a fluência (`UE14`) e controle de consentimento (`UE24`);
  - `US06`: Lista e reabertura privada de lições e palavras estudadas (`UE10`) com estado vazio informativo;
  - `US08`: Pontuação transparente (`UE23`) e metas diárias editáveis com validação de limites e zero mensagens punitivas (`UE08`, `UE18`).
- **Arquivos previstos:** `src/nheengatupi/modules/progress/*`, `src/nheengatupi/modules/gamification/*`, integração nos serviços `learning`/`quizzes`, `alembic/versions/0005_progress_and_gamification.py`, `templates/progress/*`, `templates/gamification/*`, `tests/unit/test_gamification_rules.py`, `tests/bdd/test_bdd_us05_us06_us08.py`.
- **Dependências:** Etapas 0, 2 e 3.
- **Riscos:** Vazamento de progresso entre usuários ou regras numéricas arbitrárias em `US08`; garantir `user_id` em toda consulta e explicitar regras na UI.
- **Testes necessários:** Unitários de pontuação/limites de meta; integração de isolamento entre usuário A e B; BDD `US05`, `US06` e `US08`.
- **Critérios de conclusão:** Isolamento estrito por usuário comprovado e integração completa com conclusão de lição/quiz.

### Etapa 5 — Modo Offline PWA (`US07`) e Transparência Premium (`US10`) *(Aguardando aprovação)*
- **Objetivo:** Permitir download seguro de lições compatíveis para estudo offline e apresentar oferta Premium transparente mantendo a base gratuita funcional.
- **Funcionalidades:**
  - `US07`: Manifesto JSON sem PII (`UE19`), Service Worker + IndexedDB/Cache API, marcação de disponível offline apenas após sucesso, comunicação de falhas e remoção local (`UE07`);
  - `US10`: Comparativo Gratuito vs. Premium com preço/limites/condições claros (`UE05`), confirmação explícita em 2 etapas, preservação integral do acesso gratuito (`UE16`) e abstração de pagamento sem cobrança real.
- **Arquivos previstos:** `src/nheengatupi/modules/offline/*`, `src/nheengatupi/modules/premium/*`, `alembic/versions/0006_offline_and_premium.py`, `static/sw.js`, `static/manifest.webmanifest`, `static/js/offline.js`, `templates/offline/*`, `templates/premium/*`, `tests/bdd/test_bdd_us07_us10.py`.
- **Dependências:** Etapas 2, 3 e 4.
- **Riscos:** Falha de cota no navegador e indefinição comercial/gateway em `US10`; tratar erros de storage no JS e isolar gateway atrás de interface.
- **Testes necessários:** Validação de ausência de PII no payload offline, fluxo de download/falha/remoção, regras de acesso gratuito vs. Premium e confirmação explícita.
- **Critérios de conclusão:** BDD `US07` e `US10` aprovados e fluxo offline funcional em navegador moderno.

### Etapa 6 — Hardening, Auditoria Final de Qualidade, Acessibilidade e Documentação *(Aguardando aprovação)*
- **Objetivo:** Consolidar segurança, acessibilidade, cobertura de testes e documentação final para entrega e execução em PostgreSQL.
- **Funcionalidades:** Revisão de headers HTTP/CSP/CSRF, verificação de acessibilidade (teclado, foco, contraste, ARIA), revisão do `README.md` técnico de execução e validação final de migrações em PostgreSQL.
- **Arquivos previstos:** Ajustes pontuais em `templates/*`, `static/css/main.css`, `docs/technical/*`, `tests/*` e guia de execução.
- **Dependências:** Etapas 0–5 concluídas.
- **Riscos:** Ambiente local sem Docker/PostgreSQL pode limitar teste contra PostgreSQL real nesta máquina caso não seja provisionado.
- **Testes necessários:** Execução integral de `pytest` (unitário + integração + BDD), `ruff check`, `ruff format --check` e conferência de migrações `0001`–`0006`.
- **Critérios de conclusão:** Todos os critérios de MVP (Seção 1) atendidos e evidências reais registradas sem lacunas omitidas.

---

## 4. Estratégia de Testes e Qualidade (Definição de Pronto)

Conforme a Seção 9 das diretrizes do projeto, uma funcionalidade só será dada como concluída após cumprir os 6 critérios (implementada, integrada, critérios de aceitação atendidos, testes pertinentes, documentada, sem erros impeditivos):

- **Testes Unitários (`tests/unit/`):** Regras puras de domínio (transições dos 5 estados de validação, cálculo de pontos, validação de metas, formatação de progresso, normalização de busca no dicionário).
- **Testes de Integração (`tests/integration/`):** Endpoints FastAPI + SQLAlchemy sobre banco de testes isolado compatível com PostgreSQL (preferencialmente PostgreSQL em container/instância dedicada de teste; caso temporariamente necessário usar SQLite em testes unitários/isolados por indisponibilidade de PostgreSQL local, registrar justificativa explícita e manter compatibilidade estrita com tipos/queries PostgreSQL).
- **Testes de Aceitação / BDD (`tests/bdd/`):** Mapeamento direto dos cenários `Dado / Quando / Então` da Sprint 2 (`US01–US11`) + verificações de segurança/isolamento entre usuários e bloqueio de conteúdo não validado.
- **Análise Estática:** `ruff check` e `ruff format --check` obrigatórios ao final de cada etapa.

---

## 5. Riscos Técnicos e Mitigações

| Risco | Probabilidade / Impacto | Mitigação |
| :--- | :--- | :--- |
| **Ausência de conteúdo Tupi validado por especialistas** | Alta / Crítico | Modelar dados demonstrativos explícitos (`is_demo_data=True`) apenas para validação técnica/testes; bloquear publicação automática; exigir curadoria humana para conteúdo autêntico. |
| **Python 3.14.7 vs. compatibilidade de wheels (`psycopg`/`pydantic`)** | Média / Alta | Testar instalação das dependências e compilação/wheels logo no início da Etapa 0 antes de travar versões no `pyproject.toml`. |
| **Docker ausente no PATH do ambiente atual** | Alta / Médio | Verificar instalação local de PostgreSQL ou Docker Desktop na Etapa 0; documentar ambos os caminhos de execução (Docker Compose e PostgreSQL nativo). |
| **Complexidade e limitações de armazenamento offline em navegadores (`US07`)** | Média / Médio | Manter pacotes offline enxutos (JSON + áudios otimizados), tratar erros de cota do navegador e explicitar na UI quais funcionalidades dependem de rede (`UE07`). |
| **Escopo em aberto entre v1 e v2 (ex.: educador, certificado, gateway)** | Média / Médio | Não implementar funcionalidades fora de `US01–US11` sem aprovação prévia; registrar recomendações em `DECISIONS.md`. |
