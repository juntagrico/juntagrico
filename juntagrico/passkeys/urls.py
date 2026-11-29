"""
The WebAuthn ceremonies. The namespace must be otp_webauthn: the template tags of django-otp-webauthn reverse it.
"""
from django.urls import path
from django.views.i18n import JavaScriptCatalog

from juntagrico.passkeys import views

app_name = 'otp_webauthn'

urlpatterns = [
    path('registration/begin/', views.BeginCredentialRegistrationView.as_view(),
         name='credential-registration-begin'),
    path('registration/complete/', views.CompleteCredentialRegistrationView.as_view(),
         name='credential-registration-complete'),
    path('authentication/begin/', views.BeginCredentialAuthenticationView.as_view(),
         name='credential-authentication-begin'),
    path('authentication/complete/', views.CompleteCredentialAuthenticationView.as_view(),
         name='credential-authentication-complete'),
    path('jsi18n/', JavaScriptCatalog.as_view(packages=['django_otp_webauthn']), name='js-i18n-catalog'),
]
