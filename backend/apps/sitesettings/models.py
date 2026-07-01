from django.db import models


class SiteSetting(models.Model):
    """站點全域設定（單例：永遠只有 pk=1 一筆）。

    控制：網站名稱、瀏覽器標題、Logo、Favicon（title icon）。
    """

    site_name = models.CharField("網站名稱", max_length=100, default="平臺文檔")
    site_title = models.CharField(
        "瀏覽器標題", max_length=200, default="eRSManual · 平臺文檔"
    )
    # logo / favicon：引用「媒體庫」檔案的 URL（相對路徑，如 /media/uploads/...）
    logo = models.CharField("Logo URL", max_length=500, blank=True, default="")
    favicon = models.CharField("Favicon URL", max_length=500, blank=True, default="")
    footer_copyright = models.CharField(
        "頁脚版權", max_length=500, blank=True, default="© 2025 Loyu. All rights reserved."
    )
    updated_at = models.DateTimeField("更新時間", auto_now=True)

    class Meta:
        verbose_name = "站點設定"
        verbose_name_plural = "站點設定"

    def __str__(self):
        return "站點設定"

    def save(self, *args, **kwargs):
        self.pk = 1  # 強制單例
        super().save(*args, **kwargs)

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj
