from rest_framework.permissions import BasePermission


class EsAdministrador(BasePermission):
    message = "No tenés permisos de administrador para realizar esta acción."

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        if not user or not getattr(user, "is_authenticated", False):
            return False

        rol_id = getattr(user, "rol_id", None)
        if rol_id is None and getattr(user, "rol", None) is not None:
            rol_id = getattr(user.rol, "id", None)

        return rol_id == 1