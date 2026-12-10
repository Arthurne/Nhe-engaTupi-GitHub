"""Testes BDD e de integração para Etapa 4: US01 (módulos/conclusão/retomada), US03 e US04."""

import re
from pathlib import Path

from fastapi.testclient import TestClient

from nheengatupi.core.config import get_settings
from nheengatupi.core.database import get_session_factory
from nheengatupi.core.security import hash_password
from nheengatupi.modules.audio.models import AudioAsset
from nheengatupi.modules.auth.models import User
from nheengatupi.modules.culture.models import CulturalArticle
from nheengatupi.modules.learning.models import (
    LearningModule,
    Lesson,
    LessonStep,
    VocabularyWord,
)
from nheengatupi.shared.enums import UserRole, ValidationStatus
from nheengatupi.shared.mixins import utc_now


def _extract_csrf(html: str) -> str:
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match is not None
    return match.group(1)


def _create_user_and_login(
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
            display_name="Pessoa Teste",
            password_hash=hash_password(password),
            role=role,
            is_active=True,
        )
        db.add(user)
        db.commit()

    login_page = client.get("/auth/login")
    csrf = _extract_csrf(login_page.text)
    resp = client.post(
        "/auth/login",
        data={"email": email, "password": password, "csrf_token": csrf},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    return _extract_csrf(resp.text)


def _seed_learning_culture_audio(audio_dir: Path) -> dict[str, str]:
    audio_dir.mkdir(parents=True, exist_ok=True)
    valid_audio_file = audio_dir / "teste_validado.mp3"
    valid_audio_file.write_bytes(b"ID3-TEST-AUDIO-BYTES")

    session_factory = get_session_factory()
    with session_factory() as db:
        mod1 = LearningModule(
            slug="modulo-intro",
            title="Módulo 1 — Fundamentos (Teste)",
            description="Módulo estrutural para testes de navegação.",
            display_order=1,
            source_reference="Fonte Técnica QA",
            usage_context="Teste de agrupamento por módulo",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Equipe QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        mod2 = LearningModule(
            slug="modulo-oculto",
            title="Módulo Rascunho Oculto",
            description="Não deve aparecer publicamente.",
            display_order=2,
            source_reference="Rascunho",
            usage_context="Interno",
            validation_status=ValidationStatus.RASCUNHO,
            is_demo_data=False,
        )
        db.add_all([mod1, mod2])
        db.flush()

        valid_audio = AudioAsset(
            title="Áudio Técnico Validado",
            file_path="teste_validado.mp3",
            mime_type="audio/mpeg",
            duration_ms=900,
            transcript_tupi="[termo-audio-validado]",
            speaker_or_source="Registro de Teste QA",
            source_reference="Fonte Técnica QA",
            usage_context="Verificação de reprodução de áudio",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Equipe QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        draft_audio = AudioAsset(
            title="Áudio Em Rascunho",
            file_path="teste_validado.mp3",
            mime_type="audio/mpeg",
            transcript_tupi="[termo-audio-rascunho]",
            speaker_or_source="Não validado",
            source_reference="Sem validação",
            usage_context="Interno",
            validation_status=ValidationStatus.RASCUNHO,
            is_demo_data=False,
        )
        traversal_audio = AudioAsset(
            title="Áudio Caminho Inválido",
            file_path="../../etc/passwd",
            mime_type="audio/mpeg",
            transcript_tupi="[termo-traversal]",
            speaker_or_source="Teste segurança",
            source_reference="Fonte Técnica QA",
            usage_context="Teste path traversal",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Equipe QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        db.add_all([valid_audio, draft_audio, traversal_audio])
        db.flush()

        lesson = Lesson(
            module_id=mod1.id,
            slug="licao-completa-teste",
            title="Lição Completa (Teste)",
            summary="Lição com múltiplas etapas, vocabulário e áudio.",
            category="Introdução",
            level_order=1,
            is_premium=False,
            source_reference="Fonte Técnica QA",
            usage_context="Teste de retomada e conclusão",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Equipe QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        premium_lesson = Lesson(
            module_id=mod1.id,
            slug="licao-premium-teste",
            title="Lição Premium (Teste)",
            summary="Exige conta/assinatura para abertura.",
            category="Aprofundamento",
            level_order=2,
            is_premium=True,
            source_reference="Fonte Técnica QA",
            usage_context="Teste de permissão",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Equipe QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        db.add_all([lesson, premium_lesson])
        db.flush()

        step1 = LessonStep(
            lesson_id=lesson.id,
            step_order=1,
            title="Etapa 1",
            content_body="Conteúdo inicial com áudio validado.",
            tupi_term="[termo-audio-validado]",
            portuguese_meaning="Significado 1",
            audio_id=valid_audio.id,
            source_reference="Fonte Técnica QA",
            usage_context="Etapa 1",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Equipe QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        step2 = LessonStep(
            lesson_id=lesson.id,
            step_order=2,
            title="Etapa 2",
            content_body="Segunda etapa sem áudio validado.",
            tupi_term="[termo-sem-audio]",
            portuguese_meaning="Significado 2",
            audio_id=draft_audio.id,
            source_reference="Fonte Técnica QA",
            usage_context="Etapa 2",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Equipe QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        vocab = VocabularyWord(
            lesson_id=lesson.id,
            word_tupi="[palavra-vocab-1]",
            normalized_word="palavra-vocab-1",
            translation_pt="Tradução 1",
            audio_id=valid_audio.id,
            source_reference="Fonte Técnica QA",
            usage_context="Vocabulário da lição",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Equipe QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        db.add_all([step1, step2, vocab])

        art_valid = CulturalArticle(
            slug="contexto-cultural-teste",
            title="História e Diversidade Linguística (Teste)",
            summary="Artigo de teste com fonte e nota de incerteza explícita.",
            body_text="Parágrafo informativo 1.\nParágrafo informativo 2.",
            cultural_region_or_people="Contexto regional de referência",
            references_list="Referência Bibliográfica A; Referência B",
            source_reference="Fonte Histórica Validada (Teste)",
            usage_context="Contextualização histórica introdutória",
            uncertainty_note="Existem divergências documentadas entre registros históricos.",
            validation_status=ValidationStatus.VALIDADO,
            validated_by="Curadoria Histórica QA",
            validated_at=utc_now(),
            is_demo_data=False,
        )
        art_draft = CulturalArticle(
            slug="artigo-rascunho-oculto",
            title="Artigo Rascunho",
            summary="Não deve aparecer sem validação.",
            body_text="Conteúdo em rascunho aguardando validação editorial.",
            source_reference="Pendente",
            usage_context="Interno",
            validation_status=ValidationStatus.RASCUNHO,
            is_demo_data=False,
        )
        db.add_all([art_valid, art_draft])
        db.commit()

        return {
            "module_slug": mod1.slug,
            "lesson_slug": lesson.slug,
            "premium_slug": premium_lesson.slug,
            "valid_audio_id": str(valid_audio.id),
            "draft_audio_id": str(draft_audio.id),
            "traversal_audio_id": str(traversal_audio.id),
            "valid_article_slug": art_valid.slug,
            "draft_article_slug": art_draft.slug,
        }


def test_us01_modules_navigation_resumption_completion_and_permissions(
    monkeypatch,
    tmp_path: Path,
    client: TestClient,
) -> None:
    """Testa listagem de módulos, filtro, retomada, conclusão e permissão Premium."""
    audio_dir = tmp_path / "audio_media"
    monkeypatch.setenv("AUDIO_STORAGE_DIR", str(audio_dir))
    get_settings.cache_clear()
    seeded = _seed_learning_culture_audio(audio_dir)

    # 1. Listagem exibe módulo validado e oculta módulo em rascunho
    catalog = client.get(f"/lessons?module={seeded['module_slug']}")
    assert catalog.status_code == 200
    assert "Módulo 1 — Fundamentos (Teste)" in catalog.text
    assert "Módulo Rascunho Oculto" not in catalog.text
    assert "Disponível gratuitamente" in catalog.text

    # 2. Visitante não pode abrir lição Premium nem concluir lição sem conta
    assert client.get(f"/lessons/{seeded['premium_slug']}").status_code == 403
    anon_csrf = client.cookies.get("nheengatupi_csrf")
    assert anon_csrf is not None
    assert (
        client.post(
            f"/lessons/{seeded['lesson_slug']}/complete",
            data={"csrf_token": anon_csrf},
        ).status_code
        == 401
    )

    # 3. Estudante autenticado avança até etapa 2 e depois retoma automaticamente
    csrf = _create_user_and_login(
        client, email="estudante_et4@exemplo.org", password="SenhaForte123"
    )
    step2 = client.get(f"/lessons/{seeded['lesson_slug']}?step=2")
    assert step2.status_code == 200
    assert "Etapa 2" in step2.text

    # Listagem mostra progresso "Retomar etapa 2"
    catalog_auth = client.get("/lessons")
    assert "Retomar etapa 2" in catalog_auth.text

    # Reabrir lição sem ?step= retoma automaticamente da etapa 2
    resumed = client.get(f"/lessons/{seeded['lesson_slug']}")
    assert resumed.status_code == 200
    assert "Retomando automaticamente da etapa" in resumed.text
    assert "Segunda etapa sem áudio validado" in resumed.text

    # 4. Concluir lição grava conclusão e exibe badge Concluída
    done = client.post(
        f"/lessons/{seeded['lesson_slug']}/complete",
        data={"csrf_token": csrf},
        follow_redirects=True,
    )
    assert done.status_code == 200
    assert "Lição concluída" in done.text


def test_us03_cultural_reading_validation_and_empty_state(
    monkeypatch,
    tmp_path: Path,
    client: TestClient,
) -> None:
    """Testa listagem cultural, leitura com fontes/incertezas, estado vazio e bloqueio rascunho."""
    empty_resp = client.get("/culture")
    assert empty_resp.status_code == 200
    assert "Nenhum conteúdo cultural publicado no momento" in empty_resp.text

    audio_dir = tmp_path / "audio_media"
    monkeypatch.setenv("AUDIO_STORAGE_DIR", str(audio_dir))
    get_settings.cache_clear()
    seeded = _seed_learning_culture_audio(audio_dir)

    list_resp = client.get("/culture")
    assert list_resp.status_code == 200
    assert "História e Diversidade Linguística (Teste)" in list_resp.text
    assert "Artigo Rascunho" not in list_resp.text

    detail = client.get(f"/culture/{seeded['valid_article_slug']}")
    assert detail.status_code == 200
    assert "Status: Validado" in detail.text
    assert "Fonte Histórica Validada (Teste)" in detail.text
    assert "Curadoria Histórica QA" in detail.text
    assert "Existem divergências documentadas" in detail.text
    assert "Referência Bibliográfica A" in detail.text

    # Artigo em rascunho retorna 404
    assert client.get(f"/culture/{seeded['draft_article_slug']}").status_code == 404


def test_us04_audio_playback_unavailable_and_security(
    monkeypatch,
    tmp_path: Path,
    client: TestClient,
) -> None:
    """Testa streaming de áudio validado, bloqueio de não validado e path traversal."""
    audio_dir = tmp_path / "audio_media"
    seeded = _seed_learning_culture_audio(audio_dir)
    monkeypatch.setattr(get_settings(), "audio_storage_dir", audio_dir)

    # 1. Etapa 1 com áudio validado exibe player e grafia escrita (UE17)
    step1 = client.get(f"/lessons/{seeded['lesson_slug']}?step=1")
    assert step1.status_code == 200
    assert f"/audio/{seeded['valid_audio_id']}/stream" in step1.text
    assert "[termo-audio-validado]" in step1.text
    assert "[palavra-vocab-1]" in step1.text

    # Streaming retorna bytes reais de áudio validado
    stream_ok = client.get(f"/audio/{seeded['valid_audio_id']}/stream")
    assert stream_ok.status_code == 200
    assert stream_ok.content == b"ID3-TEST-AUDIO-BYTES"

    # 2. Etapa 2 com áudio em rascunho não exibe player e informa indisponibilidade (UE06)
    step2 = client.get(f"/lessons/{seeded['lesson_slug']}?step=2")
    assert step2.status_code == 200
    assert f"/audio/{seeded['draft_audio_id']}/stream" not in step2.text
    assert "pronúncia ainda não foi validada" in step2.text
    assert "[termo-sem-audio]" in step2.text

    # Streaming de áudio não validado e path traversal retornam 404
    assert client.get(f"/audio/{seeded['draft_audio_id']}/stream").status_code == 404
    assert client.get(f"/audio/{seeded['traversal_audio_id']}/stream").status_code == 404


def test_curator_can_create_drafts_without_auto_publishing(client: TestClient) -> None:
    """Garante suporte técnico para cadastrar conteúdos mantendo-os em Rascunho."""
    # Estudante comum recebe 403
    _create_user_and_login(
        client,
        email="aluno_et4@exemplo.org",
        password="SenhaForte123",
        role=UserRole.STUDENT,
    )
    assert client.get("/lessons/manage/new").status_code == 403
    assert client.get("/culture/manage/new").status_code == 403

    # Curador cadastra rascunho de lição e rascunho cultural
    client.post("/auth/logout", data={"csrf_token": _extract_csrf(client.get("/").text)})
    _create_user_and_login(
        client,
        email="curador_et4@exemplo.org",
        password="SenhaForte123",
        role=UserRole.CURATOR,
    )

    lesson_form = client.get("/lessons/manage/new")
    assert lesson_form.status_code == 200
    l_csrf = _extract_csrf(lesson_form.text)
    l_resp = client.post(
        "/lessons/manage/new",
        data={
            "slug": "nova-licao-rascunho",
            "title": "Nova Lição Rascunho",
            "summary": "Descrição inicial da lição cadastrada pela curadoria.",
            "category": "Introdução",
            "level_order": "1",
            "source_reference": "Fonte Bibliográfica Inicial",
            "usage_context": "Uso introdutório",
            "csrf_token": l_csrf,
        },
        follow_redirects=True,
    )
    assert l_resp.status_code == 200
    assert "estado <strong>Rascunho</strong>" in l_resp.text
    # Não aparece publicada ainda
    assert client.get("/lessons/nova-licao-rascunho").status_code == 404

    culture_form = client.get("/culture/manage/new")
    assert culture_form.status_code == 200
    c_csrf = _extract_csrf(culture_form.text)
    c_resp = client.post(
        "/culture/manage/new",
        data={
            "slug": "novo-artigo-rascunho",
            "title": "Novo Artigo Rascunho",
            "summary": "Resumo inicial de artigo cultural aguardando revisão.",
            "body_text": "Texto completo aguardando revisão bibliográfica da equipe.",
            "source_reference": "Fonte Documental Inicial",
            "usage_context": "Contexto histórico",
            "csrf_token": c_csrf,
        },
        follow_redirects=True,
    )
    assert c_resp.status_code == 200
    assert "estado <strong>Rascunho</strong>" in c_resp.text
    assert client.get("/culture/novo-artigo-rascunho").status_code == 404
