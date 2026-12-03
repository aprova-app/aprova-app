from __future__ import annotations

import logging
import random
import re
import threading
import time
from dataclasses import dataclass
from typing import Any

import requests
from django.conf import settings
from django.db import transaction

from apps.enem.models import Simulado, SimuladoQuestao

logger = logging.getLogger(__name__)


class EnemAPIError(Exception):
    """Erro de comunicacao ou contrato inesperado com a API ENEM."""


class EnemInsufficientQuestionsError(Exception):
    """Nao ha questoes textuais suficientes para montar o simulado."""


@dataclass(frozen=True)
class FiltrosSimulado:
    ano: int | None
    disciplina: str
    tema: str
    quantidade: int


class EnemService:
    image_url_pattern = re.compile(
        r"https?://[^\s\"')>]+?\.(?:png|jpe?g|gif|webp|svg|bmp)(?:\?[^\s\"')>]*)?",
        re.IGNORECASE,
    )
    html_img_pattern = re.compile(r"<\s*img\b", re.IGNORECASE)
    markdown_img_pattern = re.compile(r"!\[[^\]]*\]\([^)]+\)", re.IGNORECASE)
    media_field_names = {
        "image",
        "images",
        "img",
        "file",
        "files",
        "media",
        "medias",
        "attachment",
        "attachments",
    }

    # Minimum gap between consecutive requests to the ENEM API (rate limit: 1 req/s)
    _MIN_REQUEST_INTERVAL = 1.1
    _request_lock = threading.Lock()
    _last_global_request_at: float = 0.0
    _cache_ttl_seconds = 60 * 30
    _response_cache: dict[str, tuple[float, Any]] = {}

    def __init__(self) -> None:
        self.base_url = settings.ENEM_API_BASE_URL.rstrip("/")
        self.timeout = settings.ENEM_API_TIMEOUT_SECONDS
        self.page_size = settings.ENEM_API_PAGE_SIZE
        self.session = requests.Session()

    def buscar_questoes(
        self,
        *,
        ano: int | None = None,
        disciplina: str,
        tema: str = "",
        quantidade: int | None = None,
    ) -> list[dict[str, Any]]:
        filtros = FiltrosSimulado(
            ano=ano,
            disciplina=disciplina,
            tema=tema,
            quantidade=quantidade or 180,
        )
        questoes = self._buscar_questoes_por_ano(filtros)
        questoes_filtradas = [
            questao
            for questao in questoes
            if self._corresponde_aos_filtros(questao, filtros)
            and self.filtrar_sem_imagem(questao)
        ]

        normalizadas = [self._normalizar_questao(questao) for questao in questoes_filtradas]
        if quantidade is not None:
            return normalizadas[:quantidade]
        return normalizadas

    def gerar_simulado(
        self,
        *,
        ano: int | None = None,
        disciplina: str,
        tema: str = "",
        quantidade: int,
    ) -> dict[str, Any]:
        filtros = FiltrosSimulado(
            ano=ano,
            disciplina=disciplina,
            tema=tema,
            quantidade=quantidade,
        )
        questoes = self._questoes_elegiveis(self._buscar_questoes_por_ano(filtros), filtros)
        if len(questoes) < quantidade:
            raise EnemInsufficientQuestionsError(
                "Nao existem questoes suficientes para os filtros selecionados."
            )

        if ano is None:
            sorteadas = self._sortear_questoes_distribuidas_por_ano(questoes, quantidade)
        else:
            sorteadas = random.sample(questoes, quantidade)
        simulado = self._salvar_simulado(
            ano=ano,
            disciplina=disciplina,
            tema=tema,
            quantidade=quantidade,
            questoes=sorteadas,
        )
        return {
            "simulado_id": simulado.id,
            "quantidade": len(sorteadas),
            "questoes": sorteadas,
        }

    def filtrar_sem_imagem(self, questao: dict[str, Any]) -> bool:
        return not self._possui_imagem(questao)

    def _buscar_todas_questoes(self, ano: int) -> list[dict[str, Any]]:
        questoes: list[dict[str, Any]] = []
        offset = 0

        while True:
            payload = self._request_questions_page(ano=ano, offset=offset)
            page_questions = payload.get("questions")
            metadata = payload.get("metadata", {})

            if not isinstance(page_questions, list):
                raise EnemAPIError("Resposta inesperada da API ENEM: campo questions ausente.")

            questoes.extend(page_questions)
            has_more = bool(metadata.get("hasMore"))
            if not has_more:
                break

            limit = int(metadata.get("limit") or self.page_size)
            offset = int(metadata.get("offset") or offset) + limit

        return questoes

    def _buscar_questoes_por_ano(self, filtros: FiltrosSimulado) -> list[dict[str, Any]]:
        if filtros.ano is not None:
            return self._buscar_todas_questoes(filtros.ano)

        questoes: list[dict[str, Any]] = []
        anos = self._buscar_anos_disponiveis(filtros.disciplina)
        random.shuffle(anos)

        offsets = {ano: 0 for ano in anos}
        anos_ativos = set(anos)
        quantidade_alvo = max(filtros.quantidade * 2, filtros.quantidade)
        anos_alvo = min(filtros.quantidade, len(anos))

        while anos_ativos:
            for ano in list(anos):
                if ano not in anos_ativos:
                    continue

                has_more = self._adicionar_pagina_de_questoes_do_ano(
                    questoes=questoes,
                    ano=ano,
                    offset=offsets[ano],
                    filtros=filtros,
                )
                offsets[ano] += self.page_size
                if not has_more:
                    anos_ativos.remove(ano)

                questoes_elegiveis = self._questoes_elegiveis(questoes, filtros)
                anos_com_questoes = {questao["ano"] for questao in questoes_elegiveis}
                if len(questoes_elegiveis) >= quantidade_alvo and len(anos_com_questoes) >= anos_alvo:
                    return questoes

            if len(self._questoes_elegiveis(questoes, filtros)) >= quantidade_alvo and len(anos_ativos) <= 1:
                break

        return questoes

    def _adicionar_pagina_de_questoes_do_ano(
        self,
        *,
        questoes: list[dict[str, Any]],
        ano: int,
        offset: int,
        filtros: FiltrosSimulado,
    ) -> bool:
        payload = self._request_questions_page(ano=ano, offset=offset)
        page_questions = payload.get("questions")
        metadata = payload.get("metadata", {})

        if not isinstance(page_questions, list):
            raise EnemAPIError("Resposta inesperada da API ENEM: campo questions ausente.")

        questoes.extend(page_questions)
        return bool(metadata.get("hasMore"))

    def _questoes_elegiveis(
        self,
        questoes: list[dict[str, Any]],
        filtros: FiltrosSimulado,
    ) -> list[dict[str, Any]]:
        return [
            self._normalizar_questao(questao)
            for questao in questoes
            if self._corresponde_aos_filtros(questao, filtros)
            and self.filtrar_sem_imagem(questao)
        ]

    def _buscar_anos_disponiveis(self, disciplina: str) -> list[int]:
        url = f"{self.base_url}/exams"
        try:
            data = self._request_json(url=url, cache_key="exams")
        except requests.Timeout as exc:
            logger.exception("Timeout ao listar provas da API ENEM")
            raise EnemAPIError("Tempo limite excedido ao listar provas da API ENEM.") from exc
        except requests.RequestException as exc:
            response = getattr(exc, "response", None)
            detail = response.text[:300] if response is not None else ""
            logger.exception("Erro ao listar provas da API ENEM", extra={"api_response": detail})
            if detail:
                raise EnemAPIError(f"Nao foi possivel listar provas da API ENEM: {detail}") from exc
            raise EnemAPIError("Nao foi possivel listar provas da API ENEM.") from exc
        except ValueError as exc:
            logger.exception("Resposta nao JSON ao listar provas da API ENEM")
            raise EnemAPIError("Resposta invalida recebida da API ENEM.") from exc

        if not isinstance(data, list):
            raise EnemAPIError("Resposta inesperada da API ENEM ao listar provas.")

        anos = [
            int(exam["year"])
            for exam in data
            if self._prova_possui_disciplina(exam, disciplina)
        ]
        if not anos:
            raise EnemInsufficientQuestionsError(
                "Nao existem provas disponiveis para a disciplina selecionada."
            )
        return anos

    def _prova_possui_disciplina(self, exam: dict[str, Any], disciplina: str) -> bool:
        disciplines = exam.get("disciplines") or []
        return any(
            isinstance(item, dict) and item.get("value") == disciplina
            for item in disciplines
        )

    @classmethod
    def _enforce_rate_limit(cls) -> None:
        elapsed = time.monotonic() - cls._last_global_request_at
        wait = cls._MIN_REQUEST_INTERVAL - elapsed
        if wait > 0:
            time.sleep(wait)

    def _request_questions_page(self, *, ano: int, offset: int) -> dict[str, Any]:
        url = f"{self.base_url}/exams/{ano}/questions"
        params = {"limit": self.page_size, "offset": offset}
        cache_key = f"questions:{ano}:{self.page_size}:{offset}"

        try:
            data = self._request_json(url=url, params=params, cache_key=cache_key)
        except requests.Timeout as exc:
            logger.exception("Timeout ao consultar API ENEM", extra={"ano": ano, "offset": offset})
            raise EnemAPIError("Tempo limite excedido ao consultar a API ENEM.") from exc
        except requests.RequestException as exc:
            response = getattr(exc, "response", None)
            detail = response.text[:300] if response is not None else ""
            logger.exception(
                "Erro ao consultar API ENEM",
                extra={"ano": ano, "offset": offset, "api_response": detail},
            )
            if detail:
                raise EnemAPIError(f"Nao foi possivel consultar a API ENEM: {detail}") from exc
            raise EnemAPIError("Nao foi possivel consultar a API ENEM.") from exc
        except ValueError as exc:
            logger.exception("Resposta nao JSON da API ENEM", extra={"ano": ano, "offset": offset})
            raise EnemAPIError("Resposta invalida recebida da API ENEM.") from exc

        if not isinstance(data, dict):
            raise EnemAPIError("Resposta inesperada da API ENEM.")
        return data

    def _request_json(
        self,
        *,
        url: str,
        params: dict[str, Any] | None = None,
        cache_key: str,
    ) -> Any:
        cached = self._get_cached_response(cache_key)
        if cached is not None:
            return cached

        response: requests.Response | None = None
        for attempt in range(4):
            with self._request_lock:
                self._enforce_rate_limit()
                self.__class__._last_global_request_at = time.monotonic()
                response = self.session.get(url, params=params, timeout=self.timeout)

            if response.status_code != 429:
                response.raise_for_status()
                data = response.json()
                self._set_cached_response(cache_key, data)
                return data

            retry_after = self._retry_after_seconds(response)
            logger.warning("Rate limit da API ENEM; aguardando %.2fs", retry_after)
            time.sleep(retry_after)

        if response is None:
            raise EnemAPIError("Nao foi possivel consultar a API ENEM.")
        response.raise_for_status()
        data = response.json()
        self._set_cached_response(cache_key, data)
        return data

    def _get_cached_response(self, cache_key: str) -> Any | None:
        cached = self._response_cache.get(cache_key)
        if not cached:
            return None

        created_at, data = cached
        if time.monotonic() - created_at > self._cache_ttl_seconds:
            self._response_cache.pop(cache_key, None)
            return None
        return data

    def _set_cached_response(self, cache_key: str, data: Any) -> None:
        self._response_cache[cache_key] = (time.monotonic(), data)

    def _retry_after_seconds(self, response: requests.Response) -> float:
        retry_after = response.headers.get("Retry-After")
        if retry_after:
            try:
                return min(float(retry_after), 3.0)
            except ValueError:
                pass

        try:
            message = response.json().get("error", {}).get("message", "")
        except ValueError:
            message = ""

        match = re.search(r"(\d+)ms", message)
        if match:
            return min(int(match.group(1)) / 1000, 3.0)
        return 2.0

    def _corresponde_aos_filtros(self, questao: dict[str, Any], filtros: FiltrosSimulado) -> bool:
        if filtros.ano is not None and questao.get("year") != filtros.ano:
            return False
        if questao.get("discipline") != filtros.disciplina:
            return False
        if not filtros.tema:
            return True

        termo = filtros.tema.casefold()
        campos_textuais = [
            str(questao.get("title") or ""),
            str(questao.get("context") or ""),
            str(questao.get("alternativesIntroduction") or ""),
        ]
        for alternativa in questao.get("alternatives") or []:
            if isinstance(alternativa, dict):
                campos_textuais.append(str(alternativa.get("text") or ""))

        return termo in " ".join(campos_textuais).casefold()

    def _possui_imagem(self, value: Any, key: str | None = None) -> bool:
        if key and key.lower() in self.media_field_names and self._valor_preenchido(value):
            return True

        if isinstance(value, dict):
            return any(self._possui_imagem(child_value, child_key) for child_key, child_value in value.items())

        if isinstance(value, list):
            return any(self._possui_imagem(item, key) for item in value)

        if isinstance(value, str):
            return bool(
                self.html_img_pattern.search(value)
                or self.markdown_img_pattern.search(value)
                or self.image_url_pattern.search(value)
            )

        return False

    def _valor_preenchido(self, value: Any) -> bool:
        if value is None:
            return False
        if isinstance(value, str):
            return bool(value.strip())
        if isinstance(value, (list, tuple, set, dict)):
            return bool(value)
        return True

    def _normalizar_questao(self, questao: dict[str, Any]) -> dict[str, Any]:
        alternativas = []
        for alternativa in questao.get("alternatives") or []:
            if not isinstance(alternativa, dict):
                continue
            alternativas.append(
                {
                    "letra": alternativa.get("letter"),
                    "texto": alternativa.get("text"),
                    "correta": alternativa.get("isCorrect"),
                }
            )

        return {
            "id": str(questao.get("index")),
            "titulo": questao.get("title") or f"Questao ENEM {questao.get('year')}",
            "enunciado": questao.get("context"),
            "ano": questao.get("year"),
            "disciplina": questao.get("discipline"),
            "alternativas": alternativas,
        }

    def _sortear_questoes_distribuidas_por_ano(
        self,
        questoes: list[dict[str, Any]],
        quantidade: int,
    ) -> list[dict[str, Any]]:
        questoes_por_ano: dict[int, list[dict[str, Any]]] = {}
        for questao in questoes:
            questoes_por_ano.setdefault(int(questao["ano"]), []).append(questao)

        for questoes_do_ano in questoes_por_ano.values():
            random.shuffle(questoes_do_ano)

        anos = list(questoes_por_ano.keys())
        random.shuffle(anos)

        sorteadas: list[dict[str, Any]] = []
        while len(sorteadas) < quantidade and anos:
            for ano in list(anos):
                if len(sorteadas) >= quantidade:
                    break
                if not questoes_por_ano[ano]:
                    anos.remove(ano)
                    continue
                sorteadas.append(questoes_por_ano[ano].pop())

        if len(sorteadas) < quantidade:
            raise EnemInsufficientQuestionsError(
                "Nao existem questoes suficientes para os filtros selecionados."
            )

        random.shuffle(sorteadas)
        return sorteadas

    @transaction.atomic
    def _salvar_simulado(
        self,
        *,
        ano: int | None,
        disciplina: str,
        tema: str,
        quantidade: int,
        questoes: list[dict[str, Any]],
    ) -> Simulado:
        simulado = Simulado.objects.create(
            ano=ano,
            disciplina=disciplina,
            tema=tema,
            quantidade_solicitada=quantidade,
            quantidade_gerada=len(questoes),
        )
        SimuladoQuestao.objects.bulk_create(
            [
                SimuladoQuestao(
                    simulado=simulado,
                    external_id=str(questao["id"]),
                    titulo=str(questao["titulo"]),
                    disciplina=str(questao["disciplina"]),
                    ano=int(questao["ano"]),
                    payload=questao,
                )
                for questao in questoes
            ]
        )
        return simulado
