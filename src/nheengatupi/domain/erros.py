"""Erros de domínio da camada de Aprendizagem."""


class LicaoNaoEncontrada(LookupError):
    pass


class QuizNaoEncontrado(LookupError):
    pass


class PerguntaNaoEncontrada(LookupError):
    pass


class AlternativaInvalida(ValueError):
    pass


class ConteudoInvalido(ValueError):
    """O arquivo de conteúdo existe, mas não pôde ser interpretado."""


class NumeroInvalido(LookupError):
    """Número de etapa ou de pergunta fora do intervalo existente."""


class SemAlternativaSelecionada(ValueError):
    """A pessoa confirmou a resposta sem escolher uma alternativa."""


class QuizIncompleto(RuntimeError):
    """O resultado foi pedido antes de responder todas as perguntas."""
