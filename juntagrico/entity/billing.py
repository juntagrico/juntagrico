import datetime

from django.db import models
from django.utils.translation import gettext_lazy as _

from juntagrico.entity import JuntagricoBasePoly, JuntagricoBaseModel
from juntagrico.util.temporal import month_choices, calculate_last_offset, calculate_next_offset


class Billable(JuntagricoBasePoly):
    '''
    Parent type for billables.
    '''

    class Meta:
        verbose_name = _('Verrechenbare Einheit')
        verbose_name_plural = _('Verrechenbare Einheiten')


class BillingPeriod(JuntagricoBaseModel):
    '''
    Billing Period for subscription product for which a bill has to be issued
    '''

    type = models.ForeignKey('SubscriptionType', related_name='periods', null=True, blank=False,
                             on_delete=models.PROTECT)
    price = models.DecimalField(_('Preis'), max_digits=10, decimal_places=2)
    start_day = models.PositiveIntegerField(_('Start Tag'))
    start_month = models.PositiveIntegerField(
        _('Start Monat'), choices=month_choices)
    end_day = models.PositiveIntegerField(_('End Tag'))
    end_month = models.PositiveIntegerField(
        _('End Monat'), choices=month_choices)
    cancel_day = models.PositiveIntegerField(_('Kündigungs Tag'))
    cancel_month = models.PositiveIntegerField(
        _('Kündigungs Monat'), choices=month_choices)
    code = models.TextField(_('Code für Teilabrechnung'), default='', blank=True)

    def clean(self):
        for prefix in ('start', 'end', 'cancel'):
            day = getattr(self, f'{prefix}_day')
            if day is not None:
                setattr(self, f'{prefix}_day', max(1, min(day, 31)))

    def get_actual_start(self, activation_date=None):
        start = calculate_last_offset(self.start_day, self.start_month)
        if activation_date is None:
            return start
        return max(activation_date, start)

    def get_actual_end(self):
        return calculate_next_offset(self.end_day, self.end_month)

    def get_actual_cancel(self):
        return calculate_next_offset(
            self.cancel_day, self.cancel_month, self.get_actual_start()
        )
    
    def next_regular_end_date(self, cancellation_date=None):
        cancellation_date = cancellation_date or datetime.date.today()
        next_regular_cancellation_date = calculate_next_offset(
            self.cancel_day, self.cancel_month, cancellation_date
        )
        return calculate_next_offset(
            self.end_day, self.end_month, next_regular_cancellation_date
        )

    def __str__(self):
        return '{0}({1}.{2} - {3}.{4})'.format(self.type.name,
                                               self.start_day,
                                               self.start_month,
                                               self.end_day,
                                               self.end_month)

    class Meta:
        verbose_name = _('Verrechnungsperiode')
        verbose_name_plural = _('Verrechnungsperioden')
