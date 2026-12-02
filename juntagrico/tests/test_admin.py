from django.contrib.auth.models import Permission
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from juntagrico import defaults
from juntagrico.entity.jobs import Assignment, RecuringJob
from . import JuntagricoTestCaseWithShares
from ..defaults import richtextfield_config
from ..entity.membership import Membership


class AdminTests(JuntagricoTestCaseWithShares):
    def testAdminLogin(self):
        response = self.client.get(reverse('admin:login'))
        self.assertEqual(response.status_code, 200)

    def testOneTimeJobAdmin(self):
        self.assertGet(reverse('admin:juntagrico_onetimejob_change', args=(self.one_time_job1.pk,)), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_onetimejob_change', args=(self.one_time_job1.pk,)),
                       member=self.area_admin)
        self.assertGet(reverse('admin:juntagrico_onetimejob_change', args=(self.one_time_job1.pk,)),
                       member=self.area_admin_job_modifier)
        url = reverse('admin:juntagrico_onetimejob_changelist')
        self.assertGet(url, member=self.admin)
        self.assertGet(url, member=self.admin, data={'q': 'test'})
        selected_items = [self.one_time_job1.pk]
        # copy action
        response = self.assertPost(url, data={'action': 'copy_job', '_selected_action': selected_items},
                                   member=self.admin, code=302)
        self.assertGet(response.url, member=self.admin)

    def testJobAdmin(self):
        self.assertGet(reverse('admin:juntagrico_recuringjob_change', args=(self.job1.pk,)), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_recuringjob_change', args=(self.job1.pk,)), member=self.area_admin)
        self.assertGet(reverse('admin:juntagrico_recuringjob_change', args=(self.job1.pk,)), member=self.area_admin_job_modifier)
        self.assertGet(reverse('admin:juntagrico_recuringjob_add'), member=self.admin)
        url = reverse('admin:juntagrico_recuringjob_changelist')
        self.assertGet(url, member=self.admin)
        self.assertGet(url, member=self.admin, data={'q': 'test'})
        selected_items = [self.job1.pk]
        self.assertPost(url, data={'action': 'duplicate_job', '_selected_action': selected_items}, member=self.admin,
                        code=302)
        # copy action
        response = self.assertPost(url, data={'action': 'copy_job', '_selected_action': selected_items},
                                   member=self.admin, code=302)
        self.assertGet(response.url, member=self.admin)
        # mass copy action
        response = self.assertPost(url, data={'action': 'mass_copy_job', '_selected_action': selected_items},
                                   member=self.admin, code=302)
        self.assertGet(response.url, member=self.admin)
        selected_items = [self.job1.pk, self.job2.pk]
        self.assertPost(url, data={'action': 'mass_copy_job', '_selected_action': selected_items}, member=self.admin,
                        code=302)
        # delete job without assignment
        self.assertGet(reverse('admin:juntagrico_recuringjob_delete', args=(self.job1.pk,)), member=self.admin)
        # delete job with assignment (will show a page, that assignments must be deleted first)
        self.assertGet(reverse('admin:juntagrico_recuringjob_delete', args=(self.job2.pk,)), member=self.admin)

    def testJobTypeAutocomplete(self):
        url = reverse('admin:autocomplete') + '?app_label=juntagrico&model_name=recuringjob&field_name=type'
        self.assertGet(url, member=self.admin)
        self.assertGet(url, member=self.area_admin)
        self.assertGet(url, member=self.area_admin_job_modifier)
        url += '&term=a'
        self.assertGet(url, member=self.admin)
        self.assertGet(url, member=self.area_admin)
        self.assertGet(url, member=self.area_admin_job_modifier)

    def testPastJobAdmin(self):
        add_url = reverse('admin:juntagrico_recuringjob_add')
        self.assertGet(add_url, member=self.area_admin)
        self.assertGet(add_url, member=self.area_admin_job_modifier)
        # post shows error if no time is passed
        self.assertPost(add_url,
                        data={
                            'type': self.job1.type.pk, 'slots': 1, 'multiplier': 1,
                            'assignment_set-TOTAL_FORMS': 0, 'assignment_set-INITIAL_FORMS': 0,
                            'juntagrico-contact-content_type-object_id-TOTAL_FORMS': 0,
                            'juntagrico-contact-content_type-object_id-INITIAL_FORMS': 0
                        },
                        member=self.area_admin_job_modifier)
        # post shows error if past time is passed
        past = timezone.now() - timezone.timedelta(days=2)
        self.assertPost(add_url,
                        data={
                            'type': self.job1.type.pk, 'slots': 1, 'multiplier': 1,
                            'time_0': past.date(), 'time_1': past.time(),
                            'assignment_set-TOTAL_FORMS': 0, 'assignment_set-INITIAL_FORMS': 0,
                            'juntagrico-contact-content_type-object_id-TOTAL_FORMS': 0,
                            'juntagrico-contact-content_type-object_id-INITIAL_FORMS': 0
                        },
                        member=self.area_admin_job_modifier)
        # post works for future time
        future = timezone.now() + timezone.timedelta(days=2)
        self.assertPost(add_url,
                        data={
                            'type': self.job1.type.pk, 'slots': 1, 'multiplier': 1,
                            'time_0': future.date(), 'time_1': future.time(),
                            'assignment_set-TOTAL_FORMS': 0, 'assignment_set-INITIAL_FORMS': 0,
                            'juntagrico-contact-content_type-object_id-TOTAL_FORMS': 0,
                            'juntagrico-contact-content_type-object_id-INITIAL_FORMS': 0
                        },
                        member=self.area_admin_job_modifier, code=302)
        self.assertGet(reverse('admin:juntagrico_recuringjob_change', args=(self.past_job.pk,)), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_recuringjob_change', args=(self.past_job.pk,)), member=self.area_admin)
        self.assertGet(reverse('admin:juntagrico_recuringjob_change', args=(self.past_job.pk,)), member=self.area_admin_job_modifier)
        self.assertGet(reverse('admin:juntagrico_onetimejob_change', args=(self.past_one_time_job.pk,)), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_onetimejob_change', args=(self.past_one_time_job.pk,)), member=self.area_admin)
        self.assertGet(reverse('admin:juntagrico_onetimejob_change', args=(self.past_one_time_job.pk,)), member=self.area_admin_job_modifier)
        self.assertPost(reverse('admin:juntagrico_recuringjob_changelist'), data={
            'action': 'duplicate_job', '_selected_action': [self.past_job.pk]
        }, member=self.area_admin_job_modifier, code=302)
        self.assertGreater(RecuringJob.objects.last().time, timezone.now())

    def testAdminReturn(self):
        change_url = reverse('admin:juntagrico_recuringjob_change', args=(self.job1.pk,)) + '?next=/config/'
        self.assertGet(change_url, member=self.area_admin_job_modifier)
        response = self.assertPost(
            change_url,
            data={
                'type': self.job1.type.pk,
                'slots': 1,
                'multiplier': 1,
                'time_0': self.job1.time.date(),
                'time_1': self.job1.time.time(),
                'assignment_set-TOTAL_FORMS': 0,
                'assignment_set-INITIAL_FORMS': 0,
                'juntagrico-contact-content_type-object_id-TOTAL_FORMS': 0,
                'juntagrico-contact-content_type-object_id-INITIAL_FORMS': 0,
            },
            member=self.area_admin_job_modifier,
            code=302,
        )
        self.assertRedirects(response, reverse('config'), fetch_redirect_response=False)

    @override_settings(VOCABULARY=defaults.german(assignment=('Böhnli', 'Böhnli', 'n')))
    def testJobAdminDeleteAssignment(self):
        # the change message names the deleted assignment while translations are deactivated
        assignment = self.create_assignment(self.job1, self.member)
        change_url = reverse('admin:juntagrico_recuringjob_change', args=(self.job1.pk,))
        self.assertPost(
            change_url,
            data={
                'type': self.job1.type.pk,
                'slots': 1,
                'multiplier': 1,
                'time_0': self.job1.time.date(),
                'time_1': self.job1.time.time(),
                'assignment_set-TOTAL_FORMS': 1,
                'assignment_set-INITIAL_FORMS': 1,
                'assignment_set-0-id': assignment.pk,
                'assignment_set-0-job': self.job1.pk,
                'assignment_set-0-member': self.member.pk,
                'assignment_set-0-amount': 1,
                'assignment_set-0-DELETE': 'on',
                'juntagrico-contact-content_type-object_id-TOTAL_FORMS': 0,
                'juntagrico-contact-content_type-object_id-INITIAL_FORMS': 0,
            },
            member=self.admin,
            code=302,
        )
        self.assertFalse(Assignment.objects.filter(pk=assignment.pk).exists())

    def testAdminDeleteReturn(self):
        delete_url = reverse('admin:juntagrico_recuringjob_delete', args=(self.job1.pk,)) + '?next=/config/'
        response = self.assertPost(
            delete_url,
            data={'post': 'yes'},
            member=self.area_admin_job_modifier,
            code=302,
        )
        self.assertRedirects(response, reverse('config'), fetch_redirect_response=False)

    def testDeliveryAdmin(self):
        self.assertGet(reverse('admin:juntagrico_delivery_add'), member=self.admin)
        url = reverse('admin:juntagrico_delivery_changelist')
        self.assertGet(url, member=self.admin)
        self.assertGet(url, member=self.admin, data={'q': 'test'})
        selected_items = [self.delivery1.pk]
        response = self.assertPost(url, data={'action': 'copy_delivery', '_selected_action': selected_items},
                                   member=self.admin, code=302)
        self.assertGet(url + response.url, member=self.admin)
        selected_items = [self.delivery1.pk, self.delivery2.pk]
        self.assertPost(url, data={'action': 'copy_delivery', '_selected_action': selected_items}, member=self.admin,
                        code=302)

    def testJobTypeAdmin(self):
        self.assertGet(reverse('admin:juntagrico_jobtype_change', args=(self.job1.type.pk,)), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_jobtype_change', args=(self.job1.type.pk,)), member=self.area_admin)
        self.assertGet(reverse('admin:juntagrico_jobtype_change', args=(self.job1.type.pk,)), member=self.area_admin_job_modifier)

    def testAreaAdmin(self):
        self.assertGet(reverse('admin:juntagrico_activityarea_change', args=(self.area.pk,)), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_activityarea_change', args=(self.area.pk,)), member=self.area_admin)
        self.assertGet(reverse('admin:juntagrico_activityarea_change', args=(self.area.pk,)), member=self.area_admin_modifier)

    def testAreaAdminReadonlyFieldsForViewOnlyUser(self):
        self.area_admin.user.user_permissions.add(
            Permission.objects.get(codename='view_activityarea')
        )
        response = self.assertGet(
            reverse('admin:juntagrico_activityarea_change', args=(self.area.pk,)), member=self.area_admin
        )
        readonly_fields = response.context['adminform'].readonly_fields

        self.assertIn('name', readonly_fields)
        self.assertNotIn('description', readonly_fields)
        self.assertFalse(getattr(self.area, 'getting_readonly_fields', False))

    def testDepotAdmin(self):
        self.assertGet(reverse('admin:juntagrico_depot_changelist'), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_depot_change', args=(self.depot.pk,)), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_depot_changelist'), member=self.depot_coordinator)
        self.assertGet(reverse('admin:juntagrico_depot_change', args=(self.depot.pk,)), member=self.depot_coordinator)
        self.assertGet(reverse('admin:juntagrico_depot_changelist'), member=self.admin, data={'q': 'test'})

    def testDepotAdminReadonlyFieldsForViewOnlyUser(self):
        self.depot_coordinator.user.user_permissions.add(
            Permission.objects.get(codename='view_depot')
        )
        response = self.assertGet(
            reverse('admin:juntagrico_depot_change', args=(self.depot.pk,)), member=self.depot_coordinator
        )
        readonly_fields = response.context['adminform'].readonly_fields

        self.assertIn('name', readonly_fields)
        self.assertNotIn('description', readonly_fields)
        self.assertNotIn('access_information', readonly_fields)
        self.assertFalse(getattr(self.depot, 'getting_readonly_fields', False))

    def testAssignmentAdmin(self):
        self.assertGet(reverse('admin:juntagrico_assignment_change', args=(self.assignment.pk,)), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_assignment_change', args=(self.assignment.pk,)),
                       member=self.area_admin)
        self.assertGet(reverse('admin:juntagrico_assignment_change', args=(self.assignment.pk,)),
                       member=self.area_admin_assignment_modifier)

    def testMemberAdmin(self):
        self.assertGet(reverse('admin:juntagrico_member_change', args=(self.member.pk,)), member=self.admin)
        url = reverse('admin:juntagrico_member_changelist')
        self.assertGet(url, member=self.admin)
        self.assertGet(url, member=self.admin, data={'q': 'test'})
        selected_items = [self.member.pk]
        self.assertPost(url, data={'action': 'impersonate_job', '_selected_action': selected_items}, member=self.admin,
                        code=302)
        selected_items = [self.member.pk, self.member2.pk]
        self.assertPost(url, data={'action': 'impersonate_job', '_selected_action': selected_items}, member=self.admin,
                        code=302)

    def testSubtypeAdmin(self):
        self.assertGet(reverse('admin:juntagrico_subscriptiontype_changelist'), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_subscriptiontype_change', args=(self.sub_type.pk,)), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_subscriptiontype_changelist'), member=self.admin, data={'q': 'test'})

    @override_settings(MEMBERSHIP={'enable': False})
    def testSubtypeWithoutMemebrshipsAdmin(self):
        self.testSubtypeAdmin()

    def testSubBundleAdmin(self):
        self.assertGet(reverse('admin:juntagrico_subscriptionbundle_changelist'), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_subscriptionbundle_change', args=(self.bundle.pk,)), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_subscriptionbundle_changelist'), member=self.admin, data={'q': 'test'})

    def testSubCategoryAdmin(self):
        self.assertGet(reverse('admin:juntagrico_subscriptioncategory_changelist'), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_subscriptioncategory_change', args=(self.sub_category.pk,)), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_subscriptioncategory_changelist'), member=self.admin, data={'q': 'test'})

    def testSubProductAdmin(self):
        self.assertGet(reverse('admin:juntagrico_subscriptionproduct_changelist'), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_subscriptionproduct_change', args=(self.sub_product.pk,)), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_subscriptionproduct_changelist'), member=self.admin, data={'q': 'test'})

    def testMembershipAdmin(self):
        membership = Membership.objects.create(account=self.admin)
        self.assertGet(reverse('admin:juntagrico_membership_changelist'), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_membership_change', args=(membership.pk,)), member=self.admin)
        self.assertGet(reverse('admin:juntagrico_membership_changelist'), member=self.admin, data={'q': 'test'})

    @override_settings(DJRICHTEXTFIELD_CONFIG=richtextfield_config('en', True))
    def testRichTextField(self):
        location = self.depot.location
        self.assertPost(
            reverse('admin:juntagrico_location_change', args=(location.pk,)),
            data={
                'name': location.name,
                'description': '<p onclick="notallowed()">allowed</p><script type="text/javascript">alert("not allowed")</script>',
            },
            member=self.admin,
            code=302,
        )
        location.refresh_from_db()
        self.assertEqual('<p>allowed</p>', location.description)
