from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """自定義用戶模型：在內置基礎上增加角色與資料欄位。"""

    class Role(models.TextChoices):
        SUPER_ADMIN = "super_admin", "超級管理員"
        EDITOR = "editor", "編輯"
        VIEWER = "viewer", "讀者"

    role = models.CharField(
        "角色", max_length=20, choices=Role.choices, default=Role.VIEWER
    )
    alias = models.CharField("賬號", max_length=100, blank=True, default="")
    source = models.CharField("來源", max_length=20, default="local", choices=[("local", "本地"), ("ldap", "LDAP")])
    phone = models.CharField("電話", max_length=20, blank=True, default="")
    avatar = models.ImageField("頭像", upload_to="avatars/", blank=True, null=True)
    remark = models.CharField("備註", max_length=200, blank=True, default="")

    created_at = models.DateTimeField("建立時間", auto_now_add=True)
    updated_at = models.DateTimeField("更新時間", auto_now=True)

    class Meta:
        verbose_name = "用戶"
        verbose_name_plural = "用戶"
        ordering = ["-date_joined"]

    def __str__(self):
        return f"{self.username}（{self.get_role_display()}）"

    # ---------- 便捷角色判斷 ----------
    @property
    def is_super_admin(self) -> bool:
        return self.is_superuser or self.role == self.Role.SUPER_ADMIN

    @property
    def is_editor(self) -> bool:
        return self.is_super_admin or self.role == self.Role.EDITOR
