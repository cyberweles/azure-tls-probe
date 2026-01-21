# v2 – TLS Dependency Probe (Azure Storage)

This folder contains **v2** of the TLS retirement helper for Azure Storage.

- **v1** answers:  
  > “Which Storage Accounts are potentially risky for TLS retirement?”  
  using Azure Resource Graph and `minimumTlsVersion`.

- **v2** answers:  
  > “Which applications and hosts are likely impacted if we enforce TLS 1.2 on those accounts?”

v2 does this by building a **dependency / blast radius map** on top of the v1 CSV.

---

## What v2 does

- Takes `tls_report_storage.csv` (from v1) as input.
- For each “risky” Storage Account, it optionally queries:
  - **Application Insights / OTEL**:
    - dependencies / requests where `target` contains the Storage endpoint.
  - **Storage logs / diagnostics**:
    - `callerIpAddress`, operation types, request counts.

- Produces a second CSV, e.g. `tls_dependencies.csv`, with rows like:

```
storageAccount, sourceType, sourceName, signal, notes
mystorageprod, app-insights, my-api-service, dependency, "calls mystorageprod.blob.core.windows.net"
mystorageprod, storage-log, 10.20.3.4, callerIpAddress, "heavy read/write traffic from this subnet"
```

This gives you:
- a list of candidate apps / hosts to talk to,
- a rough blast radius for enforcing TLS 1.2,
- a starting point for prioritizing tests and communication.

---

## What v2 does NOT do

- It does **not** detect which clients still negotiate TLS < 1.2.
- It does **not** read TLS version from NSG Flow Logs (the signal isn’t there).
- It does **not** deploy packet capture or proxies.

Azure’s current telemetry for Storage does not expose the negotiated TLS version directly.

Microsoft’s guidance still boils down to:

> “Assess each application individually and run controlled ‘scream tests’.”

This probe does not replace that — it just helps you talk to the right teams first.

---

## Inputs and outputs

### Input

- `../v1_tls-inventory/tls_report_storage.csv` (or similar), with at least:

```
subscriptionId, resourceGroup, storageAccountName, minimumTlsVersion, ...
```

### Output

- `tls_dependencies.csv` with columns:

```
storageAccount
sourceType      # e.g. "app-insights", "storage-log"
sourceName      # app name, IP, subnet id, etc.
signal          # "dependency", "callerIpAddress", "operation"
notes           # free-form comment or hint
```

The schema can be extended as needed (e.g. severity, counts, lastSeen).

---

## How to use (conceptual flow)

1. Run v1 to generate `tls_report_storage.csv`.
2. Run the v2 probe script:

```bash
python scripts/tls_dep_probe.py   --inventory ../v1_tls-inventory/tls_report_storage.csv   --out tls_dependencies.csv
```

3. Use the resulting `tls_dependencies.csv` in workshops / planning to:
- identify application owners,
- schedule TLS 1.2 tests,
- plan changes and communication.

---

## Status

- **Status:** concept & problem space defined.
- **Next steps:** implement minimal KQL / CLI integration and simple Python script to:
  - iterate over v1 inventory,
  - query Application Insights and/or Storage logs where available,
  - append findings to `tls_dependencies.csv`.

### Mini Quick Start (local)

```bash
python3 scripts/tls_dep_probe.py \
  --inventory ../v1_tls-inventory/examples/sample_tls_report_storage.csv \
  --out examples/sample_tls_dependencies.csv
```