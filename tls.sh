#!/usr/bin/env bash
set -euo pipefail

# Simple Azure TLS probe for Storage Accounts (TLS < 1.2 or missing)
# Usage:
#   ./tls.sh              # uses current az account context (current subscription)
#   ./tls.sh --all-subs   # scans across all accessible subscriptions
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

# Repo root + KQL path
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
QUERY_FILE="${ROOT_DIR}/queries/storage_tls_inventory_v1.kql"

if [ ! -f "$QUERY_FILE" ]; then
  echo "[ERROR] KQL file not found: $QUERY_FILE"
  exit 1
fi

# Decide subscription scope for ARG
if [ "$ALL_SUBS" = true ]; then
  echo "[INFO] Running TLS inventory across ALL accessible subscriptions..."
  SUBS_ARG="--subscriptions $(az account list --query '[].id' -o tsv)"
else
  CURRENT_SUB_ID="$(az account show --query id -o tsv)"
  echo "[INFO] Running TLS inventory for current subscription: ${CURRENT_SUB_ID}"
  SUBS_ARG="--subscriptions ${CURRENT_SUB_ID}"
fi

# Output path (v1 folder)
OUT_DIR="${ROOT_DIR}/v1_tls-inventory"
mkdir -p "${OUT_DIR}"
OUT_CSV="${OUT_DIR}/tls_report_storage.csv"

echo "[INFO] Running TLS probe via Azure Resource Graph..."

# Readable table (for humans)
echo
echo "=== Potentially problematic Storage Accounts (TLS < 1.2 or missing) ==="
az graph query \
  --graph-query @"$QUERY_FILE" \
  ${SUBS_ARG} \
  --query "data" \
  -o table

# CSV export (with header) into v1 folder
echo
echo "[INFO] Writing CSV report to: ${OUT_CSV}"

az graph query \
  --graph-query @"$QUERY_FILE" \
  ${SUBS_ARG} \
  --query "data[].[subscriptionId, resourceGroup, name, location, minimumTlsVersion, tlsFlag]" \
  -o tsv \
  | awk 'BEGIN {
             OFS = ",";
             print "subscriptionId","resourceGroup","name","location","minimumTlsVersion","tlsFlag"
         }
         {
             print $1,$2,$3,$4,$5,$6
         }' > "${OUT_CSV}"

echo "[INFO] Done."
echo "[INFO] v1 inventory CSV ready at: ${OUT_CSV}"
echo
echo "[INFO] Next step (v2 example):"
echo "  python v2_tls-dep-probe/scripts/tls_dep_probe.py \\"
echo "    --inventory \"${OUT_CSV}\" \\"
echo "    --out v2_tls-dep-probe/examples/tls_dependencies.csv"
