import logging

import ldap
from django.core.management.base import BaseCommand

from apps.accounts.models import User
from apps.sitesettings.models import SiteSetting

logger = logging.getLogger(__name__)

DEFAULT_ATTR_MAP = {
    "username": "uid",
    "email": "mail",
    "alias": "cn",
}


def _get_ldap_config():
    """從站點設定讀取 LDAP 配置。"""
    try:
        site = SiteSetting.get_solo()
        attr_map = site.ldap_attr_map or {}
        merged_map = {**DEFAULT_ATTR_MAP, **attr_map}
        return {
            "enabled": site.ldap_enabled,
            "server_uri": site.ldap_server_uri,
            "bind_dn": site.ldap_bind_dn,
            "bind_password": site.ldap_bind_password,
            "search_base": site.ldap_search_base,
            "search_filter": site.ldap_search_filter,
            "attr_map": merged_map,
        }
    except Exception as e:
        logger.error("讀取 LDAP 配置失敗: %s", e)
        return {"enabled": False}


def _get_attr_value(attrs, attr_name):
    val = attrs.get(attr_name, [])
    if not val:
        return ""
    if isinstance(val, list):
        first = val[0]
        if isinstance(first, bytes):
            return first.decode("utf-8", errors="replace")
        return str(first)
    if isinstance(val, bytes):
        return val.decode("utf-8", errors="replace")
    return str(val)


class Command(BaseCommand):
    help = "從 LDAP 同步用戶到本地資料庫。"

    def handle(self, *args, **options):
        ldap_config = _get_ldap_config()
        if not ldap_config["enabled"]:
            self.stdout.write(self.style.ERROR("LDAP 未啟用，請在站點設定中啟用 LDAP。"))
            return

        try:
            conn = ldap.initialize(ldap_config["server_uri"])
            conn.protocol_version = ldap.VERSION3
            conn.set_option(ldap.OPT_REFERRALS, 0)

            bind_dn = ldap_config["bind_dn"]
            bind_pw = ldap_config["bind_password"]
            if bind_dn:
                conn.simple_bind_s(bind_dn, bind_pw)

            search_base = ldap_config["search_base"]
            search_filter = ldap_config["search_filter"]
            attr_map = ldap_config["attr_map"]
            attr_list = list(set(attr_map.values()))

            result = conn.search_s(
                search_base,
                ldap.SCOPE_SUBTREE,
                search_filter,
                attr_list,
            )

            synced = 0
            created = 0

            for dn, attrs in result:
                username = _get_attr_value(attrs, attr_map.get("username", "uid"))
                email = _get_attr_value(attrs, attr_map.get("email", "mail"))
                alias = _get_attr_value(attrs, attr_map.get("alias", "cn"))

                if not username and not email:
                    continue

                user = User.objects.filter(email=email).first() if email else None
                if not user and alias:
                    user = User.objects.filter(alias=alias).first()
                if not user and username:
                    user = User.objects.filter(username=username).first()

                if user:
                    updated = False
                    if username and user.username != username:
                        user.username = username
                        updated = True
                    if alias and user.alias != alias:
                        user.alias = alias
                        updated = True
                    if email and user.email != email:
                        user.email = email
                        updated = True
                    if user.source != "ldap":
                        user.source = "ldap"
                        updated = True
                    if updated:
                        user.save(update_fields=["username", "alias", "email", "source"])
                        synced += 1
                else:
                    User.objects.create(
                        username=username or email,
                        alias=alias,
                        email=email,
                        role=User.Role.VIEWER,
                        is_active=True,
                        source="ldap",
                    )
                    created += 1
                    self.stdout.write(f"  創建新用戶: {email or username} ({alias})")

            conn.unbind_s()

            self.stdout.write(self.style.SUCCESS(
                f"同步完成：新建 {created} 人，更新 {synced} 人。"
            ))

        except ldap.SERVER_DOWN:
            self.stdout.write(self.style.ERROR("LDAP 伺服器無法連接。"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"同步失敗: {e}"))
