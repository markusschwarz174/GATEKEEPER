"""Shared P2 entry-ticket and operation-binding contract.

V1 remains readable for one exact source/target operation. V2 authorises one
GATEKEEPER session for a verified scope; every mutation still receives its own
operation receipt. The receipt proves target checks but never grants admission.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
from pathlib import Path
from typing import Any


P2_ENTRY_TICKET_V1_FORMAT = "P2_ENTRY_TICKET_V1"
P2_ENTRY_TICKET_V2_FORMAT = "P2_ENTRY_TICKET_V2"
P2_PRODUCTION_ROUTE_ID = "FIELDNOTES.P2.WRITING_ROOM"
P2_OPERATION_RECEIPT_FORMAT = "P2_OPERATION_RECEIPT_V1"


class P2AdmissionHold(Exception):
    """Raised when session admission or one operation is not valid."""


def canonical_json(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_hmac_key(path: Path) -> bytes:
    key_path = Path(path).resolve()
    try:
        raw = key_path.read_text(encoding="ascii").strip()
        key = bytes.fromhex(raw)
    except (OSError, UnicodeError, ValueError) as exc:
        raise P2AdmissionHold(f"GATEKEEPER-Key nicht lesbar/ungueltig: {exc}") from exc
    if len(key) < 32:
        raise P2AdmissionHold("GATEKEEPER-Key muss mindestens 32 Bytes enthalten")
    return key


def sign_ticket(ticket: dict[str, Any], key: bytes) -> str:
    unsigned = {name: value for name, value in ticket.items() if name != "signature"}
    return hmac.new(key, canonical_json(unsigned), hashlib.sha256).hexdigest()


def verify_ticket_signature(ticket: dict[str, Any], key: bytes) -> None:
    actual = ticket.get("signature")
    if not isinstance(actual, str) or not actual:
        raise P2AdmissionHold("V2-Ticket hat keine Signatur")
    expected = sign_ticket(ticket, key)
    if not hmac.compare_digest(actual, expected):
        raise P2AdmissionHold("V2-Ticket-Signatur ist ungueltig")


def _resolve_declared_path(raw: str, *, base_dir: Path) -> Path:
    declared = Path(raw)
    if not declared.is_absolute():
        declared = base_dir / declared
    return declared.resolve()


def _is_within(path: Path, roots: list[Path]) -> bool:
    resolved = Path(path).resolve()
    return any(resolved == root or resolved.is_relative_to(root) for root in roots)


def _read_ticket(entry_ticket_path: Path | None) -> tuple[Path, dict[str, Any]]:
    if entry_ticket_path is None:
        raise P2AdmissionHold("P2_ENTRY_TICKET fehlt")
    ticket_path = Path(entry_ticket_path)
    if not ticket_path.is_absolute():
        ticket_path = Path.cwd() / ticket_path
    ticket_path = ticket_path.resolve()
    if not ticket_path.is_file():
        raise P2AdmissionHold(f"P2_ENTRY_TICKET nicht gefunden: {ticket_path}")
    try:
        ticket = json.loads(ticket_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise P2AdmissionHold(f"P2_ENTRY_TICKET nicht lesbar/ungueltig: {exc}") from exc
    if not isinstance(ticket, dict):
        raise P2AdmissionHold("P2_ENTRY_TICKET muss ein JSON-Objekt sein")
    return ticket_path, ticket


def _validate_common(ticket: dict[str, Any]) -> None:
    if ticket.get("simulation_only") is not False:
        raise P2AdmissionHold("Simulations-/Testticket ist produktiv verboten")
    if ticket.get("control_result") != "PASS":
        raise P2AdmissionHold("control_result ist nicht PASS")
    if ticket.get("status") != "OPEN":
        raise P2AdmissionHold("Entry-Ticket ist nicht OPEN")
    if ticket.get("workflow_state") != "P2_ACTIVE":
        raise P2AdmissionHold("workflow_state ist nicht P2_ACTIVE")
    if ticket.get("route_id") != P2_PRODUCTION_ROUTE_ID:
        raise P2AdmissionHold("route_id ist keine produktive P2-WRITING_ROOM-Route")
    if ticket.get("entry_actor") != "EDITOR" or ticket.get("lead_owner") != "EDITOR":
        raise P2AdmissionHold("P2-LEAD ist nicht eindeutig an EDITOR uebergeben")
    actor = ticket.get("gatekeeper_actor")
    if actor not in {"GATEKEEPER", "DIRECTOR_OVERRIDE"}:
        raise P2AdmissionHold("Zulassung stammt nicht vom GATEKEEPER")
    if actor == "DIRECTOR_OVERRIDE" and ticket.get("override_explicit") is not True:
        raise P2AdmissionHold("DIRECTOR_OVERRIDE ist nicht ausdruecklich protokolliert")


def _validate_v1(
    ticket: dict[str, Any],
    *,
    ticket_dir: Path,
    note_dir: Path,
    source_path: Path,
    target_path: Path,
) -> None:
    binding = ticket.get("target_binding")
    if not isinstance(binding, dict) or binding.get("pass_token") != "TARGET_BINDING_PASS":
        raise P2AdmissionHold("TARGET_BINDING_PASS fehlt")
    expected_paths = {
        "note_root": Path(note_dir).resolve(),
        "source_path": Path(source_path).resolve(),
        "target_path": Path(target_path).resolve(),
    }
    for field, expected in expected_paths.items():
        raw = binding.get(field)
        if not isinstance(raw, str) or not raw.strip():
            raise P2AdmissionHold(f"target_binding.{field} fehlt")
        actual = _resolve_declared_path(raw, base_dir=ticket_dir)
        if actual != expected:
            raise P2AdmissionHold(f"target_binding.{field} stimmt nicht mit diesem Lauf ueberein")


def _validate_bound_artifact(
    binding: Any,
    *,
    ticket_dir: Path,
    path_field: str,
    hash_field: str,
    label: str,
) -> dict[str, Any]:
    if not isinstance(binding, dict):
        raise P2AdmissionHold(f"{label} fehlt")
    raw_path = binding.get(path_field)
    expected_hash = binding.get(hash_field)
    if not isinstance(raw_path, str) or not isinstance(expected_hash, str):
        raise P2AdmissionHold(f"{label}-Bindung ist unvollstaendig")
    path = _resolve_declared_path(raw_path, base_dir=ticket_dir)
    if not path.is_file() or sha256_file(path) != expected_hash:
        raise P2AdmissionHold(f"{label} fehlt oder wurde veraendert")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise P2AdmissionHold(f"{label} ist ungueltig: {exc}") from exc
    if not isinstance(value, dict):
        raise P2AdmissionHold(f"{label} muss ein JSON-Objekt sein")
    return value


def _validate_v2(
    ticket: dict[str, Any],
    *,
    ticket_dir: Path,
    note_dir: Path,
    source_path: Path,
    target_path: Path,
    key_path: Path | None,
) -> None:
    if key_path is None:
        raise P2AdmissionHold("V2-Ticket braucht den GATEKEEPER-Key zur Verifikation")
    verify_ticket_signature(ticket, load_hmac_key(key_path))
    if not all(isinstance(ticket.get(field), str) and ticket[field] for field in ("ticket_id", "session_id")):
        raise P2AdmissionHold("V2-Ticket-ID oder Session-ID fehlt")
    scope = ticket.get("session_scope")
    if not isinstance(scope, dict) or scope.get("pass_token") != "SESSION_SCOPE_PASS":
        raise P2AdmissionHold("SESSION_SCOPE_PASS fehlt")
    raw_roots = scope.get("roots")
    if not isinstance(raw_roots, list) or not raw_roots:
        raise P2AdmissionHold("Session-Scope enthaelt keine Roots")
    roots: list[Path] = []
    for raw in raw_roots:
        if not isinstance(raw, str) or not raw.strip():
            raise P2AdmissionHold("Session-Scope-Root ist ungueltig")
        root = _resolve_declared_path(raw, base_dir=ticket_dir)
        if not root.is_dir():
            raise P2AdmissionHold(f"Session-Scope-Root fehlt: {root}")
        roots.append(root)
    for label, value in (
        ("note_root", note_dir),
        ("source_path", source_path),
        ("target_path", target_path),
    ):
        if not _is_within(Path(value), roots):
            raise P2AdmissionHold(f"{label} liegt ausserhalb des Session-Scopes")
    context = _validate_bound_artifact(
        ticket.get("context_binding"),
        ticket_dir=ticket_dir,
        path_field="receipt_path",
        hash_field="receipt_sha256",
        label="Context-Receipt",
    )
    if context.get("control_result") != "PASS":
        raise P2AdmissionHold("Context-Receipt ist nicht PASS")
    confirmation = _validate_bound_artifact(
        ticket.get("human_confirmation"),
        ticket_dir=ticket_dir,
        path_field="path",
        hash_field="sha256",
        label="HUMAN-Bestaetigung",
    )
    if confirmation.get("decision") != "CONFIRM_P2_WRITING_ROOM":
        raise P2AdmissionHold("HUMAN-Bestaetigung ist nicht CONFIRM_P2_WRITING_ROOM")


def validate_p2_entry_ticket(
    entry_ticket_path: Path | None,
    *,
    note_dir: Path,
    source_path: Path,
    target_path: Path,
    key_path: Path | None = None,
) -> dict[str, Any]:
    """Validate a pre-existing V1 or V2 ticket without creating admission."""

    ticket_path, ticket = _read_ticket(entry_ticket_path)
    _validate_common(ticket)
    ticket_format = ticket.get("ticket_format")
    if ticket_format == P2_ENTRY_TICKET_V1_FORMAT:
        _validate_v1(
            ticket,
            ticket_dir=ticket_path.parent,
            note_dir=note_dir,
            source_path=source_path,
            target_path=target_path,
        )
    elif ticket_format == P2_ENTRY_TICKET_V2_FORMAT:
        _validate_v2(
            ticket,
            ticket_dir=ticket_path.parent,
            note_dir=note_dir,
            source_path=source_path,
            target_path=target_path,
            key_path=key_path,
        )
    else:
        raise P2AdmissionHold("ticket_format ist weder V1 noch V2")
    return ticket


def build_operation_receipt(
    ticket: dict[str, Any],
    *,
    note_dir: Path,
    source_path: Path,
    target_path: Path,
) -> dict[str, Any]:
    """Validate one mutation target and return its non-authorising receipt."""

    note_root = Path(note_dir).resolve()
    source = Path(source_path).resolve()
    target = Path(target_path).resolve()
    if not note_root.is_dir():
        raise P2AdmissionHold(f"Note-Root fehlt: {note_root}")
    if not source.is_relative_to(note_root) or not target.is_relative_to(note_root):
        raise P2AdmissionHold("Quelle oder Ziel liegt ausserhalb des Note-Roots")
    if not source.is_file():
        raise P2AdmissionHold(f"Quell-Milestone fehlt: {source}")
    if source.suffix.lower() != ".docx" or target.suffix.lower() != ".docx":
        raise P2AdmissionHold("Quelle und Ziel muessen DOCX sein")
    if target.exists():
        raise P2AdmissionHold(f"Zielkollision: {target}")
    if not target.parent.is_dir() or not os.access(target.parent, os.W_OK):
        raise P2AdmissionHold(f"Zielordner fehlt oder ist nicht beschreibbar: {target.parent}")
    if not re.fullmatch(r".+_V\d+\.\d{2}_DRAFT_AI(?:_V\d+)?\.docx", target.name):
        raise P2AdmissionHold("Zieldateiname verletzt das P2-Naming")
    source_hash = sha256_file(source)
    core = {
        "receipt_format": P2_OPERATION_RECEIPT_FORMAT,
        "ticket_id": ticket.get("ticket_id"),
        "session_id": ticket.get("session_id"),
        "note_root": str(note_root),
        "source_path": str(source),
        "source_sha256": source_hash,
        "target_path": str(target),
        "target_binding_result": "PASS",
        "pass_token": "TARGET_BINDING_PASS",
        "grants_admission": False,
        "may_expand_session_scope": False,
    }
    core["operation_id"] = "op-" + hashlib.sha256(canonical_json(core)).hexdigest()[:24]
    return core
