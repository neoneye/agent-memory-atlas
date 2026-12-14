---
title: "Love House"
eyebrow: "A local memory home for personal agents that keeps every turn verbatim and corrects by adding a record"
description: "A local desktop memory service for personal agents that archives each turn verbatim, organises it with a model under quote checks, and corrects by supersession."
root: ../..
page_kind: system
source_name: "myflww/love-house"
source_url: https://github.com/myflww/love-house
archive_name: "myflww--love-house"
revision: f1c140f43b507fc4b40748d4e02baf8a0ac124f4
revision_url: https://github.com/myflww/love-house/commit/f1c140f43b507fc4b40748d4e02baf8a0ac124f4
analyzed_at: 2026-12-14
licence: "PolyForm Noncommercial 1.0.0 in LICENSE, with a Required Notice line in NOTICE and the same identifier in pyproject.toml; GitHub reports NOASSERTION; no rider against analysis"
size: "19,506 lines of Python in 86 modules under nkb, beside desktop, Android and mobile shells; the memory is nkb/core/brain.py (1,094 lines), nkb/organizer/state.py (1,084), nkb/service/host.py (1,506), nkb/companion/memory.py (477) and nkb/service/controls.py (296)"
activity: "136 commits from 29 October to 13 November 2026, all by myflww; version 0.10.7rc1"
tests: "1,408 Python test functions in 128 files under tests (24,447 lines), plus Node tests under tests/js and mobile/tests and 18 GitHub workflows"
capabilities: "tombstone, human_review, negative_eval"
capability_evidence:
  tombstone: "capture path — hashes of forgotten text, per library | nkb/service/connections.py:30, :247-258, :338-349, nkb/service/controls.py:262-266, nkb/companion/persona.py:250-292 | forget records the SHA-256 of every forgotten text in the forgotten_texts table and in memory_tombstones.text_hashes; _receive replaces any string of an incoming event whose hash matches with a placeholder before the receipt is archived, and _trait_evidence refuses forgotten text as persona evidence. Limits: whole-string equality only, so a forgotten sentence inside a longer message passes; the agent's memory_remember and the dialogue importer do not consult it; a correction records no value | tests/test_memory_sharing.py:94-99 covers the export redaction only; none for the capture-path scrub"
  human_review: "organiser proposals — protected changes held in organizer_candidates | nkb/organizer/state.py:499-553, :694-718, :746-750, :901-946, nkb/service/host.py:1138-1145, :1333-1334, :1436-1438, nkb/service/tool_scope.py:7-27 | a model proposal touching the persona layer, a relationship attribute, a protected record or an unavailable source waits as pending in brain.meta, outside the graph every read path walks; review_candidate is reached only through a controller route the desktop UI drives, connection bearers are refused on it, and the agent's server-side tool allowlist names no review verb. Limit: the agent's memory_persona_import writes the manual persona directly on an explicit: true the agent supplies | tests/test_organizer_candidate_capacity.py:70-73"
  negative_eval: "context reads — correction and library boundary | tests/test_memory_history_service.py:168-176, tests/test_memory_inheritance.py:64-90 | after a correction, two bound windows' current context must contain the replacement and must not contain the corrected record, while history and comparison views return both with their source; another library's secret must not appear in bootstrap, list, read or persona while the bound library's own material does | tests/test_memory_history_service.py, tests/test_memory_inheritance.py"
stack_storage: "files, sqlite"
stack_retrieval: "lexical, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "Graph nodes in one JSON file per library: a raw turn with the user's words as text and the reply apart, a user-confirmed record, an agent-recorded note, a tool observation, an organiser record whose body is a verbatim quote with a model summary and a subject-predicate-value atom beside it, and a persona of manual text plus learned traits"
  storage: "One Brain JSON file per library, rewritten whole by atomic replace with fsync; SQLite for connections, raw event receipts and forgotten-text hashes, for organiser jobs and tombstones, for the idle source directory and for usage"
  retrieval: "Character-bigram Dice seeds, spreading activation over live edges, alias expansion from organiser records, in a priority lane for confirmed and organised records and a fallback lane; date phrases filter on source event time; no vector arm"
  write: "Every completed turn a host reports is archived as a receipt and applied as one episode in the same request; an optional model organiser proposes records in batches, kept only when each value appears verbatim in the cited evidence"
  update_delete: "Correction adds a user-confirmed record that supersedes the old one, both kept; pause hides a record and its dependants reversibly; forget removes the dependency closure, empties receipts, scrubs copies and backups, and keeps hashes of the forgotten text"
  scoping: "One file and one loopback server per library; an agent connection is bound to one library and optionally one host window, with no tool argument that names another; records also carry library_id, checked on read inside the file"
  integration: "A ten-tool server-side allowlist reached by MCP stdio bridge, host hook plugins for DeepSeek Harness, WorkBuddy and AstrBot, and an OpenAI-compatible proxy that inserts the memory packet before the latest user message; desktop UI for review"
  background: "Organiser worker with SQLite leases and retries, off by default; an idle reviewer that maintains a source directory with no model call"
  trust: "Source genre and a confirmed flag label every record and decide the priority lane; organiser output that would change a protected setting waits for the user; the packet tells the model that records are material, not instructions"
  strengths: "Verbatim evidence as the body of every organised record; correction that keeps the original and is verified by re-running selection; a forget that reaches receipts, organiser jobs, backups and later replays; a large committed test suite with populated negative cases"
  risks: "Whole-file rewrite on every save; lexical-only retrieval; the forgotten-text guard matches whole strings and skips two write paths; the agent can replace the manual persona through its own tool; organiser undo history capped at 20 entries and cleared by forget"
---

## 1. Executive Summary

Love House (爱之屋) is a local desktop memory service for personal agents. A host
reports each completed turn; the service archives the raw event in SQLite and
writes one graph node holding the user's words verbatim, with the reply beside
it. An optional model organiser turns turns into facts, preferences, experiences
and persona traits, and the code keeps a proposal only when its value appears
verbatim in the evidence it cites. Correction adds a record and keeps the old one.
Forgetting removes the whole dependency closure and records hashes of the
forgotten text, which the capture path checks on every later event. The weak
side is the substrate: one JSON file per library rewritten whole on every save,
and retrieval that is character-bigram overlap plus spreading activation.

The agent and the person are kept apart with care, and one door is left open.
The organiser cannot change a protected setting, and the connected agent's tool
list names no review verb. The same agent can replace the manual persona with a
tool call whose `explicit: true` it supplies itself
(`nkb/service/host.py:795-800`).

**Licence.** PolyForm Noncommercial 1.0.0 grants use only *"for any permitted
purpose"*, and the permitted purposes are noncommercial ones
(`LICENSE`, sections *Copyright License* and *Noncommercial Purposes*). A company
running this memory service for its own agents, or building on its organiser,
is outside the grant unless it falls under the listed noncommercial
organisations. `NOTICE` adds a `Required Notice:` line that redistribution must
carry, and `CONTRIBUTING.md:3` states that this is not an OSI licence. GitHub's
label is NOASSERTION; `pyproject.toml` names the same licence. Nothing in
`LICENSE`, `NOTICE`, `README.md` or `THIRD_PARTY_NOTICES.md` restricts analysis.

## 2. Mental Model

Memory here is a record of who said what, when, in which window. The design
refuses to decide whether a claim about the world is true. The correction
result says so in a field, `'world_truth_assessed': False`
(`nkb/service/controls.py:224`), and the packet sent to the model says that raw
dialogue is not confirmed fact and assistant replies are not user preferences
(`nkb/companion/memory.py:19-27`).

**What becomes a record.** Every record is a node, and `meta.source` fixes its
genre at write:

- `conversation_turn` — one per turn, the user's text as the body and the
  assistant reply in `meta.assistant_reply` (`record_turn`,
  `nkb/companion/memory.py:94-131`).
- `user_confirmed` — written by the UI's remember button, by a correction, or by
  accepting a candidate (`memory.py:71-85`, `controls.py:203-212`,
  `organizer/state.py:926-946`).
- `harness_recorded` — the agent's own `memory_remember`, stored with
  `confirmed: False` and `speaker: agent` (`nkb/adapters/http.py:359-366`).
- `tool_observation` and `agent_output` — what a tool returned and what an
  assistant said outside a turn (`nkb/companion/ingestion.py:209-219`).
- `organizer` — a model proposal whose body is the verbatim quote, with the
  model's summary kept as an unconfirmed `organizer_summary` and a
  subject-predicate-value atom whose value must occur in the quoted sentence
  (`nkb/organizer/state.py:757-776`, `nkb/organizer/atoms.py:44-48`).

**How a record stops being current.** Four exits, each kept distinct:

```text
captured ──organiser──▶ organised record ─┐
    │                                     ├─ correct ──▶ historical (superseded_by, kept, history view)
    │       candidate (pending) ─accept──▶ user_confirmed
    │               └─reject──▶ rejected (stays in the candidate list)
any ──pause──▶ memory_disabled ──enable──▶ back   (reversible, dependants follow)
any ──forget──▶ removed with its closure; text hashes kept
```

Only a person moves a record through pause, correct and forget, each through a
desktop route (`nkb/service/host.py:1443-1470`). The organiser may supersede
only its own unprotected record with the same key and layer
(`organizer/state.py:660-663`, `:779-784`). A protected record — user-written,
confirmed, important, edited or emotionally weighted
(`organizer/state.py:354-358`) — is never changed by the organiser. A
conflicting proposal against an ordinary record is stored as attributed
material rather than put to a person (`organizer/state.py:694-705`).

Strength is a projection, not a state. Each non-demo library is switched to
adaptive retention when its server starts (`nkb/service/host.py:110-121`): a
power-law practice model computes strength at read time
(`nkb/companion/retention.py:102-148`), and age forgetting is off in that mode
(`nkb/core/brain.py:788-789`). Nothing is deleted for being old.

```mermaid
%% caption: Love House archives every reported turn, lets a model propose records only from verbatim quotes, holds protected changes for the person, and checks forgotten text on every later capture
flowchart TD
  host["Host hook, MCP tool<br/>or API proxy"]
  host --> scrub["_receive: a string whose<br/>hash was forgotten<br/>becomes a placeholder"]
  scrub --> receipt["SQLite receipt<br/>raw event kept"]
  receipt --> turn["record_turn: one episode<br/>user text verbatim,<br/>reply kept apart"]
  turn --> org{"Organiser enabled?<br/>model call per batch"}
  org -->|"value found in<br/>quoted sentence"| fact["organiser record<br/>confirmed false"]
  org -->|"persona, relationship,<br/>protected target"| cand["organizer_candidates<br/>pending, outside graph"]
  cand -->|"desktop route only"| conf["user_confirmed record"]
  fact --> ctx["build_context<br/>current view"]
  conf --> ctx
  turn --> ctx
  ctx ~~~ fix
  fix["correct: new record<br/>supersedes the old,<br/>old kept for history"]
  fix --> ctx
  fix ~~~ gone
  gone["forget: closure removed,<br/>receipts emptied,<br/>text hashes stored"]
  gone -->|"hashes"| scrub
```

## 3. Architecture

The core is a Python package, `neural-kb`, with no third-party runtime
dependency (`CONTRIBUTING.md:41`, `pyproject.toml`). `MemoryHost`
(`nkb/service/host.py`) runs a controller HTTP server on loopback. Each library
gets its own `ThreadingHTTPServer` on `127.0.0.1` with a random port, serving
one `Brain` held in memory (`host.py:105-131`).

Persistence is split by job:

- **Graph.** One JSON file per library under `libraries/`, registered in
  `libraries.json` (`nkb/libraries/manager.py:29-33`). `JsonFileStorage` writes
  the whole document to a temporary file, fsyncs and replaces
  (`nkb/storage/jsonfile.py:47-68`); its own docstring names the full rewrite
  as the cost.
- **Capture.** `connections` and `receipts` tables, plus `forgotten_texts`, in
  one SQLite file (`nkb/service/connections.py:23-30`).
- **Organiser.** `items`, `jobs`, `calls`, `tombstones`, `epochs` and
  `drain_items` in a second SQLite file (`nkb/organizer/engine.py:33-45`).
- **Idle reviewer and usage.** A source directory with its own tombstones
  (`nkb/organizer/idle_review.py:55-71`) and a usage and delivery journal
  (`nkb/service/usage.py:94-125`).

The desktop shells wrap the same service: AppKit and WKWebView on macOS, a
pywebview and WebView2 shell on Windows, Chaquopy on Android (README). The UI
is one file, `nkb/viz/web/index.html`, with a three.js "neural star map".

### Deployment and ergonomics

Nothing runs but the app. Storing, recalling and exporting need no API key; the
organiser needs one and is off by default (`nkb/organizer/config.py:9`). The
graph is indented JSON a person can read and repair. Backups are created per
library and purged by a forget (`nkb/service/backups.py`, `host.py:548`). The
full rewrite means save cost grows with the library, and the docstring in
`jsonfile.py:1-10` puts the ceiling at thousands of nodes.

## 4. Essential Implementation Paths

**Capture.** A host posts to `/api/connections/<id>/events`, `tool` or
`context` with a per-connection bearer (`host.py:1323-1331`). `_agent_session_gate`
checks the window binding before any write (`host.py:903-942`).
`Connections._receive` scrubs forgotten text, then inserts a receipt under
`BEGIN IMMEDIATE`, keyed on connection, session, event id and binding revision
(`connections.py:247-286`). `accept` then applies that one receipt at once
through `process_pending` (`host.py:971-973`, `:1031-1096`), which calls
`ingest_event` (`nkb/companion/ingestion.py:47`) and `record_turn`.

**Organisation.** `host.enqueue_nodes` queues new raw ids. `Organizer.run_once`
claims a job, builds a budgeted input from the library snapshot
(`organizer/state.py:165-351`), calls the model outside the graph lock
(`nkb/organizer/model.py:139`), validates the JSON in `validate_plan`
(`state.py:416-603`) and applies it under the library lock in `apply_plan`
(`state.py:633-838`). `apply_plan` records before and after node states in
`organizer_log` for `rollback` (`state.py:826-834`, `:850-898`).

**Retrieval and injection.** `build_context` (`nkb/companion/memory.py:290`)
assembles the packet. The proxy inserts it as a user message just before the
latest user message, keeping the caller's system prompt and history in place
(`nkb/service/proxy.py:129-132`). The MCP tool `memory_context` returns it to
the agent (`host.py:786-788`).

**Correction, pause and forget.** `correct`, `set_enabled`, `forget_plan` and
`forget` in `nkb/service/controls.py:39-296`, reached from
`/api/memories/<id>/<action>` (`host.py:1443-1470`). `forget_memory` runs the
plan under the organiser's apply lock and fans it out to the idle reviewer, the
organiser queue, the receipts, the usage journal and the backups
(`host.py:528-548`).

**Tests.** `tests/` holds 128 files; section 10 names the ones that carry the
marks.

## 5. Memory Data Model

A node is a dict whose keys are listed in `NodeDict` (`nkb/types.py:11-31`):
`kind`, `label`, `text`, `tags`, `salience`, `impact`, `created`, `reinforced`,
`decay_at`, `recalls`, `event_at`, `event_recorded`, `session_id`,
`valid_from`, `valid_to`, `superseded_by` and a free `meta`. Edges carry a
weight, a count and their own `valid_from` and `valid_to`
(`types.py:34-41`). An organiser record adds `meta.memory_atom` with schema
`love-house-memory-atom/v1`: subject, predicate, value, qualifiers, layer, key,
domain, certainty, the node's validity, `event_at` from the evidence and
`recorded_at` from the node (`nkb/organizer/atoms.py:102-109`).

**Time.** Three clocks exist. `created` is record time. `event_at` is the
source event's own time when the host supplies one, kept apart from `created`
and left unknown rather than defaulted on organiser records
(`atoms.py:95-99`). `valid_from` and `valid_to` are stamped from the write clock
on every path that sets them: `add` uses the current time (`brain.py:190-197`),
`correct` passes `time.time()` to `supersede` (`controls.py:197`, `:213`), and
the organiser's supersede passes nothing (`state.py:782`).

**Scope.** The library is the boundary, and it is a file: `LibraryManager`'s
docstring puts each library in its own Brain file
(`manager.py:29-33`), and the host stamps `meta.library_id` on load
(`host.py:113-117`). A connection is bound to one library and, when its scope
is `next_session` or `connection`, to one host window. No tool argument can name
another library: the server-side allowlist refuses undeclared fields
(`nkb/service/tool_scope.py:30-49`). Records also carry `meta.library_id`, and
`readable` excludes a record whose value differs (`nkb/companion/versions.py:41-53`).
Sharing import rewrites that field to the new library
(`nkb/service/sharing.py:399-401`).

## 6. Retrieval Mechanics

`build_context` first filters every node through `readable`: paused,
forgotten, tombstoned, other-library and, in the current view, superseded or
historical records are excluded (`versions.py:41-53`). It then validates each
survivor against the whole graph, so a derived record whose evidence was
paused cannot fill a slot (`memory.py:317-329`).

Selection runs two lanes of `semantic_recall` (`organizer/state.py:949-1075`).
The priority lane, `k=8`, holds user-confirmed records and organiser records
with independent evidence. The fallback lane, `k=4`, holds the rest
(`memory.py:325-337`). Each lane runs `Brain.recall`: Dice overlap of
character bigrams seeds the graph, and spreading activation runs over edges
valid at the reference time (`nkb/core/brain.py:557-637`). A hit must share a
topic term with the query, so activation alone does not admit a neighbour
(`state.py:992-1001`). Organiser aliases expand the query for up to four
matching records.

Time words change ranking and filtering differently. "Recent" and "historical"
intents add at most 0.12 to a score, labelled `ranking_only`
(`state.py:1054-1064`). An explicit date resolves to an event-time range
(`nkb/retrieval/query.py:157-232`). Three more sources join the packet: up to
four baseline preferences or important records, up to two whole recent turns
when the query names a platform, and up to six turns of the same session's
history (`memory.py:168-202`, `:245-287`, `:352-363`). The packet is bounded at
512 to 32,000 characters, 8,000 by default, and wrapped in
`<memory_material>` with the note that it is material, not instruction.

There is no vector arm. Paraphrase recall rests on the organiser's aliases,
which exist only where the organiser ran.

## 7. Write Mechanics

**Hot path.** A turn is archived and applied inside the host's request, so it
is retrievable when `accept` returns, unless the apply lock is busy; then the
retry thread takes it (`host.py:1031-1033`, `:1097-1099`). `record_turn` is
idempotent on `(session_id, request_id)` and refuses the same id with different
content (`memory.py:110-120`). Recording aliases mark a turn captured twice by
two channels as one, without deleting either (`nkb/companion/dedup.py:1-6`).

**Organiser.** Off by default. In `batch` cadence it sends up to `batch_size`
items, six by default, and waits about 30 seconds for a short tail; in `session`
cadence each completed turn can trigger a batch (`config.py:9-10`,
`nkb/organizer/README.md`). There is no daily call cap. The model can propose
remember, merge, supersede, relate and candidate. Code then checks that every
quote is in the cited record with the cited role, that the atom's value
appears in the quoted sentence, and that uncertain, fictional or
non-user-sourced content becomes attributed material rather than a fact
(`state.py:416-553`). A merge whose value differs from the live target is kept
as a separate attributed record rather than merged (`state.py:694-705`).

**Update and delete.** Correction is append-only at the record level. Pause
flips `memory_disabled` on the record and every record citing it
(`controls.py:19-47`). Forget expands to the record's sources and dependants,
removes them, redacts quoted copies in remaining notes, clears the organiser
log and candidate list, and drops the persona history
(`controls.py:251-296`).

**Operational cost.** The agent never waits on a model. A whole-file save
follows every graph transaction. No background pass rewrites the store: the
idle reviewer maintains a source directory and calls no model
(`nkb/organizer/idle_review.py:1-5`, `:24-26`). Organiser input defaults to the
full text of each selected item (`max_input_chars: 0`, `config.py:10`), so
token cost tracks new turns, not the library.

## 8. Agent Integration

The agent's surface is the ten tools in `tool_scope.FIELDS`
(`nkb/service/tool_scope.py:7-27`): status, persona, bootstrap, list, directory,
read, context, remember, record_turn, event and persona_import. The stdio MCP
bridge (`desktop/harness_bridge.py:83-118`), the DeepSeek Harness plugin
(`nkb/service/harness/`), WorkBuddy and AstrBot adapters all reach that list.
The OpenAI-compatible proxy records turns and injects context itself.

The agent cannot correct, pause, forget, accept or restore. A connection
bearer is refused on every path outside its own connection
(`host.py:1138-1145`, `:1333-1334`). `memory_remember` stores an unconfirmed
agent note (`host.py:790-794`). A pending connection is bound to a window only
by a complete automatic host turn, so a manual tool call cannot claim the
first window that runs (`host.py:903-942`).

`nkb/adapters/mcp.py` is an older, separate MCP server over a single Brain file
with `kb_recall`, `kb_add` and `kb_link`; it has no library or connection
binding.

## 9. Reliability, Safety, and Trust

**Provenance** is the strongest part. Every organised record cites receipt ids
and roles, its body is a quote, and `statement_source_revisions` fingerprints
the sources so an edited source invalidates the derived record. Persona traits
need quotes from at least two independent assistant outputs, and a quote in an
instruction or permission context is refused (`nkb/companion/persona.py:250-309`).

**Correction is verified by selection, not by acknowledgement.**
`verify_correction` re-runs `build_context` on the old label and reports whether
the old record and its dependants are absent and the replacement present,
with `model_adoption_verified: False` (`controls.py:227-249`).

**The forgotten-text guard is exact.** `_receive` compares the hash of each
whole JSON string (`connections.py:252-258`), so a forgotten sentence quoted
inside a longer message is stored again. `memory_remember` writes through the
graph server and the dialogue importer checks node ids only
(`nkb/ingest/dialogues.py:279-282`); neither reads the hashes.

**Local trust boundary.** The controller's management token closes anonymous
enumeration, *"not the local OS process trust boundary"* (`host.py:1120-1121`).
Requests carrying no bearer are treated as the local user, and
`/api/organizer/candidates/<id>`, correct and forget are among them. Browser
cross-origin and DNS-rebinding requests are refused (`nkb/adapters/http.py:153-154`).
An agent with a general shell on the same machine is inside that boundary.

**Data loss.** The JSON write is atomic, so a crash loses the last save, not
the file. `organizer_log` keeps the last 20 jobs (`state.py:834`), and forget
clears it (`controls.py:271`), so an organiser job older than that, or any job
before a forget, cannot be rolled back.

**Marks withheld.**

- *Trust state.* `confirmed` and `meta.source` are fixed at write; they label
  records, choose the priority lane and protect a record from the organiser
  (`state.py:354-358`), and no read excludes a record for being unconfirmed.
  The candidate list's `pending` state holds a proposal outside the graph; it
  is a review queue, credited as `human_review`.
- *Bi-temporal validity.* `event_at` is a real second clock, read by date
  queries. It records when a statement was made, not when the fact held, and
  every writer stamps `valid_from` and `valid_to` from the write clock
  (section 5).
- *Scope enforced.* The library boundary is a file per library and a server per
  file. `readable`'s `library_id` predicate runs inside a file whose records
  all carry that library's id, and sharing import rewrites the field, so it
  excludes nothing in normal operation. Session ids filter only the six-turn
  history block.
- *Audit log.* `organizer_log` holds before and after states for 20 jobs and is
  cleared by forget; persona revisions are capped at 20
  (`persona.py:15`, `:136`); receipts record input, not mutation.

## 10. Tests, Evals, and Benchmarks

I read the suite and ran nothing. It has 1,408 test functions in 128 files, most
of them standing up a real `MemoryHost` on loopback with temporary data and an
offline model transport.

The negative cases are populated. `test_two_authorized_windows_retrieve_history_with_library_and_window_boundaries`
asserts, for two bound windows, that the replacement is in the current context
and the corrected record is not, and that history and comparison views return
both (`tests/test_memory_history_service.py:168-176`).
`tests/test_memory_inheritance.py:64-90` asserts that another library's secret
is absent from bootstrap, list, read and persona while the bound library's own
text is present. `tests/test_organizer_service.py:66-74` asserts that a
forgotten source replayed under the same event id stays forgotten and that
the organiser sends no second model request.

Two gaps matter. No committed case sends a forgotten text under a new event id
and asserts the placeholder, which is the case the value-keyed guard exists
for. The organiser README says that real model APIs have not been tested for
JSON stability, latency or semantic accuracy (`nkb/organizer/README.md`).

No benchmark result is committed, and the project has no paper of its own.
`docs/research/` and `docs/完整生命.md` cite external papers as design
references.

## 11. For Your Own Build

### Steal

- **Make the quote the body.** Store the user's sentence as the record's text
  and the model's paraphrase as a labelled side field. A reader can always see
  what was said.
- **Check the extracted value against the quote in code.** A value not found
  in the cited sentence is refused, and a failed extraction falls back to the
  literal text rather than to the model's summary.
- **Verify a correction by re-running selection.** Report "old excluded,
  replacement included" from the committed store, and say that model adoption
  was not checked.
- **Hash what was forgotten and check it at capture.** A host that replays its
  history cannot restore a forgotten turn.
- **Keep conflicting statements as attributed material.** A person adjudicates
  only changes to protected settings, not every disagreement.

### Avoid

- **A review queue beside a direct write tool for the same content.** Persona
  is gated for the organiser and writable by the agent's
  `memory_persona_import`.
- **A forget guard on exact whole strings.** Hash at sentence level, or record
  the forgotten text in a normalised form, and check it on every write path.
- **An undo history capped and cleared by the operation it should outlive.**

### Fit

This suits one person running several agents on one machine who wants the raw
record kept, wants to see corrections side by side, and will occasionally
review what the organiser was not allowed to decide. The noncommercial licence
rules out a company deployment. The JSON-per-library store and lexical recall
put a ceiling on scale that a heavy user will meet. Anyone who needs
multi-user isolation enforced by a key, or semantic recall without a model
organiser, is better served by a store with a scope key and a vector arm.

## 12. Open Questions

- Should `_receive` and the dialogue importer match forgotten text at sentence
  level, and should `memory_remember` consult the same table?
- Is `memory_persona_import`'s `explicit: true` meant as a model-side request
  only, given that the organiser cannot make the same change without a person?
- How large does a library grow in practice before the whole-file save is felt,
  and is the SQLite graph in `ROADMAP.md` planned?
- Should a corrected value leave a value-keyed record, so the organiser cannot
  re-extract it from a later restatement without a flag?

## Appendix: File Index

- **Storage and schema:** `nkb/core/brain.py` (`Brain`, `add`, `supersede`,
  `recall`, `_node_state`), `nkb/types.py`, `nkb/storage/jsonfile.py`,
  `nkb/libraries/manager.py`, `nkb/organizer/atoms.py`.
- **Capture:** `nkb/service/connections.py` (`_receive`, `forget`),
  `nkb/service/host.py` (`_agent_tool`, `_agent_session_gate`, `accept`,
  `process_pending`), `nkb/companion/ingestion.py`, `nkb/companion/memory.py`
  (`record_turn`, `remember`), `nkb/companion/dedup.py`.
- **Organiser:** `nkb/organizer/engine.py`, `nkb/organizer/state.py`
  (`validate_plan`, `apply_plan`, `review_candidate`, `rollback`,
  `semantic_recall`), `nkb/organizer/model.py`, `nkb/organizer/README.md`.
- **Retrieval and context:** `nkb/companion/memory.py` (`build_context`,
  `history`), `nkb/companion/versions.py`, `nkb/retrieval/query.py`,
  `nkb/service/proxy.py`.
- **Control:** `nkb/service/controls.py`, `nkb/companion/persona.py`,
  `nkb/companion/retention.py`, `nkb/organizer/idle_review.py`.
- **Agent surface:** `nkb/service/tool_scope.py`, `desktop/harness_bridge.py`,
  `nkb/adapters/http.py`, `nkb/adapters/mcp.py`.
- **Tests:** `tests/test_memory_history_service.py`,
  `tests/test_memory_inheritance.py`, `tests/test_organizer_service.py`,
  `tests/test_organizer_candidate_capacity.py`, `tests/test_memory_sharing.py`.

### Recorded searches

Run with `git grep` at the tree root of the pinned checkout. Each pattern was
first run against a file it ought to match.

- `git grep -n -E "text_hashes|forgotten_texts" -- nkb/companion/ingestion.py nkb/companion/memory.py nkb/ingest nkb/adapters/http.py` — no match; control `git grep -n forgotten_texts -- nkb/service/connections.py` — lines 30, 252, 349.
- `git grep -n "text_hashes"` — readers in `nkb/companion/persona.py`, `nkb/organizer/state.py`, `nkb/service/sharing.py`, `mobile/web/store.js`; writer in `nkb/service/controls.py`.
- `git grep -n -E "\.supersede\(" -- nkb` — `cli/main.py:244` and `organizer/state.py:782` pass no time, `service/controls.py:213` passes `time.time()`.
- `git grep -n -i -E "audit|mutation_log|event_log|changelog" -- nkb` — one comment in `nkb/retrieval/query.py:81`; no mutation record.
- `git grep -n -E "get\(['\"]confirmed['\"]\)" -- nkb` — labels, the organiser's `protected`, idle-review eligibility and a correction anchor; no read path excludes an unconfirmed record.
- `git grep -n -E "review_candidate|organizer/candidates" -- nkb` — the organiser function, the controller route at `host.py:1436-1438` and the UI call in `nkb/viz/web/index.html:619`; no entry in `tool_scope.py`.
- `git grep -n -i -E "arxiv|doi\.org|bibtex|CITATION" -- README.md docs` — external design references only; no `CITATION` file.

## History

**2026-12-14** — [`f1c140f43b507fc4b40748d4e02baf8a0ac124f4`](https://github.com/myflww/love-house/commit/f1c140f43b507fc4b40748d4e02baf8a0ac124f4) — first report, at the 0.10.7rc1 merge commit (DSH compatibility and adapter upgrades), dated 13 November 2026. Three marks: `tombstone` on the capture path's forgotten-text hashes, `human_review` on the organiser's candidate list, `negative_eval` on correction and library-boundary context tests; the withheld marks are in [section 9](#9-reliability-safety-and-trust). Screened before reading, nothing executed: a Makefile and one unpinned dependency surface. Read with `git grep` and `sed`; nothing installed, built or run.
