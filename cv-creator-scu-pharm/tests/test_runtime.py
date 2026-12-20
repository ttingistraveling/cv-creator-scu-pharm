import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

from scripts import cv_runtime


class RuntimeTests(unittest.TestCase):
    def test_explicit_office(self):
        with patch.dict('os.environ', CV_SOFFICE=sys.executable):
            self.assertEqual(cv_runtime.find_office(), sys.executable)

    def test_invalid_override_does_not_silently_fall_back(self):
        with patch.dict('os.environ', CV_SOFFICE='missing-cv-test-renderer'):
            with self.assertRaisesRegex(RuntimeError, 'CV_SOFFICE'):
                cv_runtime.find_office()

    def test_harness_question(self):
        path = Path(__file__).resolve().parents[1] / 'references/intake.md'
        example = re.search(r'```json\n(.*?)\n```', path.read_text(encoding='utf-8'), re.S)
        q, = json.loads(example.group(1))['questions']
        self.assertTrue(q['id'] and q['question'] and q['multi_select'])
        self.assertTrue(all(o['label'] and o['description'] for o in q['options']))
