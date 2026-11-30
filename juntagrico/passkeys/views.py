from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _, gettext_lazy
from django.views.decorators.http import require_POST
from django_otp_webauthn import exceptions, views

from juntagrico import passkeys
from juntagrico.config import Config
from juntagrico.entity.member import Member
from juntagrico.mailer import membernotification
from juntagrico.passkeys.helpers import PasskeyHelper


class Impersonating(exceptions.OTPWebAuthnApiError):
    status_code = 403
    default_detail = gettext_lazy('Passkeys können nicht im Namen von jemand anderem verwaltet werden.')
    default_code = 'impersonating'


class AccountInactive(exceptions.OTPWebAuthnApiError):
    status_code = 403
    default_detail = gettext_lazy('Dein Konto ist deaktiviert.')
    default_code = 'user_disabled'


class MailUnconfirmed(exceptions.OTPWebAuthnApiError):
    status_code = 403
    default_detail = gettext_lazy(
        'Deine Mail-Adresse ist nicht bestätigt. Bitte bestätige sie per Klick auf den Link in der E-Mail, '
        'die wir gerade verschickt haben (schaue auch im Spam-Ordner nach).'
    )
    default_code = 'mail_unconfirmed'


def is_impersonating(request):
    return getattr(request, 'impersonator', None) is not None


class HelperMixin:
    def get_helper(self):
        return PasskeyHelper(request=self.request)


class RegistrationMixin(HelperMixin):
    def initial(self, request, *args, **kwargs):
        # before the checks of django-otp-webauthn: the impersonated user has no OTP attributes
        # and the passkey of the impersonator would log in to the account of the impersonated member
        if is_impersonating(request):
            raise Impersonating()
        super().initial(request, *args, **kwargs)


class BeginCredentialRegistrationView(RegistrationMixin, views.BeginCredentialRegistrationView):
    pass


class CompleteCredentialRegistrationView(RegistrationMixin, views.CompleteCredentialRegistrationView):
    pass


class BeginCredentialAuthenticationView(HelperMixin, views.BeginCredentialAuthenticationView):
    pass


class CompleteCredentialAuthenticationView(HelperMixin, views.CompleteCredentialAuthenticationView):
    def check_device_usable(self, device):
        """Same conditions as for the login with password (juntagrico.util.auth.JuntagricoAuthenticationForm)"""
        super().check_device_usable(device)
        try:
            member = device.user.member
        except Member.DoesNotExist as error:
            raise AccountInactive() from error
        if member.inactive:
            raise AccountInactive()
        if not member.confirmed and Config.enforce_mail_confirmation():
            membernotification.email_confirmation(member)
            raise MailUnconfirmed()


@login_required
def passkey_list(request):
    return render(request, 'juntagrico/my/passkeys.html', {
        'passkeys': passkeys.credentials(request.user).order_by('created_at'),
        'replaces_password': passkeys.replaces_password(),
        'contact': Config.contacts('for_members'),
        'impersonating': is_impersonating(request),
    })


@login_required
@require_POST
def passkey_delete(request, passkey_id):
    if is_impersonating(request):
        messages.error(request, Impersonating.default_detail)
    else:
        get_object_or_404(passkeys.credentials(request.user), pk=passkey_id).delete()
        messages.success(request, _('Passkey gelöscht'))
    return redirect('passkeys')


@login_required
@require_POST
def passkey_invitation_dismiss(request):
    # ask again after the next login
    request.session['passkey_invitation_dismissed'] = True
    next_url = request.POST.get('next')
    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(next_url)
    return redirect('home')
