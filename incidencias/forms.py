from django import forms
from django.contrib.auth.models import User
from .models import (
    Area, ResponsableArea, Empleado, RegistroAsistencia,
    HorarioLaboral, Permiso, ReporteAsistencia
)
from django.core.exceptions import ValidationError
from django.utils import timezone


class AreaForm(forms.ModelForm):
    class Meta:
        model = Area
        fields = ['nombre', 'descripcion', 'activo']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'activo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class ResponsableAreaForm(forms.ModelForm):
    usuario = forms.ModelChoiceField(
        queryset=User.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    class Meta:
        model = ResponsableArea
        fields = ['usuario', 'area', 'activo']
        widgets = {
            'area': forms.Select(attrs={'class': 'form-control'}),
            'activo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class EmpleadoForm(forms.ModelForm):
    class Meta:
        model = Empleado
        fields = ['usuario', 'area', 'codigo_empleado', 'telefono', 'direccion', 'fecha_contratacion', 'activo']
        widgets = {
            'usuario': forms.Select(attrs={'class': 'form-control'}),
            'area': forms.Select(attrs={'class': 'form-control'}),
            'codigo_empleado': forms.TextInput(attrs={'class': 'form-control'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control'}),
            'direccion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'fecha_contratacion': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'activo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class RegistroAsistenciaForm(forms.ModelForm):
    class Meta:
        model = RegistroAsistencia
        fields = ['empleado', 'fecha', 'hora_registro', 'tipo_registro', 'estado', 'observaciones']
        widgets = {
            'empleado': forms.Select(attrs={'class': 'form-control'}),
            'fecha': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'hora_registro': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'tipo_registro': forms.Select(attrs={'class': 'form-control'}),
            'estado': forms.Select(attrs={'class': 'form-control'}),
            'observaciones': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        # Filtrar empleados según las áreas del responsable
        if self.user and not self.user.is_superuser:
            areas_responsable = ResponsableArea.objects.areas_del_usuario(self.user)
            self.fields['empleado'].queryset = Empleado.objects.filter(area__in=areas_responsable, activo=True)

    def clean_fecha(self):
        fecha = self.cleaned_data['fecha']
        if fecha > timezone.now().date():
            raise ValidationError('No se puede registrar asistencia para fechas futuras')
        return fecha


class RegistroAsistenciaRapidoForm(forms.Form):
    codigo_empleado = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ingrese código de empleado',
            'autofocus': 'true'
        })
    )
    tipo_registro = forms.ChoiceField(
        choices=RegistroAsistencia.TIPO_REGISTRO,
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    def clean_codigo_empleado(self):
        codigo = self.cleaned_data['codigo_empleado'].strip()
        try:
            empleado = Empleado.objects.get(codigo_empleado=codigo, activo=True)
        except Empleado.DoesNotExist:
            raise ValidationError('Código de empleado no válido o empleado inactivo')
        return empleado


class HorarioLaboralForm(forms.ModelForm):
    class Meta:
        model = HorarioLaboral
        fields = ['area', 'dia_semana', 'hora_entrada', 'hora_salida',
                  'hora_entrada_almuerzo', 'hora_salida_almuerzo', 'tolerancia_minutos', 'activo']
        widgets = {
            'area': forms.Select(attrs={'class': 'form-control'}),
            'dia_semana': forms.Select(attrs={'class': 'form-control'}),
            'hora_entrada': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'hora_salida': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'hora_entrada_almuerzo': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'hora_salida_almuerzo': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'tolerancia_minutos': forms.NumberInput(attrs={'class': 'form-control'}),
            'activo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class PermisoForm(forms.ModelForm):
    class Meta:
        model = Permiso
        fields = ['empleado', 'tipo_permiso', 'fecha_inicio', 'fecha_fin',
                  'hora_inicio', 'hora_fin', 'motivo', 'archivo_adjunto']
        widgets = {
            'empleado': forms.Select(attrs={'class': 'form-control'}),
            'tipo_permiso': forms.Select(attrs={'class': 'form-control'}),
            'fecha_inicio': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'fecha_fin': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'hora_inicio': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'hora_fin': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'motivo': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'archivo_adjunto': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        if self.user and not self.user.is_superuser:
            areas_responsable = ResponsableArea.objects.areas_del_usuario(self.user)
            self.fields['empleado'].queryset = Empleado.objects.filter(area__in=areas_responsable, activo=True)


class AprobarPermisoForm(forms.ModelForm):
    class Meta:
        model = Permiso
        fields = ['estado', 'observaciones_revisor']
        widgets = {
            'estado': forms.Select(attrs={'class': 'form-control'}),
            'observaciones_revisor': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class ReporteAsistenciaForm(forms.Form):
    area = forms.ModelChoiceField(
        queryset=Area.objects.filter(activo=True),
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    fecha_inicio = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    fecha_fin = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    incluir_detalles = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        if self.user and not self.user.is_superuser:
            areas_responsable = ResponsableArea.objects.areas_del_usuario(self.user)
            self.fields['area'].queryset = areas_responsable

    def clean(self):
        cleaned_data = super().clean()
        fecha_inicio = cleaned_data.get('fecha_inicio')
        fecha_fin = cleaned_data.get('fecha_fin')

        if fecha_inicio and fecha_fin:
            if fecha_inicio > fecha_fin:
                raise ValidationError('La fecha de inicio no puede ser mayor a la fecha fin')

            # Limitar el rango de fechas a máximo 3 meses
            dias_diferencia = (fecha_fin - fecha_inicio).days
            if dias_diferencia > 90:
                raise ValidationError('El rango de fechas no puede ser mayor a 3 meses')

        return cleaned_data