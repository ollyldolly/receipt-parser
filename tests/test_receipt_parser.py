import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import receipt_parser


class IntParsingTest(unittest.TestCase):
    def test_decimal_value(self):
        self.assertEqual(receipt_parser._as_int('21000', 'gasUsed'), 21000)

    def test_hex_value(self):
        self.assertEqual(receipt_parser._as_int('0x5208', 'gasUsed'), 21000)

    def test_negative_value(self):
        with self.assertRaises(ValueError):
            receipt_parser._as_int(-1, 'gasUsed')

    def test_boolean_value(self):
        with self.assertRaises(ValueError):
            receipt_parser._as_int(True, 'gasUsed')


class StatusParsingTest(unittest.TestCase):
    def test_boolean_status(self):
        self.assertTrue(receipt_parser._as_status(True))
        self.assertFalse(receipt_parser._as_status(False))

    def test_numeric_status(self):
        self.assertTrue(receipt_parser._as_status(1))
        self.assertFalse(receipt_parser._as_status(0))

    def test_string_status(self):
        self.assertTrue(receipt_parser._as_status('0x1'))
        self.assertFalse(receipt_parser._as_status('0x0'))

    def test_unknown_status(self):
        with self.assertRaises(ValueError):
            receipt_parser._as_status('pending')


class ReceiptParsingTest(unittest.TestCase):
    def test_defaults_and_log_count(self):
        parsed = receipt_parser.parse_receipt({'logs': [{}, {}]}, 0)
        self.assertEqual(parsed['transaction_hash'], 'receipt-0')
        self.assertEqual(parsed['gas_used'], 0)
        self.assertEqual(parsed['log_count'], 2)
        self.assertTrue(parsed['success'])

    def test_camel_case_fields(self):
        parsed = receipt_parser.parse_receipt(
            {'transactionHash': '0xabc', 'gasUsed': '0x5208', 'status': '0x0', 'logs': []},
            1,
        )
        self.assertEqual(parsed['transaction_hash'], '0xabc')
        self.assertEqual(parsed['gas_used'], 21000)
        self.assertFalse(parsed['success'])

    def test_bad_logs(self):
        with self.assertRaises(ValueError):
            receipt_parser.parse_receipt({'logs': 'nope'}, 0)


class LoadReceiptsTest(unittest.TestCase):
    def test_array_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipts.json'
            path.write_text(json.dumps([{'transactionHash': '0x1', 'gasUsed': 1, 'logs': []}]), encoding='utf-8')
            rows = receipt_parser.load_receipts(path)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['transaction_hash'], '0x1')

    def test_object_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipts.json'
            path.write_text(json.dumps({'receipts': [{'hash': '0x2', 'gas_used': '2', 'logs': [{}]}]}), encoding='utf-8')
            rows = receipt_parser.load_receipts(path)
        self.assertEqual(rows[0]['gas_used'], 2)
        self.assertEqual(rows[0]['log_count'], 1)

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipts.json'
            path.write_text('{', encoding='utf-8')
            with self.assertRaises(ValueError):
                receipt_parser.load_receipts(path)


class CliTest(unittest.TestCase):
    def test_failed_only_filters_rows(self):
        payload = [
            {'transactionHash': '0xok', 'gasUsed': 100, 'status': '0x1', 'logs': []},
            {'transactionHash': '0xbad', 'gasUsed': 200, 'status': '0x0', 'logs': [{}, {}]},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipts.json'
            path.write_text(json.dumps(payload), encoding='utf-8')
            out = io.StringIO()
            err = io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = receipt_parser.main([str(path), '--failed-only'])
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn('0xbad', text)
        self.assertNotIn('0xok', text)
        self.assertIn('summary receipts=1 gas_used=200 logs=2', text)

    def test_missing_file_returns_two(self):
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = receipt_parser.main(['/definitely/missing/receipts.json'])
        self.assertEqual(code, 2)
        self.assertIn('receipt:', err.getvalue())


if __name__ == '__main__':
    unittest.main()
