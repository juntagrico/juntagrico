from django.contrib.auth import views as auth_views
from django.urls import path, include

from juntagrico import views as juntagrico
from juntagrico import views_admin as juntagrico_admin
from juntagrico import views_iso20022 as juntagrico_iso20022
from juntagrico import views_subscription as juntagrico_subscription
from juntagrico.config import Config
from juntagrico.forms import SubscriptionPartContinueForm
from juntagrico import passkeys
from juntagrico.util.auth import JuntagricoLoginView, JuntagricoPasswordResetForm, JuntagricoSetPasswordForm
from juntagrico.views import (
    subscription,
    create_subscription,
    manage,
    email,
    job,
    api,
    config,
    authentication,
    membership,
    account,
    signup
)
from juntagrico.views_admin import ShiftTimeFormView

# GUIDELINES for adding urls
# 1. Add the url to the section that matches best and start the url as the section title says
# 2. Use "my" only in the corresponding sections
# 3. IDs go directly after the name of the entity they belong to e.g. manage/subscription/extra/{extra-id}/activate

urlpatterns = [
    # /signup
    path('my/signup/', juntagrico_subscription.MemberSignupView.as_view(), name='signup'),  # backwards compatibility 2.0
    path('signup/', juntagrico_subscription.MemberSignupView.as_view(), name='signup'),
    path('signup/invitation/reject', signup.invitation_reject, name='invitation-reject'),
    path('signup/invitation/modify', signup.invitation_modify, name='invitation-modify'),
    path('signup/invitation/<str:key>', signup.invitation, name='invitation'),
    path('signup/invitation/new/<str:key>', signup.invitation_to_new, name='invitation-new'),
    path('signup/invitation/existing/<str:key>', signup.invitation_to_existing, name='invitation-existing'),
    path('signup/welcome/', create_subscription.welcome, name='welcome'),
    path('signup/welcome/with_sub/', create_subscription.welcome, {'with_sub': True}, name='welcome-with-sub'),
    path('signup/external', create_subscription.create_external, name='signup-external'),

    # /subscription/create
    path('subscription/create/parts/', create_subscription.select_parts, name='cs-subscription'),
    path('subscription/create/extras/', create_subscription.select_extras, name='cs-extras'),
    path('subscription/create/depot/', create_subscription.select_depot, name='cs-depot'),
    path('subscription/create/start/', create_subscription.select_start_date, name='cs-start'),
    path('subscription/create/comembers/', create_subscription.AddMemberView.as_view(), name='cs-co-members'),
    path('subscription/create/membership/', create_subscription.SelectMembershipView.as_view(), name='cs-membership'),
    path('subscription/create/shares/', create_subscription.SelectSharesView.as_view(), name='cs-shares'),
    path('subscription/create/summary/', create_subscription.SummaryView.as_view(), name='cs-summary'),
    path('subscription/create/cancel/', create_subscription.cancel, name='cs-cancel'),

    path('my/confirm/<str:member_hash>/', juntagrico_subscription.confirm, name='confirm'),

    # login/
    path('accounts/login/', JuntagricoLoginView.as_view(), name='login'),
    # logout/
    path('logout/', juntagrico.LogoutView.as_view(), name='logout'),

    # /accounts (password reset)
    path('accounts/password_reset/', auth_views.PasswordResetView.as_view(template_name='registration/password_reset_form_cust.html',
                                                                          email_template_name=Config.emails('password'),
                                                                          form_class=JuntagricoPasswordResetForm,
                                                                          from_email=Config.contacts('technical')), name='password_reset'),
    path('accounts/password_reset/done/', auth_views.PasswordResetDoneView.as_view(template_name='registration/password_reset_done_cust.html'), name='password_reset_done'),
    path('accounts/reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(template_name='registration/password_reset_confirm_cust.html', form_class=JuntagricoSetPasswordForm), name='password_reset_confirm'),
    path('accounts/reset/done/', auth_views.PasswordResetCompleteView.as_view(template_name='registration/password_reset_complete_cust.html'), name='password_reset_complete'),

    # /home
    path('my/home', juntagrico.home, name='home'),  # for backwards compatibility since 1.6.0
    path('', juntagrico.home, name='home'),

    # /my (personal stuff)
    # /my/password
    path('my/password', authentication.JuntagricoPasswordChangeView.as_view(), name='password'),
    path('my/password/done', juntagrico.password_changed, name='password_change_done'),
    # my/email
    path('my/sendconfirm', juntagrico.send_confirm, name='send-confirm'),
    # /my/membership
    path('my/profile', juntagrico.profile, name='profile'),
    path('my/membership/create', membership.create, name='membership-create'),
    # /my/share
    path('my/share/manage/', juntagrico_subscription.manage_shares, name='manage-shares'),
    path('my/share/certificate', juntagrico_subscription.share_certificate, name='share-certificate'),
    path('my/share/cancel/<int:share_id>/', juntagrico_subscription.cancel_share, name='share-cancel'),
    path('my/info/unpaidshares', juntagrico.info_unpaid_shares, name='info-unpaid-shares'),
    # /my/subscription
    path('my/subscription/', subscription.landing, name='subscription-landing'),
    # /my/subscription/{id}
    path('my/subscription/<int:subscription_id>/', subscription.single, name='subscription-single'),
    path('my/subscription/<int:subscription_id>/', subscription.single, name='size-change'),  # compatibility
    path('my/subscription/<int:subscription_id>/order/', subscription.part_order, name='part-order'),
    path('my/subscription/<int:subscription_id>/order/extra/', subscription.part_order, {'extra': True}, name='extra-order'),
    path('my/subscription/change/depot/<int:subscription_id>/', juntagrico_subscription.depot_change,
         name='depot-change'),
    path('my/subscription/change/nickname/<int:subscription_id>/', juntagrico_subscription.change_nickname,
         name='nickname-change'),
    path('my/subscription/change/primary/<int:subscription_id>/', juntagrico_subscription.primary_change,
         name='primary-change'),
    path('my/cosubmember/<int:subscription_id>/', juntagrico_subscription.AddCoMemberView.as_view(), name='add-member'),
    path('my/subscription/cancel/<int:subscription_id>/', juntagrico_subscription.cancel_subscription,
         name='sub-cancel'),
    path('my/subscription/leave/<int:subscription_id>/', juntagrico_subscription.leave_subscription,
         name='sub-leave'),
    # /my/subscription/part/{id}
    path('my/subscription/part/<int:part_id>/change', juntagrico_subscription.part_change, name='part-change'),
    path('my/subscription/part/<int:part_id>/continue', juntagrico_subscription.part_change, {
        'form_class': SubscriptionPartContinueForm,
        'template_name': 'juntagrico/my/subscription/trial/continue.html'
    }, name='part-continue'),
    path('my/subscription/part/<int:part_id>/cancel', juntagrico_subscription.cancel_part, name='part-cancel'),
    # /my/assignments
    path('my/memberjobs', job.memberjobs, name='memberjobs'),

    # /job
    path('my/jobs', job.jobs, name='jobs'),
    path('my/jobs/all', job.all_jobs, name='jobs-all'),
    path('job/list/data', job.list_data, name='jobs-list-data'),
    path('my/jobs/<int:job_id>/', job.job, name='job'),
    path('job/<int:job_id>/convert/recurring', job.convert_to_recurring, name='job-convert-to-recurring'),
    path('job/<int:job_id>/convert/preview', job.convert_to_recurring_preview, name='job-conversion-preview'),
    path('job/convert/onetime', job.convert_to_one_time, name='job-convert-to-one-time'),
    path('job/cancel', job.cancel, name='job-cancel'),
    path('job/<int:job_id>/message/add', job.add_message, name='job-message-add'),
    path('job/message/<int:message_id>/remove', job.remove_message, name='job-message-remove'),
    path('job/account/<int:account_id>', job.by_account, name='job-by-account'),


    # /assignment
    path('assignment/<int:job_id>/<int:member_id>/edit', job.edit_assignment, name='assignment-edit'),
    path('assignment/<int:job_id>/add', job.add_assignment, name='assignment-add'),

    # /area
    path('my/areas', juntagrico.areas, name='areas'),
    path('my/area/<int:area_id>/', juntagrico.show_area, name='area'),
    path('my/area/<int:area_id>/join', juntagrico.area_join, name='area-join'),
    path('my/area/<int:area_id>/leave', juntagrico.area_leave, name='area-leave'),

    # /depot
    path('my/depot/<int:depot_id>/', juntagrico.depot, name='depot'),
    path('my/depot/', juntagrico.depot_landing, name='depot-landing'),

    # /deliveries
    path('my/deliveries', juntagrico.deliveries, name='deliveries'),

    # /my/cancel
    path('my/cancellation', account.cancellation, name='cancel'),

    # /contact
    path('my/contact', juntagrico.contact, name='contact'),

    # /cookies
    path('my/cookies', juntagrico.cookies, name='cookies'),

    # /configuration
    path('config/', config.overview, name='config'),

    # /manage (administration stuff)
    # /manage/changedate
    path('my/changedate', juntagrico_admin.set_change_date, name='changedate-set'),
    path('my/changedate/stop', juntagrico_admin.unset_change_date, name='changedate-unset'),
    # /manage/subscription
    path('manage/subscription/recent', manage.SubscriptionRecentView.as_view(), name='manage-sub-recent'),
    path('manage/subscription', manage.SubscriptionView.as_view(), name='manage-subscription'),
    path('manage/subscription/price', manage.SubscriptionPriceView.as_view(), name='manage-subscription-price'),
    path('manage/subscription/pending', manage.SubscriptionPendingView.as_view(), name='manage-sub-pending'),
    path('manage/subscription/trial', manage.SubscriptionTrialPartView.as_view(), name='manage-sub-trial'),
    path('manage/subscription/shares', manage.SubscriptionSharesView.as_view(), name='manage-sub-shares'),
    path('my/future', juntagrico_admin.future, name='future'),
    path('manage/subscription/inconsistencies', manage.subscription_inconsistencies,
         name='manage-subscription-inconsistencies'),
    # /manage/subscription/part

    path('manage/subscription/part/<int:part_id>/activate/', manage.activate_part,
         name='part-activate'),
    path('manage/subscription/part/<int:part_id>/cancel/', manage.cancel_part,
         name='manage-part-cancel'),
    path('manage/subscription/part/<int:part_id>/deactivate/', manage.deactivate_part,
         name='part-deactivate'),
    path('manage/subscription/trial/<int:part_id>/activate/', manage.activate_trial,
         name='manage-trial-activate'),
    path('manage/subscription/trial/<int:part_id>/continue/', manage.continue_trial,
         name='manage-trial-continue'),
    path('manage/subscription/trial/<int:part_id>/deactivate/', manage.deactivate_trial,
         name='manage-trial-deactivate'),
    path('manage/subscription/trial/<int:part_id>/closeout', manage.closeout_trial,
         name='manage-trial-closeout'),
    path('manage/subscription/parts/apply', manage.parts_apply, name='parts-apply'),
    # /manage/subscription/depot
    path('manage/subscription/depot/changes', manage.SubscriptionDepotChangesView.as_view(), name='manage-sub-depot-changes'),
    path('manage/subscription/depot/change/confirm', manage.subscription_depot_change_confirm, name='manage-sub-depot-change-confirm'),
    path('manage/subscription/depot/change/confirm/<int:subscription_id>', manage.subscription_depot_change_confirm, name='manage-sub-depot-change-confirm-single'),

    # /manage/membership
    path('manage/membership/requested', manage.MembershipRequestedView.as_view(), name='manage-membership-requested'),
    path('manage/membership/activate', manage.membership_activate, name='manage-membership-activate'),
    path('manage/membership', manage.MembershipActiveView.as_view(), name='manage-membership-active'),
    path('manage/membership/cancel/deactivate', manage.membership_cancel_and_deactivate, name='manage-membership-cancel-deactivate'),
    path('manage/membership/canceled', manage.MembershipCanceledView.as_view(), name='manage-membership-canceled'),
    path('manage/membership/deactivate', manage.membership_deactivate, name='manage-membership-deactivate'),
    path('manage/membership/archive', manage.MembershipArchiveView.as_view(), name='manage-membership-archive'),

    # /manage/member
    path('manage/member/active', manage.MemberActiveView.as_view(), name='manage-member-active'),
    path('manage/member/canceled', manage.MemberCanceledView.as_view(), name='manage-member-canceled'),
    path('manage/member/deactivate', manage.member_deactivate, name='manage-member-deactivate'),
    path('manage/member/deactivate/<int:member_id>/', manage.member_deactivate,
         name='manage-member-deactivate-single'),
    path('manage/member/archive', manage.MemberArchiveView.as_view(), name='manage-member-archive'),
    path('manage/account/nonmembers', manage.AccountWithoutMembershipView.as_view(), name='manage-account-no-membership'),

    # /manage/account
    path('manage/account/search', manage.account_search, name='manage-account-search'),
    path('manage/account/<int:account_id>', manage.account_single, name='manage-account-single'),
    path('manage/account/<int:account_id>/notes/edit', manage.account_notes_edit, name='manage-account-notes-edit'),


    # /manage/assignments
    path('manage/assignments', manage.AssignmentsView.as_view(), name='manage-assignments'),

    # /manage/share
    path('manage/share/unpaid', manage.ShareUnpaidView.as_view(), name='manage-share-unpaid'),
    path('manage/share', manage.ShareView.as_view(), name='manage-share'),
    path('manage/share/account/<int:account_id>', manage.ShareByAccountView.as_view(), name='manage-share-by-account'),
    path('manage/share/cancel', manage.share_cancel, name='manage-share-cancel'),
    path('manage/share/canceled', manage.ShareCanceledView.as_view(), name='manage-share-canceled'),
    path('manage/share/payout', manage.share_payout, name='manage-share-payout'),
    path('manage/share/payout/<int:share_id>', manage.share_payout, name='manage-share-payout-single'),
    path('manage/share/archive', manage.ShareArchiveView.as_view(), name='manage-share-archive'),

    # /manage/depot
    path('manage/depot/<int:depot_id>/subscription', manage.DepotSubscriptionView.as_view(),
         name='manage-depot-subs'),

    # /manage/area
    path('manage/area/<int:area_id>/member', manage.AreaMemberView.as_view(), name='manage-area-member'),
    path('manage/area/<int:area_id>/member/remove', manage.remove_area_member, name='manage-area-member-remove'),

    # /email
    path('email/write/', email.write, name='email-write'),
    path('email/to/<int:member_id>/', email.to_member, name='email-to-member'),
    path('email/recipients/count', email.count_recipients, name='email-count-recipients'),
    # /email/depot
    path('email/depot/<int:depot_id>/', email.to_depot, name='email-to-depot'),
    path('email/depot/<int:depot_id>/recipients/count', email.count_depot_recipients, name='email-count-depot-recipients'),
    # /email/area
    path('email/area/<int:area_id>/', email.to_area, name='email-to-area'),
    path('email/area/<int:area_id>/recipients/count', email.count_area_recipients, name='email-count-area-recipients'),
    # /email/job
    path('email/job/<int:job_id>/', email.to_job, name='email-to-job'),
    path('email/job/<int:job_id>/recipients/count', email.count_job_recipients, name='email-count-job-recipients'),
    # /email/template
    path('email/template/<int:template_id>/', email.get_template, name='email-template'),
    path('email/sent', email.sent, name='email-sent'),

    # /list
    path('list', juntagrico_admin.manage_list, name='lists'),
    path('list/<str:name>', juntagrico_admin.download_list, name='lists-download'),

    # /command
    path('command/shifttime', ShiftTimeFormView.as_view(), name='command-shifttime'),
    path('command/shifttime/success', ShiftTimeFormView.as_view(success=True), name='command-shifttime-success'),

    # /api
    # /api/share
    path('my/iso20022/shares/pain001', juntagrico_iso20022.share_pain001, name='share-pain001'),

    # /api/jobtype
    path('api/jobtype/<int:id>/description', api.job_type_description, name='api-jobtype-description'),
    path('api/jobtype/<int:id>/duration', api.job_type_duration, name='api-jobtype-duration'),

    # richtext
    path('djrichtextfield/', include('djrichtextfield.urls')),

    # autocomplete
    path("select2/fields/auto.json", email.InternalSelect2View.as_view(), name="internal-select2-view"),

    # /js
    path('my/js/i18n', juntagrico.i18njs, name='js-i18n'),

    # /versions
    path('my/versions', juntagrico_admin.versions, name='versions')

]

if passkeys.enabled():
    from juntagrico.passkeys import views as passkey_views

    urlpatterns += [
        path('passkeys/', include('juntagrico.passkeys.urls')),
        path('my/passkeys', passkey_views.passkey_list, name='passkeys'),
        path('my/passkeys/<int:passkey_id>/delete', passkey_views.passkey_delete, name='passkey-delete'),
        path('my/passkeys/invitation/dismiss', passkey_views.passkey_invitation_dismiss,
             name='passkey-invitation-dismiss'),
    ]
