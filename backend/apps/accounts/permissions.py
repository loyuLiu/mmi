"""通用權限類。"""
from rest_framework.permissions import BasePermission


class IsSuperAdmin(BasePermission):
    """僅超級管理員（含 is_superuser）。"""

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_super_admin)


class IsEditor(BasePermission):
    """編輯及以上（editor / super_admin / is_superuser）。"""

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_editor)


class ReadOnly(BasePermission):
    """僅允許安全方法（GET/HEAD/OPTIONS）。"""

    def has_permission(self, request, view):
        return request.method in ("GET", "HEAD", "OPTIONS")
