# v1 – TLS Inventory (Azure Storage)

v1 answers a simple inventory question:

> “Which Azure Storage Accounts are potentially risky for TLS retirement?”

## Implementation

- Azure Resource Graph + KQL (see `../queries/storage_tls_inventory_v1.kql`)
- Risk criteria:
  - `minimumTlsVersion` in (`TLS1_0`, `TLS1_1`), or
  - `minimumTlsVersion` is null / not set

## Output

- CLI table
- `tls_report_storage.csv` (used by v2 and follow‑up ops)

Example path:
```
out/tls_report_storage.csv
```

## Usage

- Run `../tls.sh`
- (Future) `./tls.sh v1` once mode switch is added

## Downstream

The resulting CSV is used as input for **v2 – dependency / blast radius probe**.
