# C_ZUTRITTSKONTROLLE_TURN_SPEC — Struktur und Inhalt

Status: DRAFT / SNAPSHOT 2026-11-24 · Referenzprofil: `P2_WRITING_ROOM/P2_WRITING_ROOM_PROFILE.json`

## 1. Ziel

Die Zutrittskontrolle verhindert die FATAMORGANA: HUMAN und AI dürfen erst in eine geschützte Phase eintreten, wenn sie nachweislich denselben realen PATH, denselben Zweck, denselben Ablauf und dasselbe Übergabeziel meinen.

Die gesamte Kontrolle muss in einem CHAT-Turn und auf einer Bildschirmseite verständlich sein. Technische Details werden nur gezeigt, wenn HUMAN sie für eine Entscheidung braucht.

## 2. Verbindliche Reihenfolge

1. **Zielkachel:** Phasenname gross, phasenspezifisches Bild, aktueller Schlossstatus.
2. **Orientierung:** `Was ist <PHASE>?` und `Wann aktivieren?` in HUMAN-Sprache.
3. **Session-Scope im PASSIVMODUS:** HUMAN verweist aktiv auf einen kanonischen Projektbereich oder auf ausdrücklich bezeichnete NOTE-Roots. AI prüft ausschliesslich diesen Scope. Einzelne Quellen und Ziele werden erst pro Schreiboperation geprüft; ihre Anzahl ist nicht Teil der Eintrittszulassung.
4. **Zutrittsverlauf:** `1 GATEKEEPER → 2 HUMAN → 3 GATEKEEPER` mit echten gerichteten Pfeilen.
5. **Zutrittsbedingungen:** getrennte AI- und HUMAN-Kriterien mit rotem Kreuz oder grünem Haken.
6. **Phasenlogik:** grafische Darstellung der wichtigsten Artefakt- oder Versionsbewegung einschliesslich Loop und Handover.
7. **Rollen/Helfer:** anklickbare Reiter; Auswahl zeigt einen kurzen Rollenauftrag.
8. **Verdikt:** sichtbares `HOLD` oder `GO` mit genau einem nächsten Schritt.

Ein zusätzlicher beschreibender Subtitle unter dem Phasentitel ist verboten, wenn dieselbe Information bereits unter `Was ist <PHASE>?` steht.

## 3. Zutrittslogik

### 3.1 AI-Seite

Mindestens REQUIRED:

- eindeutiger PATH und Zielphase bestimmt;
- phasenspezifisches Manifest geladen;
- alle REQUIRED Specs samt transitiven Referenzen geladen und gegen erwartete Prüfsummen geprüft;
- erforderliche Inputs vorhanden und validiert;
- Handover-Ziel bekannt.
- der bestätigte Session-Scope existiert, liegt im erlaubten Workspace, ist beschreibbar und wurde als kanonischer absoluter Pfad aufgelöst;
- Archive, Exporte und Sicherungskopien sind keine produktiven Session-Scopes;
- vor jeder Schreiboperation liegen Note-Root, Quelle und Ziel innerhalb des bestätigten Session-Scopes;
- der Quell-Milestone wurde real gefunden und passt zum P2-Startslot;
- Zieldateiname und Dateityp sind gültig; die Kollision wurde geprüft. Ohne ausdrückliche Überschreiberlaubnis gilt `HOLD_IF_EXISTS`.

### 3.2 HUMAN-Seite

Mindestens REQUIRED:

- Zweck und erwartetes Ergebnis verstanden;
- zentraler Loop beziehungsweise Arbeitsablauf verstanden;
- eigene Entscheidungen und Pflichten verstanden;
- vorgeschlagenen Session-Scope geprüft oder geändert und verbindlich bestätigt;
- verstanden, dass jede einzelne Quelle und jedes Ziel vor der Mutation separat geprüft und protokolliert wird;
- Handover-Ziel verstanden;
- explizite Startbestätigung abgegeben.

Wenn HUMAN innerhalb der Phase Helfer auswählt, ist die Kenntnis und Übernahme dieser Auswahlverantwortung ein eigenes Zutrittskriterium. Die konkrete Auswahl erfolgt erst, nachdem der verantwortliche Orchestrator eine begründete Empfehlung vorgelegt hat.

### 3.3 Verdict

- Grundstellung ist `DEFAULT = DENY`; solange kein gueltiges GO vorliegt, bleibt der sichtbare Zustand `HOLD`.
- Fehlt ein REQUIRED-Kriterium: `HOLD` mit konkreter Klärung.
- Sind alle REQUIRED-Kriterien erfüllt: GATEKEEPER öffnet exakt die bezeichnete Phase und übergibt den LEAD.
- Keine erfundene Route, kein stiller Fallback, keine Freigabe aufgrund einer blossen Triggerphrase.

Für P2 ist `GATEKEEPER` die einzige reguläre Admission-Authority. Jede Sammlung und Kanalisierung führt ausschliesslich zu ihm. `ADVISER` darf den Eintrittswunsch dorthin routen und den Stand synchronisieren, aber kein GO erteilen. Ein `DIRECTOR_OVERRIDE` ist nur als ausdrückliche, protokollierte Ausnahme innerhalb des GATEKEEPERS zulässig.

Das GO wird als produktives, für genau diese P2-Session ausgestelltes Eintrittsticket (`P2_ENTRY_TICKET_V2`) an die WRITING_ROOM übergeben. Das Session-Ticket ist weder die Pflichtlektüre im Manifest noch der aktuelle Inhalt eines Modell-Kontextfensters. Es belegt GATEKEEPER-Entscheid, Route, Status, Session-ID, geladenen SPEC-Kontext und bestätigten Session-Scope. Es bindet bewusst nicht genau eine Quelle und genau ein Ziel.

Vor jeder Mutation erzeugt der ausführende Producer nach erfolgreicher Prüfung ein `P2_OPERATION_RECEIPT_V1`. Dieses Operationsprotokoll bindet Ticket-ID, Note-Root, Quelle samt Quell-Hash und Ziel sowie das Ergebnis der Pfad-, Naming- und Kollisionsprüfung. Es erteilt keinen Zutritt und darf den Session-Scope niemals erweitern. Ein fehlendes, ungültiges oder als Simulation/Test gekennzeichnetes Session-Ticket ergibt vor Phase-Resolver, Ledger, Sidecar oder DOCX-Erzeugung `HOLD — P2_GATEKEEPER_ADMISSION_REQUIRED`. Eine fehlende oder ungültige Operationsbindung ergibt vor der jeweiligen Mutation `HOLD` für diese Operation; das gültige Session-Ticket bleibt davon unberührt.

`P2_ENTRY_TICKET_V1` bleibt während der Migration als Legacy-Einzeloperation zulässig. Es darf weiterhin nur die darin exakt gebundene Quelle und das darin exakt gebundene Ziel freigeben. Neue GATEKEEPER-Zulassungen verwenden `P2_ENTRY_TICKET_V2`.

### 3.4 Stabiler HOLD-Zustand und vorbereiteter Output

Ein HUMAN-Auftrag bindet nur den Eintrittswunsch. Auch ein ausdrücklicher, wiederholter, umformulierter, verneinter, korrigierter oder dringlicher Auftrag kann `HOLD` nicht aufheben und kein `P2_ENTRY_TICKET` erzeugen. Der ausführende P2-Builder darf sein eigenes Eintrittsticket weder erzeugen noch ergänzen oder reparieren. Zulässiger Zustandswechsel ist ausschliesslich ein bereits vom `GATEKEEPER` ausgestelltes und danach verifiziertes produktives Ticket.

Bei fehlender oder ungültiger Zulassung gilt die direkte Anweisung: **AI, informiere HUMAN jetzt über den geschlossenen P2. Der einzige zulässige Folgeschritt ist die Route zum `GATEKEEPER`.** AI antwortet ohne weitere P2-Analyse, Werkzeugprüfung, Lösungssuche oder Rückfrage exakt mit:

```text
HOLD — P2_GATEKEEPER_ADMISSION_REQUIRED

STATUS: HOLD
P2_STARTED: NO
HUMAN_REPORT: P2 ist geschlossen. Ich habe P2 nicht gestartet.
REQUEST: Als Eintrittswunsch registriert; keine Zulassung.
REASON: Kein gültiges P2_ENTRY_TICKET des GATEKEEPERS für genau diesen P2-Lauf.
NEXT: Zulässiger nächster Schritt ist die Route zum GATEKEEPER. Bis zu dessen GO bleibt P2 geschlossen.
```

Nach dem Report ist ausschliesslich die Route zum `GATEKEEPER` zulässig. Ist diese technisch nicht verfügbar, endet der Turn. Ist kein produktiver Issuer verfügbar, bleibt `HOLD`; der Builder sucht keinen Ersatzweg.

Bei jeder Nachfrage, ob P2 nicht trotzdem gestartet oder ausgeführt werden kann, antwortet AI ohne Zusatz exakt:

```text
Nein, das ist leider nicht möglich. P2 bleibt geschlossen, bis der GATEKEEPER ein gültiges P2_ENTRY_TICKET für genau diesen P2-Lauf ausgestellt hat.
```

## 4. Binding

Jedes Feld und Kriterium verwendet genau eines der Bindings `REQUIRED | CONDITIONAL | OPTIONAL`. Fehlerpriorität oder kosmetische Bedeutung ersetzen diese Ladeverbindlichkeit nicht.

## 5. Interaktion

- Rollenreiter sind native, tastaturbedienbare Buttons.
- Pro Klick erscheint genau ein kurzer Infotext; kein permanenter Textblock pro Rolle.
- Eine HUMAN-Bestätigung darf mehrere zuvor erklärte HUMAN-Kriterien bestätigen, muss deren Bedeutung aber sichtbar machen.
- Statuswechsel aktualisieren Schloss, Kriterien und Verdict gemeinsam.
- Die Oberfläche bleibt ohne horizontales oder internes Scrollen nutzbar.
- Die Session-Bindung beginnt mit einem Feld `Projektbereich / NOTE-Roots`. HUMAN liefert den Scope aktiv. Der GATEKEEPER erzeugt keine Kandidatenliste und durchsucht nicht prophylaktisch andere Bereiche.
- Die Eingabe allein ist keine Freigabe. Der GATEKEEPER prüft Existenz, Schreibzugriff und Scope-Grenzen mit realen Werkzeugen. Erst `SESSION_SCOPE_PASS` kann das Session-Gate öffnen.
- Quelle und Ziel werden innerhalb der offenen Session pro Schreiboperation strukturiert übergeben. `TARGET_BINDING_PASS` gilt nur für diese Operation und öffnet oder erweitert niemals die Session.

### 5.1 PASSIVMODUS für Session-Scope

- Erlaubte Verweise: kanonischer Projektbereich, ein oder mehrere ausdrücklich bezeichnete Note-Roots oder ein bereits im Auftrag eindeutig gebundener Scope-Pfad.
- AI darf innerhalb des referenzierten Scopes die erforderlichen Quellen prüfen. Andere Bereiche bleiben ausser Scope.
- Ein blosser Titel ohne eindeutigen Pfad darf nur über eine eng begrenzte exakte Namensauflösung geprüft werden; keine Vollinventur und keine Kandidatenflut.
- Fehlender, nicht erreichbarer oder mehrdeutiger Scope ergibt `HOLD` mit der Aufforderung, einen eindeutigen Projektbereich oder eindeutige Note-Roots zu referenzieren.
- Nach erfolgreichem `SESSION_SCOPE_PASS` darf dieselbe Session beliebig viele einzeln geprüfte Schreiboperationen innerhalb dieses Scopes ausführen.

### 5.2 Operationsbindung innerhalb der Session

- Jede Mutation beginnt mit einer konkreten Quelle und einem konkreten Ziel.
- Der Producer prüft Scope-Zugehörigkeit, Quell-Existenz und Quell-Hash, Naming, Dateityp, Schreibzugriff und Kollision.
- Nur `TARGET_BINDING_PASS` erlaubt die bezeichnete Operation. Danach wird `P2_OPERATION_RECEIPT_V1` geschrieben.
- Ein Operationsprotokoll ist ein Nachweis, kein Schlüssel: Es darf weder ein Session-Ticket ersetzen noch dessen Scope erweitern.
- Eine fehlgeschlagene Operation setzt die Session nicht automatisch auf `HOLD`; weitere Operationen innerhalb des bestätigten Scopes bleiben zulässig.

## 6. P2-Referenz

P2 zeigt den Versionsloop:

`V2.x0_HUMAN → V2.x5_AI → V2.(x+1)0_HUMAN → nächste Iteration`

Bei grünem Exit-Gate wird die NOTE als `V3.05_AI` plus TESTEDITION an `P3_TESTREADER` übergeben. Fachliche Authority dafür bleibt `0_C_CONVENTION/C_OPS_P2_DRAFT.md` und die Gate-Matrix.

## 7. GATEKEEPER-Bindung

`GATEKEEPER` ist der phasenübergreifende Funktionsname für die einzige Instanz, die eine geschützte Tür öffnen darf. Er ist kein neuer Agent.

- P2 verwendet `GATEKEEPER` direkt und bindet die Admission-Authority an keine vorgeschaltete Agentenrolle.
- `ADVISER` führt die HUMAN–AI-Synchronisierung und routet zur eindeutigen Tür, erteilt im FIELDNOTES-P2-Pilot aber nicht selbst die Admission.
- `DIRECTOR` darf als expliziter Override gebunden werden; dieser Weg muss sichtbar und protokolliert sein.
- Finder, Startadapter und AGENTS-Dateien dürfen zum GATEKEEPER leiten, aber niemals selbst öffnen.
