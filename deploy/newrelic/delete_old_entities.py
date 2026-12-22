#!/usr/bin/env python3
import getpass
import json
import os
import sys
import urllib.error
import urllib.request


OLD_ENTITIES = {
    "ShopEasy-catalog": "ODYyOTUwMnxBUE18QVBQTElDQVRJT058MTM0MTUzOTc5Nw",
    "ShopEasy-gateway": "ODYyOTUwMnxBUE18QVBQTElDQVRJT058MTM0MjI3MzkyMA",
    "ShopEasy-inventory": "ODYyOTUwMnxBUE18QVBQTElDQVRJT058MTM0MTUzNTU5OA",
    "ShopEasy-notification": "ODYyOTUwMnxBUE18QVBQTElDQVRJT058MTM0MTQ1MjEzMg",
    "ShopEasy-order": "ODYyOTUwMnxBUE18QVBQTElDQVRJT058MTM0MTUzODY5MA",
    "ShopEasy-payment": "ODYyOTUwMnxBUE18QVBQTElDQVRJT058MTM0MTU0ODUzMg",
    "ShopEasy-user": "ODYyOTUwMnxBUE18QVBQTElDQVRJT058MTM0MTU0MTQ0NA",
    "ShopEasy-analytics": "ODYyOTUwMnxBUE18QVBQTElDQVRJT058MTM0MTU2MzgwNA",
}


def build_mutation() -> str:
    fields = []
    for index, guid in enumerate(OLD_ENTITIES.values()):
        fields.append(
            f'  entity{index}: entityDelete(guid: "{guid}") {{ '
            "errors { type message } }"
        )
    return "mutation DeleteOldShopEasyEntities {\n" + "\n".join(fields) + "\n}"


def main() -> int:
    region = os.environ.get("NEW_RELIC_REGION", "US").upper()
    endpoints = {
        "US": "https://api.newrelic.com/graphql",
        "EU": "https://api.eu.newrelic.com/graphql",
    }
    endpoint = endpoints.get(region)
    if not endpoint:
        print("NEW_RELIC_REGION must be US or EU.", file=sys.stderr)
        return 2

    print("This will request deletion of these old ShopEasy APM entities:")
    for name in OLD_ENTITIES:
        print(f"  - {name}")
    if input('Type DELETE to continue: ') != "DELETE":
        print("Cancelled; no deletion request was sent.")
        return 1

    api_key = getpass.getpass("New Relic User API key (input hidden): ")
    if not api_key:
        print("No API key entered; no deletion request was sent.", file=sys.stderr)
        return 2

    request = urllib.request.Request(
        endpoint,
        data=json.dumps({"query": build_mutation()}).encode(),
        headers={"Content-Type": "application/json", "API-Key": api_key},
        method="POST",
    )
    del api_key

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.loads(response.read())
    except urllib.error.HTTPError as error:
        print(
            f"New Relic returned HTTP {error.code}; check the User API key and region.",
            file=sys.stderr,
        )
        return 1
    except urllib.error.URLError as error:
        print(f"Could not reach New Relic NerdGraph: {error.reason}", file=sys.stderr)
        return 1

    if result.get("errors"):
        for error in result["errors"]:
            print(f"NerdGraph error: {error.get('message', 'Request failed')}", file=sys.stderr)
        return 1

    mutation_results = result.get("data") or {}
    failed = False
    for index, name in enumerate(OLD_ENTITIES):
        deletion = mutation_results.get(f"entity{index}")
        if deletion is None:
            failed = True
            print(f"{name}: no deletion result returned", file=sys.stderr)
            continue
        errors = deletion.get("errors") or []
        if errors:
            failed = True
            details = "; ".join(
                error.get("message", error.get("type", "Deletion failed"))
                for error in errors
            )
            print(f"{name}: {details}")
        else:
            print(f"{name}: deletion request accepted")

    if failed:
        return 1
    print("Refresh APM & Services to check the entity list.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
