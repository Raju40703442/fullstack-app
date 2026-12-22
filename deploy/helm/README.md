# ShopEasy on Minikube

This chart lives separately from the application code at `deploy/helm/shopeasy`. It installs the frontend, API gateway, and catalog, inventory, orders, and payments services. The frontend is exposed through a NodePort; backend services are ClusterIP-only.

## Prerequisites

- Docker Engine
- Minikube
- kubectl
- Helm 3

## Build images in Minikube

From the repository root, start the cluster and build images directly into its image store:

```bash
minikube start --profile=shopeasy --driver=docker --cpus=2 --memory=4096
docker build -t shopeasy-backend:local -f backend/Dockerfile backend
docker build -t shopeasy-frontend:local -f frontend/Dockerfile frontend
minikube image load --profile=shopeasy shopeasy-backend:local
minikube image load --profile=shopeasy shopeasy-frontend:local
```

## Install or upgrade

```bash
helm upgrade --install shopeasy ./deploy/helm/shopeasy \
  --namespace shopeasy \
  --create-namespace \
  --wait \
  --timeout 5m
```

After rebuilding an image using the same `local` tag, load it into Minikube again and restart its deployment so Kubernetes replaces the running container:

```bash
minikube image load --profile=shopeasy shopeasy-backend:local
minikube image load --profile=shopeasy shopeasy-frontend:local
for deployment in shopeasy-api-gateway shopeasy-catalog shopeasy-inventory shopeasy-orders shopeasy-payments shopeasy-frontend; do
  kubectl rollout restart "deployment/$deployment" --namespace shopeasy
done
```

The chart creates a separate persistent volume claim for each SQLite-backed service. The deployments use one replica and recreate on update so that SQLite is not concurrently opened by two pods sharing a claim. Do not scale these services with SQLite; use managed databases and migrations before production scaling.

The chart defaults `frontend.dnsResolver` to Minikube's common CoreDNS service IP (`10.96.0.10`). Override it if your cluster uses a different DNS service address.

To enable APM reporting, create the Kubernetes secret outside Helm and provide only its name to the chart:

```bash
read -r -s -p "New Relic ingest license key: " NEW_RELIC_LICENSE_KEY
printf '\n'
test -n "$NEW_RELIC_LICENSE_KEY" || { echo "A license key is required" >&2; exit 1; }
printf '%s' "$NEW_RELIC_LICENSE_KEY" | kubectl create secret generic shopeasy-newrelic \
  --namespace shopeasy \
  --from-file=license-key=/dev/stdin
unset NEW_RELIC_LICENSE_KEY

helm upgrade --install shopeasy ./deploy/helm/shopeasy \
  --namespace shopeasy \
  --set newRelic.existingSecret=shopeasy-newrelic \
  --wait \
  --timeout 5m
```

The chart injects the key into all five backend services and starts each process with `newrelic-admin run-program`. The Python agent instruments FastAPI/ASGI requests and HTTPX downstream calls, propagating distributed trace context between services. Each service appears as a separate New Relic APM entity; a missing configured Secret or key fails the pod instead of silently disabling reporting. Agent startup and error logs are written to container stdout.

After setting the key and upgrading, confirm all pods are ready and check a backend pod's logs for agent startup errors:

```bash
for deployment in api-gateway catalog inventory orders payments; do
  kubectl rollout status "deployment/shopeasy-$deployment" --namespace shopeasy
done
kubectl logs deployment/shopeasy-api-gateway --namespace shopeasy
```

Trigger a checkout, then use **APM & Services → Distributed tracing** in New Relic to inspect the gateway-to-service trace. The propagated `X-Request-ID` is also recorded as the `request_id` transaction attribute, so you can search:

```sql
FROM Transaction
SELECT timestamp, appName, name, duration, httpResponseCode
WHERE request_id = 'your-request-id'
SINCE 1 hour ago
```

## Verify and open

```bash
kubectl get deployments,services,pods,pvc --namespace shopeasy
minikube service shopeasy-frontend --namespace shopeasy --url
```

The chart includes resource requests/limits, startup/readiness/liveness probes, non-root backend and frontend containers, a disabled service-account token mount, and persistent service-owned SQLite volumes. It remains a local/demo deployment: authentication, durable shared scenario-attempt storage, production databases/migrations, real payment processing, and cluster-specific ingress/network policies must be provided before public production use.
