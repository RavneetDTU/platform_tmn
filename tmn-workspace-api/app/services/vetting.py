from __future__ import annotations

import json
import logging
import uuid
import urllib.error
import urllib.request
from typing import List

from app.config import settings

logger = logging.getLogger("tmn")


class VettingDeliveryError(Exception):
    pass


def deliver_jsonl(lines: List[dict]) -> str:
    """POST a JSONL batch. When VETTING_API_URL is unset, return a local id."""
    count = len(lines)
    url = (settings.vetting_api_url or "").strip()
    if not url:
        batch_id = "fake-{0}".format(uuid.uuid4())
        logger.info("vetting local batch_id=%s count=%s", batch_id, count)
        return batch_id

    body = "\n".join(json.dumps(line, ensure_ascii=False) for line in lines).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/x-ndjson"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            status = getattr(response, "status", 200)
            raw = response.read()
    except urllib.error.HTTPError as exc:
        logger.info("vetting delivery failed status=%s count=%s", exc.code, count)
        raise VettingDeliveryError("Vetting platform rejected the batch")
    except urllib.error.URLError:
        logger.info("vetting delivery failed count=%s", count)
        raise VettingDeliveryError("Vetting platform is unreachable")

    batch_id = ""
    if raw:
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            payload = {}
        if isinstance(payload, dict):
            batch_id = str(payload.get("batch_id") or payload.get("id") or "")
    if not batch_id:
        batch_id = "remote-{0}".format(uuid.uuid4())
    logger.info("vetting delivered batch_id=%s count=%s status=%s", batch_id, count, status)
    return batch_id
