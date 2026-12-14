from django.conf import settings
from django.test import override_settings
from django.utils.translation import gettext

from juntagrico.config import Config
from . import JuntagricoTestCaseWithShares


class SettingsTests(JuntagricoTestCaseWithShares):
    @override_settings(
        DOCUMENTS=[('Custom document', '/custom', 'account')],
        BUSINESS_REGULATIONS='https://example.com/regulations',
        BYLAWS='',
        GDPR_INFO='',
        FAQ_DOC='',
        EXTRA_SUB_INFO='',
        ACTIVITY_AREA_INFO='',
    )
    def testDocuments(self):
        expected = [
            ('Custom document', '/custom'),
            (gettext('Betriebsreglement'), 'https://example.com/regulations'),
        ]

        self.assertEqual(Config.documents('account'), expected)
        self.assertEqual(Config.documents('account'), expected)
        self.assertEqual(settings.DOCUMENTS, [('Custom document', '/custom', 'account')])