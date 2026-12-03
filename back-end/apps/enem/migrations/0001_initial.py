import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Simulado",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("ano", models.PositiveIntegerField()),
                ("disciplina", models.CharField(max_length=64)),
                ("tema", models.CharField(blank=True, max_length=160)),
                ("quantidade_solicitada", models.PositiveIntegerField()),
                ("quantidade_gerada", models.PositiveIntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "verbose_name": "Simulado",
                "verbose_name_plural": "Simulados",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="SimuladoQuestao",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("external_id", models.CharField(max_length=40)),
                ("titulo", models.CharField(max_length=255)),
                ("disciplina", models.CharField(max_length=64)),
                ("ano", models.PositiveIntegerField()),
                ("payload", models.JSONField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "simulado",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="questoes",
                        to="enem.simulado",
                    ),
                ),
            ],
            options={
                "verbose_name": "Questao do simulado",
                "verbose_name_plural": "Questoes do simulado",
                "ordering": ["id"],
            },
        ),
    ]
