#!/usr/bin/env bash
set -euo pipefail

APP_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
PROFILE=${MINIKUBE_PROFILE:-shopeasy}
NAMESPACE=shopeasy
USE_SUDO=0

if ! command -v minikube >/dev/null 2>&1 ||
   ! command -v helm >/dev/null 2>&1 ||
   ! command -v python3 >/dev/null 2>&1; then
    echo "minikube, Helm 3, and Python 3 are required." >&2
    exit 1
fi

sudo_run() {
    sudo "$@"
}

printf "Checking access to Minikube profile '%s'...\n" "$PROFILE" >&2
if ! minikube status --profile="$PROFILE" >/dev/null 2>&1; then
    printf "The profile is root-owned; sudo may prompt for your machine password.\n" >&2
    if ! command -v sudo >/dev/null 2>&1 ||
       ! sudo_run minikube status --profile="$PROFILE" >/dev/null; then
        echo "Minikube profile '$PROFILE' is not accessible or running." >&2
        exit 1
    fi
    USE_SUDO=1
fi

run() {
    if [ "$USE_SUDO" -eq 1 ]; then
        sudo_run "$@"
    else
        "$@"
    fi
}

kubectl_minikube() {
    run minikube kubectl --profile="$PROFILE" -- "$@"
}

read_hidden() {
    local prompt=$1
    local variable=$2
    local tty_fd

    if ! exec {tty_fd}<>/dev/tty 2>/dev/null; then
        echo "Run this script from an interactive terminal to enter secret keys safely." >&2
        exit 2
    fi
    printf '%s' "$prompt" >&"$tty_fd"
    if ! IFS= read -r -s "$variable" <&"$tty_fd"; then
        printf '\n' >&"$tty_fd"
        exec {tty_fd}>&-
        echo "Could not read the secret key from the terminal." >&2
        exit 2
    fi
    printf '\n' >&"$tty_fd"
    exec {tty_fd}>&-
}

account_id=${NEW_RELIC_ACCOUNT_ID:-}
region=${NEW_RELIC_REGION:-US}
license_key=${NEW_RELIC_LICENSE_KEY:-}
user_api_key=${NEW_RELIC_USER_API_KEY:-}
skip_dashboard=${NEW_RELIC_SKIP_DASHBOARD:-0}

if [[ "$skip_dashboard" != 0 && "$skip_dashboard" != 1 ]]; then
    echo "NEW_RELIC_SKIP_DASHBOARD must be 0 or 1." >&2
    exit 2
fi

if [ "$skip_dashboard" -eq 0 ]; then
    if [ -z "$account_id" ]; then
        read -r -p "New Relic account ID: " account_id
    fi
    if [[ ! "$account_id" =~ ^[0-9]+$ ]]; then
        echo "New Relic account ID must be numeric." >&2
        exit 2
    fi
fi

if [ -z "$license_key" ]; then
    read_hidden "New Relic ingest license key: " license_key
fi
if [ -z "$license_key" ]; then
    echo "A New Relic ingest license key is required." >&2
    exit 2
fi

if [ "$skip_dashboard" -eq 0 ]; then
    if [ -z "$user_api_key" ]; then
        read_hidden "New Relic User API key: " user_api_key
    fi
    if [ -z "$user_api_key" ]; then
        echo "A New Relic User API key is required to create the dashboard." >&2
        exit 2
    fi

    case "$region" in
        US) export NEW_RELIC_GRAPHQL_URL=https://api.newrelic.com/graphql ;;
        EU) export NEW_RELIC_GRAPHQL_URL=https://api.eu.newrelic.com/graphql ;;
        *)
            echo "NEW_RELIC_REGION must be US or EU." >&2
            exit 2
            ;;
    esac
fi

secret_dir=$(mktemp -d "${TMPDIR:-/tmp}/shopeasy-newrelic.XXXXXX")
chmod 700 "$secret_dir"
cleanup() {
    rm -f "$secret_dir/license-key"
    rmdir "$secret_dir"
    unset license_key user_api_key NEW_RELIC_USER_API_KEY NEW_RELIC_LICENSE_KEY
}
trap cleanup EXIT
umask 077
printf '%s' "$license_key" > "$secret_dir/license-key"

kubectl_minikube create secret generic shopeasy-newrelic \
    --namespace "$NAMESPACE" \
    --from-file=license-key="$secret_dir/license-key" \
    --dry-run=client \
    --output yaml |
    kubectl_minikube apply --filename -

run helm upgrade --install shopeasy "$APP_DIR/deploy/helm/shopeasy" \
    --namespace "$NAMESPACE" \
    --create-namespace \
    --reuse-values \
    --set newRelic.existingSecret=shopeasy-newrelic \
    --wait \
    --timeout 5m

for deployment in api-gateway catalog inventory orders payments; do
    kubectl_minikube rollout restart "deployment/shopeasy-$deployment" \
        --namespace "$NAMESPACE"
    kubectl_minikube rollout status "deployment/shopeasy-$deployment" \
        --namespace "$NAMESPACE" \
        --timeout=5m
done

sleep 5
for deployment in api-gateway catalog inventory orders payments; do
    if ! agent_logs=$(kubectl_minikube logs "deployment/shopeasy-$deployment" \
        --namespace "$NAMESPACE" \
        --since=2m); then
        echo "Could not check New Relic agent logs for shopeasy-$deployment." >&2
        exit 1
    fi
    if grep -qi "incorrect license key" <<<"$agent_logs"; then
        echo "New Relic rejected the ingest license key for shopeasy-$deployment. Replace it with a valid Ingest - License key." >&2
        exit 1
    fi
    unset agent_logs
done

if [ "$skip_dashboard" -eq 0 ]; then
    NEW_RELIC_ACCOUNT_ID=$account_id \
    NEW_RELIC_USER_API_KEY=$user_api_key \
    python3 "$APP_DIR/deploy/newrelic/create_dashboard.py"
else
    printf '\nSkipping dashboard creation; the existing dashboard was left unchanged.\n'
fi

printf '\nShopEasy APM is enabled. New Relic telemetry can take a few minutes to appear.\n'
