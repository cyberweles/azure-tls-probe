#!/usr/bin/env python3
"""
tls_dep_probe.py

v2 - TLS Dependency Probe for Azure Storage TLS retirement.

This script is intentionally small and opinionated:

- Input:  CSV from v1 (tls_report_storage.csv)
- Output: CSV with dependency candidates (tls_dependencies.csv)

Current implementation:
  - parses the v1 inventory
  - derives Storage FQDNs per account
  - writes a placeholder dependency CSV with one row per Storage Account
  - clearly marks TODO hooks for real App Insights / Storage logs integration

The idea is to keep the interface stable while you evolve the internals.
"""

import argparse
import csv
from pathlib import Path
from typing import Dict, Iterable, List


# ---------------------------------------------------------------------------
# Config / schema
# ---------------------------------------------------------------------------

DEPENDENCY_COLUMNS = [
    "storageAccount",
    "sourceType",   # e.g. app-insights, storage-log, inventory
    "sourceName",   # e.g. app name, IP, subnet id, or "-" for placeholders
    "signal",       # e.g. dependency, callerIpAddress, operation, inventory-only
    "notes",        # free-form comment
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_inventory(path: Path) -> List[Dict[str, str]]:
    """
    Load the v1 inventory CSV into a list of dicts.

    We are lenient about column names:
    - storage account name can be under 'storageAccountName', 'name', or 'Name'.
    """
    if not path.is_file():
        raise FileNotFoundError(f"Inventory CSV not found: {path}")

    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    if not rows:
        raise ValueError(f"Inventory CSV is empty: {path}")

    return rows


def get_storage_account_name(row: Dict[str, str]) -> str:
    """
    Extract Storage Account name from a v1 inventory row.

    v1 currently uses 'name' as the column, but we support a few variants.
    """
    for key in ("storageAccountName", "name", "Name"):
        if key in row and row[key]:
            return row[key]

    raise KeyError(
        "Could not find storage account name in row. "
        "Expected one of: storageAccountName, name, Name. "
        f"Row keys: {list(row.keys())}"
    )


def build_storage_fqdns(account_name: str) -> List[str]:
    """
    Build common Storage FQDNs for a given account name.

    You can trim or extend this list depending on what you care about.
    """
    base = account_name.strip()
    if not base:
        return []

    return [
        f"{base}.blob.core.windows.net",
        f"{base}.queue.core.windows.net",
        f"{base}.table.core.windows.net",
        f"{base}.file.core.windows.net",
    ]


def write_dependencies(rows: Iterable[Dict[str, str]], out_path: Path) -> None:
    """Write dependency rows to CSV with a fixed schema."""
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=DEPENDENCY_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


# ---------------------------------------------------------------------------
# TODO hooks for real signal collection
# ---------------------------------------------------------------------------

def probe_app_insights(storage_account: str, fqdn_candidates: List[str]) -> List[Dict[str, str]]:
    """
    Placeholder for Application Insights / OTEL integration.

    Conceptually, this would run a KQL query similar to:

        dependencies
        | where target has "{fqdn1}" or target has "{fqdn2}"
        | summarize count() by cloud_RoleName, target

    and then emit rows like:

        {
            "storageAccount": storage_account,
            "sourceType": "app-insights",
            "sourceName": cloud_RoleName,
            "signal": "dependency",
            "notes": f"target={target}, count={count}"
        }

    For now, this function returns an empty list.
    Implementors can plug in Azure CLI (`az monitor app-insights query`)
    or the Python SDK here.
    """
    return []


def probe_storage_logs(storage_account: str) -> List[Dict[str, str]]:
    """
    Placeholder for Storage logs / diagnostics integration.

    Conceptually, this would run a KQL query in Log Analytics, e.g.:

        StorageBlobLogs
        | where AccountName == "{storage_account}"
        | summarize count() by CallerIpAddress

    and then emit rows like:

        {
            "storageAccount": storage_account,
            "sourceType": "storage-log",
            "sourceName": CallerIpAddress,
            "signal": "callerIpAddress",
            "notes": f"count={count}"
        }

    For now, this function returns an empty list.
    Implementors can plug in Azure CLI (`az monitor log-analytics query`)
    or the Python SDK here.
    """
    return []


# ---------------------------------------------------------------------------
# Main probe logic
# ---------------------------------------------------------------------------

def build_placeholder_rows(inventory_rows: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """
    Create a minimal dependency CSV as a starting point.

    For each Storage Account from v1 we emit a single placeholder row.
    This makes the CSV immediately usable in workshops:

    - You can add owners / notes manually.
    - You can later augment it with real App Insights / Storage logs data.
    """
    out_rows: List[Dict[str, str]] = []

    for row in inventory_rows:
        acct = get_storage_account_name(row)
        fqdns = build_storage_fqdns(acct)

        notes = "placeholder; integrate App Insights / Storage logs here"
        if fqdns:
            notes += f"; fqdn_candidates={';'.join(fqdns)}"

        out_rows.append(
            {
                "storageAccount": acct,
                "sourceType": "inventory",
                "sourceName": "-",
                "signal": "inventory-only",
                "notes": notes,
            }
        )

    return out_rows


def run_probe(inventory_path: Path, out_path: Path, include_placeholders: bool = True) -> None:
    """
    Main entry point for the dependency probe.

    Current behaviour:

    - load v1 inventory
    - emit one placeholder row per Storage Account (inventory-only)
    - leave clear TODO hooks for live signal collection

    Once you wire up `probe_app_insights` / `probe_storage_logs`, you can extend
    this function to merge those results into the dependency CSV.
    """
    inventory_rows = load_inventory(inventory_path)

    dependency_rows: List[Dict[str, str]] = []

    if include_placeholders:
        dependency_rows.extend(build_placeholder_rows(inventory_rows))

    # TODO: extend this with real signals when you are ready.
    # Example shape:
    #
    # for row in inventory_rows:
    #     acct = get_storage_account_name(row)
    #     fqdns = build_storage_fqdns(acct)
    #
    #     dependency_rows.extend(probe_app_insights(acct, fqdns))
    #     dependency_rows.extend(probe_storage_logs(acct))
    #
    # Make sure you adhere to DEPENDENCY_COLUMNS when appending.

    write_dependencies(dependency_rows, out_path)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "v2 - TLS Dependency Probe for Azure Storage. "
            "Takes the v1 inventory CSV and produces a tls_dependencies.csv "
            "skeleton that you can enrich with real telemetry."
        )
    )
    parser.add_argument(
        "--inventory",
        required=True,
        help="Path to v1 CSV (tls_report_storage.csv).",
    )
    parser.add_argument(
        "--out",
        required=True,
        help="Path to output CSV (tls_dependencies.csv).",
    )
    parser.add_argument(
        "--no-placeholders",
        action="store_true",
        help=(
            "Do not emit placeholder inventory rows. "
            "Useful if you later only want real telemetry-based rows."
        ),
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    inventory_path = Path(args.inventory).expanduser().resolve()
    out_path = Path(args.out).expanduser().resolve()

    include_placeholders = not args.no_placeholders

    run_probe(
        inventory_path=inventory_path,
        out_path=out_path,
        include_placeholders=include_placeholders,
    )


if __name__ == "__main__":
    main()
