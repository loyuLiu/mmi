import secrets

from django.conf import settings
from django.db import models


def _new_token() -> str:
    return secrets.token_urlsafe(12)


class ShareLink(models.Model):
    """公共分享鏈接：免登錄直接訪問指定文檔（或指定章節範圍）。

    保護選項：過期時間 / 訪問密碼 / 訪問次數上限 / 隨時撤銷。
    """

    platform = models.ForeignKey(
        "manuals.Platform", on_delete=models.CASCADE,
        related_name="share_links", verbose_name="平臺文檔",
    )
    # 空 = 整本文檔；非空 = 僅該章節及其子節（scope 限定）
    section = models.ForeignKey(
        "manuals.Section", on_delete=models.CASCADE,
        null=True, blank=True, related_name="share_links",
        verbose_name="範圍章節（空=整本）",
    )

    token = models.CharField("訪問令牌", max_length=32, unique=True, default=_new_token, db_index=True)
    title = models.CharField("分享標題", max_length=200, blank=True, default="")

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="share_links", verbose_name="建立者",
    )
    created_at = models.DateTimeField("建立時間", auto_now_add=True)
    expires_at = models.DateTimeField("過期時間", null=True, blank=True)

    # 密碼以 Django 哈希器儲存（django.contrib.auth.hashers）
    password_hash = models.CharField("訪問密碼雜湊", max_length=255, blank=True, default="")
    password_plain = models.CharField("訪問密碼明文", max_length=100, blank=True, default="")

    max_views = models.PositiveIntegerField("最大訪問次數", null=True, blank=True)
    view_count = models.PositiveIntegerField("已訪問次數", default=0)

    is_active = models.BooleanField("啟用", default=True)
    allow_export_pdf = models.BooleanField("允許匯出PDF", default=False)
    favicon = models.CharField("網站圖標", max_length=500, blank=True, default="")

    class Meta:
        verbose_name = "分享鏈接"
        verbose_name_plural = "分享鏈接"
        ordering = ["-created_at"]

    def __str__(self):
        scope = self.section.title if self.section else "整本"
        return f"{self.platform}（{scope}）"

    # ---------- 便捷方法 ----------
    @property
    def has_password(self) -> bool:
        return bool(self.password_hash)

    @property
    def scope_display(self) -> str:
        return self.section.title if self.section else "整本文檔"

    @property
    def is_expired(self) -> bool:
        from django.utils import timezone
        return bool(self.expires_at and self.expires_at <= timezone.now())

    @property
    def view_limit_reached(self) -> bool:
        return bool(self.max_views is not None and self.view_count >= self.max_views)

    def check_password(self, raw_password: str) -> bool:
        if not self.has_password:
            return True
        from django.contrib.auth.hashers import check_password
        return check_password(raw_password, self.password_hash)

    def set_password(self, raw_password: str):
        from django.contrib.auth.hashers import make_password
        self.password_hash = make_password(raw_password) if raw_password else ""
        self.password_plain = raw_password if raw_password else ""
