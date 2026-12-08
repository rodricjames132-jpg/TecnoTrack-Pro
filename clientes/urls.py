from django.urls import path

from . import views

urlpatterns = [
    path("clientes/", views.ClienteListaView.as_view(), name="cliente_lista"),
    path("clientes/nuevo/", views.ClienteCrearView.as_view(), name="cliente_crear"),
    path("clientes/<int:pk>/", views.ClienteDetalleView.as_view(), name="cliente_detalle"),
    path("clientes/<int:pk>/editar/", views.ClienteEditarView.as_view(), name="cliente_editar"),
    path("clientes/<int:pk>/equipos/nuevo/", views.EquipoCrearView.as_view(), name="equipo_crear"),
    path("equipos/<int:pk>/editar/", views.EquipoEditarView.as_view(), name="equipo_editar"),
]
