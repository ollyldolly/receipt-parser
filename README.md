# receipt-parser

Parse Ethereum-style transaction receipt JSON and print gas used, log count, and status for each receipt.

```sh
python -m receipt_parser receipts.json --failed-only
```

The input may be a JSON array or an object with a receipts array.
Gas values may be decimal or 0x hexadecimal. Omit --failed-only to include successful receipts.
