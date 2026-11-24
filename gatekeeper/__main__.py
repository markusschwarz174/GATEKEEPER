"""Command line entry point for the productive P2 GATEKEEPER issuer."""

from __future__ import annotations

import argparse
from pathlib import Path

from .contract import P2AdmissionHold, validate_p2_entry_ticket
from .issuer import close_session_ticket, generate_key, issue_session_ticket
from .web import ProductiveGatekeeperService, serve_productive_ui


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    key = commands.add_parser("generate-key")
    key.add_argument("--key-file", type=Path, required=True)
    issue = commands.add_parser("issue")
    issue.add_argument("--manifest", type=Path, required=True)
    issue.add_argument("--workspace-root", type=Path, required=True)
    issue.add_argument("--scope-root", type=Path, action="append", required=True)
    issue.add_argument("--human-confirmation", type=Path, required=True)
    issue.add_argument("--key-file", type=Path, required=True)
    issue.add_argument("--output-dir", type=Path, required=True)
    verify = commands.add_parser("verify")
    verify.add_argument("--entry-ticket", type=Path, required=True)
    verify.add_argument("--key-file", type=Path)
    verify.add_argument("--note-root", type=Path, required=True)
    verify.add_argument("--source", type=Path, required=True)
    verify.add_argument("--target", type=Path, required=True)
    close = commands.add_parser("close")
    close.add_argument("--entry-ticket", type=Path, required=True)
    close.add_argument("--key-file", type=Path, required=True)
    serve = commands.add_parser("serve", help="Start the loopback-only productive gate UI")
    serve.add_argument("--workspace-root", type=Path, required=True)
    serve.add_argument("--manifest", type=Path, required=True)
    serve.add_argument("--key-file", type=Path, required=True)
    serve.add_argument("--ui-file", type=Path)
    serve.add_argument("--output-root", type=Path)
    serve.add_argument("--default-scope-root", type=Path, action="append", default=[])
    serve.add_argument("--host", default="127.0.0.1", choices=["127.0.0.1"])
    serve.add_argument("--port", type=int, default=8765)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        if args.command == "generate-key":
            result = generate_key(args.key_file)
        elif args.command == "issue":
            result = issue_session_ticket(
                manifest_path=args.manifest,
                workspace_root=args.workspace_root,
                scope_roots=args.scope_root,
                human_confirmation_path=args.human_confirmation,
                key_path=args.key_file,
                output_dir=args.output_dir,
            )
        elif args.command == "verify":
            validate_p2_entry_ticket(
                args.entry_ticket,
                note_dir=args.note_root,
                source_path=args.source,
                target_path=args.target,
                key_path=args.key_file,
            )
            result = "GO — P2_GATEKEEPER_ADMISSION_VERIFIED"
        elif args.command == "close":
            result = close_session_ticket(args.entry_ticket, args.key_file)
        else:
            service = ProductiveGatekeeperService(
                workspace_root=args.workspace_root,
                manifest_path=args.manifest,
                key_path=args.key_file,
                ui_path=args.ui_file,
                output_root=args.output_root,
                default_scope_roots=args.default_scope_root,
            )
            serve_productive_ui(service=service, host=args.host, port=args.port)
            return 0
    except P2AdmissionHold as exc:
        print(f"HOLD — {exc}")
        return 2
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
