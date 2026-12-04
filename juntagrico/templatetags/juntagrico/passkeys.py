from django import template

from juntagrico import passkeys
from juntagrico.config import Config

register = template.Library()


@register.simple_tag
def passkeys_enabled():
    return passkeys.enabled()


@register.simple_tag
def has_passkey(user):
    return passkeys.has_passkey(user)


@register.simple_tag
def password_replaced(user):
    return passkeys.password_replaced(user)


@register.simple_tag(takes_context=True)
def show_passkey_invitation(context):
    request = context['request']
    return (
        passkeys.enabled()
        and Config.passkeys('invitation')
        and not request.session.get('passkey_invitation_dismissed')
        and getattr(request, 'impersonator', None) is None
        and not passkeys.has_passkey(request.user)
    )
