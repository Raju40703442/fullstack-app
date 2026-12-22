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

The chart uses PostgreSQL by default. Create its Kubernetes credentials once before installing:

```bash
bash ./deploy/postgres/create-secret.sh
```

The script generates random credentials without printing them. Keep the Secret in the `shopeasy` namespace.

```bash
helm upgrade --install shopeasy ./deploy/helm/shopeasy \
  --namespace shopeasy \
  --create-namespace \
  --wait \
  --timeout 10m
```

After rebuilding an image using the same `local` tag, load it into Minikube again and restart its deployment so Kubernetes replaces the running container:

```bash
minikube image load --profile=shopeasy shopeasy-backend:local
minikube image load --profile=shopeasy shopeasy-frontend:local
for deployment in shopeasy-api-gateway shopeasy-catalog shopeasy-inventory shopeasy-orders shopeasy-payments shopeasy-frontend; do
  kubectl rollout restart "deployment/$deployment" --namespace shopeasy
done
```

The chart runs one PostgreSQL StatefulSet with separate databases for catalog, inventory, orders, and payments. Backend services use the `shopeasy_app` database role. SQLite PVCs are retained as migration/rollback backups; backend pods can detach them after migration. Keep one replica of PostgreSQL for this Minikube deployment.

### Migrate an existing SQLite deployment

This procedure stops backend writes, copies the four SQLite databases into PostgreSQL, and leaves the original PVCs intact. Build and load the updated backend image first:

```bash
docker build -t shopeasy-backend:local -f backend/Dockerfile backend
minikube image load --profile=shopeasy shopeasy-backend:local
```

Create the PostgreSQL Secret if it does not already exist:

```bash
bash ./deploy/postgres/create-secret.sh
```

Run the first Helm upgrade with backend services disabled. Helm waits for PostgreSQL, then runs the migration Job against read-only mounts of the existing SQLite PVCs:

```bash
helm upgrade --install shopeasy ./deploy/helm/shopeasy \
  --namespace shopeasy \
  --create-namespace \
  --reuse-values \
  --set backend.enabled=false \
  --set backend.migration.enabled=true \
  --wait \
  --timeout 10m
```

If the migration fails, inspect `kubectl describe job shopeasy-postgres-sqlite-migration -n shopeasy` and the Job pod logs. Do not delete the SQLite PVCs. After the Job completes successfully, switch the backend to PostgreSQL and detach the legacy volumes:

```bash
helm upgrade shopeasy ./deploy/helm/shopeasy \
  --namespace shopeasy \
  --reuse-values \
  --set backend.enabled=true \
  --set backend.migration.enabled=false \
  --set backend.sqliteStorage.enabled=false \
  --wait \
  --timeout 10m
```

Confirm all pods are Ready and check the catalog, inventory, orders, and payments APIs before resuming writes. The migration Job prints table row counts only, not customer data. The old SQLite PVCs remain available for rollback, but any new writes made to PostgreSQL after cutover will not be present in those old files.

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

helm upgrade shopeasy ./deploy/helm/shopeasy \
  --namespace shopeasy \
  --reuse-values \
  --set newRelic.existingSecret=shopeasy-newrelic \
  --wait \
  --timeout 10m
```

The chart injects the key into all five backend services and starts each process with `newrelic-admin run-program`. The Python agent instruments FastAPI/ASGI requests and HTTPX downstream calls, propagating distributed trace context between services. Each service appears as a separate New Relic APM entity; a missing configured Secret or key fails the pod instead of silently disabling reporting. Agent startup and error logs are written to container stdout.
The shared agent config intentionally leaves `license_key` and `app_name` unset so the deployment-specific environment variables can supply the key and distinct service names.

To configure the app and create a private APM dashboard in one step, run from the repository root:

```bash
./deploy/newrelic/configure.sh
```

The script prompts for the account ID, US/EU region, ingest license key, and NerdGraph User API key. Secret prompts are hidden. It stores only the ingest key in the `shopeasy-newrelic` Kubernetes Secret; the User API key is used in memory to create the dashboard and is not persisted. Do not pass either key on the command line or commit it. The dashboard includes request rate, response-time percentiles, transaction errors, HTTP response codes, and slow gateway transactions. It is private to the configured account.

If the private dashboard already exists, enable APM without creating another dashboard or entering a User API key:

```bash
NEW_RELIC_SKIP_DASHBOARD=1 ./deploy/newrelic/configure.sh
```

This still prompts for the ingest license key with hidden input and configures the five backend services.
Each run restarts the backend deployments so updated Secret values are picked up by the agents. It checks recent agent logs and fails with an explicit message if New Relic rejects the ingest license key.

To request deletion of the old ShopEasy APM entities, run from the repository root:

```bash
python3 deploy/newrelic/delete_old_entities.py
```

The script lists the eight old ShopEasy entities, requires you to type `DELETE`, and prompts for a New Relic User API key with hidden input. It does not store the key. Set `NEW_RELIC_REGION=EU` if your New Relic account uses the EU region.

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

The chart includes resource requests/limits, startup/readiness/liveness probes, non-root backend and frontend containers, a disabled service-account token mount, PostgreSQL persistence, and retained SQLite migration PVCs. It remains a local/demo deployment: authentication, durable shared scenario-attempt storage, production-grade PostgreSQL backups/high availability, real payment processing, and cluster-specific ingress/network policies must be provided before public production use.

## JMeter read-only load test

The [ShopEasy JMeter plan](../../tests/performance/shopeasy-readonly.jmx) exercises the storefront and the health, catalog, inventory, orders, and payments APIs. It is read-only: it does not create orders or change inventory. Defaults are 3 virtual users, a 5-second ramp-up, a 30-second run, and 500–750 ms of think time between requests.

With Java and Apache JMeter 5.6.3 installed, run from the repository root:

```bash
tests/performance/run.sh
```

The script writes a JTL results file and HTML dashboard under `tests/performance/results/`. Override the target or load with environment variables, for example:

```bash
JMETER_HOST=192.168.49.2 \
JMETER_PORT=30080 \
JMETER_THREADS=5 \
JMETER_RAMPUP=10 \
JMETER_DURATION=60 \
tests/performance/run.sh
```

Use the host and port printed by `minikube service shopeasy-frontend --namespace shopeasy --url` if your Minikube address differs. This baseline is intended for local smoke/load checks, not capacity certification.
