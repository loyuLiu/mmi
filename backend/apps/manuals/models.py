from django.conf import settings
from django.db import models
from django.utils.text import slugify
from treebeard.mp_tree import MP_Node

LANGUAGE_CHOICES = [
    ("zh-hant", "繁體中文"),
    ("zh-hans", "简体中文"),
    ("en", "English"),
    ("pt", "Português"),
]

LANGUAGE_LABELS = dict(LANGUAGE_CHOICES)


class Platform(models.Model):
    """平臺文檔：一個獨立的文檔集合（例：ERP 系統文檔）。"""

    title = models.CharField("標題", max_length=200)
    slug = models.SlugField("短網址", max_length=220, unique=True, blank=True)
    # logo：引用「媒體庫」檔案的 URL（相對路徑，如 /media/uploads/...）
    logo = models.CharField("Logo URL", max_length=500, blank=True, default="")
    description = models.TextField("説明", blank=True, default="")
    sort_order = models.IntegerField("排序", default=0)
    is_published = models.BooleanField("已發佈", default=True)
    # 支持的語言列表，例如 ["zh-hant", "zh-hans", "en", "pt"]
    languages = models.JSONField("支持語言", default=list, blank=True)
    default_language = models.CharField(
        "預設語言", max_length=10, default="zh-hant",
        choices=LANGUAGE_CHOICES,
    )
    footer_copyright = models.CharField(
        "頁脚版權", max_length=500, blank=True, default=""
    )
    website_url = models.CharField(
        "官網網址", max_length=500, blank=True, default=""
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="created_platforms",
        verbose_name="建立者",
    )
    created_at = models.DateTimeField("建立時間", auto_now_add=True)
    updated_at = models.DateTimeField("更新時間", auto_now=True)

    class Meta:
        verbose_name = "平臺文檔"
        verbose_name_plural = "平臺文檔"
        ordering = ["sort_order", "-created_at"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title) or f"platform-{self.pk or ''}"
            slug = base
            i = 2
            while Platform.objects.filter(slug=slug).exists():
                slug = f"{base}-{i}"
                i += 1
            self.slug = slug
        super().save(*args, **kwargs)


class Section(MP_Node):
    """章節目錄（樹狀）+ 正文。葉節點（含 content）即閱讀頁。

    使用 treebeard 的 Materialized Path 樹結構，支持高效多級嵌套與排序。
    """

    platform = models.ForeignKey(
        Platform, on_delete=models.CASCADE, related_name="sections",
        verbose_name="所屬文檔",
    )
    title = models.CharField("標題", max_length=200)
    slug = models.SlugField("短網址", max_length=220, blank=True, default="")

    content_html = models.TextField("正文 HTML", blank=True, default="")
    content_markdown = models.TextField("正文 Markdown", blank=True, default="")

    sort_order = models.IntegerField("排序", default=0)
    is_published = models.BooleanField("已發佈", default=True)

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="updated_sections",
        verbose_name="最後編輯者",
    )
    created_at = models.DateTimeField("建立時間", auto_now_add=True)
    updated_at = models.DateTimeField("更新時間", auto_now=True)

    # 不啟用 node_order_by：sort_order 僅作顯示排序用，由 API 序列化時排序；
    # 換父層才使用 treebeard move()，移回根層亦可正常運作。

    class Meta:
        verbose_name = "章節"
        verbose_name_plural = "章節"

    def __str__(self):
        return self.title


class SectionTranslation(models.Model):
    """章節翻譯：存儲章節的多語言翻譯內容。"""

    section = models.ForeignKey(
        Section, on_delete=models.CASCADE, related_name="translations",
        verbose_name="所屬章節",
    )
    language_code = models.CharField(
        "語言代碼", max_length=10, choices=LANGUAGE_CHOICES,
    )
    title = models.CharField("翻譯標題", max_length=200, blank=True, default="")
    content_html = models.TextField("翻譯正文 HTML", blank=True, default="")
    content_markdown = models.TextField("翻譯正文 Markdown", blank=True, default="")

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="updated_translations",
        verbose_name="最後編輯者",
    )
    is_manual = models.BooleanField("手動翻譯", default=False)
    created_at = models.DateTimeField("建立時間", auto_now_add=True)
    updated_at = models.DateTimeField("更新時間", auto_now=True)

    class Meta:
        verbose_name = "章節翻譯"
        verbose_name_plural = "章節翻譯"
        unique_together = (("section", "language_code"),)
        ordering = ["language_code"]

    def __str__(self):
        lang = LANGUAGE_LABELS.get(self.language_code, self.language_code)
        return f"{self.section.title} [{lang}]"


class PlatformTranslation(models.Model):
    """平臺文檔翻譯：存儲平臺文檔標題和說明的多語言翻譯。"""

    platform = models.ForeignKey(
        Platform, on_delete=models.CASCADE, related_name="translations",
        verbose_name="所屬文檔",
    )
    language_code = models.CharField(
        "語言代碼", max_length=10, choices=LANGUAGE_CHOICES,
    )
    title = models.CharField("翻譯標題", max_length=200, blank=True, default="")
    description = models.TextField("翻譯說明", blank=True, default="")

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="updated_platform_translations",
        verbose_name="最後編輯者",
    )
    created_at = models.DateTimeField("建立時間", auto_now_add=True)
    updated_at = models.DateTimeField("更新時間", auto_now=True)

    class Meta:
        verbose_name = "文檔翻譯"
        verbose_name_plural = "文檔翻譯"
        unique_together = (("platform", "language_code"),)
        ordering = ["language_code"]

    def __str__(self):
        lang = LANGUAGE_LABELS.get(self.language_code, self.language_code)
        return f"{self.platform.title} [{lang}]"


class UserPlatformAccess(models.Model):
    """使用者 ↔ 平臺文檔 的授權關係（細粒度訪問控制）。"""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="platform_access", verbose_name="使用者",
    )
    platform = models.ForeignKey(
        Platform, on_delete=models.CASCADE,
        related_name="user_access", verbose_name="平臺文檔",
    )
    can_edit = models.BooleanField("可編輯", default=False)
    granted_at = models.DateTimeField("授權時間", auto_now_add=True)

    class Meta:
        verbose_name = "文檔授權"
        verbose_name_plural = "文檔授權"
        unique_together = (("user", "platform"),)
        ordering = ["-granted_at"]

    def __str__(self):
        return f"{self.user} → {self.platform}（{'可編輯' if self.can_edit else '只讀'}）"


class Changelog(models.Model):
    """更新日志：記錄文檔的更新內容。"""

    platform = models.ForeignKey(
        Platform, on_delete=models.CASCADE, related_name="changelogs",
        verbose_name="所屬文檔",
    )
    title = models.CharField("標題", max_length=200)
    content = models.TextField("內容", blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="changelogs",
        verbose_name="建立者",
    )
    created_at = models.DateTimeField("建立時間", auto_now_add=True)
    updated_at = models.DateTimeField("更新時間", auto_now=True)

    class Meta:
        verbose_name = "更新日志"
        verbose_name_plural = "更新日志"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.platform.title} - {self.title}"


class ChangelogTranslation(models.Model):
    """更新日志翻譯：存儲更新日志的多語言翻譯內容。"""

    changelog = models.ForeignKey(
        Changelog, on_delete=models.CASCADE, related_name="translations",
        verbose_name="所屬更新日志",
    )
    language_code = models.CharField(
        "語言代碼", max_length=10, choices=LANGUAGE_CHOICES,
    )
    title = models.CharField("翻譯標題", max_length=200, blank=True, default="")
    content = models.TextField("翻譯內容", blank=True, default="")

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="updated_changelog_translations",
        verbose_name="最後編輯者",
    )
    created_at = models.DateTimeField("建立時間", auto_now_add=True)
    updated_at = models.DateTimeField("更新時間", auto_now=True)

    class Meta:
        verbose_name = "更新日志翻譯"
        verbose_name_plural = "更新日志翻譯"
        unique_together = (("changelog", "language_code"),)
        ordering = ["language_code"]

    def __str__(self):
        lang = LANGUAGE_LABELS.get(self.language_code, self.language_code)
        return f"{self.changelog.title} [{lang}]"


class CustomerSupport(models.Model):
    """客服支援：記錄文檔的客服聯絡資訊。"""

    platform = models.ForeignKey(
        Platform, on_delete=models.CASCADE, related_name="customer_supports",
        verbose_name="所屬文檔",
    )
    contact_name = models.CharField("聯絡人", max_length=100)
    phone = models.CharField("電話", max_length=30, blank=True, default="")
    email = models.EmailField("電郵", blank=True, default="")
    wechat_id = models.CharField("微信號", max_length=100, blank=True, default="")
    wechat_qrcode = models.CharField("微信二維碼 URL", max_length=500, blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="customer_supports",
        verbose_name="建立者",
    )
    created_at = models.DateTimeField("建立時間", auto_now_add=True)
    updated_at = models.DateTimeField("更新時間", auto_now=True)

    class Meta:
        verbose_name = "客服支援"
        verbose_name_plural = "客服支援"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.platform.title} - {self.contact_name}"


class CustomerSupportTranslation(models.Model):
    """客服支援翻譯：存儲客服支援的多語言翻譯內容。"""

    customer_support = models.ForeignKey(
        CustomerSupport, on_delete=models.CASCADE, related_name="translations",
        verbose_name="所屬客服支援",
    )
    language_code = models.CharField(
        "語言代碼", max_length=10, choices=LANGUAGE_CHOICES,
    )
    contact_name = models.CharField("翻譯聯絡人", max_length=100, blank=True, default="")

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="updated_customer_support_translations",
        verbose_name="最後編輯者",
    )
    created_at = models.DateTimeField("建立時間", auto_now_add=True)
    updated_at = models.DateTimeField("更新時間", auto_now=True)

    class Meta:
        verbose_name = "客服支援翻譯"
        verbose_name_plural = "客服支援翻譯"
        unique_together = (("customer_support", "language_code"),)
        ordering = ["language_code"]

    def __str__(self):
        lang = LANGUAGE_LABELS.get(self.language_code, self.language_code)
        return f"{self.customer_support.contact_name} [{lang}]"
