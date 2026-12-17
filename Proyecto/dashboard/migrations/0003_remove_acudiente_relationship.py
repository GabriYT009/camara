from django.db import migrations, models


def convert_guardian_to_other(apps, schema_editor):
    Representative = apps.get_model("dashboard", "Representative")
    Representative.objects.filter(parentesco="A").update(parentesco="O")


class Migration(migrations.Migration):

    dependencies = [
        ("dashboard", "0002_representative_section_teacher_student_and_more"),
    ]

    operations = [
        migrations.RunPython(convert_guardian_to_other, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="representative",
            name="parentesco",
            field=models.CharField(
                blank=True,
                choices=[("P", "Padre"), ("M", "Madre"), ("O", "Otro")],
                max_length=1,
                null=True,
                verbose_name="parentesco",
            ),
        ),
    ]
