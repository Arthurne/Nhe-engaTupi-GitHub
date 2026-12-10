"""Dados pedagógicos das 10 Lições de Tupi Antigo e 20 Quizzes (fidelidade integral ao PDF).

Todas as palavras, grafias (acentos agudos, til, apóstrofos, û, î, ŷ, õ, ã e parênteses
indicadores de som variável), significados, categorias, topônimos, explicações e ressalvas
seguem estritamente o documento “Prompt para Antigravity, 10 Lições e 20 Quizzes” e o PDF
“Dicionário Tupi — Vocabulário do povo Potiguara da Paraíba”.
"""

from dataclasses import dataclass

from nheengatupi.modules.tupi_dictionary.data import PLACE_NAME_ENTRIES, PlaceNameEntry


@dataclass(frozen=True)
class LessonNote:
    """Nota explicativa estruturada de uma lição introdutória."""

    label: str
    text: str


@dataclass(frozen=True)
class LessonPair:
    """Par Tupi -> Significado em Português e categoria."""

    term_tupi: str
    meaning_pt: str
    category: str


@dataclass(frozen=True)
class TupiLesson:
    """Lição temática de Tupi Antigo."""

    number: int
    title: str
    intro_text: str | None = None
    notes: tuple[LessonNote, ...] = ()
    pairs: tuple[LessonPair, ...] = ()
    places: tuple[PlaceNameEntry, ...] = ()
    is_place_names_lesson: bool = False


@dataclass(frozen=True)
class TupiQuizOption:
    """Alternativa de questão de múltipla escolha."""

    key: str
    text: str


@dataclass(frozen=True)
class TupiQuizQuestion:
    """Questão de múltipla escolha com gabarito e explicação fiel à fonte."""

    number: int
    prompt: str
    options: tuple[TupiQuizOption, ...]
    correct_key: str
    explanation: str


PEDAGOGY_SOURCE_NOTE: dict[str, str] = {
    "title": "Dicionário Tupi — Vocabulário do povo Potiguara da Paraíba",
    "disclaimer": (
        "O vocabulário apresentado é de tupi antigo (ortografia moderna de Navarro), usado como "
        "referência documentada mais próxima da língua historicamente falada pelos Potiguara, "
        "sem substituir o trabalho com professores e lideranças indígenas."
    ),
    "places_disclaimer": (
        "Os topônimos paraibanos da Lição 10 baseiam-se na Parte 2 (análise de Bezerril, 2024) "
        "e são mantidos identificados como nomes de lugares da Paraíba, sem mistura com o "
        "vocabulário comum."
    ),
}


TUPI_LESSONS: tuple[TupiLesson, ...] = (
    TupiLesson(
        number=1,
        title="O que é este material e como ler o tupi antigo",
        notes=(
            LessonNote(
                label="Base linguística",
                text=(
                    "As palavras pertencem ao tupi antigo, a língua indígena documentada mais "
                    "próxima daquela que os Potiguara falavam, sem que se conheça um léxico "
                    "exclusivo comprovado apenas do povo Potiguara."
                ),
            ),
            LessonNote(
                label="Escopo da fonte",
                text=(
                    "A Parte 1 reúne 79 palavras e formas em ordem alfabética (seleção básica "
                    "frente aos cerca de 8.000 verbetes do dicionário de Navarro, 2013) e serve "
                    "como apoio ao estudo, sem substituir professores e lideranças das escolas e "
                    "comunidades indígenas."
                ),
            ),
            LessonNote(
                label="Regras de grafia (ortografia moderna de Navarro)",
                text=(
                    "Substitui qu por k e ig por y; û e î representam semivogais; y é uma vogal "
                    "central; acentos agudos marcam a sílaba tônica; o apóstrofo (') marca parada "
                    "glotal; parênteses, como em (t)atá, indicam som inicial que aparece em "
                    "algumas formas e some em outras."
                ),
            ),
        ),
    ),
    TupiLesson(
        number=2,
        title="Natureza: água, céu e noite",
        pairs=(
            LessonPair("'y", "água, rio", "Natureza"),
            LessonPair("îasy", "lua", "Natureza"),
            LessonPair("pytuna", "noite", "Natureza"),
            LessonPair("ybytu", "ar, vento", "Natureza"),
        ),
    ),
    TupiLesson(
        number=3,
        title="Natureza: terra, pedra, fogo e mata",
        pairs=(
            LessonPair("yby", "terra, chão", "Natureza"),
            LessonPair("itá", "pedra, rocha, metal", "Natureza"),
            LessonPair("(t)atá", "fogo", "Natureza"),
            LessonPair("ka'a", "planta, mato, floresta", "Natureza"),
            LessonPair("ka'api", "capim, erva", "Natureza"),
            LessonPair("kuri", "pinheiro", "Natureza"),
            LessonPair("(s)oba", "folha", "Natureza"),
            LessonPair("yba", "fruta", "Natureza"),
            LessonPair("ybotyra", "flor", "Natureza"),
            LessonPair("ybyrá", "árvore, madeira", "Natureza"),
        ),
    ),
    TupiLesson(
        number=4,
        title="Animais da mata e dos rios",
        pairs=(
            LessonPair("îagûara", "onça", "Animais"),
            LessonPair("ka'apiûara", "capivara", "Animais"),
            LessonPair("paka", "paca", "Animais"),
            LessonPair("tapi'ira", "anta", "Animais"),
            LessonPair("tatu", "tatu", "Animais"),
            LessonPair("pirá", "peixe", "Animais"),
            LessonPair("so'ó", "caça (animal de caça)", "Animais"),
        ),
    ),
    TupiLesson(
        number=5,
        title="Aves, mamíferos e répteis no vocabulário",
        pairs=(
            LessonPair("aîuru", "papagaio", "Animais"),
            LessonPair("arara", "arara", "Animais"),
            LessonPair("tukana", "tucano", "Animais"),
            LessonPair("a'y", "preguiça (bicho-preguiça)", "Animais"),
            LessonPair("koati", "quati", "Animais"),
            LessonPair("mboîa", "cobra", "Animais"),
        ),
    ),
    TupiLesson(
        number=6,
        title="Pessoas, família e relações sociais",
        pairs=(
            LessonPair("abá", "homem, índio, ser humano", "Pessoas e parentesco"),
            LessonPair("apŷaba", "homem, macho", "Pessoas e parentesco"),
            LessonPair("kunhã", "mulher", "Pessoas e parentesco"),
            LessonPair("kunhãmuku", "moça", "Pessoas e parentesco"),
            LessonPair("kunhãtã'ĩ", "menina", "Pessoas e parentesco"),
            LessonPair("kunumĩ", "menino", "Pessoas e parentesco"),
            LessonPair("kunumĩgûasu", "rapaz", "Pessoas e parentesco"),
            LessonPair("pitangĩ", "criança pequena, bebê", "Pessoas e parentesco"),
            LessonPair("sy", "mãe", "Pessoas e parentesco"),
            LessonPair("morubixaba", "chefe", "Pessoas e parentesco"),
            LessonPair("karaíba", "estrangeiro, homem branco", "Pessoas e parentesco"),
            LessonPair("tapy'yîa", "escravo", "Pessoas e parentesco"),
        ),
    ),
    TupiLesson(
        number=7,
        title="O nome do povo Potiguara",
        intro_text=(
            "De acordo com a fonte, o nome potigûara forma-se pela união de poti / potĩ "
            "(camarão) + gûara (comedor), significando “comedores de camarão”."
        ),
        pairs=(
            LessonPair("potĩ", "camarão", "O nome do povo"),
            LessonPair("gûara", "comedor", "O nome do povo"),
            LessonPair("potigûara", "comedor de camarão; o povo Potiguara", "O nome do povo"),
        ),
    ),
    TupiLesson(
        number=8,
        title="Partes do corpo humano",
        pairs=(
            LessonPair("akanga", "cabeça", "Corpo"),
            LessonPair("(t)obá", "rosto", "Corpo"),
            LessonPair("(t)esá", "olho", "Corpo"),
            LessonPair("nambi", "orelha", "Corpo"),
            LessonPair("tĩ", "nariz", "Corpo"),
            LessonPair("îuru", "boca", "Corpo"),
            LessonPair("îybá", "braço", "Corpo"),
            LessonPair("mbó", "mão", "Corpo"),
            LessonPair("mby'a", "coração", "Corpo"),
            LessonPair("(t)etimã", "perna", "Corpo"),
            LessonPair("mby", "pé", "Corpo"),
        ),
    ),
    TupiLesson(
        number=9,
        title="Cores, qualidades, números e pronomes",
        intro_text=(
            "Esta lição reúne as quatro categorias gramaticais e descritivas da Parte 1, "
            "mantendo juntas as formas alternativas registradas na fonte:"
        ),
        pairs=(
            LessonPair("îub", "amarelo, dourado", "Cores"),
            LessonPair("pirang", "vermelho", "Cores"),
            LessonPair("(s)oby", "azul, verde", "Cores"),
            LessonPair("(s)un", "preto", "Cores"),
            LessonPair("ting", "branco", "Cores"),
            LessonPair("katu", "bom", "Qualidades"),
            LessonPair("poranga", "bonito", "Qualidades"),
            LessonPair("mirĩ, 'í", "pequeno", "Qualidades"),
            LessonPair("ûasu, usu", "grande", "Qualidades"),
            LessonPair("pûera, ûera", "ruim, velho, morto (conforme a fonte)", "Qualidades"),
            LessonPair("panema", "estéril, doentio, azarado", "Qualidades"),
            LessonPair("(s)etá", "muito, muitos", "Qualidades"),
            LessonPair("oîepé", "um (cardinal)", "Números"),
            LessonPair("ypy", "primeiro (ordinal)", "Números"),
            LessonPair("mokõî", "dois", "Números"),
            LessonPair("mokõîa", "segundo", "Números"),
            LessonPair("mosapyr", "três", "Números"),
            LessonPair("mosapyra", "terceiro", "Números"),
            LessonPair("(oîo)irundyk", "quatro (pouco usado)", "Números"),
            LessonPair("(oîo)irundyka", "quarto (pouco usado)", "Números"),
            LessonPair("ixé", "eu", "Pronomes"),
            LessonPair("endé", "tu, você (singular)", "Pronomes"),
            LessonPair("a'e", "ele, ela, eles", "Pronomes"),
            LessonPair("îandé", "nós (inclusivo: com quem ouve)", "Pronomes"),
            LessonPair("oré", "nós (exclusivo: sem quem ouve)", "Pronomes"),
            LessonPair("peẽ", "vocês", "Pronomes"),
        ),
    ),
    TupiLesson(
        number=10,
        title="Nomes de lugares da Paraíba de origem tupi (Parte 2)",
        intro_text=(
            "Baseada na análise de Bezerril (2024) e obras como o dicionário de Navarro (2013). "
            "Conforme a fonte, os nomes Rio Tinto, Baía da Traição e Marcação não têm verbete "
            "nessa obra e por isso não constam na tabela."
        ),
        places=PLACE_NAME_ENTRIES,
        is_place_names_lesson=True,
    ),
)


TUPI_QUIZZES: tuple[TupiQuizQuestion, ...] = (
    TupiQuizQuestion(
        number=1,
        prompt="Qual é o significado de 'y no dicionário?",
        options=(
            TupiQuizOption("a", "água, rio"),
            TupiQuizOption("b", "fogo"),
            TupiQuizOption("c", "pedra, rocha, metal"),
            TupiQuizOption("d", "noite"),
        ),
        correct_key="a",
        explanation="Na categoria Natureza, 'y significa “água, rio”.",
    ),
    TupiQuizQuestion(
        number=2,
        prompt="O que significa îagûara?",
        options=(
            TupiQuizOption("a", "cobra"),
            TupiQuizOption("b", "onça"),
            TupiQuizOption("c", "anta"),
            TupiQuizOption("d", "tucano"),
        ),
        correct_key="b",
        explanation="Na categoria Animais, îagûara corresponde a “onça”.",
    ),
    TupiQuizQuestion(
        number=3,
        prompt="Como se forma a palavra potigûara?",
        options=(
            TupiQuizOption("a", "potĩ (camarão) + gûara (comedor)"),
            TupiQuizOption("b", "yby (terra) + kuri (pinheiro)"),
            TupiQuizOption("c", "sy (mãe) + abá (homem)"),
            TupiQuizOption("d", "îasy (lua) + ting (branco)"),
        ),
        correct_key="a",
        explanation="Significa “comedor de camarão; o povo Potiguara”.",
    ),
    TupiQuizQuestion(
        number=4,
        prompt="Qual palavra em tupi significa “mulher”?",
        options=(
            TupiQuizOption("a", "kunhã"),
            TupiQuizOption("b", "kunumĩ"),
            TupiQuizOption("c", "pitangĩ"),
            TupiQuizOption("d", "morubixaba"),
        ),
        correct_key="a",
        explanation="Registrada na categoria Pessoas e parentesco como “mulher”.",
    ),
    TupiQuizQuestion(
        number=5,
        prompt="Qual das opções abaixo pertence à categoria Corpo?",
        options=(
            TupiQuizOption("a", "mbó (mão)"),
            TupiQuizOption("b", "ka'api (capim, erva)"),
            TupiQuizOption("c", "pirang (vermelho)"),
            TupiQuizOption("d", "katu (bom)"),
        ),
        correct_key="a",
        explanation="mbó significa “mão” e está na categoria Corpo.",
    ),
    TupiQuizQuestion(
        number=6,
        prompt="Qual par apresenta formas alternativas registradas juntas para a mesma palavra?",
        options=(
            TupiQuizOption("a", "mirĩ, 'í"),
            TupiQuizOption("b", "tatu, paka"),
            TupiQuizOption("c", "ixé, endé"),
            TupiQuizOption("d", "pirá, so'ó"),
        ),
        correct_key="a",
        explanation="Na categoria Qualidades, “pequeno” aparece como mirĩ, 'í.",
    ),
    TupiQuizQuestion(
        number=7,
        prompt="Qual é a diferença entre îandé e oré?",
        options=(
            TupiQuizOption("a", "îandé inclui quem ouve; oré exclui quem ouve"),
            TupiQuizOption("b", "îandé é singular; oré é plural"),
            TupiQuizOption("c", "îandé significa “vocês”; oré significa “eu”"),
            TupiQuizOption("d", "Não há diferença de sentido entre ambos"),
        ),
        correct_key="a",
        explanation=(
            "îandé é “nós (inclusivo: com quem ouve)” e oré é “nós (exclusivo: sem quem ouve)”."
        ),
    ),
    TupiQuizQuestion(
        number=8,
        prompt="Qual número corresponde a mokõî?",
        options=(
            TupiQuizOption("a", "um (cardinal)"),
            TupiQuizOption("b", "dois"),
            TupiQuizOption("c", "três"),
            TupiQuizOption("d", "quatro (pouco usado)"),
        ),
        correct_key="b",
        explanation="mokõî significa “dois” na categoria Números (enquanto mokõîa é “segundo”).",
    ),
    TupiQuizQuestion(
        number=9,
        prompt="Qual é o significado de Itaporanga na Parte 2 do PDF?",
        options=(
            TupiQuizOption("a", "pedra bonita"),
            TupiQuizOption("b", "mata bonita"),
            TupiQuizOption("c", "rio do araçá"),
            TupiQuizOption("d", "terra alta"),
        ),
        correct_key="a",
        explanation="Itaporanga analisa-se como ita (“pedra”) + porang (“bonita”).",
    ),
    TupiQuizQuestion(
        number=10,
        prompt="Qual afirmação está de acordo com as observações gerais do PDF?",
        options=(
            TupiQuizOption(
                "a",
                (
                    "O vocabulário é de tupi antigo usado como referência próxima à língua "
                    "falada pelos Potiguara"
                ),
            ),
            TupiQuizOption(
                "b",
                "Todas as palavras são exclusivas e comprovadas apenas dos Potiguara",
            ),
            TupiQuizOption("c", "O PDF contém todos os 8.000 verbetes do dicionário de Navarro"),
            TupiQuizOption("d", "Rio Tinto possui verbete detalhado na Parte 2"),
        ),
        correct_key="a",
        explanation=(
            "O texto explica que não se conhece um léxico próprio separado dos Potiguara e que "
            "este material não substitui professores e lideranças indígenas."
        ),
    ),
    TupiQuizQuestion(
        number=11,
        prompt="O que indicam os parênteses em palavras como (t)atá e (s)oby?",
        options=(
            TupiQuizOption("a", "Um som inicial que aparece em algumas formas e some em outras"),
            TupiQuizOption("b", "Que a palavra não existe no tupi antigo"),
            TupiQuizOption("c", "Uma tradução opcional em português"),
            TupiQuizOption("d", "Que a palavra é sempre plural"),
        ),
        correct_key="a",
        explanation="Conforme a seção “Grafia”, parênteses marcam um som inicial variável.",
    ),
    TupiQuizQuestion(
        number=12,
        prompt="Qual palavra em tupi significa “árvore, madeira”?",
        options=(
            TupiQuizOption("a", "ybyrá"),
            TupiQuizOption("b", "ybotyra"),
            TupiQuizOption("c", "ybytu"),
            TupiQuizOption("d", "yba"),
        ),
        correct_key="a",
        explanation=(
            "ybyrá é “árvore, madeira”, enquanto ybotyra é “flor”, ybytu é “ar, vento” e yba é "
            "“fruta”."
        ),
    ),
    TupiQuizQuestion(
        number=13,
        prompt="Qual é a tradução de ka'apiûara?",
        options=(
            TupiQuizOption("a", "capivara"),
            TupiQuizOption("b", "quati"),
            TupiQuizOption("c", "papagaio"),
            TupiQuizOption("d", "paca"),
        ),
        correct_key="a",
        explanation="Na categoria Animais, ka'apiûara corresponde a “capivara”.",
    ),
    TupiQuizQuestion(
        number=14,
        prompt="Qual é o significado de (s)oby na categoria Cores?",
        options=(
            TupiQuizOption("a", "azul, verde"),
            TupiQuizOption("b", "amarelo, dourado"),
            TupiQuizOption("c", "branco"),
            TupiQuizOption("d", "preto"),
        ),
        correct_key="a",
        explanation="Na categoria Cores, (s)oby abrange “azul, verde”.",
    ),
    TupiQuizQuestion(
        number=15,
        prompt="Qual palavra significa “coração”?",
        options=(
            TupiQuizOption("a", "mby'a"),
            TupiQuizOption("b", "mby"),
            TupiQuizOption("c", "akanga"),
            TupiQuizOption("d", "nambi"),
        ),
        correct_key="a",
        explanation="mby'a é “coração”, ao passo que mby é “pé”.",
    ),
    TupiQuizQuestion(
        number=16,
        prompt="Como se diz “chefe” na categoria Pessoas e parentesco?",
        options=(
            TupiQuizOption("a", "morubixaba"),
            TupiQuizOption("b", "karaíba"),
            TupiQuizOption("c", "apŷaba"),
            TupiQuizOption("d", "kunhãmuku"),
        ),
        correct_key="a",
        explanation="morubixaba corresponde a “chefe”.",
    ),
    TupiQuizQuestion(
        number=17,
        prompt="Qual é a forma ordinal para “primeiro” registrada na categoria Números?",
        options=(
            TupiQuizOption("a", "ypy"),
            TupiQuizOption("b", "oîepé"),
            TupiQuizOption("c", "mosapyra"),
            TupiQuizOption("d", "mokõîa"),
        ),
        correct_key="a",
        explanation="ypy é “primeiro (ordinal)”, enquanto oîepé é “um (cardinal)”.",
    ),
    TupiQuizQuestion(
        number=18,
        prompt="De acordo com a Parte 2, o que significa o topônimo Paraíba?",
        options=(
            TupiQuizOption("a", "rio ruim (para navegar, pela entrada perigosa)"),
            TupiQuizOption("b", "rio do jacaré"),
            TupiQuizOption("c", "rio das cabaças"),
            TupiQuizOption("d", "onde borbulha camarão"),
        ),
        correct_key="a",
        explanation="Formado por pará (“rio”) + aíba (“ruim”), segundo Navarro (2013).",
    ),
    TupiQuizQuestion(
        number=19,
        prompt="Qual município paraibano significa “lugar onde as antas bebem água”?",
        options=(
            TupiQuizOption("a", "Taperoá"),
            TupiQuizOption("b", "Tacima"),
            TupiQuizOption("c", "Ibiara"),
            TupiQuizOption("d", "Natuba"),
        ),
        correct_key="a",
        explanation="Taperoá vem de tapi'ira (“anta”) + y (“rio, água”) + -a.",
    ),
    TupiQuizQuestion(
        number=20,
        prompt=(
            "Quais três nomes de municípios não constam na Parte 2 por não terem verbete na obra "
            "de Bezerril (2024)?"
        ),
        options=(
            TupiQuizOption("a", "Rio Tinto, Baía da Traição e Marcação"),
            TupiQuizOption("b", "Mamanguape, Guarabira e Sapé"),
            TupiQuizOption("c", "Cuité, Cuitegi e Sumé"),
            TupiQuizOption("d", "Arara, Araruna e Baraúna"),
        ),
        correct_key="a",
        explanation=(
            "A nota introdutória da Parte 2 informa explicitamente que esses três nomes não têm "
            "verbete nessa obra."
        ),
    ),
)
