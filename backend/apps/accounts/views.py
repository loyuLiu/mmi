from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from django.contrib.auth import authenticate

from apps.sitesettings.models import SiteSetting

from .models import User
from .permissions import IsSuperAdmin
from .serializers import (
    AdminResetPasswordSerializer,
    PasswordChangeSerializer,
    ProfileUpdateSerializer,
    UserCreateSerializer,
    UserSerializer,
    UserUpdateSerializer,
)


class LoginView(APIView):
    """支持用戶名或郵箱登入（本地 + LDAP 自動判斷）。"""

    permission_classes = []

    def post(self, request):
        username = request.data.get("username", "").strip()
        password = request.data.get("password", "")

        if not username or not password:
            return Response(
                {"detail": "請輸入帳號和密碼。"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = None

        # 如果 LDAP 啟用，先嘗試 LDAP 認證
        ldap_config = _get_ldap_config()
        if ldap_config["enabled"]:
            user = authenticate(request, username=username, password=password)

        # LDAP 未啟用或認證失敗，回退本地資料庫認證
        if user is None:
            local_user = User.objects.filter(username=username).first()
            if not local_user and "@" in username:
                local_user = User.objects.filter(email=username).first()
            if local_user and local_user.check_password(password):
                if not local_user.is_active:
                    return Response(
                        {"detail": "此帳號已被停用。"},
                        status=status.HTTP_403_FORBIDDEN,
                    )
                user = local_user

        if user is None:
            return Response(
                {"detail": "帳號或密碼錯誤。"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not user.is_active:
            return Response(
                {"detail": "此帳號已被停用。"},
                status=status.HTTP_403_FORBIDDEN,
            )

        refresh = RefreshToken.for_user(user)
        return Response({
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        })


def _get_ldap_config():
    """從站點設定讀取 LDAP 配置。"""
    try:
        site = SiteSetting.get_solo()
        return {
            "enabled": site.ldap_enabled,
        }
    except Exception:
        return {"enabled": False}


class MeView(APIView):
    """取得當前登入用戶資訊。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user, context={"request": request}).data)

    def patch(self, request):
        """更新當前用戶的個人資料。"""
        serializer = ProfileUpdateSerializer(
            request.user, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(request.user, context={"request": request}).data)


class UserViewSet(viewsets.ModelViewSet):
    """用戶管理（僅超級管理員）：增刪改查、重置密碼。"""

    queryset = User.objects.all().order_by("-date_joined")
    permission_classes = [IsSuperAdmin]
    filterset_fields = ["role", "is_active"]
    search_fields = ["username", "email", "phone", "remark"]
    ordering_fields = ["date_joined", "username"]

    def get_serializer_class(self):
        if self.action == "create":
            return UserCreateSerializer
        if self.action in {"update", "partial_update"}:
            return UserUpdateSerializer
        return UserSerializer

    @action(detail=True, methods=["post"], url_path="reset-password")
    def reset_password(self, request, pk=None):
        """管理員重置指定用戶的密碼。"""
        user = self.get_object()
        serializer = AdminResetPasswordSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        user.set_password(serializer.validated_data["new_password"])
        user.save()
        return Response({"detail": f"已重置用戶 {user.username} 的密碼。"})


class ChangePasswordView(APIView):
    """用戶自行修改密碼。"""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = PasswordChangeSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save()
        return Response({"detail": "密碼已更新，請使用新密碼重新登入。"})
