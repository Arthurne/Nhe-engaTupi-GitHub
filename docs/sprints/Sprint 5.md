# Sprint 5

Duração: 12 dias (datas de início e fim a registrar pela equipe)
Etapa: Implementação — primeira versão parcial
Capacidade planejada: 13 story points
Status: Implementada e verificada por testes unitários; **aceite do cliente pendente**

Planejamento com Planning Poker, seleção das User Stories da sprint e implementação das funcionalidades prioritárias, seguindo TDD (Red–Green–Refactor) com apoio de IA.

---

## 1. Backlog de entrada

O backlog priorizado, com prioridade segundo o cliente e story points, está em [Backlog v3 — Priorização e Story Points](../requisitos/Backlog%20v3%20-%20Prioriza%C3%A7%C3%A3o%20e%20Story%20Points.md). Os valores são propostas a confirmar com a equipe e o cliente/PO.

## 2. Seleção das User Stories da Sprint 5

**Regra aplicada:** escolher por prioridade (Essencial → Importante → Desejável) e, dentro do mesmo nível, por dependência e valor, até completar os **13 story points** disponíveis nos 12 dias.

| Ordem | US | Prioridade | SP | Acumulado | Decisão |
| --- | --- | --- | --- | --- | --- |
| 1 | US01 — Acessar lições básicas | Essencial | 5 | 5 | Selecionada (base para as demais) |
| 2 | US02 — Responder quizzes | Essencial | 8 | 13 | Selecionada (depende de US01; completa a capacidade) |
| 3 | US09 — Dicionário Tupi-Português | Essencial | 5 | 18 | Não cabe na capacidade; primeira da próxima sprint |

**Sprint 5 = US01 (5) + US02 (8) = 13 story points.**

Alternativa descartada: US01 (5) + US09 (5) + US11 (3) também soma 13, mas deixaria a US02, que é Essencial, atrás de uma história Importante.

**Próxima sprint:** a seleção da Sprint 6 está registrada em [Sprint 6](Sprint%206.md).

## 3. Decisões técnicas desta sprint

A documentação anterior deixava linguagem e framework em aberto. A equipe decidiu usar **somente Python** como linguagem. Para a versão parcial, esta sprint adotou:

| Item | Escolha |
| --- | --- |
| Linguagem | Python 3.12, sem código próprio em HTML, CSS ou JavaScript |
| Interface | Streamlit (telas escritas em Python, abertas no navegador), como Interface Móvel da arquitetura |
| Persistência | Fonte de conteúdo em JSON, atrás de interfaces de repositório |
| Testes | pytest e unittest.mock |
| Estilo arquitetural | O da Sprint 4: três camadas, monólito modular, MVC na apresentação |

Aplicativo nativo Android/iOS não faz parte desta versão parcial.

## 4. Mapeamento com a arquitetura da Sprint 4

| Componente (Sprint 4) | Implementação |
| --- | --- |
| Controladores MVC (`LicaoController`, `QuizController`) | `src/nheengatupi/controllers/` (Python puro, sem dependência da interface) |
| Interface Móvel (View) | `src/nheengatupi/ui/telas.py` e `src/app.py` (Streamlit) |
| Serviço de Aprendizagem (`listarLicoes`, `obterLicao`, `responderQuiz`) | `src/nheengatupi/services/aprendizagem_service.py` |
| Repositórios | `src/nheengatupi/repositories/interfaces.py` |
| Adaptadores de Persistência / Fontes de Conteúdo | `src/nheengatupi/repositories/json_repository.py` e `data/conteudo.json` |

## 5. Ciclo TDD registrado

Os testes foram escritos antes do código em cada rodada. A tela foi refeita depois que a equipe decidiu usar só Python (troca de uma primeira versão em Flask para Streamlit), e o ciclo foi repetido para essa camada.

| Rodada | 🔴 RED (testes antes do código) | 🟢 GREEN (código mínimo) |
| --- | --- | --- |
| 1 — Serviço, repositórios e primeira versão da tela | 34 testes: 21 falhas e 13 erros | 34 aprovados |
| 2 — Controladores em Python puro | +24 testes: 24 falhas (os 20 anteriores seguiram passando) | 44 aprovados |
| 3 — Telas em Streamlit (`AppTest`) | +16 testes: 16 falhas | **60 aprovados** |

Resultado final em 30/11/2026, em ambiente Linux com Python 3.12 e pytest 9: **60 testes aprovados** e cobertura de 98% das linhas de `nheengatupi/` (serviço, repositórios e controladores em 100%). O servidor Streamlit também foi iniciado em modo headless e respondeu com saúde `ok` e página inicial 200, sem erros no log. A interface não foi aberta em navegador real nesta verificação.

Para repetir: `cd src && python executar.py testes`. O comando `python executar.py` abre a aplicação.

**Refatorações realizadas:**

1. Repositórios: leitura do JSON extraída para `_FonteConteudo` e conversões para `_para_licao`, `_para_pergunta` e `_para_quiz`, eliminando código duplicado entre os dois adaptadores.
2. Serviço: mensagens ao usuário centralizadas em constantes (feedback respeitoso, UE04/UE20) e busca da pergunta extraída para `_obter_pergunta`.
3. Controladores: estado do quiz isolado em `QuizSessao`, sem dependência da interface, o que permitiu trocar a tela sem alterar a lógica.
4. Tela do quiz: exibição do feedback e botões pós-resposta extraídos para `_exibir_feedback` e `_botoes_apos_resposta`.

## 6. Entregáveis por User Story

| Artefato | US01 | US02 |
| --- | --- | --- |
| Código dos testes de unidade | `src/tests/test_aprendizagem_service.py` (`TestUS01Licoes`), `test_controllers.py` (`TestLicaoController`), `test_json_repository.py`, `test_ui_streamlit.py` | `src/tests/test_aprendizagem_service.py` (`TestUS02Quiz`), `test_controllers.py` (`TestQuizController`), `test_ui_streamlit.py` |
| Código da aplicação | `src/nheengatupi/` | `src/nheengatupi/` |
| Roteiro do teste de aceitação e checklist de aceite (DoD) | [US01](../testes/US01%20-%20Roteiro%20de%20Aceita%C3%A7%C3%A3o%20e%20DoD.md) | [US02](../testes/US02%20-%20Roteiro%20de%20Aceita%C3%A7%C3%A3o%20e%20DoD.md) |

## 7. Limites e pendências

- **Conteúdo linguístico:** as lições e os quizzes são conteúdo-semente de demonstração. A validação por fonte linguística adequada continua pendente e a interface informa isso à pessoa usuária (UE06, UE21, UE25). Antes de qualquer publicação, a equipe deve conferir cada entrada.
- **Aceite do cliente:** a validação com cliente/PO ainda não ocorreu; os roteiros de aceitação estão prontos para a Sprint Review.
- **Fora desta sprint:** áudio (US04), progresso persistente (US05), cadastro e login, offline e Premium.
- **Planning Poker:** os story points são propostas; registrar aqui o resultado da rodada real quando ela ocorrer.
- **Apoio de IA:** o Claude (Anthropic) apoiou a organização do backlog e a geração de código e testes, sujeito à revisão humana da equipe.
