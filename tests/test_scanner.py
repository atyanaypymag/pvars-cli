import tempfile
import unittest
from pathlib import Path

from pvars.cli import main
from pvars.scanner import extract_references, scan_text, summarize


class ReferenceTest(unittest.TestCase):
    def test_plain_and_braced_names(self):
        refs = extract_references('Hello $name and ${audience}.')
        self.assertEqual(refs, ['audience', 'name'])

    def test_invalid_names_are_ignored(self):
        refs = extract_references('$9bad $good $also_good')
        self.assertEqual(refs, ['also_good', 'good'])

    def test_duplicates_are_collapsed(self):
        refs = extract_references('$topic $topic ${topic}')
        self.assertEqual(refs, ['topic'])


class ScanTest(unittest.TestCase):
    def test_reports_unused_declared_variable(self):
        text = '''---
vars: topic, tone, audience
---
Write for $audience about $topic.
'''
        result = scan_text('prompt.md', text)
        self.assertEqual(result['declared'], ['topic', 'tone', 'audience'])
        self.assertEqual(result['referenced'], ['audience', 'topic'])
        self.assertEqual(result['unused'], ['tone'])
        self.assertEqual(result['unknown'], [])

    def test_reports_unknown_reference(self):
        text = '''---
vars: topic
---
Use $topic with $extra.
'''
        result = scan_text('prompt.md', text)
        self.assertEqual(result['unknown'], ['extra'])

    def test_reports_invalid_declaration(self):
        text = '''---
vars: topic, 9bad
---
Use $topic.
'''
        result = scan_text('prompt.md', text)
        self.assertEqual(result['invalid'], ['9bad'])

    def test_missing_front_matter_leaves_declarations_empty(self):
        result = scan_text('prompt.md', 'Use $name.')
        self.assertEqual(result['declared'], [])
        self.assertEqual(result['unknown'], ['name'])

    def test_summarize_marks_clean_scan(self):
        result = scan_text('prompt.md', '''---
vars: topic
---
Use $topic.
''')
        summary = summarize([result])
        self.assertTrue(summary['ok'])
        self.assertEqual(summary['unused'], [])


class CliTest(unittest.TestCase):
    def test_strict_fails_on_unused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'prompt.md'
            path.write_text('''---
vars: topic, tone
---
Use $topic.
''', encoding='utf-8')
            self.assertEqual(main([str(path), '--strict', '--quiet']), 1)

    def test_strict_fails_on_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'prompt.md'
            path.write_text('''---
vars: topic
---
Use $topic and $extra.
''', encoding='utf-8')
            self.assertEqual(main([str(path), '--strict', '--quiet']), 1)

    def test_strict_passes_when_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'prompt.md'
            path.write_text('''---
vars: topic
---
Use $topic.
''', encoding='utf-8')
            self.assertEqual(main([str(path), '--strict', '--quiet']), 0)
