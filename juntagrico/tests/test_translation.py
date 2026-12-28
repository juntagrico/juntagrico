import ast
import gettext
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from django.test import SimpleTestCase


def without_plural_python_format_flags(po_content):
    """Avoid gettext's plural python-format false positives without skipping other checks."""
    blocks = po_content.split('\n\n')
    for index, block in enumerate(blocks):
        if not any(line.startswith('msgid_plural ') for line in block.splitlines()):
            continue

        lines = []
        for line in block.splitlines():
            if line.startswith('#,'):
                flags = [flag.strip() for flag in line[2:].split(',')]
                flags = [flag for flag in flags if flag != 'python-format']
                if not flags:
                    continue
                line = '#, ' + ', '.join(flags)
            lines.append(line)
        blocks[index] = '\n'.join(lines)
    return '\n\n'.join(blocks)


def plural_python_format_entries(po_content):
    entries = []
    for block in po_content.split('\n\n'):
        flags = {
            flag.strip()
            for line in block.splitlines()
            if line.startswith('#,')
            for flag in line[2:].split(',')
        }
        if 'python-format' not in flags or 'fuzzy' in flags:
            continue

        entry = {}
        field = None
        for line in block.splitlines():
            match = re.match(r'^(msgctxt|msgid_plural|msgid)\s+("(?:\\.|[^"\\])*")$', line)
            if match:
                field = match.group(1)
                entry[field] = ast.literal_eval(match.group(2))
                continue

            match = re.match(r'^msgstr\[(\d+)\]\s+("(?:\\.|[^"\\])*")$', line)
            if match:
                field = ('msgstr', int(match.group(1)))
                entry[field] = ast.literal_eval(match.group(2))
                continue

            if line.startswith('"') and field is not None:
                entry[field] += ast.literal_eval(line)

        translations = {
            key[1]: value
            for key, value in entry.items()
            if isinstance(key, tuple) and key[0] == 'msgstr'
        }
        if entry.get('msgid_plural') and any(translations.values()):
            entries.append((entry.get('msgctxt'), entry['msgid'], entry['msgid_plural'], translations))

    return entries


def format_python_percent(message, values):
    if '%(' in message:
        return message % values

    conversions = re.findall(r'%(?:[#0\- +]*\d*(?:\.\d+)?[hlL]?)([diouxXeEfFgGcrsa])', message)
    if conversions or '%%' in message:
        return message % tuple(17 for _ in conversions)
    return message


class TranslationTests(SimpleTestCase):
    def testOnlyPluralPythonFormatFlagIsRemoved(self):
        po_content = (
            '#, python-format, python-brace-format\n'
            'msgid_plural "{count} items: %s"\n'
            'msgstr[0] "{count} élément : %s"\n'
            'msgstr[1] "{count} éléments : %s"\n'
            '\n'
            '#, python-format\n'
            'msgid "One %s item"\n'
            'msgstr "Un article %s"'
        )

        self.assertEqual(
            without_plural_python_format_flags(po_content),
            '#, python-brace-format\n'
            'msgid_plural "{count} items: %s"\n'
            'msgstr[0] "{count} élément : %s"\n'
            'msgstr[1] "{count} éléments : %s"\n'
            '\n'
            '#, python-format\n'
            'msgid "One %s item"\n'
            'msgstr "Un article %s"',
        )

    def testPoFilesCompile(self):
        root = Path(__file__).resolve().parents[2]
        po_files = sorted(
            path
            for package in ('juntagrico', 'juntagrico_legacy')
            for path in (root / package / 'locale').glob('*/LC_MESSAGES/*.po')
        )
        self.assertTrue(po_files, 'No translation catalogs found')
        self.assertIsNotNone(shutil.which('msgfmt'), 'GNU gettext msgfmt is required to validate translations')

        for po_file in po_files:
            with self.subTest(po_file=po_file.relative_to(root)):
                with tempfile.TemporaryDirectory(dir=root) as temp_dir:
                    checked_po_file = Path(temp_dir) / po_file.name
                    checked_po_file.write_text(without_plural_python_format_flags(po_file.read_text()))
                    output_file = Path(temp_dir) / 'django.mo'
                    result = subprocess.run(
                        ['msgfmt', '--check', '--output-file', str(output_file), str(checked_po_file)],
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertTrue(output_file.is_file())

    def testPluralPythonFormatTranslationsWorkFromCompiledCatalogs(self):
        root = Path(__file__).resolve().parents[2]
        po_files = sorted(
            path
            for package in ('juntagrico', 'juntagrico_legacy')
            for path in (root / package / 'locale').glob('*/LC_MESSAGES/*.po')
        )
        self.assertTrue(po_files, 'No translation catalogs found')
        self.assertIsNotNone(shutil.which('msgfmt'), 'GNU gettext msgfmt is required to validate translations')

        checked_entries = 0
        counts = (*range(3), 1_000_000, 2_000_000)
        for po_file in po_files:
            po_content = po_file.read_text()
            entries = plural_python_format_entries(po_content)
            if not entries:
                continue

            language = po_file.parents[1].name
            domain = po_file.stem
            with self.subTest(catalog=po_file.relative_to(root)):
                with tempfile.TemporaryDirectory(dir=root) as temp_dir:
                    checked_po_file = Path(temp_dir) / po_file.name
                    checked_po_file.write_text(without_plural_python_format_flags(po_content))
                    mo_file = Path(temp_dir) / language / 'LC_MESSAGES' / f'{domain}.mo'
                    mo_file.parent.mkdir(parents=True)
                    result = subprocess.run(
                        ['msgfmt', '--output-file', str(mo_file), str(checked_po_file)],
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)

                    translation = gettext.translation(domain, localedir=temp_dir, languages=[language])
                    for context, singular, plural, forms in entries:
                        source_names = set(re.findall(r'%\(([^)]+)\)', singular + plural))
                        seen_forms = set()
                        for count in counts:
                            form_index = translation.plural(count)
                            if form_index not in forms:
                                continue
                            expected = forms[form_index]
                            if not expected:
                                continue

                            if context is None:
                                actual = translation.ngettext(singular, plural, count)
                            else:
                                actual = translation.npgettext(context, singular, plural, count)

                            values = {name: 17 for name in source_names}
                            for name in ('count', 'c', 'remaining', 'shares'):
                                if name in values:
                                    values[name] = count
                            self.assertEqual(actual, expected)
                            self.assertEqual(format_python_percent(actual, values), format_python_percent(expected, values))
                            seen_forms.add(form_index)

                        self.assertEqual(seen_forms, {index for index, value in forms.items() if value})
                        checked_entries += 1

        self.assertGreater(checked_entries, 0, 'No translated plural python-format entries found')