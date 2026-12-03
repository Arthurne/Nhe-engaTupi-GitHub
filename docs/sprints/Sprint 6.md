# Sprint 6

Duração: 7 dias (datas de início e fim a registrar pela equipe)
Etapa: Implementação — incremento da versão parcial
Capacidade planejada: 8 story points (premissa, ver seção 2)
Status: Implementada e verificada por testes automatizados; **aceite do cliente pendente** e **atas ainda a preencher**

Seleção das User Stories pelo Backlog v3, implementação seguindo o roteiro TDD (Red–Green–Refactor) com apoio de IA e incremento do sistema iniciado na [Sprint 5](Sprint%205.md).

---

## 1. Backlog de entrada

O backlog priorizado está em [Backlog v3 — Priorização e Story Points](../requisitos/Backlog%20v3%20-%20Prioriza%C3%A7%C3%A3o%20e%20Story%20Points.md). A Sprint 5 entregou US01 e US02 (verificadas por testes; aceite do cliente pendente). Restam no backlog: US09 (Essencial); US03, US04, US05, US06 e US11 (Importante); US07, US08 e US10 (Desejável).

## 2. Capacidade da sprint

A atividade define 7 dias, mas não informa a capacidade em story points. **Premissa adotada:** manter a velocidade da Sprint 5 (13 SP em 12 dias, cerca de 1,08 SP por dia), o que dá cerca de 7,6 SP em 7 dias, arredondado para **8 SP**. Se o professor ou a equipe definirem outra capacidade, a seleção muda:

| Capacidade | Seleção pela mesma regra |
| --- | --- |
| 5 SP | US09 |
| 8 SP (premissa) | US09 + US06 |
| 13 SP | US09 + US06 + 5 SP de história Importante (US05 ou US03) |

## 3. Seleção das User Stories da Sprint 6

**Regra aplicada:** escolher por prioridade (Essencial → Importante → Desejável) e, dentro do mesmo nível, por dependência e viabilidade, até completar a capacidade.

| Ordem | US | Prioridade | SP | Acumulado | Decisão |
| --- | --- | --- | --- | --- | --- |
| 1 | US09 — Consultar dicionário Tupi-Português | Essencial | 5 | 5 | Selecionada (única Essencial pendente) |
| 2 | US06 — Revisar palavras e lições anteriores | Importante | 3 | 8 | Selecionada (completa a capacidade e reaproveita as lições da US01) |
| — | US11 — Visualizar frases cotidianas | Importante | 3 | 11 | Não cabe e depende de frases validadas |
| — | US03, US05 | Importante | 5 | — | Não cabem |
| — | US04 | Importante | 8 | — | Não cabe |
| — | US08, US07, US10 | Desejável | 8, 13, 3 | — | Não cabem |

**Sprint 6 = US09 (5) + US06 (3) = 8 story points.**

Por que US06 e não US11, que tem os mesmos 3 SP: a US11 exige bloquear frases não validadas (UE11, UE25) e o projeto ainda não tem frases validadas por fonte adequada. Implementá-la agora levaria a exibir expressões não confirmadas ou a inventá-las, o que a própria história proíbe.

**Risco registrado:** o Backlog v3 estimou a US06 em 3 SP supondo reaproveitar o progresso da US05. Como a US05 não está nesta sprint, o registro mínimo de conclusão foi feito dentro da US06 (apenas em sessão). Vale reestimar a US06 na rodada real de Planning Poker.

## 4. Decisões de projeto desta sprint

Propostas a confirmar com o cliente/PO.

| Tema | Decisão |
| --- | --- |
| Lição concluída | Considera-se concluída quando a pessoa chega à última etapa. A definição oficial de progresso fica para a US05 |
| Histórico de revisão | Guardado só na sessão do navegador e perdido ao fechar o app. Persistência é escopo da US05 |
| Busca no dicionário | Direção Tupi → Português. Ignora acentos e maiúsculas, considera variantes e ordena por exata, prefixo e trecho. Busca reversa (Português → Tupi) fica fora |
| Palavras na revisão | Entradas do dicionário ligadas às lições concluídas |
| Conteúdo | 32 entradas, todas com validação pendente: 8 de demonstração (lições “Lugares e natureza” e “Pessoas”, com fonte sugerida) e 24 de animais, da lista de vocabulário fornecida pela equipe, que também gerou a lição “Animais” e seu quiz. A interface avisa isso na tela (UE09, UE21) |
| Busca com apóstrofo | A busca ignora apóstrofos, então “kai” encontra “ka’i” |
| Privacidade | Revisão privada, sem exibir erros de quiz (UE10), e sem login ou dados pessoais (UE15) |

## 5. Mapeamento com a arquitetura da Sprint 4

| Componente (Sprint 4) | Implementação |
| --- | --- |
| Serviço de Conteúdo Linguístico e Cultural | `src/nheengatupi/services/conteudo_service.py` (busca no dicionário) |
| Serviço de Progresso e Revisão | `src/nheengatupi/services/progresso_revisao_service.py` (progresso apenas em sessão, em `controllers/progresso_sessao.py`) |
| Controladores MVC | `controllers/dicionario_controller.py`, `controllers/revisao_controller.py` e conclusão de lição em `licao_controller.py` |
| Interface Móvel | `src/nheengatupi/ui/telas.py`: Tela 5 (Dicionário), Tela 4 (Revisão) e navegação principal |
| Adaptadores de Persistência / Fontes de Conteúdo | `JsonDicionarioRepository` e a chave `dicionario` em `data/conteudo.json` |

## 6. Ciclo TDD registrado

| Fase | Ação | Resultado da execução |
| --- | --- | --- |
| 🔴 RED | 43 testes novos escritos antes do código, com esqueletos que lançam `NotImplementedError` | 43 falhas (os 60 testes anteriores seguiram passando) |
| 🟢 GREEN | Código mínimo de repositório, serviços, controladores e telas | 102 aprovados e 1 falha, causada por expectativa errada no teste (a fonte aparece como “NAVARRO”, em maiúsculas); corrigido o teste, **103 aprovados** |
| 🔵 REFACTOR | Ver abaixo | 103 aprovados |
| 🔴🟢 Rodada extra — lista de animais da equipe | 11 testes novos (busca com apóstrofo, integridade do conteúdo e telas) escritos antes do ajuste da busca e do conteúdo | 9 falhas; depois **114 aprovados**. Um teste existente passou de 2 para 3 lições, porque o conteúdo cresceu |

Resultado final em 02/12/2026, em ambiente Linux com Python 3.12 e pytest 9: **114 testes aprovados** e cobertura de 98% das linhas de `nheengatupi/` (serviços, repositórios e controladores em 100%; telas em 96%). O servidor Streamlit também foi iniciado em modo headless e respondeu com saúde `ok` e página inicial 200, sem erros no log. A interface não foi aberta em navegador real nesta verificação.

Para repetir: `cd src && python executar.py testes`. O comando `python executar.py` abre a aplicação.

**Refatorações realizadas:**

1. Busca: a lógica de relevância foi extraída para `_pontuar`, com as constantes `EXATA`, `PREFIXO` e `TRECHO`, no lugar de laços aninhados.
2. Repositório: conversão do dicionário extraída para `_para_entrada`, no mesmo padrão das demais conversões.

## 7. Entregáveis por User Story

| Artefato | US09 | US06 |
| --- | --- | --- |
| Código dos testes de unidade | `test_conteudo_service.py` (17), `test_json_repository.py` (6, incluindo integridade do conteúdo), `test_controllers.py` (`TestDicionarioController`, 1) e `test_ui_streamlit.py` (10) | `test_progresso_revisao_service.py` (7), `test_controllers.py` (`TestProgressoSessao`, `TestConclusaoDeLicao` e `TestRevisaoController`, 6) e `test_ui_streamlit.py` (5) |
| Código da aplicação | `src/nheengatupi/` | `src/nheengatupi/` |
| Roteiro do teste de aceitação e checklist de aceite (DoD) | [US09](../testes/US09%20-%20Roteiro%20de%20Aceita%C3%A7%C3%A3o%20e%20DoD.md) | [US06](../testes/US06%20-%20Roteiro%20de%20Aceita%C3%A7%C3%A3o%20e%20DoD.md) |

Mais 1 teste de navegação principal e 1 teste da lição “Animais” em `test_ui_streamlit.py`, fora da contagem por história.

## 8. Atas

- [Ata da Sprint Review — Sprint 6](atas/Ata%20Sprint%206%20Review.md)
- [Ata da Sprint Retrospective — Sprint 6](atas/Ata%20Sprint%206%20Retrospective.md)

As duas atas estão **pré-preenchidas só com dados do registro do projeto**. Data, participantes, avaliação do cliente, reflexões e ações dependem das reuniões e devem ser preenchidos pela equipe.

## 9. Limites e pendências

- **Conteúdo linguístico:** as entradas do dicionário e as lições são de demonstração ou vêm da lista da equipe, sem fonte original registrada. A validação por fonte linguística adequada continua pendente. Alguns nomes designam animais trazidos pelos europeus (galinha, gato, cabra, porco, vaca e burro), então vale registrar a fonte de cada palavra.
- **Aceite do cliente:** a validação com cliente/PO ainda não ocorreu. Os roteiros de aceitação estão prontos para a Sprint Review.
- **Capacidade e story points:** a capacidade de 8 SP é premissa, e os pontos são propostas. Registrar aqui o resultado da rodada real de Planning Poker.
- **Persistência:** o histórico de revisão não é salvo entre sessões.
- **Fora desta sprint:** US11 (frases validadas), áudio (US04), progresso persistente (US05), offline, pontos e metas, e Premium.
- **Apoio de IA:** o Claude (Anthropic) apoiou o planejamento, o código e os testes, sujeito à revisão humana da equipe.
