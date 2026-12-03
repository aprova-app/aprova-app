from django.db import connection
from .numeracao import NUMERACAO_SQL


def consultar_dashboard(usuario_id):
    # Uma consulta mantém totais, áreas e histórico no mesmo retrato do banco.
    # Não inclui respostas parciais nem depende do repositório de redação.
    with connection.cursor() as cursor:
        cursor.execute(
            f"""
            WITH numerados AS ({NUMERACAO_SQL}), disciplinas AS (
                SELECT coalesce((to_jsonb(d) ->> 'cd_disciplina')::bigint,
                                row_number() OVER (ORDER BY d.ds_diciplina)) AS subject_id,
                       d.ds_diciplina AS name
                FROM t_disciplina d
            ), concluidos AS (
                SELECT r.cd_simulado AS id, r.cd_usuario, r.nr_respondidas,
                       r.nr_acertos, r.nr_erros, r.vl_percentual,
                       r.dt_finalizacao, s.js_parametros, n.number, anterior.number AS retake_number
                FROM t_resultado_simulado r
                JOIN t_simulado s ON s.cd_simulado = r.cd_simulado
                JOIN numerados n ON n.cd_simulado = s.cd_simulado
                LEFT JOIN numerados anterior ON anterior.cd_simulado::text = s.js_parametros ->> 'retake_of'
                WHERE r.cd_usuario = %s AND s.id_usuario = %s AND s.st_ativo
            ), areas AS (
                SELECT q.cd_disciplina AS subject_id, d.name,
                       count(*) AS answered_questions,
                       count(*) FILTER (WHERE a.in_acertou) AS correct_answers,
                       count(*) FILTER (WHERE NOT a.in_acertou) AS incorrect_answers
                FROM t_resposta a
                JOIN concluidos c ON c.id = a.cd_simulado AND c.cd_usuario = a.cd_usuario
                JOIN t_questao q ON q.cd_questao = a.cd_questao
                JOIN disciplinas d ON d.subject_id = q.cd_disciplina
                GROUP BY q.cd_disciplina, d.name
            ), recentes AS (
                SELECT * FROM concluidos
                ORDER BY dt_finalizacao DESC, id DESC LIMIT 10
            )
            SELECT json_build_object(
                'completed_exams', count(*),
                'answered_questions', coalesce(sum(nr_respondidas), 0),
                'correct_answers', coalesce(sum(nr_acertos), 0),
                'incorrect_answers', coalesce(sum(nr_erros), 0),
                'accuracy_percentage', coalesce(round(
                    100.0 * sum(nr_acertos) / nullif(sum(nr_respondidas), 0), 2), 0),
                'subjects', coalesce((
                    SELECT json_agg(json_build_object(
                        'subject_id', subject_id, 'name', name,
                        'answered_questions', answered_questions,
                        'correct_answers', correct_answers,
                        'incorrect_answers', incorrect_answers,
                        'accuracy_percentage', round(100.0 * correct_answers / answered_questions, 2)
                    ) ORDER BY subject_id) FROM areas
                ), '[]'::json),
                'recent_exams', coalesce((
                    SELECT json_agg(json_build_object(
                        'id', id, 'number', number, 'retake_number', retake_number, 'finished_at', dt_finalizacao,
                        'question_count', nr_respondidas,
                        'correct_answers', nr_acertos, 'incorrect_answers', nr_erros,
                        'accuracy_percentage', vl_percentual,
                        'kind', coalesce(js_parametros ->> 'kind', 'MOCK_EXAM'),
                        'retake_of', js_parametros -> 'retake_of'
                    ) ORDER BY dt_finalizacao DESC, id DESC) FROM recentes
                ), '[]'::json)
            ) FROM concluidos
            """,
            [usuario_id, usuario_id, usuario_id],
        )
        return cursor.fetchone()[0]
