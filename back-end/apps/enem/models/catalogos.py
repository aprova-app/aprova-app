from __future__ import annotations

from django.db import models


class Exame(models.Model):
    cd_exame = models.IntegerField(primary_key=True, db_column="cd_exame")
    ds_exame = models.TextField(db_column="ds_exame")
    dt_cadastro = models.DateTimeField(db_column="dt_cadastro")
    dt_atualizacao = models.DateTimeField(db_column="dt_atualizacao")
    st_ativo = models.BooleanField(db_column="st_ativo")

    class Meta:
        managed = False
        db_table = "t_exame"
        ordering = ["ds_exame"]

    def __str__(self) -> str:
        return self.ds_exame


class Edicao(models.Model):
    cd_edicao = models.IntegerField(primary_key=True, db_column="cd_edicao")
    exame = models.ForeignKey(
        Exame,
        db_column="cd_prova",
        on_delete=models.DO_NOTHING,
        related_name="edicoes",
    )
    nr_ano_aplicacao = models.IntegerField(db_column="nr_ano_aplicacao")
    nr_edicao = models.IntegerField(db_column="nr_edicao")
    dt_cadastro = models.DateTimeField(db_column="dt_cadastro")
    dt_atualizacao = models.DateTimeField(db_column="dt_atualizacao")
    st_ativo = models.BooleanField(db_column="st_ativo")

    class Meta:
        managed = False
        db_table = "t_edicao"
        ordering = ["-nr_ano_aplicacao", "-nr_edicao"]

    def __str__(self) -> str:
        return f"{self.nr_ano_aplicacao}"


class Disciplina(models.Model):
    cd_disciplina = models.IntegerField(primary_key=True, db_column="cd_disciplina")
    ds_disciplina = models.TextField(db_column="ds_diciplina")
    dt_cadastro = models.DateTimeField(db_column="dt_cadastro")
    dt_atualizacao = models.DateTimeField(db_column="dt_atualizacao")
    st_ativo = models.BooleanField(db_column="st_ativo")

    class Meta:
        managed = False
        db_table = "t_disciplina"
        ordering = ["ds_disciplina"]

    def __str__(self) -> str:
        return self.ds_disciplina


class Idioma(models.Model):
    cd_idioma = models.IntegerField(primary_key=True, db_column="cd_idioma")
    ds_idioma = models.TextField(db_column="ds_idioma")
    dt_cadastro = models.DateTimeField(db_column="dt_cadastro")
    dt_atualizacao = models.DateTimeField(db_column="dt_atualizacao")
    st_ativo = models.BooleanField(db_column="st_ativo")

    class Meta:
        managed = False
        db_table = "t_idioma"
        ordering = ["ds_idioma"]

    def __str__(self) -> str:
        return self.ds_idioma


class NivelDificuldade(models.Model):
    cd_nivel = models.IntegerField(primary_key=True, db_column="cd_nivel")
    ds_nivel = models.TextField(db_column="ds_nivel")
    vl_score_base = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        db_column="vl_score_base",
    )
    dt_cadastro = models.DateTimeField(db_column="dt_cadastro")
    dt_atualizacao = models.DateTimeField(db_column="dt_atualizacao")
    st_ativo = models.BooleanField(db_column="st_ativo")

    class Meta:
        managed = False
        db_table = "t_nivel_dificuldade"
        ordering = ["vl_score_base", "ds_nivel"]

    def __str__(self) -> str:
        return self.ds_nivel


class Questao(models.Model):
    cd_questao = models.IntegerField(primary_key=True, db_column="cd_questao")
    edicao = models.ForeignKey(
        Edicao,
        db_column="cd_edicao",
        on_delete=models.DO_NOTHING,
        related_name="questoes",
    )
    disciplina = models.ForeignKey(
        Disciplina,
        db_column="cd_disciplina",
        on_delete=models.DO_NOTHING,
        related_name="questoes",
    )
    nivel_dificuldade = models.ForeignKey(
        NivelDificuldade,
        db_column="cd_nivel_dificuldade",
        on_delete=models.DO_NOTHING,
        related_name="questoes",
    )
    idioma = models.ForeignKey(
        Idioma,
        db_column="cd_idioma",
        on_delete=models.DO_NOTHING,
        related_name="questoes",
        blank=True,
        null=True,
    )
    nr_questao = models.IntegerField(db_column="nr_questao")
    tx_enunciado = models.TextField(db_column="tx_enunciado")
    tx_introducao = models.TextField(db_column="tx_introducao", blank=True, null=True)
    url_imagem = models.TextField(db_column="url_imagem", blank=True, null=True)
    vl_score_dificuldade = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        db_column="vl_score_dificuldade",
    )
    dt_cadastro = models.DateTimeField(db_column="dt_cadastro")
    dt_atualizacao = models.DateTimeField(db_column="dt_atualizacao")
    st_ativo = models.BooleanField(db_column="st_ativo")

    class Meta:
        managed = False
        db_table = "t_questao"
        ordering = ["nr_questao"]

    def __str__(self) -> str:
        return f"Questao {self.nr_questao}"


class SimuladoBanco(models.Model):
    cd_simulado = models.AutoField(primary_key=True, db_column="cd_simulado")
    id_usuario = models.IntegerField(db_column="id_usuario")
    tx_comentario = models.TextField(db_column="tx_comentario", blank=True, null=True)
    in_privado = models.BooleanField(db_column="in_privado", default=True)
    js_parametros = models.JSONField(db_column="js_parametros")
    dt_cadastro = models.DateTimeField(db_column="dt_cadastro")
    dt_atualizacao = models.DateTimeField(db_column="dt_atualizacao")
    st_ativo = models.BooleanField(db_column="st_ativo")

    class Meta:
        managed = False
        db_table = "t_simulado"

    def __str__(self) -> str:
        return f"Simulado {self.cd_simulado}"


class SimuladoQuestaoBanco(models.Model):
    simulado = models.ForeignKey(
        SimuladoBanco,
        db_column="cd_simulado",
        on_delete=models.DO_NOTHING,
        related_name="questoes_relacionadas",
        primary_key=True,
    )
    questao = models.ForeignKey(
        Questao,
        db_column="cd_questao",
        on_delete=models.DO_NOTHING,
        related_name="simulados_relacionados",
    )
    st_ativo = models.BooleanField(db_column="st_ativo", default=True)
    nr_ordem = models.IntegerField(db_column="nr_ordem")

    class Meta:
        managed = False
        db_table = "t_simulado_questao"
        unique_together = [["simulado", "nr_ordem"]]

    def __str__(self) -> str:
        return f"{self.simulado_id} - {self.questao_id}"


class RespostaSimuladoBanco(models.Model):
    cd_resposta = models.BigAutoField(primary_key=True, db_column="cd_resposta")
    cd_usuario = models.BigIntegerField(db_column="cd_usuario")
    cd_simulado = models.BigIntegerField(db_column="cd_simulado")
    cd_questao = models.BigIntegerField(db_column="cd_questao")
    cd_alternativa = models.BigIntegerField(db_column="cd_alternativa")
    dt_resposta = models.DateTimeField(db_column="dt_resposta")
    in_acertou = models.BooleanField(db_column="in_acertou")

    class Meta:
        managed = False
        db_table = "t_resposta"


class ResultadoSimuladoBanco(models.Model):
    cd_resultado = models.BigAutoField(primary_key=True, db_column="cd_resultado")
    cd_simulado = models.BigIntegerField(unique=True, db_column="cd_simulado")
    cd_usuario = models.BigIntegerField(db_column="cd_usuario")
    nr_questoes = models.IntegerField(db_column="nr_questoes")
    nr_respondidas = models.IntegerField(db_column="nr_respondidas")
    nr_acertos = models.IntegerField(db_column="nr_acertos")
    nr_erros = models.IntegerField(db_column="nr_erros")
    vl_percentual = models.DecimalField(max_digits=5, decimal_places=2, db_column="vl_percentual")
    nr_pontos = models.IntegerField(db_column="nr_pontos")
    dt_finalizacao = models.DateTimeField(db_column="dt_finalizacao")

    class Meta:
        managed = False
        db_table = "t_resultado_simulado"
