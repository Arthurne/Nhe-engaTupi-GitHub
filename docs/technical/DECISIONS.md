# Registro de Decisões Técnicas e Inconsistências — Nhe’engaTupi

Este documento registra todas as inconsistências, lacunas e conflitos identificados durante a auditoria dos documentos acadêmicos originais, diferenciando explicitamente:
- **Decisões existentes nos documentos originais:** escolhas registradas pelo grupo no Backlog v2, Visão do Produto, `UE01–UE25` e Sprint 4;
- **Recomendações técnicas:** direcionamentos arquiteturais adotados/propostos para viabilizar a aplicação Web de forma segura e ética; e
- **Pendências de validação:** definições de negócio, escopo ou validação acadêmica que dependem da equipe ou de curadoria humana (nunca inventadas).

> Nenhuma decisão acadêmica da equipe foi inventada ou apagada nos documentos originais.

---

## 1. Conflitos entre Documentação Original e Stack de Implementação

### D01 — Plataforma-Alvo: Aplicativo Mobile (Android/iOS) vs. Aplicação Web Responsiva (FastAPI + HTMX)
- **Origem do conflito:** `README.md`, `Histórias de usuário.md` (`v1 US17`) e `Sprint 4.md` especificam aplicativo móvel (*Android e iOS* / *Interface Móvel*). A stack técnica definida para o desenvolvimento é Web SSR (**FastAPI, Jinja2, HTMX, HTML5, CSS3, JS, PostgreSQL**).
- **Recomendação / Diretriz Técnica:** Implementar como **Aplicação Web Responsiva (*mobile-first*) com capacidades PWA** (Service Worker + Manifesto Web + IndexedDB para `US07`), atendendo dispositivos Android, iOS e Desktop via navegador sem violar a stack definida.
- **Status:** *Adotado tecnicamente para a implementação Web; confirmar com a equipe acadêmica se a entrega final aceita PWA como atendimento ao requisito mobile.*

### D02 — Autenticação e Cadastro (`v1 US01–US02`) Ausentes no Backlog v2
- **Origem do conflito:** O Backlog v1 possuía `US01` (Cadastro) e `US02` (Acesso à conta). O Backlog v2 (`US01–US11`) não incluiu autenticação, e a `Sprint 2.md` deixou em aberto se o acesso seria anônimo ou autenticado. Entretanto, `US05`, `US06`, `US07`, `US08`, `US10`, `UE01`, `UE10`, `UE24` e os requisitos de segurança exigem separação de dados por usuário, sessões seguras e senhas com hash. Ao mesmo tempo, `UE15` proíbe exigir dados pessoais desnecessários para acessar lições básicas.
- **Recomendação Técnica:** Implementar **modelo híbrido ético**:
  - Acesso livre (sem cadastro) para consultar lições básicas gratuitas (`US01`), história/cultura (`US03`), dicionário (`US09`) e frases (`US11`) — cumprindo `UE15`;
  - Cadastro mínimo e login com sessão segura + hash Argon2id + exclusão de conta (`UE01`) para salvar progresso (`US05`), revisão (`US06`), metas/pontos (`US08`), pacotes offline vinculados à conta (`US07`) e assinatura Premium (`US10`).
- **Classificação:** *Recomendação técnica implementada na Etapa 0 e consolidada com `/account/profile`, alteração de senha e gestão de sessões; recuperação automática por e-mail permanece desabilitada por ausência de infraestrutura SMTP (`/auth/forgot-password` informa transparentemente). Confirmação formal de escopo pela equipe segue pendente.*

### D03 — Refinamento da Estrutura de Serviços da Sprint 4
- **Origem do conflito:** O `NheengaTupi_Componentes_Sprint4.puml` agrupa `US01+US02` em `Serviço de Aprendizagem` e `US03+US04+US09+US11` em `Serviço de Conteúdo Linguístico e Cultural`, além de ligar `Serviço Offline` diretamente a `Serviço de Conteúdo` e `Armazenamento Local Offline`, e omitir um módulo de curadoria editorial e autenticação.
- **Recomendação Técnica:** Manter o estilo de **Monólito Modular em Camadas** da Sprint 4, mas separar os pacotes em módulos mais coesos: `learning`, `quizzes`, `culture`, `audio`, `dictionary` (cobrindo dicionário e frases cotidianas), `progress` (progresso e revisão), `gamification`, `offline`, `premium`, além dos módulos transversais `auth` e `curation` (5 estados de validação + `UE13`).
- **Classificação:** *Recomendação técnica adotada na estrutura modular (`src/nheengatupi/modules/`); validação acadêmica com a equipe pendente.*

---

## 2. Lacunas e Conflitos nos Requisitos Funcionais e Éticos

### D04 — Ausência de Acervo Linguístico/Cultural Real e Proibição de Invenção por IA
- **Origem do conflito:** O repositório não possui palavras, lições, frases, textos históricos nem áudios em Tupi. Os requisitos éticos (`UE03`, `UE06`, `UE09`, `UE11`, `UE21`, `UE25`) e a Seção 7 do projeto proíbem inventar conteúdo ou usar IA generativa para criar Tupi sem validação humana.
- **Recomendação Técnica:**
  1. Construir o sistema com **máquina de 5 estados** (`Rascunho`, `Pendente de validação`, `Validado`, `Rejeitado`, `Arquivado`) e campos obrigatórios de fonte, contexto, variante e validador;
  2. Em desenvolvimento e testes, utilizar exclusivamente **dados demonstrativos explicitamente identificados** (`is_demo_data = True` e banner claro na interface) — jamais apresentá-los como Tupi autêntico;
  3. Disponibilizar módulo/CLI/interface de curadoria para que a equipe ou especialistas importem e validem conteúdos reais com fontes acadêmicas confiáveis.
- **Status:** *Obrigatório por requisito ético; equipe deve fornecer fontes validadas antes de qualquer publicação real.*

### D05 — Canal de Sinalização de Erros (`UE13`) sem História Funcional Correspondente
- **Origem do conflito:** A `UE13` exige um canal claro para usuários reportarem erros ou conteúdos inadequados e para a equipe registrar ocorrências, mas nenhuma das histórias `US01–US11` descreve essa funcionalidade.
- **Recomendação Técnica:** Incluir botão/formulário discreto *"Sinalizar erro ou contextualização"* nas telas de lição (`US01`), cultura (`US03`), áudio (`US04`), dicionário (`US09`) e frases (`US11`), persistido em `content_reports` e visível no módulo `curation`.
- **Classificação:** *Recomendação técnica implementada na Etapa 1 (`modules/curation`); aprovação formal do fluxo pela equipe pendente.*

### D06 — Protótipos Ausentes para `US07`, `US08` e `US10`
- **Origem do conflito:** A `Matriz de Rastreabilidade.md` aponta que `US07` (Offline), `US08` (Pontos/Metas) e `US10` (Premium) não possuem wireframes na `Sprint 2.md` (`Tela 1` a `Tela 7` cobrem apenas `US01, US02, US03, US04, US06, US09, US11, US05`).
- **Recomendação Técnica:** Projetar as interfaces de `US07`, `US08` e `US10` seguindo exatamente os princípios visuais e éticos (`UE05, UE07, UE08, UE16, UE18, UE19, UE23`) e documentá-las antes da implementação das Etapas 4 e 5.
- **Status:** *Pendente de aprovação.*

### D07 — Regras Numéricas de Gamificação (`US08`) e Conflito com Ranking (`v1 US10`)
- **Origem do conflito:** `US08` não define quantos pontos cada atividade concede nem quais são os limites válidos de meta diária (para validar o cenário alternativo *"meta inválida"*). Além disso, `v1 US10` (Ranking competitivo) conflita diretamente com `UE04` (*"não compara negativamente pessoas"*) e `UE08` (*"estudar sem competir com outras pessoas"*).
- **Recomendação Técnica:**
  1. Manter `v1 US10` (Ranking) **fora do escopo** por conflito ético com `UE04`/`UE08`;
  2. Definir tabela explícita e transparente de pontos na UI (`UE23` — ex.: +10 pts por lição concluída, +5 pts por quiz concluído sem penalidade por erro) e faixa de meta diária (ex.: 1 a 10 lições/dia ou 5 a 120 min/dia), configurável pela equipe.
- **Status:** *Pendente de confirmação da equipe.*

### D08 — Regras Comerciais e Gateway de Pagamento do Plano Premium (`US10`)
- **Origem do conflito:** `US10` usa termo subjetivo *"preço acessível"*, e tanto `US10 - Acessar conteúdos Premium.md` quanto `Sprint 4.md` registram que regras comerciais e integração com gateway de pagamento estão em aberto.
- **Decisão Executada (Etapa 7):** Implementado o catálogo transparente de planos (`subscription_plans` com `is_demo_pricing=True` no Premium demonstrativo e `Plano Gratuito` permanente), confirmação explícita obrigatória (`confirm_conditions=True`) antes da ativação em `POST /premium/subscribe`, cancelamento imediato em `POST /premium/cancel`, e bloqueio de `Lesson.is_premium == True` para visitantes ou contas sem assinatura ativa (`LearningService` + `OfflineService`). Nenhum gateway real foi conectado e nenhum preço comercial foi inventado.
- **Status:** *Implementado em modo demonstrativo transparente; integração financeira real e precificação oficial permanecem pendentes de definição da equipe.*

### D09 — Demais Itens do Backlog v1 Não Migrados para a v2
- **Origem do conflito:** `v1 US04` (Gramática), `v1 US09` (Recompensas/Medalhas), `v1 US11` (Certificado digital), `v1 US12` (Comunidade online), `v1 US13` (Chatbot de suporte) e `v1 US18` (Acompanhamento por educador) estão em aberto na `Sprint 2.md`.
- **Recomendação Técnica:**
  - **Manter fora do MVP inicial:** Comunidade (`v1 US12` — exige moderação e riscos LGPD), Chatbot (`v1 US13` — risco ético grave de alucinação linguística por IA), Certificado (`v1 US11` — conflita parcialmente com `UE14` que evita falsa noção de fluência), Acompanhamento por educador (`v1 US18` — exige RBAC institucional e consentimento `UE24`);
  - **Gramática (`v1 US04`):** Pode ser acomodada como categoria/tipo de lição dentro de `US01` sem criar novo módulo;
  - **Recompensas (`v1 US09`):** Cobertas inicialmente por marcos simples não punitivos em `US08`.
- **Status:** *Pendente de aprovação da equipe.*

### D10 — Meta de Desempenho Herdada (`v1 US16`: 10.000 usuários simultâneos e < 2s)
- **Origem do conflito:** `v1 US16` registra 10.000 usuários simultâneos e resposta `< 2s`, sem especificar perfil de hardware, operação medida ou cenário de carga.
- **Recomendação Técnica:** Adotar otimizações compatíveis desde o início (índices PostgreSQL, queries sem N+1, pooling de conexões, SSR leve com HTMX) e definir metas mensuráveis de latência local (ex.: p95 `< 300ms` para leitura de lições/dicionário em ambiente de referência), deixando testes de carga de 10k usuários para etapa de infraestrutura dedicada caso necessário.
- **Status:** *Pendente de definição de infraestrutura de produção.*

---

## 3. Inconsistências Documentais Internas (Preservadas nos Originais)

| ID | Inconsistência Observada | Onde Ocorre | Recomendação |
| :--- | :--- | :--- | :--- |
| **D11** | **Instituição divergente:** `README.md` indica **UFPB**, enquanto `atas/Ata sprint review.md` registra local **CIn UFPE**. | `README.md` vs. `docs/sprints/atas/Ata sprint review.md` | Manter originais intactos e solicitar confirmação da equipe para correção documental futura. |
| **D12** | **Cronologia inconsistente de datas:** `Conteudo.csv` e `Documento de visão do produto.md` exibem criação em `17 de novembro de 2026`, enquanto as Sprints vão de `10/12/2024` a `15/02/2025` e a apresentação `01/04/2025`. | `docs/indices/Conteudo.csv`, `docs/gestao/Documento de visão do produto.md` vs. `docs/sprints/*` | Provável data de exportação/recriação no Notion; registrar como metadado histórico sem alterar originais. |
| **D13** | **Status conflitante das Sprints e UE:** `Sprint 3.md` diz `Not started`, `milestones.csv` diz `In progress`; `User Stories Éticas` cita aprovação em uma nota e pendência de confirmação no checklist; atas têm marcação "pendente de confirmação independente". | `docs/sprints/Sprint 3.md`, `milestones.csv`, `User Stories Éticas (UE01–UE25).md`, `atas/*` | Tratar todas as aprovações formais das sprints acadêmicas como pendentes até validação explícita; não usar atas como prova de execução. |
| **D14** | **Referência a arquivo fora do projeto:** `Central de Documentos` menciona `"Ideia de tela — cálculo de emissão de carbono"` como resquício de outro projeto no Notion. | `docs/gestao/Central de Documentos...md` (linha 41) | Ignorar completamente esse tema no código do Nhe’engaTupi. |
| **D15** | **Ambiente de banco em testes (`SQLite` vs. `PostgreSQL`):** A diretriz proíbe SQLite em produção e exige compatibilidade PostgreSQL mesmo se usado em testes isolados. | Seção 4 das diretrizes + ambiente local sem `docker` no PATH | Configurar suíte de integração para rodar contra **PostgreSQL** via `TEST_DATABASE_URL` (e Docker Compose para facilitar setup); evitar dependências de dialeto exclusivo de SQLite. |
