import hashlib
import json
import os
from base64 import urlsafe_b64encode
from unittest.mock import patch

import cbor2
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec

from django.contrib.auth.models import User
from django.core import mail
from django.test import override_settings
from django.urls import reverse
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django_otp_webauthn.models import WebAuthnCredential

from juntagrico.config import Config
from juntagrico.entity.member import Member
from juntagrico.passkeys.backends import PasskeyBackend
from juntagrico.passkeys.helpers import PasskeyHelper

from . import JuntagricoTestCase

PASSWORD = 'Passkey-Test-Password-2026'


class PasskeyTestCase(JuntagricoTestCase):
    """
    The WebAuthn ceremonies are signed by an authenticator in the browser. The tests replace the verification of the
    signed data (PasskeyHelper.authenticate_complete and register_complete) and test everything around it.
    """

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        for member in (cls.member, cls.member2, cls.admin):
            member.confirmed = True
            member.save()
            member.user.set_password(PASSWORD)
            member.user.save()

    @staticmethod
    def create_passkey(member, name='Test passkey'):
        return WebAuthnCredential.objects.create(
            user=member.user, name=name, credential_id=force_bytes(f'credential-{member.pk}-{name}'),
            public_key=b'public-key', sign_count=0,
        )

    def password_login(self, member, url='login'):
        self.client.logout()
        return self.client.post(reverse(url), {'username': member.email, 'password': PASSWORD})

    def logged_in_user_id(self):
        return self.client.session.get('_auth_user_id')

    def passkey_login(self, passkey, next_url=''):
        """Login with a passkey as the script of django-otp-webauthn does it"""
        self.client.logout()
        response = self.client.post(reverse('otp_webauthn:credential-authentication-begin'))
        self.assertEqual(response.status_code, 200, response.content)
        with patch.object(PasskeyHelper, 'authenticate_complete', return_value=passkey):
            url = reverse('otp_webauthn:credential-authentication-complete')
            if next_url:
                url += f'?next={next_url}'
            return self.client.post(url, data='{}', content_type='application/json')


class PasskeyLoginTests(PasskeyTestCase):
    def test_login_page(self):
        response = self.client.get(reverse('login'))
        self.assertContains(response, 'id="passkey-verification-placeholder"')
        self.assertContains(response, 'id="passkey-verification-button"')
        self.assertContains(response, 'otp_webauthn_auth.js')
        # the passkeys are offered in the email field
        self.assertContains(response, '"autocompleteLoginFieldSelector": "input[name=\'username\']"')

    def test_begin_authentication(self):
        response = self.client.post(reverse('otp_webauthn:credential-authentication-begin'))
        self.assertEqual(response.status_code, 200)
        options = response.json()
        self.assertEqual(options['rpId'], 'localhost')
        self.assertTrue(options['challenge'])
        # discoverable passkeys: no list of accounts for anonymous visitors
        self.assertEqual(options.get('allowCredentials', []), [])

    def test_login(self):
        passkey = self.create_passkey(self.member)
        response = self.passkey_login(passkey, next_url='/my/profile')
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()['redirect_url'], '/my/profile')
        self.assertEqual(self.logged_in_user_id(), str(self.member.user.pk))
        # no redirect to other sites
        response = self.passkey_login(passkey, next_url='https://example.org/')
        self.assertEqual(response.json()['redirect_url'], '/')

    def test_login_without_state(self):
        # the challenge of the begin request is required: no replay of old responses
        passkey = self.create_passkey(self.member)
        with patch.object(PasskeyHelper, 'authenticate_complete', return_value=passkey):
            response = self.client.post(
                reverse('otp_webauthn:credential-authentication-complete'), data='{}', content_type='application/json'
            )
        self.assertEqual(response.status_code, 400)
        self.assertIsNone(self.logged_in_user_id())

    def test_inactive_member(self):
        passkey = self.create_passkey(self.inactive_member)
        response = self.passkey_login(passkey)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()['code'], 'user_disabled')
        self.assertIsNone(self.logged_in_user_id())

    def test_user_without_member(self):
        user = User.objects.create_user('without_member')
        passkey = WebAuthnCredential.objects.create(
            user=user, credential_id=b'without-member', public_key=b'public-key', sign_count=0
        )
        response = self.passkey_login(passkey)
        self.assertEqual(response.status_code, 403)
        self.assertIsNone(self.logged_in_user_id())

    def test_unconfirmed_email(self):
        passkey = self.create_passkey(self.member)
        Member.objects.filter(pk=self.member.pk).update(confirmed=False)
        response = self.passkey_login(WebAuthnCredential.objects.get(pk=passkey.pk))
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()['code'], 'mail_unconfirmed')
        self.assertIsNone(self.logged_in_user_id())
        # like the login with password: the confirmation is sent again
        self.assertEqual(len(mail.outbox), 1)


class PasskeyBackendTests(PasskeyTestCase):
    """The login view rejects these accounts before, the backend also does for any other use of authenticate"""

    def test_active_member(self):
        self.assertTrue(PasskeyBackend().user_can_authenticate(self.member.user))

    def test_inactive_member(self):
        self.assertFalse(PasskeyBackend().user_can_authenticate(self.inactive_member.user))

    def test_inactive_user(self):
        self.member.user.is_active = False
        self.assertFalse(PasskeyBackend().user_can_authenticate(self.member.user))

    def test_user_without_member(self):
        user = User.objects.create_user('without_member')
        self.assertFalse(PasskeyBackend().user_can_authenticate(user))


class PasswordReplacedTests(PasskeyTestCase):
    def test_password_login_without_passkey(self):
        self.password_login(self.member)
        self.assertEqual(self.logged_in_user_id(), str(self.member.user.pk))

    def test_no_password_login_with_passkey(self):
        self.create_passkey(self.member)
        response = self.password_login(self.member)
        self.assertIsNone(self.logged_in_user_id())
        self.assertContains(response, 'Für dein Konto ist ein Passkey eingerichtet')

    def test_wrong_password_does_not_reveal_passkey(self):
        self.create_passkey(self.member)
        self.client.logout()
        response = self.client.post(reverse('login'), {'username': self.member.email, 'password': 'wrong'})
        self.assertNotContains(response, 'Passkey eingerichtet')

    def test_no_admin_login_with_passkey(self):
        self.create_passkey(self.admin)
        response = self.password_login(self.admin, url='admin:login')
        self.assertIsNone(self.logged_in_user_id())
        self.assertContains(response, 'Für dein Konto ist ein Passkey eingerichtet')
        # without passkey, the admin login works
        WebAuthnCredential.objects.all().delete()
        self.password_login(self.admin, url='admin:login')
        self.assertEqual(self.logged_in_user_id(), str(self.admin.user.pk))

    @override_settings(PASSKEYS={'replace_password': False})
    def test_password_login_on_staging(self):
        # e.g. on staging: passkeys in addition to the password, to test and debug efficiently
        self.create_passkey(self.member)
        self.password_login(self.member)
        self.assertEqual(self.logged_in_user_id(), str(self.member.user.pk))

    def reset_link(self, member):
        return reverse('password_reset_confirm', args=[
            urlsafe_base64_encode(force_bytes(member.user.pk)), default_token_generator.make_token(member.user)
        ])

    def request_reset(self, member):
        self.client.logout()
        mail.outbox = []
        return self.client.post(reverse('password_reset'), {'email': member.email}, follow=True)

    def test_login_message_names_contact(self):
        self.create_passkey(self.member)
        response = self.password_login(self.member)
        self.assertContains(response, Config.contacts('for_members'))

    def test_reset_without_passkey(self):
        self.create_passkey(self.member2)  # only the passkeys of the account count
        self.request_reset(self.member)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('/accounts/reset/', mail.outbox[0].body)

    def test_no_reset_with_passkey(self):
        self.create_passkey(self.member)
        with_passkey = self.request_reset(self.member)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.member.email])
        self.assertNotIn('/accounts/reset/', mail.outbox[0].body)
        self.assertIn('Passkey', mail.outbox[0].body)
        self.assertIn(Config.contacts('for_members'), mail.outbox[0].body)
        # the page does not reveal whether an account has a passkey
        without_passkey = self.request_reset(self.member2)
        self.assertEqual(with_passkey.redirect_chain, without_passkey.redirect_chain)
        self.assertEqual(with_passkey.content, without_passkey.content)

    def test_reset_link_refused_with_passkey(self):
        # e.g. a link requested before the passkey was added
        url = self.reset_link(self.member)
        self.create_passkey(self.member)
        self.client.logout()
        response = self.client.get(url, follow=True)  # redirects to the url with set-password
        self.assertContains(response, 'kann das Passwort nicht')
        self.assertContains(response, Config.contacts('for_members'))
        self.assertNotContains(response, 'new_password1')
        new_password = 'New-Passkey-Test-Password-2026'
        self.client.post(response.redirect_chain[-1][0], {'new_password1': new_password, 'new_password2': new_password})
        self.member.user.refresh_from_db()
        self.assertTrue(self.member.user.check_password(PASSWORD))
        self.assertFalse(self.member.user.check_password(new_password))

    def test_reset_after_admin_deleted_passkeys(self):
        # lost passkeys: the administration deletes them, then the reset works again
        self.create_passkey(self.member)
        WebAuthnCredential.objects.filter(user=self.member.user).delete()
        self.request_reset(self.member)
        self.assertIn('/accounts/reset/', mail.outbox[0].body)

    @override_settings(PASSKEYS={'replace_password': False})
    def test_reset_on_staging_keeps_passkeys(self):
        passkey = self.create_passkey(self.member)
        self.request_reset(self.member)
        self.assertIn('/accounts/reset/', mail.outbox[0].body)
        response = self.client.get(self.reset_link(self.member), follow=True)
        new_password = 'New-Passkey-Test-Password-2026'
        self.client.post(response.redirect_chain[-1][0], {'new_password1': new_password, 'new_password2': new_password})
        self.member.user.refresh_from_db()
        self.assertTrue(self.member.user.check_password(new_password))
        self.assertTrue(WebAuthnCredential.objects.filter(pk=passkey.pk).exists())

    def test_password_change_keeps_passkeys(self):
        passkey = self.create_passkey(self.member)
        self.passkey_login(passkey)
        new_password = 'Changed-Passkey-Test-Password-2026'
        self.client.post(reverse('password'), {
            'old_password': PASSWORD, 'new_password1': new_password, 'new_password2': new_password,
        })
        self.assertTrue(WebAuthnCredential.objects.filter(pk=passkey.pk).exists())


class PasskeyManagementTests(PasskeyTestCase):
    def begin_registration(self):
        return self.client.post(reverse('otp_webauthn:credential-registration-begin'))

    def test_register_requires_login(self):
        self.assertEqual(self.begin_registration().status_code, 403)

    def test_register(self):
        self.client.force_login(self.member.user)
        response = self.begin_registration()
        self.assertEqual(response.status_code, 200, response.content)
        options = response.json()
        # the passkey managers show email and name of the member
        self.assertEqual(options['user']['name'], self.member.email)
        self.assertEqual(options['user']['displayName'], f'{self.member.first_name} {self.member.last_name}')
        self.assertEqual(options['rp'], {'id': 'localhost', 'name': 'Juntagrico'})

        def register_complete(helper, user, state, data):
            return self.create_passkey(user.member)

        with patch.object(PasskeyHelper, 'register_complete', register_complete):
            response = self.client.post(
                reverse('otp_webauthn:credential-registration-complete'), data='{}', content_type='application/json'
            )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertTrue(WebAuthnCredential.objects.filter(user=self.member.user).exists())

    def test_no_registration_while_impersonating(self):
        # the passkey of the impersonator would log in to the account of the impersonated member
        self.client.force_login(self.admin.user)
        self.client.get(reverse('impersonate-start', args=[self.member.user.pk]))
        response = self.begin_registration()
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()['code'], 'impersonating')
        response = self.client.get(reverse('passkeys'))
        self.assertNotContains(response, 'id="passkey-register-button"')

    def test_list(self):
        self.create_passkey(self.member, name='Laptop')
        self.create_passkey(self.member2, name='Other phone')
        response = self.assertGet(reverse('passkeys'))
        self.assertContains(response, 'Laptop')
        self.assertNotContains(response, 'Other phone')
        self.assertContains(response, 'id="passkey-register-button"')
        self.assertContains(response, 'otp_webauthn_register.js')
        self.assertContains(response, 'kannst du dich nicht mehr mit deinem Passwort anmelden')

    def test_delete(self):
        own = self.create_passkey(self.member)
        other = self.create_passkey(self.member2)
        # only own passkeys
        self.assertPost(reverse('passkey-delete', args=[other.pk]), code=404)
        self.assertTrue(WebAuthnCredential.objects.filter(pk=other.pk).exists())
        self.assertPost(reverse('passkey-delete', args=[own.pk]), code=302)
        self.assertFalse(WebAuthnCredential.objects.filter(pk=own.pk).exists())
        # POST only
        self.assertGet(reverse('passkey-delete', args=[other.pk]), code=405)

    def test_no_delete_while_impersonating(self):
        passkey = self.create_passkey(self.member)
        self.client.force_login(self.admin.user)
        self.client.get(reverse('impersonate-start', args=[self.member.user.pk]))
        self.client.post(reverse('passkey-delete', args=[passkey.pk]))
        self.assertTrue(WebAuthnCredential.objects.filter(pk=passkey.pk).exists())

    def test_admin(self):
        # administrators can delete passkeys, e.g. if a member lost them
        passkey = self.create_passkey(self.member, name='Lost phone')
        response = self.assertGet(reverse('admin:django_otp_webauthn_webauthncredential_changelist'), member=self.admin)
        self.assertContains(response, 'Lost phone')
        self.assertGet(reverse('admin:django_otp_webauthn_webauthncredential_delete', args=[passkey.pk]),
                       member=self.admin)
        # members without permission can not see them
        self.assertGet(reverse('admin:django_otp_webauthn_webauthncredential_changelist'), member=self.member2,
                       code=302)

    def test_profile_link(self):
        self.assertContains(self.assertGet(reverse('profile')), reverse('passkeys'))


class PasskeyInvitationTests(PasskeyTestCase):
    def test_invitation(self):
        response = self.assertGet(reverse('home'))
        self.assertContains(response, 'passkey-invitation')
        # later: hidden until the next login
        self.assertPost(reverse('passkey-invitation-dismiss'), data={'next': reverse('home')}, code=302)
        self.client.force_login(self.member.user)
        self.assertNotContains(self.client.get(reverse('home')), 'passkey-invitation')

    def test_no_invitation_with_passkey(self):
        self.create_passkey(self.member)
        self.assertNotContains(self.assertGet(reverse('home')), 'passkey-invitation')

    @override_settings(PASSKEYS={'invitation': False})
    def test_invitation_disabled(self):
        self.assertNotContains(self.assertGet(reverse('home')), 'passkey-invitation')

    def test_dismiss_redirect_stays_on_site(self):
        self.client.force_login(self.member.user)
        response = self.client.post(reverse('passkey-invitation-dismiss'), {'next': 'https://example.org/'})
        self.assertEqual(response.url, reverse('home'))


class PasskeysDisabledTests(PasskeyTestCase):
    def test_pages_without_passkeys(self):
        with patch('juntagrico.passkeys.enabled', return_value=False):
            response = self.client.get(reverse('login'))
            self.assertNotContains(response, 'passkey')
            for url in ('home', 'profile'):
                self.assertNotContains(self.assertGet(reverse(url)), 'passkey')
            # password login works for accounts with passkeys, e.g. after removing the app
            self.create_passkey(self.member)
            self.password_login(self.member)
            self.assertEqual(self.logged_in_user_id(), str(self.member.user.pk))


def b64encode(data):
    return urlsafe_b64encode(data).rstrip(b'=').decode()


class SoftAuthenticator:
    """
    Minimal platform authenticator with a P-256 key and attestation "none", as a browser with a passkey manager.
    Creates the signed responses that the script of django-otp-webauthn sends to the server.
    """
    origin = 'http://localhost:8000'

    def __init__(self):
        self.key = ec.generate_private_key(ec.SECP256R1())
        self.credential_id = os.urandom(32)
        self.user_handle = None
        self.sign_count = 0

    def client_data(self, ceremony, challenge):
        return json.dumps({
            'type': ceremony, 'challenge': challenge, 'origin': self.origin, 'crossOrigin': False,
        }).encode()

    def auth_data(self, rp_id, flags, attested=b''):
        return hashlib.sha256(rp_id.encode()).digest() + bytes([flags]) + self.sign_count.to_bytes(4, 'big') + attested

    def create(self, options):
        self.user_handle = options['user']['id']
        numbers = self.key.public_key().public_numbers()
        cose_key = cbor2.dumps({1: 2, 3: -7, -1: 1, -2: numbers.x.to_bytes(32, 'big'), -3: numbers.y.to_bytes(32, 'big')})
        attested = bytes(16) + len(self.credential_id).to_bytes(2, 'big') + self.credential_id + cose_key
        # flags: user present, user verified, attested credential data
        auth_data = self.auth_data(options['rp']['id'], 0x45, attested)
        return {
            'id': b64encode(self.credential_id), 'rawId': b64encode(self.credential_id), 'type': 'public-key',
            'authenticatorAttachment': 'platform',
            'response': {
                'clientDataJSON': b64encode(self.client_data('webauthn.create', options['challenge'])),
                'attestationObject': b64encode(cbor2.dumps({'fmt': 'none', 'attStmt': {}, 'authData': auth_data})),
                'transports': ['internal'],
            },
            'clientExtensionResults': {'credProps': {'rk': True}},
        }

    def get(self, options):
        self.sign_count += 1
        # flags: user present, user verified
        auth_data = self.auth_data(options['rpId'], 0x05)
        client_data = self.client_data('webauthn.get', options['challenge'])
        signature = self.key.sign(auth_data + hashlib.sha256(client_data).digest(), ec.ECDSA(hashes.SHA256()))
        return {
            'id': b64encode(self.credential_id), 'rawId': b64encode(self.credential_id), 'type': 'public-key',
            'authenticatorAttachment': 'platform',
            'response': {
                'clientDataJSON': b64encode(client_data),
                'authenticatorData': b64encode(auth_data),
                'signature': b64encode(signature),
                'userHandle': self.user_handle,
            },
            'clientExtensionResults': {},
        }


class PasskeyCeremonyTests(PasskeyTestCase):
    """Registration and login with real signed WebAuthn responses, without replacing the verification"""

    def post_json(self, url_name, data=None):
        return self.client.post(reverse(url_name), data=json.dumps(data or {}), content_type='application/json')

    def register(self, authenticator):
        options = self.post_json('otp_webauthn:credential-registration-begin').json()
        return self.post_json('otp_webauthn:credential-registration-complete', authenticator.create(options))

    def login(self, authenticator):
        options = self.post_json('otp_webauthn:credential-authentication-begin').json()
        return self.post_json('otp_webauthn:credential-authentication-complete', authenticator.get(options))

    def test_register_and_login(self):
        authenticator = SoftAuthenticator()
        self.client.force_login(self.member.user)
        response = self.register(authenticator)
        self.assertEqual(response.status_code, 200, response.content)
        passkey = WebAuthnCredential.objects.get(user=self.member.user)
        self.assertEqual(bytes(passkey.credential_id), authenticator.credential_id)

        self.client.logout()
        response = self.login(authenticator)
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(self.logged_in_user_id(), str(self.member.user.pk))
        passkey.refresh_from_db()
        self.assertEqual(passkey.sign_count, 1)
        self.assertIsNotNone(passkey.last_used_at)
        # the password does not work any more
        self.password_login(self.member)
        self.assertIsNone(self.logged_in_user_id())

    def test_forged_signature(self):
        authenticator = SoftAuthenticator()
        self.client.force_login(self.member.user)
        self.register(authenticator)
        self.client.logout()
        # another key with the same credential id
        authenticator.key = ec.generate_private_key(ec.SECP256R1())
        response = self.login(authenticator)
        self.assertNotEqual(response.status_code, 200)
        self.assertIsNone(self.logged_in_user_id())

    def test_other_origin(self):
        # a phishing site can not use the passkey
        authenticator = SoftAuthenticator()
        self.client.force_login(self.member.user)
        self.register(authenticator)
        self.client.logout()
        authenticator.origin = 'https://phishing.example.org'
        response = self.login(authenticator)
        self.assertNotEqual(response.status_code, 200)
        self.assertIsNone(self.logged_in_user_id())

    def test_unknown_passkey(self):
        authenticator = SoftAuthenticator()
        authenticator.user_handle = b64encode(b'unknown')
        response = self.login(authenticator)
        self.assertEqual(response.status_code, 404)
        self.assertIsNone(self.logged_in_user_id())
