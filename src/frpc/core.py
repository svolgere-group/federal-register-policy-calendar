from __future__ import annotations

import hashlib
import json
import ssl
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import certifi

BASE = "https://www.federalregister.gov/api/v1/documents.json"
MAX = 10 * 1024 * 1024
FIELDS = (
    "document_number",
    "title",
    "type",
    "abstract",
    "publication_date",
    "comments_close_on",
    "effective_on",
    "html_url",
    "pdf_url",
    "agencies",
    "docket_ids",
    "regulation_id_numbers",
)


def canonical(data: Any) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def build_url(term: str, types: list[str], per_page: int = 50) -> str:
    if not term.strip():
        raise ValueError("term cannot be blank")
    allowed = {"PRORULE", "RULE", "NOTICE"}
    if not types or not set(types) <= allowed:
        raise ValueError("types must be PRORULE, RULE, or NOTICE")
    pairs = [
        ("conditions[term]", term),
        ("per_page", str(max(1, min(per_page, 1000)))),
        ("order", "newest"),
    ]
    pairs += [("conditions[type][]", t) for t in types]
    pairs += [("fields[]", f) for f in FIELDS]
    return BASE + "?" + urllib.parse.urlencode(pairs)


def fetch(term: str, types: list[str], per_page: int = 50) -> dict[str, Any]:
    req = urllib.request.Request(
        build_url(term, types, per_page),
        headers={"User-Agent": "federal-register-policy-calendar/0.1"},
        method="GET",
    )
    with urllib.request.urlopen(
        req, timeout=30, context=ssl.create_default_context(cafile=certifi.where())
    ) as res:
        body = res.read(MAX + 1)
    if len(body) > MAX:
        raise ValueError("response exceeds 10 MiB")
    return json.loads(body)


def save(root: Path, query_id: str, data: dict[str, Any]) -> dict[str, Any]:
    evidence = root / "evidence" / query_id
    evidence.mkdir(parents=True, exist_ok=True)
    sha = hashlib.sha256(canonical(data)).hexdigest()
    target = evidence / f"{sha}.json"
    if not target.exists():
        target.write_bytes(canonical(data) + b"\n")
    latest = root / "latest"
    latest.mkdir(parents=True, exist_ok=True)
    marker = latest / f"{query_id}.json"
    previous = json.loads(marker.read_text()) if marker.exists() else None
    current = {
        x.get("document_number"): x for x in data.get("results", []) if x.get("document_number")
    }
    old = {
        x.get("document_number"): x
        for x in (previous or {}).get("results", [])
        if x.get("document_number")
    }
    changed = sorted(
        k for k in current.keys() & old.keys() if canonical(current[k]) != canonical(old[k])
    )
    outcome = {
        "query_id": query_id,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "sha256": sha,
        "count": len(current),
        "new": sorted(current.keys() - old.keys()),
        "removed": sorted(old.keys() - current.keys()),
        "changed": changed,
    }
    marker.write_bytes(canonical(data) + b"\n")
    history = root / "observations.jsonl"
    history.parent.mkdir(parents=True, exist_ok=True)
    with history.open("a") as f:
        f.write(json.dumps(outcome, sort_keys=True) + "\n")
    return outcome


def upcoming(root: Path) -> list[dict[str, Any]]:
    records = []
    for path in sorted((root / "latest").glob("*.json")) if (root / "latest").exists() else []:
        records.extend(json.loads(path.read_text()).get("results", []))
    unique = {r.get("document_number"): r for r in records if r.get("document_number")}
    return sorted(
        unique.values(), key=lambda r: (r.get("comments_close_on") or "9999", r["document_number"])
    )


def ics_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def calendar(root: Path) -> str:
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Svolgere Group//FR Policy Calendar//EN",
        "CALSCALE:GREGORIAN",
    ]
    for r in upcoming(root):
        deadline = r.get("comments_close_on")
        if not deadline:
            continue
        day = date.fromisoformat(deadline)
        if day < datetime.now(timezone.utc).date():
            continue
        stamp = day.strftime("%Y%m%d")
        lines += [
            "BEGIN:VEVENT",
            f"UID:{r['document_number']}@federalregister.gov",
            f"DTSTART;VALUE=DATE:{stamp}",
            f"DTEND;VALUE=DATE:{(day.fromordinal(day.toordinal() + 1)).strftime('%Y%m%d')}",
            f"SUMMARY:{ics_escape('VERIFY deadline: ' + r.get('title', 'Untitled'))}",
            f"DESCRIPTION:{ics_escape('Candidate comment deadline. Verify the official Federal Register PDF before acting. ' + r.get('html_url', ''))}",
            f"URL:{r.get('html_url', '')}",
            "END:VEVENT",
        ]
    return "\r\n".join(lines + ["END:VCALENDAR", ""])


def report(root: Path) -> str:
    lines = [
        "# Federal Register Policy Calendar",
        "",
        "> Candidate dates only. Verify the official Federal Register PDF before acting.",
        "",
    ]
    for r in upcoming(root):
        deadline = r.get("comments_close_on") or "No structured comment deadline"
        lines += [
            f"## {r.get('title', 'Untitled')}",
            "",
            f"- Deadline: **{deadline}**",
            f"- Type: {r.get('type', 'Unknown')}",
            f"- Published: {r.get('publication_date', 'Unknown')}",
            f"- [FederalRegister.gov record]({r.get('html_url', '')})",
            f"- [Official PDF]({r.get('pdf_url', '')})",
            "",
        ]
    return "\n".join(lines)
