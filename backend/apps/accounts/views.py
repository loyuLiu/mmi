from django.shortcuts import get_object_or_404
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User
from .permissions import IsSuperAdmin
from .serializers import (
    AdminResetPasswordSerializer,
    PasswordChangeSerializer,
    UserCreateSerializer,
    UserSerializer,
    UserUpdateSerializer,
)


class MeView(APIView):
    """取得當前登入用戶資訊。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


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
