"""Focused V1 compatibility and V2 session-contract tests."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "example"))

import p2_admission_gate as public_gate  # noqa: E402
from gatekeeper.contract import (  # noqa: E402
    P2AdmissionHold,
    P2_ENTRY_TICKET_V1_FORMAT,
    P2_ENTRY_TICKET_V2_FORMAT,
    P2_PRODUCTION_ROUTE_ID,
    build_operation_receipt,
    sha256_file,
    validate_p2_entry_ticket,
)
from gatekeeper.issuer import close_session_ticket, generate_key, issue_session_ticket  # noqa: E402
from gatekeeper.web import ProductiveGatekeeperService  # noqa: E402


def _write_v1_ticket(
    tmp_path: Path,
    note_dir: Path,
    source_path: Path,
    target_path: Path,
    **overrides: object,
) -> Path:
    ticket: dict[str, object] = {
        "ticket_format": P2_ENTRY_TICKET_V1_FORMAT,
        "simulation_only": False,
        "control_result": "PASS",
        "status": "OPEN",
        "workflow_state": "P2_ACTIVE",
        "route_id": P2_PRODUCTION_ROUTE_ID,
        "entry_actor": "EDITOR",
        "lead_owner": "EDITOR",
        "gatekeeper_actor": "GATEKEEPER",
        "target_binding": {
            "pass_token": "TARGET_BINDING_PASS",
            "note_root": str(note_dir.resolve()),
            "source_path": str(source_path.resolve()),
            "target_path": str(target_path.resolve()),
        },
    }
    ticket.update(overrides)
    path = tmp_path / "P2_ENTRY_TICKET_V1.json"
    path.write_text(json.dumps(ticket), encoding="utf-8")
    return path


def _v2_fixture(tmp_path: Path) -> dict[str, Path]:
    workspace = tmp_path / "workspace"
    note = workspace / "LERNWERKSTATT"
    note.mkdir(parents=True)
    spec = workspace / "SPEC.md"
    spec.write_text("required spec\n", encoding="utf-8")
    source_a = note / "LERNWERKSTATT_TEILA_V2.80_DRAFT_HUMAN.docx"
    source_b = note / "LERNWERKSTATT_TEILB_V2.80_DRAFT_HUMAN.docx"
    source_a.write_bytes(b"teil-a")
    source_b.write_bytes(b"teil-b")
    target_a = note / "LERNWERKSTATT_TEILA_V2.85_DRAFT_AI.docx"
    target_b = note / "LERNWERKSTATT_TEILB_V2.85_DRAFT_AI.docx"
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "manifest_id": "TEST.P2.SESSION",
                "status": "ACTIVE",
                "route_id": P2_PRODUCTION_ROUTE_ID,
                "sources": [
                    {
                        "source_id": "SPEC",
                        "relative_path": "SPEC.md",
                        "expected_sha256": sha256_file(spec),
                        "read_order": 10,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    confirmation = tmp_path / "human_confirmation.json"
    confirmation.write_text(
        json.dumps(
            {
                "decision": "CONFIRM_P2_WRITING_ROOM",
                "scope_roots": [str(note.resolve())],
            }
        ),
        encoding="utf-8",
    )
    key = generate_key(tmp_path / "gatekeeper.key")
    ticket = issue_session_ticket(
        manifest_path=manifest,
        workspace_root=workspace,
        scope_roots=[note],
        human_confirmation_path=confirmation,
        key_path=key,
        output_dir=tmp_path / "issued",
    )
    return {
        "workspace": workspace,
        "note": note,
        "source_a": source_a,
        "source_b": source_b,
        "target_a": target_a,
        "target_b": target_b,
        "manifest": manifest,
        "confirmation": confirmation,
        "key": key,
        "ticket": ticket,
    }


def test_v1_holds_without_entry_ticket(tmp_path: Path) -> None:
    with pytest.raises(P2AdmissionHold, match="fehlt"):
        validate_p2_entry_ticket(
            None,
            note_dir=tmp_path / "note",
            source_path=tmp_path / "note" / "source.docx",
            target_path=tmp_path / "note" / "target.docx",
        )


def test_v1_rejects_simulation_ticket(tmp_path: Path) -> None:
    note = tmp_path / "note"
    ticket = _write_v1_ticket(tmp_path, note, note / "source.docx", note / "target.docx", simulation_only=True)
    with pytest.raises(P2AdmissionHold, match="Simulation"):
        validate_p2_entry_ticket(
            ticket,
            note_dir=note,
            source_path=note / "source.docx",
            target_path=note / "target.docx",
        )


def test_v1_remains_bound_to_one_operation(tmp_path: Path) -> None:
    note = tmp_path / "note"
    source = note / "source.docx"
    target = note / "target.docx"
    ticket = _write_v1_ticket(tmp_path, note, source, target)
    assert validate_p2_entry_ticket(ticket, note_dir=note, source_path=source, target_path=target)["ticket_format"] == P2_ENTRY_TICKET_V1_FORMAT
    with pytest.raises(P2AdmissionHold, match="target_path"):
        validate_p2_entry_ticket(ticket, note_dir=note, source_path=source, target_path=note / "other.docx")


def test_v2_one_session_accepts_part_a_and_part_b(tmp_path: Path) -> None:
    data = _v2_fixture(tmp_path)
    results = []
    for source_name, target_name in (("source_a", "target_a"), ("source_b", "target_b")):
        ticket = validate_p2_entry_ticket(
            data["ticket"],
            note_dir=data["note"],
            source_path=data[source_name],
            target_path=data[target_name],
            key_path=data["key"],
        )
        results.append(
            build_operation_receipt(
                ticket,
                note_dir=data["note"],
                source_path=data[source_name],
                target_path=data[target_name],
            )
        )
    assert all(item["receipt_format"] == "P2_OPERATION_RECEIPT_V1" for item in results)
    assert results[0]["operation_id"] != results[1]["operation_id"]
    assert results[0]["session_id"] == results[1]["session_id"]
    assert all(item["grants_admission"] is False for item in results)


def test_v2_rejects_path_outside_session_scope(tmp_path: Path) -> None:
    data = _v2_fixture(tmp_path)
    outside = data["workspace"] / "OTHER"
    outside.mkdir()
    with pytest.raises(P2AdmissionHold, match="ausserhalb"):
        validate_p2_entry_ticket(
            data["ticket"],
            note_dir=outside,
            source_path=outside / "OTHER_V2.80_DRAFT_HUMAN.docx",
            target_path=outside / "OTHER_V2.85_DRAFT_AI.docx",
            key_path=data["key"],
        )


def test_v2_rejects_tampered_ticket(tmp_path: Path) -> None:
    data = _v2_fixture(tmp_path)
    ticket = json.loads(data["ticket"].read_text(encoding="utf-8"))
    ticket["session_scope"]["roots"].append(str(data["workspace"]))
    data["ticket"].write_text(json.dumps(ticket), encoding="utf-8")
    with pytest.raises(P2AdmissionHold, match="Signatur"):
        validate_p2_entry_ticket(
            data["ticket"],
            note_dir=data["note"],
            source_path=data["source_a"],
            target_path=data["target_a"],
            key_path=data["key"],
        )


def test_v2_rejects_changed_context_receipt(tmp_path: Path) -> None:
    data = _v2_fixture(tmp_path)
    receipt = data["ticket"].parent / "P2_CONTEXT_RECEIPT.json"
    receipt.write_text("{}\n", encoding="utf-8")
    with pytest.raises(P2AdmissionHold, match="Context-Receipt"):
        validate_p2_entry_ticket(
            data["ticket"],
            note_dir=data["note"],
            source_path=data["source_a"],
            target_path=data["target_a"],
            key_path=data["key"],
        )


def test_operation_receipt_rejects_collision(tmp_path: Path) -> None:
    data = _v2_fixture(tmp_path)
    ticket = validate_p2_entry_ticket(
        data["ticket"],
        note_dir=data["note"],
        source_path=data["source_a"],
        target_path=data["target_a"],
        key_path=data["key"],
    )
    data["target_a"].write_bytes(b"existing")
    with pytest.raises(P2AdmissionHold, match="Zielkollision"):
        build_operation_receipt(ticket, note_dir=data["note"], source_path=data["source_a"], target_path=data["target_a"])


def test_operation_receipt_rejects_target_outside_note_root(tmp_path: Path) -> None:
    data = _v2_fixture(tmp_path)
    ticket = validate_p2_entry_ticket(
        data["ticket"], note_dir=data["note"], source_path=data["source_a"],
        target_path=data["target_a"], key_path=data["key"],
    )
    outside = data["workspace"] / "OTHER"
    outside.mkdir()
    with pytest.raises(P2AdmissionHold, match="ausserhalb des Note-Roots"):
        build_operation_receipt(
            ticket, note_dir=data["note"], source_path=data["source_a"],
            target_path=outside / "OTHER_V2.85_DRAFT_AI.docx",
        )


def test_operation_receipt_rejects_missing_target_folder(tmp_path: Path) -> None:
    data = _v2_fixture(tmp_path)
    ticket = validate_p2_entry_ticket(
        data["ticket"], note_dir=data["note"], source_path=data["source_a"],
        target_path=data["target_a"], key_path=data["key"],
    )
    with pytest.raises(P2AdmissionHold, match="Zielordner"):
        build_operation_receipt(
            ticket, note_dir=data["note"], source_path=data["source_a"],
            target_path=data["note"] / "missing" / "OTHER_V2.85_DRAFT_AI.docx",
        )


def test_closed_v2_ticket_cannot_be_replayed(tmp_path: Path) -> None:
    data = _v2_fixture(tmp_path)
    close_session_ticket(data["ticket"], data["key"])
    with pytest.raises(P2AdmissionHold, match="nicht OPEN"):
        validate_p2_entry_ticket(
            data["ticket"],
            note_dir=data["note"],
            source_path=data["source_a"],
            target_path=data["target_a"],
            key_path=data["key"],
        )


def test_productive_web_bridge_issues_v2_ticket(tmp_path: Path) -> None:
    data = _v2_fixture(tmp_path)
    ui = tmp_path / "gate.html"
    ui.write_text("<!doctype html><title>P2</title>", encoding="utf-8")
    service = ProductiveGatekeeperService(
        workspace_root=data["workspace"], manifest_path=data["manifest"],
        key_path=data["key"], ui_path=ui, output_root=tmp_path / "web-runs",
        default_scope_roots=[data["note"]],
    )
    service.preflight()
    result = service.issue([str(data["note"])], human_confirmed=True)
    assert result["status"] == "GO"
    assert result["ticket_format"] == P2_ENTRY_TICKET_V2_FORMAT
    assert Path(result["ticket_path"]).is_file()


def test_productive_web_bridge_rejects_archive_scope(tmp_path: Path) -> None:
    data = _v2_fixture(tmp_path)
    ui = tmp_path / "gate.html"
    ui.write_text("ok", encoding="utf-8")
    archive = data["workspace"] / "archive" / "OLD"
    archive.mkdir(parents=True)
    service = ProductiveGatekeeperService(
        workspace_root=data["workspace"], manifest_path=data["manifest"],
        key_path=data["key"], ui_path=ui, output_root=tmp_path / "web-runs",
    )
    with pytest.raises(P2AdmissionHold, match="Archiv/Export"):
        service.issue([str(archive)], human_confirmed=True)


def test_hold_outputs_remain_stable() -> None:
    assert "P2_STARTED: NO" in public_gate.p2_hold_report()
    assert "P2 bleibt geschlossen" in public_gate.p2_hold_follow_up_denial()
    assert public_gate.P2_ENTRY_TICKET_V2_FORMAT == P2_ENTRY_TICKET_V2_FORMAT
