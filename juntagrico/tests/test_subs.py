import datetime
import re

from django.conf import settings
from django.contrib.auth.models import Permission
from django.core import mail
from django.test import tag
from django.urls import reverse

from . import JuntagricoTestCaseWithShares
from ..entity.member import SubscriptionMembership, Invitee
from ..entity.membership import Membership
from ..entity.subs import SubscriptionAbsence, SubscriptionPart, Subscription
from ..entity.subtypes import SubscriptionType


class SubscriptionTests(JuntagricoTestCaseWithShares):
    def testSub(self):
        self.assertGet(reverse('subscription-landing'), 302)
        self.assertGet(reverse('subscription-single', args=[self.sub.pk]))
        self.assertGet(reverse('subscription-single', args=[self.sub.pk]), member=self.member3)
        self.assertGet(reverse('subscription-single', args=[self.canceled_sub.pk]), member=self.member6)
        SubscriptionMembership.objects.create(member=self.member, subscription=self.sub2)
        self.assertGet(reverse('subscription-single', args=[self.sub.pk]))
        self.assertGet(reverse('subscription-single', args=[self.sub2.pk]))

    def testPrimaryChange(self):
        self.assertGet(reverse('primary-change', args=[self.sub.pk]))
        Membership.objects.create(account=self.member3)
        self.assertGet(reverse('primary-change', args=[self.sub.pk]))
        self.assertPost(reverse('primary-change', args=[self.sub.pk]), {'primary_member': self.member3.pk}, 302)
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.primary_member, self.member3)

    def testPrimaryChangeWithoutComemberFails(self):
        self.assertGet(reverse('primary-change', args=[self.sub2.pk]), member=self.member2)
        self.assertPost(reverse('primary-change', args=[self.sub2.pk]), {
            'primary_member': self.member3.pk
        }, 200, self.member2)
        self.sub.refresh_from_db()
        self.assertEqual(self.sub2.primary_member, self.member2)

    def testPrimaryChangeError(self):
        # can't change to non-member as sub-type requires membership
        self.assertPost(reverse('primary-change', args=[self.sub.pk]), {'primary_member': self.member3.pk}, 200)
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.primary_member, self.member)

    def testDepot(self):
        self.assertGet(reverse('depot', args=[self.depot.pk]))
        self.assertGet(reverse('depot', args=[self.depot2.pk]))
        self.assertGet(reverse('depot-landing'))

    def testNicknameChange(self):
        test_nickname = 'My Nickname'
        self.assertGet(reverse('nickname-change', args=[self.sub.pk]))
        self.assertPost(reverse('nickname-change', args=[self.sub.pk]), {'nickname': test_nickname}, 302)
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.nickname, test_nickname)

    def testPartOrder(self):
        with (self.settings(BUSINESS_YEAR_CANCELATION_MONTH=12)):
            self.assertGet(reverse('part-order', args=[self.sub.pk]))
            post_data = {
                f'amount[{type_id}]': 1 if i == 1 else 0
                for i, type_id in enumerate(SubscriptionType.objects.order_by('id').values_list('id', flat=True))
            }
            initial_count = self.sub.future_parts.count()
            # order a type2 part, but with insufficient shares. Should fail, i.e., not change anything
            if settings.ENABLE_SHARES:
                self.assertPost(reverse('part-order', args=[self.sub.pk]), post_data)
                self.sub.refresh_from_db()
                self.assertEqual(self.sub.future_parts.count(), initial_count)
                self.assertFalse(self.sub.future_parts.filter(type=self.sub_type2).exists())
            # Add 2 shares. Then order a part that requires 2 shares. Should succeed.
            self.create_paid_share(self.member)
            self.create_paid_share(self.member)
            self.assertPost(reverse('part-order', args=[self.sub.pk]), post_data, code=302)
            self.sub.refresh_from_db()
            self.assertEqual(self.sub.future_parts.count(), initial_count + 1)
            self.assertTrue(self.sub.future_parts.filter(type=self.sub_type2).exists())

    @tag('shares')
    def testTypeChangeOnInsufficientShares(self):
        part = self.sub.parts.get(type=self.sub_type)
        self.assertGet(reverse('part-change', args=[part.pk]))
        initial_count = self.sub.future_parts.count()
        post_data = {'part_type': self.sub_type2.pk}
        # should fail
        self.assertPost(reverse('part-change', args=[part.pk]), post_data)
        self.sub.refresh_from_db()
        # check: type and amount unchanged
        self.assertEqual(self.sub.future_parts.count(), initial_count)
        self.assertTrue(self.sub.future_parts.filter(type=self.sub_type).exists())

    def testTypeChange(self):
        # add a shares for type2
        self.create_paid_share(self.member)
        mail.outbox.clear()
        # change active part
        part = self.sub.active_parts.get(type=self.sub_type)
        self.assertGet(reverse('part-change', args=[part.pk]))
        initial_count = self.sub.future_parts.count()
        post_data = {'part_type': self.sub_type2.pk}
        self.assertPost(reverse('part-change', args=[part.pk]), post_data, code=302)
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.future_parts.count(), initial_count, 'part number should not change')
        self.assertTrue(self.sub.future_parts.filter(type=self.sub_type2).exists(), 'unexpected part type')
        part.refresh_from_db()
        self.assertTrue(part.canceled, 'part should be canceled')
        # check notification was sent to admins
        self.assertEqual(len(mail.outbox), 1)

        # change waiting part
        part = self.sub.parts.filter(activation_date=None).first()
        post_data = {'part_type': self.sub_type.pk}
        self.assertPost(reverse('part-change', args=[part.pk]), post_data, code=302)
        self.sub.refresh_from_db()
        # check: has only one uncanceled part with first type
        self.assertEqual(self.sub.future_parts.count(), initial_count, 'part number should not change')
        self.assertTrue(self.sub.future_parts.filter(type=self.sub_type).exists(), 'unexpected part type')

    def cancelPart(self, part):
        today = datetime.date.today()
        self.assertGet(reverse('part-cancel', args=[part.id]), code=302)
        part.refresh_from_db()
        self.assertTrue(part.canceled)
        self.assertEqual(part.cancellation_date, today)

    def testCancelPart(self):
        part = self.sub.parts.first()
        self.cancelPart(part)

    def testCancelWaitingPart(self):
        # activate part in the future. Cancellation should still be possible today.
        part = self.sub.parts.first()
        part.activation_date = datetime.date.today() + datetime.timedelta(3)
        part.save()
        self.cancelPart(part)
        self.assertLess(part.cancellation_date, part.activation_date)

    def testInvite(self):
        self.assertGet(reverse('add-member', args=[self.sub.pk]), member=self.member)
        post_data = {
            'email': self.member4.email,
            # fields are required even with existing email
            'first_name': '-', 'last_name': '-',
        }
        if settings.ENABLE_SHARES:
            post_data['shares'] = 0
        self.assertPost(
            reverse('add-member', args=[self.sub.pk]),
            member=self.member, code=302,
            data=post_data
        )
        self.assertTrue(Invitee.objects.filter(email=self.member4.email).exists())
        self.assertEqual(len(mail.outbox), 1)  # invitation email

    def testJoinLeaveRejoin(self):
        # rejoining subscription on the same day should be possible
        post_data = {
            'email': self.member4.email,
            'first_name': self.member4.first_name,
            'last_name': self.member4.last_name,
            'addr_street': self.member4.addr_street,
            'addr_zipcode': '1234',
            'addr_location': self.member4.addr_location,
            'phone': self.member4.phone
        }
        if settings.ENABLE_SHARES:
            post_data['shares'] = 0
        self.create_paid_share(self.member4)
        self.member4.join_subscription(self.sub)
        self.assertPost(reverse('sub-leave', args=[self.sub.pk]), data={
            'leave_date': datetime.date.today(),
        }, code=302, member=self.member4)
        self.member4.join_subscription(self.sub)
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.subscriptionmembership_set.count(), 3)
        self.assertEqual(self.sub.current_members.count(), 3)

    def testRejoinPreviousSub(self):
        # rejoining on a later day should keep 2 subscription memberships
        today = datetime.date.today()
        a_while_ago = today - datetime.timedelta(days=10)
        old_sub = self.create_sub(self.depot, self.sub_type, activation_date=a_while_ago)
        SubscriptionMembership.objects.create(subscription=old_sub, member=self.member4, join_date=a_while_ago)
        self.member4.leave_subscription(changedate=datetime.date.today() - datetime.timedelta(days=5))
        self.assertEqual(old_sub.current_members.count(), 0)
        self.member4.join_subscription(old_sub)
        self.assertEqual(old_sub.current_members.count(), 1)
        self.assertEqual(old_sub.subscriptionmembership_set.count(), 2)
        # joining again is idempotent
        self.member4.join_subscription(old_sub)
        self.assertEqual(old_sub.current_members.count(), 1)
        self.assertEqual(old_sub.subscriptionmembership_set.count(), 2)
        # joining other will create waiting subscription membership there
        self.member4.join_subscription(self.sub)
        sub_membership = self.sub.subscriptionmembership_set.filter(member=self.member4)
        self.assertEqual(sub_membership.count(), 1)
        self.assertEqual(sub_membership.first().join_date, None)

    def testSubscriptionPageAfterRejoining(self):
        today = datetime.date.today()
        a_while_ago = today - datetime.timedelta(days=10)
        old_sub = self.create_sub(self.depot, self.sub_type, activation_date=a_while_ago)
        SubscriptionMembership.objects.create(subscription=old_sub, member=self.member4, join_date=a_while_ago)
        self.member4.leave_subscription(old_sub, changedate=today - datetime.timedelta(days=5))
        self.member4.join_subscription(old_sub)
        self.assertEqual(old_sub.subscriptionmembership_set.count(), 2)

        response = self.assertGet(reverse('subscription-single', args=[old_sub.pk]), member=self.member4)

        self.assertIsNone(response.context['subscription_membership'].leave_date)

    def testJoinFutureSub(self):
        # joining subscription with future activation date should set the join date to that same activation date.
        next_week = datetime.date.today() + datetime.timedelta(days=7)
        self.sub2.activate(next_week)
        self.member4.join_subscription(self.sub2)
        sub_membership = self.sub2.subscriptionmembership_set.filter(member=self.member4)
        self.assertEqual(sub_membership.count(), 1)
        self.assertEqual(sub_membership.first().join_date, next_week)

    def testPartDeActivation(self):
        new_part = SubscriptionPart.objects.create(subscription=self.sub, type=self.sub_type)
        self.assertGet(reverse('part-activate', args=[new_part.pk]), 302)
        new_part.refresh_from_db()
        self.assertTrue(new_part.active)
        self.assertGet(reverse('part-deactivate', args=[new_part.pk]), 302)
        new_part.refresh_from_db()
        self.assertTrue(new_part.inactive)

    def testServedOnWithAbsences(self):
        for start, end in ((1, 7), (21, 28)):
            SubscriptionAbsence.objects.create(
                subscription=self.sub,
                start_date=datetime.date(2027, 3, start),
                end_date=datetime.date(2027, 3, end),
            )
        # not served during each absence, including its first and last day, but served before, between and after them
        for day, served in ((1, False), (7, False), (8, True), (14, True), (20, True), (21, False), (28, False), (29, True)):
            with self.subTest(day=day):
                served_subs = Subscription.objects.served_on(datetime.date(2027, 3, day))
                self.assertEqual(self.sub in served_subs, served)

    def testFuture(self):
        response = self.assertGet(reverse('future'))
        self.assertGet(reverse('future'), member=self.member2, code=302)
        # counts must match the per subscription calculation
        lines = {line['name']: line for line in response.context['subscription_lines']}
        for bundle in (self.bundle, self.unused_bundle):
            self.assertEqual(lines[str(bundle)]['now'], sum(
                sub.subscription_amount(bundle) for sub in Subscription.objects.active()
            ))
            self.assertEqual(lines[str(bundle)]['future'], sum(
                sub.subscription_amount_future(bundle)
                for sub in Subscription.objects.filter(cancellation_date=None, deactivation_date=None)
            ))
        self.assertGreater(lines[str(self.bundle)]['now'], 0)
        self.assertEqual(lines[str(self.unused_bundle)]['now'], 0)

    def testSubscriptionMenuOpen(self):
        # subscription menu is expanded on the pages it links to, and collapsed elsewhere
        for url_name, is_open in (('future', True), ('manage-sub-pending', True), ('manage-member-active', False)):
            with self.subTest(url_name=url_name):
                content = self.assertGet(reverse(url_name)).content.decode()
                toggle = re.search(r'<a class="([^"]*)"[^>]*href="#subman"', content)
                menu = re.search(r'<div class="([^"]*)" id="subman"', content)
                self.assertEqual('collapsed' not in toggle[1].split(), is_open)
                self.assertEqual('show' in menu[1].split(), is_open)

    def testFutureReadPermission(self):
        # read permissions are enough to see the future view
        for codename in ('view_subscription', 'can_filter_subscriptions', 'change_subscription'):
            with self.subTest(codename=codename):
                self.member2.user.user_permissions.set([
                    Permission.objects.get(codename=codename, content_type__app_label='juntagrico')
                ])
                self.assertGet(reverse('future'), member=self.member2)
        # menu links to the view, but not to the views that require more permissions
        self.member2.user.user_permissions.set([Permission.objects.get(codename='can_filter_subscriptions')])
        response = self.assertGet(reverse('future'), member=self.member2)
        self.assertContains(response, f'href="{reverse("future")}"')
        self.assertNotContains(response, f'href="{reverse("manage-sub-pending")}"')
        self.assertGet(reverse('manage-sub-pending'), member=self.member2, code=403)
        # unrelated permissions are not enough
        self.member2.user.user_permissions.set([Permission.objects.get(codename='can_filter_members')])
        self.assertGet(reverse('future'), member=self.member2, code=302)
        # counts must match the per subscription calculation
        lines = {line['name']: line for line in response.context['subscription_lines']}
        for bundle in (self.bundle, self.unused_bundle):
            self.assertEqual(lines[str(bundle)]['now'], sum(
                sub.subscription_amount(bundle) for sub in Subscription.objects.active()
            ))
            self.assertEqual(lines[str(bundle)]['future'], sum(
                sub.subscription_amount_future(bundle)
                for sub in Subscription.objects.filter(cancellation_date=None, deactivation_date=None)
            ))
        self.assertGreater(lines[str(self.bundle)]['now'], 0)
        self.assertEqual(lines[str(self.unused_bundle)]['now'], 0)

    def testPrimaryMember(self):
        self.assertGet(reverse('sub-cancel', args=[self.sub.pk]), member=self.member3, code=302)

    def testMembers(self):
        self.assertListEqual(list(self.sub.current_members.order_by('id')), [self.member, self.member3])

    def testManagePriceList(self):
        # use depot 2, because it has a fee
        self.canceled_sub.depot = self.depot2
        self.canceled_sub.save()
        # member has access
        self.assertGet(reverse('manage-subscription-price'))
        # member2 has no access
        self.assertGet(
            reverse('manage-subscription-price'), member=self.member2, code=403
        )

    @tag('shares')
    def testSubscriptionShares(self):
        SubscriptionPart.objects.create(subscription=self.sub, type=self.sub_type)
        SubscriptionPart.objects.create(subscription=self.sub, type=self.sub_type2)
        sub = Subscription.objects.annotate_required_shares().get(pk=self.sub.pk)
        self.assertEqual(sub.required_shares, 4)

    def testNextEndDateWithBillingPeriod(self):
        self.sub_type2.periods.create(
            price=1000,
            start_day=1,
            start_month=1,
            end_day=31,
            end_month=3,
            cancel_day=1,
            cancel_month=2,
        )
        sub = self.create_sub_now(self.depot, parts=[self.sub_type2])
        with self.settings(BUSINESS_YEAR_CANCELATION_MONTH=12):
            self.assertEqual(
                sub.next_end_date(datetime.date(2026, 1, 31)),
                datetime.date(2026, 3, 31),
            )
            self.assertEqual(
                sub.next_end_date(datetime.date(2026, 2, 4)),
                datetime.date(2027, 3, 31),
            )


class SubscriptionCancellationTests(JuntagricoTestCaseWithShares):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.admin.user.user_permissions.add(
            Permission.objects.get(codename='notified_on_subscription_cancellation')
        )
        cls.cancellation_data = {
            'activity_areas': [cls.area.id],
            'shares': 0,
            'membership': True,
            'account': True,
        }
        # create parts in all statuses to test compact part list
        part_date = cls.sub.activation_date
        SubscriptionPart.objects.create(subscription=cls.sub, type=cls.trial_type, activation_date=part_date)
        SubscriptionPart.objects.create(subscription=cls.sub, type=cls.sub_type3, activation_date=part_date,
                                        cancellation_date=part_date)
        SubscriptionPart.objects.create(subscription=cls.sub, type=cls.sub_type3, activation_date=part_date,
                                        cancellation_date=part_date, deactivation_date=part_date)

    def testCancel(self):
        self.assertGet(reverse('sub-cancel', args=[self.sub.pk]), 200)
        self.assertPost(reverse('sub-cancel', args=[self.sub.pk]), data={
            'cancellation': 'regular',
        }, code=302)
        self.sub.refresh_from_db()
        self.assertIsNotNone(self.sub.cancellation_date)

    def testCancelWaiting(self):
        self.assertGet(reverse('sub-cancel', args=[self.sub2.pk]), 200, member=self.member2)
        self.assertPost(reverse('sub-cancel', args=[self.sub2.pk]), data={
            'cancellation': 'asap',
        }, code=302, member=self.member2)
        self.sub2.refresh_from_db()
        self.assertIsNotNone(self.sub2.cancellation_date)

    def testUnifiedCancellation(self):
        self.assertGet(reverse('cancel'), 200)
        data = self.cancellation_data | {
            f'primary_subscription_{self.sub.pk}': 'regular',
        }
        self.assertPost(reverse('cancel'), data=data, code=302)
        self.sub.refresh_from_db()
        self.member.refresh_from_db()
        self.assertIsNotNone(self.sub.cancellation_date)
        self.assertEqual(len(mail.outbox), 1)

    def testUnifiedCancellationWithComment(self):
        self.assertGet(reverse('cancel'), 200)
        data = self.cancellation_data | {
            f'primary_subscription_{self.sub.pk}': 'asap',
            'cancellation_comment': 'my last message',
        }
        self.assertPost(reverse('cancel'), data=data, code=302)
        self.sub.refresh_from_db()
        self.member.refresh_from_db()
        self.assertIsNotNone(self.sub.cancellation_date)
        self.assertEqual(data['cancellation_comment'], self.member.cancellation_comment)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(data['cancellation_comment'], mail.outbox[0].body)

    def testLeave(self):
        # primary member can't leave
        self.assertGet(reverse('sub-leave', args=[self.sub.pk]), 302)
        # co-member can leave
        self.assertGet(reverse('sub-leave', args=[self.sub.pk]), member=self.member3)
        self.assertPost(reverse('sub-leave', args=[self.sub.pk]), data={
            'leave_date': datetime.date.today(),
        }, code=302, member=self.member3)
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.current_members.count(), 1)

    def testLeaveWithNewActiveSubscription(self):
        new_sub = self.create_sub_now(self.depot)
        self.member4.join_subscription(new_sub, True)
        self.member3.join_subscription(new_sub)
        self.sub.subscriptionmembership_set.filter(member=self.member3).first().leave()
        # leaving old sub should join active sub, where join was pending
        tomorrow = datetime.date.today() + datetime.timedelta(days=1)
        self.assertEqual(new_sub.subscriptionmembership_set.filter(member=self.member3).first().join_date, tomorrow)

    def testUnifiedLeave(self):
        self.assertGet(reverse('cancel'), 200, self.member3)
        subscription_membership = self.member3.subscriptionmembership_set.get(subscription=self.sub)
        today = datetime.date.today()
        comment = 'comment to primary'
        data = self.cancellation_data | {
            f'co_membership_{subscription_membership.pk}': False,
            f'co_membership_date_{subscription_membership.pk}': today,
            f'co_membership_comment_{subscription_membership.pk}': comment,
        }
        self.assertPost(reverse('cancel'), data=data, code=302, member=self.member3)
        self.sub.refresh_from_db()
        self.member.refresh_from_db()
        subscription_membership.refresh_from_db()
        self.assertIsNone(self.sub.cancellation_date)
        self.assertEqual(subscription_membership.leave_date, today)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(comment, mail.outbox[0].body)

    @tag('shares')
    def testUnifiedLeaveWithShares(self):
        # can't leave if subscription requires the shares
        self.sub_type.shares = 2
        self.sub_type.save()
        self.assertGet(reverse('cancel'), 200, self.member3)
        subscription_membership = self.member3.subscriptionmembership_set.get(subscription=self.sub)
        today = datetime.date.today()
        data = self.cancellation_data | {
            f'co_membership_{subscription_membership.pk}': False,
            f'co_membership_date_{subscription_membership.pk}': today,
        }
        self.assertPost(reverse('cancel'), data=data, code=200, member=self.member3)
        self.assertIsNone(subscription_membership.leave_date)
