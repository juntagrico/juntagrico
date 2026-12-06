.. _reference-permissions:

Permissions
===========

.. note::
    Permissions are named in the language of your instance and use your terminology.

juntagrico relies heavily on the Django permission mechanism to customize the system for different users.
In this chapter we will explain which permissions can be used for customization and how they work.

Grant Permissions
-----------------

Create a group
^^^^^^^^^^^^^^

1. Login with a super admin user.
2. Open the data management ("Datenverwaltung") -> Groups -> Add to create a new group or edit an existing one.
3. Set a name for the group, e.g. "share management".
4. Select and add the permissions (using the arrow to the right in the middle) that you want to give to this group and save the group.

What Permissions do I need to set?
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

There are 4 basic permissions for each entity which are self explanatory:

* View
* Add
* Change
* Delete

.. hint::
    If a user should be able to change an entity, they also need access to at least view the related entities.
    See :ref:`Dependent Permissions <reference-dependent-permissions>` below.

Juntagrico provides some additional permissions, that are described in the sections below.

Add users to the group
^^^^^^^^^^^^^^^^^^^^^^

1. Login with a super admin user.
2. Open the data management ("Datenverwaltung") -> User ("Benutzer") and edit the user of the member you want to give the permissions to.
3. If the user needs access to the data management, tick staff status ("Mitarbeiter-Status").
4. Add the relevant groups for this user and save the user.

You may also give permissions do users directly but this is not recommended as it is then harder to transfer the same permissions to another user.

Testing the user access
^^^^^^^^^^^^^^^^^^^^^^^

To be sure, that the user can do what you intended them to do, it is best to create a test user and give them the same permissions.
Try out all actions with the test user, to confirm that they work.

.. note::
    You can also test the permissions of a user by impersonating them. However, by default the data admin is excluded from impersonation.
    If you want to check the users permissions in the data admin as well, set the ``IMPERSONATE_URI_EXCLUSIONS`` setting to an empty list.
    `Read more <https://code.netlandish.com/~petersanchez/django-impersonate/#settings>`_.


.. _reference-dependent-permissions:

Staff status and superuser status
---------------------------------

In addition to the permissions a user can be granted staff status ("Mitarbeiter-Status") and superuser status ("Administrator-Status").
These have the following effects:

- staff status: Grants access to the django admin page ("Datenverwaltung"), the configuration page and the version page.
- superuser status: Grants the user all permissions, except the notification permissions, which need to be granted specifically.

.. hint::
    Make sure to restrict who can impersonate other users. By default all staff members can impersonate, which may allow them to escalate their permissions. See :ref:`Impersonation <intro-deployment-optional-impersonation>`.


Dependent permissions
---------------------
Some entities have related objects that can only be seen or modified, if the respective permissions for the
related entity is also granted. Those related entities are listed below.

E.g. The location of a job type can only be changed, if at least view permissions for locations are also granted.

Subscription
^^^^^^^^^^^^

- Depots
- Subscription membership
- Subscription parts

Recurring Jobs
^^^^^^^^^^^^^^

- Job Types
- Assignments
- Contacts
- ``juntagrico.can_edit_past_jobs`` is required to edit jobs that are in the past.

One-time Jobs
^^^^^^^^^^^^^

- Activity areas
- Locations
- Assignments
- Contacts
- Job extras
- ``juntagrico.can_edit_past_jobs`` is required to edit jobs that are in the past.

Job Types
^^^^^^^^^

- Activity areas
- Locations
- Contacts
- Job extras

Deliveries
^^^^^^^^^^

- Subscription bundles
- Delivery items

Depot
^^^^^

- Locations
- Depot subscription type conditions
- Contacts
- Depot coordinators

Subscription Types
^^^^^^^^^^^^^^^^^^

- Subscription bundles
- Depot subscription type conditions

Subscription Bundles
^^^^^^^^^^^^^^^^^^^^

- Subscription categories
- Subscription types
- Product sizes

Subscription Products
^^^^^^^^^^^^^^^^^^^^^

- Product sizes

Billing Periods
^^^^^^^^^^^^^^^

- Subscription types

Members
^^^^^^^

- Subscription memberships

Shares
^^^^^^

- Members

Activity Areas
^^^^^^^^^^^^^^

- Area coordinators
- Contacts


Area and Depot Coordinators
---------------------------
Depot Coordinators
^^^^^^^^^^^^^^^^^^

.. warning::
    Changed in 2.0: Permission `juntagrico.is_depot_admin` was removed.

Depot coordinator permissions are configured for each depot and coordinator individually.
These permissions can be set when editing a depot in the data management ("Datenverwaltung") -> Depots ("Depots").
There you can add a coordinator and distribute the following permissions.

- Can modify depot: Coordinator can change the descriptions of this depot
- Can see members: Coordinator can see the list of members with active subscriptions in this depot
- Can contact members: Coordinator can see names, email addresses and phone numbers of members with active subscriptions in this depot

Area Coordinators
^^^^^^^^^^^^^^^^^

.. warning::
    Changed in 2.0: Permission `juntagrico.is_area_admin` was removed.

Area coordinator permissions are configured for each area and coordinator individually.
These permissions can be set when editing an area in the data management ("Datenverwaltung") -> Activity Area ("Tätigkeitsbereiche").
There you can add a coordinator and distribute the following permissions.

- Can modify area: Coordinator can change the description and the contact(s) of this area
- Can see members: Coordinator can see the list of members that participate in this activity area
- Can contact members: Coordinator can see names, email addresses and phone numbers of area participants and can contact participants of jobs in their area
- Can remove members: Coordinator can remove participants from this area
- Can manage jobs: Coordinator can create and modify all jobs of this area
- Can manage assignments: Coordinator can change and remove assignments of jobs in this area

All area coordinators can view and delete the messages left on jobs in their area.
The permission `juntagrico.manage_job_messages` grants access to view and delete messages on all jobs.


.. _reference-permission-notifications:

Notifications
-------------
Some entities send a notification email when they are created or canceled.
Should a member be notified on a certain event it has to have the corresponding
permission for that entity type and event.

.. note::
    These permissions need to be given explicitly, i.e., administrators are not notified implicitly.


.. _reference-permissions-notified_on_share_creation:

juntagrico.notified_on_share_creation
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person gets :ref:`notified <reference-notifications-share-created>` when a share is created.

Search Hints:
    * German: Erstellung informiert

.. _reference-permissions-notified_on_share_cancellation:

juntagrico.notified_on_share_cancellation
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person gets :ref:`notified <reference-notifications-share-canceled>` when a share is canceled.

Search Hints:
    * German: Kündigung informiert

.. _reference-permissions-notified_on_member_creation:

juntagrico.notified_on_member_creation
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person gets :ref:`notified <reference-notifications-member-created>` when a member is created.

Search Hints:
    * German: Erstellung informiert

.. _reference-permissions-notified_on_member_cancellation:

juntagrico.notified_on_member_cancellation
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person gets :ref:`notified <reference-notifications-member-canceled>` when any member closes their account.

Search Hints:
    * German: Kündigung informiert


.. _reference-permissions-notified_on_membership_creation:

juntagrico.notified_on_membership_creation
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person gets :ref:`notified <reference-notifications-membership-created>` when a new membership is requested.

Search Hints:
    * German: Erstellung informiert

.. _reference-permissions-notified_on_membership_cancellation:

juntagrico.notified_on_membership_cancellation
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person gets :ref:`notified <reference-notifications-membership-canceled>` when any member cancels their membership.

Search Hints:
    * German: Kündigung informiert

.. _reference-permissions-notified_on_subscription_creation:

juntagrico.notified_on_subscription_creation
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person gets :ref:`notified <reference-notifications-subscription-created>` when a subscription is created.

Search Hints:
    * German: Erstellung informiert

.. _reference-permissions-notified_on_subscription_cancellation:

juntagrico.notified_on_subscription_cancellation
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person gets :ref:`notified <reference-notifications-subscription-canceled>` when a subscription is canceled.

Search Hints:
    * German: Kündigung informiert

.. _reference-permissions-notified_on_subscriptionpart_creation:

juntagrico.notified_on_subscriptionpart_creation
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person gets :ref:`notified <reference-notifications-subscription-part-created>` when a subscription part is created.

Search Hints:
    * German: Erstellung informiert

.. _reference-permissions-notified_on_subscriptionpart_cancellation:

juntagrico.notified_on_subscriptionpart_cancellation
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person gets :ref:`notified <reference-notifications-subscription-part-canceled>` when a subscription part is canceled.

Search Hints:
    * German: Kündigung informiert

.. _reference-permissions-notified_on_depot_change:

juntagrico.notified_on_depot_change
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person gets :ref:`notified <reference-notifications-depot-change-request>` when a member wants to change their depot.

Search Hints:
    * German: Änderung informiert

.. _reference-permissions-depot_list_notification:

juntagrico.depot_list_notification
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Member gets :ref:`notified <reference-notifications-depot-list-generated>` when the depot list is generated.

Search Hints:
    * German: Listen-Erstellung informiert


Administrator Menu
------------------
Which entries can be seen on the administration menu depend on a set of permissions.

juntagrico.change_subscription
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person sees the subscription entry in the administration menu.

Search Hints:
    * German: Abo

juntagrico.change_subscriptionpart
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person sees the extra subscription entry in the administration menu.

Search Hints:
    * German: Bestandteil

juntagrico.change_member
^^^^^^^^^^^^^^^^^^^^^^^^
Person sees the member entry in the administration menu.

Search Hints:
    * German: Mitglied

juntagrico.change_assignment
^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person sees the assignment entry in the administration menu.

Search Hints:
    * German: Arbeitseinsatz

juntagrico.change_share
^^^^^^^^^^^^^^^^^^^^^^^
Person sees the share entry in the administration menu.

Search Hints:
    * German: Anteilsschein

juntagrico.can_filter_members
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person sees the member filter entry in the administration menu without the permission to change members.

Search Hints:
    * German: filtern

juntagrico.can_filter_subscriptions
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person sees the subscription filter entry in the administration menu without the permission to change subscriptions.
Also grants access to the future view, which compares the current and future number of subscriptions.

Search Hints:
    * German: filtern

auth.view_user
^^^^^^^^^^^^^^
Person sees the list of all active accounts with more rights than a normal member, i.e., staff, superusers,
area and depot coordinators and users with any permission or group (also groups without permissions), with their rights.
From the list, the person can email some of them.

Requires:
    * juntagrico.view_member, juntagrico.change_member or juntagrico.can_filter_members to see the member entry

Search Hints:
    * German: Verwaltungsrechte, Benutzer


Email Permissions
-----------------
These permissions are related to sending emails.

juntagrico.can_load_templates
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person can display and load email templates in the email form.

juntagrico.can_send_mails
^^^^^^^^^^^^^^^^^^^^^^^^^
Person can in general send emails to anyone.

If you want to give limited access to send emails, use the area or depot coordinator features.

Search Hints:
    * German: Emails versenden

juntagrico.can_email_all
^^^^^^^^^^^^^^^^^^^^^^^^
Person sees the option in the email form to send mass emails to all users.

Requires:
    * juntagrico.can_send_mails

Search Hints:
    * German: Emails versenden

juntagrico.can_email_all_with_membership
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person sees the option in the email form to send mass emails to all users with active memberships.

Requires:
    * juntagrico.can_send_mails

Search Hints:
    * German: Emails versenden

juntagrico.can_email_all_with_share
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person sees the option in the email form to send mass emails to all users with active shares.

Requires:
    * juntagrico.can_send_mails

Search Hints:
    * German: Emails versenden

juntagrico.can_email_all_with_sub
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person sees the option in the email form to send mass emails to all users with active subscription.

Requires:
    * juntagrico.can_send_mails

Search Hints:
    * German: Emails versenden

auth.view_user (email)
^^^^^^^^^^^^^^^^^^^^^^
Person sees the option in the email form to send mass emails to all active accounts with more rights than a normal
member (see the list above).

Requires:
    * juntagrico.can_send_mails

Search Hints:
    * German: Emails versenden, Verwaltungsrechte

juntagrico.can_use_general_email
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person can use the "general" email address specified in the setting :ref:`CONTACTS <reference-settings-contacts>` as sender in the mail form.

Search Hints:
    * German: Kann allgemeine E-Mail-Adresse verwenden

juntagrico.can_use_for_members_email
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person can use the "for_member" email address specified in the setting :ref:`CONTACTS <reference-settings-contacts>` as sender in the mail form.

Search Hints:
    * German: Kann E-Mail-Adresse "for_members" verwenden

juntagrico.can_use_for_subscriptions_email
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person can use the "for_subscriptions" email address specified in the setting :ref:`CONTACTS <reference-settings-contacts>` as sender in the mail form.

Search Hints:
    * German: Kann E-Mail-Adresse "for_subscription" verwenden

juntagrico.can_use_for_shares_email
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person can use the "for_shares" email address specified in the setting :ref:`CONTACTS <reference-settings-contacts>` as sender in the mail form.

Search Hints:
    * German: Kann E-Mail-Adresse "for_shares" verwenden

juntagrico.can_use_technical_email
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person can use the "technical" email address specified in the setting :ref:`CONTACTS <reference-settings-contacts>` as sender in the mail form.

Search Hints:
    * German: Kann technische E-Mail-Adresse verwenden

juntagrico.can_email_attachments
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Person can add attachments when sending an email via the member contact form.

Search Hints:
    * German: Kann Anhänge per E-Mail senden

Depot List Permissions
----------------------

juntagrico.can_view_lists
^^^^^^^^^^^^^^^^^^^^^^^^^
Person can open the generated lists.

Search Hints:
    * German: Kann Listen öffnen

juntagrico.can_generate_lists
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person can generate lists (of depot etc.)

Search Hints:
    * German: Kann Listen erzeugen


Edit Permissions
----------------
These permissions allow to edit certain entities.

juntagrico.can_edit_past_jobs
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person can edit jobs which are in the past.

Search Hints:
    * German: vergangene

juntagrico.change_assignment
^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person can edit all assignments on all jobs.
To reduce the assignments, the `juntagrico.delete_assignment` permission is needed. See below.

Search Hints:
    * German: Arbeitseinsatz

juntagrico.delete_assignment
^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person can remove any assignment on any job.

Search Hints:
    * German: Arbeitseinsatz

juntagrico.can_change_deactivated_subscriptions
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Person can edit subscriptions which are deactivated.

Search Hints:
    * German: deaktivierte

Other Permissions
-----------------

juntagrico.is_operations_group
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. warning::
    Removed in Juntagrico 2.1

Search Hints:
    * German: Ist in der BG
