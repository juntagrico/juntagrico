Settings
========

You can use the following settings to configure juntagrico

Contact Information
-------------------

ORGANISATION_NAME
^^^^^^^^^^^^^^^^^
  The short name of your organisation

  Type: String

  default value

  .. code-block:: python

    "Juntagrico"

ORGANISATION_NAME_CONFIG
^^^^^^^^^^^^^^^^^^^^^^^^
  Additional information to adjust the language around the organisation name:

  - the type of the organisation e.g. "Genossenschaft" or "Verein"
  - the gender i.e. "f", "m" or "n"

  E.g.

  .. code-block:: python

    ORGANISATION_NAME_CONFIG = {"type" : "Genossenschaft", "gender" : "f"}

  Type: Dictionary

  default value

  .. code-block:: python

    {"type" : "", "gender" : ""}

ORGANISATION_LONG_NAME
^^^^^^^^^^^^^^^^^^^^^^
  The long version of your organisation, if you have one otherwise also use the short one
  
  Type: String

  default value

  .. code-block:: python

    "Juntagrico the best thing in the world"

ORGANISATION_ADDRESS
^^^^^^^^^^^^^^^^^^^^
  The address of your organisation
  
  Type: dict with the keys

  - name
  - street
  - number
  - zip
  - city
  - extra

  default value

  .. code-block:: python

    {"name":"Juntagrico", 
        "street" : "Fakestreet",
        "number" : "123",
        "zip" : "12456",
        "city" : "Springfield",
        "extra" : ""}

ORGANISATION_PHONE
^^^^^^^^^^^^^^^^^^
  The phone number for your organisation

  Type: string

  default value

  .. code-block:: python

    ""

.. _reference-settings-organisation-website:

ORGANISATION_WEBSITE
^^^^^^^^^^^^^^^^^^^^
  The website of your organisation (not the one where you run juntagrico)

  default value

  .. code-block:: python

        {
            'name': "www.juntagrico.juntagrico",
            'url': "https://www.juntagrico.juntagrico"
        }


.. _reference-settings-info-email:

INFO_EMAIL
^^^^^^^^^^
  .. warning::
    Deprecated since version 1.6.0. Use :ref:`CONTACTS <reference-settings-contacts>` instead.

  The general email of your organisation

  Type: String

  default value

  .. code-block:: python

    "info@juntagrico.juntagrico"


.. _reference-settings-contacts:

CONTACTS
^^^^^^^^

  Specifies the email addresses at which members can contact your organisation.

  The setting takes a dictionary of key email pairs, where each key represents the topic for which the email is shown.
  e.g. the email address in ``'for_members'`` is used in places that regard the membership.
  For keys without a specified email address, the ``'general'`` email address is shown.

  example value

  .. code-block:: python

        {
            'general': "info@juntagrico.juntagrico",
            'for_members': "member@juntagrico.juntagrico",
            'for_subscriptions': "subscription@juntagrico.juntagrico",
            'for_shares': "share@juntagrico.juntagrico",
            'technical': "it@juntagrico.juntagrico",
        }

  default value

  .. code-block:: python

        {
            'general': "info@juntagrico.juntagrico",
        }


SERVER_URL
^^^^^^^^^^

  .. warning::
    Deprecated since version 1.6.0. Use :ref:`ORGANISATION_WEBSITE <reference-settings-organisation-website>` instead.

  The base url of your organisation (not the one where you run juntagrico)

  Type: String

  "www.juntagrico.juntagrico"


URL_PROTOCOL
^^^^^^^^^^^^
  The protocol used for urls written in emails and exports.

  default value

  .. code-block:: python

    "https://"

Accounting
----------

ORGANISATION_BANK_CONNECTION
^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  the bank connection information of your organisation
  
  Type: dict with the keys

  - PC (postkonto)
  - BIC
  - IBAN
  - NAME

  default value

  .. code-block:: python

    {"PC" : "01-123-5",
        "IBAN" : "CH 00 12345 67890 12345 67890 10",
        "BIC" : "BIC12345XX",
        "NAME" : "Juntagrico Bank",}

CURRENCY
^^^^^^^^
  The default currency used within the system.

  .. note::
    Changed in version 2.1.0: use ``{}`` to control where the numeric value is placed.

  Type: String

  default value

  .. code-block:: python

    "CHF {}"


External Documents
------------------

.. _reference-settings-documents:

DOCUMENTS
^^^^^^^^^

  Define name and url of external documents and where they are displayed.
  Some urls can instead be defined with the respective settings (e.g. BUSINESS_REGULATIONS).
  However this setting gives more flexibility and allows naming the documents and adding custom documents.

  DOCUMENTS is a list that contains tuples with the following 3 entries

  1. Name of the document. If the document should be used in a sentence the name should be a tuple with 2 entries:
     The name as such and the name with the article (e.g. "the document").
  2. URL of the document or Website.
  3. One or more space separated tags defining where the document should be displayed. See below.

  Tags define where the document is shown:

  - ``'account'``: show on profile/membership page
  - ``'account-signup'``: same as above and additionally show it in the first step of the signup process
  - ``'account-signup-accept'``: same as above and must confirm checkbox that it has been read
  - ``'membership-signup'``: show on step "membership" during signup process
  - ``'membership-signup-accept'``: same as above and must confirm checkbox that it has been read
  - ``'subscription'``: show on subscription overview page
  - ``'extrasub'``: show below subscription parts on subscription overview page
  - ``'activityarea'``: show on activity area overview page

  Type: List of Tuples or Strings

  Default values are always applied when the corresponding settings are defined. E.g. setting BUSINESS_REGULATIONS and
  adding the same document in DOCUMENTS will show the document twice.

  Default value is ``[]``, but if the other document settings are set, they are applied as follows:

  .. code-block:: python

    [
        ((_('Betriebsreglement'), _('das Betriebsreglement')), BUSINESS_REGULATIONS, 'account-signup-accept subscription'),
        ((_('Statuten'), _('die Statuten')), BYLAWS, 'membership-signup-accept account subscription'),
        ((_('DSGVO Infos'), _('die DSGVO Infos')), GDPR_INFO, 'account-signup-accept subscription'),
        (_('Häufig gestellte Fragen'), FAQ_DOC, 'account subscription'),
        (_('Infos zu den Zusatz-Abos'), EXTRA_SUB_INFO, 'extrasub'),
        (_('Infoblatt'), ACTIVITY_AREA_INFO, 'activityarea'),
    ]


BUSINESS_REGULATIONS
^^^^^^^^^^^^^^^^^^^^
  URL to your business regulations document. The link will be displayed in the signup form and in the welcome mail after a successful registration.
  
  Type: String

  default value

  .. code-block:: python

    ""

BYLAWS
^^^^^^
  URL to your bylaws document. The link will be displayed in the signup form and in the welcome mail after a successful registration.
 
  Type: String

  default value

  .. code-block:: python

    ""

FAQ_DOC
^^^^^^^
  URL to your FAQ document. The link will be displayed in the welcome mail after a successful registration.

  Type: String

  default value

  .. code-block:: python

    ""

EXTRA_SUB_INFO
^^^^^^^^^^^^^^
  If you use extra subscriptions this describes the URL to the document describing them

  Type: String

  default value

  .. code-block:: python

    ""

ACTIVITY_AREA_INFO
^^^^^^^^^^^^^^^^^^
  URL to your document describing your activity areas

  Type: String

  default value

  .. code-block:: python

    ""


Business Year
-------------

BUSINESS_YEAR_START
^^^^^^^^^^^^^^^^^^^
  Defining the start of the business year

  Type: dict with the keys

  - day
  - month

  default value

  .. code-block:: python

    {"day":1, "month":1}


BUSINESS_YEAR_CANCELATION_MONTH
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  The date until you can cancel your subscriptions

  Type: Integer

  default value

  .. code-block:: python

    12


Sign-up
-------

ENABLE_REGISTRATION
^^^^^^^^^^^^^^^^^^^
  Decides if new members can sign up

  Type: Boolean

  default value

  .. code-block:: python

    True


REQUIRE_SUBSCRIPTION
^^^^^^^^^^^^^^^^^^^^
  Requires selection of a subscription during signup. The option to sign up without subscription is removed.

  Type: Boolean

  default value

  .. code-block:: python

    False


ENABLE_EXTERNAL_SIGNUP
^^^^^^^^^^^^^^^^^^^^^^
  .. warning::
    Enabling external signups with publicly expose some information about your **invisible** depots: name, description, weekday and location.

  Activates the external signup API and exposes internal depot and subscription info as json.

  Usage: curl -k -L -b -X POST -H 'Content-Type: application/x-www-form-urlencoded' -d 'first_name=John&family_name=Doe&street=Bahnhofstrasse&house_number=42&postal_code=8001&city=Z%C3%BCrich&phone=078%2012345678&email=john.doe@invalid.com&comment=Ich%20freue%20mich%20auf%20den%20Start!&by_laws_accepted=TRUE&subscription_1=1&subscription_2=2&depot_id=1&start_date=2025-12-01&shares=4' 'http://example.com/signup/external'

  Will redirect to signup summary page for final confirmation or redirect to correction of main member details (if mail address exists), subscription selection (on missing main subscription) or number of shares (if requirements not met).

  Type: Boolean

  default value

  .. code-block:: python

    False


.. _settings-signup-manager:

SIGNUP_MANAGER
^^^^^^^^^^^^^^

  Overrides the sign-up manager class.
  Change this to modify the sign-up process or when an addon instructs to do so.

  Type: String

  default value

  .. code-block:: python

    "juntagrico.util.sessions.SignupManager"

ENFORCE_MAIL_CONFIRMATION
^^^^^^^^^^^^^^^^^^^^^^^^^
  At login, check if mail address was confirmed. If not, prevent login but show error with instruction and send mail with confirmation link.

  Type: Boolean

  default value

  .. code-block:: python

    True

Membership
----------

MEMBERSHIP
^^^^^^^^^^
  Membership configuration

  The setting takes a dictionary of key-value pairs:

    - ``'enable'``: enable all membership related functions (Bool)
    - ``'required_shares'``: amount of shares required for a membership (Integer)
    - ``'cumulative_shares'``: If true, shares count either for membership or for subscription, not both (Bool)
    - ``'required_on_signup'``: whether a membership is mandatory to signup up

        - True: always require membership on signup
        - 'if_no_sub': required membership when signing up without subscription or when selected subscriptions require it (default)
        - False: don't require membership during signup, unless selected subscriptions require it

    - ``'skip_if_optional'``: If set to True, the membership step is skipped during signup if it is optional. It will still be shown on the summary screen and can be accessed from there.
    - ``'fee'``: yearly membership fee (Float, Integer or String)
    - ``'sync_shares'``: If true, membership will activate automatically when enough shares are paid
      and deactivate when shares are paid back. Has no effect if required_shares is 0. (Bool)

  default value

  .. code-block:: python

        {
            'enable': True,
            'required_shares': 1,
            'cumulative_shares': False,
            'required_on_signup': 'if_no_sub',
            'skip_if_optional': False,
            'fee': 0,
            'sync_shares': True,
        }


BASE_FEE
^^^^^^^^
  Yearly fee for anybody without a subscription, regardless of membership status.

  Type: Integer, Float or String

  default value

  .. code-block:: python

    None

MEMBERSHIP_END_MONTH
^^^^^^^^^^^^^^^^^^^^
  The month at which end the members can leave the organisation

  Type: Integer

  default value

  .. code-block:: python

    6

MEMBERSHIP_END_NOTICE_PERIOD
^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  The notice period in months a member needs to account for when cancelling the membership

  Type: Integer

  default value

  .. code-block:: python

    0

Shares
------

SHARES
^^^^^^
  Share configuration

  The setting takes a dictionary of key-value pairs:

    - ``'skip_if_optional'``: If set to True (default), the shares step is skipped during signup if 0 are required. It will still be shown on the summary screen and can be accessed from there.

  default value

  .. code-block:: python

        {
            'skip_if_optional': True,
        }


ENABLE_SHARES
^^^^^^^^^^^^^
  Enable all share related functionality

  Type: String

  default value

  .. code-block:: python

    True

REQUIRED_SHARES
^^^^^^^^^^^^^^^
  .. note::
    Added in version 1.7.0.

  Specifies the minimum amount of shares that the main member must order during registration
  regardless of the subscription requirements.

  Type: Integer

  default value

  .. code-block:: python

    1

SHARE_PRICE
^^^^^^^^^^^
  Price of one share

  Type: Integer, Float or String

  default value

  .. code-block:: python

    250


Jobs
----

ASSIGNMENT_UNIT
^^^^^^^^^^^^^^^
  The mode how assignments are counted: Valid values are ENTITY and HOURS. ENTITY the assignments are counted by occurrence, Hours the value of the assignments are counted by the actual time the user spent on a job.

  Type: String

  default value

  .. code-block:: python

    "ENTITY"


FIRST_JOB_INFO
^^^^^^^^^^^^^^
  Defines if participants list of job indicates if this is the first job of member.
  If multiple cases apply for one member, only the most generic case is shown.

  Multiple options can be combined:
    - ``'overall'``: show if this is the first job of this member ever
    - ``'per_area'``: show if this is the first job of this member in this area
    - ``'per_type'``: show if this is the first job of this member in this job type

  This setting will automatically enable admin notifications for the indicated first jobs.
  Add the following entries to :ref:`ENABLE_NOTIFICATIONS <reference-settings-enable-notifications>`
  or :ref:`DISABLE_NOTIFICATIONS <reference-settings-disable-notifications>` to override the notifications:

    - ``'first_job_subscribed'``: notify admin if member subscribes to their first job
    - ``'first_job_in_area_subscribed'``: notify admin if member subscribes to their first job in this area
    - ``'first_job_in_type_subscribed'``: notify admin if member subscribes to their first job in this job type

  Type: List of strings

  default value

  .. code-block:: python

    ["overall"]


ALLOW_JOB_UNSUBSCRIBE
^^^^^^^^^^^^^^^^^^^^^
  If set to true, members can unsubscribe themselves (or reduce the slots they reserved)
  from a job they signed up to previously by filling out a form.

  Job contacts will be notified.

  If the value is a string, unsubscribing will be allowed and the string will be displayed to the member, when they
  try to unsubscribe from a job.

  Type: Boolean or String

  default value

  .. code-block:: python

    False


JOBS_FRONTPAGE
^^^^^^^^^^^^^^

  Specifies the settings for the front page open jobs list consisting of pinned jobs, promoted jobs and next jobs.

  The setting takes a dictionary of key-value pairs:
    - ``'days'``: date range in days into the future for next jobs
    - ``'promoted_types'``: types of jobs (list of strings) to promote
    - ``'promoted_count'``: number of promoted jobs to show
    - ``'min'``: minimal number of jobs in list to reach by filling in more next jobs
    - ``'max'``: maximal number of jobs in list to limit next jobs

  default value

  .. code-block:: python

        {
        'days': 14,
        'min': 3,
        'max': 10,
        'promoted_types': [],
        'promoted_count': 2
        }


.. _settings-depot:

Depot
-----


.. _settings-depot-lists:

DEPOT_LISTS
^^^^^^^^^^^

  Define which depot lists should be created and how

  Type: Dict of depot lists

  Example: Generate exiting or new depot list with custom template and context

  .. code-block:: python

    from juntagrico import defaults

    def extra_context(context):
        from juntagrico.entity.subs import Subscription
        # pass a custom set to subscriptions
        return dict(subscriptions=Subscription.objects.served_on(context['date']).filter(...))

    DEPOT_LISTS = defaults.DEPOT_LISTS | {
        'depotlist': {  # overwrite existing depotlist definition.
            'name': 'Meine Depotliste',
            'template': 'exports/my_depotlist.html',
            'extra_context': extra_context
        },
        # minimal definition for an additional list
        'new_list': 'export/new_list_template.html'
    }

  default value

  .. code-block:: python

    {
        'depotlist': 'exports/depotlist.html',
        'depot_overview': 'exports/depot_overview.html',
        'amount_overview': 'exports/amount_overview.html',
    }


.. _settings-depot-list-generation-days:

DEPOT_LIST_GENERATION_DAYS
^^^^^^^^^^^^^^^^^^^^^^^^^^
  Days on which the delivery list can be generated

  Type: List of Integers representing days of the week, where Monday is 0 and Sunday is 6.

  default value

  .. code-block:: python

    [0,1,2,3,4,5,6]


.. _settings-default-depotlist-generators:


DEFAULT_DEPOTLIST_GENERATORS
^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  .. warning::
    Deprecated since version 2.0. :ref:`Use DEPOT_LISTS instead <settings-depot-lists>`.

  .. warning::
    Changed in version 2.0: Takes ``context`` as argument instead of ``*args, **options``.

  Generators used to generate the depot list. Generators need the method signature ``generator_name(context)``

  Type: List of Strings which define the different generators to be invoked

  default value

  .. code-block:: python

    ['juntagrico.util.depot_list.default_depot_list_generation']


Appearance
----------

.. _settings-vocabulary:

VOCABULARY
^^^^^^^^^^
  Vocabulary dictionary for organisation specific words.

  the member_type key describes what you call your member in accordance to your organisation form.

  The entry 'from' is used to define the binding word between "{somebody} from {organisation_name}" to your own organisation name.

  There are helpers for some languages, that will adjust all related fragments:

  .. code-block:: python

    from juntagrico import defaults

    VOCABULARY = defaults.german(
        subscription=('Ernteanteil', 'Ernteanteile', 'm'),  # m = masculine
        assignment=('Böhnli', 'Böhnli', 'n'),  # n = neutral
        package='Korb',  # pass other vocabulary items as arguments
    )

  Other key that can be defined with a tuple: 'account', 'member_type', 'membership', 'share', 'co_member', 'depot'.
  Keys without tuple: 'price', 'package', 'from'.

  For french, use a capital letter for the gender if your word starts with an "h aspiré".

  .. code-block:: python

    from juntagrico import defaults

    VOCABULARY = defaults.french(
        subscription=('part de récolte', 'parts de récolte', 'm'),  # m = masculine
        assignment=('haricot', 'haricots', 'M'),  # M = masculine with a h aspiré
    )

  For other languages you will have to define all relevant fragments.

  Type: Dictionary

  default value

  .. code-block:: python

    {
        # account
        'account': 'Konto',
        'account_pl' : 'Konten',
        'this_account':'dieses Konto',
        # assignment
        'assignment' : 'Arbeitseinsatz',
        'assignment_pl' : 'Arbeitseinsätze',
        'the_assignment_acc' : 'den Arbeitseinsatz',  # für ...
        # membership/type
        'member_type' : 'Mitglied',
        'member_type_pl' : 'Mitglieder',
        'not_a_member_type': 'kein Mitglied',  # das ist ...
        'membership' : 'Mitgliedschaft',
        'membership_pl' : 'Mitgliedschaften',
        'your_membership_acc': 'deine Mitgliedschaft',  # für ...
        # share
        'share' : 'Anteilschein',
        'share_pl' : 'Anteilscheine',
        'this_share': 'dieser Anteilschein',
        'this_share_acc': 'diesen Anteilschein',  # für ...
        'no_share': 'kein Anteilschein',
        # subscription
        'subscription' : 'Abo',
        'subscription_pl' : 'Abos',
        'the_subscription': 'das Abo',
        'the_subscription_acc': 'das Abo',  # für ...
        'no_subscription_acc': 'kein Abo',  # für ...
        'this_subscription_acc': 'dieses Abo',  # für ...
        'this_subscription_dat': 'diesem Abo',  # von ...
        'your_subscription_acc': 'dein Abo',  # für ...
        'your_subscription_dat': 'deinem Abo',  # von ...
        'with_active_subscription': 'mit aktivem Abo',
        # co-member
        'co_member' : 'Mitabonnent',
        'co_member_pl' : 'Mitabonnenten',
        # depot
        'depot' : 'Depot',
        'depot_pl' : 'Depots',
        'the_depot_acc': 'das Depot',
        'the_depot_dat': 'dem Depot',  # von ...
        'to_the_depot': 'zum Depot',  # ich wechsle ...
        'your_depot': 'dein Depot',
        # others
        'price' : 'Betriebsbeitrag',
        'package': 'Tasche',
        'from': '{} von {}'
    }


.. _settings-sub-overview-format:

SUB_OVERVIEW_FORMAT
^^^^^^^^^^^^^^^^^^^
  Templates and delimiter for formatting the subscription overview.

  default value

  .. code-block:: python

    {'delimiter': '|',
     'format': '{category}:{bundle}:{type}={amount}',
     'part_format': '{bundle}'
    }

STYLES
^^^^^^
  Define styles to be included on all pages. The setting takes a dictionary with two keys:

  - ``static``: A list of css files to be included. These are included using the ``static`` template tag, i.e. the path to the css files must be given, omitting the ``{app}/static/`` part.
  - ``template``: The path to a template file that will be included in the ``<head>`` section on all pages. This can be used to create dynamic css.

  If both keys are defined the template is included before the static css files.

  default value

  .. code-block:: python

    {
        'template': '',
        'static': []
    }

SCRIPTS
^^^^^^^
  Define scripts to be included on all pages.
  If the template key is set, the specified template will be loaded in the scripts part of the page.
  In the static key a list of javascript files can be defined to be included.
  If both keys are defined the template is included before the static javascript files.

  default value

  .. code-block:: python

    {
        'template': '',
        'static': []
    }

FAVICON
^^^^^^^
  If you want to use a custom favicon this specifies the path for your favicon

  Type: String

  default value

  .. code-block:: python

    "/static/juntagrico/img/favicon.ico"

IMAGES
^^^^^^
  Defining the different images for core and job assignments etc

  default value

  .. code-block:: python

    {'status_100': '/static/juntagrico/img/status_100.png',
        'status_75': '/static/juntagrico/img/status_75.png',
        'status_50': '/static/juntagrico/img/status_50.png',
        'status_25': '/static/juntagrico/img/status_25.png',
        'status_0': '/static/juntagrico/img/status_0.png',
        'single_full': '/static/juntagrico/img/single_full.png',
        'single_empty': '/static/juntagrico/img/single_empty.png',
        'single_core': '/static/juntagrico/img/single_core.png',
        'core': '/static/juntagrico/img/core.png'}

BOOTSTRAP
^^^^^^^^^
  If you want to use a customized version of bootstrap this specifies the corresponding path for it

  Type: String

  default value

  .. code-block:: python

    "/static/juntagrico/external/bootstrap/css/bootstrap.min.css"


Email
-----

EMAILS
^^^^^^
  .. warning::
    Deprecated since version 1.6.0. :ref:`Override template directly instead <reference-templates>`.

  .. warning::
    Removed options ``co_welcome`` and ``co_added`` since version 2.1.0.

  Defining the different email templates

  default value

  .. code-block:: python

    {
        'welcome': 'mails/member/member_welcome.txt',
        'password': 'mails/member/password_reset.txt',
        'confirm': 'mails/member/email_confirm.txt',
        'j_reminder': 'mails/member/job_reminder.txt',
        'j_canceled': 'mails/member/job_canceled.txt',
        'j_changed': 'mails/member/job_time_changed.txt',
        'j_signup': 'mails/member/job_signup.txt',
        'd_changed': 'mails/member/depot_changed.txt',
        's_created': 'mails/member/share_created.txt',
        'm_left_subscription': 'mails/member/co_member_left_subscription.txt',
        'n_sub': 'mails/admin/subscription_created.txt',
        's_canceled': 'mails/admin/subscription_canceled.txt',
        'a_share_created': 'mails/admin/share_created.txt',
        'a_share_canceled': 'mails/admin/share_canceled.txt',
        'a_subpart_created': 'mails/admin/subpart_created.txt',
        'a_subpart_canceled': 'mails/admin/subpart_canceled.txt',
        'a_member_created': 'mails/admin/member_created.txt',
        'a_depot_list_generated': 'mails/admin/depot_list_generated.txt',
        'm_canceled': 'mails/admin/member_canceled.txt',
    }

MAIL_TEMPLATE
^^^^^^^^^^^^^
  .. warning::
    Deprecated since version 2.0. :ref:`Override template directly instead <reference-templates>`, i.e.,
    place your html template in ``templates/mails/email.html``.

  Path to your custom html email template if you want to overwrite the look and feel of the html emails

  Type: String

  default value

  .. code-block:: python

    "mails/email.html"

DEFAULT_MAILER
^^^^^^^^^^^^^^
  .. warning::
    Removed in version 2.0.
    Instead extend ``juntagrico.backends.email.BaseEmailBackend`` and set the EMAIL_BACKEND to customize how your emails are sent.
    See ``juntagrico.backends.email.BaseBatchEmailBackend`` for reference.

BATCH_MAILER
^^^^^^^^^^^^^^
  Configuration for the batch mailer. These are only effective, if
  EMAIL_BACKEND is set to ``'juntagrico.backends.email.BatchEmailBackend'``.
  ``batch_size`` is the number of emails, that is sent in one batch.
  When set to 1, all emails are sent using "to" instead of "bcc".
  ``wait_time`` is the interval in which the batches are sent.

  default value

  .. code-block:: python

    {
        'batch_size': 39,
        'wait_time': 65
    }


FROM_FILTER
^^^^^^^^^^^
  Allows overriding the "from" field of outgoing emails. This can be used to prevent sending emails with a sender of different domain than the SMTP server, which triggers most spam filters.
  The setting consists of a regular expression (``filter_expression``) and a default replacement (``replacement_from``). If the regular expression does NOT match, the default replacement is used as "from", and the original "from" is set as "reply to".

  default value

  .. code-block:: python

    {
        'filter_expression': '.*',
        'replacement_from': ''
    }

WHITELIST_EMAILS
^^^^^^^^^^^^^^^^
  List of regular expression to determine which email addresses should receive emails while DEBUG mode is enabled

  default value

  .. code-block:: python

    []


MAILER_RICHTEXT_OPTIONS
^^^^^^^^^^^^^^^^^^^^^^^
  .. warning::
    Removed in version 2.0. Configure using `DJRICHTEXTFIELD_CONFIG` instead. See :ref:`Richtext in Mailer <intro-richtext-mailer>`.

Notifications
-------------

.. _reference-settings-enable-notifications:

ENABLE_NOTIFICATIONS
^^^^^^^^^^^^^^^^^^^^
  List of strings, of notifications that should be enabled:

  -  `'job_subscribed'`: Send an email to the job admin, if a member signs up to a job without leaving a message.

  example:

  .. code-block:: python

    ENABLE_NOTIFICATIONS = ['job_subscribed']

  default value:

  .. code-block:: python

    []


.. _reference-settings-disable-notifications:

DISABLE_NOTIFICATIONS
^^^^^^^^^^^^^^^^^^^^^

  List of strings, of notifications that should be disabled:

  - `'job_subscription_changed'`: Don't send an email to the job admin if a member changes their job signup without leaving a message.
  - `'job_unsubscribed'`: Don't send an email to the job admin if a member unsubscribes from a job without leaving a message.
  - `'membership_activated'`: Don't notify new members when their membership is activated.
  - `'membership_deactivated'`: Don't notify leaving members when their membership is deactivated.
  - `'subscription_activated'`: Don't notify members when their subscription (parts) are activated.
  - `'subscription_deactivated'`: Don't notify members when their subscription (parts) are deactivated.

  .. note::
    Notifications on job subscription are always sent, when the member leaves a message, because the message is not stored outside of the email.

  default value:

  .. code-block:: python

    []

.. _reference-settings-security:

Security
--------

.. _reference-settings-unlock-mailtemplates:

UNLOCK_MAILTEMPLATES
^^^^^^^^^^^^^^^^^^^^
  By default, mail templates are locked in the admin interface to prevent
  potential security issues with code injection. Set this to ``True`` to
  allow adding new templates and editing existing ones.

  Type: Boolean

  default value

  .. code-block:: python

    False

.. _reference-settings-passkeys:

PASSKEYS
^^^^^^^^
  Passkey configuration, only used if passkeys are enabled (see :ref:`Passkeys <intro-security-passkeys>`).

  The setting takes a dictionary of key-value pairs:

    - ``'replace_password'``: If true, accounts with a passkey can not log in with their password.
      Set it to False e.g. on a staging instance to test and debug with passwords. (Bool)
    - ``'invitation'``: Show an invitation to add a passkey on the start page to members without a passkey. (Bool)

  default value

  .. code-block:: python

    {
        'replace_password': True,
        'invitation': True,
    }

.. _reference-settings-always-allowed-urlnames:

ALWAYS_ALLOWED_URLNAMES
^^^^^^^^^^^^^^^^^^^^^^^
  List of URL name patterns that should always be accessible, even when a user
  is forced to change their password (see :ref:`Password Validation
  <intro-security-password>`). Patterns may contain namespaces and wildcards,
  e.g. ``'home'``, ``'profile-*'``, ``'oauth:*'``.

  Type: List of strings

  default value

  .. code-block:: python

    []

GDPR
----

GDPR_INFO
^^^^^^^^^
  URL to your gdpr document

  Type: String

  default value

  .. code-block:: python

    ""

COOKIE_CONSENT
^^^^^^^^^^^^^^
  The text, confirm text, link text and url of the cookie consent

  default value

  .. code-block:: python

    {'text': _('{} verwendet folgende Cookies: session, csfr, cookieconsent.').format(Site.objects.get_current().name),
     'confirm_text': _('einverstanden'),
     'link_text': _('Hier findest du mehr zum Thema'),
     'url': '/my/cookies'
    }

Demo Settings
-------------

DEMO_USER
^^^^^^^^^
  If you run a demo setup and want to display the login name on the login page
  
  Type: String

  default value

  .. code-block:: python

    ''

DEMO_PWD
^^^^^^^^
  If you run a demo setup and want to display the password on the login page

  default value

  .. code-block:: python

    ''
