from rest_framework import serializers

from apps.manuals.models import Section
from apps.shares.models import ShareLink


class ShareLinkReadSerializer(serializers.ModelSerializer):
    """分享鏈接讀取（管理端）。"""

    platform_title = serializers.CharField(source="platform.title", read_only=True)
    platform_logo_url = serializers.SerializerMethodField()
    platform_website_url = serializers.CharField(source="platform.website_url", read_only=True)
    favicon_url = serializers.SerializerMethodField()
    scope_display = serializers.CharField(read_only=True)
    has_password = serializers.BooleanField(read_only=True)
    is_expired = serializers.SerializerMethodField()
    share_url = serializers.SerializerMethodField()

    class Meta:
        model = ShareLink
        fields = (
            "token", "title",
            "platform", "platform_title", "platform_logo_url", "platform_website_url",
            "section", "scope_display",
            "has_password", "password_plain", "is_active", "allow_export_pdf",
            "expires_at", "max_views", "view_count",
            "is_expired", "share_url", "favicon", "favicon_url",
            "created_by", "created_at",
        )
        read_only_fields = fields

    def get_platform_logo_url(self, obj):
        logo = obj.platform.logo
        if not logo:
            return ""
        request = self.context.get("request")
        try:
            return request.build_absolute_uri(logo) if request else logo
        except Exception:
            return ""

    def get_favicon_url(self, obj):
        if not obj.favicon:
            return ""
        request = self.context.get("request")
        try:
            return request.build_absolute_uri(obj.favicon) if request else obj.favicon
        except Exception:
            return ""

    def get_is_expired(self, obj):
        return obj.is_expired if hasattr(obj, "is_expired") else None

    def get_share_url(self, obj):
        # 回傳相對路徑；完整網址由前端依當前 origin 組合（適配 dev/prod）
        return f"/share/{obj.token}/"


class ShareLinkWriteSerializer(serializers.ModelSerializer):
    """分享鏈接建立/更新。password 為明文寫入，儲存為雜湊。"""

    password = serializers.CharField(
        write_only=True, required=False, allow_blank=True, trim_whitespace=False
    )

    class Meta:
        model = ShareLink
        fields = (
            "token", "title",
            "platform", "section",
            "password", "favicon",
            "is_active", "allow_export_pdf", "expires_at", "max_views",
        )
        read_only_fields = ("token",)

    def validate_section(self, value):
        if value is not None:
            platform = self.initial_data.get("platform")
            if platform and value.platform_id != int(platform):
                raise serializers.ValidationError("範圍章節必須屬於所選文檔。")
        return value

    def _set_password(self, instance, password):
        if password is None:
            return  # 未提供則不變動
        instance.set_password(password)

    def create(self, validated_data):
        password = validated_data.pop("password", "")
        instance = ShareLink(**validated_data)
        instance.set_password(password)
        instance.created_by = self.context["request"].user
        instance.save()
        return instance

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for k, v in validated_data.items():
            setattr(instance, k, v)
        self._set_password(instance, password)
        instance.save()
        return instance
