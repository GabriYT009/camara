from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import AttendanceRecord, Course, Representative, Section, Student, Teacher


class DashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        user_model = get_user_model()
        cls.user = user_model.objects.create_user(
            username="direccion",
            password="test-password",
            is_staff=True,
        )
        cls.teacher = Teacher.objects.create(
            cedula_docente=111,
            nombre_apellido="María Pérez",
        )
        cls.representative = Representative.objects.create(
            cedula_representante=222,
            nombre_apellido="Luis Gómez",
        )
        cls.section = Section.objects.create(
            grado="1.º",
            seccion="A",
            docente=cls.teacher,
            turno=Section.Shift.MORNING,
            ano_escolar="2026-2027",
        )
        cls.student = Student.objects.create(
            nombre="Ana",
            apellido="Gómez",
            fecha_nacimiento=date(2018, 1, 10),
            fecha_ingreso=date(2025, 9, 1),
            representante=cls.representative,
            seccion=cls.section,
            sexo=Student.Sex.FEMALE,
            lugar_nacimiento="Santo Domingo",
        )
        cls.other_student = Student.objects.create(
            nombre="Carlos",
            apellido="Gómez",
            fecha_nacimiento=date(2018, 3, 5),
            fecha_ingreso=date(2025, 9, 1),
            representante=cls.representative,
            seccion=cls.section,
            sexo=Student.Sex.MALE,
            lugar_nacimiento="Santo Domingo",
        )
        Course.objects.create(
            name="1.º de primaria",
            section_count=4,
            enrolled_students=114,
            attendance=98,
            approval=94,
            average_grade=8,
        )
        Course.objects.create(
            name="6.º de primaria",
            section_count=4,
            enrolled_students=114,
            attendance=86,
            approval=74,
            average_grade=6.1,
        )

    def setUp(self):
        self.client.force_login(self.user)

    def test_dashboard_uses_school_records(self):
        response = self.client.get(reverse("dashboard:overview"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["active_students"], 2)
        self.assertEqual(response.context["section_count"], 1)
        self.assertContains(response, "Una mirada a tu escuela")
        self.assertContains(response, "Detalle por sección")
        self.assertContains(response, "Sin datos")

    def test_dashboard_calculates_attendance_from_real_records(self):
        today = timezone.localdate()
        AttendanceRecord.objects.create(
            fecha=today,
            seccion=self.section,
            alumno=self.student,
            presente=True,
        )
        AttendanceRecord.objects.create(
            fecha=today,
            seccion=self.section,
            alumno=self.other_student,
            presente=False,
        )

        response = self.client.get(reverse("dashboard:overview"))

        self.assertEqual(response.context["period_recorded"], 2)
        self.assertEqual(response.context["period_present"], 1)
        self.assertEqual(response.context["period_attendance"], 50.0)
        section = response.context["section_stats"][0]
        self.assertEqual(section["active_students"], 2)
        self.assertEqual(section["attendance_percentage"], 50.0)
        self.assertEqual(response.context["attendance_month_values"][-1], 50.0)
        self.assertContains(response, "50,0%")

    def test_staff_login_is_required_for_student_records(self):
        self.client.logout()

        response = self.client.get(reverse("dashboard:students"))

        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

    def test_student_list_shows_real_students(self):
        response = self.client.get(reverse("dashboard:students"), {"q": "Ana"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ana Gómez")
        self.assertNotContains(response, "Carlos Gómez")

    def test_management_pages_render(self):
        routes = (
            "dashboard:representatives",
            "dashboard:teachers",
            "dashboard:sections",
            "dashboard:student_create",
            "dashboard:representative_create",
            "dashboard:teacher_create",
            "dashboard:section_create",
            "dashboard:attendance",
        )
        for route in routes:
            with self.subTest(route=route):
                self.assertEqual(self.client.get(reverse(route)).status_code, 200)

    def test_teacher_form_creates_and_updates_a_teacher(self):
        create_response = self.client.post(
            reverse("dashboard:teacher_create"),
            {
                "cedula_docente": 333,
                "nombre_apellido": "Rosa Méndez",
                "estado": "on",
            },
        )
        self.assertRedirects(create_response, reverse("dashboard:teachers"))
        teacher = Teacher.objects.get(pk=333)

        update_response = self.client.post(
            reverse("dashboard:teacher_update", args=[teacher.pk]),
            {
                "cedula_docente": 444,
                "nombre_apellido": "Rosa Méndez García",
                "estado": "on",
            },
        )

        self.assertRedirects(update_response, reverse("dashboard:teachers"))
        teacher.refresh_from_db()
        self.assertEqual(teacher.cedula_docente, 333)
        self.assertEqual(teacher.nombre_apellido, "Rosa Méndez García")

    def test_student_form_creates_a_real_student(self):
        response = self.client.post(
            reverse("dashboard:student_create"),
            {
                "nombre": "Elena",
                "apellido": "Santos",
                "cedula": "",
                "cedula_escolar": "",
                "fecha_nacimiento": "2018-06-15",
                "fecha_ingreso": "2026-09-01",
                "fecha_egreso": "",
                "estado": "on",
                "representante": self.representative.pk,
                "seccion": self.section.pk,
                "sexo": Student.Sex.FEMALE,
                "lugar_nacimiento": "Santo Domingo",
            },
        )

        self.assertRedirects(response, reverse("dashboard:students"))
        self.assertTrue(Student.objects.filter(nombre="Elena", apellido="Santos").exists())

    def test_attendance_saves_each_students_status_and_updates_existing_day(self):
        attendance_url = reverse("dashboard:attendance")
        page = self.client.get(
            attendance_url,
            {"section": self.section.pk, "date": "2026-09-10"},
        )
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Ana Gómez")

        payload = {
            "section": self.section.pk,
            "date": "2026-09-10",
            "present_students": [self.student.pk],
        }

        response = self.client.post(attendance_url, payload)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(AttendanceRecord.objects.count(), 2)
        self.assertTrue(
            AttendanceRecord.objects.get(alumno=self.student).presente
        )
        self.assertFalse(
            AttendanceRecord.objects.get(alumno=self.other_student).presente
        )

        payload["present_students"] = [self.student.pk, self.other_student.pk]
        self.client.post(attendance_url, payload)

        self.assertEqual(AttendanceRecord.objects.count(), 2)
        self.assertTrue(
            AttendanceRecord.objects.get(alumno=self.other_student).presente
        )

    def test_export_respects_alert_filter(self):
        response = self.client.get(reverse("dashboard:export"), {"alertas": "1"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "6.º de primaria")
        self.assertNotContains(response, "1.º de primaria")
