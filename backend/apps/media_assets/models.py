from django.conf import settings
from django.db import models


class MediaFolder(models.Model):
    """媒體文件夾：用於分類存放媒體文件。"""

    name = models.CharField("文件夾名稱", max_length=100)
    parent = models.ForeignKey(
        "self", on_delete=models.CASCADE, null=True, blank=True,
        related_name="children", verbose_name="父文件夾",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="media_folders", verbose_name="建立者",
    )
    created_at = models.DateTimeField("建立時間", auto_now_add=True)
    updated_at = models.DateTimeField("更新時間", auto_now=True)

    class Meta:
        verbose_name = "媒體文件夾"
        verbose_name_plural = "媒體文件夾"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Media(models.Model):
    """上傳的圖片 / 影片 / 附件，存放於本地或 MinIO（S3）。"""

    class Type(models.TextChoices):
        IMAGE = "image", "圖片"
        VIDEO = "video", "影片"
        FILE = "file", "附件"

    uploader = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="medias", verbose_name="上傳者",
    )
    folder = models.ForeignKey(
        MediaFolder, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="files", verbose_name="所屬文件夾",
    )
    file = models.FileField("檔案", upload_to="uploads/%Y/%m/%d/")
    type = models.CharField("類型", max_length=10, choices=Type.choices, default=Type.FILE)
    original_name = models.CharField("原始檔名", max_length=255, blank=True, default="")
    size = models.BigIntegerField("大小(位元組)", default=0)
    content_type = models.CharField("MIME", max_length=100, blank=True, default="")

    created_at = models.DateTimeField("上傳時間", auto_now_add=True)

    class Meta:
        verbose_name = "媒體"
        verbose_name_plural = "媒體"
        ordering = ["-created_at"]

    def __str__(self):
        return self.original_name or f"Media-{self.pk}"
