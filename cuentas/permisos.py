from django.contrib.auth.mixins import UserPassesTestMixin


class RolRequeridoMixin(UserPassesTestMixin):
    """Permite el acceso solo a los roles de `roles_permitidos`.

    Anonimo -> redirige al login. Autenticado sin permiso -> 403.
    La verificacion se hace en el servidor (RNF-03, RN-02).
    """

    roles_permitidos = ()

    def test_func(self):
        usuario = self.request.user
        return usuario.is_authenticated and usuario.rol in self.roles_permitidos
