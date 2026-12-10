"""Testes BDD e de integração para Etapa 6: US09 (Dicionário) e US11 (Frases)."""

import re

from fastapi.testclient import TestClient

from nheengatupi.core.database import get_session_factory
from nheengatupi.core.security import hash_password
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.dictionary.models import DictionaryEntry, EverydayPhrase
from nheengatupi.modules.dictionary.normalization import normalize_search_text
from nheengatupi.shared.enums import UserRole, ValidationStatus
from nheengatupi.shared.mixins import utc_now


def _extract_csrf(html: str) -> str:
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match is not None
    return match.group(1)


def _create_and_login(
    client: TestClient,
    *,
    email: str,
    password: str,
    role: UserRole = UserRole.STUDENT,
) -> str:
    session_factory = get_session_factory()
    with session_factory() as db:
        user = User(
            email=email,
            display_name=f"Pessoa {role.value}",
            password_hash=hash_password(password),
            role=role,
            is_active=True,
        )
        db.add(user)
        db.commit()

    page = client.get("/auth/login")
    resp = client.post(
        "/auth/login",
        data={
            "email": email,
            "password": password,
            "csrf_token": _extract_csrf(page.text),
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    return _extract_csrf(resp.text)


def _seed_dictionary_and_phrases(*, total_extra_entries: int = 0) -> dict[str, str]:
    session_factory = get_session_factory()
    with session_factory() as db:
        exact_term = "[Termo-Áçêntuádo-Teste]"
        e1 = DictionaryEntry(
            term_tupi=exact_term,
            normalized_term=normalize_search_text(exact_term),
            meaning_pt="Significado exato com acentuação",
            normalized_meaning=normalize_search_text("Significado exato com acentuação"),
            grammatical_class="Substantivo (teste)",
            example_usage="Exemplo de uso contextualizado.",
            source_reference="Fonte Lexical QA (2025)",
            usage_context="Uso didático em testes de busca",
            linguistic_variant="Variante Histórica A",
            uncertainty_note="Registro sintético apenas para validação técnica.",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Curadoria QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        e2 = DictionaryEntry(
            term_tupi="[Outro-Parcial-Exemplo]",
            normalized_term=normalize_search_text("[Outro-Parcial-Exemplo]"),
            meaning_pt="Segundo significado de teste",
            normalized_meaning=normalize_search_text("Segundo significado de teste"),
            source_reference="Fonte Lexical QA (2025)",
            usage_context="Uso em testes de busca parcial",
            linguistic_variant="Variante B",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Curadoria QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        e_draft = DictionaryEntry(
            term_tupi="[Rascunho-Oculto-Dicionario]",
            normalized_term=normalize_search_text("[Rascunho-Oculto-Dicionario]"),
            meaning_pt="Não deve aparecer antes de validar",
            normalized_meaning=normalize_search_text("Não deve aparecer antes de validar"),
            source_reference="Em revisão",
            usage_context="Rascunho interno",
            validation_status=ValidationStatus.RASCUNHO,
            is_demo_data=False,
        )
        db.add_all([e1, e2, e_draft])

        for i in range(total_extra_entries):
            term = f"[Paginacao-Item-{i:02d}]"
            db.add(
                DictionaryEntry(
                    term_tupi=term,
                    normalized_term=normalize_search_text(term),
                    meaning_pt=f"Significado paginação {i:02d}",
                    normalized_meaning=normalize_search_text(f"Significado paginação {i:02d}"),
                    source_reference="Fonte Paginação QA",
                    usage_context="Teste paginação",
                    validation_status=ValidationStatus.VALIDADO,
                    validated_by="Curadoria QA",
                    validated_at=utc_now(),
                    is_demo_data=False,
                )
            )

        p1 = EverydayPhrase(
            category="Saudações (Teste)",
            phrase_tupi="[Frase-Saudacao-Teste]",
            translation_pt="Tradução de saudação de teste",
            source_reference="Fonte Frases QA",
            usage_context="Cumprimento introdutório em contexto de teste",
            linguistic_variant="Variante A",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Curadoria QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        p2 = EverydayPhrase(
            category="Natureza (Teste)",
            phrase_tupi="[Frase-Natureza-Teste]",
            translation_pt="Tradução natureza de teste",
            source_reference="Fonte Frases QA",
            usage_context="Contexto descritivo de teste",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Curadoria QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        p_draft = EverydayPhrase(
            category="Categoria-Secreta-Rascunho",
            phrase_tupi="[Frase-Nao-Validada]",
            translation_pt="Nunca deve ser publicada",
            source_reference="Sem revisão",
            usage_context="Rascunho",
            validation_status=ValidationStatus.PENDENTE_VALIDACAO,
            is_demo_data=False,
        )
        db.add_all([p1, p2, p_draft])
        db.commit()

        return {"e1_id": str(e1.id), "e_draft_id": str(e_draft.id)}


def test_us09_dictionary_exact_partial_accents_empty_pagination_and_details(
    client: TestClient,
) -> None:
    """Testa busca exata, parcial, tolerância a acentos, vazios, paginação e detalhes."""
    seeded = _seed_dictionary_and_phrases(total_extra_entries=12)

    # 1. Busca sem acento encontra verbete acentuado mantendo acentuação original exibida
    accent_resp = client.get("/dictionary?q=acentuado", headers={"HX-Request": "true"})
    assert accent_resp.status_code == 200
    assert "[Termo-Áçêntuádo-Teste]" in accent_resp.text
    assert "Variante Histórica A" in accent_resp.text
    assert "Fonte Lexical QA (2025)" in accent_resp.text

    # 2. Busca parcial e bloqueio de rascunho
    partial_resp = client.get("/dictionary?q=Parcial")
    assert partial_resp.status_code == 200
    assert "[Outro-Parcial-Exemplo]" in partial_resp.text
    assert "[Rascunho-Oculto-Dicionario]" not in partial_resp.text

    # 3. Busca exata por significado em português
    exact_resp = client.get("/dictionary?q=Significado+exato+com+acentuacao")
    assert exact_resp.status_code == 200
    assert "[Termo-Áçêntuádo-Teste]" in exact_resp.text

    # 4. Busca sem resultado exibe mensagem amigável
    empty_resp = client.get("/dictionary?q=termoinexistente999")
    assert empty_resp.status_code == 200
    assert "Nenhum verbete encontrado" in empty_resp.text

    # 5. Pesquisa muito longa retorna 422 amigável
    too_long = client.get(f"/dictionary?q={'a' * 125}")
    assert too_long.status_code == 422
    assert "até 120 caracteres" in too_long.text

    # 6. Paginação (14 itens publicados -> página 1 e página 2)
    page1 = client.get("/dictionary?page=1")
    page2 = client.get("/dictionary?page=2")
    assert page1.status_code == 200
    assert "página 1 de 2" in page1.text
    assert "Próxima página" in page1.text
    assert page2.status_code == 200
    assert "página 2 de 2" in page2.text
    assert "Página anterior" in page2.text

    # 7. Página de detalhes preserva variante, fonte e navegação de retorno; rascunho dá 404
    detail = client.get(f"/dictionary/{seeded['e1_id']}?q=acentuado&page=1")
    assert detail.status_code == 200
    assert "[Termo-Áçêntuádo-Teste]" in detail.text
    assert "Variante Histórica A" in detail.text
    assert "Voltar aos resultados" in detail.text
    assert client.get(f"/dictionary/{seeded['e_draft_id']}").status_code == 404


def test_us11_everyday_phrases_categories_and_blocks_unvalidated(client: TestClient) -> None:
    """Testa categorias de frases cotidianas e ocultação de frases não validadas."""
    _seed_dictionary_and_phrases()

    all_phrases = client.get("/phrases")
    assert all_phrases.status_code == 200
    assert "Saudações (Teste)" in all_phrases.text
    assert "Natureza (Teste)" in all_phrases.text
    assert "Categoria-Secreta-Rascunho" not in all_phrases.text
    assert "[Frase-Nao-Validada]" not in all_phrases.text

    filtered = client.get("/phrases?category=Sauda%C3%A7%C3%B5es+%28Teste%29")
    assert filtered.status_code == 200
    assert "[Frase-Saudacao-Teste]" in filtered.text
    assert "[Frase-Natureza-Teste]" not in filtered.text
    assert "Fonte Frases QA" in filtered.text
    assert "Validado" in filtered.text


def test_editorial_workflow_for_dictionary_and_phrases_publication(client: TestClient) -> None:
    """Testa criação em Rascunho e publicação via 5 estados por curador (US09/US11)."""
    # Estudante comum não pode acessar administração editorial
    _create_and_login(
        client,
        email="aluno_dict@exemplo.org",
        password="SenhaForte123",
        role=UserRole.STUDENT,
    )
    assert client.get("/dictionary/manage").status_code == 403
    assert client.get("/dictionary/manage/words/new").status_code == 403
    assert client.get("/phrases/manage/new").status_code == 403

    # Curador cadastra verbete com acento e frase cotidiana (nascem em Rascunho)
    client.post("/auth/logout", data={"csrf_token": _extract_csrf(client.get("/").text)})
    csrf = _create_and_login(
        client,
        email="curador_dict@exemplo.org",
        password="SenhaForte123",
        role=UserRole.CURATOR,
    )

    client.post(
        "/dictionary/manage/words/new",
        data={
            "term_tupi": "[Éxpressão-Editorial]",
            "meaning_pt": "Significado editorial de teste",
            "source_reference": "Fonte Editorial (2025)",
            "usage_context": "Contexto editorial de teste",
            "linguistic_variant": "Variante Editorial",
            "csrf_token": csrf,
        },
        follow_redirects=True,
    )
    client.post(
        "/phrases/manage/new",
        data={
            "category": "Cotidiano (Teste)",
            "phrase_tupi": "[Frase-Editorial-Teste]",
            "translation_pt": "Tradução editorial de teste",
            "source_reference": "Fonte Editorial (2025)",
            "usage_context": "Contexto editorial de frase",
            "csrf_token": csrf,
        },
        follow_redirects=True,
    )

    # Enquanto em Rascunho, não aparecem no dicionário nem em frases
    assert "[Éxpressão-Editorial]" not in client.get("/dictionary?q=expressao").text
    assert "[Frase-Editorial-Teste]" not in client.get("/phrases").text

    manage_page = client.get("/dictionary/manage")
    word_id = re.search(
        r'action="/dictionary/manage/words/([0-9a-f-]+)/status"',
        manage_page.text,
    ).group(1)  # type: ignore[union-attr]
    phrase_id = re.search(
        r'action="/phrases/manage/([0-9a-f-]+)/status"',
        manage_page.text,
    ).group(1)  # type: ignore[union-attr]

    # Tentativa de pular de Rascunho direto para Validado falha (422)
    invalid_jump = client.post(
        f"/dictionary/manage/words/{word_id}/status",
        data={"target_status": ValidationStatus.VALIDADO.value, "csrf_token": csrf},
    )
    assert invalid_jump.status_code == 422

    # Fluxo correto: Rascunho -> Pendente de validação -> Validado (verbete e frase)
    for target_url in (
        f"/dictionary/manage/words/{word_id}/status",
        f"/phrases/manage/{phrase_id}/status",
    ):
        client.post(
            target_url,
            data={"target_status": ValidationStatus.PENDENTE_VALIDACAO.value, "csrf_token": csrf},
        )
        client.post(
            target_url,
            data={
                "target_status": ValidationStatus.VALIDADO.value,
                "note": "Fonte conferida.",
                "csrf_token": csrf,
            },
        )

    # Agora ambos estão visíveis publicamente preservando acentuação
    dict_after = client.get("/dictionary?q=expressao")
    assert "[Éxpressão-Editorial]" in dict_after.text
    assert "Variante Editorial" in dict_after.text

    phrases_after = client.get("/phrases")
    assert "[Frase-Editorial-Teste]" in phrases_after.text
    assert "Cotidiano (Teste)" in phrases_after.text
