from __future__ import annotations

from django.db import models


class Simulado(models.Model):
    ano = models.PositiveIntegerField(null=True, blank=True)
    disciplina = models.CharField(max_length=64)
    tema = models.CharField(max_length=160, blank=True)
    quantidade_solicitada = models.PositiveIntegerField()
    quantidade_gerada = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Simulado"
        verbose_name_plural = "Simulados"

    def __str__(self) -> str:
        ano = self.ano or "varios anos"
        return f"Simulado ENEM {ano} - {self.disciplina} ({self.quantidade_gerada})"


class SimuladoQuestao(models.Model):
    simulado = models.ForeignKey(
        Simulado,
        related_name="questoes",
        on_delete=models.CASCADE,
    )
    external_id = models.CharField(max_length=40)
    titulo = models.CharField(max_length=255)
    disciplina = models.CharField(max_length=64)
    ano = models.PositiveIntegerField()
    payload = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "Questao do simulado"
        verbose_name_plural = "Questoes do simulado"

    def __str__(self) -> str:
        return self.titulo
