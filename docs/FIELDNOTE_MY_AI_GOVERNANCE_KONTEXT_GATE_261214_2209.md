# Feldnotiz aus MY_AI_GOVERNANCE: Kontext-Gate archiviert

**Stand:** 14.12.2026 · 22:09 Uhr · Quelle: Cluster V, MY_AI_GOVERNANCE · **Authority:** `NONE` (Beobachtung, kein Entscheid für GATEKEEPER)

## Was war das Kontext-Gate

`MY_AI_GOVERNANCE/40_VALIDATION_SYSTEM/AGENT_CONTEXT_GATE.py` sollte vor jeder materiellen Agentenarbeit prüfen, ob der Agent seine Pflicht-SPECS gelesen hat. Beleg war eine Quittung (Receipt) mit Rolle, Modus, Pfad und SHA-256 jeder Pflicht-SPEC und je SPEC einem angewandten Regelanker. Nur `PASS` erlaubte die Arbeit, `HOLD` blockierte sie. `AGENTS.md` machte den Aufruf zur Pflicht.

## Was wir beobachtet haben

- Kein Hook, kein Skript und keine Regel in `CLAUDE.md` rief das Gate auf. Im ganzen Repo lag keine einzige Quittung, nur das Schema (EXPLORER, `EXP-261212-006` F-01 in `MY_AI_GOVERNANCE/LOG.jsonl`; am 14.12.2026 erneut geprüft).
- Die Pflicht stand nur als Text in `AGENTS.md`. Ein Agent, der die SPECS nicht liest, liest auch diese Pflicht nicht. Das Gate hatte damit dasselbe Problem, das es lösen sollte.
- Gewirkt haben zwei andere Mechanismen:
  1. **Hook `READ_TARGET_WRITE_REPORT.ps1`** (PreToolUse-Hook in `.claude/settings.json` und `.codex/hooks.json`). Er greift technisch, ohne dass der Agent mitmachen muss. Er ist nur scharf, wenn ein Prüflauf aktiv ist, und Shell-Befehle wie `cat` laufen an ihm vorbei.
  2. **`GOVERNANCE_AGENT_INTEGRATION_CHECK.py`** mit Tests. Er prüft den Bestand (Verweise, Versionen, Agentenverträge, Katalog) nach der Arbeit, nicht das Lesen davor.

## Was daraus für GATEKEEPER folgen könnte

- Ein Gate wirkt nur, wenn es an einen Auslöser gebunden ist, den der Agent nicht umgehen kann (Hook, Wrapper, signiertes Ticket). Eine Textpflicht ist ein `SOFT GATE`.
- Ein Hash-Beleg beweist Dateizugriff, nicht Aufmerksamkeit. Das stand schon in `AGENTS.md`.
- GATEKEEPER stellt signierte Tickets aus und prüft sie im Producer. Das ist genau der fehlende Auslöser.

## Verbleib

HUMAN hat am 14.12.2026 entschieden: archivieren. Gate, Konfiguration, Tests und Quittungsschema liegen in `MY_AI_GOVERNANCE/40_VALIDATION_SYSTEM/99_ARCHIV/261213/` mit `ARCHIVE_RECORD.yaml`. Der Abschnitt in `AGENTS.md` verweist dorthin.
