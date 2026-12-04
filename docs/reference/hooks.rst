.. _reference-hooks:

Hooks
=====

Template Hooks
--------------

register_admin_menu
^^^^^^^^^^^^^^^^^^^

.. warning::
    Deprecated since version 1.6.0. Use :ref:`template overrides <reference-templates-extend_admin_menu>` instead.

Renders the given template at the end of the admin menu.

Arguments:

- template: String

register_admin_subscription_menu
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. warning::
    Deprecated since version 1.6.0. Use :ref:`template overrides <reference-templates-extend_admin_subscription_menu>` instead.

Renders the given template at the end of the subscription section in the admin menu.

Arguments:

- template: String

register_show_admin_menu_method
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. warning::
    Removed in juntagrico 1.6.0. Now it is enough to not add any HTML to the admin menu,
    for users without access. I.e. Add an if condition in your menu template to only show
    it to users who should have access.


register_user_menu
^^^^^^^^^^^^^^^^^^

.. warning::
    Deprecated since version 1.6.0. Use :ref:`template overrides <reference-templates-extend_user_menu>` instead.

Renders the given template at the end of the user menu.

Arguments:

- template: String

register_sub_overview
^^^^^^^^^^^^^^^^^^^^^

.. warning::
    Removed in version 1.6.0. Keep it for the legacy subscription overview.
    For the new subscription overview use :ref:`template overrides <reference-templates-extend_subscription_overview_single>` instead.

register_sub_change
^^^^^^^^^^^^^^^^^^^

.. warning::
    Removed in version 1.6.0. Keep it for the legacy subscription overview.
    For the new subscription overview use :ref:`template overrides <reference-templates-extend_subscription_overview_single>` instead.

Admin Hooks
-----------

register_model_inline
^^^^^^^^^^^^^^^^^^^^^
Adds the given inline to the admin of the given model.

Call this in your apps admin.py.

Arguments:

- model: String
- inline: InlineModelAdmin

Authentication Hooks
--------------------

.. _reference-hooks-set_login_error:

set_login_error
^^^^^^^^^^^^^^^
``juntagrico.util.auth.set_login_error(request, message)``

Lets an authentication backend explain why it refused a login.
The login page shows the message instead of the generic error.

Typically the backend is placed before ``juntagrico.util.auth.AuthenticateWithEmail`` in ``AUTHENTICATION_BACKENDS``,
verifies the credentials, calls ``set_login_error`` and raises ``django.core.exceptions.PermissionDenied``
to stop the other backends from logging in.

.. warning::
    Only call it after the credentials were verified. Otherwise the message reveals information about the account.
    The message may contain HTML: escape any user input.

Arguments:

- request: HttpRequest, as passed to the ``authenticate`` method of the backend
- message: String

Config Hooks
------------

register_config_class
^^^^^^^^^^^^^^^^^^^^^
Extends the juntagrico ``config`` template tag by the attributes of the given class

Arguments:

- cls: Class

register_version
^^^^^^^^^^^^^^^^

.. note::
    Since Version 1.6.0 this hook shall be called with the package name (as in imports)
    as the only argument. Juntagrico will identify the installed version automatically.

Shows the given version with the given name on the version page

Arguments:

- name: String
- version: String (deprecated since juntagrico 1.6.0)
