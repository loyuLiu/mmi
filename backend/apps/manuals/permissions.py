"""文檔訪問授權中間件：基於 UserPlatformAccess 的細粒度權限類。"""
from rest_framework.permissions import BasePermission

from .models import Platform


class HasPlatformAccess(BasePermission):
    """讀取權限：用戶被授權訪問該平臺文檔，或為編輯/超管。"""

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_super_admin or user.is_editor:
            return True
        platform = obj if isinstance(obj, Platform) else getattr(obj, "platform", None)
        if platform is None:
            return False
        return user.platform_access.filter(platform=platform).exists()


class CanEditPlatform(BasePermission):
    """寫入權限：對該平臺文檔有 can_edit 授權，或為編輯/超管。"""

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_super_admin or user.is_editor:
            return True
        platform = obj if isinstance(obj, Platform) else getattr(obj, "platform", None)
        if platform is None:
            return False
        return user.platform_access.filter(platform=platform, can_edit=True).exists()


# ---------- 查詢輔助 ----------
def get_user_platforms(user):
    """返回該用戶可訪問的平臺文檔 QuerySet（讀者端列表用）。"""
    if not user or not user.is_authenticated:
        return Platform.objects.none()
    if user.is_super_admin or user.is_editor:
        return Platform.objects.all()
    return Platform.objects.filter(user_access__user=user).distinct()
