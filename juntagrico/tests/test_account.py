import datetime

from django.conf import settings
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.core import mail
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format

from juntagrico.entity.member import Member
from juntagrico.entity.share import Share
from . import JuntagricoTestCase, JuntagricoTestCaseWithShares
from ..entity.jobs import RecuringJob, Assignment
from ..forms.account import MemberSelect2Widget


class AccountTests(JuntagricoTestCase):

    @classmethod
    def setUpTestData(cls):
        cls.member = cls.create_member('member_with_shares@email.org', True)
        cls.default_member = cls.member
        cls.member_without_shares = cls.create_member('member_without_shares@email.org')
        cls.member_with_unpaid_share = cls.create_member('member_with_unpaid_share@email.org', True)
        cls.member_with_canceled_share = cls.create_member('member_with_canceled_share@email.org', True)
        cls.member_without_membership = cls.create_member('member_without_membership@email.org')
        if settings.ENABLE_SHARES:
            cls.paid_share = cls.create_paid_share(cls.member)
            cls.unpaid_share = Share.objects.create(member=cls.member_with_unpaid_share)
            cls.canceled_share = cls.create_paid_and_canceled_share(cls.member_with_canceled_share)
        cls.admin = Member.objects.get(email='admin@email.org')
        cls.admin.user.user_permissions.add(
            Permission.objects.get(codename='notified_on_member_cancellation'),
        )
        cls.set_up_depots()
        cls.set_up_sub_types()

    def testCancelWithoutUsableShares(self):
        for member in (self.member_without_shares, self.member_with_canceled_share):
            with self.subTest(member=member.pk):
                response = self.assertGet(reverse('cancel'), member=member)
                self.assertNotContains(response, 'payback-details')
                for field in ('iban', 'addr_street', 'addr_zipcode', 'addr_location'):
                    self.assertNotIn(field, response.context['form'].fields)

    def testCancelWithoutSharesKeepsAddress(self):
        member = self.member_without_shares
        address = member.addr_street, member.addr_zipcode, member.addr_location
        self.assertPost(reverse('cancel'), data={'account': False}, code=302, member=member)
        member.refresh_from_db()
        self.assertTrue(member.canceled)
        self.assertEqual((member.addr_street, member.addr_zipcode, member.addr_location), address)

    def testCancelAccountPost(self):
        data = {
            'account': False,
            'cancellation_comment': 'a personal message',
        }
        self.assertPost(reverse('cancel'), code=302, member=self.member_without_shares, data=data)
        self.assertEqual(len(mail.outbox), 1)  # admin notification
        self.assertTrue(data['cancellation_comment'] in mail.outbox[0].body, f'message not found in: {mail.outbox[0].body}')
        self.member_without_shares.refresh_from_db()
        self.assertTrue(self.member_without_shares.canceled)
        self._testDeactivateAccount(self.member_without_shares)

    def testCancelAccountTwice(self):
        member = self.member_without_shares
        # button is available while the account can still be canceled
        self.assertContains(self.assertGet(reverse('subscription-landing'), member=member), reverse('cancel'))
        self.assertPost(reverse('cancel'), code=302, member=member, data={
            'account': False,
            'cancellation_comment': 'a personal message',
        })
        self.assertEqual(len(mail.outbox), 1)
        # submitting the form again has no effect
        self.assertPost(reverse('cancel'), code=302, member=member, data={
            'account': False,
            'cancellation_comment': '',
        })
        self.assertEqual(len(mail.outbox), 1)
        member.refresh_from_db()
        self.assertEqual(member.cancellation_comment, 'a personal message')
        # button is gone and form is not offered again
        self.assertNotContains(self.assertGet(reverse('subscription-landing'), member=member), reverse('cancel'))
        self.assertGet(reverse('cancel'), code=302, member=member)

    def testCancelMembershipOfCanceledAccount(self):
        # account was canceled before, but something else can still be canceled
        self.member_without_membership.cancel()
        self.create_membership(self.member_without_membership)
        response = self.assertGet(reverse('cancel'), member=self.member_without_membership)
        self.assertNotIn('account', response.context['form'].fields)
        self.assertPost(reverse('cancel'), code=302, member=self.member_without_membership, data={
            'membership': False,
            'account': False,
        })
        self.assertTrue(self.member_without_membership.memberships.first().canceled)
        self.assertEqual(len(mail.outbox), 0)  # no further notification for the account

    def testCancelAccountFails(self):
        # can't cancel account until other entities are canceled
        response = self.assertPost(reverse('cancel'), code=200, data={
            'membership': True,
            'shares': 0,
            'account': False,
        })
        self.assertListEqual(
            ['account'],
            list(response.context['form'].errors.keys())
        )
        self.member.refresh_from_db()
        self.assertFalse(self.member.canceled)

    def _testDeactivateAccount(self, account):
        self.assertPost(
            reverse('manage-member-deactivate'),
            {'member_ids': str(account.pk)},
            member=self.admin,
            code=302
        )
        account.refresh_from_db()
        self.assertTrue(account.inactive, f'{account} {account.email}')

    def _create_canceled_primary_member(self, subscription_end):
        account = self.create_member('former_admin@email.email')
        account.cancellation_date = datetime.date.today()
        account.save()
        sub = self.create_sub_now(self.depot)
        account.join_subscription(sub, True)
        sub.cancellation_date = datetime.date.today()
        sub.deactivation_date = subscription_end
        sub.save()
        return account

    def testDeactivateAccountWithSubscriptionEndingByThen(self):
        self._testDeactivateAccount(self._create_canceled_primary_member(datetime.date.today()))

    def testDeactivateAccountWithSubscriptionEndingLaterFails(self):
        account = self._create_canceled_primary_member(datetime.date.today() + datetime.timedelta(days=1))
        with self.assertRaises(ValidationError) as context:
            self._testDeactivateAccount(account)
        self.assertEqual(context.exception.code, 'is_primary_member')


class AccountOverviewTests(JuntagricoTestCaseWithShares):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        day_after_tomorrow = datetime.date.today() + datetime.timedelta(days=2)
        cls.member.notes = 'notes on member'
        cls.member.confirmed = True
        cls.member.save()
        cls.create_membership(cls.member, notes='notes on membership')
        if settings.ENABLE_SHARES:
            # add 3 shares in sequence to fully test sequence template tag
            for _ in range(3):
                Share.objects.create(
                    member=cls.member,
                    notes='notes on ordered share'
                )
            cls.create_paid_share(cls.member, notes='notes on paid share')
        cls.sub.future_depot = cls.depot2
        cls.sub.save()
        # add job from last season to display link to all jobs of member
        cls.old_job = RecuringJob.objects.create(
            slots=2, time='2025-06-06', type=cls.job_type
        )
        Assignment.objects.create(job=cls.old_job, member=cls.member, amount=1)
        # add job after today to show progress bar with future jobs
        cls.future_job = RecuringJob.objects.create(
            slots=2, time=timezone.now() + datetime.timedelta(days=2), type=cls.job_type
        )
        Assignment.objects.create(job=cls.future_job, member=cls.member, amount=1)
        Assignment.objects.create(job=cls.future_job, member=cls.member3, amount=1)
        # create all membership states
        cls.create_membership(cls.member2, activation_date=day_after_tomorrow)
        cls.member2.cancellation_date = '2026-04-12'
        cls.member2.save()
        cls.create_membership(cls.member3, cancellation_date='2026-04-12')
        cls.create_membership(cls.member4, cancellation_date='2026-04-12', deactivation_date='2026-04-12')
        cls.create_membership(cls.member5, activation_date=None)
        cls.area.members.add(cls.area_admin)
        cls.create_membership(cls.area_admin, activation_date=day_after_tomorrow)
        cls.future_inactive_member = cls.create_member(
            email='future_inactive@example.com',
            cancellation_date=day_after_tomorrow,
            deactivation_date=day_after_tomorrow,
        )

    def testAccountOverview(self):
        self.assertGet(reverse('manage-account-single', args=[self.member.id]), code=302)
        self.assertGet(reverse('manage-account-single', args=[self.member.id]), member=self.admin)
        self.assertGet(reverse('manage-account-single', args=[self.member2.id]), member=self.admin)
        self.assertGet(reverse('manage-account-single', args=[self.member3.id]), member=self.admin)
        self.assertGet(reverse('manage-account-single', args=[self.member4.id]), member=self.admin)
        self.assertGet(reverse('manage-account-single', args=[self.member5.id]), member=self.admin)
        self.assertGet(reverse('manage-account-single', args=[self.inactive_member.id]), member=self.admin)
        self.assertGet(reverse('manage-account-single', args=[self.future_inactive_member.id]), member=self.admin)
        self.assertGet(reverse('manage-account-single', args=[self.area_admin.id]), member=self.admin)

    @override_settings(MEMBERSHIP={'enable': False})
    def testAccountOverviewWithoutMemberships(self):
        response = self.assertGet(reverse('manage-account-single', args=[self.member3.id]), member=self.admin)
        self.assertTemplateNotUsed(response, 'juntagrico/manage/membership/snippets/card.html')

    def testAccountNoteEdit(self):
        data = {'notes': 'New note'}
        self.assertPost(
            reverse('manage-account-notes-edit', args=[self.member.id]),
            data=data,
            code=302,
            member=self.member2,
        )
        self.member.refresh_from_db()
        self.assertNotEqual(self.member.notes, 'New note')
        self.assertPost(
            reverse('manage-account-notes-edit', args=[self.member.id]),
            data=data,
            code=302,
            member=self.admin,
        )
        self.member.refresh_from_db()
        self.assertEqual(self.member.notes, 'New note')


class SearchTest(JuntagricoTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        # create account with the same name to test display of search results.
        cls.another_member = cls.create_member(
            'another_one@email.org',
            first_name=cls.member2.first_name,
            last_name=cls.member2.last_name,
        )

    def testAccountSearch(self):
        response = self.assertGet(
            reverse('manage-account-search') + f'?account={self.member2.id}',
            code=302,
            member=self.admin,
        )
        self.assertRedirects(response, reverse('manage-account-single', args=[self.member2.id]))

    def testNoResults(self):
        self.assertGet(
            reverse('manage-account-search'),
            code=200,
            member=self.admin,
        )

    def testDuplicateMemberDisplay(self):
        # note: join date will not show when rendering the field with initial data.
        ids = [self.member2.id, self.another_member.id]
        widget = MemberSelect2Widget(
            queryset=Member.objects.filter(id__in=ids)
        )
        today = datetime.date.today()
        for option in widget.get_queryset():
            label = widget.label_from_instance(option)
            self.assertEqual(
                label,
                f'{option.first_name} {option.last_name} ({date_format(today, "SHORT_DATE_FORMAT")})',
            )


class AdminTest(JuntagricoTestCase):
    def testDeleteComments(self):
        member = self.member
        member.signup_comment = 'signup comment'
        member.cancellation_comment = 'cancellation comment'
        member.save()
        self.assertGet(reverse('admin:juntagrico_member_change', args=[member.id]), member=self.admin)
        data = {
            'addr_location': 'addr_location',
            'addr_street': 'addr_street',
            'addr_zipcode': '1234',
            'email': 'email1@email.org',
            'first_name': 'first_name1',
            'last_name': 'last_name1',
            'mobile_phone': 'phone',
            'phone': 'phone',
            'memberships-TOTAL_FORMS': '0',
            'memberships-INITIAL_FORMS': '0',
            'subscriptionmembership_set-TOTAL_FORMS': '0',
            'subscriptionmembership_set-INITIAL_FORMS': '0',
            'delete_signup_comment': 'on',
            'delete_cancellation_comment': 'on',
            '_save': 'save'
        }
        self.assertPost(reverse('admin:juntagrico_member_change', args=[member.id]),
                        data=data, member=self.admin, code=302)
        member.refresh_from_db()
        self.assertEqual(member.signup_comment, '')
        self.assertEqual(member.cancellation_comment, '')
