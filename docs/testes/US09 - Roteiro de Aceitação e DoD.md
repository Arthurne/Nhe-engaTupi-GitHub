# US09 — Consultar dicionário Tupi-Português: Roteiro de Aceitação e DoD

**User Story:** Como estudante, quero pesquisar palavras em um dicionário Tupi-Português, para consultar seus significados e informações complementares disponíveis.

**Prioridade:** Essencial · **Story Points:** 5 · **Sprint:** 6

## Critérios de aceitação (Given-When-Then)

- **CA01 — Termo existente:** dado um termo existente no dicionário, quando a pessoa realizar a busca na Tela 5, então são exibidos o significado e o contexto/fonte.
- **CA02 — Nenhum resultado:** dado que não existe entrada correspondente, quando a pessoa pesquisar o termo, então o sistema informa que não encontrou resultados e permite uma nova consulta.

## Preparação

```bash
cd src
python executar.py        # instala tudo na 1ª vez e abre http://localhost:8501
```

## Roteiro de aceitação (linguagem não técnica)

| Teste | Passos | Resultado esperado |
| --- | --- | --- |
| 1 — Termo existente (CA01) | Clicar em **Dicionário** → digitar `oca` → **Pesquisar** | Aparecem o termo, **Significado**: casa, **Contexto** e **Fonte** |
| 2 — Sem acento | Pesquisar `ybyra` (sem o acento) | Encontra “ybyrá”, significado “árvore, madeira” |
| 3 — Variante | Pesquisar `cunha` | Encontra “kunhã” e mostra a variante “cunhã — grafia usada no português” |
| 4 — Nenhum resultado (CA02) | Pesquisar `xyz` | Mensagem “Não encontramos resultados…” e o campo continua disponível; pesquisar `pirá` em seguida mostra “peixe” |
| 5 — Busca em branco | Clicar em **Pesquisar** sem digitar | Mensagem “Digite uma palavra em Tupi para pesquisar.” |
| 6 — Transparência (UE09, UE21) | Observar qualquer resultado | Aviso de “Conteúdo em validação linguística” e a fonte indicada |
| 7 — Palavra com apóstrofo | Pesquisar `kai` (sem o apóstrofo) | Encontra “ka’i”, significado “macaco” |
| 8 — Vocabulário de animais | Pesquisar `guyra` | Aparecem “guyrá” (pássaro) e “guyrásapukaia” (galinha) |

## Evidências de verificação

- Testes automatizados: `test_conteudo_service.py` (17), dicionário e integridade do conteúdo em `test_json_repository.py` (6), `TestDicionarioController` (1) e 10 testes de tela em `test_ui_streamlit.py`.
- Resultado da suíte completa em 02/12/2026: **114 aprovados**.

## Checklist de Aceite (Definition of Done)

| Critério de qualidade | Status | Evidência |
| --- | --- | --- |
| Verificação (código) | ✅ Concluída | Suíte de testes unitários e de tela passando (pytest) |
| Validação (negócio) | ⏳ Pendente | Executar os testes 1 a 8 com o cliente/PO na Sprint Review e registrar o resultado aqui |
| Status da US09 | Aguardando aceite | Marcar como **Concluída** somente após a validação do cliente |

- [x] Todos os testes unitários automatizados passam.
- [ ] O cliente validou o comportamento da funcionalidade em tela.
- [ ] A User Story foi marcada como “Concluída” no backlog da sprint.
