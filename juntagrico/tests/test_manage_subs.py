from django.contrib.messages import get_messages
from django.core import mail
from django.urls import reverse

from . import JuntagricoTestCase


class ManageSubPendingListTests(JuntagricoTestCase):
    def testSubscriptionPendingList(self):
        response = self.assertGet(reverse('manage-sub-pending'))
        # check that list is correct
        objects = response.context['object_list']
        self.assertEqual(set(objects.order_by('id')), {self.canceled_sub, self.sub2})
        # member2 has no access
        self.assertGet(reverse('manage-sub-pending'), member=self.member2, code=403)

    def testSubscriptionActivate(self):
        self.assertGet(reverse('parts-apply'), code=302)
        # member2 has no access
        self.assertPost(reverse('parts-apply'), member=self.member2, code=302)
        self.assertFalse(self.sub2.parts.first().active)
        # test activation
        self.assertFalse(self.area.members.filter(pk__in=self.sub2.current_members).exists())
        part = self.sub2.parts.first()
        self.assertPost(reverse('parts-apply'), {'parts[]': [part.id]}, code=302)
        # check that part is active
        part.refresh_from_db()
        self.assertTrue(part.active)
        # check that members of sub2 where added to area
        self.assertQuerySetEqual(self.area.members.filter(pk__in=self.sub2.current_members), self.sub2.current_members)

    def testSubscriptionDeactivate(self):
        self.assertGet(reverse('parts-apply'), code=302)
        self.assertTrue(self.canceled_sub.parts.first().active)
        # test deactivate
        part = self.canceled_sub.parts.first()
        self.assertPost(reverse('parts-apply'), {'parts[]': [part.id]}, code=302)
        # check that part is deactivated
        part.refresh_from_db()
        self.assertFalse(part.active)


class ManageSubRecentListTests(JuntagricoTestCase):
    def testSubscriptionRecentList(self):
        response = self.assertGet(reverse('manage-sub-recent'))
        # check that list is correct
        self.assertEqual(set(response.context['ordered_parts']), {
            *self.sub3.parts.all(), *self.sub.parts.all(), *self.sub2.parts.all(), *self.canceled_sub.parts.all(),
            *self.deactivated_sub.parts.all()
        })
        self.assertEqual(set(response.context['activated_parts']), {
            *self.sub3.parts.all(), *self.sub.parts.all(), *self.canceled_sub.parts.all(),
            *self.deactivated_sub.parts.all()
        })
        self.assertEqual(set(response.context['canceled_parts']), {
            *self.sub3.parts.all(), *self.canceled_sub.parts.all(), *self.deactivated_sub.parts.all()
        })
        self.assertEqual(set(response.context['deactivated_parts']), {
            *self.sub3.parts.all()
        })
        self.assertEqual(set(response.context['joined_memberships']), {
            *self.sub3.subscriptionmembership_set.all(), *self.sub.subscriptionmembership_set.all(),
            *self.canceled_sub.subscriptionmembership_set.all(), *self.deactivated_sub.subscriptionmembership_set.all()
        })
        self.assertEqual(set(response.context['left_memberships']), {
            *self.sub3.subscriptionmembership_set.all()
        })
        # member2 has no access
        self.assertGet(reverse('manage-sub-recent'), member=self.member2, code=403)


class ManageSubValidationErrorTests(JuntagricoTestCase):
    """Changes that are not possible are shown as error message instead of a server error"""

    def setUp(self):
        super().setUp()
        # member3 is still in the active self.sub: sub2 can not be activated
        self.member3.join_subscription(self.sub2)
        self.blocked_part = self.sub2.parts.first()

    def assertErrorShown(self, response):
        errors = [str(message) for message in get_messages(response.wsgi_request)]
        self.assertTrue(any(
            f'ist noch in Abo {self.sub.id}' in error and 'Austrittsdatum muss vor dem Aktivierungsdatum' in error
            for error in errors
        ), errors)
        return errors

    def testApplyShowsErrorAndRollsBack(self):
        response = self.assertPost(reverse('parts-apply'), {'parts[]': [self.blocked_part.id]}, code=302)
        self.assertErrorShown(response)
        self.blocked_part.refresh_from_db()
        self.sub2.refresh_from_db()
        self.assertIsNone(self.blocked_part.activation_date)
        self.assertIsNone(self.sub2.activation_date)
        self.assertEqual(len(mail.outbox), 0)

    def testActivatePartShowsError(self):
        # the part can not be activated before its subscription
        response = self.assertGet(reverse('part-activate', args=[self.blocked_part.id]), code=302)
        self.assertTrue(list(get_messages(response.wsgi_request)))
        self.blocked_part.refresh_from_db()
        self.assertIsNone(self.blocked_part.activation_date)

    def testActivateTrialShowsErrorAndRollsBack(self):
        response = self.assertGet(reverse('manage-trial-activate', args=[self.blocked_part.id]), code=302)
        self.assertErrorShown(response)
        self.blocked_part.refresh_from_db()
        self.sub2.refresh_from_db()
        self.assertIsNone(self.blocked_part.activation_date)
        self.assertIsNone(self.sub2.activation_date)
