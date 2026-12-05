from django.conf import settings
from django.contrib import auth
from django.core import mail
from django.test import override_settings, tag
from django.urls import reverse

from juntagrico.entity.depot import Depot
from juntagrico.entity.subtypes import SubscriptionType
from juntagrico.models import Member, Share, Subscription
from . import JuntagricoTestCase
from ..config import Config


class CreateSubscriptionTestCase(JuntagricoTestCase):
    @staticmethod
    def newMemberData(email='test@user.com'):
        return {
            'last_name': 'Last Name',
            'first_name': 'First Name',
            'addr_street': 'Street',
            'addr_zipcode': '8000',
            'addr_location': 'Zurich',
            'phone': '044',
            'mobile_phone': '',
            'email': email,
            'birthday': '03.03.2026',
            'agb': 'on'
        }

    def prepareSession(self, subscription_count=1, **kwargs):
        session = self.client.session
        session['signup'] = {
            'main_member': self.newMemberData('fake@example.com'),
            'subscriptions': {self.sub_type2.id: subscription_count},
            'depot': Depot.objects.values_list('id', flat=True)[0],
            'start_date': '2026-03-01',
            'shares': {'of_member': 1},
            **kwargs,
        }
        if (
            extras := SubscriptionType.objects.is_extra()
            .visible()
            .values_list('id', flat=True)
        ):
            session['signup']['extras'] = {extras[0]: 0}
        session.save()

    def assertGet(self, url, code=200, member=None, **kwargs):
        """ Stay logged out
        """
        response = self.client.get(url, **kwargs)
        self.assertEqual(response.status_code, code)
        return response

    def assertPost(self, url, data=None, code=302, member=None):
        """ Stay logged out
        """
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, code)
        return response

    def assertGetAndPost(self, url, code=302, post_code=302, query=''):
        self.assertGet(reverse(url) + query, code)
        self.assertPost(reverse(url) + query, code=post_code)

    def assertGetAndRedirects(self, get, redirect='subscription-landing'):
        response = self.client.get(reverse(get))
        self.assertRedirects(response, reverse(redirect), fetch_redirect_response=False)


class CreateSubscriptionTests(CreateSubscriptionTestCase):
    share_order_count = 1

    def addSubToSummary(self, with_co_member=False):
        sub_types_id = SubscriptionType.objects.normal().visible().values_list('id', flat=True)
        response = self.client.post(
            reverse('cs-subscription'),
            {
                f'amount[{type_id}]': 1 if i == 0 else 0
                for i, type_id in enumerate(sub_types_id)
            }
        )
        if self.with_extra_subs:
            self.assertRedirects(response, reverse('cs-extras'))
            self.assertGet(reverse('cs-extras'))
            sub_types_id = SubscriptionType.objects.is_extra().visible().values_list('id', flat=True)
            response = self.client.post(
                reverse('cs-extras'),
                {
                    f'amount[{type_id}]': 1 if i == 0 else 0
                    for i, type_id in enumerate(sub_types_id)
                }
            )
        self.assertRedirects(response, reverse('cs-depot'))
        self.assertGet(reverse('cs-depot'))
        depot_id = Depot.objects.values_list('id', flat=True)[0]
        response = self.client.post(
            reverse('cs-depot'),
            {
                'depot': depot_id,
            }
        )
        self.assertRedirects(response, reverse('cs-start'))
        self.assertGet(reverse('cs-start'))
        response = self.client.post(
            reverse('cs-start'),
            {
                'start_date': '01.01.2020',
                'initial-start_date': '2020-01-01'
            }
        )
        self.assertRedirects(response, reverse('cs-co-members'))
        self.assertGet(reverse('cs-co-members'))

        if with_co_member:
            co_member_data = self.newMemberData('test2@user.com')
            response = self.client.post(reverse('cs-co-members'), co_member_data)
            self.assertRedirects(response, reverse('cs-co-members'))
            self.assertGet(reverse('cs-co-members'))

        response = self.assertGet(reverse('cs-co-members'), 302, data={'next': '1'})

        if Config.membership('enable'):
            self.assertRedirects(response, reverse('cs-membership'))
            self.assertGet(reverse('cs-membership'))
            response = self.client.post(
                reverse('cs-membership'), {'membership': True}
            )

        if Config.enable_shares():
            self.assertRedirects(response, reverse('cs-shares'))
            self.assertGet(reverse('cs-shares'))
            response = self.client.post(
                reverse('cs-shares'),
                {
                    'of_member': self.share_order_count,
                    'of_co_member[0]': 0,
                }
            )
        self.assertRedirects(response, reverse('cs-summary'))
        # confirm summary
        self.client.get(reverse('cs-summary'))

    def commonAddSub(self, member_email, with_co_member, comment='', comment_in=0):
        initial_share_count = Share.objects.filter(member__email=member_email).count()
        self.addSubToSummary(with_co_member)
        response = self.client.post(reverse('cs-summary'), {'comment': comment})
        self.assertRedirects(response, reverse('welcome-with-sub'))
        self.assertEqual(Member.objects.filter(email=member_email).count(), 1)
        if settings.ENABLE_SHARES:
            self.assertEqual(
                Share.objects.filter(member__email=member_email).count(),
                initial_share_count + self.share_order_count,
            )
        subscription = Subscription.objects.filter(primary_member__email=member_email).first()
        self.assertNotEqual(subscription, None)
        # look for comment in admin notification
        self.assertIn(comment, mail.outbox[comment_in].body)
        self.assertEqual(subscription.primary_member.signup_comment, comment)

    def signup(self, with_comment):
        new_member_data = self.newMemberData()
        if with_comment:
            new_member_data['comment'] = 'Short comment'
        response = self.client.post(reverse('signup'), new_member_data)
        self.assertRedirects(response, reverse('cs-subscription'))
        return new_member_data

    def commonSignupTest(self, with_co_member, with_comment=False):
        new_member_data = self.signup(with_comment)
        self.commonAddSub(new_member_data['email'], with_co_member, 'new test comment' if with_comment else '')
        mail_count = 3  # welcome email & 2 admin notifications for new member and new subscription
        if with_co_member:
            mail_count += 1  # Invite to co-member
        if settings.ENABLE_SHARES:
            mail_count += 1 + self.share_order_count  # share email & admin notification(s)
            # no shares are ordered for invitees, thus no more emails
        self.assertEqual(len(mail.outbox), mail_count)

        # signup with different case email address should return form error
        new_member_data['email'] = 'Test@user.com'
        response = self.client.post(reverse('signup'), new_member_data)
        self.assertEqual(response.status_code, 200)

    @override_settings(BUSINESS_REGULATIONS='')
    def testSignupWithoutDocuments(self):
        new_member_data = self.newMemberData()
        self.assertGet(reverse('signup'))
        response = self.client.post(reverse('signup'), new_member_data)
        self.assertRedirects(response, reverse('cs-subscription'))

    def testSignupLogout(self):
        self.client.force_login(self.member.user)
        user = auth.get_user(self.client)
        assert user.is_authenticated
        self.client.get(reverse('signup'))
        self.assertEqual(str(auth.get_user(self.client)), 'AnonymousUser')

    def testRedirect(self):
        self.assertGetAndPost('cs-subscription')
        self.assertGetAndPost('cs-extras')
        self.assertGetAndPost('cs-depot')
        self.assertGetAndPost('cs-start')
        self.assertGetAndPost('cs-co-members')
        self.assertGetAndPost('cs-shares')
        self.assertGetAndPost('cs-summary')

    def testWelcome(self):
        self.assertGet(reverse('welcome'))

    def testAddSubWithExistingSub(self):
        """ subscription creation form should be inaccessible, for members with a subscription
        """
        self.client.force_login(self.member.user)
        self.assertGetAndRedirects('cs-subscription')
        self.assertGetAndRedirects('cs-depot')
        self.assertGetAndRedirects('cs-start')
        self.assertGetAndRedirects('cs-co-members')
        self.assertGetAndRedirects('cs-shares')
        self.assertGetAndRedirects('cs-summary')

    def testAddSub(self):
        """ test order of new sub by existing member without sub
        """
        self.client.force_login(self.member4.user)
        self.commonAddSub(
            self.member4.email,
            True,
            'test comment',
            (1 + self.share_order_count) if settings.ENABLE_SHARES else 0,
        )
        # share mails (if enabled) for member & 1 admin notifications & 1 Invite
        self.assertEqual(len(mail.outbox), (3 + self.share_order_count) if settings.ENABLE_SHARES else 2)

    def testAddSubWithoutComember(self):
        """ test order of new sub by existing member without sub
        """
        self.client.force_login(self.member4.user)
        self.commonAddSub(
            self.member4.email,
            False,
            'test comment',
            (1 + self.share_order_count) if settings.ENABLE_SHARES else 0,
        )
        # share mails (if enabled) for member & admin + 1 admin notification on new subscription
        self.assertEqual(len(mail.outbox), (2 + self.share_order_count) if settings.ENABLE_SHARES else 1)

    def testSignupWithComment(self):
        self.commonSignupTest(False, True)

    def testSignupWithoutComment(self):
        self.commonSignupTest(False)

    def testSignupWithCommentAndComember(self):
        self.commonSignupTest(True, True)

    def testSignupWithComember(self):
        self.commonSignupTest(True)

    def testSummaryModificationAndCancel(self):
        self.signup(False)
        self.addSubToSummary(False)
        response = self.assertGet(reverse('signup') + '?mod')
        self.assertDictEqual(response.context_data['form'].data, {
            'last_name': 'Last Name',
            'first_name': 'First Name',
            'addr_street': 'Street',
            'addr_zipcode': '8000',
            'addr_location': 'Zurich',
            'phone': '044',
            'mobile_phone': '',
            'email': 'test@user.com',
            'birthday': '03.03.2026',
            'agb': 'on'
        })
        self.assertPost(reverse('signup') + '?mod', self.newMemberData())

        self.assertGet(reverse('cs-subscription') + '?mod')
        self.assertGet(reverse('cs-depot') + '?mod')
        self.assertGet(reverse('cs-start') + '?mod')

        self.assertGet(reverse('cs-co-members') + '?mod')
        co_member_data = self.newMemberData('test2@user.com')
        response = self.assertPost(reverse('cs-co-members'), co_member_data)
        self.assertRedirects(response, reverse('cs-summary'))

        self.assertGet(reverse('cs-shares') + '?mod')
        self.assertGet(reverse('cs-cancel'), 302)

    def testSummaryCancel(self):
        with (self.settings(ORGANISATION_WEBSITE={'url': 'https://example.com'})):
            self.signup(False)
            response = self.assertGet(reverse('cs-cancel'), 302)
            self.assertRedirects(response, 'https://example.com', fetch_redirect_response=False)

    def testExistingCoMember(self):
        self.prepareSession()
        co_member_data = self.newMemberData(self.area_admin.email)
        response = self.client.post(reverse('cs-co-members'), co_member_data)
        self.assertRedirects(response, reverse('cs-co-members'))
        self.assertGet(reverse('cs-co-members'))
        self.assertGet(reverse('cs-co-members'), 302, data={'next': '1'})
        response = self.client.get(reverse('cs-co-members'))

        if Config.membership('enable'):
            self.assertRedirects(response, reverse('cs-membership'))
            self.assertGet(reverse('cs-membership'))
            response = self.client.post(
                reverse('cs-membership'), {'membership': True}
            )

        if Config.enable_shares():
            self.assertRedirects(response, reverse('cs-shares'))
            self.assertGet(reverse('cs-shares'))
            response = self.client.post(
                reverse('cs-shares'),
                {
                    'of_member': self.share_order_count,
                    'of_co_member[0]': 1,
                }
            )
        self.assertRedirects(response, reverse('cs-summary'))
        self.client.post(reverse('cs-summary'), {'comment': ''})

    def testExternalSignup(self):
        def externalSignupDetails(email='test@user.com', shares=10, comment='User comment', extra_only=False):
            if extra_only:
                sub_id = SubscriptionType.objects.is_extra().visible().values_list('id', flat=True)[0]
            else:
                sub_id = SubscriptionType.objects.normal().visible().values_list('id', flat=True)[0]
            return {
                'first_name': 'First Name',
                'family_name': 'Last Name',
                'street': 'Street',
                'house_number': '1a',
                'postal_code': '8000',
                'city': 'Zurich',
                'phone': '044',
                'email': email,
                'subscription_%s' % sub_id: 1,
                'depot_id': Depot.objects.values_list('id', flat=True)[0],
                'start_date': '1900-01-01',
                'membership': 'True',
                'shares': shares,
                'comment': comment,
                'by_laws_accepted': 'True',
                }
        print(externalSignupDetails())
        with self.settings(ENABLE_EXTERNAL_SIGNUP=False):
            self.assertGet(reverse('signup-external'), code=404)
            self.assertPost(reverse('signup-external'), externalSignupDetails(), code=404)
        with self.settings(ENABLE_EXTERNAL_SIGNUP=True):
            self.assertGet(reverse('signup-external'), code=200)
            response = self.assertPost(reverse('signup-external'), externalSignupDetails())
            self.assertRedirects(response, reverse('cs-summary'))
            if settings.ENABLE_SHARES:
                response = self.assertPost(reverse('signup-external'), externalSignupDetails(shares=0))
                self.assertRedirects(response, reverse('cs-shares'))
            if self.with_extra_subs:
                response = self.assertPost(reverse('signup-external'), externalSignupDetails(extra_only=True))
                self.assertRedirects(response, reverse('cs-subscription'))


class CreateMembershipTests(CreateSubscriptionTestCase):
    url = reverse('cs-membership')

    @override_settings(MEMBERSHIP={'required_on_signup': True})
    def testMembershipRequiredAlways(self):
        self.prepareSession(subscription_count=0, co_members_done=True)
        self.assertGet(self.url)
        self.assertPost(self.url, {'membership': False}, 200)
        self.assertPost(self.url, {'membership': True})

    def testMembershipRequiredIfNoSub(self):
        self.prepareSession(subscription_count=0, co_members_done=True)
        self.assertGet(self.url)
        self.assertPost(self.url, {'membership': False}, 200)
        self.assertPost(self.url, {'membership': True})

    @override_settings(MEMBERSHIP={'required_on_signup': False})
    def testMembershipRequiredBySubscription(self):
        self.prepareSession(co_members_done=True)
        self.assertGet(self.url)
        self.assertPost(self.url, {'membership': False}, 200)
        self.assertPost(self.url, {'membership': True})

    @override_settings(MEMBERSHIP={'required_on_signup': False})
    def testMembershipOptional(self):
        self.prepareSession(subscription_count=0, co_members_done=True)
        self.assertGet(self.url)
        self.assertPost(self.url, {'membership': False})
        # check editing membership
        self.assertGet(reverse('cs-membership') + '?mod')


class CreateSubscriptionWithoutExtrasTests(CreateSubscriptionTests, CreateMembershipTests):
    with_extra_subs = False


@override_settings(MEMBERSHIP={'enable': False})
class CreateSubscriptionWithoutMembershipsTests(CreateSubscriptionTests):
    pass


@override_settings(MEMBERSHIP={'cumulative_shares': True})
class CreateSubscriptionWithCumulativeSharesTests(CreateSubscriptionTests, CreateMembershipTests):
    share_order_count = 2


class SignupStepSettingsTests(CreateSubscriptionTestCase):
    """Test the SHARES.skip_if_optional and MEMBERSHIP.skip_if_optional settings"""

    @tag('shares')
    @override_settings(SHARES={'skip_if_optional': False}, REQUIRED_SHARES=0, MEMBERSHIP={'required_shares': 0})
    def testShareStepAlwaysShown(self):
        """Share step should be shown even with 0 required shares when skip_if_optional is False"""
        self.prepareSession(subscription_count=0, membership=True, shares=None)
        response = self.client.get(reverse('cs-membership'))
        self.assertRedirects(response, reverse('cs-shares'))
        response = self.client.post(reverse('cs-shares'), {'of_member': 0})
        self.assertRedirects(response, reverse('cs-summary'))

    @tag('shares')
    @override_settings(SHARES={'skip_if_optional': True}, REQUIRED_SHARES=0, MEMBERSHIP={'required_shares': 0})
    def testShareStepSkippedWhenZeroRequired(self):
        """Share step should be skipped when 0 required shares and skip_if_optional is True"""
        self.prepareSession(subscription_count=0, membership=True, shares=None)
        response = self.client.get(reverse('cs-co-members') + '?next=1')
        self.assertRedirects(response, reverse('cs-summary'))

    @override_settings(MEMBERSHIP={'skip_if_optional': True, 'required_on_signup': False}, SHARES={'skip_if_optional': True})
    def testMembershipSkippedWhenOptional(self):
        """Membership step should be skipped when optional and skip_if_optional is True"""
        self.prepareSession(subscription_count=0, co_members_done=True)
        response = self.client.get(reverse('cs-co-members') + '?next=1')
        self.assertRedirects(response, reverse('cs-summary'))

    @override_settings(MEMBERSHIP={'skip_if_optional': False, 'required_on_signup': False})
    def testMembershipNotSkippedWhenSettingFalse(self):
        """Membership step should NOT be skipped when skip_if_optional is False (default)"""
        self.prepareSession(subscription_count=0, co_members_done=True)
        response = self.client.get(reverse('cs-co-members') + '?next=1')
        self.assertRedirects(response, reverse('cs-membership'))

    @override_settings(MEMBERSHIP={'skip_if_optional': True, 'required_on_signup': True})
    def testMembershipNotSkippedWhenRequired(self):
        """Membership step should NOT be skipped when required even if skip_if_optional is True"""
        self.prepareSession(subscription_count=0, co_members_done=True, shares=None)
        response = self.client.get(reverse('cs-co-members') + '?next=1')
        self.assertRedirects(response, reverse('cs-membership'))

    @tag('shares')
    @override_settings(REQUIRED_SHARES=0)
    def testSummaryShowsSharesSkipped(self):
        """Summary page should show when share step was not completed"""
        self.prepareSession(subscription_count=0, co_members_done=True, membership=False, shares=None)
        response = self.client.get(reverse('cs-summary'))
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context['shares'])
        self.assertContains(response, 'Nicht erforderlich')

    @tag('shares')
    @override_settings(SHARES={'skip_if_optional': True}, REQUIRED_SHARES=0, MEMBERSHIP={'required_shares': 0})
    def testSummaryWithCoMemberWhenSharesSkipped(self):
        """Summary page should show co-members when the share step was skipped"""
        co_member = self.newMemberData('co-member@example.com')
        self.prepareSession(subscription_count=0, co_members=[co_member], co_members_done=True, membership=True)
        session = self.client.session
        del session['signup']['shares']  # skipped share step never sets the key
        session.save()
        response = self.client.get(reverse('cs-co-members') + '?next=1')
        self.assertRedirects(response, reverse('cs-summary'))
        response = self.client.get(reverse('cs-summary'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['co_members'][0]['new_shares'], 0)

    @tag('shares')
    def testSummaryShowsSharesNotSkipped(self):
        """Summary page should show shares when share step was completed"""
        self.prepareSession(co_members_done=True, membership=True, shares={'of_member': 2})
        response = self.client.get(reverse('cs-summary'))
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.context.get('shares'))
        self.assertNotContains(response, 'Nicht erforderlich')

    @override_settings(MEMBERSHIP={'skip_if_optional': True, 'required_on_signup': False})
    def testSummaryShowsMembershipSkipped(self):
        """Summary page should show when membership was skipped"""
        self.prepareSession(subscription_count=0, co_members_done=True)
        # membership is not set, so membership_ok() returns False
        response = self.client.get(reverse('cs-summary'))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['requires_membership'])
        self.assertNotContains(response, 'Nicht erforderlich')
