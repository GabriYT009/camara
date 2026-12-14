from django import forms
from django.utils import timezone

from .models import Representative, Section, Student, Teacher


class StyledModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-input"


class StudentForm(StyledModelForm):
    cedula_escolar = forms.IntegerField(
        label="Cédula escolar (opcional)",
        required=False,
        help_text="Complétala solo si tiene un identificador escolar distinto de su cédula.",
    )

    class Meta:
        model = Student
        fields = [
            "nombre",
            "apellido",
            "cedula",
            "cedula_escolar",
            "fecha_nacimiento",
            "fecha_ingreso",
            "fecha_egreso",
            "estado",
            "representante",
            "seccion",
            "sexo",
            "lugar_nacimiento",
        ]
        widgets = {
            "fecha_nacimiento": forms.DateInput(attrs={"type": "date"}),
            "fecha_ingreso": forms.DateInput(attrs={"type": "date"}),
            "fecha_egreso": forms.DateInput(attrs={"type": "date"}),
        }


class RepresentativeForm(StyledModelForm):
    class Meta:
        model = Representative
        fields = ["cedula_representante", "nombre_apellido", "direccion", "sexo", "parentesco"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["cedula_representante"].disabled = True


class SectionForm(StyledModelForm):
    class Meta:
        model = Section
        fields = ["grado", "seccion", "docente", "turno", "ano_escolar"]


class TeacherForm(StyledModelForm):
    class Meta:
        model = Teacher
        fields = ["cedula_docente", "nombre_apellido", "estado"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["cedula_docente"].disabled = True


class AttendanceMarkingForm(forms.Form):
    section = forms.ModelChoiceField(
        queryset=Section.objects.all(),
        label="Sección",
        widget=forms.Select(attrs={"class": "form-input"}),
    )
    date = forms.DateField(
        label="Fecha",
        initial=timezone.localdate,
        widget=forms.DateInput(attrs={"type": "date", "class": "form-input"}),
    )
    present_students = forms.ModelMultipleChoiceField(
        queryset=Student.objects.none(),
        required=False,
        label="Alumnos presentes",
        widget=forms.CheckboxSelectMultiple,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        section_id = self.data.get("section") if self.is_bound else self.initial.get("section")
        if section_id:
            try:
                section_id = int(section_id)
            except (TypeError, ValueError):
                return
            self.fields["present_students"].queryset = Student.objects.filter(
                seccion_id=section_id, estado=True
            ).order_by("apellido", "nombre")
