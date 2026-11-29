from django_otp_webauthn.backends import WebAuthnBackend

from juntagrico.entity.member import Member


class PasskeyBackend(WebAuthnBackend):
    """
    Login with a passkey: like juntagrico.util.auth.AuthenticateWithEmail, only for active members
    """

    def user_can_authenticate(self, user):
        try:
            return super().user_can_authenticate(user) and not user.member.inactive
        except Member.DoesNotExist:
            return False
