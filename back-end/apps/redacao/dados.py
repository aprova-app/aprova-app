from dataclasses import dataclass, field
from datetime import datetime

from .contratos import EstadoRedacao


@dataclass(frozen=True)
class TemaRedacao:
    id: int
    exam_id: int
    theme: str
    year: int
    application_type: str = "REGULAR"
    source_url: str | None = None
    active: bool = True
    is_mock: bool = True


@dataclass(frozen=True)
class RespostaRedacao:
    id: int
    topic_id: int
    user_id: int
    created_at: datetime
    updated_at: datetime
    mock_exam_id: int | None = None
    previous_attempt_id: int | None = None
    text: str = field(default="", repr=False)
    status: EstadoRedacao = EstadoRedacao.RASCUNHO
    estimated_score: int | None = None
    points: int | None = None
    feedback: dict | None = field(default=None, repr=False)
    ai_model: str | None = None
    prompt_version: str | None = None
    consent_at: datetime | None = None
    consent_version: str | None = None
    submitted_at: datetime | None = None
    evaluated_at: datetime | None = None
    credited_at: datetime | None = None
    analysis_attempts: int = 0
    analysis_started_at: datetime | None = None
    next_retry_at: datetime | None = None
    last_error_code: str | None = None
    version: int = 1
