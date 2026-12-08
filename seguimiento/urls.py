from django.urls import path
from . import views
urlpatterns = [path('ordenes/<int:pk>/operacion/<str:tipo>/',views.operacion,name='orden_operacion'),path('historial/',views.historial,name='historial'),path('reportes/',views.reportes,name='reportes')]
