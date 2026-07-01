"""
管理命令：根據環境變數確保超級管理員存在。

用法：python manage.py ensure_superuser
被 docker-compose 在 migrate 之後自動呼叫。
"""
import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "依環境變數建立超級管理員（已存在則跳過）。"

    def handle(self, *args, **options):
        User = get_user_model()
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "admin")
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "admin@example.com")
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "admin12345")

        if User.objects.filter(username=username).exists():
            self.stdout.write(self.style.WARNING(
                f"超級管理員 '{username}' 已存在，跳過建立。"
            ))
            return

        User.objects.create_superuser(
            username=username, email=email, password=password,
        )
        self.stdout.write(self.style.SUCCESS(
            f"已建立超級管理員 '{username}'（密碼：{password}）。"
        ))
