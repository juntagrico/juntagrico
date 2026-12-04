.. _reference-templates:

Templates
=========

In django templates can be overwritten and modified by other apps.

Juntagrico provides template snippets or template blocks, that allow you to modify
parts of certain templates, e.g., descriptive text or menu entries.

.. Note::
    Templates or template blocks that are not documented in this reference
    may change in future versions without notice.
    Changing undocumented and will increase your maintenance work.

    If you think the changes you want to make could also benefit other juntagrico users,
    consider opening an issue, suggesting your changes to juntagrico directly.
    If you need your changes quickly, you may still want to override the templates as described here.

.. Hint::
    Some texts, e.g. of forms, do not appear in the template. To change these :ref:`see below <intro-modify-text-in-code>`

Set up Template Overrides
-------------------------

The instructions for overriding templates in django can be found in the `the official documentation <https://docs.djangoproject.com/en/4.2/howto/overriding-templates/>`_.
Roughly these are the steps:

1. In the ``settings.py`` either enable the ``app_directories`` template loader
   or set ``APP_DIRS`` to True on the ``TEMPLATES`` setting. And make sure that the app with
   the template overrides is somewhere above ``'juntagrico'`` in the ``INSTALLED_APPS``

   Alternatively, you can set ``DIRS`` to your ``TEMPLATES`` settings to the folder where you
   will place the template overrides.

.. code-block:: python

    TEMPLATES = [
        {
            'BACKEND': 'django.template.backends.django.DjangoTemplates',
            'APP_DIRS': True,  # Option 1: This is needed for addons that override templates
            'DIRS': [os.path.join(BASE_DIR, 'templates')],  # Option 2: location of your overriding templates
            # ...
        },
    ]

2. Create a template file in your templates folder (in your app or in the project root, depending on the above setting)
   with the same path as the
   `template file in juntagrico <https://github.com/juntagrico/juntagrico/tree/main/juntagrico/templates>`_,
   that you want to override.
3. The project will now use your copy of the template instead of the original.
   If you only want to modify certain blocks on that template, extend the original template and
   modify the block(s) like this:

.. code-block:: html

    {% extends "path/to/this/template.html" %}
    {% block block_to_override %}
        {{ block.super }} {#% insert the original content of this block, if you want %#}
        {#% add your own block content %#}
    {% endblock %}


Email Templates
---------------

Email Templates can be overridden in the same way as every other template.
Read the :ref:`Notification reference <reference-notifications>` to see which email templates exist.

Menu Templates
--------------

.. Note::

    Make sure to always add ``{{ block.super }}`` to include extensions by addons.

.. _reference-templates-extend_user_menu:

juntagrico/menu/user.html
^^^^^^^^^^^^^^^^^^^^^^^^^

Add entries to the user menu.

You can extend any element to add your menu entry before or after the existing entry:

- ``title``: the menu header
- ``subscription``
- ``job``
- ``delivery``
- ``area``
- ``membership``
- ``contact``
- ``extend``: normally empty, may be used by addons
- ``separator``
- ``website``
- ``logout``

Example:

.. code-block:: html

    {% extends 'juntagrico/menu/user.html' %}
    {% block extend %}
        {% include 'your/own/user_menu.html' %}
        {{ block.super }}
    {% endblock %}


.. _reference-templates-extend_admin_menu:

juntagrico/menu/admin.html
^^^^^^^^^^^^^^^^^^^^^^^^^^

Add entries to the admin menu.

Blocks:

- ``extend``: Add custom menu entries
- ``search``: Account search field (shown when member view permission is granted)

Example:

.. code-block:: html

    {% extends 'juntagrico/menu/admin.html' %}
    {% block extend %}
        {% include 'your/own/admin_menu.html' %}
        {{ block.super }}
    {% endblock %}


.. _reference-templates-extend_admin_subscription_menu:

juntagrico/menu/admin/subscriptions.html|extend
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Add entries to the subscription section in the admin menu.

juntagrico/menu/admin/\*.html|sub
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Change admin sub menu entries of:

- ``activityareas.html``
- ``assignments.html``
- ``depots.html``
- ``members.html``
- ``memberships.html``
- ``shares.html``
- ``subscriptions.html``

Note: ``emails.html`` and ``lists.html`` are single-item menu entries without blocks and cannot be extended.

Start Page Templates
--------------------

.. _reference-templates-home:

home.html
^^^^^^^^^

Blocks:

- ``messages``: Info banners above the start page, e.g. unconfirmed email address or unpaid shares.
  Addons may add their own banners.
- ``jobs``: Promoted and upcoming jobs
- ``areas``: Activity areas

Example:

.. code-block:: html

    {% extends 'home.html' %}
    {% block messages %}
        {{ block.super }}
        {% include 'your/own/banner.html' %}
    {% endblock %}

Login Templates
---------------

.. _reference-templates-login:

registration/login.html
^^^^^^^^^^^^^^^^^^^^^^^

Blocks:

- ``username_autocomplete``: value of the ``autocomplete`` attribute of the email field, default ``username``.
  E.g. ``username webauthn`` to offer passkeys in the email field.
- ``login_options``: normally empty, after the login button. May be used by addons for further ways to log in.

Example:

.. code-block:: html

    {% extends 'registration/login.html' %}
    {% block login_options %}
        {{ block.super }}
        {% include 'your/own/login_option.html' %}
    {% endblock %}

To explain a refused login on this page, see :ref:`set_login_error <reference-hooks-set_login_error>`.

Signup Templates
----------------

All signup pages have these 2 blocks to override:

- ``title``: Text of the title
- ``intro``: Text after the title

Most of the signup templates are located in ``juntagrico/subscription/create``.

Some pages have additional blocks listed below.

juntagrico/signup/member.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. hint::
    The intro text has been moved to ``juntagrico/signup/snippets/intro.html`` in version 2.1. See below.

- ``title``: Text of the title
- ``intro``: Intro section (includes ``snippets/intro.html``)

juntagrico/signup/snippets/intro.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Intro text snippets for the member signup page.

- ``intro_1``: First part of intro
- ``intro_2``: Last part of intro
- ``read_instructions``: Text on documents that should be read. Populated automatically from the :ref:`DOCUMENTS <reference-settings-documents>` setting.

juntagrico/form/layout/category_container.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Defines the structure to display subscription categories in the subscription/part order and change forms.

Blocks:

- ``all_head``: Wrapper for the category header

  - ``head``: Name and description of category

- ``fields``: Nested fields


juntagrico/form/layout/bundle_container.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Defines the structure to display subscription bundles in the subscription/part order and change forms.

Has the same blocks as ``category_container.html``.

juntagrico/snippets/subscription/type.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Displays subscription type in any order process and in configuration view.

Blocks:

- ``name``: Long name of the subscription type
- ``description``: Description text of the subscription type
- ``price``: Price display for all cases

  - ``periodic_price``: Price display for types that have periods
  - ``price_display``: Price display for types without periods

- ``required_assignments``: Required assignments count
- ``required_core_assignments``: Required core assignments count
- ``shares``: Required shares count
- ``duration``: Duration/runtime information

juntagrico/snippets/subscription/type_duration_info.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Displays the runtime of the subscription type.


juntagrico/subscription/create/form/no_subscription_field.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

- ``description``: Textlabel on signup option without subscription
- ``base_fee``: Base fee description on signup option without subscription


juntagrico/subscription/create/select_depot.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

- ``label``: of depot selection field

juntagrico/subscription/create/select_start_date.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

- ``label``: Label of date selection field
- ``hint``: text below selection field

juntagrico/subscription/create/select_shares.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

- ``intro_membership``: Explaining required shares for membership (includes ``juntagrico/my/share/snippets/intro_for_membership.html``)
- ``intro_subscriptions``: Explaining required shares for subscriptions
- ``intro_signup``: Explaining required shares for signup
- ``intro_additional``: Last part of intro


juntagrico/subscription/create/snippets/membership_intro.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Intro text snippet for membership selection.

juntagrico/subscription/create/summary.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Each section has a block:

- ``profile``: Personal information
- ``subscription``: Selected subscription parts
- ``extras``: Extra subscription items (shown if extras are configured)
- ``depot``: Selected depot
- ``start_date``: Desired start date
- ``co_member``: Co-members
- ``activity_areas``: Auto-joined activity areas
- ``membership``: Membership status and fee
- ``shares``: Share allocation
- ``comment``: Comment field


juntagrico/subscription/create/summary/snippets/part.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Displays selected subscription part types in signup summary.

Blocks:

- ``price``: Price display for all cases

  - ``periodic_price``: Price display for types that have periods
  - ``trial_price``: Price display for trial types without periods
  - ``regular_price``: Price display for non-trial types without periods


Subscription Templates
----------------------

.. _reference-templates-extend_subscription_overview_single:

juntagrico/my/subscription/single.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Subscription overview page for members that have a subscription.

Blocks:

- ``part-list``: Subscription composition section
- ``co-members``: Co-members section
- ``documents``: Subscription-related documents
- ``extend``: Add custom content (normally empty, may be used by addons)


.. _reference-templates-extend_subscription_overview_none:

juntagrico/my/subscription/none.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Subscription overview page for members that have no subscription.

Blocks:

- ``documents``: Subscription-related documents
- ``extend``: Add custom content (normally empty, may be used by addons)


Depot Templates
---------------

juntagrico/my/depot/show.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Each section has a block to overwrite or extend it:

- ``address``
- ``pickup``
- ``contact``
- ``description``
- ``access_information``
- ``map``


Activity Area Templates
-----------------------

juntagrico/my/area/snippets/intro.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Intro text on the activity area overview page.

Blocks:

- ``all``: Use this block if you want to append or prepend text

  - ``intro1``: First paragraph about participation
  - ``intro2``: Second paragraph about registration
  - ``documents``: Activity area documents. Populated from the :ref:`DOCUMENTS <reference-settings-documents>` setting.

juntagrico/my/area/list.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

- ``intro``: Intro including structure. To just change the text, override ``snippets/intro.html``. See above.
- ``list``: Entire list of activity areas
- ``section_head``: Title above area list. If core areas exist separate titles are shown for core and non-core areas.
- ``area_list``: List structure of activity areas
- ``area``: Display of activity area in list element
- ``coordinated_areas``: List of areas coordinated by this user

juntagrico/my/area/show.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

- ``join``: Slider to join activity area
- ``description``: Full description structure
- ``description_text``: Description Text
- ``contacts``: List of activity area contacts
- ``members``: Count and link to member list for admins
- ``upcoming``: List of upcoming jobs in activity area

Membership Templates
--------------------

juntagrico/my/membership/profile.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Blocks for membership info banners, buttons, account information, and profile editing.

- ``membership``: Entire membership status section

  - ``info_canceled``: Info banner when membership is canceled
  - ``info_active``: Info banner when membership is active
  - ``info_inactive``: Info banner when no membership exists
  - ``info_requested``: Info banner when membership is requested but not yet active
  - ``button_cancel_membership``: Button to cancel membership
  - ``button_create_membership``: Button to create new membership
  - ``button_recreate_membership``: Button to revoke cancellation

- ``account_number``: Displays member account number
- ``documents``: Account-related documents
- ``password``: Password section

  - ``button_change_password``: Button to change password

- ``profile``: Personal information editing section

juntagrico/my/membership/create.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Membership creation page.

- ``intro_with_shares``: Intro text about shares requirement (shown when shares are enabled)

juntagrico/my/membership/snippets/documents.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Documents related to membership.


Widget Templates
----------------

juntagrico/widgets/assignment_progress.html
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Change appearance of the assignment progress widget in menu.

Blocks:

- ``title``: Widget title
- ``progress``: Progress display

E.g. to use the bean icon indicators of previous juntagrico versions do:

.. code-block:: html

    {% extends 'juntagrico/widgets/assignment_progress.html' %}
    {% load juntagrico.widgets %}
    {% block progress %}
        {% assignment_progress request.user.member future=False as assignments %}
        {% include "./assignment_progress/classic.html" %}
    {% endblock %}

The ``future`` argument on ``assignment_progress`` specifies if planned future assignments are counted as well:

* None: Count future assignments
* False: Don't count future assignments
* True: Count future assignments separately. This is not supported by the classic assignments widget.


.. _reference-depot-list-templates:

Depot List Templates
--------------------

For a guide on customizing and creating depot lists with examples, see :ref:`setup-depot-lists`.

Snippet Templates
^^^^^^^^^^^^^^^^^

- ``exports/snippets/snippet_depotlist_header.html``: Header table for a depot list page.
- ``exports/snippets/snippet_depotlist_style.css``: CSS styles for depot lists.
- ``exports/snippets/snippet_tour_header.html``: Header row for tour/amount overview tables.
- ``exports/snippets/snippet_tour.html``: Tour table for a specific weekday.
- ``exports/snippets/snippet_tour_overview.html``: Full weekday overview table.
- ``juntagrico/snippets/subscription/recipients.html``: Subscription recipient names.

Template Tags and Filters
^^^^^^^^^^^^^^^^^^^^^^^^^

From ``juntagrico.depot_extras`` (load with ``{% load juntagrico.depot_extras %}``):

- **by_depot** (filter): Filter subscriptions by depot.
- **by_tour** (filter): Filter subscriptions by tour (pass ``None`` for subscriptions without a tour).
- **by_tour_day** (filter): Filter subscriptions by tour weekday integer.
- **parts_by_size** (filter): Filter subscription parts by product size.
- **served_on** (filter): Filter subscription parts by service date (defaults to current date).
- **count** (filter): Count items (0 for empty/None, 1 for a single model instance, queryset.count(), or len()).
- **count_units** (filter): Count total subscription units served on a given date.

