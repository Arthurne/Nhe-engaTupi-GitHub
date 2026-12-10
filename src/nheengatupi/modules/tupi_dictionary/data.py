"""Dados estáticos do Dicionário Tupi — Vocabulário do povo Potiguara da Paraíba.

Todos os verbetes, categorias, significados, topônimos paraibanos, notas e fontes
foram transcritos fielmente do documento PDF de referência, preservando integralmente
a grafia original (acentos, apóstrofos, parênteses, û, î, ĩ, ã, ẽ, õ, ŷ).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class VocabEntry:
    """Verbete da Parte 1 (vocabulário tupi -> português)."""

    letter: str
    term_tupi: str
    meaning_pt: str
    category: str


@dataclass(frozen=True)
class PlaceNameEntry:
    """Registro da Parte 2 (nomes de lugares da Paraíba de origem tupi)."""

    municipality: str
    tupi_elements: str
    meaning_pt: str
    observation: str = ""


SOURCE_METADATA: dict[str, object] = {
    "title": "Dicionário Tupi — Vocabulário do povo Potiguara da Paraíba",
    "subtitle": (
        "Palavras em tupi antigo, a língua indígena documentada mais próxima daquela que os "
        "Potiguara falavam, com seus significados em português, e a origem tupi de nomes de "
        "lugares paraibanos."
    ),
    "fidelity_note": (
        "Todas as formas foram copiadas de fontes publicadas (ver “Fontes”). "
        "Nenhuma palavra foi inventada ou adaptada."
    ),
    "language_disclaimer": (
        "O vocabulário apresentado é de tupi antigo, usado como referência próxima à língua "
        "historicamente falada pelos Potiguara, e não um léxico exclusivo comprovado do povo "
        "Potiguara. Não se conhece um léxico separado, próprio dos Potiguara, por isso as "
        "palavras apresentadas são do tupi antigo."
    ),
    "current_situation": (
        "Hoje os Potiguara da Paraíba usam o português no dia a dia. O tupi vem sendo retomado "
        "por meio de aulas em escolas indígenas (por exemplo, na aldeia Monte Mor, em Rio Tinto), "
        "do toré e de apresentações do movimento indígena. Este material pode servir de apoio a "
        "esse estudo, mas não substitui o trabalho com professores e lideranças da comunidade."
    ),
    "orthography_note": (
        "As formas seguem a ortografia moderna usada nos estudos de tupi antigo (Navarro), que "
        "substitui qu por k e ig por y. Parênteses, como em (t)atá, marcam um som inicial que "
        "aparece em algumas formas e some em outras. û e î representam semivogais; y é uma vogal "
        "central; os acentos agudos marcam a sílaba tônica; o apóstrofo (') marca uma parada "
        "glotal."
    ),
    "scope_note": (
        "Não é uma lista de “todas as palavras conhecidas”: o dicionário de referência do tupi "
        "antigo (Navarro, 2013) tem perto de 8.000 verbetes. Esta seleção reúne o vocabulário "
        "básico conferido diretamente nas fontes e os nomes de lugares da Paraíba com análise "
        "publicada."
    ),
    "places_intro": (
        "Análise de Bezerril (2024), com base em obras como o dicionário de Navarro. Quando o "
        "autor indica dúvida ou outra interpretação, isso aparece na observação. Os nomes Rio "
        "Tinto, Baía da Traição e Marcação não têm verbete nessa obra e por isso não constam aqui."
    ),
    "references": [
        {
            "label": "Vocabulário (Parte 1)",
            "citation": (
                "Wikipedia, “Old Tupi” — https://en.wikipedia.org/wiki/Old_Tupi. "
                "Lista baseada na grafia de Navarro."
            ),
        },
        {
            "label": "Dicionário de referência",
            "citation": (
                "NAVARRO, Eduardo de Almeida. Dicionário de tupi antigo: a língua indígena "
                "clássica do Brasil. São Paulo: Global, 2013. Descrição em "
                "https://en.wikipedia.org/wiki/Dictionary_of_Old_Tupi."
            ),
        },
        {
            "label": "Nome “Potiguara”",
            "citation": (
                "Verbete potigûara (tupi antigo), Wiktionary/Kaikki — "
                "https://kaikki.org/dictionary/Old Tupi/meaning/p/po/potigûara.html."
            ),
        },
        {
            "label": "Topônimos (Parte 2)",
            "citation": (
                "BEZERRIL, Moisés Cavalcanti. A toponímia indígena dos municípios paraibanos "
                "(2024), UFPB."
            ),
        },
        {
            "label": "Situação atual da língua",
            "citation": (
                "SOUZA FILHO, Aldenor Rodrigues de. Dissertação sobre a revitalização do tupi "
                "entre os Potiguara da Paraíba, UFPB."
            ),
        },
    ],
}


VOCAB_CATEGORIES: tuple[str, ...] = (
    "Animais",
    "Corpo",
    "Cores",
    "Natureza",
    "Números",
    "O nome do povo",
    "Pessoas e parentesco",
    "Pronomes",
    "Qualidades",
)


# Parte 1 — Vocabulário (tupi -> português): exatamente 79 palavras e formas, em ordem alfabética.
VOCAB_ENTRIES: tuple[VocabEntry, ...] = (
    # A
    VocabEntry("A", "abá", "homem, índio, ser humano", "Pessoas e parentesco"),
    VocabEntry("A", "a'e", "ele, ela, eles", "Pronomes"),
    VocabEntry("A", "aîuru", "papagaio", "Animais"),
    VocabEntry("A", "akanga", "cabeça", "Corpo"),
    VocabEntry("A", "apŷaba", "homem, macho", "Pessoas e parentesco"),
    VocabEntry("A", "arara", "arara", "Animais"),
    VocabEntry("A", "a'y", "preguiça (bicho-preguiça)", "Animais"),
    # E
    VocabEntry("E", "endé", "tu, você (singular)", "Pronomes"),
    # G
    VocabEntry("G", "gûara", "comedor", "O nome do povo"),
    # I
    VocabEntry("I", "îagûara", "onça", "Animais"),
    VocabEntry("I", "îandé", "nós (inclusivo: com quem ouve)", "Pronomes"),
    VocabEntry("I", "îasy", "lua", "Natureza"),
    VocabEntry("I", "itá", "pedra, rocha, metal", "Natureza"),
    VocabEntry("I", "îub", "amarelo, dourado", "Cores"),
    VocabEntry("I", "îuru", "boca", "Corpo"),
    VocabEntry("I", "ixé", "eu", "Pronomes"),
    VocabEntry("I", "îybá", "braço", "Corpo"),
    # K
    VocabEntry("K", "ka'a", "planta, mato, floresta", "Natureza"),
    VocabEntry("K", "ka'api", "capim, erva", "Natureza"),
    VocabEntry("K", "ka'apiûara", "capivara", "Animais"),
    VocabEntry("K", "karaíba", "estrangeiro, homem branco", "Pessoas e parentesco"),
    VocabEntry("K", "katu", "bom", "Qualidades"),
    VocabEntry("K", "koati", "quati", "Animais"),
    VocabEntry("K", "kunhã", "mulher", "Pessoas e parentesco"),
    VocabEntry("K", "kunhãmuku", "moça", "Pessoas e parentesco"),
    VocabEntry("K", "kunhãtã'ĩ", "menina", "Pessoas e parentesco"),
    VocabEntry("K", "kunumĩ", "menino", "Pessoas e parentesco"),
    VocabEntry("K", "kunumĩgûasu", "rapaz", "Pessoas e parentesco"),
    VocabEntry("K", "kuri", "pinheiro", "Natureza"),
    # M
    VocabEntry("M", "mbó", "mão", "Corpo"),
    VocabEntry("M", "mboîa", "cobra", "Animais"),
    VocabEntry("M", "mby", "pé", "Corpo"),
    VocabEntry("M", "mby'a", "coração", "Corpo"),
    VocabEntry("M", "mirĩ, 'í", "pequeno", "Qualidades"),
    VocabEntry("M", "mokõî", "dois", "Números"),
    VocabEntry("M", "mokõîa", "segundo", "Números"),
    VocabEntry("M", "morubixaba", "chefe", "Pessoas e parentesco"),
    VocabEntry("M", "mosapyr", "três", "Números"),
    VocabEntry("M", "mosapyra", "terceiro", "Números"),
    # N
    VocabEntry("N", "nambi", "orelha", "Corpo"),
    # O
    VocabEntry("O", "oîepé", "um (cardinal)", "Números"),
    VocabEntry("O", "(oîo)irundyk", "quatro (pouco usado)", "Números"),
    VocabEntry("O", "(oîo)irundyka", "quarto (pouco usado)", "Números"),
    VocabEntry("O", "oré", "nós (exclusivo: sem quem ouve)", "Pronomes"),
    # P
    VocabEntry("P", "paka", "paca", "Animais"),
    VocabEntry("P", "panema", "estéril, doentio, azarado", "Qualidades"),
    VocabEntry("P", "peẽ", "vocês", "Pronomes"),
    VocabEntry("P", "pirá", "peixe", "Animais"),
    VocabEntry("P", "pirang", "vermelho", "Cores"),
    VocabEntry("P", "pitangĩ", "criança pequena, bebê", "Pessoas e parentesco"),
    VocabEntry("P", "poranga", "bonito", "Qualidades"),
    VocabEntry("P", "potĩ", "camarão", "O nome do povo"),
    VocabEntry("P", "potigûara", "comedor de camarão; o povo Potiguara", "O nome do povo"),
    VocabEntry("P", "pûera, ûera", "ruim, velho, morto (conforme a fonte)", "Qualidades"),
    VocabEntry("P", "pytuna", "noite", "Natureza"),
    # S
    VocabEntry("S", "(s)etá", "muito, muitos", "Qualidades"),
    VocabEntry("S", "(s)oba", "folha", "Natureza"),
    VocabEntry("S", "(s)oby", "azul, verde", "Cores"),
    VocabEntry("S", "so'ó", "caça (animal de caça)", "Animais"),
    VocabEntry("S", "(s)un", "preto", "Cores"),
    VocabEntry("S", "sy", "mãe", "Pessoas e parentesco"),
    # T
    VocabEntry("T", "tapi'ira", "anta", "Animais"),
    VocabEntry("T", "tapy'yîa", "escravo", "Pessoas e parentesco"),
    VocabEntry("T", "(t)atá", "fogo", "Natureza"),
    VocabEntry("T", "tatu", "tatu", "Animais"),
    VocabEntry("T", "(t)esá", "olho", "Corpo"),
    VocabEntry("T", "(t)etimã", "perna", "Corpo"),
    VocabEntry("T", "tĩ", "nariz", "Corpo"),
    VocabEntry("T", "ting", "branco", "Cores"),
    VocabEntry("T", "(t)obá", "rosto", "Corpo"),
    VocabEntry("T", "tukana", "tucano", "Animais"),
    # U
    VocabEntry("U", "ûasu, usu", "grande", "Qualidades"),
    # Y
    VocabEntry("Y", "'y", "água, rio", "Natureza"),
    VocabEntry("Y", "yba", "fruta", "Natureza"),
    VocabEntry("Y", "ybotyra", "flor", "Natureza"),
    VocabEntry("Y", "yby", "terra, chão", "Natureza"),
    VocabEntry("Y", "ybyrá", "árvore, madeira", "Natureza"),
    VocabEntry("Y", "ybytu", "ar, vento", "Natureza"),
    VocabEntry("Y", "ypy", "primeiro (ordinal)", "Números"),
)


# Parte 2 — Nomes de lugares da Paraíba de origem tupi (30 registros).
PLACE_NAME_ENTRIES: tuple[PlaceNameEntry, ...] = (
    PlaceNameEntry(
        municipality="Paraíba",
        tupi_elements="pará 'rio' + aíba 'ruim'",
        meaning_pt="rio ruim (para navegar, pela entrada perigosa)",
        observation="Navarro (2013)",
    ),
    PlaceNameEntry(
        municipality="Araçagi",
        tupi_elements="arasa 'araçá' + y 'rio'",
        meaning_pt="rio do araçá",
    ),
    PlaceNameEntry(
        municipality="Arara",
        tupi_elements="arara",
        meaning_pt="ave grande (psitacídeo)",
    ),
    PlaceNameEntry(
        municipality="Araruna",
        tupi_elements="arara + una 'preto'",
        meaning_pt="arara de penas azul-escuro",
        observation="possível traslado da serra de mesmo nome",
    ),
    PlaceNameEntry(
        municipality="Baraúna",
        tupi_elements="ybyra 'árvore, madeira' + una 'preto'",
        meaning_pt="madeira escura, muito dura e pesada",
    ),
    PlaceNameEntry(
        municipality="Borborema",
        tupi_elements="porporoey'ma (poro 'gente' + ey'ma 'sem')",
        meaning_pt="sem gente; lugar ermo",
        observation="o autor diz ser possível traslado",
    ),
    PlaceNameEntry(
        municipality="Caaporã",
        tupi_elements="kaá 'mata' + porã 'bonito'",
        meaning_pt="mata bonita",
    ),
    PlaceNameEntry(
        municipality="Capim",
        tupi_elements="capi'i",
        meaning_pt="erva fina",
        observation="Navarro",
    ),
    PlaceNameEntry(
        municipality="Cuité",
        tupi_elements="kuia 'cuia' + eté 'excelente, verdadeiro'",
        meaning_pt="vasilha verdadeira",
        observation="nome também de uma planta",
    ),
    PlaceNameEntry(
        municipality="Cuitegi",
        tupi_elements="kuia + eté + y 'rio'",
        meaning_pt="rio das cabaças",
    ),
    PlaceNameEntry(
        municipality="Guarabira",
        tupi_elements="guaravira",
        meaning_pt="sarapó (peixe)",
        observation="possível traslado do rio",
    ),
    PlaceNameEntry(
        municipality="Ibiara",
        tupi_elements="yby 'terra' + ara 'alto'",
        meaning_pt="terra alta",
    ),
    PlaceNameEntry(
        municipality="Igaracy",
        tupi_elements="ygara 'canoa' + -asu 'grande'",
        meaning_pt="canoa grande",
    ),
    PlaceNameEntry(
        municipality="Ingá",
        tupi_elements="ingá",
        meaning_pt="fruta da família das leguminosas",
        observation="possível traslado do rio Ingá",
    ),
    PlaceNameEntry(
        municipality="Itaporanga",
        tupi_elements="ita 'pedra' + porang 'bonita'",
        meaning_pt="pedra bonita",
    ),
    PlaceNameEntry(
        municipality="Itapororoca",
        tupi_elements="ita + pororoca 'arrebentamento de água'",
        meaning_pt="arrebentamento de água na pedra",
    ),
    PlaceNameEntry(
        municipality="Itatuba",
        tupi_elements="ita + tyba 'ajuntamento'",
        meaning_pt="pedreira",
    ),
    PlaceNameEntry(
        municipality="Jacaraú",
        tupi_elements="iakare 'jacaré' + y 'rio'",
        meaning_pt="rio do jacaré",
    ),
    PlaceNameEntry(
        municipality="Juripiranga",
        tupi_elements="iuru 'boca' + pirang 'vermelho'",
        meaning_pt="boca-vermelha (peixe, bagre)",
    ),
    PlaceNameEntry(
        municipality="Mamanguape",
        tupi_elements="mamangá + kuá + pe",
        meaning_pt="caminho dos Mamanguás; enseada dos Mamangás",
        observation="análise de Bezerril (2024); leitura de Navarro: enseada dos Mamangás",
    ),
    PlaceNameEntry(
        municipality="Natuba",
        tupi_elements="nana 'ananás' + tyba 'ajuntamento'",
        meaning_pt="ananasal (lugar de ananás)",
    ),
    PlaceNameEntry(
        municipality="Pitimbu",
        tupi_elements="potim 'camarão' + bura 'borbulha, emersão'",
        meaning_pt="onde borbulha camarão",
        observation="forma proposta pelo autor: Potimbura",
    ),
    PlaceNameEntry(
        municipality="Puxinanã",
        tupi_elements="poxy 'ruim' + naná 'ananás'",
        meaning_pt="abacaxi ruim",
    ),
    PlaceNameEntry(
        municipality="Quixaba",
        tupi_elements="kesaba",
        meaning_pt="quixaba (árvore)",
        observation="Navarro: poleiro, lugar de dormir",
    ),
    PlaceNameEntry(
        municipality="Sapé",
        tupi_elements="sapé",
        meaning_pt="planta (Imperata brasiliensis)",
    ),
    PlaceNameEntry(
        municipality="Sumé",
        tupi_elements="Sumé",
        meaning_pt="nome próprio; entidade mítica",
        observation="variantes citadas: Zomé, Tomé, Zuma",
    ),
    PlaceNameEntry(
        municipality="Tacima",
        tupi_elements="ita + sym 'escorregadia'",
        meaning_pt="pedra lisa, escorregadia",
    ),
    PlaceNameEntry(
        municipality="Taperoá",
        tupi_elements="tapi'ira 'anta' + y 'rio, água' + -a",
        meaning_pt="lugar onde as antas bebem água",
    ),
    PlaceNameEntry(
        municipality="Uiraúna",
        tupi_elements="guyra 'ave' + una 'preto'",
        meaning_pt="pássaro escuro",
        observation="possível referência à graúna",
    ),
    PlaceNameEntry(
        municipality="Umbuzeiro",
        tupi_elements="y 'água' + mbú 'emitir' + -eiro",
        meaning_pt="árvore que emite água (Spondias tuberosa)",
        observation="o autor diz ser possível traslado do riacho",
    ),
)
