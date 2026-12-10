# Especificação de Rotas e API — Nhe’engaTupi

A aplicação expõe rotas web SSR (`HTML`/`HTMX`), endpoints JSON para estudo offline/infraestrutura e entrega de ativos PWA/áudio.

- **Documentação interativa OpenAPI (Swagger UI):** acessível em `/api/docs` exclusivamente quando `DEBUG=true` (`app_env != production`). Em produção (`DEBUG=false`), `/api/docs` fica desabilitado por segurança.
- **Proteção CSRF:** todos os endpoints `POST` exigem token CSRF assinado (campo `csrf_token` no formulário, header `X-CSRF-Token` no HTMX ou campo `csrf_token`/header nos endpoints JSON `/offline/*`) vinculado ao cookie `nheengatupi_csrf`.

---

## 1. Infraestrutura e Página Inicial (`main.py`)
| Método | Caminho | Acesso | Descrição |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Público | Verifica conectividade da aplicação e `SELECT 1` no PostgreSQL (`200` ou `503 degraded`) |
| `GET` | `/` | Público | Página inicial responsiva com navegação principal |
| `GET` | `/static/*` | Público | Arquivos estáticos CSS, HTMX e JavaScript |

## 2. Autenticação, Perfil e Privacidade (`modules/auth/router.py`)
| Método | Caminho | Acesso | Descrição |
| :--- | :--- | :--- | :--- |
| `GET` / `POST` | `/auth/register` | Público | Cadastro mínimo opcional (`UE15`), hash Argon2id e emissão de sessão |
| `GET` / `POST` | `/auth/login` | Público | Autenticação uniforme com cookie `HttpOnly` e proteção contra enumeração |
| `POST` | `/auth/logout` | Autenticado + CSRF | Revoga sessão no banco e remove cookie |
| `GET` | `/auth/forgot-password` | Público | Informa indisponibilidade de recuperação sem servidor SMTP (`D06`) |
| `GET` | `/account/profile` | Autenticado | Exibe dados da conta e lista de sessões ativas |
| `POST` | `/account/password` | Autenticado + CSRF | Altera senha validando senha atual e revoga demais sessões |
| `POST` | `/account/sessions/revoke-all` | Autenticado + CSRF | Encerra todas as demais sessões do usuário |
| `POST` | `/account/sessions/{session_id}/revoke` | Autenticado + CSRF | Revoga uma sessão específica pertencente ao usuário |
| `GET` / `POST` | `/account/privacy` | Autenticado (+ CSRF no POST) | Atualiza nome de exibição, compartilhamento (`False` por padrão) e notificações |
| `POST` | `/account/delete` | Autenticado + CSRF | Exclui/anonimiza conta (`deleted_at`) mediante confirmação de senha (`UE01`) |

## 3. Curadoria e Canal de Correção (`modules/curation/router.py`, prefixo `/curation`)
| Método | Caminho | Acesso | Descrição |
| :--- | :--- | :--- | :--- |
| `GET` / `POST` | `/curation/report` | Público (+ CSRF no POST) | Envio de sinalização de erro linguístico ou cultural (`UE13`), com suporte HTMX |
| `GET` | `/curation/reports` | `curator` ou `admin` | Fila de triagem das denúncias recebidas |
| `POST` | `/curation/reports/{report_id}/status` | `curator` ou `admin` + CSRF | Atualiza status e nota de resolução da sinalização |

## 4. Lições e Áudios (`modules/learning/router.py`, `modules/audio/router.py`)
| Método | Caminho | Acesso | Descrição |
| :--- | :--- | :--- | :--- |
| `GET` | `/lessons` | Público | Catálogo de módulos e lições publicadas (indica Premium bloqueado quando aplicável) |
| `GET` | `/lessons/{slug}` | Público (gratuitas) / Premium | Leitura progressiva (`?step=N`), retomada automática e áudio vinculado |
| `POST` | `/lessons/{slug}/complete` | Autenticado + CSRF | Conclui lição, registra histórico único e concede `+10` pontos (`US08`) |
| `GET` / `POST` | `/lessons/manage/new` | `curator` ou `admin` | Cadastra nova lição sempre em estado inicial `Rascunho` |
| `GET` | `/audio/{audio_id}/stream` | Público / Premium | Faz streaming do áudio validado; retorna `403` para áudios exclusivos de lições Premium sem assinatura |

## 5. Quizzes (`modules/quizzes/router.py`)
| Método | Caminho | Acesso | Descrição |
| :--- | :--- | :--- | :--- |
| `GET` | `/quizzes` | Público | Lista lições com questões validadas |
| `GET` | `/lessons/{slug}/quiz` | Público / Premium | Inicia ou retoma prática (`?q=`, `?state=`, `?new=1`) |
| `POST` | `/lessons/{slug}/quiz/answer` | Público / Premium + CSRF | Corrige alternativa no backend e retorna explicação educativa (`UE04`, `UE20`) |
| `POST` | `/lessons/{slug}/quiz/complete` | Público / Premium + CSRF | Finaliza tentativa (imutável após concluída) e concede pontos (`+5` / `+5` bônus) |
| `GET` / `POST` | `/lessons/{slug}/quiz/manage/new` | `curator` ou `admin` | Cadastra nova questão em estado `Rascunho` (inclusive para lições Premium/rascunho) |

## 6. História e Cultura Indígena (`modules/culture/router.py`, prefixo `/culture`)
| Método | Caminho | Acesso | Descrição |
| :--- | :--- | :--- | :--- |
| `GET` | `/culture` | Público | Lista artigos histórico-culturais validados |
| `GET` | `/culture/{slug}` | Público | Exibe conteúdo cultural, fontes, referências, região/povo e incertezas |
| `GET` / `POST` | `/culture/manage/new` | `curator` ou `admin` | Cadastra artigo cultural em estado `Rascunho` |

## 7. Progresso Privado e Revisão (`modules/progress/router.py`)
| Método | Caminho | Acesso | Descrição |
| :--- | :--- | :--- | :--- |
| `GET` | `/progress` | Autenticado | Painel individual de lições, quizzes, atividades e nota *Progresso ≠ Fluência* (`UE14`) |
| `GET` | `/review` | Autenticado | Revisão privada de lições e palavras estudadas (`US06`, `UE10`) |
| `POST` | `/review/lessons/{slug}/mark` | Autenticado + CSRF | Registra revisão da lição (+3 pontos na 1ª revisão) |
| `POST` | `/review/words/{word_id}/mark` | Autenticado + CSRF | Registra revisão da palavra (+3 pontos na 1ª revisão) |

## 8. Dicionário Tupi–Português e Frases Cotidianas (`modules/dictionary/router.py`)
| Método | Caminho | Acesso | Descrição |
| :--- | :--- | :--- | :--- |
| `GET` | `/dictionary` | Público | Busca tolerante a acentos (`?q=`, `?page=`), paginação e parcial HTMX |
| `GET` | `/dictionary/{entry_id}` | Público | Detalhes do verbete validado com contexto, variante, fonte e áudio |
| `GET` | `/phrases` | Público | Lista frases cotidianas validadas com filtro por categoria (`?category=`, `?page=`) |
| `GET` | `/dictionary/manage` | `curator` ou `admin` | Fila editorial completa de verbetes e frases (5 estados) |
| `GET` / `POST` | `/dictionary/manage/words/new` | `curator` ou `admin` | Cadastra verbete em `Rascunho` |
| `POST` | `/dictionary/manage/words/{entry_id}/status` | `curator` ou `admin` + CSRF | Executa transição editorial auditada em `curation_audit_logs` |
| `GET` / `POST` | `/phrases/manage/new` | `curator` ou `admin` | Cadastra frase cotidiana em `Rascunho` |
| `POST` | `/phrases/manage/{phrase_id}/status` | `curator` ou `admin` + CSRF | Executa transição editorial auditada de frase |

## 9. Gamificação, Premium e Estudo Offline PWA (`gamification`, `premium`, `offline`)
| Método | Caminho | Acesso | Descrição |
| :--- | :--- | :--- | :--- |
| `GET` / `POST` | `/goals` | Autenticado (+ CSRF no POST) | Pontuação transparente, extrato, progresso diário (pontos + lições) e metas ajustáveis |
| `GET` | `/premium` | Público | Comparativo Plano Gratuito vs. Premium demonstrativo (`UE05`, `UE16`) |
| `POST` | `/premium/subscribe` | Autenticado + CSRF | Ativa assinatura demonstrativa mediante `confirm_conditions=true` |
| `POST` | `/premium/cancel` | Autenticado + CSRF | Cancela assinatura demonstrativa mantendo plano gratuito |
| `GET` | `/manifest.webmanifest` | Público | Manifesto PWA (`application/manifest+json`) |
| `GET` | `/sw.js` | Público | Service Worker na raiz (`/`) sem cache de páginas autenticadas |
| `GET` | `/offline` | Autenticado | Central de download, leitor local (IndexedDB) e sincronização |
| `GET` | `/offline/lessons/{lesson_id}/package.json` | Autenticado (JSON) | Pacote estritamente `VALIDADO`, compatível offline e livre de PII (`UE19`) |
| `POST` | `/offline/logs` | Autenticado + CSRF (JSON) | Confirma gravação local bem-sucedida (`OfflineLogInput`) |
| `POST` | `/offline/logs/{lesson_id}/remove` | Autenticado + CSRF (JSON) | Registra remoção do pacote local |
| `POST` | `/offline/sync` | Autenticado + CSRF (JSON) | Sincroniza progresso offline com resolução explícita de conflitos (`OfflineSyncRequest` -> `OfflineSyncResponse`) |
