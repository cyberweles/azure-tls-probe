#!/usr/bin/env bash
set -euo pipefail

# Simple Azure TLS probe for Storage Accounts (TLS < 1.2 or missing)
# Usage:
#   ./tls.sh              # uses current az account context
#   ./tls.sh --all-subs   # enables all subscriptions and scans them
#
# Requires:
#   - az cli
#   - az extension add --name resource-graph

ALL_SUBS=false

for arg in "$@"; do
  case "$arg" in
    --all-subs)
      ALL_SUBS=true
      shift
      ;;
    *)
      echo "Unknown argument: $arg"
      echo "Usage: $0 [--all-subs]"
      exit 1
      ;;
  esac
done

echo "[INFO] Checking Azure login..."
az account show >/dev/null 2>&1 || az login >/dev/null

echo "[INFO] Ensuring resource-graph extension is installed..."
az extension show --name resource-graph >/dev/null 2>&1 || az extension add --name resource-graph >/dev/null

if [ "$ALL_SUBS" = true ]; then
  echo "[INFO] Enabling all subscriptions in current context..."
  az account list --query "[].id" -o tsv | while read -r SUB; do
    az account set --subscription "$SUB"
  done
fi

echo "[INFO] Running TLS probe via Azure Resource Graph..."
QUERY_FILE="$(dirname "$0")/queries/storage-tls.kql"

if [ ! -f "$QUERY_FILE" ]; then
  echo "[ERROR] KQL file not found: $QUERY_FILE"
  exit 1
fi

# Readable table
echo
echo "=== Potentially problematic Storage Accounts (TLS < 1.2 or missing) ==="
az graph query \
  --graph-query @"$QUERY_FILE" \
  --query "data" \
  -o table

# Optional CSV export
OUT_CSV="tls_report_storage.csv"
echo
echo "[INFO] Writing CSV report to: $OUT_CSV"

az graph query \
  --graph-query @"$QUERY_FILE" \
  --query "data[].[subscriptionId, resourceGroup, name, location, minimumTlsVersion, tlsFlag]" \
  -o tsv \
  | awk 'BEGIN {
             OFS = ",";
             print "subscriptionId","resourceGroup","name","location","minimumTlsVersion","tlsFlag"
         }
         {
             print $1,$2,$3,$4,$5,$6
         }' > "$OUT_CSV"

echo "[INFO] Done."