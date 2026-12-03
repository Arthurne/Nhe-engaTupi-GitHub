# US06 — Revisar palavras e lições anteriores: Roteiro de Aceitação e DoD

**User Story:** Como estudante, quero reabrir palavras e lições que já estudei, para revisar conteúdos e retomar minha aprendizagem.

**Prioridade:** Importante · **Story Points:** 3 · **Sprint:** 6

## Critérios de aceitação (Given-When-Then)

- **CA01 — Lição concluída:** dada uma lição concluída anteriormente, quando a pessoa a selecionar na Tela 4 (Revisão), então o conteúdo é reaberto.
- **CA02 — Histórico vazio:** dado que a pessoa ainda não concluiu lições nem possui palavras registradas, quando acessar a área de revisão, então o sistema informa que não há conteúdos para revisar.

## Preparação

```bash
cd src
python executar.py        # instala tudo na 1ª vez e abre http://localhost:8501
```

Nesta versão, uma lição conta como **concluída quando a pessoa chega à sua última etapa**, e o histórico vale só durante a sessão (ao fechar o app, ele se perde).

## Roteiro de aceitação (linguagem não técnica)

| Teste | Passos | Resultado esperado |
| --- | --- | --- |
| 1 — Histórico vazio (CA02) | Abrir o app e clicar em **Revisão** sem ter estudado nada | Mensagem “Ainda não há conteúdos para revisar…” e botão **Ir para as lições** |
| 2 — Lição concluída (CA01) | Em **Lições**, abrir “Lugares e natureza” e avançar até a última etapa → clicar em **Revisão** | A lição aparece em “Lições concluídas” e as palavras (oca, taba, y, ybyrá, pirá) em “Palavras que você já estudou”. “Pessoas” não aparece |
| 3 — Reabrir | Clicar em **Reabrir lição** | A lição abre na etapa 1 de 4 |
| 4 — Só começar não conta | Abrir outra lição, ler só a primeira etapa e ir para **Revisão** | A lição não aparece na revisão |
| 5 — Privacidade (UE10, UE15) | Errar de propósito uma pergunta de quiz e abrir **Revisão** | A tela diz que a revisão é privada, não mostra erros de quiz e não pede dados pessoais |

## Evidências de verificação

- Testes automatizados: `test_progresso_revisao_service.py` (7), `TestProgressoSessao`, `TestConclusaoDeLicao` e `TestRevisaoController` (6) e 5 testes de tela em `test_ui_streamlit.py`.
- Resultado da suíte completa em 02/12/2026: **114 aprovados**.

## Checklist de Aceite (Definition of Done)

| Critério de qualidade | Status | Evidência |
| --- | --- | --- |
| Verificação (código) | ✅ Concluída | Suíte de testes unitários e de tela passando (pytest) |
| Validação (negócio) | ⏳ Pendente | Executar os testes 1 a 5 com o cliente/PO na Sprint Review e registrar o resultado aqui. Confirmar também a definição de “lição concluída” |
| Status da US06 | Aguardando aceite | Marcar como **Concluída** somente após a validação do cliente |

- [x] Todos os testes unitários automatizados passam.
- [ ] O cliente validou o comportamento da funcionalidade em tela.
- [ ] A User Story foi marcada como “Concluída” no backlog da sprint.
