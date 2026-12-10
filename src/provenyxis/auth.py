from __future__ import annotations

import json
import os

from fastapi import HTTPException, Request


def access_policy(request: Request, requested: str = "public") -> str:
    """Derive access from a configured credential-to-role map.

    ``x-provenyxis-role`` is intentionally ignored. In local development, the
    optional ``PROVENYXIS_IDENTITIES`` JSON object maps API keys to server-owned
    identities, for example ``{"dev-key": {"role": "admin"}}``. The
    values are configuration, not client assertions.
    """
    configured = os.getenv("PROVENYXIS_API_KEY")
    if not configured:
        return "public"
    if request.headers.get("x-provenyxis-api-key") != configured:
        if requested != "public":
            raise HTTPException(403, "authenticated access is required")
        return "public"
    identities_raw = os.getenv("PROVENYXIS_IDENTITIES")
    if identities_raw:
        try:
            identities = json.loads(identities_raw)
        except json.JSONDecodeError as exc:
            raise HTTPException(503, "server identity configuration is invalid") from exc
        identity = identities.get(configured)
        if not isinstance(identity, dict):
            raise HTTPException(403, "credential is not mapped to an identity")
        role = identity.get("role", "reader")
    else:
        role = "reader"
    if role not in {"reader", "finance", "legal", "admin"}:
        raise HTTPException(403, "unsupported access role")
    policy = {"reader": "public", "finance": "finance", "legal": "legal", "admin": "restricted"}[role]
    if requested not in {"public", policy}:
        raise HTTPException(403, "identity is not authorized for this policy")
    return policy
