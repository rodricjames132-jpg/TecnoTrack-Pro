from django.urls import path
from .views import OrdenListaView, OrdenCrearView, OrdenDetalleView, EquiposClienteView
urlpatterns = [
    path('ordenes/', OrdenListaView.as_view(), name='orden_lista'),
    path('ordenes/nueva/', OrdenCrearView.as_view(), name='orden_crear'),
    path('ordenes/<int:pk>/', OrdenDetalleView.as_view(), name='orden_detalle'),
    path('ordenes/equipos/<int:pk>/', EquiposClienteView.as_view(), name='orden_equipos'),
]
