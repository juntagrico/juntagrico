from unittest.mock import patch

from django.contrib.admin import AdminSite
from django.test import SimpleTestCase, modify_settings

from juntagrico.admin_sites import JuntagricoAdminSite
from juntagrico.checks import check_admin_site


class AdminSiteCheckTests(SimpleTestCase):
    def test_configured_admin_site(self):
        self.assertEqual(check_admin_site(None), [])

    def test_django_admin_site(self):
        with patch('django.contrib.admin.site', AdminSite()):
            self.assertEqual([warning.id for warning in check_admin_site(None)], ['juntagrico.W001'])

    def test_custom_admin_site(self):
        class CustomAdminSite(JuntagricoAdminSite):
            pass

        with patch('django.contrib.admin.site', CustomAdminSite()):
            self.assertEqual(check_admin_site(None), [])

    @modify_settings(INSTALLED_APPS={'remove': 'juntagrico.apps.JuntagricoAdminConfig'})
    def test_without_admin(self):
        self.assertEqual(check_admin_site(None), [])
