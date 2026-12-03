# Backlog do Produto — v3 (Priorização e Story Points)

Nova versão do backlog, em formato de tabela, com **prioridade segundo o cliente** e **story points** para apoiar o planejamento da Sprint 5 (atividade da aula de Planning Poker).

> **Status:** proposta para validação. A prioridade foi derivada da prioridade do Backlog v2 (Alta/Média) e os story points são os valores propostos para a rodada de Planning Poker. Ambos devem ser confirmados pela equipe e pelo cliente/PO; até lá não constam como aprovados.

## Backlog priorizado

| ID da User Story | Título | Prioridade de acordo com o cliente | Story Point definido com o Planning Poker (esforço e complexidade de implementação) |
| --- | --- | --- | --- |
| US01 | Acessar lições básicas | Essencial | 5 |
| US02 | Responder quizzes | Essencial | 8 |
| US09 | Consultar dicionário Tupi-Português | Essencial | 5 |
| US03 | Conhecer história e cultura indígena | Importante | 5 |
| US04 | Ouvir áudios das palavras em Tupi | Importante | 8 |
| US05 | Acompanhar progresso | Importante | 5 |
| US06 | Revisar palavras e lições anteriores | Importante | 3 |
| US11 | Visualizar frases cotidianas | Importante | 3 |
| US08 | Receber pontos e cumprir metas | Desejável | 8 |
| US07 | Baixar lições para estudar sem internet | Desejável | 13 |
| US10 | Acessar conteúdos Premium | Desejável | 3 |

**Total do backlog v3:** 66 story points. Escala usada: Fibonacci (1, 2, 3, 5, 8, 13).

## Como a prioridade foi derivada

- **Essencial:** forma o ciclo central de aprendizagem — estudar uma lição (US01), praticar com quiz (US02) e consultar o dicionário (US09).
- **Importante:** enriquece o estudo, mas o ciclo central funciona sem ela (cultura, áudio, progresso, revisão e frases). US04 e US11 dependem de validação linguística prévia.
- **Desejável:** itens marcados como prioridade Média no Backlog v2 (offline, pontos/metas e Premium). US10 depende de regras comerciais ainda indefinidas.

## Justificativa resumida das estimativas

| ID | Pontos | Esforço e complexidade considerados |
| --- | --- | --- |
| US01 | 5 | Listar lições, exibir etapas com navegação, estado vazio e aviso de validação do conteúdo. |
| US02 | 8 | Banco de perguntas, correção, feedback respeitoso com explicação, nova tentativa, resultado final e estado da sessão. |
| US09 | 5 | Busca com acentuação e variantes, exibição de significado/contexto/fonte e caso sem resultado. |
| US03 | 5 | Curadoria de conteúdo, exibição de fonte e sinalização de incertezas. |
| US04 | 8 | Depende de arquivos de áudio, validação da pronúncia e alternativa textual. |
| US05 | 5 | Registro de conclusão, indicadores e explicação de que conclusão não é fluência. |
| US06 | 3 | Reabrir conteúdos já concluídos, reaproveitando US01 e US05. |
| US11 | 3 | Filtro por categoria e exibição de frases; esforço pequeno, mas depende de conteúdo validado. |
| US08 | 8 | Regras de pontuação, metas ajustáveis e validação de valores sem tom punitivo. |
| US07 | 13 | Pacote de lição, armazenamento local, falha de download, remoção e transparência do que funciona offline. |
| US10 | 3 | Tela informativa; integração de pagamento está fora de escopo. |

## Relação com o histórico

- O Backlog v2 (US01–US11) continua sendo a base funcional; esta página só acrescenta prioridade e esforço.
- O Backlog v1 (18 histórias) segue preservado como histórico, sem alterações.
- Itens da v1 fora da v2 (cadastro/login, ranking, certificado, comunidade, chatbot, acompanhamento por educador) continuam como **decisão pendente**, não como cancelados.

## Planejamento por sprint

| Sprint | Duração | Capacidade | Histórias selecionadas |
| --- | --- | --- | --- |
| Sprint 5 | 12 dias | 13 SP | US01 (5) + US02 (8) |
| Sprint 6 | 7 dias | 8 SP (premissa) | US09 (5) + US06 (3) |
| A planejar | — | — | US03, US04, US05, US11, US07, US08, US10 |

## Documentos relacionados

- [Histórias de usuário — Backlog v2 e histórico v1](Histórias%20de%20usuário.md)
- [Especificações individuais US01–US11](historias/README.md)
- [Sprint 5 — planejamento e implementação](../sprints/Sprint%205.md)
- [Sprint 6 — planejamento e implementação](../sprints/Sprint%206.md)
