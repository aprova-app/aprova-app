from collections import defaultdict
from dataclasses import replace
from datetime import timedelta
from threading import RLock
from time import monotonic

from django.utils import timezone
from django.conf import settings
from rest_framework.exceptions import ValidationError

from .contratos import EstadoRedacao
from .gemini import ClienteGemini, FalhaAnalise, validar_configuracao
from .repositorio import RegistroNaoEncontrado
from .servicos import ConflitoRedacao


_limite_lock = RLock()
_solicitacoes = defaultdict(list)


def limitar(usuario_id):
    with _limite_lock:
        agora = monotonic()
        # Remove usuarios sem atividade para nao acumular entradas indefinidamente.
        for usuario in list(_solicitacoes):
            _solicitacoes[usuario] = [t for t in _solicitacoes[usuario] if agora - t < 60]
            if not _solicitacoes[usuario]:
                del _solicitacoes[usuario]
        if len(_solicitacoes[usuario_id]) >= 5:
            raise FalhaAnalise("USER_RATE_LIMIT")
        _solicitacoes[usuario_id].append(agora)


def analisar(repo, resposta_id, usuario_id, repetir=False):
    atual = repo.obter_resposta(resposta_id, usuario_id)
    if atual.status == EstadoRedacao.CONCLUIDA:
        return atual
    if atual.status == EstadoRedacao.EM_ANALISE:
        inicio = atual.analysis_started_at or atual.updated_at
        if timezone.now() - inicio < timedelta(minutes=2):
            raise ConflitoRedacao("Esta redacao ja esta em analise.")
        atual = repo.salvar_resposta(replace(
            atual, status=EstadoRedacao.FALHA, last_error_code="AI_INTERRUPTED",
            next_retry_at=timezone.now(),
        ), atual.version)
    esperado = EstadoRedacao.FALHA if repetir else EstadoRedacao.PENDENTE
    if atual.status != esperado:
        raise ConflitoRedacao("Use analyze para pendentes e retry-analysis para falhas.")
    if atual.analysis_attempts >= 3:
        raise ConflitoRedacao("Limite de tres tentativas atingido. O texto foi preservado.")
    if atual.next_retry_at and timezone.now() < atual.next_retry_at:
        raise ConflitoRedacao("Aguarde o horario indicado em next_retry_at.")
    validar_configuracao()
    limitar(usuario_id)
    if not atual.consent_at or not atual.consent_version:
        raise ConflitoRedacao("O envio exige consentimento para uso da IA.")
    if repetir:
        atual = repo.salvar_resposta(replace(atual, status=EstadoRedacao.PENDENTE), atual.version)
    # A versao impede duas chamadas simultaneas para a mesma tentativa.
    em_analise = repo.salvar_resposta(replace(
        atual, status=EstadoRedacao.EM_ANALISE, analysis_attempts=atual.analysis_attempts + 1,
        analysis_started_at=timezone.now(), next_retry_at=None, last_error_code=None,
    ), atual.version)
    try:
        tema = repo.obter_tema(em_analise.topic_id)
        avaliacao = ClienteGemini().avaliar(tema.theme, em_analise.text)
        return repo.concluir_avaliacao(
            em_analise.id, usuario_id, avaliacao, settings.ESSAY_AI_MODEL, em_analise.version,
        )
    except RegistroNaoEncontrado:
        # A conta pode ter sido excluida enquanto a IA respondia.
        raise
    except (FalhaAnalise, ValidationError) as erro:
        if not isinstance(erro, FalhaAnalise):
            erro = FalhaAnalise("AI_INVALID_RESPONSE")
        repo.salvar_resposta(replace(
            em_analise, status=EstadoRedacao.FALHA, last_error_code=erro.codigo,
            next_retry_at=timezone.now() + timedelta(seconds=erro.espera),
        ), em_analise.version)
        raise erro from None
