"""Loopback-only productive web bridge for the P2 GATEKEEPER reference UI."""

from __future__ import annotations

import json
import os
import secrets
import tempfile
from datetime import datetime, timezone
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from .contract import P2AdmissionHold
from .issuer import issue_session_ticket


UI_RELATIVE_PATH = Path(
    "0_C_CONVENTION/ZUTRITTSKONTROLLE/P2_WRITING_ROOM/REFERENCE/"
    "P2_WRITING_ROOM_GATE_TURN.html"
)


class ProductiveGatekeeperService:
    """Validate one HUMAN-confirmed scope and issue a signed V2 session ticket."""

    def __init__(self, *, workspace_root: Path, manifest_path: Path, key_path: Path,
                 ui_path: Path | None = None, output_root: Path | None = None,
                 default_scope_roots: list[Path] | None = None) -> None:
        self.workspace_root = Path(workspace_root).resolve()
        self.manifest_path = Path(manifest_path).resolve()
        self.key_path = Path(key_path).resolve()
        self.ui_path = Path(ui_path).resolve() if ui_path else self.workspace_root / UI_RELATIVE_PATH
        self.output_root = Path(output_root).resolve() if output_root else None
        self.default_scope_roots = [Path(item).resolve() for item in (default_scope_roots or [])]
        self.csrf_tokens: dict[str, str] = {}

    def preflight(self) -> None:
        if not self.workspace_root.is_dir():
            raise P2AdmissionHold(f"Workspace fehlt: {self.workspace_root}")
        if not self.manifest_path.is_file():
            raise P2AdmissionHold(f"Manifest fehlt: {self.manifest_path}")
        if not self.key_path.is_file():
            raise P2AdmissionHold(f"Signaturschluessel fehlt: {self.key_path}")
        if not self.ui_path.is_file():
            raise P2AdmissionHold(f"UI-Datei fehlt: {self.ui_path}")

    def session(self, supplied: str | None) -> tuple[str, str, bool]:
        session_id = supplied if supplied in self.csrf_tokens else secrets.token_urlsafe(24)
        created = session_id not in self.csrf_tokens
        self.csrf_tokens.setdefault(session_id, secrets.token_urlsafe(32))
        return session_id, self.csrf_tokens[session_id], created

    def config(self, csrf: str) -> dict[str, Any]:
        return {
            "route_id": "FIELDNOTES.P2.WRITING_ROOM",
            "ticket_format": "P2_ENTRY_TICKET_V2",
            "csrf": csrf,
            "default_scope_roots": [str(item) for item in self.default_scope_roots],
        }

    def issue(self, scope_roots: list[str], *, human_confirmed: bool) -> dict[str, Any]:
        if human_confirmed is not True:
            raise P2AdmissionHold("HUMAN-Bestaetigung fehlt")
        if not isinstance(scope_roots, list) or not scope_roots:
            raise P2AdmissionHold("Mindestens ein Session-Scope-Root ist erforderlich")
        roots = [Path(value).resolve() for value in scope_roots if isinstance(value, str) and value.strip()]
        if len(roots) != len(scope_roots):
            raise P2AdmissionHold("Session-Scope enthaelt ungueltige Roots")
        forbidden = {"archive", "_archive", "backup", "backups", "export", "exports"}
        for root in roots:
            if not root.is_dir() or not root.is_relative_to(self.workspace_root):
                raise P2AdmissionHold(f"Session-Scope liegt ausserhalb des Workspace: {root}")
            relative_parts = {part.lower() for part in root.relative_to(self.workspace_root).parts}
            if relative_parts & forbidden:
                raise P2AdmissionHold(f"Archiv/Export ist kein produktiver Session-Scope: {root}")
            if not os.access(root, os.W_OK):
                raise P2AdmissionHold(f"Session-Scope ist nicht beschreibbar: {root}")

        if self.output_root:
            output_base = self.output_root
        else:
            output_base = roots[0] / "P2_WRITING_ROOM" / "json" / "GATEKEEPER"
        output_base.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%y%m%d_%H%M%S")
        output_dir = output_base / f"SESSION_{stamp}_{secrets.token_hex(3)}"
        confirmation = {
            "decision": "CONFIRM_P2_WRITING_ROOM",
            "scope_roots": [str(root) for root in roots],
        }
        with tempfile.TemporaryDirectory(prefix="p2-gatekeeper-confirm-") as temp_dir:
            confirmation_path = Path(temp_dir) / "HUMAN_CONFIRMATION.json"
            confirmation_path.write_text(
                json.dumps(confirmation, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            ticket_path = issue_session_ticket(
                manifest_path=self.manifest_path,
                workspace_root=self.workspace_root,
                scope_roots=roots,
                human_confirmation_path=confirmation_path,
                key_path=self.key_path,
                output_dir=output_dir,
            )
        ticket = json.loads(ticket_path.read_text(encoding="utf-8"))
        return {
            "status": "GO",
            "control_result": "PASS",
            "ticket_format": ticket["ticket_format"],
            "ticket_id": ticket["ticket_id"],
            "session_id": ticket["session_id"],
            "ticket_path": str(ticket_path),
            "scope_roots": [str(root) for root in roots],
        }


class GatekeeperRequestHandler(BaseHTTPRequestHandler):
    server_version = "P2Gatekeeper/2"

    @property
    def service(self) -> ProductiveGatekeeperService:
        return self.server.service  # type: ignore[attr-defined]

    def log_message(self, fmt: str, *args: Any) -> None:
        print(f"GATEKEEPER WEB: {fmt % args}")

    def _host_allowed(self) -> bool:
        host = self.headers.get("Host", "").split(":", 1)[0]
        return host in {"127.0.0.1", "localhost"}

    def _origin_allowed(self) -> bool:
        origin = self.headers.get("Origin")
        if not origin:
            return True
        parsed = urlparse(origin)
        return parsed.scheme == "http" and parsed.hostname in {"127.0.0.1", "localhost"}

    def _session(self) -> tuple[str, str, bool]:
        cookie = SimpleCookie(self.headers.get("Cookie"))
        supplied = cookie.get("p2_gatekeeper_session")
        return self.service.session(supplied.value if supplied else None)

    def _send_json(self, status: int, payload: Any, session: tuple[str, str, bool]) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if session[2]:
            self.send_header("Set-Cookie", f"p2_gatekeeper_session={session[0]}; HttpOnly; SameSite=Strict; Path=/")
        self.end_headers()
        self.wfile.write(data)

    def _send_ui(self, session: tuple[str, str, bool]) -> None:
        data = self.service.ui_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if session[2]:
            self.send_header("Set-Cookie", f"p2_gatekeeper_session={session[0]}; HttpOnly; SameSite=Strict; Path=/")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        session = self._session()
        if not self._host_allowed():
            self._send_json(HTTPStatus.FORBIDDEN, {"status": "HOLD", "reason": "Host verboten"}, session)
            return
        path = urlparse(self.path).path
        if path in {"/", "/gatekeeper/p2"}:
            self._send_ui(session)
        elif path == "/api/config":
            self._send_json(HTTPStatus.OK, self.service.config(session[1]), session)
        else:
            self._send_json(HTTPStatus.NOT_FOUND, {"status": "HOLD", "reason": "Route unbekannt"}, session)

    def do_POST(self) -> None:
        session = self._session()
        if not self._host_allowed() or not self._origin_allowed():
            self._send_json(HTTPStatus.FORBIDDEN, {"status": "HOLD", "reason": "Origin/Host verboten"}, session)
            return
        if urlparse(self.path).path != "/api/issue":
            self._send_json(HTTPStatus.NOT_FOUND, {"status": "HOLD", "reason": "Route unbekannt"}, session)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 65536:
                raise P2AdmissionHold("Request-Groesse ungueltig")
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            if body.get("csrf") != session[1]:
                raise P2AdmissionHold("CSRF-Pruefung fehlgeschlagen")
            result = self.service.issue(
                body.get("scope_roots"), human_confirmed=body.get("human_confirmed") is True,
            )
            self._send_json(HTTPStatus.OK, result, session)
        except (P2AdmissionHold, ValueError, UnicodeError, json.JSONDecodeError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"status": "HOLD", "reason": str(exc)}, session)


def serve_productive_ui(*, service: ProductiveGatekeeperService, host: str, port: int) -> None:
    service.preflight()
    server = ThreadingHTTPServer((host, port), GatekeeperRequestHandler)
    server.service = service  # type: ignore[attr-defined]
    actual_host, actual_port = server.server_address
    print(f"P2 GATEKEEPER: http://{actual_host}:{actual_port}/gatekeeper/p2", flush=True)
    server.serve_forever()
