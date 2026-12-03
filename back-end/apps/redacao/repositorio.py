from copy import deepcopy
from dataclasses import replace
from functools import lru_cache
from threading import RLock
from typing import Protocol

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.utils import timezone

from .dados import RespostaRedacao, TemaRedacao
from .contratos import AvaliacaoRedacaoSerializer, EstadoRedacao, VERSAO_AVALIACAO


class RegistroNaoEncontrado(LookupError):
    pass


class ConflitoDeVersao(ValueError):
    pass


class RepositorioRedacao(Protocol):
    def listar_temas(self) -> list[TemaRedacao]: ...
    def obter_tema(self, tema_id: int) -> TemaRedacao: ...
    def criar_resposta(self, usuario_id: int, tema_id: int, simulado_id: int | None = None,
                      tentativa_anterior_id: int | None = None) -> RespostaRedacao: ...
    def obter_resposta(self, resposta_id: int, usuario_id: int) -> RespostaRedacao: ...
    def listar_respostas(self, usuario_id: int) -> list[RespostaRedacao]: ...
    def excluir_respostas_usuario(self, usuario_id: int) -> None: ...
    def salvar_resposta(self, resposta: RespostaRedacao, versao_esperada: int) -> RespostaRedacao: ...
    def concluir_avaliacao(self, resposta_id: int, usuario_id: int, avaliacao: dict,
                          modelo: str, versao_esperada: int) -> RespostaRedacao: ...
    def total_pontos(self, usuario_id: int) -> int: ...
    def obter_por_simulado(self, simulado_id: int, usuario_id: int) -> RespostaRedacao | None: ...


# Temas ficticios para desenvolvimento, nao temas oficiais de provas do ENEM.
TEMAS_MOCK = (
    TemaRedacao(1, 1, "Caminhos para ampliar o acesso a leitura no Brasil", 2025),
    TemaRedacao(2, 1, "Desafios do descarte responsavel de residuos eletronicos", 2024),
    TemaRedacao(3, 1, "A importancia dos espacos publicos de convivio nas cidades", 2023),
)


class RepositorioRedacaoMemoria:
    def __init__(self, temas=TEMAS_MOCK):
        self._temas = {tema.id: tema for tema in temas}
        self._respostas = {}
        self._proximo_id = 1
        self._lock = RLock()

    def listar_temas(self):
        return sorted((tema for tema in self._temas.values() if tema.active), key=lambda tema: (-tema.year, tema.id))

    def obter_tema(self, tema_id):
        tema = self._temas.get(tema_id)
        if tema is None or not tema.active:
            raise RegistroNaoEncontrado("Tema nao encontrado.")
        return tema

    def criar_resposta(self, usuario_id, tema_id, simulado_id=None, tentativa_anterior_id=None):
        with self._lock:
            self.obter_tema(tema_id)
            if type(usuario_id) is not int or usuario_id < 1:
                raise ValueError("Usuario invalido.")
            if simulado_id is not None:
                if type(simulado_id) is not int or simulado_id < 1:
                    raise ValueError("Simulado invalido.")
                if any(r.mock_exam_id == simulado_id for r in self._respostas.values()):
                    raise ValueError("O simulado ja possui uma redacao.")
            if tentativa_anterior_id is not None:
                anterior = self.obter_resposta(tentativa_anterior_id, usuario_id)
                if anterior.topic_id != tema_id:
                    raise ValueError("Uma nova tentativa deve manter o tema anterior.")
            agora = timezone.now()
            resposta = RespostaRedacao(
                id=self._proximo_id, topic_id=tema_id, user_id=usuario_id,
                created_at=agora, updated_at=agora, mock_exam_id=simulado_id,
                previous_attempt_id=tentativa_anterior_id,
            )
            self._respostas[resposta.id] = resposta
            self._proximo_id += 1
            return deepcopy(resposta)

    def obter_resposta(self, resposta_id, usuario_id):
        with self._lock:
            resposta = self._respostas.get(resposta_id)
            if resposta is None or resposta.user_id != usuario_id:
                raise RegistroNaoEncontrado("Redacao nao encontrada.")
            return deepcopy(resposta)

    def listar_respostas(self, usuario_id):
        with self._lock:
            return deepcopy(sorted(
                (r for r in self._respostas.values() if r.user_id == usuario_id),
                key=lambda resposta: resposta.id, reverse=True,
            ))

    def excluir_respostas_usuario(self, usuario_id):
        with self._lock:
            for resposta_id in [r.id for r in self._respostas.values() if r.user_id == usuario_id]:
                del self._respostas[resposta_id]

    def obter_por_simulado(self, simulado_id, usuario_id):
        with self._lock:
            return next((deepcopy(r) for r in self._respostas.values()
                         if r.mock_exam_id == simulado_id and r.user_id == usuario_id), None)

    def salvar_resposta(self, resposta, versao_esperada):
        with self._lock:
            atual = self.obter_resposta(resposta.id, resposta.user_id)
            if atual.version != versao_esperada:
                raise ConflitoDeVersao("A redacao foi atualizada. Recarregue antes de salvar.")
            if atual.credited_at is not None:
                raise ValueError("Uma avaliacao creditada nao pode ser alterada.")
            if resposta.credited_at is not None:
                raise ValueError("Use concluir_avaliacao para registrar o credito.")
            for campo in ("topic_id", "mock_exam_id", "previous_attempt_id", "created_at"):
                if getattr(atual, campo) != getattr(resposta, campo):
                    raise ValueError("Os vinculos da tentativa nao podem ser alterados.")
            salva = replace(resposta, version=atual.version + 1, updated_at=timezone.now())
            self._respostas[salva.id] = deepcopy(salva)
            return deepcopy(salva)

    def concluir_avaliacao(self, resposta_id, usuario_id, avaliacao, modelo, versao_esperada):
        # Avaliacao e credito pertencem ao mesmo registro e sao salvos sob o mesmo bloqueio.
        with self._lock:
            atual = self.obter_resposta(resposta_id, usuario_id)
            if atual.status == EstadoRedacao.CONCLUIDA and atual.credited_at is not None:
                return atual
            if atual.version != versao_esperada or atual.status != EstadoRedacao.EM_ANALISE:
                raise ConflitoDeVersao("A tentativa de analise nao e mais a atual.")
            serializer = AvaliacaoRedacaoSerializer(data=avaliacao)
            serializer.is_valid(raise_exception=True)
            dados = serializer.validated_data
            agora = timezone.now()
            concluida = replace(
                atual, status=EstadoRedacao.CONCLUIDA, feedback=dados,
                estimated_score=dados["estimated_score"], points=dados["points"],
                evaluated_at=agora, credited_at=agora, ai_model=modelo,
                prompt_version=VERSAO_AVALIACAO, last_error_code=None, next_retry_at=None,
                version=atual.version + 1, updated_at=agora,
            )
            self._respostas[concluida.id] = deepcopy(concluida)
            return deepcopy(concluida)

    def total_pontos(self, usuario_id):
        with self._lock:
            return sum(r.points for r in self._respostas.values()
                       if r.user_id == usuario_id and r.status == EstadoRedacao.CONCLUIDA
                       and r.credited_at is not None)


@lru_cache(maxsize=1)
def _repositorio_mock():
    return RepositorioRedacaoMemoria()


def mock_disponivel():
    return settings.DEBUG and getattr(settings, "ESSAY_REPOSITORY_MODE", "disabled") == "mock"


def obter_repositorio_redacao():
    if not mock_disponivel():
        raise ImproperlyConfigured(
            "O repositorio mock exige DEBUG=True e ESSAY_REPOSITORY_MODE=mock. "
            "O adaptador do banco sera implementado apos o alinhamento com dados."
        )
    return _repositorio_mock()
