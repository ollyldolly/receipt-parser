import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import receipt_parser


class StatusStringTest(unittest.TestCase):
    def test_success_spellings(self):
        for value in ('0x1', 'true', 'success', 'succeeded'):
            with self.subTest(value=value):
                parsed = receipt_parser.parse_receipt({'status': value}, 0)
                self.assertTrue(parsed['success'])

    def test_failure_spellings(self):
        for value in ('0x0', 'false', 'failed', 'failure'):
            with self.subTest(value=value):
                parsed = receipt_parser.parse_receipt({'status': value}, 0)
                self.assertFalse(parsed['success'])

    def test_unknown_status_raises(self):
        with self.assertRaises(ValueError):
            receipt_parser.parse_receipt({'status': 'pending'}, 0)


if __name__ == '__main__':
    unittest.main()
