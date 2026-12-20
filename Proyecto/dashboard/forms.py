from django import forms
from django.utils import timezone

from .models import Representative, Section, Student, Teacher


class StyledModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget_class = (
                "form-checkbox-list"
                if isinstance(field.widget, forms.CheckboxSelectMultiple)
                else "form-input"
            )
            field.widget.attrs["class"] = widget_class


def _cedula_field(label, required=True):
    return forms.IntegerField(
        label=label,
        required=required,
        min_value=0,
        max_value=99_999_999,
        widget=forms.TextInput(
            attrs={
                "inputmode": "numeric",
                "maxlength": 8,
                "pattern": "[0-9]{1,8}",
                "data-digit-limit": 8,
            }
        ),
    )


class StudentForm(StyledModelForm):
    cedula_escolar = _cedula_field("Cédula escolar")
    cedula = _cedula_field("Cédula (opcional)", required=False)
    cedula_representante = _cedula_field("Cédula del representante")
    nombre_apellido = forms.CharField(
        label="Nombre y apellido del representante",
        max_length=90,
        required=False,
    )
    direccion = forms.CharField(
        label="Dirección del representante",
        max_length=150,
        required=False,
    )
    sexo_representante = forms.ChoiceField(
        label="Sexo del representante",
        choices=[("", "---------"), *Representative.Sex.choices],
        required=False,
    )
    parentesco = forms.ChoiceField(
        label="Parentesco",
        choices=[("", "---------"), *Representative.Relationship.choices],
        required=False,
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
            "cedula_representante",
            "nombre_apellido",
            "direccion",
            "sexo_representante",
            "parentesco",
            "seccion",
            "sexo",
            "lugar_nacimiento",
        ]
        labels = {"cedula": "Cédula (opcional)"}
        widgets = {
            "fecha_nacimiento": forms.DateInput(attrs={"type": "date"}),
            "fecha_ingreso": forms.DateInput(attrs={"type": "date"}),
            "fecha_egreso": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            representative = self.instance.representante
            self.initial.update(
                {
                    "cedula_representante": representative.pk,
                    "nombre_apellido": representative.nombre_apellido,
                    "direccion": representative.direccion,
                    "sexo_representante": representative.sexo,
                    "parentesco": representative.parentesco,
                }
            )

    def clean(self):
        cleaned_data = super().clean()
        representative_id = cleaned_data.get("cedula_representante")
        if representative_id is not None:
            representative = Representative.objects.filter(pk=representative_id).first()
            cleaned_data["_existing_representative"] = representative
            if representative is None and not cleaned_data.get("nombre_apellido"):
                self.add_error(
                    "nombre_apellido",
                    "Ingresa el nombre y apellido para crear el representante.",
                )
        return cleaned_data

    def save(self, commit=True):
        representative = self.cleaned_data.get("_existing_representative")
        if representative is None:
            representative, _ = Representative.objects.get_or_create(
                pk=self.cleaned_data["cedula_representante"],
                defaults={
                    "nombre_apellido": self.cleaned_data["nombre_apellido"],
                    "direccion": self.cleaned_data.get("direccion") or None,
                    "sexo": self.cleaned_data.get("sexo_representante") or None,
                    "parentesco": self.cleaned_data.get("parentesco") or None,
                },
            )
        self.instance.representante = representative
        return super().save(commit=commit)


class RepresentativeForm(StyledModelForm):
    cedula_representante = _cedula_field("Cédula")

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

    def save(self, commit=True):
        teacher = super().save(commit=False)
        teacher.es_especialista = False
        teacher.especialidad = ""
        if commit:
            teacher.save()
        return teacher


class SpecialistTeacherForm(StyledModelForm):
    especialidad = forms.CharField(
        label="Especialidad",
        max_length=90,
        help_text="Ejemplo: música, educación física, inglés o arte.",
    )

    class Meta:
        model = Teacher
        fields = [
            "cedula_docente",
            "nombre_apellido",
            "especialidad",
            "secciones_especialista",
            "estado",
        ]
        widgets = {
            "secciones_especialista": forms.CheckboxSelectMultiple,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["cedula_docente"].disabled = True

    def save(self, commit=True):
        teacher = super().save(commit=False)
        teacher.es_especialista = True
        if commit:
            teacher.save()
            self.save_m2m()
        return teacher


class AttendanceMarkingForm(forms.Form):
    grade = forms.ChoiceField(
        choices=(),
        label="Grado",
        widget=forms.Select(
            attrs={"class": "form-input", "onchange": "this.form.submit()"}
        ),
    )
    section = forms.ModelChoiceField(
        queryset=Section.objects.none(),
        label="Sección",
        widget=forms.Select(attrs={"class": "form-input"}),
    )
    date = forms.DateField(
        label="Fecha",
        initial=timezone.localdate,
        disabled=True,
        widget=forms.DateInput(
            format="%Y-%m-%d",
            attrs={"type": "date", "class": "form-input"},
        ),
    )
    present_students = forms.ModelMultipleChoiceField(
        queryset=Student.objects.none(),
        required=False,
        label="Alumnos presentes",
        widget=forms.CheckboxSelectMultiple,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        grades = list(
            Section.objects.order_by("grado").values_list("grado", flat=True).distinct()
        )
        self.fields["grade"].choices = [
            ("", "Selecciona un grado"),
            *((grade, grade) for grade in grades),
        ]
        selected_grade = self.data.get("grade") if self.is_bound else self.initial.get("grade")
        if selected_grade in grades:
            self.fields["section"].queryset = Section.objects.filter(grado=selected_grade)
            self.fields["section"].empty_label = "Selecciona una sección"
        else:
            self.fields["section"].disabled = True
            self.fields["section"].empty_label = "Selecciona primero un grado"

        section_id = self.data.get("section") if self.is_bound else self.initial.get("section")
        if section_id:
            try:
                section_id = int(section_id)
            except (TypeError, ValueError):
                return
            self.fields["present_students"].queryset = Student.objects.filter(
                seccion_id=section_id, estado=True
            ).order_by("apellido", "nombre")
