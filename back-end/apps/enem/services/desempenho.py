from django.db import connection


def desempenho(usuario_id):
    with connection.cursor() as cursor:
        cursor.execute(
            """SELECT q.cd_disciplina AS subject_id, count(*) AS answered_questions,
                      count(*) FILTER (WHERE NOT r.in_acertou) AS incorrect_answers
               FROM t_resposta r
               JOIN t_resultado_simulado resultado ON resultado.cd_simulado = r.cd_simulado
                 AND resultado.cd_usuario = r.cd_usuario
               JOIN t_questao q ON q.cd_questao = r.cd_questao
               WHERE r.cd_usuario = %s
               GROUP BY q.cd_disciplina""", [usuario_id]
        )
        colunas = [coluna[0] for coluna in cursor.description]
        dados = [dict(zip(colunas, linha)) for linha in cursor.fetchall()]
        cursor.execute("SELECT row_number() OVER (ORDER BY ds_diciplina), ds_diciplina FROM t_disciplina")
        nomes = dict(cursor.fetchall())
    for item in dados:
        item["name"] = nomes.get(item["subject_id"], "Materia")
        item["error_percentage"] = round(100 * item["incorrect_answers"] / item["answered_questions"], 2)
    dados.sort(key=lambda item: (-item["error_percentage"], -item["answered_questions"], item["subject_id"]))
    return dados
