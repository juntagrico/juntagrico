from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.test import override_settings
from django.urls import reverse

from juntagrico.util.auth import set_login_error

from . import JuntagricoTestCase

PASSWORD = 'Login-Hook-Password-2026'
REFUSED = 'Melde dich mit deinem Passkey an.'


class RefusingBackend(ModelBackend):
    """Like an addon: refuses the password login of verified credentials with an explanation"""

    def authenticate(self, request, username=None, password=None, **kwargs):
        user = User.objects.filter(member__email__iexact=username).first()
        if user is not None and password is not None and user.check_password(password):
            set_login_error(request, REFUSED)
            raise PermissionDenied
        return None


@override_settings(AUTHENTICATION_BACKENDS=[
    'juntagrico.tests.test_login_hooks.RefusingBackend',
    'juntagrico.util.auth.AuthenticateWithEmail',
])
class LoginErrorHookTests(JuntagricoTestCase):
    def setUp(self):
        super().setUp()
        self.member.user.set_password(PASSWORD)
        self.member.user.save()

    def login(self, password):
        return self.client.post(reverse('login'), {'username': self.member.email, 'password': password})

    def testRefusedLoginShowsMessage(self):
        response = self.login(PASSWORD)
        self.assertContains(response, REFUSED)
        self.assertNotIn('_auth_user_id', self.client.session)

    def testWrongPasswordShowsGenericError(self):
        response = self.login('wrong')
        self.assertNotContains(response, REFUSED)
        self.assertContains(response, 'Sorry, das ist kein gültiges Login')


class LoginTemplateTests(JuntagricoTestCase):
    def testAutocomplete(self):
        self.client.logout()
        response = self.client.get(reverse('login'))
        self.assertContains(response, 'autocomplete="username"')
        self.assertContains(response, 'autocomplete="current-password"')
