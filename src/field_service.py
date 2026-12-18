"""Field-service follow-up flow backed by Infrai email and DNS REST calls."""

import json
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen


base_url="https://api.infrai.cc/v1"


class InfraiError(RuntimeError):
    def __init__(self, error: Any, status: int):
        super().__init__(str(error))
        self.error = error
        self.status = status


class InfraiClient:
    def __init__(self, key: str | None = None, opener=urlopen):
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.opener = opener

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None,
                query: dict[str, str] | None = None, write: bool = False) -> Any:
        url = base_url + path
        if query:
            url += "?" + urlencode(query)
        headers = {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"}
        if write:
            headers["Idempotency-Key"] = str(uuid.uuid4())
        body = json.dumps(payload).encode() if payload is not None else None
        for attempt in range(3):
            response = self.opener(Request(url, data=body, headers=headers, method=method))
            status = getattr(response, "status", 200)
            envelope = json.loads(response.read().decode())
            if status == 429:
                delay = int(getattr(response, "headers", {}).get("Retry-After", 2 ** attempt))
                time.sleep(delay)
                continue
            if not envelope.get("ok"):
                raise InfraiError(envelope.get("error"), status)
            return envelope.get("data")
        raise InfraiError({"message": "request retry limit reached"}, 429)


@dataclass(frozen=True)
class WorkOrder:
    order_id: str
    customer_email: str
    photo_urls: tuple[str, ...]
    dispatch_status: str
    technician_note: str


def follow_up_needed(order: WorkOrder) -> bool:
    """A completed visit with evidence and a note gets a customer follow-up."""
    return order.dispatch_status == "completed" and bool(order.photo_urls) and bool(order.technician_note.strip())


def onboard_sending_domain(client: InfraiClient, domain: str) -> dict[str, Any]:
    zone = client.request("POST", "/dns/domain/add", {"domain": domain}, write=True)
    zone_id = zone["zone_id"]
    records = [
        {"zone_id": zone_id, "record_type": "TXT", "name": "@", "content": "v=spf1 include:spf.infrai.cc ~all", "ttl": 300},
        {"zone_id": zone_id, "record_type": "TXT", "name": "_dmarc", "content": "v=DMARC1; p=none", "ttl": 300},
        {"zone_id": zone_id, "record_type": "CNAME", "name": "infrai._domainkey", "content": "dkim.infrai.cc", "ttl": 300},
    ]
    for record in records:
        client.request("PUT", "/dns/record/upsert", record, write=True)
    client.request("POST", "/email/domain/rotate_dkim/" + domain, {}, write=True)
    verification = client.request("POST", "/email/domain/verify", {"domain": domain}, write=True)
    return {"zone_id": zone_id, "verification": verification}


def send_follow_up(client: InfraiClient, order: WorkOrder) -> Any:
    if not follow_up_needed(order):
        return {"sent": False, "reason": "follow-up criteria not met"}
    return client.request("POST", "/email/send", {
        "to": order.customer_email,
        "subject": f"Visit notes for work order {order.order_id}",
        "body": f"Your technician completed the visit. Notes: {order.technician_note}",
    }, write=True)
