from django_otp_webauthn.helpers import WebAuthnHelper


class PasskeyHelper(WebAuthnHelper):
    """
    Shows the email and the name of the member in the passkey managers of the browsers and devices.
    """

    def get_credential_name(self, user):
        return user.member.email

    def get_credential_display_name(self, user):
        return f'{user.member.first_name} {user.member.last_name}'
