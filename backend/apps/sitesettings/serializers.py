from rest_framework import serializers

from .models import SiteSetting


class SiteSettingSerializer(serializers.ModelSerializer):
    """站點設定。

    logo / favicon 為「媒體庫」檔案的相對 URL（寫入）；
    logo_url / favicon_url 為絕對 URL（讀取，供前端跨埠直接顯示）。
    """

    logo_url = serializers.SerializerMethodField()
    favicon_url = serializers.SerializerMethodField()

    class Meta:
        model = SiteSetting
        fields = (
            "site_name", "site_title",
            "logo", "favicon",
            "logo_url", "favicon_url",
            "footer_copyright",
        )
        extra_kwargs = {
            "site_name": {"required": False, "allow_blank": True},
            "site_title": {"required": False, "allow_blank": True},
            "logo": {"required": False, "allow_blank": True},
            "favicon": {"required": False, "allow_blank": True},
            "footer_copyright": {"required": False, "allow_blank": True},
        }

    def _abs(self, value):
        if not value:
            return ""
        request = self.context.get("request")
        return request.build_absolute_uri(value) if request else value

    def get_logo_url(self, obj):
        return self._abs(obj.logo)

    def get_favicon_url(self, obj):
        return self._abs(obj.favicon)
