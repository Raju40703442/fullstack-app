from typing import Any

SCENARIOS: list[dict[str, Any]] = [
    {
        "id": "checkout-latency",
        "title": "Checkout is slowing down",
        "category": "Performance",
        "severity": "SEV-2",
        "duration": "8 min",
        "difficulty": "Intermediate",
        "summary": "Checkout p95 latency has climbed above the SLO and customers are abandoning carts.",
        "brief": "A new pricing query shipped 20 minutes ago. Checkout latency is climbing, but the rest of the storefront looks healthy. Your job is to find the blast radius, mitigate safely, and prove recovery.",
        "symptoms": [
            "Checkout p95 latency is 4.8s (SLO: under 1.5s)",
            "Cart abandonment is up 18% over the last 15 minutes",
            "The latest pricing-service release started 20 minutes ago",
        ],
        "metrics": [
            {"key": "latency", "label": "Checkout p95", "value": 4.8, "unit": "s", "lower_is_better": True, "precision": 1},
            {"key": "errors", "label": "Checkout errors", "value": 5.2, "unit": "%", "lower_is_better": True, "precision": 1},
            {"key": "conversion", "label": "Conversion", "value": 2.1, "unit": "%", "lower_is_better": False, "precision": 1},
        ],
        "phases": [
            {
                "title": "Triage the signal",
                "prompt": "Where do you look first to narrow down the impact?",
                "options": [
                    {"id": "trace", "label": "Compare distributed traces by service and correlate them with the release timeline", "score": 2, "feedback": "Good call. The traces isolate the delay to pricing-service and the release timeline gives you a strong change correlation."},
                    {"id": "restart", "label": "Restart every checkout and pricing instance to clear possible stuck workers", "score": 0, "feedback": "That increases blast radius and erases useful evidence. Start with traces and a change comparison before touching healthy instances."},
                    {"id": "db", "label": "Check database saturation and query timings for the checkout path", "score": 1, "feedback": "A useful signal to check, but first compare traces across the request path so you can target the slow dependency."},
                ],
            },
            {
                "title": "Mitigate safely",
                "prompt": "Traces show a slow pricing query introduced in the latest release. What is your safest next move?",
                "options": [
                    {"id": "rollback", "label": "Roll back the pricing-service release and watch error and latency rates", "score": 2, "feedback": "A targeted rollback addresses the likely cause while keeping the rest of checkout stable. You also have clear metrics to watch."},
                    {"id": "scale", "label": "Double the checkout fleet and raise request timeouts", "score": 0, "feedback": "More workers and longer timeouts can amplify database pressure and tie up resources. Prefer reversing the correlated change."},
                    {"id": "cache", "label": "Increase the pricing cache TTL without checking freshness requirements", "score": 1, "feedback": "Caching might reduce load, but an unreviewed TTL can serve stale prices. The correlated release is the lower-risk rollback target."},
                ],
            },
            {
                "title": "Verify recovery",
                "prompt": "Latency is falling after rollback. How do you confirm the incident is actually over?",
                "options": [
                    {"id": "slo", "label": "Check latency and error SLOs, checkout conversion, and a representative end-to-end purchase", "score": 2, "feedback": "Exactly. Service health and customer impact both matter; keep watching through a representative traffic window."},
                    {"id": "close", "label": "Close the incident as soon as one latency datapoint looks normal", "score": 0, "feedback": "One datapoint can be noise. Verify sustained SLO recovery and customer-facing checkout behavior first."},
                    {"id": "announce", "label": "Post that the issue is fixed, then check dashboards later", "score": 0, "feedback": "Wait for evidence before declaring recovery. Keep stakeholders updated with the current status, not an unverified resolution."},
                ],
            },
        ],
    },
    {
        "id": "inventory-drift",
        "title": "Inventory numbers don't match",
        "category": "Data integrity",
        "severity": "SEV-2",
        "duration": "10 min",
        "difficulty": "Intermediate",
        "summary": "Some shoppers can purchase items that the warehouse has already sold out.",
        "brief": "A burst of order events has created a growing lag between the order stream and the inventory read model. Customers are seeing stale stock counts, and support reports a handful of oversold items.",
        "symptoms": [
            "Inventory projection lag is 11 minutes (target: under 60 seconds)",
            "Oversell reports are concentrated in two popular products",
            "Order event throughput is normal, but consumer lag is rising",
        ],
        "metrics": [
            {"key": "lag", "label": "Projection lag", "value": 11, "unit": "min", "lower_is_better": True, "precision": 0},
            {"key": "oversell", "label": "Oversell rate", "value": 1.8, "unit": "%", "lower_is_better": True, "precision": 1},
            {"key": "consumer", "label": "Consumer health", "value": 61, "unit": "%", "lower_is_better": False, "precision": 0},
        ],
        "phases": [
            {
                "title": "Establish scope",
                "prompt": "What evidence best distinguishes a delayed projection from lost order events?",
                "options": [
                    {"id": "offsets", "label": "Compare broker offsets, consumer lag, and projection timestamps for affected SKUs", "score": 2, "feedback": "This checks whether events are still present and being processed, while scoping the customer impact to affected SKUs."},
                    {"id": "replay", "label": "Replay the entire order topic immediately to rebuild every projection", "score": 0, "feedback": "A blind replay can duplicate side effects and overload consumers. Establish offset and idempotency state first."},
                    {"id": "db", "label": "Increase database connection limits and assume writes are backing up", "score": 0, "feedback": "The signal points to consumer lag. Changing database limits without evidence can create a second incident."},
                ],
            },
            {
                "title": "Protect customers",
                "prompt": "You confirm events are intact, but two SKUs have stale availability. What do you do while the queue catches up?",
                "options": [
                    {"id": "guard", "label": "Temporarily reserve or hide only affected SKUs and alert support about known orders", "score": 2, "feedback": "A scoped safeguard reduces new oversells while preserving healthy catalog availability."},
                    {"id": "disable", "label": "Disable all purchasing across the store until the projection is current", "score": 0, "feedback": "That is unnecessarily broad. Limit customer impact to the affected products with a reversible guard."},
                    {"id": "ignore", "label": "Leave stock counts as-is because the source events are safe", "score": 0, "feedback": "Intact events are reassuring, but stale availability can still create new oversells. Protect the affected SKUs."},
                ],
            },
            {
                "title": "Recover and reconcile",
                "prompt": "Consumer lag is falling. What completes the recovery?",
                "options": [
                    {"id": "reconcile", "label": "Verify lag is within target, reconcile affected SKU counts against the source of truth, then remove the guard", "score": 2, "feedback": "That validates both freshness and correctness before restoring normal purchasing."},
                    {"id": "remove", "label": "Remove the guard as soon as the queue starts moving", "score": 0, "feedback": "A moving queue is not proof of current, correct inventory. Wait for the lag target and reconcile affected SKUs."},
                    {"id": "replay", "label": "Replay all events again to be certain nothing was missed", "score": 0, "feedback": "A second replay risks duplicate effects. Use offsets and source-of-truth reconciliation to verify completeness."},
                ],
            },
        ],
    },
    {
        "id": "search-outage",
        "title": "Search returns empty results",
        "category": "Availability",
        "severity": "SEV-1",
        "duration": "7 min",
        "difficulty": "Beginner",
        "summary": "Search appears available, but customers are getting no results for every query.",
        "brief": "The search API is returning HTTP 200 responses, but the result count has dropped sharply. The catalog page still works. A search-index rollout completed shortly before the drop.",
        "symptoms": [
            "Search zero-result rate is 74% (baseline: 3%)",
            "Search API availability remains above 99%",
            "Catalog and product detail pages are unaffected",
        ],
        "metrics": [
            {"key": "zero", "label": "Zero-result rate", "value": 74, "unit": "%", "lower_is_better": True, "precision": 0},
            {"key": "availability", "label": "Search availability", "value": 99.4, "unit": "%", "lower_is_better": False, "precision": 1},
            {"key": "coverage", "label": "Index coverage", "value": 28, "unit": "%", "lower_is_better": False, "precision": 0},
        ],
        "phases": [
            {
                "title": "Diagnose the symptom",
                "prompt": "Availability looks healthy. Which signal helps explain why search is still broken?",
                "options": [
                    {"id": "coverage", "label": "Compare index document count and coverage with the previous healthy version", "score": 2, "feedback": "Great distinction: a successful API response can still serve an incomplete or empty index."},
                    {"id": "restart", "label": "Restart all search API pods because the endpoint may be stuck", "score": 0, "feedback": "The API is responding. Check the index contents and rollout correlation before restarting healthy pods."},
                    {"id": "dns", "label": "Investigate DNS resolution across all storefront services", "score": 0, "feedback": "The symptom is isolated to search results while other pages work. Start with search index health and recent changes."},
                ],
            },
            {
                "title": "Restore service",
                "prompt": "The rollout published an index with only a fraction of expected documents. How do you mitigate?",
                "options": [
                    {"id": "alias", "label": "Move the search alias back to the last known-good index, then inspect the failed build", "score": 2, "feedback": "Switching the alias is a fast, reversible mitigation that restores known-good search data."},
                    {"id": "rebuild", "label": "Start multiple full index rebuilds at once to race toward a complete index", "score": 0, "feedback": "Concurrent rebuilds can intensify load and make the alias state unclear. Restore the last known-good index first."},
                    {"id": "empty", "label": "Keep serving the partial index and wait for customers to report more queries", "score": 0, "feedback": "The zero-result rate already shows broad customer impact. Use the known-good index to restore results quickly."},
                ],
            },
            {
                "title": "Confirm and communicate",
                "prompt": "Search results are back. What should happen before the incident is resolved?",
                "options": [
                    {"id": "queries", "label": "Run representative queries, confirm coverage and zero-result rate, and communicate the restored state", "score": 2, "feedback": "You verified both the technical signal and customer-visible behavior, and closed the communication loop."},
                    {"id": "http", "label": "Confirm the API still returns HTTP 200 and close the incident", "score": 0, "feedback": "HTTP 200 was part of the original failure. Validate result quality and index coverage too."},
                    {"id": "delete", "label": "Delete the failed index and all older versions to prevent confusion", "score": 0, "feedback": "Keep rollback options and evidence until the failed build is understood. Avoid destructive cleanup during recovery."},
                ],
            },
        ],
    },
    {
        "id": "payment-errors",
        "title": "Payment authorization failures",
        "category": "Dependencies",
        "severity": "SEV-1",
        "duration": "9 min",
        "difficulty": "Advanced",
        "summary": "A payment provider is timing out and failed checkouts are increasing.",
        "brief": "The primary payment provider is returning intermittent timeouts. Some requests may have reached the provider even when the response did not. Avoid creating duplicate charges while restoring checkout.",
        "symptoms": [
            "Payment authorization failures are at 12% (baseline: below 1%)",
            "Provider timeout rate is elevated in one region",
            "Retry volume is increasing and some outcomes are ambiguous",
        ],
        "metrics": [
            {"key": "failures", "label": "Authorization failures", "value": 12, "unit": "%", "lower_is_better": True, "precision": 0},
            {"key": "timeouts", "label": "Provider timeouts", "value": 8.6, "unit": "%", "lower_is_better": True, "precision": 1},
            {"key": "retries", "label": "Retry pressure", "value": 2.8, "unit": "x", "lower_is_better": True, "precision": 1},
        ],
        "phases": [
            {
                "title": "Assess dependency health",
                "prompt": "How do you distinguish provider impact from a local checkout regression?",
                "options": [
                    {"id": "region", "label": "Compare authorization outcomes by provider, region, and request ID against provider status", "score": 2, "feedback": "This isolates the dependency and helps identify requests with ambiguous outcomes."},
                    {"id": "retry", "label": "Increase retries globally until authorization success improves", "score": 0, "feedback": "More retries can amplify provider overload and duplicate ambiguous requests. First scope the failure and idempotency behavior."},
                    {"id": "deploy", "label": "Roll back the entire storefront release without checking its timeline", "score": 1, "feedback": "A rollback may be appropriate if correlated, but first compare failures by provider and region to establish the blast radius."},
                ],
            },
            {
                "title": "Limit customer impact",
                "prompt": "One provider region is degraded. Some requests timed out after submission. What is the safest mitigation?",
                "options": [
                    {"id": "idempotency", "label": "Use the approved failover for new eligible requests; reconcile ambiguous attempts by idempotency key before retrying", "score": 2, "feedback": "You avoid duplicate charges while routing eligible new traffic away from the degraded region."},
                    {"id": "retryall", "label": "Retry every timeout immediately against the same provider", "score": 0, "feedback": "A timeout does not mean the charge failed. Blind retries risk duplicate authorization and add provider load."},
                    {"id": "disable", "label": "Turn off all payment methods and leave checkout open", "score": 0, "feedback": "This blocks healthy payment paths too. Use the approved scoped failover and preserve clear customer messaging."},
                ],
            },
            {
                "title": "Verify reconciliation",
                "prompt": "The provider is recovering. How do you safely close out?",
                "options": [
                    {"id": "reconcile", "label": "Reconcile pending attempts with provider records, monitor success rates, and only then restore normal routing", "score": 2, "feedback": "Reconciliation catches delayed authorizations and prevents duplicate charges before normal routing resumes."},
                    {"id": "route", "label": "Send all traffic back to the primary provider as soon as its status page is green", "score": 0, "feedback": "A green status is not enough. Validate your own success rates and resolve pending attempts before switching back."},
                    {"id": "close", "label": "Close the incident when timeouts fall, then reconcile tomorrow", "score": 0, "feedback": "Pending payment outcomes can affect customers now. Reconcile them as part of safe recovery, not later."},
                ],
            },
        ],
    },
]
