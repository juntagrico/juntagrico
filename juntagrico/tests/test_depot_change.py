import datetime

from django.contrib.auth.models import Permission
from django.core import mail
from django.core.management import call_command
from django.urls import reverse

from . import JuntagricoTestCase
from ..entity.member import SubscriptionMembership
from ..entity.subs import Subscription
from ..signals import sub_depot_changed

MARKER = 'DEPOT-ACCESS-MARKER-0001'


class DepotAccessInformationTests(JuntagricoTestCase):
    """The depot access information is documented as "only visible for members of the depot"."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.depot.access_information = MARKER
        cls.depot.save()
        today = datetime.date.today()
        # account that never had a subscription in this depot
        cls.outsider = cls.create_member('outsider@x.invalid')
        # account that left a running subscription of the depot yesterday
        cls.former = cls.create_member('former@x.invalid')
        running_sub = cls.create_sub(cls.depot, cls.sub_type, today - datetime.timedelta(60))
        SubscriptionMembership.objects.create(
            member=cls.former, subscription=running_sub,
            join_date=today - datetime.timedelta(60), leave_date=today - datetime.timedelta(1),
        )
        # account that belongs to a subscription that was deactivated yesterday
        cls.ended = cls.create_member('ended@x.invalid')
        SubscriptionMembership.objects.create(
            member=cls.ended, subscription=cls.sub3,
            join_date=today - datetime.timedelta(3),
        )

    def get_depot_page(self, member):
        return self.assertGet(reverse('depot', args=[self.depot.pk]), member=member)

    def test_current_subscriber_sees_access_information_of_own_depot(self):
        self.assertContains(self.get_depot_page(self.member), MARKER)

    def test_account_without_subscription_in_depot_does_not_see_access_information(self):
        self.assertNotContains(self.get_depot_page(self.outsider), MARKER)

    def test_member_who_left_the_subscription_does_not_see_access_information(self):
        self.assertNotContains(self.get_depot_page(self.former), MARKER)

    def test_member_of_deactivated_subscription_does_not_see_access_information(self):
        self.assertNotContains(self.get_depot_page(self.ended), MARKER)

    def test_member_of_not_yet_started_subscription_still_sees_access_information(self):
        # not changed by the fix: the depot page is the landing page of members who start soon
        self.assertContains(self.get_depot_page(self.member2), MARKER)


class DepotChangeTests(JuntagricoTestCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

        cls.admin.user.user_permissions.add(
            Permission.objects.get(codename='notified_on_depot_change'))
        cls.admin.user.save()

        cls.another_sub = cls.create_sub(cls.depot, cls.sub_type, future_depot=cls.depot2)
        cls.member4.join_subscription(cls.another_sub, True)

    def testDepotChangeWaiting(self):
        """For not yet active subscriptions the depot should change immediately"""
        self.assertPost(reverse('depot-change', args=[self.sub2.pk]), {'depot': self.depot2.pk}, member=self.member2)
        self.sub2.refresh_from_db()
        self.assertEqual(self.sub2.depot, self.depot2)
        self.assertIsNone(self.sub2.future_depot)
        self.assertEqual(len(mail.outbox), 1)  # admin notification email

    def testDepotChange(self):
        """On active subscriptions future depot is changed and waits for confirmation"""
        self.assertGet(reverse('depot-change', args=[self.sub.pk]))
        self.assertPost(reverse('depot-change', args=[self.sub.pk]), {'depot': self.depot2.pk})
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.depot, self.depot)
        self.assertEqual(self.sub.future_depot, self.depot2)
        self.assertEqual(len(mail.outbox), 1)  # admin notification email

    def testDepotChangesList(self):
        """Test that depot change list opens for admins and not for members"""
        self.assertGet(reverse('manage-sub-depot-changes'))
        self.assertGet(reverse('manage-sub-depot-changes'), member=self.member2, code=403)

    def testDepotChangeConfirmSingle(self):
        """Test that admin can confirm a depot change manually, and normal members can't"""
        self.assertGet(reverse('manage-sub-depot-change-confirm-single', args=[self.another_sub.pk]),
                       member=self.member2, code=302)
        self.another_sub.refresh_from_db()
        self.assertEqual(self.another_sub.depot, self.depot)
        self.assertGet(reverse('manage-sub-depot-change-confirm-single', args=[self.another_sub.pk]), code=302)
        self.another_sub.refresh_from_db()
        self.assertEqual(self.another_sub.depot, self.depot2)
        self.assertIsNone(self.another_sub.future_depot)
        self.assertEqual(len(mail.outbox), 1)  # member notification of depot change

    def testDepotChangeConfirm(self):
        self.sub2.future_depot = self.depot2
        self.sub2.save()
        self.assertPost(reverse('manage-sub-depot-change-confirm'), code=302, data={'ids': f'{self.sub2.pk}_{self.another_sub.pk}'})
        self.sub2.refresh_from_db()
        self.another_sub.refresh_from_db()
        self.assertEqual(self.sub2.depot, self.depot2)
        self.assertIsNone(self.sub2.future_depot)
        self.assertEqual(self.another_sub.depot, self.depot2)
        self.assertIsNone(self.another_sub.future_depot)
        self.assertEqual(len(mail.outbox), 2)  # member notification of depot change

    def testDepotChangeOnListCreation(self):
        """Test that depot changes, when depot list is generated with --future option"""
        call_command('generate_depot_list', '--force', '--future')
        self.another_sub.refresh_from_db()
        self.assertEqual(self.another_sub.depot, self.depot2)
        self.assertIsNone(self.another_sub.future_depot)
        self.assertEqual(mail.outbox.pop(0).subject, 'Juntagrico - Depot geändert')  # member depot changed notification
        self.assertEqual(mail.outbox.pop(0).subject, 'Juntagrico - Neue Depot-Liste generiert')  # Admin notification on list generation


class SubDepotChangedSignalTests(JuntagricoTestCase):
    """sub_depot_changed is sent on any change of depot or future depot"""

    def setUp(self):
        super().setUp()
        self.received = []
        sub_depot_changed.connect(self.receiver, sender=Subscription)
        self.addCleanup(sub_depot_changed.disconnect, self.receiver, sender=Subscription)

    def receiver(self, sender, instance, old_depot, old_future_depot, **kwargs):
        stored = Subscription.objects.get(pk=instance.pk)
        self.received.append((old_depot, old_future_depot, stored.depot, stored.future_depot))

    def change_in_admin(self, depot, future_depot=None):
        sub = self.create_sub_now(self.depot, [self.sub_type3])  # doesn't require shares
        self.member4.join_subscription(sub, True)
        today = datetime.date.today().strftime('%d.%m.%Y')
        data = {
            'primary_member': self.member4.pk,
            'depot': depot.pk,
            'future_depot': future_depot.pk if future_depot else '',
            'start_date': '01.01.2018',
            'activation_date': today,
            'subscriptionmembership_set-TOTAL_FORMS': 1,
            'subscriptionmembership_set-INITIAL_FORMS': 1,
            'subscriptionmembership_set-0-id': sub.subscriptionmembership_set.get().pk,
            'subscriptionmembership_set-0-subscription': sub.pk,
            'subscriptionmembership_set-0-member': self.member4.pk,
            'subscriptionmembership_set-0-join_date': today,
            'parts-TOTAL_FORMS': 1,
            'parts-INITIAL_FORMS': 1,
            'parts-0-id': sub.parts.get().pk,
            'parts-0-subscription': sub.pk,
            'parts-0-activation_date': today,
            'parts-0-type': sub.parts.get().type.pk,
            'surcharges-TOTAL_FORMS': 0,
            'surcharges-INITIAL_FORMS': 0,
            'absences-TOTAL_FORMS': 0,
            'absences-INITIAL_FORMS': 0,
        }
        url = reverse('admin:juntagrico_subscription_change', args=[sub.pk])
        self.assertPost(url, data, member=self.admin, code=302)

    def test_admin_changes_depot(self):
        self.change_in_admin(self.depot2)
        self.assertEqual(self.received, [(self.depot, None, self.depot2, None)])

    def test_admin_changes_future_depot(self):
        self.change_in_admin(self.depot, self.depot2)
        self.assertEqual(self.received, [(self.depot, None, self.depot, self.depot2)])

    def test_admin_saves_without_depot_change(self):
        self.change_in_admin(self.depot)
        self.assertEqual(self.received, [])

    def test_member_requests_change(self):
        self.assertPost(reverse('depot-change', args=[self.sub.pk]), {'depot': self.depot2.pk})
        self.assertEqual(self.received, [(self.depot, None, self.depot, self.depot2)])

    def test_activate_future_depot(self):
        self.sub.future_depot = self.depot2
        self.sub.save()
        self.received.clear()
        self.sub.activate_future_depot()
        self.assertEqual(self.received, [(self.depot, self.depot2, self.depot2, None)])

    def test_not_sent_on_creation(self):
        sub = Subscription(start_date=self.sub.start_date)
        sub.depot = self.depot
        sub.save()
        self.assertEqual(self.received, [])

    def test_receiver_can_save_instance(self):
        def saving_receiver(instance, **kwargs):
            instance.notes = 'depot changed'
            instance.save()

        sub_depot_changed.connect(saving_receiver, sender=Subscription)
        self.addCleanup(sub_depot_changed.disconnect, saving_receiver, sender=Subscription)
        self.sub.depot = self.depot2
        self.sub.save()
        self.assertEqual(self.received, [(self.depot, None, self.depot2, None)])
