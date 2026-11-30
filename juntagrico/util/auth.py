
from django.contrib.auth.backends import ModelBackend
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.forms import AuthenticationForm, PasswordResetForm, SetPasswordForm, _unicode_ci_compare
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.views import LoginView
from django.core.exceptions import ValidationError, PermissionDenied
from django.utils.text import format_lazy
from django.utils.translation import gettext as _, gettext_lazy

from juntagrico import passkeys
from juntagrico.config import Config
from juntagrico.mailer import membernotification
from juntagrico.models import Member


class AuthenticateWithEmail(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None or password is None:
            # e.g. called without credentials by token based backends.
            # member__email__iexact=None would match all users without member
            return None
        try:
            user = User.objects.get(member__email__iexact=username)
        except User.DoesNotExist:
            pass
        else:
            if user.check_password(password) and self.user_can_authenticate(user):
                return user
        # try ModelBackend
        return super().authenticate(request, username, password, **kwargs)

    def user_can_authenticate(self, user):
        """
        Reject inactive users/members and users without members
        """
        try:
            return super().user_can_authenticate(user) and not user.member.inactive
        except Member.DoesNotExist as exp:
            raise PermissionDenied from exp


PASSKEY_REQUIRED = gettext_lazy(
    'Für dein Konto ist ein Passkey eingerichtet. Melde dich mit dem Passkey an. '
    'Hast du keinen Zugriff mehr darauf, wende dich an {contact}.'
)


def passkey_required_message():
    return format_lazy(PASSKEY_REQUIRED, contact=Config.contacts('for_members'))


def check_password_login_allowed(user):
    """
    A passkey replaces the password: no login with the password while the account has a passkey.
    Called after the password was checked, therefore the message does not reveal whether an account has a passkey.
    """
    if passkeys.password_replaced(user):
        raise ValidationError(passkey_required_message(), code='passkey_required')


class JuntagricoAuthenticationForm(AuthenticationForm):
    error_messages = {
        'invalid_login': gettext_lazy('Sorry, das ist kein gültiges Login'),
        'inactive': format_lazy(
            _('Dein Konto ist deaktiviert. Bei Fragen melde dich bitte bei {}'),
            '<a class="alert-link" href="mailto:{0}">{0}</a>'.format(Config.contacts('for_members'))
        ),
        'mail_unconfirmed': gettext_lazy(
            'Deine Mail-Adresse ist nicht bestätigt. Bitte bestätige sie per Klick auf den Link in '
            'der E-Mail, die wir gerade verschickt haben (schaue auch im Spam-Ordner nach).'
        ),
    }

    def confirm_login_allowed(self, user):
        if user.member.inactive:
            raise ValidationError(
                self.error_messages['inactive'],
                code='inactive',
            )

        super().confirm_login_allowed(user)

        if not user.member.confirmed and Config.enforce_mail_confirmation():
            membernotification.email_confirmation(user.member)
            raise ValidationError(
                self.error_messages['mail_unconfirmed'],
                code='mail_unconfirmed',
            )

        check_password_login_allowed(user)


class JuntagricoAdminAuthenticationForm(AdminAuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        check_password_login_allowed(user)


class JuntagricoLoginView(LoginView):
    form_class = JuntagricoAuthenticationForm

    def form_valid(self, form):
        user = form.get_user()

        try:
            validate_password(form.cleaned_data["password"], user)
        except ValidationError:
            # LoginView logs the user in here; middleware will restrict
            # this session to the password-change flow.
            response = super().form_valid(form)
            self.request.session["must_change_password"] = True
            return response

        return super().form_valid(form)


class JuntagricoPasswordResetForm(PasswordResetForm):
    """
    Accounts with a passkey that replaces the password get no reset link, but an email to contact the administration.
    The page after the request looks the same for all addresses: it does not reveal whether an account has a passkey.
    """

    def get_users(self, email, password_replaced=False):
        active_members = Member.objects.active().filter(email__iexact=email)
        return (
            member.user
            for member in active_members
            if member.user.has_usable_password() and _unicode_ci_compare(email, member.email)
            and passkeys.password_replaced(member.user) == password_replaced
        )

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        for user in self.get_users(self.cleaned_data['email'], password_replaced=True):
            membernotification.password_reset_passkey(user.member)


class JuntagricoSetPasswordForm(SetPasswordForm):
    """
    Reset of the password with the link sent by email.
    Refused if the account has a passkey that replaces the password, e.g. a link requested before the passkey was added.
    """

    def clean(self):
        if passkeys.password_replaced(self.user):
            raise ValidationError(passkey_required_message(), code='passkey_required')
        return super().clean()


class MultiplePermissionsRequiredMixin(PermissionRequiredMixin):
    """
    Check multiple permissions. First layer list elements are combined with logical AND,
    Second level with logical OR, third level with logical AND and so on.
    Example:
    permission=required = [
        "Needs this permission and",
        ["this one or", ["this one and", "this one"], "or this one"],
        "and this one"
    ]
    """
    def has_any_permission(self, permissions):
        if isinstance(permissions, str):
            return self.request.user.has_perms((permissions,))
        return any(self.has_all_permissions(perm) for perm in permissions)

    def has_all_permissions(self, permissions):
        if isinstance(permissions, str):
            return self.request.user.has_perms((permissions,))
        return all(self.has_any_permission(perm) for perm in permissions)

    def has_permission(self):
        perms = self.get_permission_required()
        return self.has_all_permissions(perms)
