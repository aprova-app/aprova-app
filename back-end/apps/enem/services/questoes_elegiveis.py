# O alias q e usado nas consultas de geracao e pratica.
QUESTOES_COMPLETAS_SQL = """
    AND (SELECT count(*) FROM t_alternativa a WHERE a.cd_questao = q.cd_questao) >= 2
    AND (SELECT count(*) FROM t_alternativa a
         WHERE a.cd_questao = q.cd_questao AND a.in_correto) = 1
    AND NOT EXISTS (
        SELECT 1 FROM t_alternativa a WHERE a.cd_questao = q.cd_questao
          AND (nullif(btrim(a.tx_texto), '') IS NULL OR btrim(a.tx_texto) = '-')
          AND nullif(btrim(a.url_imagem), '') IS NULL
    )
"""
