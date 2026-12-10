# Modelo de Dados — Nhe’engaTupi

Este documento descreve o modelo relacional implementado em **SQLAlchemy 2.x** (`src/nheengatupi/modules/*/models.py`) e versionado via **Alembic** (`alembic/versions/0001` a `0008`) com compatibilidade estrita para **PostgreSQL 16+**.

---

## 1. Padrões Transversais de Modelagem

- **Chaves primárias:** `UUID` (`Uuid(as_uuid=True)`, gerado na aplicação via `uuid.uuid4`).
- **Auditoria temporal (`TimestampMixin`):** colunas `created_at` e `updated_at` (`DateTime(timezone=True)`, UTC).
- **Proveniência e curadoria (`ProvenanceMixin`):** presente nas entidades de conteúdo linguístico e cultural (`learning_modules`, `lessons`, `lesson_steps`, `vocabulary_words`, `cultural_articles`, `audio_assets`, `quiz_questions`, `dictionary_entries`, `everyday_phrases`):
  - `source_reference` (obrigatório);
  - `usage_context` (obrigatório);
  - `linguistic_variant` (opcional);
  - `uncertainty_note` (opcional);
  - `validation_status` (`rascunho`, `pendente_validacao`, `validado`, `rejeitado`, `arquivado`, `native_enum=False`);
  - `validated_by`, `validated_at`;
  - `is_demo_data` (`Boolean`, separando claramente dados de demonstração de conteúdos validados).
- **Enums:** persistidos com `native_enum=False` para portabilidade entre PostgreSQL e bancos isolados de teste (`APP_ENV=test`).

---

## 2. Catálogo de Tabelas e Relacionamentos

### 2.1. Autenticação, Privacidade e Sessões (`modules/auth/models.py`)
| Tabela | Campos Principais | Chaves e Restrições |
| :--- | :--- | :--- |
| `users` | `id`, `email`, `display_name`, `password_hash` (Argon2id), `role` (`student`, `curator`, `admin`), `is_active`, `deleted_at` | `PK(id)`, `Unique(email)` + índice; anonimização LGPD via `deleted_at` |
| `user_privacy_preferences` | `id`, `user_id`, `allow_progress_sharing` (`False` padrão), `notifications_enabled` | `PK(id)`, `FK(user_id -> users.id CASCADE)`, `Unique(user_id)` |
| `user_sessions` | `id`, `user_id`, `token_hash` (HMAC-SHA256), `expires_at`, `revoked_at` | `PK(id)`, `FK(user_id -> users.id CASCADE)`, `Unique(token_hash)` |

### 2.2. Curadoria Editorial e Fontes (`modules/curation/models.py`)
| Tabela | Campos Principais | Chaves e Restrições |
| :--- | :--- | :--- |
| `content_sources` | `id`, `code`, `title`, `author_or_institution`, `publication_year`, `source_type`, `reference_url`, `notes`, `is_verified_source` | `PK(id)`, `Unique(code)` |
| `content_validations` | `id`, `content_type`, `content_id`, `source_id`, `status`, `validator_user_id`, `validator_name`, `validation_notes`, `validated_at`, `is_demo_data` | `PK(id)`, `FK(source_id -> content_sources.id SET NULL)`, `FK(validator_user_id -> users.id SET NULL)` |
| `content_reports` | `id`, `target_type`, `target_reference`, `reporter_user_id`, `description`, `status` (`aberta`, `em_analise`, `resolvida`, `descartada`), `resolution_note`, `reviewed_by_user_id`, `reviewed_at` | `PK(id)`, `FK(reporter_user_id -> users.id SET NULL)`, `FK(reviewed_by_user_id -> users.id SET NULL)` |
| `curation_audit_logs` | `id`, `target_type`, `target_reference`, `from_status`, `to_status`, `actor_user_id`, `note` | `PK(id)`, `FK(actor_user_id -> users.id SET NULL)` |

### 2.3. Aprendizagem, Cultura e Áudio (`learning`, `culture`, `audio`)
| Tabela | Campos Principais | Chaves e Restrições |
| :--- | :--- | :--- |
| `learning_modules` | `id`, `slug`, `title`, `description`, `display_order`, `source_id` + `ProvenanceMixin` | `PK(id)`, `Unique(slug)`, `CK(display_order >= 1)`, `FK(source_id -> content_sources.id)` |
| `lessons` | `id`, `module_id`, `source_id`, `slug`, `title`, `summary`, `category`, `level_order`, `is_premium`, `offline_compatible` + `ProvenanceMixin` | `PK(id)`, `Unique(slug)`, `CK(level_order >= 1)` (ORM), `FK(module_id)`, `FK(source_id)` |
| `lesson_steps` | `id`, `lesson_id`, `step_order`, `title`, `content_body`, `tupi_term`, `portuguese_meaning`, `audio_id` + `ProvenanceMixin` | `PK(id)`, `FK(lesson_id -> lessons.id CASCADE)`, `FK(audio_id -> audio_assets.id SET NULL)` |
| `vocabulary_words` | `id`, `lesson_id`, `source_id`, `audio_id`, `word_tupi`, `normalized_word`, `translation_pt`, `grammatical_note`, `example_phrase` + `ProvenanceMixin` | `PK(id)`, `FK(lesson_id SET NULL)`, `FK(source_id SET NULL)`, `FK(audio_id SET NULL)` |
| `cultural_articles` | `id`, `slug`, `title`, `summary`, `body_text`, `cultural_region_or_people`, `references_list`, `lesson_id`, `source_id` + `ProvenanceMixin` | `PK(id)`, `Unique(slug)`, `FK(lesson_id SET NULL)`, `FK(source_id SET NULL)` |
| `audio_assets` | `id`, `title`, `file_path`, `mime_type`, `duration_ms`, `transcript_tupi`, `speaker_or_source` + `ProvenanceMixin` | `PK(id)`, `CK(duration_ms IS NULL OR duration_ms >= 0)` |

### 2.4. Quizzes, Progresso Privado e Revisão (`quizzes`, `progress`)
| Tabela | Campos Principais | Chaves e Restrições |
| :--- | :--- | :--- |
| `quiz_questions` | `id`, `lesson_id`, `question_order`, `prompt`, `explanation_text` + `ProvenanceMixin` | `PK(id)`, `FK(lesson_id -> lessons.id CASCADE)` |
| `quiz_options` | `id`, `question_id`, `option_order`, `option_text`, `is_correct` | `PK(id)`, `FK(question_id -> quiz_questions.id CASCADE)` |
| `quiz_attempts` | `id`, `user_id`, `lesson_id`, `attempt_number`, `status` (`in_progress`, `completed`), `total_questions`, `correct_answers`, `score_percent`, `completed_at` | `PK(id)`, `FK(user_id CASCADE)`, `FK(lesson_id CASCADE)` |
| `quiz_answer_records` | `id`, `attempt_id`, `question_id`, `selected_option_id`, `is_correct`, `attempt_count` | `PK(id)`, `Unique(attempt_id, question_id)`, `FK(attempt_id CASCADE)`, `FK(question_id CASCADE)`, `FK(selected_option_id CASCADE)` |
| `user_lesson_progress` | `id`, `user_id`, `lesson_id`, `status` (`in_progress`, `completed`), `last_step_order`, `completed_at` | `PK(id)`, `Unique(user_id, lesson_id)`, `FK(user_id CASCADE)`, `FK(lesson_id CASCADE)` |
| `user_content_reviews` | `id`, `user_id`, `target_type` (`lesson`, `vocabulary_word`), `target_id`, `review_count`, `last_reviewed_at` | `PK(id)`, `Unique(user_id, target_type, target_id)`, `FK(user_id CASCADE)` |
| `user_activity_events` | `id`, `user_id`, `event_type`, `lesson_id`, `description`, `occurred_at` | `PK(id)`, `FK(user_id CASCADE)`, `FK(lesson_id SET NULL)` |

### 2.5. Dicionário e Frases Cotidianas (`dictionary`)
| Tabela | Campos Principais | Chaves e Restrições |
| :--- | :--- | :--- |
| `dictionary_entries` | `id`, `term_tupi`, `normalized_term`, `meaning_pt`, `normalized_meaning`, `grammatical_class`, `example_usage`, `source_id`, `audio_id` + `ProvenanceMixin` | `PK(id)`, índices em `term_tupi`, `normalized_term`, `normalized_meaning`, `FK(source_id)`, `FK(audio_id)` |
| `everyday_phrases` | `id`, `category`, `phrase_tupi`, `translation_pt`, `source_id`, `audio_id` + `ProvenanceMixin` | `PK(id)`, índice em `category`, `FK(source_id)`, `FK(audio_id)` |
| `dictionary_search_history` | `id`, `user_id`, `query_text`, `searched_at` | `PK(id)`, `FK(user_id CASCADE)`, índice em `(user_id, searched_at)` |

### 2.6. Gamificação, Premium e Estudo Offline (`gamification`, `premium`, `offline`)
| Tabela | Campos Principais | Chaves e Restrições |
| :--- | :--- | :--- |
| `study_goal_profiles` | `id`, `user_id`, `total_points`, `daily_lesson_goal`, `daily_points_goal` | `PK(id)`, `Unique(user_id)`, `CK(daily_lesson_goal 1..10)`, `CK(daily_points_goal 10..200)` |
| `point_transactions` | `id`, `user_id`, `source_type`, `source_id`, `points`, `reason`, `awarded_at` | `PK(id)`, `Unique(user_id, source_type, source_id)` (idempotência) |
| `subscription_plans` | `id`, `code`, `name`, `description`, `price_display`, `billing_period_label`, `conditions_text`, `benefits_text`, `is_premium_tier`, `is_demo_pricing`, `is_active` | `PK(id)`, `Unique(code)` |
| `user_subscriptions` | `id`, `user_id`, `plan_id`, `status` (`active`, `canceled`), `confirmed_terms`, `activated_at`, `canceled_at` | `PK(id)`, `Unique(user_id)`, `FK(user_id CASCADE)`, `FK(plan_id CASCADE)` |
| `offline_package_logs` | `id`, `user_id`, `lesson_id`, `content_version`, `package_size_bytes`, `is_active`, `downloaded_at`, `last_synced_at`, `removed_at` | `PK(id)`, `Unique(user_id, lesson_id)`, `CK(package_size_bytes >= 0)` |

---

## 3. Histórico de Migrações Alembic (`alembic/versions/`)

1. `0001_initial_auth.py` — `users`, `user_privacy_preferences`, `user_sessions`.
2. `0002_curation_reports.py` — `content_reports`.
3. `0003_learning_and_quizzes.py` — `lessons`, `lesson_steps`, `quiz_questions`, `quiz_options`.
4. `0004_foundation_entities.py` — `content_sources`, `content_validations`, `learning_modules`, `vocabulary_words`.
5. `0005_learning_culture_audio.py` — `audio_assets`, `cultural_articles` e vínculos em lições/etapas/vocabulário.
6. `0006_quizzes_progress_review.py` — `quiz_attempts`, `quiz_answer_records`, `user_lesson_progress`, `user_content_reviews`, `user_activity_events`.
7. `0007_dictionary_and_phrases.py` — `dictionary_entries`, `everyday_phrases`, `dictionary_search_history`, `curation_audit_logs`.
8. `0008_offline_gamification_premium.py` — `study_goal_profiles`, `point_transactions`, `subscription_plans`, `user_subscriptions`, `offline_package_logs`.
