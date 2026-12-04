"""
Passkeys (WebAuthn) as login, with django-otp-webauthn.

Enabled when ``django_otp_webauthn`` is in INSTALLED_APPS (``pip install juntagrico[passkeys]``), see the docs.
This module must not import django_otp_webauthn: it is used when the app is not installed too.
"""
from django.apps import apps

from juntagrico.config import Config


def enabled():
    return apps.is_installed('django_otp_webauthn')


def replaces_password():
    """
    If true, accounts with a passkey can not log in with their password any more (production).
    Set PASSKEYS = {'replace_password': False} e.g. on staging to test and debug with passwords.
    """
    return enabled() and Config.passkeys('replace_password')


def credentials(user):
    """Confirmed passkeys of the user"""
    from django_otp_webauthn.utils import get_credential_model
    return get_credential_model().objects.filter(user=user, confirmed=True)


def has_passkey(user):
    return enabled() and user.is_authenticated and credentials(user).exists()


def password_replaced(user):
    """The password of the user does not work any more: no login with it and no password reset"""
    return replaces_password() and has_passkey(user)
