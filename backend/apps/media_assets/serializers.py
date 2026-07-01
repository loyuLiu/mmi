from rest_framework import serializers

from .models import Media, MediaFolder


class MediaFolderSerializer(serializers.ModelSerializer):
    """媒體文件夾。"""

    file_count = serializers.SerializerMethodField()
    parent = serializers.PrimaryKeyRelatedField(
        queryset=MediaFolder.objects.all(), required=False, allow_null=True
    )

    class Meta:
        model = MediaFolder
        fields = ("id", "name", "parent", "file_count", "created_at")
        read_only_fields = ("id", "created_at")

    def get_file_count(self, obj):
        return obj.files.count()


class MediaSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()
    path = serializers.SerializerMethodField()

    class Meta:
        model = Media
        fields = (
            "id", "url", "path", "type", "original_name", "size", "content_type", "folder", "created_at",
        )
        read_only_fields = ("id", "url", "path", "type", "original_name", "size", "content_type", "created_at")

    def get_url(self, obj):
        request = self.context.get("request")
        try:
            url = obj.file.url
            return request.build_absolute_uri(url) if request else url
        except Exception:
            return ""

    def get_path(self, obj):
        """相對 URL（如 /media/uploads/...），供其他模型引用。"""
        try:
            return obj.file.url
        except Exception:
            return ""
