import csv
from datetime import date

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.db.models import Count, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from .forms import (
    AttendanceMarkingForm,
    RepresentativeForm,
    SectionForm,
    SpecialistTeacherForm,
    StudentForm,
    TeacherForm,
)
from .models import AttendanceRecord, Course, Representative, Section, Student, Teacher

MONTH_LABELS = ("Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic")


def _filtered_courses(request):
    courses = Course.objects.all()
    selected_course = request.GET.get("curso", "")
    only_alerts = request.GET.get("alertas") == "1"

    if selected_course:
        courses = courses.filter(pk=selected_course)
    if only_alerts:
        courses = courses.filter(Q(attendance__lt=92) | Q(approval__lt=85))
    return courses, selected_course, only_alerts


@staff_member_required(login_url="login")
def overview(request):
    today = timezone.localdate()
    month_index = today.year * 12 + today.month - 1
    month_periods = [
        date((month_index - offset) // 12, (month_index - offset) % 12 + 1, 1)
        for offset in range(6, -1, -1)
    ]
    month_start = month_periods[-1]

    month_rows = (
        AttendanceRecord.objects.filter(
            fecha__gte=month_periods[0],
            fecha__lte=today,
        )
        .values("fecha__year", "fecha__month")
        .annotate(
            recorded=Count("pk"),
            present=Count("pk", filter=Q(presente=True)),
        )
        .order_by()
    )
    attendance_by_month = {
        (row["fecha__year"], row["fecha__month"]): row for row in month_rows
    }
    attendance_month_values = []
    attendance_month_labels = []
    for month in month_periods:
        row = attendance_by_month.get((month.year, month.month))
        percentage = (
            round(row["present"] * 100 / row["recorded"], 1)
            if row and row["recorded"]
            else None
        )
        attendance_month_values.append(percentage)
        attendance_month_labels.append(MONTH_LABELS[month.month - 1])

    sections = Section.objects.select_related("docente").annotate(
        active_students=Count("alumnos", filter=Q(alumnos__estado=True), distinct=True),
        recorded_attendance=Count(
            "asistencias",
            filter=Q(asistencias__fecha__gte=month_start, asistencias__fecha__lte=today),
            distinct=True,
        ),
        present_attendance=Count(
            "asistencias",
            filter=Q(
                asistencias__fecha__gte=month_start,
                asistencias__fecha__lte=today,
                asistencias__presente=True,
            ),
            distinct=True,
        ),
    )
    section_stats = []
    for section in sections:
        attendance_percentage = (
            round(section.present_attendance * 100 / section.recorded_attendance, 1)
            if section.recorded_attendance
            else None
        )
        section_stats.append(
            {
                "section": section,
                "active_students": section.active_students,
                "recorded_attendance": section.recorded_attendance,
                "attendance_percentage": attendance_percentage,
                "bar_percentage": attendance_percentage or 0,
                "has_attendance": attendance_percentage is not None,
            }
        )

    period_row = attendance_by_month.get((today.year, today.month), {})
    period_recorded = period_row.get("recorded", 0)
    period_present = period_row.get("present", 0)
    context = {
        "active_students": Student.objects.filter(estado=True).count(),
        "section_count": len(section_stats),
        "representative_count": Representative.objects.count(),
        "period_recorded": period_recorded,
        "period_present": period_present,
        "period_attendance": round(period_present * 100 / period_recorded, 1) if period_recorded else None,
        "has_period_attendance": period_recorded > 0,
        "month_label": MONTH_LABELS[today.month - 1],
        "month_year": today.year,
        "attendance_month_values": attendance_month_values,
        "attendance_month_labels": attendance_month_labels,
        "has_attendance_history": any(value is not None for value in attendance_month_values),
        "section_stats": section_stats,
        "recent_students": Student.objects.select_related("seccion").order_by("-cod_alumno")[:8],
    }
    return render(request, "dashboard/home.html", context)


@staff_member_required(login_url="login")
def student_list(request):
    query = request.GET.get("q", "").strip()
    students = Student.objects.select_related("seccion", "representante")
    if query:
        search = Q(nombre__icontains=query) | Q(apellido__icontains=query)
        if query.isdecimal():
            search |= (
                Q(cedula=int(query))
                | Q(cedula_escolar=int(query))
                | Q(representante__cedula_representante=int(query))
            )
        students = students.filter(search)
    return render(
        request,
        "dashboard/students.html",
        {"students": students, "query": query},
    )


@staff_member_required(login_url="login")
def student_form(request, pk=None):
    student = get_object_or_404(Student, pk=pk) if pk is not None else None
    form = StudentForm(
        request.POST if request.method == "POST" else None,
        instance=student,
    )
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            form.save()
        messages.success(request, "Los datos del alumno se guardaron correctamente.")
        return redirect("dashboard:students")
    return render(
        request,
        "dashboard/record_form.html",
        {
            "form": form,
            "form_title": "Editar alumno" if student else "Registrar alumno",
            "cancel_url": reverse("dashboard:students"),
            "is_student_form": True,
        },
    )


@staff_member_required(login_url="login")
def representative_lookup(request):
    cedula = request.GET.get("cedula", "").strip()
    if not cedula.isascii() or not cedula.isdigit() or len(cedula) > 8:
        return JsonResponse(
            {"error": "Ingresa una cédula válida de hasta 8 números."},
            status=400,
        )

    representative = Representative.objects.filter(pk=int(cedula)).first()
    if representative is None:
        return JsonResponse({"found": False})

    return JsonResponse(
        {
            "found": True,
            "nombre_apellido": representative.nombre_apellido,
            "direccion": representative.direccion or "",
            "sexo_representante": representative.sexo or "",
            "parentesco": representative.parentesco or "",
        }
    )


@staff_member_required(login_url="login")
def representative_list(request):
    representatives = Representative.objects.annotate(student_count=Count("alumnos"))
    return render(
        request,
        "dashboard/representatives.html",
        {"representatives": representatives},
    )


@staff_member_required(login_url="login")
def representative_form(request, pk=None):
    representative = (
        get_object_or_404(Representative, pk=pk) if pk is not None else None
    )
    form = RepresentativeForm(
        request.POST if request.method == "POST" else None,
        instance=representative,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Los datos del representante se guardaron correctamente.")
        return redirect("dashboard:representatives")
    return render(
        request,
        "dashboard/record_form.html",
        {
            "form": form,
            "form_title": "Editar representante" if representative else "Registrar representante",
            "cancel_url": reverse("dashboard:representatives"),
        },
    )


@staff_member_required(login_url="login")
def teacher_list(request):
    teachers = Teacher.objects.annotate(section_count=Count("secciones"))
    return render(request, "dashboard/teachers.html", {"teachers": teachers})


@staff_member_required(login_url="login")
def teacher_form(request, pk=None):
    teacher = get_object_or_404(Teacher, pk=pk) if pk is not None else None
    if teacher is not None and teacher.es_especialista:
        return specialist_teacher_form(request, teacher.pk)

    form = TeacherForm(
        request.POST if request.method == "POST" else None,
        instance=teacher,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Los datos del docente se guardaron correctamente.")
        return redirect("dashboard:teachers")
    return render(
        request,
        "dashboard/record_form.html",
        {
            "form": form,
            "form_title": "Editar docente" if teacher else "Registrar docente",
            "cancel_url": reverse("dashboard:teachers"),
        },
    )


@staff_member_required(login_url="login")
def specialist_teacher_form(request, pk=None):
    teacher = get_object_or_404(Teacher, pk=pk) if pk is not None else None
    form = SpecialistTeacherForm(
        request.POST if request.method == "POST" else None,
        instance=teacher,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Los datos del docente especialista se guardaron correctamente.")
        return redirect("dashboard:teachers")
    return render(
        request,
        "dashboard/record_form.html",
        {
            "form": form,
            "form_title": "Editar docente especialista" if teacher else "Registrar docente especialista",
            "cancel_url": reverse("dashboard:teachers"),
        },
    )


@staff_member_required(login_url="login")
def section_list(request):
    sections = Section.objects.select_related("docente").annotate(
        active_student_count=Count("alumnos", filter=Q(alumnos__estado=True))
    )
    return render(request, "dashboard/sections.html", {"sections": sections})


@staff_member_required(login_url="login")
def section_form(request, pk=None):
    section = get_object_or_404(Section, pk=pk) if pk is not None else None
    form = SectionForm(
        request.POST if request.method == "POST" else None,
        instance=section,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Los datos de la sección se guardaron correctamente.")
        return redirect("dashboard:sections")
    return render(
        request,
        "dashboard/record_form.html",
        {
            "form": form,
            "form_title": "Editar sección" if section else "Crear sección",
            "cancel_url": reverse("dashboard:sections"),
        },
    )


@staff_member_required(login_url="login")
def attendance(request):
    selected_section = None
    selected_grade = None
    selected_date = timezone.localdate()
    show_attendance_form = False

    if request.method == "POST":
        form = AttendanceMarkingForm(request.POST)
        if form.is_valid():
            selected_section = form.cleaned_data["section"]
            selected_grade = form.cleaned_data["grade"]
            present_students = {
                student.pk for student in form.cleaned_data["present_students"]
            }
            students = form.fields["present_students"].queryset
            with transaction.atomic():
                for student in students:
                    AttendanceRecord.objects.update_or_create(
                        alumno=student,
                        fecha=selected_date,
                        defaults={
                            "seccion": selected_section,
                            "presente": student.pk in present_students,
                        },
                    )
            messages.success(request, "La asistencia se guardó correctamente.")
            return redirect(
                f"{reverse('dashboard:attendance')}?grade={selected_grade}"
                f"&section={selected_section.pk}"
            )
        selected_grade = form.cleaned_data.get("grade")
        selected_section = form.cleaned_data.get("section")
        show_attendance_form = bool(selected_section) and "date" in form.cleaned_data
    else:
        grade_value = request.GET.get("grade")
        section_id = request.GET.get("section")
        if section_id:
            section = get_object_or_404(Section, pk=section_id)
            if not grade_value or grade_value == section.grado:
                selected_section = section
                selected_grade = section.grado
            elif Section.objects.filter(grado=grade_value).exists():
                selected_grade = grade_value
        elif grade_value and Section.objects.filter(grado=grade_value).exists():
            selected_grade = grade_value

        initial = {"date": selected_date}
        if selected_grade:
            initial["grade"] = selected_grade
        if selected_section:
            initial["section"] = selected_section.pk
            initial["present_students"] = AttendanceRecord.objects.filter(
                seccion=selected_section, fecha=selected_date, presente=True
            ).values_list("alumno_id", flat=True)
            show_attendance_form = True
        form = AttendanceMarkingForm(initial=initial)

    attendance_records = AttendanceRecord.objects.none()
    if selected_section:
        attendance_records = AttendanceRecord.objects.filter(
            seccion=selected_section, fecha=selected_date
        ).select_related("alumno")
    return render(
        request,
        "dashboard/attendance.html",
        {
            "form": form,
            "sections": Section.objects.all(),
            "selected_section": selected_section,
            "selected_date": selected_date,
            "show_attendance_form": show_attendance_form,
            "attendance_records": attendance_records,
            "present_count": attendance_records.filter(presente=True).count(),
            "absent_count": attendance_records.filter(presente=False).count(),
        },
    )


@staff_member_required(login_url="login")
def export_report(request):
    courses, _, _ = _filtered_courses(request)
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="informe-escolar.csv"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(["Curso", "Secciones", "Matrícula", "Asistencia (%)", "Aprobación (%)", "Promedio", "Estado"])
    for course in courses:
        writer.writerow(
            [
                course.name,
                course.section_count,
                course.enrolled_students,
                course.attendance,
                course.approval,
                course.average_grade,
                "Necesita atención" if course.needs_attention else "Sin alertas",
            ]
        )
    return response
