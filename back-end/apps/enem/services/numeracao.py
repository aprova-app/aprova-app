from django.db import connection


# Inclui provas inativas para que ocultar uma prova nao renumere as seguintes.
NUMERACAO_SQL = """
    SELECT cd_simulado,
           row_number() OVER (ORDER BY cd_simulado) AS number
    FROM t_simulado WHERE id_usuario = %s
"""


def identificacao_simulado(simulado_id, usuario_id):
    with connection.cursor() as cursor:
        cursor.execute(
            f"""WITH numerados AS ({NUMERACAO_SQL})
                SELECT n.number, anterior.number
                FROM t_simulado s JOIN numerados n ON n.cd_simulado = s.cd_simulado
                LEFT JOIN numerados anterior
                  ON anterior.cd_simulado::text = s.js_parametros ->> 'retake_of'
                WHERE s.cd_simulado = %s""",
            [usuario_id, simulado_id],
        )
        registro = cursor.fetchone()
    return {"number": registro[0], "retake_number": registro[1]} if registro else {}
