from django.contrib import admin

from .models import Cliente, Equipo


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ("nombre", "ci", "telefono")
    search_fields = ("nombre", "ci", "telefono")


@admin.register(Equipo)
class EquipoAdmin(admin.ModelAdmin):
    list_display = ("marca", "modelo", "tipo", "numero_serie", "cliente")
    search_fields = ("marca", "modelo", "numero_serie")
