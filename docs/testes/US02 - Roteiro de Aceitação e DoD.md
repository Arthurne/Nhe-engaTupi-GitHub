# US02 — Responder quizzes: Roteiro de Aceitação e DoD

**User Story:** Como estudante, quero responder quizzes relacionados às lições, para verificar minha compreensão e receber retorno sobre minhas respostas.

**Prioridade:** Essencial · **Story Points:** 8 · **Sprint:** 5

## Critérios de aceitação (Given-When-Then)

- **CA01 — Resposta correta:** dado um quiz iniciado, quando a pessoa selecionar a alternativa correta e confirmar, então o sistema informa que está correta e apresenta o feedback previsto.
- **CA02 — Resposta incorreta:** dado um quiz iniciado, quando a pessoa selecionar uma alternativa incorreta e confirmar, então o sistema informa de forma respeitosa e apresenta explicação e possibilidade de nova tentativa.

## Preparação

```bash
cd src
python executar.py        # instala tudo na 1ª vez e abre http://localhost:8501
```

## Roteiro de aceitação (linguagem não técnica)

| Teste | Passos | Resultado esperado |
| --- | --- | --- |
| 1 — Resposta correta (CA01) | Abrir “Lugares e natureza” → ir até a última etapa → **Fazer o quiz** → na pergunta 1 escolher **Casa** → **Confirmar resposta** | Aparece “✔ Resposta correta”, a explicação e o botão **Próxima pergunta** |
| 2 — Resposta incorreta (CA02) | Na pergunta 2 escolher **pirá** → **Confirmar resposta** | Mensagem acolhedora, explicação da resposta e botões **Tentar novamente** e **Próxima pergunta**, sem texto humilhante (UE04, UE20) |
| 3 — Nova tentativa | Clicar em **Tentar novamente** e escolher **y** | Aparece “✔ Resposta correta” |
| 4 — Sem seleção | Clicar em **Confirmar resposta** sem escolher nada | Aparece “Selecione uma alternativa para confirmar.” |
| 5 — Resultado final | Responder as três perguntas e clicar em **Ver resultado** | Aparece “X de 3” com mensagem de incentivo e o botão **Refazer o quiz** |

## Evidências de verificação

- Testes automatizados: `TestUS02Quiz` (10), `TestQuizController` (13) e 8 testes de tela em `test_ui_streamlit.py`, incluindo o fluxo completo até o resultado.
- Resultado da suíte completa em 30/11/2026: **60 aprovados**.

## Checklist de Aceite (Definition of Done)

| Critério de qualidade | Status | Evidência |
| --- | --- | --- |
| Verificação (código) | ✅ Concluída | Suíte de testes unitários e de integração passando (pytest) |
| Validação (negócio) | ⏳ Pendente | Executar os testes 1 a 5 com o cliente/PO na Sprint Review e registrar o resultado aqui |
| Status da US02 | Aguardando aceite | Marcar como **Concluída** somente após a validação do cliente |

- [x] Todos os testes unitários automatizados passam.
- [ ] O cliente validou o comportamento da funcionalidade em tela.
- [ ] A User Story foi marcada como “Concluída” no backlog da sprint.
