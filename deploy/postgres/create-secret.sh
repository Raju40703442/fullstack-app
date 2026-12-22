#!/usr/bin/env bash
set -euo pipefail

NAMESPACE=${NAMESPACE:-shopeasy}
SECRET_NAME=${POSTGRES_SECRET_NAME:-shopeasy-postgres-auth}

if kubectl get secret "$SECRET_NAME" --namespace "$NAMESPACE" >/dev/null 2>&1; then
    printf "Secret '%s' already exists in namespace '%s'; leaving it unchanged.\n" \
        "$SECRET_NAME" "$NAMESPACE"
    exit 0
fi

secret_dir=$(mktemp -d "${TMPDIR:-/tmp}/shopeasy-postgres.XXXXXX")
chmod 700 "$secret_dir"
cleanup() {
    rm -f "$secret_dir/admin-password" "$secret_dir/app-password" "$secret_dir/app-username"
    rmdir "$secret_dir"
}
trap cleanup EXIT
umask 077

python3 - "$secret_dir" <<'PY'
import secrets
import sys
from pathlib import Path

directory = Path(sys.argv[1])
for filename in ("admin-password", "app-password"):
    (directory / filename).write_text(secrets.token_hex(32), encoding="ascii")
PY

printf '%s' 'shopeasy_app' > "$secret_dir/app-username"
chmod 600 "$secret_dir/app-username"

kubectl create secret generic "$SECRET_NAME" \
    --namespace "$NAMESPACE" \
    --from-file=admin-password="$secret_dir/admin-password" \
    --from-file=app-password="$secret_dir/app-password" \
    --from-file=app-username="$secret_dir/app-username" \
    --dry-run=client \
    --output yaml |
    kubectl apply --filename -
