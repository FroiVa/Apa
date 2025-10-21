# from django.urls import path
# from . import views
#
# urlpatterns = [
#     path('', views.dashboard, name='dashboard'),
#     path('registro-rapido/', views.registro_rapido_asistencia, name='registro_rapido_asistencia'),
#     path('empleados/', views.lista_empleados, name='lista_empleados'),
#     path('empleados/agregar/', views.agregar_empleado, name='agregar_empleado'),
#     path('historial/<int:empleado_id>/', views.historial_asistencia, name='historial_asistencia'),
#     path('permisos/', views.gestionar_permisos, name='gestionar_permisos'),
#     path('permisos/<int:permiso_id>/', views.aprobar_rechazar_permiso, name='aprobar_permiso'),
#     path('reportes/', views.reportes_asistencia, name='reportes_asistencia'),
#     path('reportes/exportar-csv/', views.exportar_reporte_csv, name='exportar_reporte_csv'),
#
#     # APIs
#     path('api/empleados-area/<int:area_id>/', views.obtener_empleados_area, name='obtener_empleados_area'),
#     path('api/estadisticas/', views.estadisticas_rapidas, name='estadisticas_rapidas'),
# ]