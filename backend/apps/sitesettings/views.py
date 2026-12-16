import asyncio
import hashlib
import hmac
import json
import time
import urllib.parse
import uuid

import requests
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsSuperAdmin

from .models import SiteSetting
from .serializers import SiteSettingSerializer

try:
    import ldap
    HAS_LDAP = True
except ImportError:
    HAS_LDAP = False


class SiteConfigView(APIView):
    """站點設定：GET 公開（前端啟動時套用 logo/favicon）；PUT 僅超管。

    logo / favicon 為「媒體庫」檔案的相對 URL。上傳請走 /api/media/（自動入庫），
    再將回傳的 path 設為此處的 logo / favicon。
    """

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsAuthenticated(), IsSuperAdmin()]

    def get(self, request):
        s = SiteSetting.get_solo()
        return Response(
            SiteSettingSerializer(s, context={"request": request}).data
        )

    def put(self, request):
        s = SiteSetting.get_solo()
        serializer = SiteSettingSerializer(
            s, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            SiteSettingSerializer(s, context={"request": request}).data
        )


class LDAPTestView(APIView):
    """測試 LDAP 連接是否成功（僅超管）。"""

    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def post(self, request):
        if not HAS_LDAP:
            return Response(
                {"success": False, "message": "python-ldap 未安裝，LDAP 功能不可用。請在容器中執行: pip install python-ldap django-auth-ldap"},
                status=400,
            )

        data = request.data
        server_uri = data.get("ldap_server_uri", "")
        bind_dn = data.get("ldap_bind_dn", "")
        bind_password = data.get("ldap_bind_password", "")
        search_base = data.get("ldap_search_base", "")
        search_filter = data.get("ldap_search_filter", "")

        if not server_uri:
            return Response({"success": False, "message": "請提供 LDAP 伺服器位址。"}, status=400)

        try:
            conn = ldap.initialize(server_uri)
            conn.protocol_version = ldap.VERSION3
            conn.set_option(ldap.OPT_REFERRALS, 0)
            conn.set_option(ldap.OPT_NETWORK_TIMEOUT, 10)

            # 嘗試 bind
            if bind_dn:
                conn.simple_bind_s(bind_dn, bind_password)

            # 嘗試搜索
            if search_base and search_filter:
                result = conn.search_s(
                    search_base,
                    ldap.SCOPE_SUBTREE,
                    search_filter % {"user": "test"},
                    ["dn"],
                )
                conn.unbind_s()
                return Response({
                    "success": True,
                    "message": f"LDAP 連接成功，搜索返回 {len(result)} 條結果（測試過濾）。",
                })

            conn.unbind_s()
            return Response({
                "success": True,
                "message": "LDAP 連接成功。",
            })

        except ldap.SERVER_DOWN:
            return Response({"success": False, "message": "無法連接 LDAP 伺服器，請檢查伺服器位址。"}, status=400)
        except ldap.INVALID_CREDENTIALS:
            return Response({"success": False, "message": "綁定 DN 或密碼錯誤。"}, status=400)
        except ldap.INVALID_SYNTAX:
            return Response({"success": False, "message": "搜索過濾語法錯誤，請檢查格式。"}, status=400)
        except ldap.TIMEOUT:
            return Response({"success": False, "message": "LDAP 連接超時。"}, status=400)
        except Exception as e:
            return Response({"success": False, "message": f"測試失敗: {str(e)}"}, status=400)


class TranslateProxyView(APIView):
    """翻譯代理：解決瀏覽器 CORS 限制，支持騰訊/百度/火山。"""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        provider = request.data.get("provider")
        text = request.data.get("text", "")
        source_lang = request.data.get("source_lang", "zh")
        target_lang = request.data.get("target_lang", "en")
        keys = request.data.get("keys", {})

        if not text:
            return Response({"error": "text is required"}, status=400)

        try:
            if provider == "tencent":
                result = self._translate_tencent(text, source_lang, target_lang, keys)
            elif provider == "baidu":
                result = self._translate_baidu(text, source_lang, target_lang, keys)
            elif provider == "volc":
                result = self._translate_volc(text, source_lang, target_lang, keys)
            elif provider == "google":
                result = self._translate_google_free(text, source_lang, target_lang)
            else:
                return Response({"error": f"Unsupported provider: {provider}"}, status=400)
            return Response({"translated": result})
        except Exception as e:
            return Response({"error": str(e)}, status=400)

    def _translate_tencent(self, text, source_lang, target_lang, keys):
        secret_id = keys.get("secretId", "")
        secret_key = keys.get("secretKey", "")
        if not secret_id or not secret_key:
            raise ValueError("Missing Tencent credentials")

        service = "tmt"
        action = "TextTranslate"
        version = "2018-03-21"
        region = "ap-guangzhou"
        endpoint = "https://tmt.tencentcloudapi.com"
        payload = {
            "SourceText": text,
            "Source": source_lang,
            "Target": target_lang,
            "ProjectId": 0,
        }

        timestamp = int(time.time())
        date = time.strftime("%Y-%m-%d", time.gmtime(timestamp))

        # 構建規範化請求串
        http_request_method = "POST"
        canonical_uri = "/"
        canonical_querystring = ""
        content_type = "application/json; charset=utf-8"
        canonical_headers = f"content-type:{content_type}\nhost:tmt.tencentcloudapi.com\nx-tc-action:{action.lower()}\n"
        signed_headers = "content-type;host;x-tc-action"
        hashed_payload = hashlib.sha256(json.dumps(payload).encode("utf-8")).hexdigest()
        canonical_request = (
            f"{http_request_method}\n{canonical_uri}\n{canonical_querystring}\n"
            f"{canonical_headers}\n{signed_headers}\n{hashed_payload}"
        )

        algorithm = "TC3-HMAC-SHA256"
        credential_scope = f"{date}/{service}/tc3_request"
        hashed_request = hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()
        string_to_sign = f"{algorithm}\n{timestamp}\n{credential_scope}\n{hashed_request}"

        def _hmac_sha256(key, msg):
            return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()

        secret_date = _hmac_sha256(("TC3" + secret_key).encode("utf-8"), date)
        secret_service = _hmac_sha256(secret_date, service)
        secret_signing = _hmac_sha256(secret_service, "tc3_request")
        signature = hmac.new(secret_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

        authorization = (
            f"{algorithm} "
            f"Credential={secret_id}/{credential_scope}, "
            f"SignedHeaders={signed_headers}, "
            f"Signature={signature}"
        )

        headers = {
            "Authorization": authorization,
            "Content-Type": content_type,
            "Host": "tmt.tencentcloudapi.com",
            "X-TC-Action": action,
            "X-TC-Version": version,
            "X-TC-Timestamp": str(timestamp),
            "X-TC-Region": region,
        }

        resp = requests.post(endpoint, headers=headers, json=payload, timeout=10)
        data = resp.json()
        if data.get("Response", {}).get("Error"):
            raise ValueError(data["Response"]["Error"]["Message"])
        return data.get("Response", {}).get("TargetText", "")

    # 百度翻譯語言代碼映射
    BAIDU_LANG_MAP = {
        "zh-TW": "cht",
        "zh-tw": "cht",
        "zh": "zh",
        "en": "en",
        "pt": "pt",
        "ja": "jp",
        "ko": "kor",
        "fr": "fra",
        "es": "spa",
        "de": "de",
        "it": "it",
        "ru": "ru",
        "ar": "ara",
        "th": "th",
    }

    def _translate_baidu(self, text, source_lang, target_lang, keys):
        app_id = keys.get("appId", "")
        api_key = keys.get("apiKey", "")
        secret_key = keys.get("secretKey", "")
        if not api_key or not secret_key:
            raise ValueError("Missing Baidu credentials")

        # 語言代碼映射
        sl = self.BAIDU_LANG_MAP.get(source_lang, source_lang)
        tl = self.BAIDU_LANG_MAP.get(target_lang, target_lang)

        # 1. 獲取 access_token
        token_resp = requests.post(
            "https://aip.baidubce.com/oauth/2.0/token",
            params={
                "grant_type": "client_credentials",
                "client_id": api_key,
                "client_secret": secret_key,
            },
            timeout=10,
        )
        token_data = token_resp.json()
        access_token = token_data.get("access_token")
        if not access_token:
            raise ValueError(f"Failed to get access_token: {token_data.get('error_description', 'Unknown error')}")

        # 2. 調用翻譯接口
        resp = requests.post(
            f"https://aip.baidubce.com/rpc/2.0/mt/texttrans/v1?access_token={access_token}",
            json={"q": text, "from": sl, "to": tl},
            headers={"Content-Type": "application/json;charset=utf-8"},
            timeout=10,
        )
        data = resp.json()
        result = data.get("result", {})
        translations = result.get("trans_result", [])
        if not translations:
            error_msg = data.get("error_msg", "")
            if error_msg:
                raise ValueError(error_msg)
            raise ValueError("Empty translation result")
        return "\n".join(t.get("dst", "") for t in translations)

    def _translate_volc(self, text, source_lang, target_lang, keys):
        access_key = keys.get("accessKey", "")
        secret_key = keys.get("secretKey", "")
        if not access_key or not secret_key:
            raise ValueError("Missing Volc credentials")

        host = "translate.volcengineapi.com"
        service = "translate"
        region = "cn-north-1"

        body = {
            "SourceLanguage": source_lang.split("-")[0],
            "TargetLanguage": target_lang.split("-")[0],
            "TextList": [text],
            "Scene": "general",
            "FormatType": "text",
        }

        body_str = json.dumps(body, separators=(",", ":"))
        body_hash = hashlib.sha256(body_str.encode("utf-8")).hexdigest()

        now = time.gmtime()
        x_date = time.strftime("%Y%m%dT%H%M%SZ", now)
        date_short = x_date[:8]  # YYYYMMDD

        # 規範化查詢串
        query_params = {
            "Action": "TranslateText",
            "Version": "2020-06-01",
        }
        canonical_querystring = urllib.parse.urlencode(sorted(query_params.items()))

        # 規範化 Header
        signed_headers = "content-type;host;x-date"
        canonical_headers = (
            f"content-type:application/json\n"
            f"host:{host}\n"
            f"x-date:{x_date}\n"
        )

        # 規範請求串
        canonical_request = (
            f"POST\n/\n{canonical_querystring}\n"
            f"{canonical_headers}\n"
            f"{signed_headers}\n"
            f"{body_hash}"
        )

        # 待簽名串
        hashed_request = hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()
        credential_scope = f"{date_short}/{region}/{service}/request"
        string_to_sign = f"HMAC-SHA256\n{x_date}\n{credential_scope}\n{hashed_request}"

        # 密鑰派生
        k_date = hmac.new(secret_key.encode("utf-8"), date_short.encode("utf-8"), hashlib.sha256).digest()
        k_region = hmac.new(k_date, region.encode("utf-8"), hashlib.sha256).digest()
        k_service = hmac.new(k_region, service.encode("utf-8"), hashlib.sha256).digest()
        k_signing = hmac.new(k_service, b"request", hashlib.sha256).digest()
        signature = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

        authorization = f"HMAC-SHA256 Credential={access_key}/{credential_scope}, SignedHeaders={signed_headers}, Signature={signature}"

        headers = {
            "Host": host,
            "Content-Type": "application/json",
            "X-Date": x_date,
            "X-Content-Sha256": body_hash,
            "Authorization": authorization,
        }

        resp = requests.post(
            f"https://{host}/?{canonical_querystring}",
            headers=headers,
            data=body_str,
            timeout=10,
        )
        data = resp.json()
        print(f"[volc] status={resp.status_code}, response={json.dumps(data, ensure_ascii=False)[:500]}")

        if resp.status_code != 200:
            error_msg = data.get("ResponseMetadata", {}).get("Error", {}).get("Message", f"HTTP {resp.status_code}")
            raise ValueError(f"火山翻譯API錯誤: {error_msg}")

        if data.get("ResponseMetadata", {}).get("Error"):
            raise ValueError(data["ResponseMetadata"]["Error"]["Message"])
        translations = data.get("TranslationList", [])
        if not translations:
            raise ValueError("火山翻譯返回結果為空")
        return translations[0].get("Translation", "")

    # Google 翻譯語言代碼映射
    GOOGLE_LANG_MAP = {
        "zh-hans": "zh-cn",
        "zh-hant": "zh-tw",
        "zh": "zh-cn",
        "zh-TW": "zh-tw",
        "en": "en",
        "pt": "pt",
    }

    def _translate_google_free(self, text, source_lang, target_lang):
        try:
            from googletrans import Translator
            translator = Translator()
            src = self.GOOGLE_LANG_MAP.get(source_lang, source_lang)
            dest = self.GOOGLE_LANG_MAP.get(target_lang, target_lang)
            result = translator.translate(text, src=src, dest=dest)
            return result.text
        except Exception as e:
            raise ValueError(f"Google 翻譯失敗: {str(e)}")
