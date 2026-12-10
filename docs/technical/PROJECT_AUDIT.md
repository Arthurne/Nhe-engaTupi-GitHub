# Auditoria Completa do Projeto — Nhe’engaTupi

**Data da auditoria:** 2026-11-30  
**Natureza deste documento:** Diagnóstico técnico e documental completo do repositório **Nhe’engaTupi**.  
**Estado de referência do repositório:** Os 49 arquivos acadêmicos originais não possuíam código-fonte executável (`src/README.md` vazio de código). Após aprovação inicial do plano, as **Etapas 0, 1 e 2** (`core`, `auth`, `curation`, `learning` `US01` e `quizzes` `US02`) foram implementadas e verificadas; as **Etapas 3 a 6** (`US03–US11` e hardening final) permanecem planejadas e não implementadas.

---

## 1. Resumo Executivo

O repositório **Nhe’engaTupi** possui uma base documental acadêmica bem estruturada (49 arquivos originais), construída ao longo de quatro sprints conceituais, cobrindo visão do produto, pesquisa exploratória simulada, backlog funcional (v1 e v2), 25 requisitos éticos (`UE01–UE25`), cenários BDD propostos, matriz de rastreabilidade e um diagrama UML 2.5 de componentes.

Entretanto, **o produto ainda não possui código-fonte, banco de dados, conteúdos linguísticos validados, arquivos de áudio ou suíte de testes implementada**. Além disso, a auditoria identificou **divergências documentais e decisões de escopo em aberto** (ex.: plataforma mobile vs. web, ausência de cadastro/login no Backlog v2, lacunas nos fluxos de gamificação/Premium/offline/sinalização de erros, e inconsistências de datas/instituição/status entre arquivos exportados do Notion).

---

## 2. O Que Existe no Repositório (Inventário)

Todos os artefatos originais foram preservados integralmente sem alterações:

| Área | Arquivos existentes | Situação e observações |
| :--- | :--- | :--- |
| **Raiz** | `README.md` | Visão geral, estrutura do repositório, equipe, ressalva de escopo puramente documental. |
| **Código-fonte** | `src/README.md` | Apenas texto informando que o diretório está reservado para futura implementação. |
| **Mídia** | `imagens/NheengaTupi_Capa.jpg` | Capa/identidade visual do projeto. |
| **Diagramas** | `diagramas/README.md`, `diagramas/NheengaTupi_Componentes_Sprint4.puml`, `diagramas/Diagrama_Componentes_UML_Sprint4.png` | Diagrama UML 2.5 em 3 camadas (Monólito Modular + MVC na Apresentação), especificando 6 serviços de domínio e camada de persistência/adaptadores. |
| **Gestão e Visão** | `docs/README.md`, `docs/gestao/Central de Documentos — Índice e Governança do Projeto.md`, `docs/gestao/Definição da ideia.md`, `docs/gestao/Definição do Nome.md`, `docs/gestao/Documento de visão do produto.md`, `docs/gestao/Documento de Visão do Produto - tarefa.md` | Conceito central, princípios éticos (LGPD, acessibilidade, responsabilidade cultural), escolha do nome *Nhe’engaTupi*, notas de saneamento e governança. |
| **Pesquisa** | `docs/pesquisa/Entrevista + Personas.md` | Entrevista **simulada** (não empírica), roteiro de entrevista, persona fictícia (*Lucas Almeida*) e justificativa da transição v1 → v2. |
| **Requisitos** | `docs/requisitos/Histórias de usuário.md`, `docs/requisitos/User stories (Backlog).md`, `docs/requisitos/Criação de user stories (backlog).md`, `docs/requisitos/User Stories Éticas (UE01–UE25).md`, `docs/requisitos/Matriz de Rastreabilidade.md`, `docs/requisitos/historias/README.md`, `docs/requisitos/historias/US01..US11.md` | Backlog v1 (18 histórias) preservado como histórico; Backlog v2 (`US01–US11`) com especificação individual (Goals/Context/Story/Requirements/Acceptance Criteria); 25 User Stories Éticas (`UE01–UE25`); matriz inicial US×UE×BDD×Protótipos. |
| **Sprints e Atas** | `docs/sprints/Sprints docs.md`, `Planejamento da sprint 1.md`, `Sprint 1.md`, `Sprint 1 Review.md`, `Sprint 1 retrospective.md`, `Sprint 2.md`, `Sprint 3.md`, `Sprint 4.md`, `atas/Ata sprint review.md`, `atas/Ata Sprint retrospective.md` | Planejamentos, wireframes textuais conceituais de 7 telas (`Tela 1` a `Tela 7` na Sprint 2), cenários BDD propostos (`Dado/Quando/Então`), tabela comparativa v1×v2, análise INVEST e agrupamento de domínios (Sprint 4). |
| **Modelos e Índices** | `docs/modelos/Sprint review template.md`, `Sprint retrospective template.md`, `docs/indices/Conteudo.csv`, `milestones.csv`, `Tasks.csv`, `User stories.csv` | Templates de atas e exportações CSV auxiliares do Notion. |

---

## 3. O Que Está Ausente

### 3.1. Código-fonte, Infraestrutura e Testes
- **Aplicação Web (`src/` / `app/`):** Nenhum código Python, FastAPI, SQLAlchemy, Jinja2, HTMX, HTML5, CSS3 ou JS existente.
- **Banco de Dados e Migrações:** Nenhuma modelagem física PostgreSQL nem configuração Alembic.
- **Autenticação e Segurança:** Nenhum mecanismo de sessão, hash de senha, proteção CSRF, controle de acesso ou validação de entrada implementado.
- **Configuração e Empacotamento:** Ausência de `pyproject.toml`/`requirements.txt`, `Dockerfile`, `docker-compose.yml`, `.env.example`, configuração do `ruff` e `pytest`.
- **Testes Automatizados:** Zero testes unitários, de integração ou E2E executáveis (os cenários BDD da Sprint 2 são especificações textuais propostas).
- **Controle de Versão:** Diretório local sem `.git` inicializado (originado de pacote compactado).

### 3.2. Conteúdo Linguístico e Cultural Validado
- **Acervo em Tupi:** Não existe base de lições, perguntas de quiz, entradas de dicionário Tupi–Português, frases cotidianas, textos históricos/culturais nem metadados bibliográficos no repositório (`Conteudo.csv` é apenas um índice de páginas do Notion).
- **Áudios:** Não existem arquivos de áudio (`.mp3`, `.ogg`, `.wav`) nem registros de locução/validação fonética para a `US04`.
- **Fluxo de Curadoria Editorial:** Embora os requisitos éticos exijam fontes e validação prévia, não há implementação nem especificação de interface/fluxo para gerenciar os 5 estados editoriais (`Rascunho`, `Pendente de validação`, `Validado`, `Rejeitado`, `Arquivado`).

### 3.3. Especificações Funcionais e Regras de Negócio Detalhadas
- **Protótipos visuais ausentes para 3 histórias:** A `Matriz de Rastreabilidade.md` aponta explicitamente que `US07` (Offline), `US08` (Pontos e metas) e `US10` (Premium) **não possuem protótipos** documentados na Sprint 2.
- **Canal de sinalização de erros (`UE13`):** Exigido pela história ética `UE13`, mas não contemplado em nenhuma das histórias funcionais `US01–US11`.
- **Exclusão de dados pessoais (`UE01` / LGPD) e gestão de consentimento (`UE24`):** Exigidos eticamente, sem fluxo funcional especificado no Backlog v2.
- **Parâmetros numéricos de negócio:**
  - `US08`: Pontuação por tipo de atividade e limites mínimo/máximo aceitáveis para metas diárias/semanais.
  - `US10`: Valores reais de planos, periodicidade, limites exatos do plano gratuito vs. Premium e decisão sobre gateway de pagamento.
  - `US02`: Regra exata de nova tentativa em quizzes, cálculo de nota/conclusão e critério de aprovação.

---

## 4. O Que Precisa Ser Corrigido ou Esclarecido (Inconsistências Encontradas)

Todas as inconsistências abaixo foram registradas em detalhes e com recomendações no documento [DECISIONS.md](DECISIONS.md):

1. **Conflito de Plataforma-Alvo (Mobile Android/iOS vs. Web Responsiva FastAPI + HTMX):**
   - `README.md`, `Histórias de usuário.md` (`v1 US17`) e `Sprint 4.md` descrevem um "aplicativo mobile" / "Interface Móvel".
   - A stack definida para desenvolvimento é Web SSR/Hypermedia (**FastAPI + Jinja2 + HTMX + HTML5/CSS3/JS + PostgreSQL**).
   - *Impacto:* Afeta principalmente a `US07` (estudo offline), que em Web requer PWA (Service Worker + Cache API + IndexedDB) em vez de armazenamento nativo mobile.

2. **Autenticação Ausente no Backlog v2 vs. Exigência de Conta, Sessão e Privacidade:**
   - `v1 US01` (Cadastro) e `v1 US02` (Acesso à conta) não foram migradas para o Backlog v2 (`US01–US11`).
   - Entretanto, `US05`, `US06`, `US07`, `US08`, `US10`, `UE01`, `UE10`, `UE15`, `UE24` e os requisitos de segurança exigem separação de dados por usuário, sessões seguras e hash de senhas, ao mesmo tempo em que `UE15` proíbe exigir dados pessoais desnecessários para acessar lições básicas.

3. **Itens do Backlog v1 sem Decisão Formal na v2:**
   - `v1 US04` (Gramática), `v1 US09` (Recompensas), `v1 US10` (Ranking — *em conflito com `UE04` e `UE08`*), `v1 US11` (Certificado digital), `v1 US12` (Comunidade online), `v1 US13` (Chatbot — *alto risco ético frente à proibição de IA gerar conteúdo linguístico não validado*), `v1 US14–US17` (RNF transversais) e `v1 US18` (Acompanhamento por educador).

4. **Contradições Documentais Internas (Metadados e Atas):**
   - **Instituição:** `README.md` cita **UFPB**; `atas/Ata sprint review.md` cita **CIn UFPE**.
   - **Datas:** `Conteudo.csv` e `Documento de visão do produto.md` trazem data de criação `17 de novembro de 2026`, posterior às Sprints (`10/12/2024` a `15/02/2025`) e apresentação (`01/04/2025`).
   - **Status divergentes:** `Sprint 3.md` indica `Not started / Não iniciada`, enquanto `milestones.csv` indica `In progress`; `User Stories Éticas (UE01–UE25).md` registra simultaneamente nota de aprovação e checklist pedindo confirmação formal.
   - **Sprint 4 UML vs. Arquitetura Alvo:** O diagrama `NheengaTupi_Componentes_Sprint4.puml` acopla `Serviço de Aprendizagem` com Quizzes (`US02`), `Serviço de Conteúdo` com Áudio/Dicionário/Cultura/Frases e faz `Serviço Offline` depender diretamente de `CONTEUDO` e `LOCAL` sem abstração uniforme.

5. **Critérios Subjetivos e Não Testáveis:**
   - Termos como *"preço acessível"* (`US10`), *"texto legível"* (`UE02`), *"metas realistas"* (`UE08`) e *"até 10.000 usuários simultâneos e < 2s"* (`v1 US16`) carecem de métricas objetivas e cenários de medição.

---

## 5. Estado do Ambiente Local Observado

Verificação não destrutiva executada na máquina de trabalho durante a auditoria:
- **Python:** `3.14.7` instalado no sistema (compatível com o requisito `>= 3.12`, porém exige atenção na compatibilidade de `wheels` binárias de dependências como `psycopg`, `pydantic-core` e `argon2-cffi` — validar na Fase 0).
- **Git:** Repositório local ainda não inicializado com `.git`.
- **Docker:** Comando `docker` não encontrado no `PATH` da sessão atual (risco operacional para execução local do `docker-compose.yml` com PostgreSQL caso o Docker Desktop não esteja instalado/configurado).

---

## 6. Dependências de Conteúdo Não Validado e Serviços Externos

### 6.1. Funcionalidades que Dependem de Conteúdo Linguístico/Cultural Ainda Não Validado
O repositório acadêmico original não contém banco de dados lexical, textos culturais validados nem áudios reais. As funcionalidades abaixo dependem obrigatoriamente de curadoria humana (5 estados + fonte + contexto + variante) antes de exibir conteúdo autêntico:

| História | Conteúdo Necessário | Impacto da Ausência | Mitigação Técnica |
| :--- | :--- | :--- | :--- |
| **US01** | Lições básicas, vocabulário e explicações introdutórias | Sem acervo validado, tela exibe estado vazio informativo | Filtro estrito `VALIDADO` + dados demonstrativos apenas se `is_demo_data=True` e flag explícita |
| **US02** | Questões, alternativas e explicações educativas (`UE20`) | Quiz exibe estado vazio claro sem inventar perguntas | Bloqueio de questões em `Rascunho`/`Pendente` |
| **US03** | Artigos históricos e culturais com fontes e divergências (`UE03`, `UE12`, `UE21`, `UE25`) | Risco ético de generalização sem base bibliográfica | Exibição obrigatória de `source_reference` e `uncertainty_note` |
| **US04** | Gravações de pronúncia em Tupi e transcrições (`UE06`, `UE17`) | Sem áudios reais, reprodução não pode ser simulada | Indicação explícita de indisponibilidade mantendo grafia visível |
| **US07** | Pacotes offline de lições e áudios compatíveis (`UE07`, `UE19`) | Só pode empacotar lições/áudios já validados | Filtro de validação no gerador do manifesto JSON |
| **US09** | Verbetes do dicionário Tupi–Português, variantes e fontes (`UE09`, `UE21`) | Risco de atribuir significado único universal sem respaldo | Metadados de variante, contexto e incerteza obrigatórios |
| **US11** | Frases cotidianas por categoria com contexto de uso (`UE11`, `UE25`) | Expressões não validadas não podem aparecer como autênticas | Bloqueio automático até revisão humana (`VALIDADO`) |

### 6.2. Funcionalidades que Dependem de Serviços ou Recursos Externos

| Funcionalidade / Área | Dependência Externa | Situação Atual e Decisão |
| :--- | :--- | :--- |
| **Persistência principal** | Servidor PostgreSQL 16 (`DATABASE_URL`) | Previsto em `docker-compose.yml`; ausente localmente na máquina atual (testes isolados usam fallback documentado). |
| **US10 — Premium** | Gateway de pagamento (Stripe, Mercado Pago, Pix etc.) | **Pendente de decisão da equipe** (`Sprint 4.md` e `US10.md`). Abstrair por interface para operar sem cobrança real até definição. |
| **US04 / US07 — Áudio e Offline** | Armazenamento de mídia (storage local/S3) + APIs do navegador (Service Worker, Cache API, IndexedDB) | Planejado com storage local servido pelo app e PWA no cliente, sem dependência de CDN externo. |
| **Notificações / Recuperação de senha (`UE18`)** | Serviço SMTP / envio de e-mail (se habilitado no futuro) | Fora do escopo mínimo atual; preferência de notificação (`notifications_enabled`) já modelada com padrão `False`. |

---

## 7. Conclusão da Auditoria

O projeto está **maduro no plano conceitual e ético** e **zerado no plano de engenharia executável**. A implementação deve respeitar rigorosamente a preservação dos documentos acadêmicos originais, isolar o novo código e a documentação técnica em suas respectivas pastas, modelar desde o primeiro dia a governança editorial de conteúdo em 5 estados e não expor nenhum conteúdo demonstrativo como se fosse conhecimento indígena validado.
