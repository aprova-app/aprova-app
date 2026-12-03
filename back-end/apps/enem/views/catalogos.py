from __future__ import annotations

import json
import random
import re

from django.db import DatabaseError, connection, transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.enem.services.questoes_elegiveis import QUESTOES_COMPLETAS_SQL
from apps.enem.services.numeracao import identificacao_simulado

from apps.enem.serializers import (
    MockExamCreateSerializer,
    MockExamResponseSerializer,
    MockExamSubmitSerializer,
)

LEGACY_ASSET_URL = "https://tactify.com.br/aprovapp/"
CURRENT_ASSET_URL = "https://enem.dev/"


MINIO_ASSET_ORIGINS = (
    "https://tactify.com.br", "http://tactify.com.br",
    "https://www.tactify.com.br", "http://www.tactify.com.br",
)


# Formulas salvas como arquivo .latex nao abrem em <img>; o texto alternativo ja traz a formula.
LATEX_IMAGE = re.compile(r"!\[([^\]]*)\]\([^)\s]+\.latex\)")


def _normalize_asset_url(value):
    if not isinstance(value, str):
        return None if value is not None else value
    value = LATEX_IMAGE.sub(lambda match: match.group(1), value)
    # Usa o proxy /minio/ do host atual (nginx ou Vite) para as imagens ja cadastradas,
    # evitando conteudo misto em HTTPS e imagens vindas de outro host.
    for origin in MINIO_ASSET_ORIGINS:
        value = value.replace(origin + "/minio/", "/minio/")
    return value.replace(LEGACY_ASSET_URL, CURRENT_ASSET_URL)


def _normalize_alternative_asset(value):
    if not isinstance(value, str):
        return None
    return _normalize_asset_url(value)


def _dictfetchall(cursor):
    columns = [column[0] for column in cursor.description]
    rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
    for row in rows:
        for campo in ("js_parametros", "parameters"):
            if isinstance(row.get(campo), str):
                row[campo] = json.loads(row[campo])
    return rows


def _query(sql, params=None):
    with connection.cursor() as cursor:
        cursor.execute(sql, params or [])
        return _dictfetchall(cursor)


def _empty_response_on_database_error(sql, params=None):
    try:
        return Response(_query(sql, params))
    except DatabaseError:
        return Response([])


def _no_questions_response(question_count=0):
    serializer = MockExamResponseSerializer(
        {
            "id": None,
            "question_count": question_count,
            "status": "NO_QUESTIONS_AVAILABLE",
            "detail": "Nao existem questoes suficientes para os filtros informados.",
        }
    )
    return Response(serializer.data)


def _invalid_filters(filtros):
    checks = {
        "exam_id": (
            "select 1 from t_edicao where cd_prova = %s limit 1",
            [filtros["exam_id"]],
        ),
        "edition_id": (
            "select 1 from t_edicao where cd_prova = %s and nr_edicao = %s limit 1",
            [filtros["exam_id"], filtros["edition_id"]],
        ),
        "language_id": (
            """
            select 1 from (
                select case
                    when ds_idioma = 'espanhol' then 1
                    when ds_idioma = 'ingles' then 2
                    else 3
                end as id
                from t_idioma
            ) languages where id = %s
            """,
            [filtros["language_id"]],
        ),
        "difficulty_level_id": (
            """
            select 1 from (
                select row_number() over (order by vl_score_base, ds_nivel) as id
                from t_nivel_dificuldade
            ) levels where id = %s
            """,
            [filtros["difficulty_level_id"]],
        ),
    }
    invalidos = [field for field, (sql, params) in checks.items() if not _query(sql, params)]
    disciplinas = _query(
        """
        select id from (
            select row_number() over (order by ds_diciplina) as id
            from t_disciplina
        ) subjects where id = any(%s)
        """,
        [filtros["subject_ids"]],
    )
    ids_encontrados = {item["id"] for item in disciplinas}
    if ids_encontrados != set(filtros["subject_ids"]):
        invalidos.append("subject_ids")
    return invalidos


class ExamListAPIView(APIView):
    def get(self, request):
        return _empty_response_on_database_error(
            """
            select distinct
                e.cd_prova as id,
                x.ds_exame as name
            from t_edicao e
            join t_exame x
              on x.ds_exame = concat('ENEM ', e.nr_ano_aplicacao)
            order by e.cd_prova
            """
        )


class ExamEditionListAPIView(APIView):
    def get(self, request, exam_id):
        return _empty_response_on_database_error(
            """
            select
                nr_edicao as id,
                nr_ano_aplicacao::text as name
            from t_edicao
            where cd_prova = %s
            order by nr_ano_aplicacao desc, nr_edicao desc
            """,
            [exam_id],
        )


class SubjectListAPIView(APIView):
    def get(self, request):
        return _empty_response_on_database_error(
            """
            select
                row_number() over (order by ds_diciplina) as id,
                ds_diciplina as name
            from t_disciplina
            order by ds_diciplina
            """
        )


class LanguageListAPIView(APIView):
    def get(self, request):
        return _empty_response_on_database_error(
            """
            select
                case
                    when ds_idioma = 'espanhol' then 1
                    when ds_idioma = 'ingles' then 2
                    else 3
                end as id,
                ds_idioma as name
            from t_idioma
            order by id
            """
        )


class DifficultyLevelListAPIView(APIView):
    def get(self, request):
        return _empty_response_on_database_error(
            """
            select
                row_number() over (order by vl_score_base, ds_nivel) as id,
                ds_nivel as name
            from t_nivel_dificuldade
            order by vl_score_base, ds_nivel
            """
        )


class MockExamCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = MockExamCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        filtros = serializer.validated_data
        from apps.redacao.simulados import exigir_repositorio
        if filtros.get("include_essay"):
            exigir_repositorio()
        if filtros.get("user_id", request.user.id) != request.user.id:
            return Response(
                {"detail": "O usuario informado nao corresponde ao usuario autenticado."},
                status=status.HTTP_403_FORBIDDEN,
            )

        invalidos = _invalid_filters(filtros)
        if invalidos:
            return Response(
                {
                    "detail": "Um ou mais filtros informados nao foram encontrados.",
                    "fields": invalidos,
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        questoes = _query(
            """
            select q.cd_questao, q.cd_disciplina
            from t_questao q
            join t_edicao e on e.cd_prova = q.cd_edicao
            where e.cd_prova = %s
              and e.nr_edicao = %s
              and q.cd_disciplina = any(%s)
              and q.cd_idioma = %s
              and q.cd_nivel_dificuldade = %s
            """ + QUESTOES_COMPLETAS_SQL,
            [
                filtros["exam_id"],
                filtros["edition_id"],
                filtros["subject_ids"],
                filtros["language_id"],
                filtros["difficulty_level_id"],
            ],
        )

        quantidade_solicitada = filtros["question_count"]
        disciplinas = filtros["subject_ids"]
        questoes_por_disciplina = {disciplina_id: [] for disciplina_id in disciplinas}
        for questao in questoes:
            questoes_por_disciplina[questao["cd_disciplina"]].append(questao["cd_questao"])

        quantidades_por_materia = filtros.get("subject_question_counts")
        if quantidades_por_materia:
            quantidades = {
                item["subject_id"]: item["question_count"]
                for item in quantidades_por_materia
            }
            if any(
                len(questoes_por_disciplina[disciplina_id]) < quantidade
                for disciplina_id, quantidade in quantidades.items()
            ):
                return _no_questions_response(len(questoes))

            ids_selecionados = []
            for disciplina_id, quantidade in quantidades.items():
                ids_selecionados.extend(
                    random.sample(questoes_por_disciplina[disciplina_id], quantidade)
                )
        else:
            if quantidade_solicitada < len(disciplinas) or any(
                not questoes_por_disciplina[disciplina_id]
                for disciplina_id in disciplinas
            ):
                return _no_questions_response(len(questoes))

            ids_selecionados = [
                random.choice(questoes_por_disciplina[disciplina_id])
                for disciplina_id in disciplinas
            ]
            candidatos = [
                question_id
                for disciplina_id in disciplinas
                for question_id in questoes_por_disciplina[disciplina_id]
                if question_id not in ids_selecionados
            ]
            quantidade_restante = quantidade_solicitada - len(ids_selecionados)
            if len(candidatos) < quantidade_restante:
                return _no_questions_response(len(questoes))
            ids_selecionados.extend(random.sample(candidatos, quantidade_restante))

        random.shuffle(ids_selecionados)

        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    insert into t_simulado (id_usuario, js_parametros)
                    values (%s, %s::jsonb)
                    returning cd_simulado
                    """,
                    [request.user.id, json.dumps(filtros)],
                )
                simulado_id = cursor.fetchone()[0]
                for ordem, questao_id in enumerate(ids_selecionados, start=1):
                    cursor.execute(
                        """
                        insert into t_simulado_questao (cd_simulado, cd_questao, nr_ordem)
                        values (%s, %s, %s)
                        """,
                        [simulado_id, questao_id, ordem],
                    )

            if filtros.get("include_essay"):
                from apps.redacao.simulados import criar_associada
                criar_associada(simulado_id, request.user.id)

        response_serializer = MockExamResponseSerializer(
            {
                "id": simulado_id,
                **identificacao_simulado(simulado_id, request.user.id),
                "question_count": quantidade_solicitada,
                "status": "CREATED",
            }
        )
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)


class MockExamDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, mock_exam_id):
        simulados = _query(
            """
            select cd_simulado, id_usuario, js_parametros
            from t_simulado
            where cd_simulado = %s and st_ativo = true
            """,
            [mock_exam_id],
        )
        if not simulados:
            return Response({"detail": "Simulado nao encontrado."}, status=status.HTTP_404_NOT_FOUND)
        simulado = simulados[0]
        if simulado["id_usuario"] != request.user.id:
            return Response({"detail": "Acesso negado."}, status=status.HTTP_403_FORBIDDEN)

        questoes = _query(
            """
            select sq.nr_ordem, q.cd_questao as id, q.nr_questao as number,
                   q.tx_enunciado as statement, q.tx_introducao as introduction,
                   q.url_imagem as image_url
            from t_simulado_questao sq
            join t_questao q on q.cd_questao = sq.cd_questao
            where sq.cd_simulado = %s and sq.st_ativo = true
            order by sq.nr_ordem
            """,
            [mock_exam_id],
        )
        if questoes:
            alternativas = _query(
                """
                select cd_alternativa as id, cd_questao, ds_letra as letter,
                       tx_texto as text, url_imagem as image_url
                from t_alternativa
                where cd_questao = any(%s)
                order by cd_questao, nr_ordem
                """,
                [[questao["id"] for questao in questoes]],
            )
            por_questao = {questao["id"]: [] for questao in questoes}
            for alternativa in alternativas:
                alternativa["text"] = _normalize_alternative_asset(alternativa["text"])
                alternativa["image_url"] = _normalize_alternative_asset(alternativa["image_url"])
                por_questao[alternativa.pop("cd_questao")].append(alternativa)
            for questao in questoes:
                questao["statement"] = _normalize_asset_url(questao["statement"])
                questao["introduction"] = _normalize_asset_url(questao["introduction"])
                questao["image_url"] = _normalize_asset_url(questao["image_url"])
                questao["alternatives"] = por_questao[questao["id"]]

        from apps.redacao.simulados import dados_associada
        return Response({
            "id": simulado["cd_simulado"],
            **identificacao_simulado(mock_exam_id, request.user.id),
            **dados_associada(mock_exam_id, request.user.id, simulado["js_parametros"]),
            "question_count": len(questoes),
            "status": "CREATED",
            "parameters": simulado["js_parametros"],
            "questions": questoes,
            "answers": _query(
                "SELECT r.cd_questao AS question_id, r.cd_alternativa AS alternative_id FROM t_resposta r "
                "JOIN t_simulado_questao sq ON sq.cd_simulado = r.cd_simulado AND sq.cd_questao = r.cd_questao "
                "WHERE r.cd_simulado = %s AND r.cd_usuario = %s AND sq.st_ativo",
                [mock_exam_id, request.user.id],
            ),
        })


class MockExamSubmitAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, mock_exam_id):
        serializer = MockExamSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        respostas = serializer.validated_data["answers"]

        with transaction.atomic():
            simulados = _query(
                """
                select cd_simulado, id_usuario, js_parametros
                from t_simulado
                where cd_simulado = %s and st_ativo = true
                for update
                """,
                [mock_exam_id],
            )
            if not simulados:
                return Response(
                    {"detail": "Simulado nao encontrado."},
                    status=status.HTTP_404_NOT_FOUND,
                )
            if simulados[0]["id_usuario"] != request.user.id:
                return Response(
                    {"detail": "Acesso negado."},
                    status=status.HTTP_403_FORBIDDEN,
                )

            if _query(
                "select 1 from t_resultado_simulado where cd_simulado = %s",
                [mock_exam_id],
            ):
                return Response(
                    {"detail": "Este simulado ja foi finalizado."},
                    status=status.HTTP_409_CONFLICT,
                )

            from apps.redacao.simulados import validar_envio, enviar_associada
            envio_redacao = validar_envio(mock_exam_id, request.user.id,
                                          simulados[0]["js_parametros"], serializer.validated_data.get("essay"))

            questoes_simulado = _query(
                """
                select cd_questao
                from t_simulado_questao
                where cd_simulado = %s and st_ativo = true
                order by nr_ordem
                """,
                [mock_exam_id],
            )
            questoes_ids = {questao["cd_questao"] for questao in questoes_simulado}
            respostas_por_questao = {
                resposta["question_id"]: resposta["alternative_id"]
                for resposta in respostas
            }
            if set(respostas_por_questao) != questoes_ids:
                return Response(
                    {"detail": "Informe uma resposta para cada questao do simulado."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            alternativas = _query(
                """
                select a.cd_questao, a.cd_alternativa, a.in_correto
                from t_alternativa a
                join t_simulado_questao sq on sq.cd_questao = a.cd_questao
                where sq.cd_simulado = %s and sq.st_ativo = true
                """,
                [mock_exam_id],
            )
            alternativas_validas = {
                (alternativa["cd_questao"], alternativa["cd_alternativa"]): alternativa
                for alternativa in alternativas
            }
            escolhas_invalidas = [
                question_id
                for question_id, alternative_id in respostas_por_questao.items()
                if (question_id, alternative_id) not in alternativas_validas
            ]
            if escolhas_invalidas:
                return Response(
                    {
                        "detail": "Uma ou mais alternativas nao pertencem as questoes informadas.",
                        "question_ids": escolhas_invalidas,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            respostas_corrigidas = [
                (
                    request.user.id,
                    mock_exam_id,
                    question_id,
                    alternative_id,
                    alternativas_validas[(question_id, alternative_id)]["in_correto"],
                )
                for question_id, alternative_id in respostas_por_questao.items()
            ]
            total_questoes = len(questoes_ids)
            total_acertos = sum(resposta[4] for resposta in respostas_corrigidas)
            total_erros = total_questoes - total_acertos
            percentual = round((total_acertos / total_questoes) * 100, 2)
            from .pratica import pontuacao

            parametros = simulados[0]["js_parametros"]
            if parametros.get("kind") == "DAILY_CHALLENGE":
                pontos = 0 if parametros.get("retake_of") else 50
            elif parametros.get("kind") == "PRACTICE":
                niveis = {q["cd_questao"]: q["cd_nivel_dificuldade"] for q in _query(
                    "SELECT cd_questao, cd_nivel_dificuldade FROM t_questao WHERE cd_questao = any(%s)",
                    [list(questoes_ids)],
                )}
                pontos = sum(pontuacao(1, niveis[r[2]]) for r in respostas_corrigidas if r[4])
            else:
                pontos = pontuacao(total_acertos, parametros.get("difficulty_level_id"))

            with connection.cursor() as cursor:
                cursor.executemany(
                    """
                    insert into t_resposta (
                        cd_usuario, cd_simulado, cd_questao, cd_alternativa, in_acertou
                    ) values (%s, %s, %s, %s, %s)
                    ON CONFLICT (cd_usuario, cd_simulado, cd_questao)
                    DO UPDATE SET cd_alternativa = EXCLUDED.cd_alternativa,
                                  in_acertou = EXCLUDED.in_acertou,
                                  dt_resposta = CURRENT_TIMESTAMP
                    """,
                    respostas_corrigidas,
                )
                cursor.execute(
                    """
                    insert into t_resultado_simulado (
                        cd_simulado, cd_usuario, nr_questoes, nr_respondidas,
                        nr_acertos, nr_erros, vl_percentual, nr_pontos
                    ) values (%s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    [
                        mock_exam_id,
                        request.user.id,
                        total_questoes,
                        total_questoes,
                        total_acertos,
                        total_erros,
                        percentual,
                        pontos,
                    ],
                )

            enviar_associada(envio_redacao, mock_exam_id, request.user.id)

        return Response(
            {
                "id": mock_exam_id,
                **identificacao_simulado(mock_exam_id, request.user.id),
                "status": "COMPLETED",
                "total_questions": total_questoes,
                "correct_answers": total_acertos,
                "incorrect_answers": total_erros,
                "score_percentage": percentual,
                "points": pontos,
            },
            status=status.HTTP_201_CREATED,
        )


class MockExamResultAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, mock_exam_id):
        simulados = _query(
            """
            select cd_simulado, id_usuario, js_parametros
            from t_simulado
            where cd_simulado = %s and st_ativo = true
            """,
            [mock_exam_id],
        )
        if not simulados:
            return Response(
                {"detail": "Simulado nao encontrado."},
                status=status.HTTP_404_NOT_FOUND,
            )
        if simulados[0]["id_usuario"] != request.user.id:
            return Response(
                {"detail": "Acesso negado."},
                status=status.HTTP_403_FORBIDDEN,
            )

        resultados = _query(
            """
            select nr_questoes, nr_respondidas, nr_acertos, nr_erros,
                   vl_percentual, dt_finalizacao, nr_pontos
            from t_resultado_simulado
            where cd_simulado = %s and cd_usuario = %s
            """,
            [mock_exam_id, request.user.id],
        )
        if not resultados:
            return Response(
                {"detail": "Este simulado ainda nao foi finalizado."},
                status=status.HTTP_404_NOT_FOUND,
            )

        respostas = _query(
            """
            select sq.nr_ordem, r.cd_questao as question_id,
                   r.cd_alternativa as selected_alternative_id,
                   r.in_acertou as is_correct,
                   correta.cd_alternativa as correct_alternative_id
            from t_resposta r
            join t_simulado_questao sq
              on sq.cd_simulado = r.cd_simulado
             and sq.cd_questao = r.cd_questao
            join t_alternativa correta
              on correta.cd_questao = r.cd_questao
             and correta.in_correto = true
            where r.cd_simulado = %s and r.cd_usuario = %s
            order by sq.nr_ordem
            """,
            [mock_exam_id, request.user.id],
        )
        resultado = resultados[0]
        from apps.redacao.simulados import dados_associada
        redacao = dados_associada(mock_exam_id, request.user.id, simulados[0]["js_parametros"])
        pontos_redacao = (redacao.get("essay") or {}).get("points") or 0
        return Response(
            {
                "id": mock_exam_id,
                **identificacao_simulado(mock_exam_id, request.user.id),
                **redacao,
                "objective_points": resultado["nr_pontos"],
                "essay_points": pontos_redacao,
                "total_points": resultado["nr_pontos"] + pontos_redacao,
                "status": "COMPLETED",
                "total_questions": resultado["nr_questoes"],
                "answered_questions": resultado["nr_respondidas"],
                "correct_answers": resultado["nr_acertos"],
                "incorrect_answers": resultado["nr_erros"],
                "score_percentage": float(resultado["vl_percentual"]),
                "finished_at": resultado["dt_finalizacao"],
                "points": resultado["nr_pontos"],
                "answers": respostas,
            }
        )
