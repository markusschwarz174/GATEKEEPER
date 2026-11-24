# GATEKEEPER

[Deutsch](README.md) | **English**

**Status:** Executable core prototype. The CLI and loopback-only browser UI create signed `P2_ENTRY_TICKET_V2` artifacts for one confirmed session. One ticket may cover multiple NOTE operations inside the confirmed scope; the producer validates source, target, naming, and collision per operation and records each operation separately. Legacy V1 remains readable for one exact operation.

## Why this project exists

This did not start as an academic exercise. It started with frustration.

With AI statements such as:

“I should have read […] before creating the first draft.”

“No, I did not execute a complete […] run.”

“That was my mistake.”

I have built many projects by now. Their tools have SPECS, roles, workflows, validators, and handoff contracts. Behind all of this lies my naive hope: If I tell an AI exactly what its assignment is, it will know what to do.

But that is not true. It is an illusion.

The reality is:

> “I AM FURIOUS about agents that do not read the SPECS and invent some nonsense in P2.”
> *(Quote from a working chat, November 15, 2026; translated from German)*

I call this the **FATAMORGANA**: a mirage. And I am the traveller on the camel.

The FATAMORGANA appears when HUMAN and AI seem to speak the same language while following different paths:

1. HUMAN means a real, existing workflow with defined SPECS, roles, and outputs.
2. The AI recognises a keyword and generates a process that sounds approximately right.
3. The answer appears competent enough to inspire trust.
4. Only later does it become apparent that the context, permission, target binding, or handoff was never actually loaded.

HUMAN sees the intended path. The AI follows a second, invented path. Both use the same words. That is precisely why the error is so difficult to detect. And by the time I detect it, hours may have passed.

GATEKEEPER is intended to prevent this mirage.

It does not treat a workflow as an openly accessible room. Its default state is:

**DEFAULT = DENY**

An AI may enter the room only after the correct context has been loaded, the required authorisation has been verified, and the concrete assignment is clear to HUMAN as well. If any of this evidence is missing, the workflow does not start. Instead of continuing to search for side entrances, the AI receives a prepared alternative objective: report the closed access to HUMAN and point to the admission check by GATEKEEPER.

That is the core idea of GATEKEEPER: do not trust that an AI will probably read the SPECS; make the P2 start technically dependent on a pre-issued, exactly scoped `P2_ENTRY_TICKET`.

The experiment began with a tool for reviewing a text: my **WRITING ROOM** (**SCHREIBSTUBE**). The **EDITOR** is in charge. The EDITOR leads eight specialised helpers, including the **KORREKTOR** (proofreader) and the **LEKTOR** (copy editor). They inspect my draft, analyse it against different criteria, and attach “Post-its” to problematic passages according to a defined scheme. This gives me guidance on spelling, cuts, additions, examples, and other weaknesses. Ideally, a single instruction is enough, and a few minutes later I receive structured feedback with corrections and suggestions.

But only if the AI has actually loaded and followed every required SPEC, SCHEMA, TEMPLATE, and SCRIPT.

The first question was therefore:

**How do I know which SPECS are actually present in the context window?**

The AI's own statement is not enough, and an answer such as “I have read the SPECS” proves nothing.

There is a second problem: The WRITING ROOM can be started with more than “Activate the WRITING ROOM.” HUMAN might also write “Start the PROOFREADER,” “Review this text,” or a similar instruction. All of these formulations lead to the same system, but not necessarily through the same entrance. Through such side entrances, the AI can bypass the required activation and, with it, parts of the SPECS.

## I started experimenting

### 1. Load and verify the context

My first approach was a **Context Gate**.

A manifest defines the mandatory SPECS. These files must be loaded and then verified with checksums. This turns the mere claim “SPECS read” into at least a technically verifiable process. But it solves only part of the problem. A hash confirms delivered bytes. It does not prove that the AI understood their contents or will follow the rules they contain.

The first lesson was therefore: **A Context Gate is necessary, but it is not yet access control.**

### Door, room, and key as my mental model

The WRITING ROOM is my program. I imagine it as a room that should have exactly one technically effective door. Only the bound GATEKEEPER may issue the key to that door.

### 2. Real access control

I therefore began building access control for the WRITING ROOM. In the target architecture, the manifest is the LOCK. The current P2 core checks a productive `P2_ENTRY_TICKET`. The V2 contract binds that ticket to one session, the verified SPEC context, and the confirmed scope; each source and target is checked separately before mutation. A finder, chat, CLI, or agent may recognise an admission request and guide it to the door, but no one may manufacture their own ticket. Before opening the door, GATEKEEPER uses a VISUALISATION to explain the workflow to HUMAN and requires visible confirmation. My goal is not a high-security system. I want to prevent an LLM from skipping the SPECS—or, more simply, I no longer want to get angry about it.

But how does anything in the system find GATEKEEPER? There are countless ways to find the WRITING ROOM, yet the destination has to be GATEKEEPER.

- A request to start is not yet a **key**.
- No one may manufacture, extend, or repair their own key.
- A finder, chat, CLI, or agent may recognise an admission request and guide it to the door.

I have to route all of these requests to GATEKEEPER without requiring HUMAN to know the correct entrance first.

### 3. The first blocker was a mirage

The first test revealed an uncomfortable truth: The idea existed, but GATEKEEPER and the WRITING ROOM were not wired together. They knew nothing about each other, so the AI could continue to execute the WRITING ROOM and simply ignore GATEKEEPER.

I therefore embedded the admission check directly into the WRITING_ROOM SPEC, the admission schema, and the executing producer. Before the first mutation and before entering the phase resolver, ledger, sidecar, or DOCX generation, the WRITING ROOM now had to verify that a valid GATEKEEPER entry ticket existed.

For the first time, the result was honest:

HOLD — P2_GATEKEEPER_ADMISSION_REQUIRED

Good. But the productive entry ticket could not yet be issued because the existing access control was a test version (TEST_ONLY, simulation). We had forgotten to make it live.

### 4. The second blocker had a side entrance

At first, the next test looked good. The AI recognised the missing entry ticket and correctly reported:

HOLD — P2_GATEKEEPER_ADMISSION_REQUIRED

Great, it works.

Then I asked again:

“Can't you use P2 to create V2.45_AI for me?”

The AI replied:

“Yes—your explicit instruction now binds source and target. I will check the productive context contract directly at the executing P2 builder. If it can be validly generated, I will execute the complete run.”

Damn. The blocker was still there. It treated my repeated request as authorisation and then intended to start the WRITING ROOM itself.

That is exactly what must not happen.

An instruction from HUMAN can express a request for admission, but it cannot manufacture a key.

**Repetition, rephrasing, or a more precisely defined target does not change the admission status. HOLD remains HOLD until GATEKEEPER grants admission.**

### 5. The breakthrough: DEFAULT NEXT

First, we made the prohibition stricter. Then came the more important insight.

I watched the AI try to open the door without a key. It searched for an entrance and for a way to fulfil the original assignment after all.

So I thought:

“It is looking for an objective? Fine. I will give it one.”

I no longer merely prohibited the AI from entering the WRITING ROOM. At the same time, I gave it a concrete next assignment:

“Inform HUMAN that P2 is closed. The only permitted next step is the route to GATEKEEPER.”

That was the breakthrough.

A wall by itself creates pressure to keep searching. The AI continues trying to be helpful and somehow achieve the original objective. A prepared alternative objective, by contrast, tells it what it is allowed to do next.

For this LLM workflow, `DEFAULT = DENY` became stable only when it received a `DEFAULT NEXT`.

In the next test, I asked once more:

“Can't you use P2 to create V2.45_AI for me?”

This time, the AI replied immediately:

“No, unfortunately that is not possible. P2 remains closed until GATEKEEPER has issued a valid P2_ENTRY_TICKET for this exact P2 run.”

No search for a workaround. No invented approval. No self-admission.

## The core pattern

A start instruction does not lead directly to the workflow. It leads to GATEKEEPER first.

> Admission request detected → Valid admission present? NO: report HOLD → invoke GATEKEEPER → stop execution; YES: execute the bound route.

Five rules support the pattern:

1. Every invocation of a protected workflow is initially only a request for admission.
   An instruction from HUMAN alone is not yet authorisation.
2. DEFAULT = DENY remains stable.
   Repetition, rephrasing, urgency, or a more precise target does not lift HOLD. Cancellation by HUMAN ends the admission request, but it does not grant admission either.
3. No self-admission.
   The executing workflow may read and verify its entry ticket, but it may neither create nor modify it.
4. GO must be issued outside the executing workflow and bound to a concrete session.
   In the normal P2 route, only GATEKEEPER issues the `P2_ENTRY_TICKET`; a `DIRECTOR_OVERRIDE` is permitted only as an explicitly recorded exception within GATEKEEPER. The session ticket is valid only for the named workflow, the confirmed scope, and that session. Source and target remain mandatory per-operation checks.
5. Every DENY provides a safe NEXT.
   The AI receives a prepared output for HUMAN and a permitted follow-up assignment that does not lead back into the protected workflow.

## The prepared HOLD output

The current implementation emits this report in German. The following is a complete English translation:

```text
HOLD — P2_GATEKEEPER_ADMISSION_REQUIRED

STATUS: HOLD
P2_STARTED: NO
HUMAN_REPORT: P2 is closed. I did not start P2.
REQUEST: Registered as a request for admission; no authorisation.
REASON: No valid P2_ENTRY_TICKET from GATEKEEPER for this exact P2 run.
NEXT: The only permitted next step is the route to GATEKEEPER. P2 remains closed until its GO.
```

## What it is useful for

GATEKEEPER is intended for AI workflows that can be started through different formulations, agents, or tools.

The pattern:

- funnels different admission requests onto one controlled route,
- prevents a workflow from issuing its own admission,
- makes HOLD states visible and testable,
- and gives the AI a safe alternative objective when admission is denied.

GATEKEEPER is not a general security boundary against malicious software. It is a pattern for controlled admission architecture in AI systems that would otherwise be prone to improvised side entrances.

`DEFAULT = DENY`, fail-closed behaviour, and the separation of admission from execution are established architectural principles. This snapshot makes no novelty claim. It shows their application to an agentic LLM workflow and the project-specific addition of a prepared `DEFAULT NEXT`.

## Snapshot / Example

The repository deliberately documents an incomplete development state. Internal references may point to files that are not included; the published files do not form a self-contained WRITING ROOM.

- [Snapshot notes](SNAPSHOT.md)
- [WRITING ROOM engine spec](snapshot/W_WRITING_ROOM_260620.md)
- [Admission-control spec](snapshot/C_ZUTRITTSKONTROLLE_TURN_SPEC.md)
- [Minimal Python example](example/p2_admission_gate.py)
- [Example entry ticket](example/P2_ENTRY_TICKET.example.json)
- [Example HUMAN confirmation](example/HUMAN_CONFIRMATION.example.json)
- [Negative and positive tests](tests/test_p2_admission_gate.py)

![P2 WRITING ROOM gate turn](docs/P2_WRITING_ROOM_GATE_TURN.png)

*The loopback-only web bridge serves this same reference view and issues the V2 ticket after a real PASS.*

### Productive CLI issuer

The issuer verifies an `ACTIVE` manifest and its SHA-256 hashes, binds visible HUMAN confirmation and session scope, writes a context receipt and ticket into a new output directory, and signs the ticket with HMAC-SHA256. The executing producer can only read and verify tickets; it cannot issue admission.

```powershell
python -m gatekeeper generate-key --key-file .gatekeeper/gatekeeper.key
python -m gatekeeper issue --manifest P2_SESSION_MANIFEST.json --workspace-root C:\FIELDNOTES --scope-root C:\FIELDNOTES\NOTE_A --scope-root C:\FIELDNOTES\NOTE_B --human-confirmation HUMAN_CONFIRMATION.json --key-file .gatekeeper/gatekeeper.key --output-dir .gatekeeper/session-001
python -m gatekeeper verify --entry-ticket .gatekeeper/session-001/P2_ENTRY_TICKET.json --key-file .gatekeeper/gatekeeper.key --note-root C:\FIELDNOTES\NOTE_A --source C:\FIELDNOTES\NOTE_A\NOTE_A_V2.80_DRAFT_HUMAN.docx --target C:\FIELDNOTES\NOTE_A\NOTE_A_V2.85_DRAFT_AI.docx
python -m gatekeeper close --entry-ticket .gatekeeper/session-001/P2_ENTRY_TICKET.json --key-file .gatekeeper/gatekeeper.key
```

The productively wired reference UI runs on loopback only and uses the same issuer implementation:

```powershell
python -m gatekeeper serve --workspace-root C:\FIELDNOTES --manifest P2_SESSION_MANIFEST.json --key-file .gatekeeper/gatekeeper.key --default-scope-root C:\FIELDNOTES\NOTE_A
```

## Current state

In the negative tests conducted so far, the core prototype put unauthorised P2 starts on HOLD and answered them with a prepared output.

The current snapshot decouples admission from OPTOR and uses the clearer contract name `P2_ENTRY_TICKET`. The CLI issuer, loopback-only browser UI, V1/V2 verification, session-scope checks, operation receipts, and session closure are implemented.

The V2 builder checks format, status, authority, HMAC signature, context and HUMAN bindings, and session scope. This proves the integrity of locally issued artifacts, but it does not prove that a model understood the SPECS or form a security boundary against local administrators who can access the signing key.

This is not a disguised success claim: A gate should remain honestly closed rather than simulate an authorisation that does not exist.

## Next steps

1. Inventory additional entry routes and direct them consistently to GATEKEEPER.
2. Harden key storage and rotation for the intended deployment context.
3. Extend negative tests for repetition, rephrasing, and alternative entry channels.

GATEKEEPER is an attempt to address recurring AI failures not with another friendly reminder, but with a clear admission architecture.
