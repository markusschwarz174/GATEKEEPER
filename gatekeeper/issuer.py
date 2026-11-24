"""Productive issuer for P2_ENTRY_TICKET_V2."""

from __future__ import annotations

import json
import os
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .contract import (
    P2AdmissionHold,
    P2_ENTRY_TICKET_V2_FORMAT,
    P2_PRODUCTION_ROUTE_ID,
    canonical_json,
    load_hmac_key,
    sha256_file,
    sign_ticket,
    verify_ticket_signature,
)


def _atomic_json(path: Path, value: dict[str, Any]) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, destination)


def generate_key(path: Path) -> Path:
    key_path = Path(path).resolve()
    if key_path.exists():
        raise P2AdmissionHold(f"Key-Datei existiert bereits: {key_path}")
    key_path.parent.mkdir(parents=True, exist_ok=True)
    key_path.write_text(secrets.token_bytes(32).hex() + "\n", encoding="ascii")
    return key_path


def verify_manifest(manifest_path: Path, workspace_root: Path) -> dict[str, Any]:
    manifest_file = Path(manifest_path).resolve()
    workspace = Path(workspace_root).resolve()
    try:
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise P2AdmissionHold(f"Manifest ungueltig: {exc}") from exc
    if manifest.get("status") != "ACTIVE" or manifest.get("route_id") != P2_PRODUCTION_ROUTE_ID:
        raise P2AdmissionHold("Manifest ist nicht ACTIVE fuer die produktive P2-Route")
    sources = manifest.get("sources")
    if not isinstance(sources, list) or not sources:
        raise P2AdmissionHold("Manifest enthaelt keine Pflicht-SPECS")
    receipts: list[dict[str, str]] = []
    for source in sorted(sources, key=lambda item: item.get("read_order", 0)):
        if not isinstance(source, dict):
            raise P2AdmissionHold("Manifest-Quelle ist ungueltig")
        relative = source.get("relative_path")
        expected = source.get("expected_sha256")
        if not isinstance(relative, str) or not isinstance(expected, str):
            raise P2AdmissionHold("Manifest-Quelle ist unvollstaendig")
        path = (workspace / relative).resolve()
        if not path.is_relative_to(workspace) or not path.is_file():
            raise P2AdmissionHold(f"Pflicht-SPEC fehlt: {relative}")
        actual = sha256_file(path)
        if actual != expected:
            raise P2AdmissionHold(f"Pflicht-SPEC-Hash weicht ab: {relative}")
        receipts.append({"source_id": str(source.get("source_id", relative)), "relative_path": relative, "sha256": actual})
    return {
        "receipt_format": "P2_CONTEXT_RECEIPT_V2",
        "control_result": "PASS",
        "manifest_id": manifest.get("manifest_id"),
        "manifest_sha256": sha256_file(manifest_file),
        "sources": receipts,
    }


def _load_confirmation(path: Path, scope_roots: list[Path]) -> dict[str, Any]:
    confirmation_path = Path(path).resolve()
    try:
        confirmation = json.loads(confirmation_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise P2AdmissionHold(f"HUMAN-Bestaetigung ungueltig: {exc}") from exc
    if confirmation.get("decision") != "CONFIRM_P2_WRITING_ROOM":
        raise P2AdmissionHold("HUMAN-Bestaetigung fehlt")
    declared = confirmation.get("scope_roots")
    if not isinstance(declared, list):
        raise P2AdmissionHold("HUMAN-Bestaetigung enthaelt keine Scope-Roots")
    resolved_declared = [Path(value).resolve() for value in declared if isinstance(value, str)]
    if resolved_declared != scope_roots:
        raise P2AdmissionHold("HUMAN-Bestaetigung passt nicht zum Session-Scope")
    return confirmation


def issue_session_ticket(
    *,
    manifest_path: Path,
    workspace_root: Path,
    scope_roots: list[Path],
    human_confirmation_path: Path,
    key_path: Path,
    output_dir: Path,
) -> Path:
    workspace = Path(workspace_root).resolve()
    roots = [Path(root).resolve() for root in scope_roots]
    if not roots:
        raise P2AdmissionHold("Mindestens ein Session-Scope-Root ist erforderlich")
    for root in roots:
        if not root.is_dir() or not root.is_relative_to(workspace):
            raise P2AdmissionHold(f"Session-Scope liegt ausserhalb des Workspace: {root}")
    confirmation = _load_confirmation(human_confirmation_path, roots)
    receipt = verify_manifest(manifest_path, workspace)
    output = Path(output_dir).resolve()
    output.mkdir(parents=True, exist_ok=False)
    receipt_path = output / "P2_CONTEXT_RECEIPT.json"
    confirmation_copy = output / "HUMAN_CONFIRMATION.json"
    _atomic_json(receipt_path, receipt)
    _atomic_json(confirmation_copy, confirmation)
    now = datetime.now(timezone.utc).isoformat()
    ticket: dict[str, Any] = {
        "ticket_format": P2_ENTRY_TICKET_V2_FORMAT,
        "ticket_id": "ticket-" + secrets.token_hex(12),
        "session_id": "p2-session-" + secrets.token_hex(12),
        "simulation_only": False,
        "control_result": "PASS",
        "status": "OPEN",
        "workflow_state": "P2_ACTIVE",
        "route_id": P2_PRODUCTION_ROUTE_ID,
        "entry_actor": "EDITOR",
        "lead_owner": "EDITOR",
        "gatekeeper_actor": "GATEKEEPER",
        "session_scope": {
            "pass_token": "SESSION_SCOPE_PASS",
            "roots": [str(root) for root in roots],
        },
        "context_binding": {
            "manifest_id": receipt.get("manifest_id"),
            "manifest_sha256": receipt.get("manifest_sha256"),
            "receipt_path": receipt_path.name,
            "receipt_sha256": sha256_file(receipt_path),
        },
        "human_confirmation": {
            "path": confirmation_copy.name,
            "sha256": sha256_file(confirmation_copy),
        },
        "lifecycle": {"issued_at": now, "closed_at": None},
        "signature_algorithm": "HMAC-SHA256",
    }
    ticket["signature"] = sign_ticket(ticket, load_hmac_key(key_path))
    ticket_path = output / "P2_ENTRY_TICKET.json"
    _atomic_json(ticket_path, ticket)
    return ticket_path


def close_session_ticket(ticket_path: Path, key_path: Path) -> Path:
    path = Path(ticket_path).resolve()
    try:
        ticket = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise P2AdmissionHold(f"Ticket ungueltig: {exc}") from exc
    key = load_hmac_key(key_path)
    verify_ticket_signature(ticket, key)
    if ticket.get("ticket_format") != P2_ENTRY_TICKET_V2_FORMAT or ticket.get("status") != "OPEN":
        raise P2AdmissionHold("Nur ein offenes V2-Session-Ticket kann geschlossen werden")
    ticket["status"] = "CLOSED"
    ticket["workflow_state"] = "P2_CLOSED"
    lifecycle = ticket.setdefault("lifecycle", {})
    lifecycle["closed_at"] = datetime.now(timezone.utc).isoformat()
    ticket["signature"] = sign_ticket(ticket, key)
    _atomic_json(path, ticket)
    return path
