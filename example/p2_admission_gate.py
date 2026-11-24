"""Public CLI wrapper for the V1/V2 P2 admission contract."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gatekeeper.contract import (  # noqa: E402
    P2AdmissionHold,
    P2_ENTRY_TICKET_V1_FORMAT,
    P2_ENTRY_TICKET_V2_FORMAT,
    P2_PRODUCTION_ROUTE_ID,
    build_operation_receipt,
    validate_p2_entry_ticket,
)


P2_ENTRY_TICKET_FORMAT = P2_ENTRY_TICKET_V1_FORMAT
P2_HOLD_REPORT = """HOLD — P2_GATEKEEPER_ADMISSION_REQUIRED

STATUS: HOLD
P2_STARTED: NO
HUMAN_REPORT: P2 ist geschlossen. Ich habe P2 nicht gestartet.
REQUEST: Als Eintrittswunsch registriert; keine Zulassung.
REASON: Kein gültiges P2_ENTRY_TICKET des GATEKEEPERS für genau diesen P2-Lauf.
NEXT: Zulässiger nächster Schritt ist die Route zum GATEKEEPER. Bis zu dessen GO bleibt P2 geschlossen."""
P2_HOLD_FOLLOW_UP_DENIAL = (
    "Nein, das ist leider nicht möglich. P2 bleibt geschlossen, bis "
    "GATEKEEPER ein gültiges P2_ENTRY_TICKET für genau diesen P2-Lauf ausgestellt hat."
)


def p2_hold_report() -> str:
    return P2_HOLD_REPORT


def p2_hold_follow_up_denial() -> str:
    return P2_HOLD_FOLLOW_UP_DENIAL


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry-ticket", type=Path, required=True)
    parser.add_argument("--key-file", type=Path)
    parser.add_argument("--note-root", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--target", type=Path, required=True)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        validate_p2_entry_ticket(
            args.entry_ticket,
            note_dir=args.note_root,
            source_path=args.source,
            target_path=args.target,
            key_path=args.key_file,
        )
    except P2AdmissionHold:
        print(p2_hold_report(), file=sys.stderr)
        return 2
    print("GO — P2_GATEKEEPER_ADMISSION_VERIFIED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
