from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):
    """用戶讀取序列化器。"""

    is_super_admin = serializers.BooleanField(read_only=True)
    is_editor = serializers.BooleanField(read_only=True)
    role_display = serializers.SerializerMethodField()
    avatar_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id", "username", "email", "alias", "source", "role", "role_display",
            "phone", "avatar", "avatar_url", "remark",
            "is_active", "is_staff", "is_super_admin", "is_editor",
            "date_joined",
        )
        read_only_fields = ("id", "is_staff", "date_joined", "source")

    def get_role_display(self, obj):
        if obj.is_superuser:
            return "超級管理員"
        return obj.get_role_display()

    def get_avatar_url(self, obj):
        if not obj.avatar:
            return ""
        request = self.context.get("request")
        try:
            url = obj.avatar.url
            if request:
                return request.build_absolute_uri(url)
            return url
        except Exception:
            return ""


class UserCreateSerializer(serializers.ModelSerializer):
    """管理員建立用戶。"""

    password = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = (
            "id", "username", "email", "alias", "password",
            "role", "phone", "remark", "is_active",
        )

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class UserUpdateSerializer(serializers.ModelSerializer):
    """管理員更新用戶（不在此處改密碼，密碼走專用端點）。"""

    class Meta:
        model = User
        fields = ("email", "alias", "role", "phone", "remark", "is_active")


class PasswordChangeSerializer(serializers.Serializer):
    """用戶自行修改密碼。"""

    old_password = serializers.CharField()
    new_password = serializers.CharField()

    def validate_new_password(self, value):
        validate_password(value)
        return value

    def validate(self, attrs):
        user = self.context["request"].user
        if not user.check_password(attrs["old_password"]):
            raise serializers.ValidationError({"old_password": "原密碼不正確。"})
        if attrs["old_password"] == attrs["new_password"]:
            raise serializers.ValidationError({"new_password": "新密碼不能與原密碼相同。"})
        return attrs


class AdminResetPasswordSerializer(serializers.Serializer):
    """管理員重置他人密碼（無需原密碼）。"""

    new_password = serializers.CharField()

    def validate_new_password(self, value):
        validate_password(value)
        return value


class ProfileUpdateSerializer(serializers.ModelSerializer):
    """用戶自行更新個人資料。"""

    avatar = serializers.CharField(required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ("email", "phone", "avatar", "remark")
        extra_kwargs = {
            "email": {"required": False},
            "phone": {"required": False, "allow_blank": True},
            "remark": {"required": False, "allow_blank": True},
        }

    def update(self, instance, validated_data):
        avatar_path = validated_data.pop("avatar", None)
        update_fields = {}

        if avatar_path is not None:
            if avatar_path:
                if avatar_path.startswith('/media/'):
                    avatar_path = avatar_path[7:]
                elif avatar_path.startswith('media/'):
                    avatar_path = avatar_path[6:]
            update_fields["avatar"] = avatar_path or ""

        for attr, value in validated_data.items():
            update_fields[attr] = value

        if update_fields:
            User.objects.filter(pk=instance.pk).update(**update_fields)
            instance.refresh_from_db()

        return instance
