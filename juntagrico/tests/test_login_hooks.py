from django.urls import reverse

from . import JuntagricoTestCase


class LoginTemplateTests(JuntagricoTestCase):
    def testAutocomplete(self):
        self.client.logout()
        response = self.client.get(reverse('login'))
        self.assertContains(response, 'autocomplete="username"')
        self.assertContains(response, 'autocomplete="current-password"')
