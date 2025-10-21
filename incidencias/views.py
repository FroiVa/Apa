from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db.models import Q, Count, Avg
from django.utils import timezone
from datetime import datetime, timedelta
import csv

from .models import (
    Area, ResponsableArea, Empleado, RegistroAsistencia,
    HorarioLaboral, Permiso, ReporteAsistencia
)
from .forms import (
    AreaForm, ResponsableAreaForm, EmpleadoForm, RegistroAsistenciaForm,
    RegistroAsistenciaRapidoForm, HorarioLaboralForm, PermisoForm,
    AprobarPermisoForm, ReporteAsistenciaForm
)


# Decoradores personalizados para permisos
def es_responsable_o_superuser(user):
    """Verifica si el usuario es responsable de alguna área o superuser"""
    if user.is_superuser:
        return True
    return ResponsableArea.objects.filter(usuario=user, activo=True).exists()


def puede_gestionar_area(user, area_id):
    """Verifica si el usuario puede gestionar un área específica"""
    if user.is_superuser:
        return True
    return ResponsableArea.objects.puede_gestionar_area(user, area_id)


# Vistas principales
@login_required
def dashboard(request):
    """Dashboard principal del sistema"""
    hoy = timezone.now().date()

    if request.user.is_superuser:
        # Vista para superusuarios
        total_empleados = Empleado.objects.filter(activo=True).count()
        total_areas = Area.objects.filter(activo=True).count()
        asistencias_hoy = RegistroAsistencia.objects.filter(fecha=hoy).count()
        permisos_pendientes = Permiso.objects.filter(estado='pendiente').count()

        context = {
            'total_empleados': total_empleados,
            'total_areas': total_areas,
            'asistencias_hoy': asistencias_hoy,
            'permisos_pendientes': permisos_pendientes,
        }
    else:
        # Vista para responsables
        areas_responsable = ResponsableArea.objects.areas_del_usuario(request.user)
        empleados_activos = Empleado.objects.filter(area__in=areas_responsable, activo=True)

        asistencias_hoy = RegistroAsistencia.objects.filter(
            empleado__area__in=areas_responsable,
            fecha=hoy
        ).count()

        permisos_pendientes = Permiso.objects.filter(
            empleado__area__in=areas_responsable,
            estado='pendiente'
        ).count()

        context = {
            'areas_responsable': areas_responsable,
            'total_empleados': empleados_activos.count(),
            'asistencias_hoy': asistencias_hoy,
            'permisos_pendientes': permisos_pendientes,
        }

    return render(request, 'asistencia/dashboard.html', context)


@login_required
@user_passes_test(es_responsable_o_superuser)
def registro_rapido_asistencia(request):
    """Vista para registro rápido de asistencia"""
    if request.method == 'POST':
        form = RegistroAsistenciaRapidoForm(request.POST)
        if form.is_valid():
            empleado = form.cleaned_data['codigo_empleado']
            tipo_registro = form.cleaned_data['tipo_registro']

            # Verificar que el usuario puede gestionar el área del empleado
            if not request.user.is_superuser:
                if not ResponsableArea.objects.puede_gestionar_area(request.user, empleado.area_id):
                    messages.error(request, 'No tiene permisos para gestionar esta área')
                    return redirect('registro_rapido_asistencia')

            # Crear registro de asistencia
            registro = RegistroAsistencia(
                empleado=empleado,
                fecha=timezone.now().date(),
                hora_registro=timezone.now().time(),
                tipo_registro=tipo_registro,
                creado_por=request.user
            )

            try:
                registro.full_clean()
                registro.save()
                messages.success(request, f'Registro exitoso para {empleado.get_nombre_completo()}')
            except Exception as e:
                messages.error(request, f'Error al registrar: {str(e)}')

            return redirect('registro_rapido_asistencia')
    else:
        form = RegistroAsistenciaRapidoForm()

    return render(request, 'asistencia/registro_rapido.html', {'form': form})


@login_required
@user_passes_test(es_responsable_o_superuser)
def lista_empleados(request):
    """Lista de empleados según las áreas del responsable"""
    if request.user.is_superuser:
        empleados = Empleado.objects.filter(activo=True).select_related('usuario', 'area')
    else:
        areas_responsable = ResponsableArea.objects.areas_del_usuario(request.user)
        empleados = Empleado.objects.filter(area__in=areas_responsable, activo=True).select_related('usuario', 'area')

    return render(request, 'asistencia/lista_empleados.html', {'empleados': empleados})


@login_required
@user_passes_test(es_responsable_o_superuser)
def agregar_empleado(request):
    """Agregar nuevo empleado"""
    if request.method == 'POST':
        form = EmpleadoForm(request.POST)
        if form.is_valid():
            empleado = form.save(commit=False)

            # Verificar permisos para el área seleccionada
            if not request.user.is_superuser:
                if not ResponsableArea.objects.puede_gestionar_area(request.user, empleado.area_id):
                    messages.error(request, 'No tiene permisos para agregar empleados en esta área')
                    return redirect('agregar_empleado')

            empleado.save()
            messages.success(request, 'Empleado agregado exitosamente')
            return redirect('lista_empleados')
    else:
        form = EmpleadoForm()

        # Filtrar áreas según permisos
        if not request.user.is_superuser:
            areas_responsable = ResponsableArea.objects.areas_del_usuario(request.user)
            form.fields['area'].queryset = areas_responsable

    return render(request, 'asistencia/agregar_empleado.html', {'form': form})


@login_required
@user_passes_test(es_responsable_o_superuser)
def historial_asistencia(request, empleado_id=None):
    """Historial de asistencia de empleados"""
    empleado = None
    registros = RegistroAsistencia.objects.none()

    if empleado_id:
        empleado = get_object_or_404(Empleado, id=empleado_id, activo=True)

        # Verificar permisos
        if not request.user.is_superuser:
            if not ResponsableArea.objects.puede_gestionar_area(request.user, empleado.area_id):
                messages.error(request, 'No tiene permisos para ver este historial')
                return redirect('lista_empleados')

        # Obtener registros del último mes por defecto
        fecha_fin = timezone.now().date()
        fecha_inicio = fecha_fin - timedelta(days=30)

        registros = RegistroAsistencia.objects.registros_por_empleado_fecha(
            empleado, fecha_inicio, fecha_fin
        )

    return render(request, 'asistencia/historial_asistencia.html', {
        'empleado': empleado,
        'registros': registros
    })


@login_required
@user_passes_test(es_responsable_o_superuser)
def gestionar_permisos(request):
    """Gestión de permisos - lista y aprobación"""
    if request.user.is_superuser:
        permisos = Permiso.objects.all().select_related('empleado', 'empleado__usuario')
    else:
        areas_responsable = ResponsableArea.objects.areas_del_usuario(request.user)
        permisos = Permiso.objects.filter(
            empleado__area__in=areas_responsable
        ).select_related('empleado', 'empleado__usuario')

    permisos_pendientes = permisos.filter(estado='pendiente')
    permisos_resueltos = permisos.exclude(estado='pendiente')

    return render(request, 'asistencia/gestionar_permisos.html', {
        'permisos_pendientes': permisos_pendientes,
        'permisos_resueltos': permisos_resueltos,
    })


@login_required
@user_passes_test(es_responsable_o_superuser)
def aprobar_rechazar_permiso(request, permiso_id):
    """Aprobar o rechazar un permiso"""
    permiso = get_object_or_404(Permiso, id=permiso_id)

    # Verificar permisos
    if not request.user.is_superuser:
        if not ResponsableArea.objects.puede_gestionar_area(request.user, permiso.empleado.area_id):
            messages.error(request, 'No tiene permisos para gestionar este permiso')
            return redirect('gestionar_permisos')

    if request.method == 'POST':
        form = AprobarPermisoForm(request.POST, instance=permiso)
        if form.is_valid():
            permiso = form.save(commit=False)
            permiso.revisado_por = request.user
            permiso.fecha_revision = timezone.now()
            permiso.save()

            messages.success(request, f'Permiso {permiso.get_estado_display().lower()} exitosamente')
            return redirect('gestionar_permisos')
    else:
        form = AprobarPermisoForm(instance=permiso)

    return render(request, 'asistencia/aprobar_permiso.html', {
        'form': form,
        'permiso': permiso
    })


@login_required
@user_passes_test(es_responsable_o_superuser)
def reportes_asistencia(request):
    """Generación de reportes de asistencia"""
    if request.method == 'POST':
        form = ReporteAsistenciaForm(request.POST, user=request.user)
        if form.is_valid():
            # Aquí iría la lógica para generar el reporte
            # Por ahora solo mostramos un mensaje
            messages.success(request, 'Reporte generado exitosamente')
            return redirect('reportes_asistencia')
    else:
        # Valores por defecto: último mes
        fecha_fin = timezone.now().date()
        fecha_inicio = fecha_fin - timedelta(days=30)

        form = ReporteAsistenciaForm(initial={
            'fecha_inicio': fecha_inicio,
            'fecha_fin': fecha_fin
        }, user=request.user)

    return render(request, 'asistencia/reportes.html', {'form': form})


@login_required
@user_passes_test(es_responsable_o_superuser)
def exportar_reporte_csv(request):
    """Exportar reporte a CSV"""
    if request.method == 'GET':
        form = ReporteAsistenciaForm(request.GET, user=request.user)
        if form.is_valid():
            area = form.cleaned_data['area']
            fecha_inicio = form.cleaned_data['fecha_inicio']
            fecha_fin = form.cleaned_data['fecha_fin']

            # Obtener registros
            registros = RegistroAsistencia.objects.filter(
                empleado__area=area,
                fecha__range=[fecha_inicio, fecha_fin]
            ).select_related('empleado', 'empleado__usuario')

            # Crear respuesta CSV
            response = HttpResponse(content_type='text/csv')
            response[
                'Content-Disposition'] = f'attachment; filename="reporte_asistencia_{fecha_inicio}_{fecha_fin}.csv"'

            writer = csv.writer(response)
            writer.writerow(['Empleado', 'Fecha', 'Hora', 'Tipo Registro', 'Estado', 'Observaciones'])

            for registro in registros:
                writer.writerow([
                    registro.empleado.get_nombre_completo(),
                    registro.fecha,
                    registro.hora_registro,
                    registro.get_tipo_registro_display(),
                    registro.get_estado_display(),
                    registro.observaciones
                ])

            return response

    return redirect('reportes_asistencia')


# API views para AJAX
@login_required
def obtener_empleados_area(request, area_id):
    """Obtener empleados de un área específica (para AJAX)"""
    if not request.user.is_superuser:
        if not ResponsableArea.objects.puede_gestionar_area(request.user, area_id):
            return JsonResponse({'error': 'No autorizado'}, status=403)

    empleados = Empleado.objects.filter(area_id=area_id, activo=True).values('id', 'usuario__first_name',
                                                                             'usuario__last_name')
    return JsonResponse(list(empleados), safe=False)


@login_required
def estadisticas_rapidas(request):
    """Estadísticas rápidas para el dashboard"""
    hoy = timezone.now().date()

    if request.user.is_superuser:
        total_asistencias = RegistroAsistencia.objects.filter(fecha=hoy).count()
        empleados_activos = Empleado.objects.filter(activo=True).count()
        porcentaje_asistencia = (total_asistencias / (empleados_activos * 2)) * 100 if empleados_activos > 0 else 0
    else:
        areas_responsable = ResponsableArea.objects.areas_del_usuario(request.user)
        total_asistencias = RegistroAsistencia.objects.filter(
            empleado__area__in=areas_responsable,
            fecha=hoy
        ).count()
        empleados_activos = Empleado.objects.filter(area__in=areas_responsable, activo=True).count()
        porcentaje_asistencia = (total_asistencias / (empleados_activos * 2)) * 100 if empleados_activos > 0 else 0

    return JsonResponse({
        'total_asistencias_hoy': total_asistencias,
        'porcentaje_asistencia': round(porcentaje_asistencia, 1),
        'empleados_activos': empleados_activos
    })