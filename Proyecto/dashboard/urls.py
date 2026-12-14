from django.urls import path

from . import views


app_name = "dashboard"

urlpatterns = [
    path("", views.overview, name="overview"),
    path("alumnos/", views.student_list, name="students"),
    path("alumnos/nuevo/", views.student_form, name="student_create"),
    path("alumnos/<int:pk>/editar/", views.student_form, name="student_update"),
    path("representantes/", views.representative_list, name="representatives"),
    path("representantes/nuevo/", views.representative_form, name="representative_create"),
    path(
        "representantes/<int:pk>/editar/",
        views.representative_form,
        name="representative_update",
    ),
    path("docentes/", views.teacher_list, name="teachers"),
    path("docentes/nuevo/", views.teacher_form, name="teacher_create"),
    path("docentes/<int:pk>/editar/", views.teacher_form, name="teacher_update"),
    path("secciones/", views.section_list, name="sections"),
    path("secciones/nueva/", views.section_form, name="section_create"),
    path("secciones/<int:pk>/editar/", views.section_form, name="section_update"),
    path("asistencia/", views.attendance, name="attendance"),
    path("exportar/", views.export_report, name="export"),
]
