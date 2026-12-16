from django.urls import path

from .views import LDAPTestView, SiteConfigView, TranslateProxyView

app_name = "sitesettings"

urlpatterns = [
    path("", SiteConfigView.as_view(), name="site-config"),
    path("test-ldap/", LDAPTestView.as_view(), name="test-ldap"),
    path("translate/", TranslateProxyView.as_view(), name="translate-proxy"),
]
