'''Parse transaction receipts and summarize gas used and log counts.'''

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

TRUE_STATUS = {'1', '0x1', 'true', 'success', 'succeeded'}
FALSE_STATUS = {'0', '0x0', 'false', 'failed', 'failure'}


def _as_int(value: Any, field: str) -> int:
    '''Convert a decimal or hexadecimal integer field to int.'''
    if isinstance(value, bool):
        raise ValueError(f'{field} must be an integer')
    if isinstance(value, int):
        if value < 0:
            raise ValueError(f'{field} must not be negative')
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            raise ValueError(f'{field} must not be empty')
        try:
            parsed = int(text, 16) if text.lower().startswith('0x') else int(text, 10)
        except ValueError as exc:
            raise ValueError(f'invalid {field}: {value!r}') from exc
        if parsed < 0:
            raise ValueError(f'{field} must not be negative')
        return parsed
    raise ValueError(f'{field} must be an integer')


def _as_status(value: Any) -> bool:
    '''Return True for successful status values and False for failed ones.'''
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value != 0
    if isinstance(value, str):
        text = value.strip().lower()
        if text in TRUE_STATUS:
            return True
        if text in FALSE_STATUS:
            return False
    raise ValueError(f'unsupported status: {value!r}')


def _first(entry: dict[str, Any], *keys: str, default: Any = None) -> Any:
    '''Return the first present key from a receipt object.'''
    for key in keys:
        if key in entry:
            return entry[key]
    return default


def parse_receipt(entry: Any, index: int) -> dict[str, Any]:
    '''Normalize one raw receipt object.'''
    if not isinstance(entry, dict):
        raise ValueError(f'receipt {index} must be an object')
    tx_hash = _first(entry, 'transactionHash', 'transaction_hash', 'txHash', 'hash')
    if tx_hash is None:
        tx_hash = f'receipt-{index}'
    gas_used = _as_int(_first(entry, 'gasUsed', 'gas_used', default=0), 'gasUsed')
    logs = _first(entry, 'logs', default=[])
    if not isinstance(logs, list):
        raise ValueError(f'receipt {index} logs must be a list')
    status = _as_status(_first(entry, 'status', default=True))
    return {
        'transaction_hash': str(tx_hash),
        'gas_used': gas_used,
        'log_count': len(logs),
        'success': status,
    }


def load_receipts(path: Path) -> list[dict[str, Any]]:
    '''Read receipts from a JSON array or an object with a receipts array.'''
    try:
        raw = path.read_text(encoding='utf-8')
    except OSError as exc:
        raise ValueError(f'cannot read {path}: {exc}') from exc
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f'invalid JSON in {path}: {exc.msg}') from exc
    if isinstance(data, dict):
        if 'receipts' in data:
            data = data['receipts']
        else:
            data = [data]
    if not isinstance(data, list):
        raise ValueError('receipt file must contain an array or a receipts object')
    return [parse_receipt(item, index) for index, item in enumerate(data)]


def format_receipt(receipt: dict[str, Any]) -> str:
    '''Format one normalized receipt as a tab-separated line.'''
    status = 'ok' if receipt['success'] else 'failed'
    return (
        str(receipt['transaction_hash']) + '\t' +
        'gas_used=' + str(receipt['gas_used']) + '\t' +
        'logs=' + str(receipt['log_count']) + '\t' +
        'status=' + status
    )


def summarize(receipts: list[dict[str, Any]]) -> str:
    '''Return a one-line aggregate for the selected receipts.'''
    total_gas = sum(item['gas_used'] for item in receipts)
    total_logs = sum(item['log_count'] for item in receipts)
    return (
        'summary receipts=' + str(len(receipts)) +
        ' gas_used=' + str(total_gas) +
        ' logs=' + str(total_logs)
    )


def build_parser() -> argparse.ArgumentParser:
    '''Create the command-line parser.'''
    parser = argparse.ArgumentParser(
        prog='receipt',
        description='Print gas used and log counts from transaction receipts.',
    )
    parser.add_argument('path', type=Path, help='path to a receipt JSON file')
    parser.add_argument(
        '--failed-only',
        action='store_true',
        help='show only receipts with a failed status',
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    '''Run the receipt CLI and return a process exit code.'''
    args = build_parser().parse_args(argv)
    try:
        receipts = load_receipts(args.path)
    except ValueError as exc:
        print(f'receipt: {exc}', file=sys.stderr)
        return 2
    selected = receipts
    if args.failed_only:
        selected = [item for item in receipts if not item['success']]
    if not selected:
        print('no receipts matched', file=sys.stderr)
        return 0
    for item in selected:
        print(format_receipt(item))
    print(summarize(selected))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
