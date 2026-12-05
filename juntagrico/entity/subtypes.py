from django.db import models
from django.core.validators import MinValueValidator
from django.utils.text import format_lazy
from django.utils.translation import gettext_lazy as _, gettext

from juntagrico.config import Config
from juntagrico.entity import JuntagricoBaseModel
from juntagrico.queryset.subtypes import SubscriptionTypeQueryset, ProductSizeQueryset, SubscriptionProductQueryset
from juntagrico.util import temporal


class SubscriptionProduct(JuntagricoBaseModel):
    '''
    Product of subscription
    '''
    name = models.CharField(_('Name'), max_length=100, unique=True)
    description = models.TextField(_('Beschreibung'), blank=True)
    sort_order = models.PositiveIntegerField(_('Reihenfolge'), default=0, blank=False, null=False)

    objects = SubscriptionProductQueryset.as_manager()

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = format_lazy(_('{0}-Produkt'), Config.vocabulary('subscription'))
        verbose_name_plural = format_lazy(_('{0}-Produkt'), Config.vocabulary('subscription'))
        ordering = ['sort_order']


class ProductSize(JuntagricoBaseModel):
    """
    Items inside a subscription bundle
    """
    name = models.CharField(_('Name'), max_length=100)
    units = models.FloatField(_('Einheiten'), default=1.0)
    show_on_depot_list = models.BooleanField(_('Sichtbar auf Depotliste'), default=True)
    product = models.ForeignKey('SubscriptionProduct', on_delete=models.CASCADE, related_name='sizes', verbose_name=_('Produkt'))
    sort_order = models.PositiveIntegerField(_('Reihenfolge'), default=0, blank=False, null=False)

    objects = ProductSizeQueryset.as_manager()

    def __str__(self):
        return f'{self.name} {self.product.name}'

    class Meta:
        verbose_name = _('Produktgrösse')
        verbose_name_plural = _('Produktgrössen')
        constraints = [
            models.UniqueConstraint(fields=['name', 'product'], name='unique_name_product'),
        ]
        ordering = ['sort_order']


class SubscriptionBundleProductSize(models.Model):
    # through model is needed to allow duplicate m2m relationships
    bundle = models.ForeignKey('SubscriptionBundle', on_delete=models.CASCADE)
    product_size = models.ForeignKey(ProductSize, on_delete=models.CASCADE)


class SubscriptionCategory(JuntagricoBaseModel):
    """
    category of subscription for grouping in order process
    """
    name = models.CharField(_('Name'), max_length=100, unique=True, blank=True)
    description = models.TextField(_('Beschreibung'), blank=True)
    sort_order = models.PositiveIntegerField(_('Reihenfolge'), default=0, blank=False, null=False)

    def __str__(self):
        return self.name or gettext('(Ohne Namen)')

    class Meta:
        verbose_name = format_lazy(_('{0}-Kategorie'), Config.vocabulary('subscription'))
        verbose_name_plural = format_lazy(_('{0}-Kategorie'), Config.vocabulary('subscription'))
        ordering = ['sort_order']


class SubscriptionBundle(JuntagricoBaseModel):
    '''
    Subscription Bundle
    '''
    long_name = models.CharField(_('Langer Name'), max_length=100)
    description = models.TextField(_('Beschreibung'), blank=True)
    category = models.ForeignKey('SubscriptionCategory', on_delete=models.SET_NULL,
                                 related_name='bundles', verbose_name=_('Kategorie'), null=True, blank=True,
                                 help_text=_('Wenn leer, kann dieses Paket nicht bestellt werden.'))
    product_sizes = models.ManyToManyField(
        'ProductSize', related_name='bundles', verbose_name=_('Produktgrössen'),
        through=SubscriptionBundleProductSize
    )
    sort_order = models.PositiveIntegerField(_('Reihenfolge'), default=0, blank=False, null=False)

    def __str__(self):
        return f'{self.get_category_name()} - {self.long_name}'

    def get_category_name(self):
        return str(self.category or _("(Nicht Bestellbar)"))

    class Meta:
        verbose_name = format_lazy(_('{0}-Paket'), Config.vocabulary('subscription'))
        verbose_name_plural = format_lazy(_('{0}-Pakete'), Config.vocabulary('subscription'))
        ordering = ['sort_order']


class SubscriptionType(JuntagricoBaseModel):
    '''
    Subscription types
    '''
    name = models.CharField(_('Name'), max_length=100)
    long_name = models.CharField(_('Langer Name'), max_length=100, blank=True)
    bundle = models.ForeignKey('SubscriptionBundle', on_delete=models.PROTECT,
                               related_name='types', verbose_name=_('Paket'))
    requires_membership = models.BooleanField(
        _('Erfordert {membership}').format(membership=Config.vocabulary('membership')),
        default=True
    )
    shares = models.IntegerField(
        _('Anz benötigter {shares}').format(
            shares=Config.vocabulary('share_pl')
        ),
        default=0,
    )
    required_assignments = models.FloatField(_('Anz benötigter Arbeitseinsätze'))
    required_core_assignments = models.FloatField(_('Anz benötigter Kern Arbeitseinsätze'), default=0)
    price = models.DecimalField(_('Preis'), max_digits=9, decimal_places=2)
    visible = models.BooleanField(_('Sichtbar'), default=True)
    is_extra = models.BooleanField(_('Ist Zusatzabo'), default=False)
    trial = models.BooleanField(_('Probe-Abo'), default=False)  # Deprecated
    trial_days = models.IntegerField(_('Probedauer in Tagen'), default=0)
    description = models.TextField(_('Beschreibung'), blank=True)
    sort_order = models.PositiveIntegerField(_('Reihenfolge'), default=0, blank=False, null=False)
    # Interval of the subscription (e.g 2 for every 2 weeks)
    interval = models.PositiveIntegerField(_('Intervall'), default=1, blank=False, null=False,
                                           validators=[MinValueValidator(1)],
                                           help_text=_('Intervall der Lieferung in Wochen,'
                                                       '1 heisst jede Woche, 2 heisst alle 2 Wochen, usw.'))
    offset = models.PositiveIntegerField(_('Versatz'), default=0, blank=False, null=False,
                                         help_text=_('Versatz der Lieferung in Wochen, '
                                                     '0 entspricht einer Lieferung ab der ersten Kalenderwoche, '
                                                     '1 entspricht einer Lieferung ab der zweiten Kalenderwoche, usw.'))

    objects = SubscriptionTypeQueryset.as_manager()

    @property
    def has_periods(self):
        return self.periods.exists()

    def next_regular_end_date(self, cancellation_date=None):
        # trial parts have no regular end date
        if self.trial_days > 0:
            return None
        # consider custom billing periods
        next_regular_ends = [
            period.next_regular_end_date(cancellation_date)
            for period in self.periods.all()
        ]
        if next_regular_ends:
            return min(next_regular_ends)
        # consider regular end of business year
        return temporal.next_subscription_end_date(cancellation_date)

    @property
    def display_name(self):
        return '-'.join([str(self.bundle), self.long_name])

    def __str__(self):
        return '-'.join([str(self.bundle), self.name])

    def __lt__(self, other):
        return self.pk < other.pk

    class Meta:
        verbose_name = format_lazy(_('{0}-Typ'), Config.vocabulary('subscription'))
        verbose_name_plural = format_lazy(_('{0}-Typen'), Config.vocabulary('subscription'))
        ordering = ['sort_order']
