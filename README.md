# ShopEasy

ShopEasy is a React storefront backed by a microservices application. Docker Compose runs a web frontend, API gateway, and independent catalog, inventory, orders, and payments services. Each data-owning service has its own SQLite database and persistent Docker volume.

> **Demo payments:** the payment service simulates authorization and intentionally does not collect card numbers or contact a payment provider. This is not a production payment processor.
>
> **Before public deployment:** this sample has no user authentication or authorization. Add access control, secrets management, production payment integration, and operational data/privacy protections before exposing store or customer records.
>
> The service databases are isolated SQLite files for a runnable example. Replace them with managed, service-owned production databases and migrations before scaling or deploying for real customers.

## Run the application on Minikube

Requirements: Docker Engine, Minikube, kubectl, and Helm 3.

```bash
./deploy.sh
```

The script builds both images, starts the `shopeasy` Minikube profile, loads the images into the cluster, deploys the Helm chart, and waits for all six workloads. It prints the storefront URL when deployment is ready. The frontend proxies `/api` to the internal gateway; its `/api/health` endpoint reports the status of all backend services.

Each SQLite-backed service has its own persistent volume claim. Stopping Minikube preserves the data; deleting the `shopeasy` profile removes the cluster and its data. If Docker requires sudo, the script uses the root-owned Minikube profile without changing Docker-group membership.

## Kubernetes deployment

The separate Helm chart and Minikube build/deploy instructions are in [deploy/helm/README.md](./deploy/helm/README.md). It deploys the frontend and all five backend services with internal backend Services, health probes, and separate persistent volumes for each SQLite database.

To run tests locally, install the Python dependencies and execute:

```bash
cd backend
python -m pip install -r requirements.txt
python -m unittest -v
```

The integration tests use in-process ASGI transports to exercise the API gateway and each service without Docker.

## Service boundaries

| Component | Responsibility | Internal API |
| --- | --- | --- |
| Frontend | React catalog, bag, checkout, and operations views | Nginx proxies `/api` |
| API gateway | Stable browser API, downstream aggregation, checkout coordination | `/api/*` |
| Catalog | Product descriptions, categories, and prices | `GET/POST /products` |
| Inventory | Available/reserved stock and checkout reservations | `/inventory`, `/reservations` |
| Orders | Order and line-item records and order state | `/orders` |
| Payments | Payment records and simulated authorization/void | `/payments` |

The browser-facing API includes `GET/POST /api/catalog`, `GET /api/inventory`, `GET /api/orders`, `POST /api/orders`, and `GET /api/payments`. The gateway composes catalog and inventory data for the UI.

Checkout is a small saga: the gateway reads product prices, reserves stock, creates the order, asks the payment service to authorize or record the payment, updates the order, and commits the reservation. Failed downstream steps trigger compensating actions to release stock and mark the order/payment as failed or voided. This is not a distributed ACID transaction; monitor and reconcile failed compensations.

The SRE practice scenarios remain available from the gateway at `/api/scenarios` and `/api/attempts`.

## Source layout

```text
.
├── backend/
│   ├── services/
│   │   ├── api_gateway/
│   │   │   ├── api/              # Browser-facing endpoints by resource
│   │   │   ├── clients/          # Downstream HTTP client
│   │   │   ├── scenarios/
│   │   │   │   ├── api/          # Scenario HTTP routes
│   │   │   │   ├── data/         # Scenario definitions
│   │   │   │   ├── models/       # Attempt domain model
│   │   │   │   ├── repositories/ # Attempt storage
│   │   │   │   ├── schemas/      # Scenario request schemas
│   │   │   │   └── services/     # Scenario behavior and scoring
│   │   │   ├── schemas/          # Gateway request models
│   │   │   ├── services/         # Checkout orchestration and compensation
│   │   │   ├── main.py           # Gateway app, CORS, HTTP client lifecycle
│   │   │   └── routes.py         # Gateway router composition
│   │   ├── catalog/
│   │   │   ├── api/
│   │   │   ├── db/               # Schema bootstrap and seed data
│   │   │   ├── repositories/
│   │   │   ├── schemas/
│   │   │   └── main.py
│   │   ├── inventory/            # Same API / db / repositories / schemas / main layout
│   │   ├── orders/               # Same API / db / repositories / schemas / main layout
│   │   ├── payments/             # Same API / db / repositories / schemas / main layout
│   │   └── shared/
│   │       ├── core/             # Shared FastAPI app factory
│   │       ├── db/               # SQLite connection and path helpers
│   │       ├── middleware/       # Request ID correlation middleware
│   │       └── config.py         # Environment-backed settings
│   ├── tests/                    # Gateway-to-service integration tests
│   ├── Dockerfile
│   ├── docker-entrypoint.sh
│   ├── newrelic.ini
│   └── requirements.txt
├── deploy/
│   └── helm/shopeasy/             # Helm chart and Minikube deployment guide
├── frontend/
│   ├── src/
│   │   ├── app/                  # Application state, shell, global styles
│   │   ├── features/             # Catalog, checkout, orders, inventory, payments
│   │   ├── shared/               # API client, reusable UI, formatting helpers
│   │   └── main.jsx
│   ├── Dockerfile
│   ├── index.html
│   ├── nginx.conf
│   ├── package.json
│   └── vite.config.js
├── docker-compose.yml
├── .env.example
└── README.md
```

Each backend service has its own FastAPI entrypoint, schemas, repository package, database bootstrap, and SQLite file. HTTP concerns stay in `api/`; gateway orchestration and downstream calls stay in `services/` and `clients/`. Shared configuration, app setup, database connections, and request ID middleware live under `services/shared/`. The API gateway is the only public service boundary; service-to-service traffic stays on the Compose network. Frontend page code is grouped by domain feature, with cross-cutting browser code kept under `shared`.

The SQLite `db/bootstrap.py` modules initialize demo schemas and seed data at service startup. They are not a production migration system; use versioned migrations and managed, service-owned databases before a real production deployment. SRE practice attempts currently use process-local storage, so they are lost on restart and are not shared by gateway replicas; replace that repository with durable shared storage before scaling it. The gateway assigns or preserves `X-Request-ID`, returns it to the caller, propagates it to downstream services, and records it on each New Relic transaction as `request_id`. New Relic's `traceparent`/`tracestate` propagation remains responsible for distributed trace context.

## New Relic APM and distributed tracing

When `NEW_RELIC_LICENSE_KEY` is non-empty, the backend entrypoint starts each service through `newrelic-admin run-program`; with no key, it starts plain Uvicorn and avoids failed agent requests. The New Relic Python agent instruments FastAPI/ASGI and the gateway's HTTPX client; the shared `backend/newrelic.ini` enables distributed tracing and span events. Configure a New Relic ingest license key in the deployment secret store or `.env` as `NEW_RELIC_LICENSE_KEY`; never commit the real key. Each service has a distinct New Relic application name, configurable through the `NEW_RELIC_*_APP_NAME` variables in `.env`. Agent startup and error logs are sent to container stdout.

To connect browser activity to backend traces, create a New Relic Browser application and install the Browser agent snippet generated for that application into `frontend/index.html`, before the Vite module script. Use the same New Relic account for Browser and all APM services. With the Browser agent installed, inspect a checkout trace in **APM & Services → Distributed tracing** to follow browser → API gateway → catalog/inventory/orders/payments requests. Internal service calls use HTTPX, which is instrumented by the Python agent. To find a trace by request ID, query `FROM Transaction SELECT timestamp, appName, name, duration, httpResponseCode WHERE request_id = 'your-request-id' SINCE 1 hour ago`. Keep service traffic inside the Compose network; only the frontend and gateway host ports are published by default.

For a non-local deployment, set `SHOPEASY_CORS_ORIGINS` to the exact public frontend origin, and set `WEB_PORT` / `API_PORT` as needed. Internal service URLs are configurable with `CATALOG_URL`, `INVENTORY_URL`, `ORDERS_URL`, and `PAYMENTS_URL`; gateway HTTP timeouts are configurable in seconds with `SERVICE_REQUEST_TIMEOUT` and `SERVICE_CONNECT_TIMEOUT`. `DATA_DIR` changes the directory for the service-owned SQLite files.

## Running a service outside Compose

Install `backend/requirements.txt`, then run each service in its own terminal:

```bash
cd backend
uvicorn services.catalog.main:app --port 8001
```

```bash
cd backend
uvicorn services.inventory.main:app --port 8002
```

```bash
cd backend
uvicorn services.orders.main:app --port 8003
```

```bash
cd backend
uvicorn services.payments.main:app --port 8004
```

Run the gateway in another terminal with `cd backend && uvicorn services.api_gateway.main:app --port 8000`. For local agent telemetry, set `NEW_RELIC_LICENSE_KEY` before launching services and prefix each `uvicorn` command with `newrelic-admin run-program`. The services use separate SQLite files under `backend/data` by default; set `DATA_DIR` to a writable directory to change this. Point `CATALOG_URL`, `INVENTORY_URL`, `ORDERS_URL`, and `PAYMENTS_URL` to those local ports before starting the gateway. Start the frontend with `cd frontend && npm install && npm run dev`; Vite proxies `/api` to the local gateway.
