#!/usr/bin/env sh
set -eu

APP_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$APP_DIR"

for tool in docker minikube kubectl helm; do
    if ! command -v "$tool" >/dev/null 2>&1; then
        echo "$tool is required to deploy ShopEasy on Minikube." >&2
        exit 1
    fi
done

USE_SUDO=0
if ! docker info >/dev/null 2>&1; then
    if ! command -v sudo >/dev/null 2>&1 || ! sudo -A docker info >/dev/null 2>&1; then
        echo "Docker must be running and accessible to this user (or through sudo)." >&2
        exit 1
    fi
    USE_SUDO=1
    echo "Using Docker and Minikube through sudo; this uses the root-owned Minikube profile."
fi

run() {
    if [ "$USE_SUDO" -eq 1 ]; then
        sudo -A "$@"
    else
        "$@"
    fi
}

profile=${MINIKUBE_PROFILE:-shopeasy}
cpus=${MINIKUBE_CPUS:-2}
memory=${MINIKUBE_MEMORY:-4096}
timeout=${DEPLOY_TIMEOUT:-5m}

if [ "$USE_SUDO" -eq 1 ]; then
    run minikube start --profile="$profile" --driver=docker --cpus="$cpus" --memory="$memory" --embed-certs=true --force
else
    run minikube start --profile="$profile" --driver=docker --cpus="$cpus" --memory="$memory" --embed-certs=true
fi

run docker build -t shopeasy-backend:local -f "$APP_DIR/backend/Dockerfile" "$APP_DIR/backend"
run docker build -t shopeasy-frontend:local -f "$APP_DIR/frontend/Dockerfile" "$APP_DIR/frontend"
run minikube image load --profile="$profile" shopeasy-backend:local
run minikube image load --profile="$profile" shopeasy-frontend:local

run helm upgrade --install shopeasy "$APP_DIR/deploy/helm/shopeasy" \
    --namespace shopeasy \
    --create-namespace \
    --reuse-values \
    --wait \
    --timeout "$timeout"

for deployment in api-gateway catalog inventory orders payments frontend; do
    run kubectl rollout restart "deployment/shopeasy-$deployment" \
        --namespace shopeasy
done

for deployment in api-gateway catalog inventory orders payments frontend; do
    run kubectl rollout status "deployment/shopeasy-$deployment" \
        --namespace shopeasy \
        --timeout "$timeout"
done

printf '\nShopEasy is deployed. Storefront URL:\n'
run minikube service shopeasy-frontend \
    --profile="$profile" \
    --namespace shopeasy \
    --url
