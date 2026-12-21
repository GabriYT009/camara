from django.db import models


class Representative(models.Model):
    class Sex(models.TextChoices):
        MALE = "M", "Masculino"
        FEMALE = "F", "Femenino"

    class Relationship(models.TextChoices):
        FATHER = "P", "Padre"
        MOTHER = "M", "Madre"
        OTHER = "O", "Otro"

    cedula_representante = models.IntegerField("cédula", primary_key=True)
    nombre_apellido = models.CharField("nombre y apellido", max_length=90)
    direccion = models.CharField("dirección", max_length=150, blank=True, null=True)
    sexo = models.CharField("sexo", max_length=1, choices=Sex.choices, blank=True, null=True)
    parentesco = models.CharField(
        "parentesco", max_length=1, choices=Relationship.choices, blank=True, null=True
    )

    class Meta:
        db_table = "representantes"
        ordering = ["nombre_apellido"]
        verbose_name = "representante"
        verbose_name_plural = "representantes"

    def __str__(self):
        return self.nombre_apellido


class Teacher(models.Model):
    cedula_docente = models.IntegerField("cédula", primary_key=True)
    nombre_apellido = models.CharField("nombre y apellido", max_length=90)
    estado = models.BooleanField("activo", default=True)
    es_especialista = models.BooleanField("especialista", default=False)
    especialidad = models.CharField("especialidad", max_length=90, blank=True)
    secciones_especialista = models.ManyToManyField(
        "Section",
        verbose_name="secciones asignadas",
        related_name="docentes_especialistas",
        blank=True,
    )

    class Meta:
        db_table = "docente"
        ordering = ["nombre_apellido"]
        verbose_name = "docente"
        verbose_name_plural = "docentes"

    def __str__(self):
        return self.nombre_apellido


class Section(models.Model):
    class Shift(models.TextChoices):
        MORNING = "M", "Mañana"
        AFTERNOON = "T", "Tarde"

    id_seccion = models.AutoField(primary_key=True)
    grado = models.CharField("grado", max_length=45)
    seccion = models.CharField("sección", max_length=15)
    docente = models.ForeignKey(
        Teacher,
        verbose_name="docente",
        db_column="docente_cedula",
        related_name="secciones",
        on_delete=models.PROTECT,
    )
    turno = models.CharField("turno", max_length=1, choices=Shift.choices, blank=True, null=True)
    ano_escolar = models.CharField("año escolar", max_length=9)

    class Meta:
        db_table = "secciones"
        ordering = ["ano_escolar", "grado", "seccion"]
        verbose_name = "sección"
        verbose_name_plural = "secciones"

    def __str__(self):
        return f"{self.grado} · {self.seccion} ({self.ano_escolar})"


class Student(models.Model):
    class Sex(models.TextChoices):
        MALE = "M", "Masculino"
        FEMALE = "F", "Femenino"

    cod_alumno = models.AutoField(primary_key=True)
    nombre = models.CharField("nombre", max_length=90)
    cedula = models.IntegerField("cédula", blank=True, null=True)
    cedula_escolar = models.BigIntegerField("cédula escolar", blank=True, null=True)
    fecha_nacimiento = models.DateField("fecha de nacimiento")
    fecha_ingreso = models.DateField("fecha de ingreso")
    fecha_egreso = models.DateField("fecha de egreso", blank=True, null=True)
    estado = models.BooleanField("activo", default=True)
    representante = models.ForeignKey(
        Representative,
        verbose_name="representante",
        db_column="representante_cedula",
        related_name="alumnos",
        on_delete=models.PROTECT,
    )
    seccion = models.ForeignKey(
        Section,
        verbose_name="sección",
        db_column="seccion_id",
        related_name="alumnos",
        on_delete=models.PROTECT,
    )
    sexo = models.CharField("sexo", max_length=1, choices=Sex.choices)
    lugar_nacimiento = models.CharField("lugar de nacimiento", max_length=90)
    apellido = models.CharField("apellido", max_length=90, blank=True, null=True)

    class Meta:
        db_table = "alumnos"
        ordering = ["apellido", "nombre"]
        verbose_name = "alumno"
        verbose_name_plural = "alumnos"

    def __str__(self):
        return " ".join(part for part in (self.nombre, self.apellido) if part)


class AttendanceRecord(models.Model):
    id_asistencia = models.AutoField(primary_key=True)
    fecha = models.DateField("fecha")
    seccion = models.ForeignKey(
        Section,
        verbose_name="sección",
        db_column="seccion_id",
        related_name="asistencias",
        on_delete=models.PROTECT,
    )
    alumno = models.ForeignKey(
        Student,
        verbose_name="alumno",
        db_column="alumno_cod",
        related_name="asistencias",
        on_delete=models.PROTECT,
    )
    presente = models.BooleanField("presente", default=False)

    class Meta:
        db_table = "asistencias"
        ordering = ["-fecha", "alumno__apellido", "alumno__nombre"]
        constraints = [
            models.UniqueConstraint(fields=["alumno", "fecha"], name="unique_attendance_per_student_day")
        ]
        verbose_name = "asistencia"
        verbose_name_plural = "asistencias"

    def __str__(self):
        status = "presente" if self.presente else "ausente"
        return f"{self.alumno} · {self.fecha} · {status}"


class Course(models.Model):
    name = models.CharField("curso", max_length=100, unique=True)
    section_count = models.PositiveIntegerField("secciones", default=4)
    enrolled_students = models.PositiveIntegerField("estudiantes matriculados", default=0)
    attendance = models.DecimalField("asistencia", max_digits=4, decimal_places=1)
    approval = models.DecimalField("aprobación", max_digits=4, decimal_places=1)
    average_grade = models.DecimalField("promedio académico", max_digits=4, decimal_places=1)

    class Meta:
        ordering = ["name"]
        verbose_name = "curso"
        verbose_name_plural = "cursos"

    def __str__(self):
        return self.name

    @property
    def needs_attention(self):
        return self.attendance < 92 or self.approval < 85
