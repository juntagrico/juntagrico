import datetime

from django.test import override_settings
from django.urls import reverse

from . import JuntagricoTestCase, JuntagricoTestCaseWithShares
from ..entity.subs import Subscription


class SubAdminTests(JuntagricoTestCaseWithShares):
    def testSubAdmin(self):
        self.assertGet(reverse('admin:juntagrico_subscription_change', args=(self.sub.pk,)), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_subscription_change', args=(self.sub2.pk,)), member=self.admin)
        self.sub.deactivate()
        self.assertGet(reverse('admin:juntagrico_subscription_change', args=(self.sub.pk,)), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_subscription_changelist'), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_subscription_add'), member=self.admin)

    def testAddingStartedSubWithWaitingMember(self):
        # Test adding a started subscription with waiting member and unstarted part. Assert that it works
        data = {
            'depot': str(self.depot.id),
            'start_date': '01.01.2021',
            'initial-start_date': '01.01.2021',
            'notes': '',
            'subscriptionmembership_set-TOTAL_FORMS': '1',
            'subscriptionmembership_set-INITIAL_FORMS': '0',
            'subscriptionmembership_set-0-id': '',
            'subscriptionmembership_set-0-subscription': '',
            'subscriptionmembership_set-0-member': str(self.member4.id),
            'subscriptionmembership_set-0-join_date': '',
            'subscriptionmembership_set-0-leave_date': '',
            'parts-TOTAL_FORMS': '1',
            'parts-INITIAL_FORMS': '0',
            'parts-0-id': '',
            'parts-0-subscription': '',
            'parts-0-activation_date': '',
            'parts-0-cancellation_date': '',
            'parts-0-deactivation_date': '',
            'parts-0-type': str(self.sub_type.id),
            'extra_subscription_set-TOTAL_FORMS': '0',
            'surcharges-TOTAL_FORMS': '0',
            'surcharges-INITIAL_FORMS': '0',
            'absences-TOTAL_FORMS': '0',
            'absences-INITIAL_FORMS': '0',
        }
        self.assertPost(reverse('admin:juntagrico_subscription_add'), data=data, member=self.admin, code=302)

    def testSubAdminWithLeftMember(self):
        # Try saving an active subscription, with a member that left it and joined another subscription
        # https://github.com/juntagrico/juntagrico/issues/544
        data = {
            'depot': str(self.depot.id),
            'start_date': '01.01.2017',
            'initial-start_date': '01.01.2017',
            'activation_date': '01.01.2017',
            'notes': '',
            'subscriptionmembership_set-TOTAL_FORMS': '2',
            'subscriptionmembership_set-INITIAL_FORMS': '0',
            'subscriptionmembership_set-0-id': '',
            'subscriptionmembership_set-0-subscription': '',
            'subscriptionmembership_set-0-member': str(self.member.id),
            'subscriptionmembership_set-0-join_date': '01.01.2017',
            'subscriptionmembership_set-0-leave_date': '01.06.2017',
            'subscriptionmembership_set-1-id': '',
            'subscriptionmembership_set-1-subscription': '',
            'subscriptionmembership_set-1-member': str(self.member4.id),
            'subscriptionmembership_set-1-join_date': '01.01.2017',
            'subscriptionmembership_set-1-leave_date': '',
            'parts-TOTAL_FORMS': '1',
            'parts-INITIAL_FORMS': '0',
            'parts-0-id': '',
            'parts-0-subscription': '',
            'parts-0-activation_date': '01.01.2017',
            'parts-0-cancellation_date': '',
            'parts-0-deactivation_date': '',
            'parts-0-type': str(self.sub_type.id),
            'extra_subscription_set-TOTAL_FORMS': '0',
            'extra_subscription_set-INITIAL_FORMS': '0',
            'surcharges-TOTAL_FORMS': '0',
            'surcharges-INITIAL_FORMS': '0',
            'absences-TOTAL_FORMS': '0',
            'absences-INITIAL_FORMS': '0',
        }
        self.assertPost(reverse('admin:juntagrico_subscription_add'), data=data, member=self.admin, code=302)
        # editing that subscription must be possible too
        sub = self.member4.subscription_current
        sub_id = sub.id
        subscription_memberships = sub.subscriptionmembership_set.all().order_by('id')
        data.update({
            'subscriptionmembership_set-INITIAL_FORMS': '2',
            'subscriptionmembership_set-0-id': str(subscription_memberships[0].id),
            'subscriptionmembership_set-0-subscription': str(sub_id),
            'subscriptionmembership_set-1-id': str(subscription_memberships[1].id),
            'subscriptionmembership_set-1-subscription': str(sub_id),
            'extra_subscription_set-INITIAL_FORMS': '1',
            'parts-0-id': str(sub.parts.first().id),
            'parts-0-subscription': str(sub_id),
        })
        self.assertPost(reverse('admin:juntagrico_subscription_change', args=[sub_id]),
                        data=data, member=self.admin, code=302)

    def testAddingCanceledSubscription(self):
        data = {
            'depot': str(self.depot.id),
            'start_date': '01.01.2017',
            'initial-start_date': '01.01.2017',
            'activation_date': '01.01.2017',
            'cancellation_date': '01.01.2018',
            'notes': '',
            'subscriptionmembership_set-TOTAL_FORMS': '1',
            'subscriptionmembership_set-INITIAL_FORMS': '0',
            'subscriptionmembership_set-0-id': '',
            'subscriptionmembership_set-0-subscription': '',
            'subscriptionmembership_set-0-member': str(self.member4.id),
            'subscriptionmembership_set-0-join_date': '',
            'subscriptionmembership_set-0-leave_date': '',
            'parts-TOTAL_FORMS': '1',
            'parts-INITIAL_FORMS': '0',
            'parts-0-id': '',
            'parts-0-subscription': '',
            'parts-0-activation_date': '',
            'parts-0-cancellation_date': '',
            'parts-0-deactivation_date': '',
            'parts-0-type': str(self.sub_type.id),
            'extra_subscription_set-TOTAL_FORMS': '0',
            'extra_subscription_set-INITIAL_FORMS': '0',
            'surcharges-TOTAL_FORMS': '0',
            'surcharges-INITIAL_FORMS': '0',
            'absences-TOTAL_FORMS': '0',
            'absences-INITIAL_FORMS': '0',
        }
        # succeeds
        self.assertPost(reverse('admin:juntagrico_subscription_add'), data=data, member=self.admin, code=302)

    def testAddingDeactivatedSubscription(self):
        data = {
            'depot': str(self.depot.id),
            'start_date': '01.01.2017',
            'initial-start_date': '01.01.2017',
            'activation_date': '01.01.2017',
            'cancellation_date': '01.01.2018',
            'deactivation_date': '01.01.2018',
            'notes': '',
            'subscriptionmembership_set-TOTAL_FORMS': '1',
            'subscriptionmembership_set-INITIAL_FORMS': '0',
            'subscriptionmembership_set-0-id': '',
            'subscriptionmembership_set-0-subscription': '',
            'subscriptionmembership_set-0-member': str(self.member4.id),
            'subscriptionmembership_set-0-join_date': '',
            'subscriptionmembership_set-0-leave_date': '',
            'parts-TOTAL_FORMS': '1',
            'parts-INITIAL_FORMS': '0',
            'parts-0-id': '',
            'parts-0-subscription': '',
            'parts-0-activation_date': '01.01.2017',
            'parts-0-cancellation_date': '01.01.2018',
            'parts-0-deactivation_date': '01.01.2018',
            'parts-0-type': str(self.sub_type.id),
            'extra_subscription_set-TOTAL_FORMS': '0',
            'extra_subscription_set-INITIAL_FORMS': '0',
            'surcharges-TOTAL_FORMS': '0',
            'surcharges-INITIAL_FORMS': '0',
            'absences-TOTAL_FORMS': '0',
            'absences-INITIAL_FORMS': '0',
        }
        # fails, because join date is not set
        response = self.assertPost(reverse('admin:juntagrico_subscription_add'), data=data, member=self.admin)
        self.assertListEqual(
            ['missing_join_date'],
            [e.data[0].code for e in response.context_data["errors"].data],
        )
        # succeeds and keeps the subscription deactivated
        data['subscriptionmembership_set-0-join_date'] = '01.01.2017'
        self.assertPost(reverse('admin:juntagrico_subscription_add'), data=data, member=self.admin, code=302)
        self.assertTrue(Subscription.objects.last().inactive)

    def testErrors(self):
        # Test adding a started subscription without parts and a member that joined before subscription start. Assert that it fails
        data = {
            'depot': str(self.depot.id),
            'start_date': '01.01.2021',
            'initial-start_date': '01.01.2021',
            'notes': '',
            'subscriptionmembership_set-TOTAL_FORMS': '1',
            'subscriptionmembership_set-INITIAL_FORMS': '0',
            'subscriptionmembership_set-MIN_NUM_FORMS': '0',
            'subscriptionmembership_set-MAX_NUM_FORMS': '1000',
            'subscriptionmembership_set-0-id': '',
            'subscriptionmembership_set-0-subscription': '',
            'subscriptionmembership_set-0-member': str(self.member4.id),
            'subscriptionmembership_set-0-join_date': '17.08.2020',
            'subscriptionmembership_set-0-leave_date': '',
            'parts-TOTAL_FORMS': '0',
            'extra_subscription_set-TOTAL_FORMS': '0',
            'surcharges-TOTAL_FORMS': '0',
            'surcharges-INITIAL_FORMS': '0',
            'absences-TOTAL_FORMS': '0',
            'absences-INITIAL_FORMS': '0',
        }
        response = self.assertPost(reverse('admin:juntagrico_subscription_add'), data=data, member=self.admin)
        self.assertListEqual(
            [None, 'missing_part'],  # first code 'part_activation_date_mismatch' reaches here as none somehow
            [e.code for e in response.context_data['errors'].as_data()]
        )

    def testAddingWithoutMembership(self):
        # Assert that it fails
        data = {
            'depot': str(self.depot.id),
            'start_date': '01.01.2017',
            'initial-start_date': '01.01.2017',
            'activation_date': '01.01.2017',
            'notes': '',
            'subscriptionmembership_set-TOTAL_FORMS': '1',
            'subscriptionmembership_set-INITIAL_FORMS': '0',
            'parts-TOTAL_FORMS': '1',
            'parts-INITIAL_FORMS': '0',
            'parts-0-id': '',
            'parts-0-subscription': '',
            'parts-0-activation_date': '01.01.2017',
            'parts-0-cancellation_date': '',
            'parts-0-deactivation_date': '',
            'parts-0-type': str(self.sub_type3.id),
            'extra_subscription_set-TOTAL_FORMS': '1',
            'extra_subscription_set-INITIAL_FORMS': '0',
            'surcharges-TOTAL_FORMS': '0',
            'surcharges-INITIAL_FORMS': '0',
            'absences-TOTAL_FORMS': '0',
            'absences-INITIAL_FORMS': '0',
        }
        response = self.assertPost(reverse('admin:juntagrico_subscription_add'),
                                   data=data, member=self.admin)
        self.assertListEqual(
            ['require_subscription_membership'],
            [e.code for e in response.context_data['errors'].as_data()]
        )

    def testDeactivation(self, deactivation_date=None):
        # setup
        deactivation_date = deactivation_date or '01.01.2018'
        sub = self.create_sub(self.depot, [self.sub_type], datetime.date(2017, 1, 1))
        self.member4.join_subscription(sub, True)
        sub_membership = sub.subscriptionmembership_set.first()
        sub_membership.join_date = datetime.date(2017, 1, 1)
        sub_membership.save()
        data = {
            'depot': str(self.depot.id),
            'start_date': '01.01.2017',
            'initial-start_date': '01.01.2017',
            'activation_date': '01.01.2017',
            'cancellation_date': '01.01.2018',
            'deactivation_date': deactivation_date,
            'notes': '',
            'subscriptionmembership_set-TOTAL_FORMS': '1',
            'subscriptionmembership_set-INITIAL_FORMS': '1',
            'subscriptionmembership_set-0-id': str(
                sub.subscriptionmembership_set.first().id
            ),
            'subscriptionmembership_set-0-subscription': '',
            'subscriptionmembership_set-0-member': str(self.member4.id),
            'subscriptionmembership_set-0-join_date': '01.01.2017',
            'parts-TOTAL_FORMS': '1',
            'parts-INITIAL_FORMS': '1',
            'parts-0-id': str(sub.parts.first().id),
            'parts-0-subscription': '',
            'parts-0-activation_date': '01.01.2017',
            'parts-0-cancellation_date': '01.01.2018',
            'parts-0-deactivation_date': '',
            'parts-0-type': str(sub.parts.first().type.id),
            'extra_subscription_set-TOTAL_FORMS': '0',
            'extra_subscription_set-INITIAL_FORMS': '0',
            'surcharges-TOTAL_FORMS': '0',
            'surcharges-INITIAL_FORMS': '0',
            'absences-TOTAL_FORMS': '0',
            'absences-INITIAL_FORMS': '0',
        }
        # test deactivation of sub, by setting only deactivation date of sub.
        self.assertPost(reverse('admin:juntagrico_subscription_change', args=[sub.id]),
                        data=data, member=self.admin, code=302)

    def testFutureDeactivation(self):
        future_date = datetime.date.today() + datetime.timedelta(days=2)
        self.testDeactivation(future_date.strftime('%d.%m.%Y'))

    def testSubReactivationFails(self):
        sub = self.deactivated_sub
        data = {
            'depot': str(self.depot.id),
            'start_date': '01.01.2017',
            'initial-start_date': '01.01.2017',
            'activation_date': '01.01.2017',
            'cancellation_date': '01.01.2018',
            'deactivation_date': '',
            'notes': '',
            'subscriptionmembership_set-TOTAL_FORMS': '1',
            'subscriptionmembership_set-INITIAL_FORMS': '1',
            'subscriptionmembership_set-0-id': str(
                sub.subscriptionmembership_set.first().id
            ),
            'subscriptionmembership_set-0-subscription': '',
            'subscriptionmembership_set-0-member': str(self.member7.id),
            'subscriptionmembership_set-0-join_date': '01.01.2017',
            'subscriptionmembership_set-0-leave_date': str(sub.deactivation_date),
            'parts-TOTAL_FORMS': '1',
            'parts-INITIAL_FORMS': '1',
            'parts-0-id': str(sub.parts.first().id),
            'parts-0-subscription': '',
            'parts-0-activation_date': '01.01.2017',
            'parts-0-cancellation_date': '01.01.2018',
            'parts-0-deactivation_date': str(sub.deactivation_date),
            'parts-0-type': str(sub.parts.first().type.id),
            'extra_subscription_set-TOTAL_FORMS': '0',
            'extra_subscription_set-INITIAL_FORMS': '0',
            'surcharges-TOTAL_FORMS': '0',
            'surcharges-INITIAL_FORMS': '0',
            'absences-TOTAL_FORMS': '0',
            'absences-INITIAL_FORMS': '0',
        }
        # direct reactivation fails with error message explaining how to reactivate the sub
        response = self.assertPost(reverse('admin:juntagrico_subscription_change', args=[sub.id]),
                                   data=data, member=self.admin)
        self.assertListEqual(
            ['reactivation'],
            [e.data[0].code for e in response.context_data["errors"].data],
        )

    def testControlledSubReactivation(self):
        sub = self.deactivated_sub
        data = {
            'depot': str(self.depot.id),
            'start_date': '01.01.2017',
            'initial-start_date': '01.01.2017',
            'activation_date': '01.01.2017',
            'cancellation_date': '01.01.2018',
            'deactivation_date': str(sub.deactivation_date),
            'notes': '',
            'subscriptionmembership_set-TOTAL_FORMS': '1',
            'subscriptionmembership_set-INITIAL_FORMS': '1',
            'subscriptionmembership_set-0-id': str(
                sub.subscriptionmembership_set.first().id
            ),
            'subscriptionmembership_set-0-subscription': '',
            'subscriptionmembership_set-0-member': str(self.member7.id),
            'subscriptionmembership_set-0-join_date': '01.01.2017',
            'subscriptionmembership_set-0-leave_date': str(sub.deactivation_date),
            'parts-TOTAL_FORMS': '1',
            'parts-INITIAL_FORMS': '1',
            'parts-0-id': str(sub.parts.first().id),
            'parts-0-subscription': '',
            'parts-0-activation_date': '01.01.2017',
            'parts-0-cancellation_date': '01.01.2018',
            'parts-0-deactivation_date': '',  # undeactivate a part
            'parts-0-type': str(sub.parts.first().type.id),
            'extra_subscription_set-TOTAL_FORMS': '0',
            'extra_subscription_set-INITIAL_FORMS': '0',
            'surcharges-TOTAL_FORMS': '0',
            'surcharges-INITIAL_FORMS': '0',
            'absences-TOTAL_FORMS': '0',
            'absences-INITIAL_FORMS': '0',
        }
        # direct reactivation fails with error message explaining how to reactivate the sub
        self.assertPost(reverse('admin:juntagrico_subscription_change', args=[sub.id]),
                        data=data, member=self.admin, code=302)
        sub.refresh_from_db()
        self.assertTrue(sub.active)
        # confirm sub is consistent
        sub.save()

    def testReplacingCanceledPartWithNewPart(self):
        # deactivating an existing part and adding a new part in one save should work
        today = datetime.date.today()
        activation_date = today - datetime.timedelta(days=30)
        cancellation_date = today - datetime.timedelta(days=1)
        sub = self.create_sub(self.depot, self.sub_type, activation_date)
        self.member4.join_subscription(sub, True)
        part = sub.parts.first()
        data = {
            'primary_member': str(self.member4.id),
            'depot': str(self.depot.id),
            'future_depot': '',
            'start_date': activation_date.strftime('%d.%m.%Y'),
            'initial-start_date': activation_date.isoformat(),
            'activation_date': activation_date.strftime('%d.%m.%Y'),
            'cancellation_date': '',
            'end_date': '',
            'deactivation_date': '',
            'identifier': '',
            'notes': '',
            'subscriptionmembership_set-TOTAL_FORMS': '1',
            'subscriptionmembership_set-INITIAL_FORMS': '1',
            'subscriptionmembership_set-0-id': str(sub.subscriptionmembership_set.first().id),
            'subscriptionmembership_set-0-subscription': str(sub.id),
            'subscriptionmembership_set-0-member': str(self.member4.id),
            'subscriptionmembership_set-0-join_date': activation_date.strftime('%d.%m.%Y'),
            'subscriptionmembership_set-0-leave_date': '',
            'parts-TOTAL_FORMS': '2',
            'parts-INITIAL_FORMS': '1',
            'parts-0-id': str(part.id),
            'parts-0-subscription': str(sub.id),
            'parts-0-activation_date': activation_date.strftime('%d.%m.%Y'),
            'parts-0-cancellation_date': cancellation_date.strftime('%d.%m.%Y'),
            'parts-0-deactivation_date': cancellation_date.strftime('%d.%m.%Y'),
            'parts-0-type': str(self.sub_type.id),
            'parts-1-id': '',
            'parts-1-subscription': str(sub.id),
            'parts-1-activation_date': today.strftime('%d.%m.%Y'),
            'parts-1-cancellation_date': '',
            'parts-1-deactivation_date': '',
            'parts-1-type': str(self.sub_type3.id),
            'extra_subscription_set-TOTAL_FORMS': '0',
            'extra_subscription_set-INITIAL_FORMS': '0',
            'surcharges-TOTAL_FORMS': '0',
            'surcharges-INITIAL_FORMS': '0',
            'absences-TOTAL_FORMS': '0',
            'absences-INITIAL_FORMS': '0',
        }
        self.assertPost(reverse('admin:juntagrico_subscription_change', args=[sub.id]),
                        data=data, member=self.admin, code=302)

        sub.refresh_from_db()
        self.assertEqual(sub.deactivation_date, None)
        part.refresh_from_db()
        self.assertEqual(part.deactivation_date, cancellation_date)

    def testControlledSubReactivationByNewPart(self):
        sub = self.deactivated_sub
        data = {
            'depot': str(self.depot.id),
            'start_date': '01.01.2017',
            'initial-start_date': '01.01.2017',
            'activation_date': '01.01.2017',
            'cancellation_date': '01.01.2018',
            'deactivation_date': str(sub.deactivation_date),
            'notes': '',
            'subscriptionmembership_set-TOTAL_FORMS': '1',
            'subscriptionmembership_set-INITIAL_FORMS': '1',
            'subscriptionmembership_set-0-id': str(
                sub.subscriptionmembership_set.first().id
            ),
            'subscriptionmembership_set-0-subscription': '',
            'subscriptionmembership_set-0-member': str(self.member7.id),
            'subscriptionmembership_set-0-join_date': '01.01.2017',
            'subscriptionmembership_set-0-leave_date': str(sub.deactivation_date),
            'parts-TOTAL_FORMS': '2',
            'parts-INITIAL_FORMS': '1',
            'parts-0-id': str(sub.parts.first().id),
            'parts-0-subscription': '',
            'parts-0-activation_date': '01.01.2017',
            'parts-0-cancellation_date': '01.01.2018',
            'parts-0-deactivation_date': str(sub.deactivation_date),
            'parts-0-type': str(sub.parts.first().type.id),
            # new active part
            'parts-1-id': '',
            'parts-1-subscription': '',
            'parts-1-activation_date': '04.04.2026',
            'parts-1-cancellation_date': '',
            'parts-1-deactivation_date': '',
            'parts-1-type': str(self.sub_type3.id),
            'extra_subscription_set-TOTAL_FORMS': '0',
            'extra_subscription_set-INITIAL_FORMS': '0',
            'surcharges-TOTAL_FORMS': '0',
            'surcharges-INITIAL_FORMS': '0',
            'absences-TOTAL_FORMS': '0',
            'absences-INITIAL_FORMS': '0',
        }
        # direct reactivation fails with error message explaining how to reactivate the sub
        self.assertPost(reverse('admin:juntagrico_subscription_change', args=[sub.id]),
                        data=data, member=self.admin, code=302)
        sub.refresh_from_db()
        self.assertTrue(sub.active)
        # confirm sub is consistent
        sub.save()


@override_settings(ENABLE_SHARES=False)
class SubAdminValidationErrorTests(JuntagricoTestCase):
    """Checks that run while saving are validated before, the admin shows them as form errors"""

    @staticmethod
    def change_form_data(response):
        """POST data of the change form with its current values"""
        data = {}
        forms = [response.context['adminform'].form]
        for inline in response.context['inline_admin_formsets']:
            management_form = inline.formset.management_form
            for name, field in management_form.fields.items():
                data[management_form.add_prefix(name)] = management_form.initial.get(name, field.initial)
            forms += inline.formset.forms
        for form in forms:
            for name, field in form.fields.items():
                value = form.initial.get(name, field.initial)
                data[form.add_prefix(name)] = '' if value is None else getattr(value, 'pk', value)
        return data

    def testActivationShowsError(self):
        # member3 is still in the active self.sub: sub2 can not be activated
        self.member3.join_subscription(self.sub2)
        url = reverse('admin:juntagrico_subscription_change', args=[self.sub2.pk])
        data = self.change_form_data(self.assertGet(url, member=self.admin))
        data['activation_date'] = datetime.date.today().isoformat()
        response = self.assertPost(url, data, member=self.admin)
        # shown as form error, with the entered values
        form = response.context['adminform'].form
        error = str(form.non_field_errors())
        self.assertIn(f'Abo {self.sub.id}', error)
        self.assertIn('Austrittsdatum muss vor dem Aktivierungsdatum', error)
        self.assertEqual(form['activation_date'].value(), data['activation_date'])
        self.sub2.refresh_from_db()
        self.assertIsNone(self.sub2.activation_date)

    def testActivationAfterMemberLeavesContinuingSubscription(self):
        self.member3.join_subscription(self.sub2)
        activation_date = datetime.date.today() + datetime.timedelta(days=30)
        old_membership = self.sub.subscriptionmembership_set.get(member=self.member3)
        old_membership.leave_date = activation_date - datetime.timedelta(days=1)
        old_membership.save()

        url = reverse('admin:juntagrico_subscription_change', args=[self.sub2.pk])
        data = self.change_form_data(self.assertGet(url, member=self.admin))
        data['activation_date'] = activation_date.isoformat()
        self.assertPost(url, data, member=self.admin, code=302)

        self.sub2.refresh_from_db()
        self.assertEqual(self.sub2.activation_date, activation_date)
        new_membership = self.sub2.subscriptionmembership_set.get(member=self.member3)
        self.assertEqual(new_membership.join_date, activation_date)
        self.sub.refresh_from_db()
        self.assertIsNone(self.sub.deactivation_date)
