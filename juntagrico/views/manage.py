import datetime
from functools import cached_property

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.mixins import PermissionRequiredMixin, LoginRequiredMixin
from django.core.exceptions import BadRequest, ValidationError
from django.db import transaction
from django.db.models import (
    Q,
    Count,
    Exists,
    OuterRef,
    F,
    Min,
    Max,
    Prefetch,
    Sum,
)
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, render, redirect
from django.urls import reverse
from django.utils.dateparse import parse_date
from django.utils.safestring import mark_safe
from django.utils.text import format_lazy
from django.utils.translation import gettext_lazy as _, gettext
from django.views.decorators.http import require_POST
from django.views.generic import ListView, TemplateView
from django.views.generic.edit import FormMixin

from juntagrico.config import Config
from juntagrico.entity.depot import (
    Depot,
    DepotCoordinator,
    DepotSubscriptionTypeCondition,
)
from juntagrico.entity.jobs import ActivityArea, AreaCoordinator
from juntagrico.entity.member import Member
from juntagrico.entity.member import SubscriptionMembership
from juntagrico.entity.membership import Membership
from juntagrico.entity.share import Share
from juntagrico.entity.subs import Subscription, SubscriptionPart, SubscriptionSurcharge
from juntagrico import forms
from juntagrico.forms import DateRangeForm, SubscriptionPartContinueByAdminForm, TrialCloseoutForm
from juntagrico.forms.account import NotesForm
from juntagrico.mailer import membernotification
from juntagrico.util import return_to_previous_location, temporal
from juntagrico.util.auth import MultiplePermissionsRequiredMixin
from juntagrico.util.management_list import get_changedate
from juntagrico.util.views_admin import date_from_get
from juntagrico.view_decorators import show_validation_errors, using_change_date


class DateRangeMixin:
    """
    View mixin
    Adds a DateRangeForm to the context with start and end as follows:
    * `start` and `end` arguments passed directly into as_view() method in urls.py
    * GET variables `start_date` and `end_date`
    * Business year containing the GET variable `ref_date`, defaults to today
    """
    start = None
    end = None

    def __init__(self, start=None, end=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.start = start
        self.end = end
        self.ref_date = None

    def setup(self, request, *args, **kwargs):
        super().setup(request, *args, **kwargs)
        self.ref_date = date_from_get(request, 'ref_date')
        self.start = self.start or date_from_get(request, 'start_date') or self.get_default_start()
        self.end = self.end or date_from_get(request, 'end_date') or self.get_default_end()

    def get_default_start(self):
        return temporal.start_of_specific_business_year(self.ref_date)

    def get_default_end(self):
        return temporal.end_of_specific_business_year(self.ref_date)

    def get_context_data(self, **kwargs):
        if "date_form" not in kwargs:
            kwargs["date_form"] = self.get_form()
        return super().get_context_data(**kwargs)

    def get_form(self):
        return DateRangeForm(initial={'start_date': self.start, 'end_date': self.end})


class TitledListView(ListView):
    title = _('Titel')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = self.title
        return context


class MemberView(MultiplePermissionsRequiredMixin, TitledListView):
    permission_required = [['juntagrico.view_member', 'juntagrico.change_member',
                            'juntagrico.can_filter_members']]
    template_name = 'juntagrico/manage/member/show.html'
    queryset = Member.objects.all
    title = format_lazy(_('Alle {members}'), members=Config.vocabulary('member_pl'))

    def get_queryset(self):
        return super().get_queryset()().annotate_membership_status().prefetch_for_list


class MemberActiveView(MemberView):
    queryset = Member.objects.active
    title = format_lazy(_('Aktive {members}'), members=Config.vocabulary('member_pl'))


class MemberArchiveView(MemberView):
    queryset = Member.objects.inactive
    title = format_lazy(_('Inaktive {members}'), members=Config.vocabulary('member_pl'))


class AccountWithoutMembershipView(MemberView):
    template_name = 'juntagrico/manage/member/without_membership.html'
    title = format_lazy(
        _('Aktive {accounts} ohne {membership}'),
        accounts=Config.vocabulary('account_pl'),
        membership=Config.vocabulary('membership'),
    )

    def get_queryset(self):
        return (
            Member.objects.active()
            .exclude(memberships__in=Membership.objects.active_or_requested())
            .annotate(last_membership=Max('memberships__deactivation_date'))
            .select_user()
            .annotate_shares()
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['shares_enabled'] = Config.enable_shares()
        return context


@permission_required('juntagrico.view_member')
def account_search(request):
    account = request.GET.get('account')
    if account:
        return HttpResponseRedirect(reverse('manage-account-single', args=[account]))
    return render(request, 'juntagrico/search.html')


@permission_required('juntagrico.view_member')
def account_single(request, account_id):
    account = get_object_or_404(Member, pk=account_id)

    relevant_subs = account.subscriptionmembership_set.order_by(F('join_date').desc(nulls_first=True))
    memberships = account.memberships.order_by(F('activation_date').desc(nulls_first=True))
    start_of_business_year = temporal.start_of_business_year()
    assignments = account.assignment_set.filter(job__time__gte=start_of_business_year).order_by('-job__time')
    has_previous_assignments = account.assignment_set.filter(job__time__lt=start_of_business_year).exists()
    notes_form = None
    if request.user.has_perm('juntagrico.change_member'):
        notes_form = NotesForm(instance=account)

    return render(request, 'juntagrico/manage/member/single.html', {
        'account': account,
        'subscription_memberships': relevant_subs,
        'memberships': memberships,
        'assignments': assignments,
        'has_previous_assignments': has_previous_assignments,
        'can_contact': request.user.member.can_contact(account),
        'notes_form': notes_form,
    })


@require_POST
@permission_required('juntagrico.change_member')
def account_notes_edit(request, account_id):
    account = get_object_or_404(Member, pk=account_id)
    notes_form = NotesForm(request.POST, instance=account)
    if notes_form.is_valid():
        notes_form.save()
        messages.success(request, _('Notiz gespeichert'))
    else:
        messages.success(request, _('Notiz konnte nicht gespeichert werden.'))
    return redirect('manage-account-single', account_id=account_id)


class MembershipView(MultiplePermissionsRequiredMixin, TitledListView):
    permission_required = [['juntagrico.view_membership', 'juntagrico.change_membership']]
    template_name = 'juntagrico/manage/membership/show.html'
    queryset = Membership.objects.prefetch_for_list().active
    title = _('Aktive {memberships}').format(memberships=Config.vocabulary('membership_pl'))

    def get_context_data(self, **kwargs):
        context_data = super().get_context_data(**kwargs)
        if Config.enable_shares():
            context_data['required_shares'] = Config.membership('required_shares')
        return context_data


class MembershipActiveView(FormMixin, MembershipView):
    form_class = forms.membership.CancelAndDeactivateForm

    def get_form_kwargs(self):
        form_kwargs = super().get_form_kwargs()
        today = datetime.date.today()
        form_kwargs['initial'] = {
            'cancellation_date': today,
            'deactivation_date': self.request.session.get('changedate') or today,
        }
        return form_kwargs


@require_POST
@permission_required('juntagrico.change_membership')
def membership_cancel_and_deactivate(request):
    memberships = Membership.objects.filter(id__in=request.POST.get('membership_ids').split('_'))
    for membership in memberships:
        form = forms.membership.CancelAndDeactivateForm(request.POST, instance=membership)
        if form.is_valid():
            form.save()
            if form.cleaned_data['deactivation_date'] is not None:
                message = _('{membership} erfolgreich gekündigt und deaktiviert.').format(membership=Config.vocabulary('membership'))
            else:
                message = _('{membership} erfolgreich gekündigt.').format(membership=Config.vocabulary('membership'))
            messages.success(request, message)
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    if field == '__all__':
                        messages.error(request, f'{error}')
                    else:
                        messages.error(request, f'{field}: {error}')
    return return_to_previous_location(request)


class MembershipRequestedView(MembershipView):
    template_name = 'juntagrico/manage/membership/requested.html'
    queryset = Membership.objects.prefetch_for_list().requested
    title = _('Beantragte {memberships}').format(memberships=Config.vocabulary('membership_pl'))


@require_POST
@permission_required('juntagrico.change_membership')
@using_change_date
def membership_activate(request, change_date):
    memberships = Membership.objects.filter(id__in=request.POST.get('membership_ids').split('_'))
    for membership in memberships:
        membership.activate(change_date)
        membernotification.membership_activated(membership)
    return return_to_previous_location(request)


class MembershipCanceledView(MembershipView):
    template_name = 'juntagrico/manage/membership/canceled.html'
    queryset = Membership.objects.prefetch_for_list().canceled
    title = _('Gekündigte {memberships}').format(memberships=Config.vocabulary('membership_pl'))


@require_POST
@permission_required('juntagrico.change_membership')
@using_change_date
def membership_deactivate(request, change_date):
    memberships = Membership.objects.filter(id__in=request.POST.get('membership_ids').split('_'))
    for membership in memberships:
        membership.deactivate(change_date)
        membernotification.membership_deactivated(membership)
    return return_to_previous_location(request)


class MembershipArchiveView(MembershipView):
    template_name = 'juntagrico/manage/membership/archive.html'
    queryset = Membership.objects.prefetch_for_list().inactive
    title = _('Ehemalige {memberships}').format(memberships=Config.vocabulary('membership_pl'))


class AreaMemberView(LoginRequiredMixin, MemberView):
    permission_required = []  # checked in get_queryset
    template_name = 'juntagrico/manage/member/show_for_area.html'
    title = format_lazy(_('Alle aktiven {member} im Tätigkeitsbereich {area_name}'), 
        member=Config.vocabulary('member_pl'), area_name='{area_name}'
    )

    def get_queryset(self):
        self.area = get_object_or_404(
            ActivityArea,
            id=int(self.kwargs['area_id']),
            coordinator_access__member=self.request.user.member,
            coordinator_access__can_view_member=True
        )
        return self.area.members.active().prefetch_for_list

    def get_context_data(self, **kwargs):
        access = AreaCoordinator.objects.filter(member=self.request.user.member, area=self.area).first()
        context = super().get_context_data(**kwargs)
        context['area'] = self.area
        context['title'] = self.title.format(area_name=self.area.name)
        context['mail_url'] = reverse('email-to-area', args=[self.area.id])
        context['default_email_all'] = True
        context['can_see_emails'] = access and access.can_contact_member
        context['can_see_phone_numbers'] = context['can_see_emails']
        context['can_remove_member'] = access and access.can_remove_member
        context['hide_areas'] = True
        return context


@login_required
@require_POST
def remove_area_member(request, area_id):
    member_id = request.POST.get('member_id')
    if member_id is None:
        raise BadRequest('member not specified')
    area = get_object_or_404(
        ActivityArea,
        id=area_id,
        coordinator_access__member=request.user.member,
        coordinator_access__can_remove_member=True
    )
    area.members.remove(member_id)
    return return_to_previous_location(request)


class MemberCanceledView(MultiplePermissionsRequiredMixin, ListView):
    permission_required = [['juntagrico.view_member', 'juntagrico.change_member']]
    template_name = 'juntagrico/manage/member/canceled.html'

    def get_queryset(self):
        today = datetime.date.today()
        queryset = Member.objects.canceled().select_user().annotate(has_subscription=Exists(
            SubscriptionMembership.objects.filter(member=OuterRef('pk')).exclude(leave_date__lte=today)
        ))
        if Config.enable_shares():
            queryset = queryset.annotate(share_count=Count(
                'share', filter=Q(share__paid_date__lte=today) & ~Q(share__payback_date__lte=today)
            ))
        if Config.membership('enable'):
            queryset = queryset.annotate(membership=Exists(
                Membership.objects.filter(account=OuterRef('pk')).active()
            ))
        return queryset


@permission_required('juntagrico.change_member')
@using_change_date
def member_deactivate(request, change_date, member_id=None):
    if member_id:
        members = [get_object_or_404(Member, id=member_id)]
    else:
        members = Member.objects.filter(id__in=request.POST.get('member_ids').split('_'))
    for member in members:
        member.deactivate(change_date)
    return return_to_previous_location(request)


class ShareView(MultiplePermissionsRequiredMixin, ListView):
    permission_required = [['juntagrico.view_share', 'juntagrico.change_share']]
    template_name = 'juntagrico/manage/share/show.html'
    queryset = Share.objects.select_related('member__user').active


class ShareByAccountView(ShareView):
    template_name = 'juntagrico/manage/share/by_account.html'

    @cached_property
    def account(self):
        return Member.objects.filter(id=self.kwargs['account_id']).first() or self.request.user.member

    def get_queryset(self):
        return Share.objects.filter(member=self.account).annotate_backpayable()

    def get_context_data(self, **kwargs):
        kwargs['account'] = self.account
        return super().get_context_data(**kwargs)


@require_POST
@permission_required('juntagrico.change_share')
@using_change_date
def share_cancel(request, change_date):
    shares = Share.objects.filter(id__in=request.POST['share_id'].split('_'))
    if change_date:
        change_date = max(change_date, datetime.date.today())

    canceled_shares = {}
    for share in shares:
        if share.cancelled_date:
            messages.warning(
                request,
                gettext('{share} {id} von {account} war bereits gekündigt').format(
                    share=Config.vocabulary('share'),
                    id=share.identifier,
                    account=share.member,
                ),
            )
            continue
        try:
            share.cancel(change_date)
            messages.success(request, gettext('{share} {id} von {account} gekündigt').format(
                share=Config.vocabulary('share'),
                id=share.identifier,
                account=share.member,
            ))
            if share.member in canceled_shares:
                canceled_shares[share.member].append(share)
            else:
                canceled_shares[share.member] = [share]
        except ValidationError as e:
            messages.error(request, f'{share}: {e.message}')

    for account, shares in canceled_shares.items():
        membernotification.shares_canceled_for_you(account, shares)
    return return_to_previous_location(request)


class ShareCanceledView(ShareView):
    template_name = 'juntagrico/manage/share/canceled.html'
    queryset = Share.objects.canceled().select_related('member__user').annotate_backpayable


@require_POST
@permission_required('juntagrico.change_share')
@using_change_date
def share_payout(request, change_date, share_id=None):
    if share_id:
        shares = [get_object_or_404(Share, id=share_id)]
    else:
        shares = Share.objects.filter(id__in=request.POST.get('share_ids').split('_'))
    for share in shares:
        try:
            share.payback(change_date)
        except ValidationError as e:
            messages.error(request, f'{share}: {e.message}')
    return return_to_previous_location(request)


class ShareUnpaidView(ShareView):
    template_name = 'juntagrico/manage/share/unpaid.html'

    def get_queryset(self):
        return (
            Share.objects.unpaid()
            .exclude(termination_date__isnull=False)
            .prefetch_related(
                Prefetch(
                    'member',
                    Member.objects.annotate_membership().annotate_shares(active_usable_shares='active.usable').select_user(),
                ),
                Prefetch(
                    'member__subscriptions',
                    queryset=Subscription.objects.joining()
                    .annotate_paid_shares()
                    .annotate_required_shares(),
                ),
            )
            .order_by('member')
        )


class ShareArchiveView(ShareView):
    template_name = 'juntagrico/manage/share/archive.html'

    def get_queryset(self):
        return Share.objects.filter(payback_date__isnull=False).select_related('member__user')


class SubscriptionView(MultiplePermissionsRequiredMixin, TitledListView):
    permission_required = [['juntagrico.view_subscription', 'juntagrico.change_subscription',
                            'juntagrico.can_filter_subscriptions']]
    template_name = 'juntagrico/manage/subscription/show.html'
    title = format_lazy(_('Alle aktiven {subscriptions} im Überblick'), subscriptions=Config.vocabulary('subscription_pl'))

    def get_queryset(self):
        return Subscription.objects.active().prefetch_for_list

    def get_context_data(self, **kwargs):
        queryset = self.get_queryset()
        if callable(queryset):
            queryset = queryset()
        kwargs['show_identifier'] = queryset.filter(identifier__isnull=False).exists()
        return super().get_context_data(**kwargs)


class SubscriptionRecentView(MultiplePermissionsRequiredMixin, DateRangeMixin, TemplateView):
    permission_required = [['juntagrico.view_subscription', 'juntagrico.change_subscription',
                            'juntagrico.can_filter_subscriptions']]
    template_name = 'juntagrico/manage/subscription/recent.html'

    def get_default_start(self):
        return datetime.date.today() - datetime.timedelta(days=30)

    def get_default_end(self):
        return datetime.date.today()

    def get_context_data(self, **kwargs):
        date_range = (self.start, self.end)
        kwargs.update(
            dict(
                ordered_parts=SubscriptionPart.objects.filter(
                    creation_date__range=date_range
                ).prefetch_for_list(),
                activated_parts=SubscriptionPart.objects.filter(
                    activation_date__range=date_range
                ).prefetch_for_list(),
                canceled_parts=SubscriptionPart.objects.filter(
                    cancellation_date__range=date_range
                ).prefetch_for_list(),
                deactivated_parts=SubscriptionPart.objects.filter(
                    deactivation_date__range=date_range
                ).prefetch_for_list(),
                joined_memberships=SubscriptionMembership.objects.filter(
                    join_date__range=date_range
                ).select_related('member__user', 'subscription'),
                left_memberships=SubscriptionMembership.objects.filter(
                    leave_date__range=date_range
                ).select_related('member__user', 'subscription'),
                show_identifier=Subscription.objects.filter(
                    identifier__isnull=False
                ).exists(),
            )
        )
        return super().get_context_data(**kwargs)


class SubscriptionPriceView(SubscriptionView):
    template_name = 'juntagrico/manage/subscription/price.html'
    title = Config.vocabulary('price')

    def get_queryset(self):
        start, end = temporal.get_business_date_range(int(self.request.GET.get('year') or datetime.date.today().year))
        return (
            Subscription.objects.in_daterange(start, end).prefetch_for_list()
            .prefetch_related(
                'depot__subscription_type_conditions',
                Prefetch(
                    'parts',
                    queryset=SubscriptionPart.objects.in_daterange(start, end)
                    .select_related('type', 'type__bundle__category')
                    .annotate_change_in_range(start, end)
                    .annotate(price=F('type__price'))
                    .annotate(period_price=Sum('type__periods__price')),
                    to_attr='relevant_parts',
                ),
                Prefetch(
                    'surcharges',
                    queryset=SubscriptionSurcharge.objects.in_daterange(start, end),
                    to_attr='relevant_surcharges',
                ),
            )
        )

    def get_context_data(self, **kwargs):
        # get date range in which subscriptions exist
        date_range = Subscription.objects.aggregate(
            min_date=Min('activation_date'), max_date=Max('deactivation_date')
        )
        kwargs['year_selection_form'] = forms.BusinessYearForm(
            date_range['min_date'], date_range['max_date'], self.request.GET
        )
        kwargs['show_depot_fee'] = (
            Depot.objects.exclude(fee=0).exists()
            or DepotSubscriptionTypeCondition.objects.exclude(fee=0).exists()
        )
        return super().get_context_data(**kwargs)


class SubscriptionPendingView(PermissionRequiredMixin, ListView):
    permission_required = ['juntagrico.change_subscription']
    template_name = 'juntagrico/manage/subscription/pending.html'

    def get_queryset(self):
        q_ordered = Q(activation_date=None)
        q_canceled = Q(cancellation_date__isnull=False, deactivation_date=None)
        parts = SubscriptionPart.objects.filter(q_ordered | q_canceled)
        return (
            Subscription.objects.prefetch_related(
                Prefetch(
                    'parts',
                    queryset=SubscriptionPart.objects.filter(q_ordered).prefetch_for_list(),
                    to_attr='ordered_parts',
                ),
                Prefetch(
                    'parts',
                    queryset=SubscriptionPart.objects.filter(q_canceled).prefetch_for_list(),
                    to_attr='canceled_parts',
                ),
            )
            .annotate_paid_shares()
            .filter(parts__in=parts)
            .select_related('primary_member__user')
            .cache_members()
            .distinct()
        )

    def get_context_data(self, **kwargs):
        kwargs['show_identifier'] = self.get_queryset().filter(identifier__isnull=False).exists()
        return super().get_context_data(**kwargs)


def apply_part_changes(subscription, parts, change_date):
    """
    Activates waiting and deactivates canceled parts of one subscription.
    :return: lists of the activated and the deactivated parts
    """
    activated = []
    deactivated = []
    for part in parts:
        # share the subscription instance: activating it once is seen by its other parts
        part.subscription = subscription
        if part.activation_date is None and part.deactivation_date is None:
            activation_date = change_date
            if subscription.activation_date is None:
                # automatically activate subscription, but don't activate all parts
                subscription.__skip_part_activation__ = True
                subscription.activate(change_date)
            elif activation_date is None or activation_date < subscription.activation_date:
                # activate part, but not earlier than subscription was activated
                activation_date = subscription.activation_date
            part.activate(activation_date)
            activated.append(part)
        if part.cancellation_date is not None:
            part.deactivate(change_date)
            deactivated.append(part)
    # deactivate entire subscription, if the last part was deactivated
    if deactivated and not subscription.parts.waiting_or_active(change_date).exists():
        subscription.deactivate(change_date)
    return activated, deactivated


@permission_required('juntagrico.change_subscriptionpart')
@using_change_date
def parts_apply(request, change_date):
    """
    Applies the changes of each subscription on its own:
    a subscription that can not be changed is shown as error, the changes of the others are applied.
    """
    parts_by_subscription = {}
    for part in SubscriptionPart.objects.filter(id__in=request.POST.getlist('parts[]')).order_by('subscription', 'id'):
        parts_by_subscription.setdefault(part.subscription_id, []).append(part)
    activated = []
    deactivated = []
    for subscription_id, parts in parts_by_subscription.items():
        subscription = Subscription.objects.get(pk=subscription_id)
        try:
            with transaction.atomic():
                subscription_activated, subscription_deactivated = apply_part_changes(subscription, parts, change_date)
        except ValidationError as error:
            for message in error.messages:
                messages.error(request, f"{Config.vocabulary('subscription')} {subscription.id}: {message}")
        else:
            activated += subscription_activated
            deactivated += subscription_deactivated
    # send notifications
    if activated and deactivated:
        membernotification.subscription_changed(activated, deactivated, change_date)
    elif activated:
        membernotification.subscription_activated(activated, change_date)
    elif deactivated:
        membernotification.subscription_deactivated(deactivated, change_date)
    return return_to_previous_location(request)


@permission_required('juntagrico.change_subscriptionpart')
@using_change_date
@show_validation_errors
def activate_part(request, change_date, part_id):
    part = get_object_or_404(SubscriptionPart, id=part_id)
    if part.activation_date is None and part.deactivation_date is None:
        part.activate(change_date)
    return return_to_previous_location(request)


@permission_required('juntagrico.change_subscriptionpart')
@using_change_date
@show_validation_errors
def cancel_part(request, change_date, part_id):
    part = get_object_or_404(SubscriptionPart, id=part_id)
    part.cancel(change_date)
    membernotification.part_canceled_for_you(part)
    return return_to_previous_location(request)


@permission_required('juntagrico.change_subscriptionpart')
@using_change_date
@show_validation_errors
def deactivate_part(request, change_date, part_id):
    part = get_object_or_404(SubscriptionPart, id=part_id)
    part.deactivate(change_date)
    return return_to_previous_location(request)


class SubscriptionTrialPartView(PermissionRequiredMixin, ListView):
    permission_required = ['juntagrico.change_subscriptionpart']
    template_name = 'juntagrico/manage/subscription/trial.html'

    def get_queryset(self):
        return (
            SubscriptionPart.objects.is_trial()
            .waiting_or_active()
            .select_related('type__bundle__category')
            .prefetch_related(
                Prefetch(
                    'subscription',
                    Subscription.objects.cache_members().select_related(
                        'primary_member__user'
                    ),
                ),
            )
            .annotate(
                # performance optimization: will be checked in follow_up_parts to avoid expensive query if not needed
                has_no_other_parts=~Exists(
                    SubscriptionPart.objects.non_trial()
                    .filter(
                        subscription=OuterRef('subscription'),
                    )
                    .exclude(
                        pk=OuterRef('pk'),
                    )
                )
            )
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(get_changedate(self.request, datetime.date.today))
        return context


@permission_required('juntagrico.change_subscriptionpart')
@using_change_date
@show_validation_errors
def activate_trial(request, change_date, part_id):
    part = get_object_or_404(SubscriptionPart, id=part_id)
    part.subscription.activate(change_date)  # automatically activate subscription, if it isn't already
    part.activate(change_date)
    return return_to_previous_location(request)


@permission_required('juntagrico.change_subscriptionpart')
def continue_trial(request, part_id, template_name='juntagrico/my/subscription/trial/continue.html'):
    part = get_object_or_404(SubscriptionPart, id=part_id)
    if request.method == 'POST':
        form = SubscriptionPartContinueByAdminForm(part, request.POST)
        if form.is_valid():
            form.save()
            return redirect(reverse('manage-sub-trial'))
    else:
        form = SubscriptionPartContinueByAdminForm(part)
    return render(request, template_name, {
        'form': form,
    })


@permission_required('juntagrico.change_subscriptionpart')
@show_validation_errors
def deactivate_trial(request, part_id):
    part = get_object_or_404(SubscriptionPart, id=part_id)
    end_date = parse_date(request.POST.get('end_date') or '') or part.end_of_trial_date
    part.deactivate(end_date)
    return return_to_previous_location(request)


@permission_required('juntagrico.change_subscriptionpart')
def closeout_trial(request, part_id, form_class=TrialCloseoutForm, redirect_on_post=True):
    trial_part = get_object_or_404(SubscriptionPart, id=part_id)

    success = False
    if request.method == 'POST':
        # handle submit
        form = form_class(trial_part, request.POST)
        if form.is_valid():
            form.save()
            success = True
        if redirect_on_post:
            if success:
                messages.success(request, mark_safe('<i class="bi bi-check2-circle"></i> ' +
                                                    _("Änderungen angewendet")))
            else:
                messages.error(request, _('Änderungen fehlgeschlagen.'))
            return redirect('manage-sub-trial')
    else:
        form = form_class(trial_part)

    return render(request, 'juntagrico/manage/subscription/snippets/closeout_trial.html', {
        'trial_part': trial_part,
        'follow_up_part': form.follow_up_part,
        'other_parts': form.other_new_parts,
        'form': form,
        **get_changedate(request, datetime.date.today),
    })


class DepotSubscriptionView(LoginRequiredMixin, SubscriptionView):
    permission_required = []
    title = format_lazy(_('Alle aktiven {subs} im {depot} {depot_name}'), 
        subs=Config.vocabulary('subscription_pl'), depot=Config.vocabulary('depot'), depot_name='{depot_name}'
    )

    def get_queryset(self):
        self.depot = get_object_or_404(
            Depot,
            id=int(self.kwargs['depot_id']),
            coordinator_access__member=self.request.user.member,
            coordinator_access__can_view_member=True
        )
        return super().get_queryset()().filter(depot=self.depot)

    def get_context_data(self, **kwargs):
        access = DepotCoordinator.objects.filter(member=self.request.user.member, depot=self.depot).first()
        context = super().get_context_data(**kwargs)
        context['title'] = self.title.format(depot_name=self.depot.name)
        context['mail_url'] = reverse('email-to-depot', args=[self.depot.id])
        context['default_email_all'] = True
        context['can_see_emails'] = access and access.can_contact_member
        context['hide_depots'] = True
        return context


class SubscriptionDepotChangesView(PermissionRequiredMixin, ListView):
    permission_required = 'juntagrico.change_subscription'
    template_name = 'juntagrico/manage/subscription/depot/changes.html'

    def get_queryset(self):
        return Subscription.objects.exclude(future_depot__isnull=True).prefetch_for_list().select_related(
            'future_depot'
        )


@permission_required('juntagrico.change_subscription')
def subscription_depot_change_confirm(request, subscription_id=None):
    ids = [subscription_id] if subscription_id else request.POST.get('ids').split('_')
    subs = Subscription.objects.filter(id__in=ids)
    subs.activate_future_depots()
    return return_to_previous_location(request)


class SubscriptionSharesView(SubscriptionView):
    permission_required = [
        ['juntagrico.view_subscription', 'juntagrico.change_subscription', 'juntagrico.can_filter_subscriptions'],
        ['juntagrico.view_share', 'juntagrico.change_share',]
    ]
    template_name = 'juntagrico/manage/subscription/shares.html'
    title = _('{subscriptions} und {shares}').format(
        subscriptions=Config.vocabulary('subscription_pl'),
        shares=Config.vocabulary('share_pl')
    )

    def get_queryset(self):
        return (
            Subscription.objects.waiting_or_active()
            .prefetch_for_list()
            .annotate_required_shares()
            .annotate_dedicated_shares()
        )


@permission_required('juntagrico.change_subscription')
def subscription_inconsistencies(request):
    management_list = []
    for sub in Subscription.objects.all():
        try:
            sub.clean()
            for part in sub.parts.all():
                part.clean()
            for member in sub.subscriptionmembership_set.all():
                member.clean()
        except Exception as e:
            management_list.append({'subscription': sub, 'error': e})
        if sub.primary_member is None:
            management_list.append({'subscription': sub, 'error': _('Verwalter:in ist nicht gesetzt')})
    render_dict = {
        'object_list': management_list,
    }
    return render(request, 'juntagrico/manage/subscription/inconsistent.html', render_dict)


class AssignmentsView(MultiplePermissionsRequiredMixin, DateRangeMixin, ListView):
    permission_required = [['juntagrico.view_assignment', 'juntagrico.change_assignment']]
    template_name = 'juntagrico/manage/assignments.html'

    def get_queryset(self):
        return (
            Subscription.objects.in_date_range(self.start, self.end)
            .annotate_assignments_progress(self.start, self.end)
            .select_related("primary_member__user")
            .cache_members()
        )
