from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("enem", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="simulado",
            name="ano",
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
    ]
