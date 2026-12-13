import datetime
from functools import cached_property

from django.contrib import admin
from django.db import models
from django.db.models import Max, CheckConstraint, Q, F
from django.utils.text import format_lazy
from django.utils.translation import gettext_lazy as _, gettext
from polymorphic.managers import PolymorphicManager

from juntagrico.config import Config
from juntagrico.dao.sharedao import ShareDao
from juntagrico.entity import notifiable, JuntagricoBaseModel, SimpleStateModel
from juntagrico.entity.billing import Billable
from juntagrico.entity.depot import Depot
from juntagrico.entity.share import Share
from juntagrico.entity.subtypes import SubscriptionType
from juntagrico.lifecycle.sub import check_sub_consistency, check_sub_reactivation
from juntagrico.lifecycle.subpart import check_sub_part_consistency
from juntagrico.mailer import adminnotification
from juntagrico.queryset.subscription import SubscriptionQuerySet, SubscriptionPartQuerySet, \
    SubscriptionSurchargeQuerySet
from juntagrico.signals import depot_change_confirmed
from juntagrico.util import temporal
from juntagrico.util.models import q_activated, q_canceled, q_deactivated, q_deactivation_planned, q_isactive


class Subscription(Billable, SimpleStateModel):
    '''
    One Subscription that may be shared among several people.
    '''
    identifier = models.CharField(
        _('Kennzeichnung'), max_length=30, null=True, blank=True, unique=True,
        help_text=_('Eindeutige Kennzeichnung (optional)')
    )
    depot = models.ForeignKey(
        Depot, on_delete=models.PROTECT, related_name='subscription_set')
    future_depot = models.ForeignKey(
        Depot, on_delete=models.PROTECT, related_name='future_subscription_set', null=True, blank=True,
        verbose_name=format_lazy(_('Zukünftiges {}'), Config.vocabulary('depot')),
        help_text='Nur setzen, wenn {} geändert werden soll'.format(Config.vocabulary('depot')))
    primary_member = models.ForeignKey(
        'Member', related_name='subscription_primary', null=True, blank=True, on_delete=models.PROTECT,
        verbose_name=_('Verwalter:in')
    )
    nickname = models.CharField(
        _('Spitzname'), max_length=30, blank=True,
        help_text=format_lazy(
            _('Ersetzt die {co_members} auf der {depot}-Liste.'),
            co_members=Config.vocabulary('co_member_pl'),
            depot=Config.vocabulary('depot'),
        )
    )
    start_date = models.DateField(
        _('Gewünschtes Startdatum'), null=False, default=temporal.start_of_next_business_year)
    end_date = models.DateField(
        _('Gewünschtes Enddatum'), null=True, blank=True)
    notes = models.TextField(
        _('Notizen'), blank=True,
        help_text=_('Notizen für Administration. Nicht sichtbar für {member}').format(
            member=Config.vocabulary('member')
        )
    )

    types = models.ManyToManyField('SubscriptionType', through='SubscriptionPart', related_name='subscriptions')

    objects = PolymorphicManager.from_queryset(SubscriptionQuerySet)()

    def __str__(self):
        return gettext('{subscription} ({id}) {content}').format(
            subscription=Config.vocabulary('subscription'),
            id=self.id,
            content=self.size,
        )

    @staticmethod
    def get_part_overview(parts):
        # building multi-dimensional dictionary [category_name][bundle_long_name][(type_name, type_long_name)] -> amount
        result = {}
        for part in parts.all():
            category_name = part.type.bundle.category.name
            category = result.get(category_name, {})
            bundle_name = part.type.bundle.long_name
            bundle = category.get(bundle_name, {})
            type_name = (part.type.name, part.type.long_name)
            bundle[type_name] = 1 + bundle.get(type_name, 0)
            category[bundle_name] = bundle
            result[category_name] = category
        return result

    @property
    def part_overview(self):
        return Subscription.get_part_overview(self.active_parts)

    @property
    def future_part_overview(self):
        return Subscription.get_part_overview(self.future_parts)

    @property
    def active_parts(self):
        # DEPRECATED: use parts.active() instead
        return self.parts.filter(q_isactive())

    @property
    def future_parts(self):
        # DEPRECATED: use parts.not_canceled() instead
        return self.parts.filter(~q_canceled() & ~q_deactivated())

    @property
    def active_and_future_parts(self):
        return self.parts.filter(~q_deactivated())

    @cached_property
    def content(self):
        """
        :return: list of parts annotated with bundle_name, category_name and amount
        """
        if hasattr(self, 'cached_content'):
            return self.cached_content
        return self.types.with_active_or_future_parts().annotate_content()

    def content_strings(self, sformat=None):
        """
        :param sformat: format string. defaults to SUB_OVERVIEW_FORMAT.format
        :return: list of formated strings describing each type and amount in this subscription
        """
        sformat = sformat or Config.sub_overview_format('format')
        return [sformat.format(
            category=t.category_name,
            bundle=t.bundle_name,
            type=t.name,
            amount=t.amount,
        ) for t in self.content]

    @property
    def size(self):
        """
        for backwards compatibility.
        :return: content_strings concatenated with SUB_OVERVIEW_FORMAT.delimiter
        """
        delimiter = Config.sub_overview_format('delimiter')
        return delimiter.join(self.content_strings())

    @property
    def types_changed(self):
        return self.parts.filter(~q_activated() | (q_canceled() & ~q_deactivation_planned())).filter(type__is_extra=False).count()

    @staticmethod
    def calc_subscription_amount(parts, bundle):
        # DEPRECATED
        return parts.filter(type__bundle=bundle).count()

    def subscription_amount(self, bundle):
        # DEPRECATED
        return self.calc_subscription_amount(self.active_parts, bundle)

    def subscription_amount_future(self, bundle):
        # DEPRECATED
        return self.calc_subscription_amount(self.future_parts, bundle)

    @property
    def price(self):
        result = 0
        for part in self.active_parts.all():
            result += part.type.price
        return result

    @property
    def all_shares(self):
        print('Subscription.all_shares is deprecated: Use available_shares instead')
        return ShareDao.all_shares_subscription(self).count()

    @property
    def shares(self):
        """all shares of members currently in this subscription"""
        current_members = self.current_members
        shares = Share.objects.filter(member__in=current_members)
        shares._bound_members = current_members
        return shares

    @property
    def available_shares(self):
        """amount of shares dedicated to subscription"""
        return self.shares.count_dedicated(only_total=True)

    @property
    def share_overflow(self):
        return self.available_shares - self.required_shares

    @property
    def required_shares(self):
        if hasattr(self, 'cached_required_shares'):
            return self.cached_required_shares
        result = 0
        for part in self.parts.not_canceled():
            result += part.type.shares
        return result

    @property
    def requires_membership(self):
        return Config.membership('enable') and self.parts.not_canceled().filter(type__requires_membership=True).exists()

    def co_members(self, of_member=None):
        of_member = of_member or self.primary_member
        if of_member is None:
            return self.current_members
        return self.current_members.exclude(pk=of_member.pk)

    @property
    def future_members(self):
        if hasattr(self, 'override_future_members'):
            return self.override_future_members
        return set(self.members.joining())

    @property
    def current_members(self):
        if self.waiting:
            return self.members.active()
        elif self.inactive:
            return self.members.all()
        else:
            return self.members.joined().active()

    @admin.display(description=primary_member.verbose_name)
    def primary_member_nullsave(self):
        member = self.primary_member
        return str(member) if member is not None else ''

    @property
    def extra_subscriptions(self):
        return self.active_parts.filter(type__is_extra=True)

    @property
    def future_extra_subscriptions(self):
        return self.future_parts.filter(type__is_extra=True)

    @property
    def active_and_future_extra_subscriptions(self):
        return self.active_and_future_parts.filter(type__is_extra=True)

    @property
    def extrasubscriptions_changed(self):
        return self.parts.filter(~q_activated() | (q_canceled() & ~q_deactivation_planned())).filter(type__is_extra=True).count()

    def extra_subscription_amount(self, extra_sub_type):
        # DEPRECATED
        return self.extra_subscriptions.filter(type=extra_sub_type).count()

    @staticmethod
    def next_size_change_date():
        return temporal.start_of_next_business_year()

    def next_end_date(self, cancellation_date=None):
        cancellation_date = cancellation_date or datetime.date.today()
        relevant_parts = self.parts.not_canceled()
        next_regular_ends = [
            # consider trial end dates
            trial.end_of_trial_date
            for trial in relevant_parts.filter(
                activation_date__isnull=False
            ).is_trial()
        ] + [
            # consider custom billing periods
            type.next_regular_end_date(cancellation_date)
            for type in SubscriptionType.objects.filter(
                subscription_parts__in=relevant_parts.non_trial(),
                periods__isnull=False,
            ).distinct()
        ]
        # consider "regular" parts
        if relevant_parts.non_trial().filter(type__periods=None).exists():
            next_regular_ends.append(
                temporal.next_subscription_end_date(cancellation_date)
            )
        # only 1 end_date can be stored in subscription. Use the maximum.
        if next_regular_ends:
            return max(next_regular_ends)
        return None

    def activate_future_depot(self):
        if self.future_depot is not None:
            self.depot = self.future_depot
            self.future_depot = None
            self.save()
            depot_change_confirmed.send(Subscription, instance=self)

    def deactivate(self, date=None):
        if self.primary_member:
            # can't deactivate sub before current primary member joined it.
            join_date = self.subscriptionmembership_set.get(member=self.primary_member).join_date
            if join_date and (not date or date < join_date):
                date = join_date
        super().deactivate(date)

    def cancel(self, date=None, end_date=None, message=None):
        self.end_date = end_date
        super().cancel(date)
        adminnotification.subscription_canceled(self, message)

    def clean(self):
        check_sub_reactivation(self)
        check_sub_consistency(self)

    @notifiable
    class Meta:
        verbose_name = Config.vocabulary('subscription')
        verbose_name_plural = Config.vocabulary('subscription_pl')
        permissions = (
            ('can_filter_subscriptions', _('Benutzer kann {0} filtern').format(Config.vocabulary('subscription'))),
            ('can_change_deactivated_subscriptions', _('Benutzer kann deaktivierte {0} ändern').format(Config.vocabulary('subscription'))),
            ('notified_on_depot_change', _('Wird bei {0}-Änderung informiert').format(Config.vocabulary('depot'))),
        )


class SubscriptionPart(JuntagricoBaseModel, SimpleStateModel):
    subscription = models.ForeignKey('Subscription', related_name='parts', on_delete=models.CASCADE,
                                     verbose_name=Config.vocabulary('subscription'))
    type = models.ForeignKey('SubscriptionType', related_name='subscription_parts', on_delete=models.PROTECT,
                             verbose_name=format_lazy(_('{0}-Typ'), Config.vocabulary('subscription')))

    objects = SubscriptionPartQuerySet.as_manager()

    def __str__(self):
        try:
            return Config.sub_overview_format('part_format').format(
                category=self.type.bundle.get_category_name(),
                bundle=self.type.bundle.long_name,
                type=self.type.name,
                type_long=self.type.long_name,
                price=self.type.price
            )
        except KeyError as k:
            return gettext('Fehler in der Einstellung SUB_OVERVIEW_FORMAT.part_format. {k} kann nicht aufgelöst werden.').format(k=k)

    @property
    def can_cancel(self):
        return self.cancellation_date is None and self.subscription.future_parts.count() > 1

    def cancel(self, date=None):
        super().cancel(date)
        # if last part was canceled, also cancel subscription
        if not self.subscription.canceled and not self.subscription.parts.not_canceled().exists():
            self.subscription.cancel(date)

    def deactivate(self, date=None):
        super().deactivate(date)
        # if last part is deactivated, also deactivate subscription
        if self.subscription.deactivation_date is None and not self.subscription.parts.filter(deactivation_date=None).exists():
            self.subscription.deactivate(self.subscription.parts.aggregate(Max('deactivation_date'))['deactivation_date__max'])

    @property
    def is_extra(self):
        return self.type.is_extra

    @property
    def is_trial(self):
        return self.type.trial_days > 0

    @cached_property
    def remaining_trial_days(self):
        """
        The end of the trial period is the deactivation_date, if set, otherwise it is activation_date + trial_days.
        :return: remaining days of trial if is a trial and has started, otherwise None
        """
        if self.is_trial and self.activation_date is not None:
            today = datetime.date.today()
            end = self.end_of_trial_date
            return (end - today).days

    @cached_property
    def end_of_trial_date(self):
        if self.is_trial and self.activation_date is not None:
            return self.deactivation_date or (self.activation_date + datetime.timedelta(days=self.type.trial_days))

    def follow_up_parts(self):
        """
        :return: non-trial parts from the same subscription that are waiting or active after this part.
        """
        # performance shortcut. see SubscriptionTrialPartView
        if not getattr(self, 'has_no_other_parts', False):
            return self.subscription.parts.non_trial().waiting(self.activation_date)
        return SubscriptionPart.objects.none()

    def clean(self):
        check_sub_part_consistency(self)

    @notifiable
    class Meta:
        verbose_name = format_lazy(_('{} Bestandteil'), Config.vocabulary('subscription'))
        verbose_name_plural = format_lazy(_('{} Bestandteile'), Config.vocabulary('subscription'))


class SubscriptionSurcharge(JuntagricoBaseModel):
    subscription = models.ForeignKey(
        'Subscription',
        related_name='surcharges',
        on_delete=models.CASCADE,
        verbose_name=Config.vocabulary('subscriptionadmin'),
    )
    description = models.CharField(
        _('Bezeichnung'),
        max_length=255,
        blank=True,
    )
    amount = models.DecimalField(
        _('Betrag'), max_digits=9, decimal_places=2, help_text=_('Verwende negative Beträge für Rabatte.')
    )
    required_assignments = models.FloatField(_('Anz. benötigter Arbeitseinsätze'), default=0)
    required_core_assignments = models.FloatField(_('Anz. benötigter Kern-Arbeitseinsätze'), default=0)
    date = models.DateField(_('Verrechnungsdatum'))

    objects = SubscriptionSurchargeQuerySet.as_manager()


class SubscriptionAbsence(JuntagricoBaseModel):
    subscription = models.ForeignKey(
        'Subscription',
        related_name='absences',
        on_delete=models.CASCADE,
    )
    start_date = models.DateField(_('Von'))
    end_date = models.DateField(_('Bis'))

    class Meta:
        constraints = [
            CheckConstraint(
                condition=Q(start_date__lte=F('end_date')),
                name=_('Startdatum muss vor Enddatum liegen.'),
            )
        ]
