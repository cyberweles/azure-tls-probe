# Azure TLS Probe (Storage Accounts)

Tiny CLI/KQL probe to find Azure Storage Accounts that still allow TLS < 1.2
(or don’t have `minimumTlsVersion` set at all).

## Requirements

- Azure CLI (`az`)
- Resource Graph extension (`az extension add --name resource-graph`)
- Bash (Linux/macOS/WSL)

## What it does

- Uses **Azure Resource Graph + KQL** to list all Storage Accounts.
- Flags accounts with:
  - `TLS1_0`
  - `TLS1_1`
  - missing `minimumTlsVersion` (treated as potentially risky)
- Outputs:
  - a readable table
  - a `tls_report_storage.csv` for follow-up work

## Usage

```bash
az login

# current subscription context
./tls.sh

# or scan across all subscriptions available to your account
./tls.sh --all-subs
```

## Why
When TLS 1.0/1.1 is retired, you don’t want to guess which workloads will break.
A small CLI probe gives you evidence in a few minutes.

### CLI table snippet
```bash
SubscriptionId                        ResourceGroup       Name           Location    MinimumTlsVersion    TlsFlag
------------------------------------  ------------------  -------------  ----------  -------------------  ---------
<subscriptionId>                      neb-weu-rg-tfstate  nebstateweu01  westeurope  TLS1_0               TLS1_0
```

### CSV snippet (1 line)
```bash
subscriptionId,resourceGroup,name,location,minimumTlsVersion,tlsFlag
<subscriptionId>,neb-weu-rg-tfstate,nebstateweu01,westeurope,TLS1_0,TLS1_0
```

### KQL (Azure Resource Graph)

The same check can be done via Azure Resource Graph (KQL), which is useful for
quick inventories or dashboards.

```bash
az graph query -q @"queries/storage-tls.kql" -o json
```

Sample JSON output (redacted):
```json
{
  "data": [
    {
      "resourceGroup": "neb-weu-rg-tfstate",
      "name": "nebstateweu01",
      "location": "westeurope",
      "minimumTlsVersion": "TLS1_0",
      "tlsFlag": "TLS1_0"
    }
  ],
  "count": 1
}
```

*KQL makes the check queriable across subscriptions and automatable for dashboards.*