from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("enem", "0004_respostas_e_resultados_simulado")]
    operations = [
        migrations.RunSQL(
            """ALTER TABLE t_resultado_simulado
               ADD COLUMN IF NOT EXISTS nr_pontos INTEGER NOT NULL DEFAULT 0
               CHECK (nr_pontos >= 0);
               UPDATE t_resultado_simulado r SET nr_pontos = r.nr_acertos *
                   CASE s.js_parametros ->> 'difficulty_level_id'
                       WHEN '1' THEN 10 WHEN '3' THEN 30 ELSE 20 END
               FROM t_simulado s WHERE s.cd_simulado = r.cd_simulado;""",
            reverse_sql=migrations.RunSQL.noop,
        ),
    ]
