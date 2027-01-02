import datetime
import re

from django.contrib.auth.models import Group, Permission, User
from django.urls import reverse

from . import JuntagricoTestCase
from ..entity.depot import DepotCoordinator
from ..entity.jobs import AreaCoordinator
from ..entity.member import Member, SubscriptionMembership
from ..view_decorators import using_change_date


@using_change_date
def get_change_date(request, change_date):
    return change_date


class ManageListTests(JuntagricoTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.waiting_member = cls.create_member('waiting@juntagrico.invalid')
        SubscriptionMembership.objects.create(
            member=cls.waiting_member,
            subscription=cls.sub
        )
        cls.waiting_with_date_member = cls.create_member('waiting_with_date@juntagrico.invalid')
        SubscriptionMembership.objects.create(
            member=cls.waiting_with_date_member,
            subscription=cls.sub,
            join_date=datetime.date.today() + datetime.timedelta(days=10),
        )

    def testSubscription(self):
        response = self.assertGet(reverse('manage-subscription'))
        self.assertContains(response, 'künftig')
        self.assertContains(response, 'waiting@juntagrico.invalid')
        self.assertContains(response, 'ab')
        self.assertContains(response, 'waiting_with_date@juntagrico.invalid')
        # member2 has no access
        self.assertGet(reverse('manage-subscription'), member=self.member2, code=403)

    def testDepotSubscription(self):
        url = reverse('manage-depot-subs', args=[self.depot.pk])
        # anonymous has no access
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302, msg=f'url: {url}')
        # member2 has no access
        self.assertGet(url, member=self.member2, code=404)
        # coordinator has access
        self.assertGet(url, member=self.depot_coordinator)

    def testMember(self):
        response = self.assertGet(reverse('manage-member-active'))
        # check that member list is correct
        objects = list(response.context['object_list']().order_by('id'))
        self.assertListEqual(objects, [
            self.member, self.member2, self.member3, self.member4, self.member5, self.member6, self.member7,
            self.admin, self.area_admin, self.area_admin_modifier, self.area_admin_viewer,
            self.area_admin_contact, self.area_admin_remover, self.area_admin_job_modifier,
            self.area_admin_assignment_modifier, self.depot_coordinator,
            self.waiting_member, self.waiting_with_date_member
        ])
        member = objects[0]
        self.assertEqual(member.subscription_current, self.sub)
        # check if member is prefetched correctly
        self.assertEqual(member.subscription_current.depot_name, self.depot.name)
        # member2 has no access
        self.assertGet(reverse('manage-member-active'), member=self.member2, code=403)

    def testMemberArchive(self):
        response = self.assertGet(reverse('manage-member-archive'))
        # check that member list is correct
        objects = list(response.context['object_list']().order_by('id'))
        self.assertListEqual(objects, [
            self.inactive_member
        ])
        # member2 has no access
        self.assertGet(reverse('manage-member-archive'), member=self.member2, code=403)

    def testMemberPrivileged(self):
        url = reverse('manage-member-privileged')
        staff = self.create_member('privileged_staff@juntagrico.invalid')
        User.objects.filter(pk=staff.user.pk).update(is_staff=True)
        permitted = self.create_member('privileged_permitted@juntagrico.invalid')
        permitted.user.user_permissions.add(Permission.objects.get(codename='can_send_mails'))
        group = Group.objects.create(name='Privileged test group')
        group.permissions.add(Permission.objects.get(codename='can_view_lists'))
        grouped = self.create_member('privileged_grouped@juntagrico.invalid')
        grouped.user.groups.add(group)
        area_coordinator = self.create_member('privileged_area@juntagrico.invalid')
        AreaCoordinator.objects.create(area=self.area, member=area_coordinator)
        depot_coordinator = self.create_member('privileged_depot@juntagrico.invalid')
        DepotCoordinator.objects.create(depot=self.depot, member=depot_coordinator)
        empty_grouped = self.create_member('privileged_empty_group@juntagrico.invalid')
        empty_grouped.user.groups.add(Group.objects.create(name='Group without permissions'))
        normal = self.create_member('normal@juntagrico.invalid')

        response = self.assertGet(url, member=self.admin)
        # the same accounts as the recipients of the email to "all_privileged"
        objects = list(response.context['object_list'])
        self.assertCountEqual(objects, Member.objects.active().privileged())
        for member in (self.admin, staff, permitted, grouped, empty_grouped, area_coordinator, depot_coordinator):
            self.assertIn(member, objects)
        self.assertNotIn(normal, objects)
        self.assertNotIn(self.inactive_member, objects)
        # rights are shown
        self.assertContains(response, 'Privileged test group')
        self.assertContains(response, self.area.name)
        self.assertContains(response, self.depot.name)
        self.assertContains(response, 'Group without permissions')
        # permissions given directly, with codename and name
        permission = Permission.objects.get(codename='can_send_mails')
        self.assertContains(response, f'can_send_mails ({permission.name})')
        # empty cells show "-" like the other lists: staff has no areas, depots, groups or permissions
        rows = ' '.join(response.content.decode().split()).split('<tr>')
        row = next(row for row in rows if 'privileged_staff@juntagrico.invalid' in row)
        self.assertEqual(row.count('<td> - </td>'), 4)
        # each account only once, also with several rights
        grouped.user.groups.add(Group.objects.create(name='Second group'))
        response = self.assertGet(url, member=self.admin)
        self.assertEqual(list(response.context['object_list']).count(grouped), 1)
        # several entries separated by comma
        self.assertContains(response, 'Privileged test group, Second group')
        # auth.view_user only, like the email option
        self.assertGet(url, code=403)  # default member has all member permissions, but not auth.view_user
        self.assertGet(url, member=self.member2, code=403)
        self.member2.user.user_permissions.add(
            Permission.objects.get(codename='view_user', content_type__app_label='auth'))
        self.assertGet(url, member=self.member2)
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)

    def testMemberPrivilegedMenu(self):
        url = reverse('manage-member-privileged')
        self.assertContains(self.assertGet(reverse('manage-member-active'), member=self.admin), url)
        self.assertNotContains(self.assertGet(reverse('manage-member-active')), url)

    def testAccountWithoutMembership(self):
        self.create_membership(self.member)  # should not appear
        self.create_membership(self.member2, cancellation_date='2026-03-14', deactivation_date='2026-03-14')  # should appear
        response = self.assertGet(reverse('manage-account-no-membership'))
        # check that member list is correct
        objects = list(response.context['object_list'].order_by('id'))
        self.assertNotIn(self.member, objects)
        self.assertIn(self.member2, objects)
        self.assertIn(self.member3, objects)
        # member2 has no access
        self.assertGet(reverse('manage-account-no-membership'), member=self.member2, code=403)

    def testMemberMenuOpen(self):
        # toggle state of the member menu must match whether the menu is expanded
        for url_name, is_open in (
            ('manage-member-active', True), ('manage-account-no-membership', True), ('manage-sub-recent', False)
        ):
            with self.subTest(url_name=url_name):
                content = self.assertGet(reverse(url_name)).content.decode()
                toggle = re.search(r'<a class="([^"]*)"[^>]*href="#memberman"', content)
                menu = re.search(r'<div class="([^"]*)" id="memberman"', content)
                self.assertEqual('collapsed' not in toggle[1].split(), is_open)
                self.assertEqual('show' in menu[1].split(), is_open)

    def testAreaMember(self):
        url = reverse('manage-area-member', args=[self.area.pk])
        # anonymous has no access
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302, msg=f'url: {url}')
        # member has no access
        self.assertGet(url, code=404)
        # member2 has no access
        self.assertGet(url, member=self.member2, code=404)
        # area admins have access
        self.assertGet(url, member=self.area_admin)
        self.assertGet(url, member=self.area_admin_viewer)

    def testAreaMemberRemove(self):
        # incomplete and unpriviledged requests should fail
        self.assertGet(reverse('manage-area-member-remove', args=[self.area.pk]), code=405)
        self.assertPost(reverse('manage-area-member-remove', args=[self.area.pk]), code=400)
        self.assertPost(reverse('manage-area-member-remove', args=[self.area.pk]), {
            'member_id': 1
        }, code=404)
        self.area.refresh_from_db()
        self.assertTrue(self.area.members.filter(id=1).exists())
        # area admin with removal rights can remove
        self.assertPost(reverse('manage-area-member-remove', args=[self.area.pk]), {
            'member_id': 1
        }, member=self.area_admin_remover, code=302)
        self.area.refresh_from_db()
        self.assertFalse(self.area.members.filter(id=1).exists())

    def testAccountCanceledList(self):
        self.create_member('canceled_member@email.com', cancellation_date='2026-03-14')
        self.create_member('active_member@email.com', True, cancellation_date='2026-03-14')
        self.assertGet(reverse('manage-member-canceled'))
        self.assertGet(reverse('manage-member-canceled'), member=self.member2, code=403)

    def testAssignmentList(self):
        self.assertGet(reverse('manage-assignments'))
        self.assertGet(reverse('manage-assignments'), member=self.member2, code=403)

    def testChangeDate(self):
        self.assertGet(reverse('changedate-set'), code=404)
        self.assertPost(reverse('changedate-set'), data={'date': '1999-01-01'}, code=302)
        self.assertEqual(get_change_date(self.client), datetime.date(1999, 1, 1))
        self.assertGet(reverse('changedate-unset'), code=302)
        # missing date
        self.assertPost(reverse('changedate-set'), code=200)

    def testAnonymousAccess(self):
        self.client.logout()
        for name, args in [('changedate-set', []), ('changedate-unset', []), ('manage-area-member-remove', [self.area.pk])]:
            response = self.client.post(reverse(name, args=args), {'date': '1999-01-01', 'member_id': 1})
            self.assertRedirects(response, reverse('login') + '?next=' + reverse(name, args=args),
                                 fetch_redirect_response=False)
        self.assertTrue(self.area.members.filter(id=1).exists())
