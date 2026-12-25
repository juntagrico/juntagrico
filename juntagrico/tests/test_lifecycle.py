import datetime

from django.conf import settings
from django.core.exceptions import ValidationError

from juntagrico.entity.member import SubscriptionMembership
from juntagrico.entity.subs import Subscription, SubscriptionPart
from juntagrico.lifecycle.submembership import check_sub_membership_consistency_ms
from . import JuntagricoTestCase


class LifeCycleTests(JuntagricoTestCase):

    def testSubDeactivation(self, days_ago=0):
        today = datetime.date.today()
        start = today - datetime.timedelta(days=10)
        end = today - datetime.timedelta(days=days_ago)
        member = self.create_member('email@email.email')
        if settings.ENABLE_SHARES:
            self.create_paid_share(member)
            self.create_paid_share(member)
        sub_data = {'depot': self.depot,
                    'future_depot': None,
                    'activation_date': start,
                    'deactivation_date': None,
                    'creation_date': '2017-03-27',
                    'start_date': '2018-01-01',
                    }
        sub = Subscription.objects.create(**sub_data)
        member.join_subscription(sub, True)
        partone = SubscriptionPart.objects.create(subscription=sub, type=self.sub_type, activation_date=start)
        SubscriptionPart.objects.create(subscription=sub, type=self.sub_type, activation_date=start,
                                        cancellation_date=today, deactivation_date=today)
        sub.deactivate(end)
        # deactivation is today in any case, because primary member joined today.
        sub.refresh_from_db()
        self.assertEqual(sub.deactivation_date, today)
        partone.refresh_from_db()
        self.assertEqual(partone.deactivation_date, today)

    def testSubRetroDeactivation(self):
        self.testSubDeactivation(5)


class SubActivationMembersTests(JuntagricoTestCase):
    """
    On activation, the members join the new subscription.
    They must have left their other subscriptions before, which may continue with other members.
    """

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.activation_date = datetime.date.today() + datetime.timedelta(days=30)
        # member3 is co-member of the active self.sub, that continues with self.member
        cls.member3.join_subscription(cls.sub2)
        cls.old_membership = SubscriptionMembership.objects.get(member=cls.member3, subscription=cls.sub)

    def leave_old_subscription(self, leave_date):
        self.old_membership.leave_date = leave_date
        self.old_membership.save()

    def testActivationWhileInOtherSubscription(self):
        with self.assertRaises(ValidationError) as context:
            self.sub2.activate(self.activation_date)
        self.assertEqual(context.exception.code, 'member_in_other_subscription')
        self.assertIn(str(self.sub.id), context.exception.message)

    def testActivationAfterLeavingContinuingSubscription(self):
        self.leave_old_subscription(self.activation_date - datetime.timedelta(days=1))
        self.sub2.activate(self.activation_date)
        self.sub2.refresh_from_db()
        self.assertEqual(self.sub2.activation_date, self.activation_date)
        new_membership = SubscriptionMembership.objects.get(member=self.member3, subscription=self.sub2)
        self.assertEqual(new_membership.join_date, self.activation_date)
        # the old subscription continues with its other members
        self.sub.refresh_from_db()
        self.assertIsNone(self.sub.deactivation_date)

    def testActivationOnLeaveDate(self):
        # the memberships may not overlap: leaving and joining on the same day is not possible
        self.leave_old_subscription(self.activation_date)
        with self.assertRaises(ValidationError):
            self.sub2.activate(self.activation_date)

    def testActivationAfterOtherSubscriptionEnds(self):
        # e.g. a trial subscription that ends before
        self.sub.deactivate(self.activation_date - datetime.timedelta(days=1))
        self.sub2.activate(self.activation_date)
        self.sub2.refresh_from_db()
        self.assertEqual(self.sub2.activation_date, self.activation_date)

    def testMovingLeaveDateAfterActivation(self):
        # the old membership can not be extended into the new subscription afterwards
        self.leave_old_subscription(self.activation_date - datetime.timedelta(days=1))
        self.sub2.activate(self.activation_date)
        with self.assertRaises(ValidationError):
            self.leave_old_subscription(self.activation_date + datetime.timedelta(days=1))


class SubMembershipOverlapTests(JuntagricoTestCase):
    """A member can only be in 1 subscription at a time: the periods of the subscription memberships may not overlap"""

    def assertOverlap(self, other, this, overlaps=True):
        """
        :param other: (join_date, leave_date) of an existing subscription membership
        :param this: (join_date, leave_date) of the subscription membership to check
        """
        SubscriptionMembership.objects.filter(member=self.member5).delete()
        # create without the checks of save
        SubscriptionMembership.objects.bulk_create([SubscriptionMembership(
            member=self.member5, subscription=self.sub, join_date=other[0], leave_date=other[1]
        )])
        sub_membership = SubscriptionMembership(
            member=self.member5, subscription=self.sub2, join_date=this[0], leave_date=this[1]
        )
        if overlaps:
            with self.assertRaises(ValidationError, msg=f'{other} and {this} overlap'):
                check_sub_membership_consistency_ms(sub_membership)
        else:
            check_sub_membership_consistency_ms(sub_membership)

    def testOverlaps(self):
        d = datetime.date
        # other continues
        self.assertOverlap((d(2025, 1, 1), None), (d(2026, 1, 1), d(2026, 6, 1)))
        self.assertOverlap((d(2025, 1, 1), None), (d(2026, 1, 1), None))
        # other within this
        self.assertOverlap((d(2026, 2, 1), d(2026, 3, 1)), (d(2026, 1, 1), d(2026, 6, 1)))
        # this within other
        self.assertOverlap((d(2025, 1, 1), d(2027, 1, 1)), (d(2026, 1, 1), d(2026, 6, 1)))
        # other ends within this
        self.assertOverlap((d(2025, 1, 1), d(2026, 3, 1)), (d(2026, 1, 1), d(2026, 6, 1)))
        # other starts within this
        self.assertOverlap((d(2026, 3, 1), None), (d(2026, 1, 1), d(2026, 6, 1)))
        # leaving and joining on the same day
        self.assertOverlap((d(2025, 1, 1), d(2026, 12, 30)), (d(2026, 12, 30), None))
        # two waiting subscriptions
        self.assertOverlap((None, None), (None, None))

    def testNoOverlaps(self):
        d = datetime.date
        # other ended before
        self.assertOverlap((d(2025, 1, 1), d(2026, 12, 29)), (d(2026, 12, 30), None), overlaps=False)
        # other starts after
        self.assertOverlap((d(2027, 1, 1), None), (d(2026, 1, 1), d(2026, 6, 1)), overlaps=False)
        # waiting and active subscription
        self.assertOverlap((d(2025, 1, 1), None), (None, None), overlaps=False)
        self.assertOverlap((None, None), (d(2026, 1, 1), None), overlaps=False)


class MemberDeactivationTests(JuntagricoTestCase):
    def setUp(self):
        self.account = self.create_member('former_admin@email.email')
        self.end = datetime.date.today() + datetime.timedelta(days=10)
        self.sub = self.create_sub_now(self.depot)
        self.account.join_subscription(self.sub, True)

    def testWithSubscriptionEndingByThen(self):
        self.sub.cancellation_date = datetime.date.today()
        self.sub.deactivation_date = self.end
        self.sub.save()
        self.account.deactivation_date = self.end
        self.account.save()

    def testWithSubscriptionEndingLater(self):
        self.sub.cancellation_date = datetime.date.today()
        self.sub.deactivation_date = self.end + datetime.timedelta(days=1)
        self.sub.save()
        self.account.deactivation_date = self.end
        with self.assertRaises(ValidationError) as context:
            self.account.save()
        self.assertEqual(context.exception.code, 'is_primary_member')
