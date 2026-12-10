"""A real ains_brain.AinsBrain over a fake HTTP layer (httpx2.MockTransport): no network, no key."""

from __future__ import annotations

import json

import httpx2
from ains_brain import AinsBrain

BASE = "https://api.example.test"
ANSWERS = {
    ("POST", "/v1/memories"): {"user_id": "u-1", "already_stored": False, "facts": [{"id": "fact_1", "fact": "Lives in Tokyo"}],
                               "superseded": [], "units": 5},
    ("POST", "/v1/recall"): {"user_id": "u-1", "facts": [{"id": "fact_1", "fact": "Lives in Tokyo", "said_at": "2026-04-01T09:00:00Z",
                                                          "source_text": "I moved to Tokyo."}], "units": 3},
    ("POST", "/v1/corrections"): {"user_id": "u-1", "fact_id": "fact_1", "fact": "Lives in Tokyo", "kind": "never_true",
                                  "at": "2026-12-10T00:00:00Z"},
    ("GET", "/v1/users/u-1/history"): {"user_id": "u-1", "fact_id": "fact_1", "changes": [{"kind": "recorded"}]},
}


def fake_brain() -> tuple[AinsBrain, list[dict]]:
    seen: list[dict] = []

    def handler(req: httpx2.Request) -> httpx2.Response:
        raw = req.content
        seen.append({
            "method": req.method,
            "path": req.url.path,
            "query": dict(req.url.params),
            "auth": req.headers.get("authorization"),
            "idem": req.headers.get("idempotency-key"),
            "as_user": req.headers.get("ains-as-user"),
            "body": json.loads(raw) if raw else None,
        })
        answer = ANSWERS.get((req.method, req.url.path))
        if answer is None:
            return httpx2.Response(404, json={"error": {"code": "not_found", "message": "no route"}},
                                   headers={"x-request-id": "req_test"})
        return httpx2.Response(200, json=answer, headers={"x-request-id": "req_test"})

    brain = AinsBrain(api_key="ainsb_test_fake", base_url=BASE, max_retries=0)
    brain._api.set_httpx_client(httpx2.Client(base_url=BASE, transport=httpx2.MockTransport(handler)))
    return brain, seen
