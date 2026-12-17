from django.core.management.base import BaseCommand

from dashboard.models import Course


class Command(BaseCommand):
    help = "Carga cursos de ejemplo para explorar el panel."

    def handle(self, *args, **options):
        examples = [
            ("1.º de primaria", 4, 114, 98.0, 94.0, 8.0),
            ("2.º de primaria", 4, 114, 95.0, 91.0, 7.8),
            ("3.º de primaria", 4, 114, 94.0, 90.0, 7.7),
            ("4.º de primaria", 4, 114, 93.4, 87.0, 7.4),
            ("5.º de primaria", 4, 114, 90.0, 80.0, 6.8),
            ("6.º de primaria", 4, 114, 86.0, 74.0, 6.1),
        ]
        for name, sections, students, attendance, approval, grade in examples:
            Course.objects.update_or_create(
                name=name,
                defaults={
                    "section_count": sections,
                    "enrolled_students": students,
                    "attendance": attendance,
                    "approval": approval,
                    "average_grade": grade,
                },
            )
        self.stdout.write(self.style.SUCCESS("Se cargaron 6 cursos de ejemplo."))
