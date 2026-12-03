# US01 — Acessar lições básicas: Roteiro de Aceitação e DoD

**User Story:** Como estudante, quero acessar lições básicas de Tupi organizadas para aprendizagem progressiva, para estudar vocabulário e conteúdos introdutórios.

**Prioridade:** Essencial · **Story Points:** 5 · **Sprint:** 5

## Critérios de aceitação (Given-When-Then)

- **CA01 — Lição publicada:** dado que existe ao menos uma lição publicada, quando a pessoa usuária selecionar a lição, então o conteúdo é exibido e é possível avançar entre as etapas.
- **CA02 — Nenhuma lição:** dado que nenhuma lição está disponível, quando a pessoa usuária abrir a área de aprendizagem, então o sistema informa que não há lições, sem tela vazia nem erro técnico.

## Preparação

```bash
cd src
python executar.py        # instala tudo na 1ª vez e abre http://localhost:8501
```

## Roteiro de aceitação (linguagem não técnica)

| Teste | Passos | Resultado esperado |
| --- | --- | --- |
| 1 — Lição publicada (CA01) | Abrir a página inicial → clicar em **Abrir lição** em “Lugares e natureza” → clicar em **Próxima →** até a última etapa | Cada etapa mostra seu conteúdo e “Etapa X de 4”; na última aparece o botão **Fazer o quiz** |
| 2 — Nenhuma lição (CA02) | Parar o servidor, trocar o conteúdo de `src/nheengatupi/data/conteudo.json` por `{"licoes": [], "quizzes": []}` e reabrir a página inicial | Aparece “Não há lições disponíveis no momento”, sem erro técnico. Restaurar o arquivo depois |
| 3 — Conteúdo ilegível | Parar o servidor, estragar o texto de `src/nheengatupi/data/conteudo.json` (por exemplo, apagar uma chave) e reabrir a página inicial | Aparece “Não foi possível carregar o conteúdo agora”, sem erro técnico. Restaurar o arquivo depois |
| 4 — Sem dados pessoais (UE15) | Abrir a página inicial e uma lição sem criar conta | Tudo abre sem pedir cadastro |

## Evidências de verificação

- Testes automatizados: `TestUS01Licoes` (5), `TestLicaoController` (11), `test_json_repository.py` (5) e 8 testes de tela em `test_ui_streamlit.py`.
- Resultado da suíte completa em 30/11/2026: **60 aprovados**.

## Checklist de Aceite (Definition of Done)

| Critério de qualidade | Status | Evidência |
| --- | --- | --- |
| Verificação (código) | ✅ Concluída | Suíte de testes unitários e de integração passando (pytest) |
| Validação (negócio) | ⏳ Pendente | Executar os testes 1 a 4 com o cliente/PO na Sprint Review e registrar o resultado aqui |
| Status da US01 | Aguardando aceite | Marcar como **Concluída** somente após a validação do cliente |

- [x] Todos os testes unitários automatizados passam.
- [ ] O cliente validou o comportamento da funcionalidade em tela.
- [ ] A User Story foi marcada como “Concluída” no backlog da sprint.
