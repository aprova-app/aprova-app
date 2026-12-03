import json
import random
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.db import connection, transaction
from django.utils import timezone

from .questoes_elegiveis import QUESTOES_COMPLETAS_SQL
from .desempenho import desempenho


class QuestoesInsuficientesError(ValueError):
    pass


def consultar_desafio(usuario_id, simulado_id=None):
    data = timezone.localdate(timezone=ZoneInfo("America/Sao_Paulo"))
    with connection.cursor() as cursor:
        cursor.execute(
            """SELECT d.cd_simulado, d.dt_referencia, r.cd_resultado, r.nr_pontos
               FROM t_desafio_diario d
               LEFT JOIN t_resultado_simulado r ON r.cd_simulado = d.cd_simulado
                 AND r.cd_usuario = d.cd_usuario
               WHERE d.cd_usuario = %s AND """
            + ("d.cd_simulado = %s" if simulado_id is not None else "d.dt_referencia = %s"),
            [usuario_id, simulado_id if simulado_id is not None else data],
        )
        desafio = cursor.fetchone()
    return {
        "id": desafio[0] if desafio else None,
        "reference_date": (desafio[1] if desafio else data).isoformat(),
        "status": ("COMPLETED" if desafio[2] is not None else "IN_PROGRESS") if desafio else "AVAILABLE",
        "question_count": 5,
        "reward_points": 50,
        "points": desafio[3] if desafio and desafio[2] is not None else 0,
    }


def selecionar_questoes(questoes, disciplinas):
    disciplinas = list(dict.fromkeys(disciplinas))[:2]
    if not disciplinas:
        if len(questoes) < 5:
            raise QuestoesInsuficientesError("Nao existem cinco questoes validas para o desafio.")
        return random.sample(questoes, 5)

    quantidades = [5] if len(disciplinas) == 1 else random.sample([3, 2], 2)
    grupos = [[q for q in questoes if q["subject_id"] == materia] for materia in disciplinas]
    # Inverte a divisao se apenas uma das materias comportar tres questoes.
    if len(grupos) == 2 and any(len(grupo) < qtd for grupo, qtd in zip(grupos, quantidades)):
        quantidades.reverse()
    if any(len(grupo) < qtd for grupo, qtd in zip(grupos, quantidades)):
        raise QuestoesInsuficientesError("Nao existem questoes suficientes nas materias do desafio.")
    selecionadas = []
    for grupo, quantidade in zip(grupos, quantidades):
        selecionadas.extend(random.sample(grupo, quantidade))
    random.shuffle(selecionadas)
    return selecionadas


def obter_ou_criar_desafio(usuario_id):
    with transaction.atomic():
        # Serializa a criacao por usuario, inclusive em cliques simultaneos.
        get_user_model().objects.select_for_update().get(pk=usuario_id)
        data = timezone.localdate(timezone=ZoneInfo("America/Sao_Paulo"))
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT cd_simulado FROM t_desafio_diario WHERE cd_usuario = %s AND dt_referencia = %s",
                [usuario_id, data],
            )
            existente = cursor.fetchone()
            if existente:
                return existente[0], False

            disciplinas = [item["subject_id"] for item in desempenho(usuario_id)
                           if item["incorrect_answers"] > 0][:2]
            cursor.execute(
                "SELECT q.cd_questao, q.cd_disciplina FROM t_questao q WHERE TRUE "
                + QUESTOES_COMPLETAS_SQL
            )
            questoes = [{"id": row[0], "subject_id": row[1]} for row in cursor.fetchall()]
            selecionadas = selecionar_questoes(questoes, disciplinas)
            parametros = {
                "kind": "DAILY_CHALLENGE", "question_count": 5,
                "subject_ids": sorted({q["subject_id"] for q in selecionadas}),
                "reference_date": data.isoformat(),
            }
            cursor.execute(
                "INSERT INTO t_simulado (id_usuario, js_parametros) VALUES (%s, %s::jsonb) RETURNING cd_simulado",
                [usuario_id, json.dumps(parametros)],
            )
            simulado_id = cursor.fetchone()[0]
            cursor.executemany(
                "INSERT INTO t_simulado_questao (cd_simulado, cd_questao, nr_ordem) VALUES (%s, %s, %s)",
                [(simulado_id, q["id"], ordem) for ordem, q in enumerate(selecionadas, 1)],
            )
            cursor.execute(
                "INSERT INTO t_desafio_diario (cd_usuario, dt_referencia, cd_simulado) VALUES (%s, %s, %s)",
                [usuario_id, data, simulado_id],
            )
    return simulado_id, True
