"""Deterministic source-grounded Finance and Legal analysis."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from difflib import SequenceMatcher
from typing import Any

from .store import ProvenyxisStore

MONEY = r"(?P<amount>-?\d[\d,]*(?:\.\d{1,2})?)"


def _decimal(value: str) -> Decimal:
    try:
        return Decimal(value.replace(",", ""))
    except InvalidOperation as exc:
        raise ValueError(f"invalid monetary value: {value}") from exc


def _source(chunk: dict[str, Any]) -> dict[str, Any]:
    return {
        "document_id": chunk["document_id"],
        "version_id": chunk["version_id"],
        "chunk_id": chunk["chunk_id"],
        "source": chunk.get("source", {}),
    }


def _money_fact(chunk: dict[str, Any], label: str, patterns: tuple[str, ...]) -> dict[str, Any] | None:
    for pattern in patterns:
        match = re.search(pattern, chunk["text"], re.IGNORECASE)
        if match:
            return {"field": label, "value": str(_decimal(match.group("amount"))), **_source(chunk)}
    return None


def finance_analysis(store: ProvenyxisStore, project: str | None = None, department: str | None = None, access_policy: str = "public") -> dict[str, Any]:
    chunks = store.active_chunks(department=department, project=project, access_policy=access_policy)
    records = [{"text": chunk.text, "chunk_id": chunk.chunk_id, "document_id": chunk.document_id, "version_id": chunk.version_id, "source": chunk.source.__dict__} for chunk in chunks]
    facts: list[dict[str, Any]] = []
    invoices: list[dict[str, Any]] = []
    for chunk in records:
        for label, patterns in (
            ("budget", (rf"budget(?:\s+is|:)\s*\$?{MONEY}", rf"budget\s*[,|]\s*\$?{MONEY}")),
            ("actual", (rf"actual\s+(?:spend|expenditure)(?:\s+is|:)\s*\$?{MONEY}", rf"actual\s*[,|]\s*\$?{MONEY}")),
            ("forecast", (rf"forecast(?:\s+is|:)\s*\$?{MONEY}", rf"forecast\s*[,|]\s*\$?{MONEY}")),
        ):
            fact = _money_fact(chunk, label, patterns)
            if fact:
                facts.append(fact)
        for line in chunk["text"].splitlines():
            match = re.search(r"(?P<invoice>INV[-\w]+)\s*[|,]\s*\$?(?P<amount>[\d,]+(?:\.\d{1,2})?)\s*[|,]\s*(?P<status>[A-Za-z]+)", line, re.IGNORECASE)
            if match:
                invoices.append({"invoice_id": match.group("invoice"), "amount": str(_decimal(match.group("amount"))), "status": match.group("status").lower(), **_source(chunk)})
    by_field: dict[str, list[dict[str, Any]]] = {}
    for fact in facts:
        by_field.setdefault(fact["field"], []).append(fact)
    result: dict[str, Any] = {"project": project, "department": department, "facts": by_field, "invoices": invoices, "warnings": [], "requires_human_review": False}
    if not facts and not invoices:
        result["warnings"].append("no budget, actual, forecast, or invoice facts were found in authorized evidence")
    for field, values in by_field.items():
        if len({value["value"] for value in values}) > 1:
            result["warnings"].append(f"conflicting {field} values")
    budgets = by_field.get("budget", [])
    actuals = by_field.get("actual", [])
    if budgets and actuals and len({item["value"] for item in budgets}) == 1 and len({item["value"] for item in actuals}) == 1:
        result["variance"] = str(_decimal(actuals[0]["value"]) - _decimal(budgets[0]["value"]))
    elif budgets or actuals:
        result["warnings"].append("budget and actual values are incomplete or conflicting")
    if result["warnings"]:
        result["requires_human_review"] = True
    result["source_count"] = len({item["document_id"] for item in facts + invoices})
    return result


def legal_analysis(store: ProvenyxisStore, document_id: str, previous_version_id: str | None = None, current_version_id: str | None = None, access_policy: str = "public") -> dict[str, Any]:
    versions = store.list_versions(document_id)
    if not versions:
        raise ValueError("document not found")
    ordered = sorted(versions, key=lambda value: value["created_at"])
    current_version_id = current_version_id or ordered[-1]["version_id"]
    previous_version_id = previous_version_id or (ordered[-2]["version_id"] if len(ordered) > 1 else None)
    if not previous_version_id:
        raise ValueError("at least two document versions are required")
    previous = store.version_chunks(document_id, previous_version_id, access_policy)
    current = store.version_chunks(document_id, current_version_id, access_policy)
    if not previous or not current:
        raise ValueError("the selected versions are not both available in the authorized scope")
    previous_lines = [(line.strip(), chunk) for chunk in previous for line in chunk["text"].splitlines() if line.strip()]
    current_lines = [(line.strip(), chunk) for chunk in current for line in chunk["text"].splitlines() if line.strip()]
    matcher = SequenceMatcher(a=[line for line, _ in previous_lines], b=[line for line, _ in current_lines], autojunk=False)
    added: list[dict[str, Any]] = []
    removed: list[dict[str, Any]] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag in {"replace", "delete"}:
            removed.extend({"text": line, "version_id": previous_version_id, **_source(item)} for line, item in previous_lines[i1:i2])
        if tag in {"replace", "insert"}:
            added.extend({"text": line, "version_id": current_version_id, **_source(item)} for line, item in current_lines[j1:j2])
    return {"document_id": document_id, "previous_version_id": previous_version_id, "current_version_id": current_version_id, "added": added, "removed": removed, "changed": bool(added or removed), "interpretation": "deterministic extracted-text comparison only; legal review required", "source_references": [{"version_id": item["version_id"], "document_id": document_id, "chunk_id": item["chunk_id"], "source": item["source"]} for item in previous + current], "requires_human_review": True}
