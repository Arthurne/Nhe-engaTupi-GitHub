# Código-fonte — Nhe’engaTupi (versão parcial, Sprints 5 e 6)

Implementa as histórias **US01 — Acessar lições básicas** e **US02 — Responder quizzes** (Sprint 5) e **US09 — Consultar dicionário Tupi-Português** e **US06 — Revisar palavras e lições anteriores** (Sprint 6), seguindo a arquitetura da Sprint 4 (três camadas, monólito modular, MVC na apresentação). Todo o código é **Python**.

## Como executar

```bash
cd src
python executar.py            # instala tudo na 1ª vez e abre http://localhost:8501
python executar.py testes     # roda os 114 testes
```

O `executar.py` cria o ambiente virtual `.venv`, instala as dependências e inicia a aplicação ou os testes. Se preferir fazer manualmente: `pip install -r requirements.txt`, depois `streamlit run app.py` ou `python -m pytest`.

## Estrutura

```text
src/
├── executar.py                      # prepara o ambiente e roda a aplicação ou os testes
├── app.py                           # ponto de entrada da interface (Streamlit)
├── requirements.txt
├── .streamlit/config.toml           # tema e privacidade (sem coleta de estatísticas de uso)
├── nheengatupi/
│   ├── ui/                          # telas (View) e montagem das dependências
│   ├── controllers/                 # Controladores e progresso da sessão (Python puro)
│   ├── services/                    # Aprendizagem, Conteúdo Linguístico (dicionário) e Progresso e Revisão
│   ├── domain/                      # modelos e erros de domínio
│   ├── repositories/                # interfaces e adaptadores de persistência (JSON)
│   └── data/conteudo.json           # fonte de conteúdo (lições, quizzes e dicionário)
└── tests/                           # testes unitários, de controladores e de tela
```

## Conteúdo linguístico

As lições, os quizzes e as entradas do dicionário em `data/conteudo.json` são **conteúdo-semente de demonstração**, ainda pendente de validação por fonte linguística adequada. A interface informa isso na tela. Não publicar nem apresentar como material validado antes da conferência pela equipe.

## Documentação relacionada

- [Sprint 5](../docs/sprints/Sprint%205.md) e [Sprint 6](../docs/sprints/Sprint%206.md)
- [Backlog v3](../docs/requisitos/Backlog%20v3%20-%20Prioriza%C3%A7%C3%A3o%20e%20Story%20Points.md)
- [Roteiros de aceitação e DoD](../docs/testes/README.md)
