from django.contrib import admin

from .models import AttendanceRecord, Course, Representative, Section, Student, Teacher


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "section_count",
        "enrolled_students",
        "attendance",
        "approval",
        "average_grade",
    )
    list_editable = ("section_count", "enrolled_students", "attendance", "approval", "average_grade")
    search_fields = ("name",)


@admin.register(Representative)
class RepresentativeAdmin(admin.ModelAdmin):
    list_display = ("cedula_representante", "nombre_apellido", "parentesco", "sexo")
    search_fields = ("nombre_apellido", "cedula_representante")


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ("cedula_docente", "nombre_apellido", "es_especialista", "especialidad", "estado")
    list_filter = ("estado", "es_especialista")
    search_fields = ("nombre_apellido", "cedula_docente")


@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):
    list_display = ("grado", "seccion", "docente", "turno", "ano_escolar")
    list_filter = ("grado", "turno", "ano_escolar")
    search_fields = ("grado", "seccion", "docente__nombre_apellido")


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("cod_alumno", "nombre", "apellido", "seccion", "estado")
    list_filter = ("estado", "seccion__grado", "seccion__ano_escolar")
    search_fields = ("nombre", "apellido", "cedula", "cedula_escolar")
    list_select_related = ("seccion", "representante")


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ("fecha", "alumno", "seccion", "presente")
    list_filter = ("fecha", "seccion", "presente")
    search_fields = ("alumno__nombre", "alumno__apellido")
    list_select_related = ("alumno", "seccion")
