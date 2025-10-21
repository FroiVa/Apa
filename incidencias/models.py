from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.db.models import Q


class Area(models.Model):
    """Modelo para representar las áreas/departamentos de la organización"""
    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Área'
        verbose_name_plural = 'Áreas'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class ResponsableArea(models.Model):
    """Modelo para asignar responsables a las áreas"""
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='areas_responsable')
    area = models.ForeignKey(Area, on_delete=models.CASCADE, related_name='responsables')
    fecha_asignacion = models.DateTimeField(auto_now_add=True)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Responsable de Área'
        verbose_name_plural = 'Responsables de Áreas'
        unique_together = ['usuario', 'area']
        ordering = ['area__nombre', 'usuario__username']

    def __str__(self):
        return f"{self.usuario.username} - {self.area.nombre}"


class Empleado(models.Model):
    """Modelo para los empleados que registrarán asistencia"""
    usuario = models.OneToOneField(User, on_delete=models.CASCADE, related_name='empleado')
    area = models.ForeignKey(Area, on_delete=models.CASCADE, related_name='empleados')
    codigo_empleado = models.CharField(max_length=20, unique=True)
    telefono = models.CharField(max_length=15, blank=True)
    direccion = models.TextField(blank=True)
    fecha_contratacion = models.DateField()
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Empleado'
        verbose_name_plural = 'Empleados'
        ordering = ['usuario__first_name', 'usuario__last_name']

    def __str__(self):
        return f"{self.usuario.get_full_name()} - {self.codigo_empleado}"

    def get_nombre_completo(self):
        return self.usuario.get_full_name()


class RegistroAsistencia(models.Model):
    """Modelo principal para registrar las asistencias"""

    TIPO_REGISTRO = [
        ('entrada', 'Entrada'),
        ('salida', 'Salida'),
        ('entrada_almuerzo', 'Entrada Almuerzo'),
        ('salida_almuerzo', 'Salida Almuerzo'),
    ]

    ESTADO_ASISTENCIA = [
        ('presente', 'Presente'),
        ('tardanza', 'Tardanza'),
        ('falta', 'Falta'),
        ('permiso', 'Permiso'),
        ('vacaciones', 'Vacaciones'),
    ]

    empleado = models.ForeignKey(Empleado, on_delete=models.CASCADE, related_name='asistencias')
    fecha = models.DateField()
    hora_registro = models.TimeField()
    tipo_registro = models.CharField(max_length=20, choices=TIPO_REGISTRO)
    estado = models.CharField(max_length=20, choices=ESTADO_ASISTENCIA, default='presente')
    observaciones = models.TextField(blank=True)
    latitud = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitud = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    ip_dispositivo = models.GenericIPAddressField(null=True, blank=True)
    creado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='registros_creados')
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Registro de Asistencia'
        verbose_name_plural = 'Registros de Asistencia'
        ordering = ['-fecha', '-hora_registro']
        unique_together = ['empleado', 'fecha', 'tipo_registro']
        indexes = [
            models.Index(fields=['empleado', 'fecha']),
            models.Index(fields=['fecha', 'estado']),
        ]

    def __str__(self):
        return f"{self.empleado} - {self.fecha} - {self.tipo_registro}"

    def clean(self):
        """Validaciones personalizadas"""
        if self.fecha > timezone.now().date():
            raise ValidationError('No se puede registrar asistencia para fechas futuras')

        # Validar que no haya registros duplicados del mismo tipo en el mismo día
        if RegistroAsistencia.objects.filter(
                empleado=self.empleado,
                fecha=self.fecha,
                tipo_registro=self.tipo_registro
        ).exclude(pk=self.pk).exists():
            raise ValidationError(f'Ya existe un registro de {self.tipo_registro} para este empleado en esta fecha')


class HorarioLaboral(models.Model):
    """Modelo para definir los horarios laborales por área"""

    DIA_SEMANA = [
        (1, 'Lunes'),
        (2, 'Martes'),
        (3, 'Miércoles'),
        (4, 'Jueves'),
        (5, 'Viernes'),
        (6, 'Sábado'),
        (7, 'Domingo'),
    ]

    area = models.ForeignKey(Area, on_delete=models.CASCADE, related_name='horarios')
    dia_semana = models.IntegerField(choices=DIA_SEMANA)
    hora_entrada = models.TimeField()
    hora_salida = models.TimeField()
    hora_entrada_almuerzo = models.TimeField(null=True, blank=True)
    hora_salida_almuerzo = models.TimeField(null=True, blank=True)
    tolerancia_minutos = models.PositiveIntegerField(default=10, help_text="Tolerancia en minutos para llegadas tarde")
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Horario Laboral'
        verbose_name_plural = 'Horarios Laborales'
        unique_together = ['area', 'dia_semana']
        ordering = ['area__nombre', 'dia_semana']

    def __str__(self):
        return f"{self.area} - {self.get_dia_semana_display()}"


class Permiso(models.Model):
    """Modelo para gestionar permisos especiales"""

    TIPO_PERMISO = [
        ('personal', 'Personal'),
        ('medico', 'Médico'),
        ('capacitacion', 'Capacitación'),
        ('otros', 'Otros'),
    ]

    ESTADO_PERMISO = [
        ('pendiente', 'Pendiente'),
        ('aprobado', 'Aprobado'),
        ('rechazado', 'Rechazado'),
    ]

    empleado = models.ForeignKey(Empleado, on_delete=models.CASCADE, related_name='permisos')
    tipo_permiso = models.CharField(max_length=20, choices=TIPO_PERMISO)
    fecha_solicitud = models.DateTimeField(auto_now_add=True)
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    hora_inicio = models.TimeField(null=True, blank=True)
    hora_fin = models.TimeField(null=True, blank=True)
    motivo = models.TextField()
    archivo_adjunto = models.FileField(upload_to='permisos/', null=True, blank=True)
    estado = models.CharField(max_length=20, choices=ESTADO_PERMISO, default='pendiente')
    revisado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='permisos_revisados')
    fecha_revision = models.DateTimeField(null=True, blank=True)
    observaciones_revisor = models.TextField(blank=True)

    class Meta:
        verbose_name = 'Permiso'
        verbose_name_plural = 'Permisos'
        ordering = ['-fecha_solicitud']

    def __str__(self):
        return f"{self.empleado} - {self.tipo_permiso} - {self.fecha_inicio}"

    def clean(self):
        if self.fecha_inicio > self.fecha_fin:
            raise ValidationError('La fecha de inicio no puede ser mayor a la fecha fin')


class ReporteAsistencia(models.Model):
    """Modelo para almacenar reportes generados"""
    titulo = models.CharField(max_length=200)
    area = models.ForeignKey(Area, on_delete=models.CASCADE, related_name='reportes')
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    generado_por = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reportes_generados')
    fecha_generacion = models.DateTimeField(auto_now_add=True)
    archivo = models.FileField(upload_to='reportes_asistencia/')
    parametros = models.JSONField(default=dict, help_text="Parámetros utilizados para generar el reporte")

    class Meta:
        verbose_name = 'Reporte de Asistencia'
        verbose_name_plural = 'Reportes de Asistencia'
        ordering = ['-fecha_generacion']

    def __str__(self):
        return f"{self.titulo} - {self.fecha_generacion.strftime('%Y-%m-%d')}"


# Managers personalizados para consultas comunes
class AsistenciaManager(models.Manager):
    def registros_por_empleado_fecha(self, empleado, fecha_inicio, fecha_fin):
        return self.filter(
            empleado=empleado,
            fecha__range=[fecha_inicio, fecha_fin]
        ).order_by('fecha', 'hora_registro')

    def registros_por_area_fecha(self, area, fecha):
        return self.filter(
            empleado__area=area,
            fecha=fecha
        ).select_related('empleado', 'empleado__usuario')


class ResponsableManager(models.Manager):
    def areas_del_usuario(self, usuario):
        """Retorna las áreas de las que el usuario es responsable"""
        return Area.objects.filter(
            responsables__usuario=usuario,
            responsables__activo=True
        )

    def puede_gestionar_area(self, usuario, area):
        """Verifica si un usuario puede gestionar un área específica"""
        return self.filter(
            usuario=usuario,
            area=area,
            activo=True
        ).exists()


# Asignar managers personalizados
RegistroAsistencia.objects = AsistenciaManager()
ResponsableArea.objects = ResponsableManager()
