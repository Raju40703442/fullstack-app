import json
import os
import urllib.error
import urllib.request


def create_dashboard(account_id: int, user_api_key: str, endpoint: str) -> dict:
    widgets = [
        {
            "title": "Requests per minute by service",
            "visualization": {"id": "viz.line"},
            "layout": {"column": 1, "row": 1, "width": 6, "height": 3},
            "rawConfiguration": {
                "nrqlQueries": [
                    {
                        "accountId": account_id,
                        "query": (
                            "FROM Transaction SELECT rate(count(*), 1 minute) "
                            "FACET appName SINCE 30 minutes ago TIMESERIES"
                        ),
                    }
                ]
            },
        },
        {
            "title": "Response time percentiles by service",
            "visualization": {"id": "viz.line"},
            "layout": {"column": 7, "row": 1, "width": 6, "height": 3},
            "rawConfiguration": {
                "nrqlQueries": [
                    {
                        "accountId": account_id,
                        "query": (
                            "FROM Transaction SELECT percentile(duration, 50, 95, 99) "
                            "FACET appName SINCE 30 minutes ago TIMESERIES"
                        ),
                    }
                ]
            },
        },
        {
            "title": "Errors by service",
            "visualization": {"id": "viz.area"},
            "layout": {"column": 1, "row": 4, "width": 6, "height": 3},
            "rawConfiguration": {
                "nrqlQueries": [
                    {
                        "accountId": account_id,
                        "query": (
                            "FROM TransactionError SELECT count(*) "
                            "FACET appName SINCE 30 minutes ago TIMESERIES"
                        ),
                    }
                ]
            },
        },
        {
            "title": "HTTP response codes",
            "visualization": {"id": "viz.bar"},
            "layout": {"column": 7, "row": 4, "width": 6, "height": 3},
            "rawConfiguration": {
                "nrqlQueries": [
                    {
                        "accountId": account_id,
                        "query": (
                            "FROM Transaction SELECT count(*) "
                            "FACET httpResponseCode SINCE 30 minutes ago TIMESERIES"
                        ),
                    }
                ]
            },
        },
        {
            "title": "Slowest gateway transactions (p95)",
            "visualization": {"id": "viz.table"},
            "layout": {"column": 1, "row": 7, "width": 12, "height": 3},
            "rawConfiguration": {
                "nrqlQueries": [
                    {
                        "accountId": account_id,
                        "query": (
                            "FROM Transaction SELECT percentile(duration, 95) "
                            "FACET name LIMIT 10 SINCE 30 minutes ago"
                        ),
                    }
                ]
            },
        },
    ]
    dashboard = {
        "name": "ShopEasy APM Overview",
        "description": (
            "Request volume, latency, errors, and HTTP response codes for ShopEasy services."
        ),
        "permissions": "PRIVATE",
        "pages": [{"name": "Application", "widgets": widgets}],
    }
    mutation = """
        mutation CreateShopEasyDashboard($accountId: Int!, $dashboard: DashboardInput!) {
          dashboardCreate(accountId: $accountId, dashboard: $dashboard) {
            entityResult {
              guid
              name
            }
            errors {
              description
            }
          }
        }
    """
    body = json.dumps(
        {
            "query": mutation,
            "variables": {"accountId": account_id, "dashboard": dashboard},
        }
    ).encode()
    request = urllib.request.Request(
        endpoint,
        data=body,
        headers={
            "Content-Type": "application/json",
            "API-Key": user_api_key,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.loads(response.read())
    except urllib.error.HTTPError as error:
        raise RuntimeError(
            f"New Relic NerdGraph returned HTTP {error.code}; check region and User API key."
        ) from None
    except urllib.error.URLError as error:
        raise RuntimeError(f"Could not reach New Relic NerdGraph: {error.reason}") from None

    if result.get("errors"):
        messages = "; ".join(error.get("message", "GraphQL request failed") for error in result["errors"])
        raise RuntimeError(f"New Relic NerdGraph rejected the dashboard request: {messages}")

    created = result.get("data", {}).get("dashboardCreate", {})
    if created.get("errors"):
        messages = "; ".join(
            error.get("description", "Dashboard creation failed")
            for error in created["errors"]
        )
        raise RuntimeError(f"New Relic could not create the dashboard: {messages}")

    entity = created.get("entityResult")
    if not entity or not entity.get("guid"):
        raise RuntimeError("New Relic returned no dashboard GUID.")
    return entity


def main() -> None:
    account_id = os.environ.get("NEW_RELIC_ACCOUNT_ID", "")
    user_api_key = os.environ.get("NEW_RELIC_USER_API_KEY", "")
    endpoint = os.environ.get("NEW_RELIC_GRAPHQL_URL", "")
    if not account_id.isdigit() or not user_api_key or not endpoint:
        raise SystemExit("New Relic account ID, User API key, and region are required.")

    entity = create_dashboard(int(account_id), user_api_key, endpoint)
    print(f"Created New Relic dashboard: {entity['name']} (GUID: {entity['guid']})")


if __name__ == "__main__":
    main()
