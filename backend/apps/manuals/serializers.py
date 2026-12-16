from rest_framework import serializers

from .models import (
    Platform, PlatformTranslation, Section, SectionTranslation,
    UserPlatformAccess, Changelog, ChangelogTranslation,
    CustomerSupport, CustomerSupportTranslation, LANGUAGE_CHOICES
)


class PlatformSerializer(serializers.ModelSerializer):
    """平臺文檔。"""

    section_count = serializers.SerializerMethodField()
    changelog_count = serializers.SerializerMethodField()
    customer_support_count = serializers.SerializerMethodField()
    created_by = serializers.StringRelatedField(read_only=True)
    can_edit = serializers.SerializerMethodField()
    logo_url = serializers.SerializerMethodField()
    translations = serializers.SerializerMethodField()

    class Meta:
        model = Platform
        fields = (
            "id", "title", "slug", "logo", "logo_url", "description",
            "sort_order", "is_published",
            "languages", "default_language", "footer_copyright", "website_url",
            "section_count", "changelog_count", "customer_support_count", "can_edit", "created_by",
            "translations", "created_at", "updated_at",
        )
        read_only_fields = ("id", "slug", "logo_url", "translations", "created_by", "created_at", "updated_at")
        extra_kwargs = {
            "logo": {"required": False, "allow_blank": True},
            "languages": {"required": False},
            "default_language": {"required": False},
        }

    def get_translations(self, obj):
        lang = self.context.get("lang")
        qs = obj.translations.all()
        if lang:
            qs = qs.filter(language_code=lang)
        return PlatformTranslationSerializer(qs, many=True, context=self.context).data

    def get_section_count(self, obj):
        return obj.sections.count()

    def get_changelog_count(self, obj):
        return obj.changelogs.count()

    def get_customer_support_count(self, obj):
        return obj.customer_supports.count()

    def get_logo_url(self, obj):
        if not obj.logo:
            return ""
        request = self.context.get("request")
        try:
            return request.build_absolute_uri(obj.logo) if request else obj.logo
        except Exception:
            return ""

    def get_can_edit(self, obj):
        user = self.context["request"].user
        if user.is_super_admin or user.is_editor:
            return True
        return user.platform_access.filter(platform=obj, can_edit=True).exists()


class SectionDetailSerializer(serializers.ModelSerializer):
    """單一章節（含正文）。建立/讀取/更新共用。"""

    updated_by = serializers.StringRelatedField(read_only=True)
    platform = serializers.PrimaryKeyRelatedField(queryset=Platform.objects.all())
    translations = serializers.SerializerMethodField()

    class Meta:
        model = Section
        fields = (
            "id", "platform", "title", "slug",
            "content_html", "content_markdown",
            "sort_order", "is_published",
            "depth", "translations",
            "updated_by", "updated_at", "created_at",
        )
        read_only_fields = ("id", "slug", "depth", "translations", "updated_by", "updated_at", "created_at")

    def get_translations(self, obj):
        lang = self.context.get("lang")
        qs = obj.translations.all()
        if lang:
            qs = qs.filter(language_code=lang)
        return SectionTranslationSerializer(qs, many=True, context=self.context).data


class SectionTranslationSerializer(serializers.ModelSerializer):
    """章節翻譯。"""

    updated_by = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = SectionTranslation
        fields = (
            "id", "section", "language_code",
            "title", "content_html", "content_markdown",
            "is_manual", "updated_by", "updated_at", "created_at",
        )
        read_only_fields = ("id", "updated_by", "updated_at", "created_at")


class MoveSectionSerializer(serializers.Serializer):
    """章節移動：換父層與排序。二者皆可選。"""

    parent = serializers.PrimaryKeyRelatedField(
        queryset=Section.objects.all(), allow_null=True, required=False
    )
    sort_order = serializers.IntegerField(required=False, min_value=0)


class ReorderItemSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    parent = serializers.PrimaryKeyRelatedField(
        queryset=Section.objects.all(), allow_null=True, required=False
    )
    sort_order = serializers.IntegerField(min_value=0)


class ReorderSerializer(serializers.Serializer):
    """章節批次重排（拖拽後用）：一次更新一群兄弟的父層與排序。"""

    items = ReorderItemSerializer(many=True)


# ---------- 授權 ----------
class AccessGrantSerializer(serializers.ModelSerializer):
    """一筆授權（讀）。"""

    username = serializers.CharField(source="user.username", read_only=True)
    role = serializers.CharField(source="user.role", read_only=True)

    class Meta:
        model = UserPlatformAccess
        fields = ("user", "username", "role", "can_edit")


class GrantItemSerializer(serializers.Serializer):
    user = serializers.IntegerField()
    can_edit = serializers.BooleanField(default=False)


class AccessBulkSerializer(serializers.Serializer):
    """批次覆寫授權：{grants: [{user, can_edit}]}。"""

    grants = GrantItemSerializer(many=True)


# ---------- 更新日志 ----------
class ChangelogSerializer(serializers.ModelSerializer):
    """更新日志。"""

    created_by = serializers.StringRelatedField(read_only=True)
    translations = serializers.SerializerMethodField()

    class Meta:
        model = Changelog
        fields = (
            "id", "platform", "title", "content",
            "created_by", "translations", "created_at", "updated_at",
        )
        read_only_fields = ("id", "created_by", "translations", "created_at", "updated_at")

    def get_translations(self, obj):
        lang = self.context.get("lang")
        qs = obj.translations.all()
        if lang:
            qs = qs.filter(language_code=lang)
        return ChangelogTranslationSerializer(qs, many=True, context=self.context).data


class ChangelogTranslationSerializer(serializers.ModelSerializer):
    """更新日志翻譯。"""

    updated_by = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = ChangelogTranslation
        fields = (
            "id", "changelog", "language_code",
            "title", "content",
            "updated_by", "updated_at", "created_at",
        )
        read_only_fields = ("id", "updated_by", "updated_at", "created_at")


# ---------- 客服支援 ----------
class CustomerSupportSerializer(serializers.ModelSerializer):
    """客服支援。"""

    created_by = serializers.StringRelatedField(read_only=True)
    wechat_qrcode_url = serializers.SerializerMethodField()
    translations = serializers.SerializerMethodField()

    class Meta:
        model = CustomerSupport
        fields = (
            "id", "platform", "contact_name", "phone", "email",
            "wechat_id", "wechat_qrcode", "wechat_qrcode_url",
            "created_by", "translations", "created_at", "updated_at",
        )
        read_only_fields = ("id", "wechat_qrcode_url", "created_by", "translations", "created_at", "updated_at")
        extra_kwargs = {"wechat_qrcode": {"required": False, "allow_blank": True}}

    def get_wechat_qrcode_url(self, obj):
        if not obj.wechat_qrcode:
            return ""
        request = self.context.get("request")
        try:
            return request.build_absolute_uri(obj.wechat_qrcode) if request else obj.wechat_qrcode
        except Exception:
            return ""

    def get_translations(self, obj):
        lang = self.context.get("lang")
        qs = obj.translations.all()
        if lang:
            qs = qs.filter(language_code=lang)
        return CustomerSupportTranslationSerializer(qs, many=True, context=self.context).data


class CustomerSupportTranslationSerializer(serializers.ModelSerializer):
    """客服支援翻譯。"""

    updated_by = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = CustomerSupportTranslation
        fields = (
            "id", "customer_support", "language_code",
            "contact_name",
            "updated_by", "updated_at", "created_at",
        )
        read_only_fields = ("id", "updated_by", "updated_at", "created_at")


# ---------- 文檔翻譯 ----------
class PlatformTranslationSerializer(serializers.ModelSerializer):
    """平臺文檔翻譯。"""

    updated_by = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = PlatformTranslation
        fields = (
            "id", "platform", "language_code",
            "title", "description",
            "updated_by", "updated_at", "created_at",
        )
        read_only_fields = ("id", "updated_by", "updated_at", "created_at")
