from django.contrib import admin

from apps.enem.models import Simulado, SimuladoQuestao


class SimuladoQuestaoInline(admin.TabularInline):
    model = SimuladoQuestao
    extra = 0
    readonly_fields = ["external_id", "titulo", "disciplina", "ano", "created_at"]


@admin.register(Simulado)
class SimuladoAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "ano",
        "disciplina",
        "tema",
        "quantidade_solicitada",
        "quantidade_gerada",
        "created_at",
    ]
    list_filter = ["ano", "disciplina", "created_at"]
    search_fields = ["tema", "disciplina"]
    inlines = [SimuladoQuestaoInline]


@admin.register(SimuladoQuestao)
class SimuladoQuestaoAdmin(admin.ModelAdmin):
    list_display = ["id", "simulado", "external_id", "titulo", "disciplina", "ano"]
    list_filter = ["ano", "disciplina"]
    search_fields = ["titulo", "external_id"]
