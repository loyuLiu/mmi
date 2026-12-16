import logging

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend

logger = logging.getLogger(__name__)

User = get_user_model()

DEFAULT_ATTR_MAP = {
    "username": "uid",
    "email": "mail",
    "alias": "cn",
}

try:
    import ldap
    HAS_LDAP = True
except ImportError:
    HAS_LDAP = False
    logger.warning("python-ldap 未安裝，LDAP 功能不可用。")


def _get_ldap_config():
    """從站點設定讀取 LDAP 配置。"""
    try:
        from apps.sitesettings.models import SiteSetting
        site = SiteSetting.get_solo()
        attr_map = site.ldap_attr_map or {}
        merged_map = {**DEFAULT_ATTR_MAP, **attr_map}
        return {
            "enabled": site.ldap_enabled and HAS_LDAP,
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


class LDAPBackend(ModelBackend):
    """
    自定義 LDAP 認證後端：
    1. 用提供的帳號去 LDAP 搜索用戶
    2. 用找到的 DN + 密碼做 bind 驗證
    3. 驗證成功後根據字段映射提取屬性，在本地資料庫查找/創建用戶
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        ldap_config = _get_ldap_config()
        if not ldap_config["enabled"]:
            return None
        if not username or not password:
            return None

        ldap_user = self._authenticate_ldap(username, password, ldap_config)
        if ldap_user is None:
            return None

        return self._sync_or_create_user(ldap_user, ldap_config)

    def _authenticate_ldap(self, identifier, password, ldap_config):
        """到 LDAP 伺服器驗證身份。"""
        if not HAS_LDAP:
            return None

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
            if "%(user)s" in search_filter:
                search_filter = search_filter % {"user": identifier}

            attr_list = list(set(ldap_config["attr_map"].values()))
            result = conn.search_s(
                search_base,
                ldap.SCOPE_SUBTREE,
                search_filter,
                attr_list,
            )

            if not result:
                logger.info("LDAP: 未找到用戶 %s", identifier)
                return None

            # 根據字段映射查找匹配的用戶
            attr_map = ldap_config["attr_map"]
            for dn, attrs in result:
                # 檢查 username、email、alias 是否匹配
                for field in ["username", "email", "alias"]:
                    ldap_attr = attr_map.get(field, field)
                    val = self._get_attr_value(attrs, ldap_attr)
                    if val and val.lower() == identifier.lower():
                        # 找到匹配用戶，嘗試 bind 驗證密碼
                        try:
                            conn.simple_bind_s(dn, password)
                            return {"dn": dn, "attrs": attrs}
                        except ldap.INVALID_CREDENTIALS:
                            logger.info("LDAP: 密碼錯誤")
                            return None

            logger.info("LDAP: 用戶 %s 未匹配任何記錄", identifier)
            return None

        except ldap.SERVER_DOWN:
            logger.error("LDAP: 伺服器無法連接")
            return None
        except Exception as e:
            logger.error("LDAP: 認證異常 - %s", e)
            return None
        finally:
            try:
                conn.unbind_s()
            except Exception:
                pass

    def _get_attr_value(self, attrs, attr_name):
        """從 LDAP 屬性中提取值。"""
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

    def _sync_or_create_user(self, ldap_info, ldap_config):
        """根據字段映射提取屬性，在本地資料庫查找或創建用戶。"""
        attrs = ldap_info["attrs"]
        attr_map = ldap_config["attr_map"]

        ldap_username = self._get_attr_value(attrs, attr_map.get("username", "uid"))
        email = self._get_attr_value(attrs, attr_map.get("email", "mail"))
        alias = self._get_attr_value(attrs, attr_map.get("alias", "cn"))

        user = None
        if email:
            user = User.objects.filter(email=email).first()
        if not user and alias:
            user = User.objects.filter(alias=alias).first()
        if not user and ldap_username:
            user = User.objects.filter(username=ldap_username).first()

        if user:
            updated = False
            if ldap_username and user.username != ldap_username:
                user.username = ldap_username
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
            return user

        username = ldap_username or alias or email
        user = User.objects.create(
            username=username,
            alias=alias,
            email=email,
            role=User.Role.VIEWER,
            is_active=True,
            source="ldap",
        )
        logger.info("LDAP: 自動創建新用戶 %s", username)
        return user
