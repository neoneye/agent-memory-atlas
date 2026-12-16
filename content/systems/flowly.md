---
title: "Flowly"
eyebrow: "An evidence gate in front of a governed lifecycle"
description: "A personal AI agent whose memory gate admits only what the owner's quoted words support, then governs it with statuses, audit and review."
root: ../..
page_kind: system
source_name: "Nocetic/flowly"
source_url: https://github.com/Nocetic/flowly
archive_name: "Nocetic--flowly"
revision: 631659ad62c586b8c4a3af3f9f51b7c4b123193a
revision_url: https://github.com/Nocetic/flowly/commit/631659ad62c586b8c4a3af3f9f51b7c4b123193a
analyzed_at: 2026-12-16
licence: "Apache-2.0"
size: "277,799 lines of Python in the flowly package; flowly/memory is 8,059 of them"
activity: "1,296 commits on main by one contributor, 25 June – 15 December 2026"
tests: "8,971 pytest functions in 187,248 lines"
capabilities: "tombstone, trust_state, bitemporal, audit_log, negative_eval"
capability_evidence:
  tombstone: "a value the owner rejected is matched by text similarity before a gated write, and blocks it until the owner states it again later | flowly/memory/governance.py:942-957; flowly/memory/gate.py:381-409,473-484,519-525; flowly/memory/coordinator.py:490-510,787-792; flowly/memory/dreamer.py:656-674 | `owner_rejected_items` returns every `rejected` row whose audit trail shows `actor=user`, with the time. `admit` drops a proposal whose text has trigram similarity of 0.72 or more and the same set of numbers, unless the owner's quote sits in a message sent after the rejection. `memory_append`, `knowledge_graph add`, the dreamer and the importer read it; a failed lookup sends an active verdict to review | tests/test_memory_gate.py:139-158; tests/test_memory_gate_guarantees.py:94-127; tests/test_memory_update_and_forget.py:68-79 | a paraphrase below the threshold walks past; a voice note counts as said now, after any rejection; the agent's `memory_forget` records the owner's no on any quote found in the owner's messages; Obsidian ingest and `write_file` to MEMORY.md do not consult it"
  trust_state: "governance items carry a six-value status, and the prompt, the graph summary and the recall tool state only active rows | flowly/memory/governance.py:49-87; flowly/memory/summary.py:51-90,124-153,230-258; flowly/memory/coordinator.py:248-288,1133-1146; flowly/agent/context.py:1227-1303 | the transition table raises on any unlisted move. A governed `memory_append` writes no note of its own: `MEMORY.md` is rendered from active items, `withhold_retired_notes` drops any note outside the generated block whose governed item is not active, and the graph summary leaves out every triple whose governed fact is not active | tests/test_memory_corrections_hold.py:225-241 | `knowledge_graph query` and `search` return every triple, the agent's unquoted working notes and queued facts included; when the filtered graph summary is empty the context builder falls back to the raw summary; a CLI reject leaves the generated block stale until the next regeneration"
  bitemporal: "knowledge-graph triples carry a validity interval beside the extraction instant, and the query paths filter on the validity pair | flowly/memory/knowledge_graph.py:47-58,246-273,318-373 | `triples` has `valid_from` and `valid_to` for when the fact held and `extracted_at DEFAULT CURRENT_TIMESTAMP` for when the row was written. The agent's `knowledge_graph` tool passes `valid_from` on add and `ended` on invalidate, and `query`/`search` take `as_of`, which filters `valid_from <= as_of` and `valid_to >= as_of` | unknown | the governance close path (`SqliteKGMirror.supersede`) writes today's date into `valid_to`, which is record time in the validity column; `merge_entities` deletes duplicate triples; the governance item's `valid_to` is an expiry the gate sets, not a validity time; no test exercises `as_of`"
  audit_log: "memory_audit is an append-only row per creation and per status transition, with actor and reason | flowly/memory/governance.py:236-244,629-641,730,775 | `add_item` writes a `None → status` row and `transition` writes a `from → to` row inside the same lock and commit as the change, on every path: gate, live hook, dreamer, importer, Obsidian ingest, consolidation, cleanup, CLI and feature RPC. No statement in the tree updates or deletes from `memory_audit` or deletes from `memory_items` | unknown | `update_fields` writes no audit row, so `correct` on an active item, confidence changes and `replace`'s end date leave no trace in it; `editor_correct` writes a same-status row without the old text; the actor is a constant chosen by the call site, and the agent's `memory_feedback` and `memory_forget` record `actor=user`"
  negative_eval: "a secret item must not appear in recall, an unaccepted vault candidate must not be recalled, and a rejected note must not appear in the assembled prompt, each beside a positive control | tests/test_memory_coordinator.py:110-120; tests/test_obsidian.py:207-243; tests/test_memory_corrections_hold.py:225-241,262-279 | `test_recall_excludes_secret_includes_normal` asserts `likes tea` is recalled and `ssn` is not. The Obsidian pair asserts nothing is recalled before acceptance, one item after, and none after a reject. `test_the_chat_prompt_states_memory_once_and_without_retired_notes` builds the real memory block and asserts the graph fact appears once, an unrelated note appears, and the rejected note does not; the panel test asserts a fact present in `MEMORY.md` before an RPC reject is absent after | the hook fixture in `test_memory_corrections_hold.py` passes no governor, so those cases exercise the verdict-less branch; no test drives a CLI reject to the prompt"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A governance item (kind, text, status, tier, durability, privacy level, the owner's quote and message id, expiry) rendered into MEMORY.md, or wrapping a knowledge-graph triple or an Obsidian note"
  storage: "Three SQLite files in the profile data directory (governance store with audit and gate log, temporal knowledge graph, FTS and embedding index) plus workspace MEMORY.md and dated daily notes"
  retrieval: "MEMORY.md's generated block of active items and a filtered 20-entity graph summary injected every turn, all of it by default; memory_recall by confidence or a lexical query; memory_search BM25 plus cosine over memory markdown with governed matches first; knowledge_graph query with as_of"
  write: "One admission gate for every writer but Obsidian ingest: the agent's memory_append and knowledge_graph add need a quote found in the owner's messages; a background dreamer over owner messages; ChatGPT and Gemini import; voice-call notes; Obsidian ingest straight to review"
  update_delete: "Status transitions only: memory_forget or a user reject marks rejected and closes the triple; replace and same-key facts supersede; graph invalidate and expiry mark stale; LLM-proposed merge, supersede and stale ops skip the owner's own memories; undo reopens"
  scoping: "Physical: one data directory per profile. A scope column (owner or agent) is written and never read by a query; secret items are excluded from recall and the generated block, sensitive ones from recall unless requested"
  integration: "In-process tools in the Flowly agent loop across the TUI and messaging channels; flowly memory CLI; TUI review panel; desktop feature RPC; an MCP tool runtime grants memory_search, memory_get, memory_append and memory_forget to an engine running the agent's turn"
  background: "Dreamer on idle (30 minutes), daily (03:30), every 10 user turns and before sleep; LLM consolidation every 50 turns or 30 minutes when dirty; expiry retires ended items; one-time cleanup queues pre-gate memories for review; MEMORY.md regenerated once at turn end"
  trust: "Six-state status machine with an enforced transition table; admission by the owner's quote, numbers the owner gave, and the writer's stated/inferred reading; owner rejections matched by text similarity block re-entry; injection scan fails closed to review"
  strengths: "Admission rests on a quote found in the owner's own messages; the prompt states only active items and withholds retired notes and triples; owner rejections block re-extraction on the chat, graph, dreamer and import paths; the LLM only proposes consolidation ops and a validator applies them; enforced transition table with an audit row per move"
  risks: "Active versus review is decided by the writing model's own stated or asked label; asked is checked before the import rule; memory_forget accepts any quote of the owner's; write_file to MEMORY.md bypasses the gate; calibration floors and commit_mode have no reader; text and confidence edits are unaudited"
---

## 1. Executive Summary

Flowly is a self-hosted personal agent — a terminal UI, a gateway speaking to
Telegram, Slack, WhatsApp, Discord and other channels, voice calls, cron,
skills and an MCP server — and this report covers only its memory subsystem.
A SQLite governance store is the record: every memory is an item with a
status, a tier, an expiry, a privacy level and the owner's words it rests on.
`MEMORY.md` is rendered from the active items, and a temporal knowledge graph
holds subject-predicate-object triples whose governed copies follow the same
states.

What is notable is the admission gate every writer but Obsidian ingest
passes (`flowly/memory/gate.py`). A proposal must quote a line found in one of the
owner's own messages, carry no number the owner did not give, name none of the
agent's tools, and not match anything the owner rejected. What survives is
active if the writer reads it as stated, and queued for the owner if inferred.
Status moves go through a transition table that raises on anything unlisted,
each writes an audit row, and the prompt states only active items.

What is weak is that the labels deciding active or queued — `stated`, `asked`,
`about`, `durability` — are the writing model's own reading. The gate verifies
that the owner said the words, not what they meant. The agent's
`memory_forget` checks only that its quote is some line of the owner's.
`write_file` to `MEMORY.md` is outside the gate.

Five marks: `tombstone`, `trust_state`, `bitemporal`, `audit_log` and
`negative_eval`; section 9 names what each leaves open and why
`human_review` and `scope_enforced` are withheld.

## 2. Mental Model

A memory is a governance item. It carries its text `inline`, or wraps a graph
triple (`kg_triple`), an Obsidian note, or a pre-gate `MEMORY.md` note
(`flowly/memory/governance.py:95`). Its status is one of `candidate`,
`active`, `needs_review`, `stale`, `superseded` and `rejected`, and
`transition()` refuses any move the table does not list (`:49-87`,
`:734-777`). `rejected` is terminal; `superseded` returns to `active` only
through undo.

**A thing becomes a belief by passing the gate on the owner's words.** Every
writer hands `admit` a proposal: text, a quote, and its reading of the text
(`gate.py:434-535`). The quote must be found, in order, in an owner-role
message with machine-written blocks removed (`:192-232`). A secret, a tool
name, or a number the owner never gave drops it (`:450-451`, `:469-470`,
`:496-506`). So does a reading of `about: agent` or `task`, a suggestion the
owner only went along with, or a one-day durability (`:485-494`). What is left
is active if read as stated, `needs_review` if inferred or imported
(`:527-535`). A proposal the owner `asked` to keep is active, with a
seven-day end when it is about the agent or one task (`:67-72`, `:473-484`).

**A contradiction is keyed, not judged.** Notes key on `note:` plus the first
six words, facts on `fact:<subject>|<predicate>`. A stated fact on an occupied
key supersedes the active one and closes its triple; an inferred one waits in
review beside it (`dreamer.py:817-848`, `coordinator.py:585-600`).

**Belief ends by transition, never by deletion.** The owner's "forget that"
through `memory_forget`, or a reject in a review surface, marks the item
`rejected` and closes its triple (`coordinator.py:149-165`, `:974-1008`). A
correction saved with `replaces` supersedes the old item and gives it an end
date (`:167-186`). A graph invalidate, an expired season and a consolidation
`stale` op make it `stale` (`:662-677`, `:713-723`). The governance row and
its audit history stay.

**A rejection is remembered by its text.** Every later gated write is compared
with the owner's rejected items and dropped on a close match, unless the owner
states it again after the rejection (`gate.py:519-525`).

```mermaid
%% caption: how a Flowly memory becomes active through the owner-evidence gate, and how an owner rejection blocks the same text from coming back
flowchart TD
    subgraph W["writers"]
        direction TB
        A["memory_append<br/>with owner_quote"] ~~~ K["knowledge_graph add"]
        K ~~~ D["dreamer over<br/>owner messages"]
        D ~~~ I["ChatGPT / Gemini<br/>import"]
    end
    W --> G{"gate: quote in an<br/>owner message?<br/>owner's numbers?"}
    G -- "no, or task,<br/>agent, one day" --> X["dropped and logged;<br/>a graph fact stays<br/>a candidate note"]
    G -- "yes" --> R{"close to an owner<br/>rejection?"}
    R -- "yes, not said<br/>again since" --> X
    R -- "no" --> S{"writer's reading"}
    S -- "stated or asked" --> ACT["active"]
    S -- "inferred, import" --> REV["needs_review"]
    OB["Obsidian ingest"] --> REV
    REV -- "CLI / TUI / RPC<br/>accept" --> ACT
    REV -- "reject" --> REJ["rejected:<br/>the owner's no"]
    ACT -- "memory_forget,<br/>reject" --> REJ
    REJ -. "matched by text" .-> R
    ACT -- "replace, invalidate,<br/>expiry, consolidation" --> SUP["superseded / stale"]
    SUP -- "undo" --> ACT
    ACT --> P["generated MEMORY.md,<br/>filtered graph summary,<br/>memory_recall"]
```

## 3. Architecture

Memory runs in-process inside the `AgentLoop` of the gateway or the TUI. Three
SQLite files sit under the profile data directory:
`memory_governance.sqlite3`, `knowledge_graph.sqlite3` and
`memory_index.sqlite`. `MEMORY.md` and dated daily notes sit in the
workspace's `memory/` directory (`flowly/agent/memory.py:16-23`).

The governance store is one connection behind a `threading.RLock`, in WAL mode,
with the schema created inside `BEGIN IMMEDIATE` so two processes opening a new
store take turns (`governance.py:405-427`). The CLI and the feature RPC each
open their own connection to the same file. The dreamer holds an advisory lock
in `memory_meta`.

`AgentLoop._maybe_enable_memory_governance` opens the facade, repairs facts and
triples that disagree, folds pre-gate notes out of `MEMORY.md` once, retires
ended items, builds the `AppendGovernor`, registers the post-tool hook and the
memory tools, and reads the schedules (`flowly/agent/loop.py:1850-1962`). The
config default is `enabled = True` (`flowly/config/schema.py:256-295`).

`memory_search` is a separate index over every `.md` under `memory/`: FTS5 BM25
always, and brute-force cosine over stored embeddings when an embedding
provider resolves (`flowly/memory/search.py:78-81`). Its tool puts governed
active items that match the query first (`flowly/agent/tools/memory_search.py`).

### Deployment and ergonomics

Nothing beyond Python and an LLM key has to run; every store is a local file.
Storing a memory through the agent needs no extra key, but the dreamer, the
consolidation pass, the import and the cleanup reading each spend a model call
on the user's provider. Search degrades to keyword-only without an embedding
provider. The documented install is a `curl | bash` script (`README.md:32`).
The native Mac, iOS and Android apps and the hosted relay are closed
components, per `CONTRIBUTING.md`; the open repository holds the agent, the
gateway and every memory path described here. `MEMORY.md` is readable and
hand-editable outside its sentinel markers, and the governance store is
repairable with `flowly memory accept`, `reject`, `correct` and `undo`.

## 4. Essential Implementation Paths

**The gate.** `gate.admit` is pure: it reads the proposal, the owner's
messages, the owner's rejections and the tool names, and returns `active`,
`needs_review` or `drop` with a reason (`gate.py:434-535`). Dropped proposals
are written to a capped `memory_gate_log` (`governance.py:982-1002`).

**Agent saves.** `MemoryAppendTool.execute` scans content and quote, asks
`AppendGovernor.admit` for a verdict, and on a pass records the item through
`ingest_append` with no file write (`flowly/agent/tools/filesystem.py:771-827`).
The governor reads owner messages only for a non-automation session key taken
from the trusted tool origin (`coordinator.py:770-819`,
`flowly/agent/tool_context.py:29-48`). A save naming `replaces` supersedes the
old item; otherwise the result lists related memories the owner's statement may
contradict (`filesystem.py:816-827`).

**Graph facts.** `knowledge_graph add` writes its triple, then the post-tool
hook calls `mirror_tool_write` (`loop.py:1964-1983`, `coordinator.py:1081-1117`).
With no owner quote, `said_by_owner` looks for a sentence in the last three
owner messages naming the object (`:835-857`). Without one the item is a
`candidate` working note, out of the prompt (`:447-547`). An `invalidate`
retires the governed copies of the triples it closed (`:662-677`).

**Dreamer.** `SessionIndexDeltaSource.read_since` reads past a watermark and
excludes automation sessions in SQL (`flowly/memory/dreamer.py:201-256`). The
backlog is read in parts sized to the prompt, and the watermark moves after
each part; an `ExtractionError` holds it, and a part that fails pass after
pass is skipped and kept to read again (`:584-636`). Each candidate goes
through `admit` with the part's owner messages as evidence, then key
reconciliation (`:676-795`).

**Import and voice.** The importer commits through the same dreamer path with
origin `import` and the pasted chunk as the only evidence
(`flowly/memory/importer.py:499-511`). A voice-call note becomes a proposal
whose quote and evidence are the note itself, marked `asked` and timestamped
now (`coordinator.py:870-924`).

**Retrieval and injection.** `ContextBuilder._compute_memory_block` reads
`MEMORY.md`, drops retired notes, drops lines the safety scan flags, and uses
the generated block's filtered graph summary (`flowly/agent/context.py:1227-1303`).

**Correction.** `accept`, `reject`, `replace`, `correct` and `undo` sit on the
facade and mirror into the graph (`coordinator.py:85-238`).
`reconcile_kg_triples` repairs a governed fact and a triple that disagree, at
start-up (`:679-709`).

**Consolidation.** The LLM returns `merge`, `supersede` or `stale` ops;
`apply_operations` skips any target that is not active, and any item the owner
stated or accepted unless it is merged into another of theirs
(`flowly/memory/consolidate.py:163-197`). It runs every 50 turns, every 30
minutes when dirty, and before sleep (`loop.py:2007-2029`, `:2237-2238`).

**Surfaces.** The `flowly memory` CLI has `list`, `review`, `accept`,
`reject`, `correct`, `undo`, `feedback`, `consolidate`, `dream`, `import` and
`migrate` (`flowly/cli/memory_cmd.py`). The `memory.*` feature RPC methods are
registered at `flowly/channels/feature_rpc.py:6656-6675`, and the TUI review
panel is `flowly/tui/panes/memory_review.py`.

## 5. Memory Data Model

`memory_items` holds kind, text, status, `ref_kind`/`ref_id`,
`normalized_key`, confidence, `privacy_level`, `source_session`,
`source_message_ids`, `supersedes`, `valid_from`, `valid_to`, `last_seen_at`,
`last_used_at`, timestamps and JSON metadata, plus `tier`, `scope`,
`durability`, `evidence_quote` and `evidence_message_id` added by migration
(`governance.py:214-234`, `:292-320`). `memory_audit`, `memory_meta`,
`memory_feedback` and `memory_gate_log` sit beside it (`:236-271`). Text and
quotes pass through a credential scrubber before they are stored, and a secret
item keeps no quote (`:359-379`, `:684-686`).

The graph has `entities`, `aliases` and `triples`, each triple carrying
`valid_from`, `valid_to`, confidence, `source` and `extracted_at`
(`flowly/memory/knowledge_graph.py:36-72`).

**Scope.** There is no user, tenant or project key. A profile is a separate
data directory. `scope` records whether an item is about the owner or the
agent; the dreamer writes it and no query reads it.

**Privacy.** `secret` is refused by the gate, excluded from recall and from the
generated block; `sensitive` is excluded from recall unless the caller passes
`include_sensitive`, a parameter on the agent's own tool
(`coordinator.py:269-276`, `flowly/agent/tools/memory_recall.py:37-40`).

**Time.** The governance item's `valid_to` is an expiry: a season lasts 60
days, a dated plan three days past its day, and an asked-for note about the
agent or one task a week (`gate.py:67-72`, `:508-517`). `retire_expired`
makes an ended item `stale`, and regeneration skips one whose end has passed
(`governance.py:469-480`, `summary.py:144-148`). The graph's validity pair is
the one that says when a fact held.

## 6. Retrieval Mechanics

**Injection states all of active memory by default.** Every turn the system
prompt carries `MEMORY.md`: the owner's manual region, minus any note whose
governed item is not active, and the generated block of active items, plus the
top 20 graph entities by current triple count with withheld triples excluded
(`summary.py:230-258`, `coordinator.py:1133-1146`). `memory_recall.mode` is
`all`, so the block grows with the store; an `auto` mode cuts it to a profile
tier plus eight recalled items once it passes 8,000 characters
(`schema.py:298-316`, `context.py:1134-1194`).

**The safety scan drops lines, not the file.** When the scanner flags
`MEMORY.md`, `scan_memory_lines` keeps the clean lines and appends a note of
how many were left out (`context.py:1236-1253`).

**The graph fallback.** The context builder skips a second graph summary when
the generated block carries one. When the filtered summary is empty — every
current triple withheld — the block has no graph heading, and the builder
appends the raw `KnowledgeGraph.summary`, which lists those withheld triples
(`summary.py:79-82`, `context.py:1262-1279`).

**Tool retrieval.** `memory_recall` orders active items by confidence, or by a
lexical match when given a query; its `limit` is applied before the privacy
filter, so a secret among the top rows shortens the result
(`coordinator.py:248-288`). `memory_search` ranks chunks by
`0.7 × cosine + 0.3 × normalised BM25` and drops below 0.35
(`search.py:78-81`, `:133`). `knowledge_graph query` returns one-hop edges
with a `current` flag, optionally `as_of` a date, and reads no governance
state (`knowledge_graph.py:318-373`).

**A freeze option** snapshots the memory block per session to keep the
provider prompt cache stable; it defaults off (`schema.py:295`,
`context.py:1305-1319`).

## 7. Write Mechanics

**An agent save blocks the turn for a gate check and a few SQLite
statements.** The gate is pure Python over the session's owner messages
(`coordinator.py:1046-1078`). `MEMORY.md` is regenerated once at turn end
rather than per write (`loop.py:10889-10896`). A save is in `memory_recall`
at once and in the prompt from the next turn.

**The dreamer is deferred.** It runs on idle after 30 minutes, daily at 03:30,
every 10 user turns and before sleep, in a worker thread, reading at most 500
messages per pass (`schema.py:274-283`, `loop.py:2042-2135`). A dreamer
memory is retrievable after its pass and in the prompt after the
`on_committed` refresh.

**Consolidation reads every active item on each pass.** It sends the full active
set and the graph summary to the agent's main model. It is gated on a dirty
flag, so it runs only after writes, but its input grows with the store.

**Deduplication** happens on the same words against active and queued items,
and on two wordings resting on the same owner line that share a word
(`coordinator.py:383-403`, `gate.py:322-340`). The dreamer bumps
`last_seen_at` on a duplicate and moves a season item's end forward
(`dreamer.py:754-778`).

**Filtering.** Content guard and the injection scanner run before the gate; a
flagged agent save goes to review, a flagged dreamer candidate is rejected, and
a scanner error fails closed into review (`coordinator.py:37-45`,
`dreamer.py:684-705`).

**Tuning knobs with no reader.** `auto_floor`, `review_floor` and
`calibrate=True` are read from config and passed to the dreamer, which stores
them and never reads them again; `commit_mode` has no reader; and
`flowly/memory/calibration.py` has no caller (`loop.py:1957-1958`,
`:2065-2067`, `dreamer.py:323-337`).

**Nothing is deleted in governance.** No statement in the tree deletes a
memory item or an audit row. `merge_entities` in the graph deletes duplicate
triples and the source entity (`knowledge_graph.py:275-314`).

## 8. Agent Integration

The agent holds `memory_append`, `knowledge_graph`, `memory_search`,
`memory_get`, `memory_recall`, `memory_feedback`, `memory_consolidate`,
`memory_import` and `memory_forget`, plus `obsidian_ingest` when a vault is
configured (`loop.py:1925-1943`, `:3032-3033`, `:3450-3460`). The
`memory_append` description asks for the owner's quote and an honest label,
and states that one job, one day's news and the agent's own workings are not
memory (`filesystem.py:555-566`).

`memory_forget` takes a memory id or a query and an owner quote, refuses when
several memories match, and refuses a query that only shares a word prefix
(`coordinator.py:974-1008`). With `replaced_by` it supersedes instead of
rejecting.

The self-review subagent writes through the same `memory_append` and the
parent's governor (`flowly/agent/subagent.py:2035-2039`). Its admission rests
on the owner messages of the session its tool origin carries; with no origin
bound, the governor has no owner messages and the gate drops the write.

An MCP tool runtime grants `memory_search` and `memory_get`, and with writes
allowed `memory_append` and `memory_forget`, to an engine that runs the
agent's whole turn (`flowly/mcp/server/tool_runtime.py:33-36`, `:131-136`).

The agent can also rewrite `MEMORY.md` with `write_file` or `edit_file`, which
scan content under `memory/` and record nothing in governance; the manual
region it writes is injected whole (`filesystem.py:342-376`, `:431`).

Adapting this to another agent means porting two contracts: a tool origin that
carries a trusted session key, and a session store that can return the owner's
own messages for it.

## 9. Reliability, Safety, and Trust

**The gate checks the words, and the model supplies the meaning.** Whether a
quoted save is active or queued turns on `stated`, which the writing model
sets; `asked`, also the model's, makes it active even when it is about the
agent or one task (`gate.py:462-484`). The quote is real evidence: a property
test draws 4,000 shuffled proposals and asserts every one kept rests on the
owner's line (`tests/test_memory_gate_guarantees.py:55-72`). What it rests on
is checked; how it was read is not.

**`asked` comes before the import rule.** An import is meant to wait for
review, and `admit` returns review for origin `import` only after the `asked`
branch has returned (`gate.py:473-484`, `:531-532`). The import prompt does
not request `asked`, and `_to_candidate` parses it from any model output
(`importer.py:54-97`, `flowly/memory/extractor.py:559`). The property test's
draw never sets `asked`, so its import invariant does not cover this branch
(`tests/test_memory_gate_guarantees.py:35-47`, `:86`).

**Forgetting needs any line of the owner's.** `memory_forget` checks that its
quote appears in the owner's messages, not that it asks to forget
(`coordinator.py:949-959`, `:979-981`). The committed test refuses an
invented quote and an automation session; it does not pin the case of a real
but unrelated quote (`tests/test_memory_update_and_forget.py:98-107`). A
forget is recorded as the owner's rejection and blocks re-entry.

**The tombstone is a text match.** Owner rejections are compared by trigram
similarity of 0.72 or more over folded text, and only when both texts hold the
same numbers, so a corrected value passes by design and a paraphrase below the
threshold passes too (`gate.py:381-409`). A voice note is timestamped now, so
it always counts as said after the rejection (`coordinator.py:900-906`).
Obsidian ingest and `write_file` do not consult the rejections.

**A CLI decision reaches the prompt late.** The RPC regenerates `MEMORY.md`
after accept or reject, and a test pins it (`feature_rpc.py:1729-1743`,
`tests/test_memory_corrections_hold.py:262-279`). The CLI's accept, reject,
correct and undo do not, and `withhold_retired_notes` leaves the generated
block as written, so a CLI reject stays in the prompt until the next
regeneration (`memory_cmd.py:77-89`, `summary.py:253-258`).

**Actor labels are call-site constants.** `accept`, `reject`, `correct`,
`undo` and `ingest_feedback` record `actor="user"` whoever calls them, so the
agent's `memory_feedback` demotion and `memory_forget` are logged as user
actions (`coordinator.py:296-315`, `:1005`).

**Concurrency** is one in-process writer; the CLI and RPC are extra
connections on WAL with no application lock across processes.

Capability marks:

- `tombstone` — awarded on the consulted form: the owner's rejected items,
  matched by text before the chat, graph, dreamer and import writes. Limits
  above.
- `trust_state` — awarded; the prompt, graph summary and recall state only
  active items. `knowledge_graph query` and the raw-summary fallback do not
  filter.
- `bitemporal` — awarded on the graph's validity pair beside `extracted_at`.
- `audit_log` — awarded on `memory_audit`; text, confidence and end-date edits
  are not in it.
- `human_review` — withheld. A queued item reaches active only through
  `accept` or `correct`, which the CLI, the TUI review panel and the desktop
  RPC reach and no agent tool does (`coordinator.py:85-104`,
  `memory_cmd.py:77-82`, `feature_rpc.py:1729-1743`). Whether a write is
  queued at all is decided by the writing model's own `stated` or `asked`
  label: `admit` returns `active` for either and `needs_review` only for an
  inference or an import (`gate.py:462-464`, `:473-484`, `:527-535`). The
  agent chooses whether review applies to its own write.
- `negative_eval` — awarded; evidence in section 10.
- `scope_enforced` — withheld. The profile is a physical partition; the
  `scope` column is an about-whom tag with no reader.

## 10. Tests, Evals, and Benchmarks

Nothing was installed or run for this report; the following is from reading
the tests at the pin. CI runs `uv run pytest` and skips tests marked
`real_llm` (`.github/workflows/ci.yml:42-45`).

**Negative cases with controls.** `test_recall_excludes_secret_includes_normal`
asserts a normal item is recalled and a secret one is not
(`tests/test_memory_coordinator.py:110-120`). The Obsidian pair asserts nothing
is recalled before acceptance, one item after, and none after rejecting it
(`tests/test_obsidian.py:207-243`).
`test_the_chat_prompt_states_memory_once_and_without_retired_notes` builds the
real memory block and asserts the graph fact once, an unrelated note present,
and a rejected note absent (`tests/test_memory_corrections_hold.py:225-241`).

**The gate.** `test_memory_gate.py` covers each rule, including a rejected value
blocked and the same value restated later admitted (`:139-158`).
`test_memory_gate_guarantees.py` runs shuffled proposals against three
invariants; its rejection case blocks more than 500 re-proposals across every
origin and stated label (`:94-127`).

**Lifecycle.** `test_memory_governance.py` covers the transition table;
`test_memory_update_and_forget.py` covers forget, replace and the prefix guard;
`test_memory_corrections_hold.py` covers invalidate, reject and consolidation
reaching the graph; `test_memory_graph_gate.py` drives the hook with the
production governor.

**Where the tests use a copy.** The hook fixture in
`test_memory_corrections_hold.py` re-implements the production hook and passes
no governor, so its graph cases take the verdict-less branch
(`tests/test_memory_corrections_hold.py:39-64`). No test uses `as_of`, none
drives a CLI reject to the prompt, and the gate property test never sets
`asked`. No retrieval-quality benchmark is committed, and no paper or citation
block is in the tree.

## 11. For Your Own Build

### Steal

- **Make admission cite the user.** A save that must quote a line found in the
  user's own messages, with machine-written blocks stripped, cannot be built
  from a page the agent read or the agent's own reply.
- **Check numbers separately from words.** A number the user never gave is the
  cheapest hallucination to catch and the easiest to miss in a fuzzy quote.
- **Consult rejections on every writer, with a restatement override.** Blocking
  until the user says it again after the rejection keeps "forget that" sticky
  without locking the user out.
- **Let the model propose and a validator apply**, and keep anything the user
  stated out of the validator's reach.
- **Filter the prompt at read time as well as at render time.** A note whose
  item left memory is withheld even from a file the renderer did not write.

### Avoid

- **Letting the writer's label choose the queue.** If the model that writes
  decides "stated" or "inferred", review holds only what the model admits it
  inferred.
- **Ordering an override before a safety rule.** A branch that returns early
  for "asked" skips every rule after it, including the one meant to hold.
- **Verifying a quote's presence for a destructive verb.** For a forget, the
  quote has to say "forget", not merely exist.
- **Testing a copy of the hook.** A fixture that re-implements the production
  hook drifts from it; here one copy omits the governor the production hook
  passes.
- **Config knobs nothing reads.** A floor that is parsed, passed and stored
  reads as a working control.

### Fit

This suits one person running their own agent who wants memory that refuses
what they never said and remembers what they turned down. It assumes a single
process, one owner per profile, a model budget for recurring passes, and an
owner who opens a review screen. Anyone whose memory must also hold the agent's
own inferences as first-class will find the gate drops most of them by design.
Anyone who needs review to be a person rather than a label has to move the
stated/inferred decision off the writing model first.

## 12. Open Questions

- How often does the writing model label an inference `standing` with a real
  quote, and do the `real_llm` label suites measure it?
- Does the closed desktop Memory page call `memory.accept` and `memory.reject`
  only, or does it write the store another way?
- Is the raw graph summary fallback intended for a governed profile whose every
  triple is withheld?
- What does a typical consolidation pass, and the one-time cleanup reading,
  cost on the default model?

## Appendix: File Index

- **Storage and schema:** `flowly/memory/governance.py`,
  `flowly/memory/knowledge_graph.py`, `flowly/memory/kg_mirror.py`,
  `flowly/agent/memory.py`, `flowly/memory/indexer.py`.
- **Gate and write path:** `flowly/memory/gate.py`,
  `flowly/memory/coordinator.py`, `flowly/agent/tools/filesystem.py`
  (`MemoryAppendTool`), `flowly/agent/tools/knowledge_graph.py`,
  `flowly/agent/tools/memory_forget.py`, `flowly/memory/dreamer.py`,
  `flowly/memory/extractor.py`, `flowly/memory/importer.py`,
  `flowly/live_voice/memory.py`.
- **Retrieval and context:** `flowly/agent/context.py:1134-1319`,
  `flowly/memory/summary.py`, `flowly/memory/recall.py`,
  `flowly/memory/manager.py`, `flowly/memory/search.py`,
  `flowly/agent/tools/memory_search.py`, `flowly/agent/tools/memory_recall.py`.
- **Background:** `flowly/agent/loop.py:1850-2135`,
  `flowly/memory/consolidate.py`, `flowly/memory/cleanup.py`,
  `flowly/agent/tools/memory_consolidate.py`, `flowly/agent/subagent.py`.
- **Surfaces:** `flowly/cli/memory_cmd.py`, `flowly/channels/feature_rpc.py`,
  `flowly/tui/panes/memory_review.py`, `flowly/memory/editor.py`,
  `flowly/mcp/server/tool_runtime.py`.
- **Tests:** `tests/test_memory_*.py`, `tests/test_coordinator_review_gating.py`,
  `tests/test_dreamer_*.py`, `tests/test_obsidian.py`.

### Recorded searches

Checked against the checkout at the pinned revision.

- `grep -rn -E 'UPDATE memory_audit|DELETE FROM memory_(audit|items)' flowly` — no match. Positive control: `grep -rn -E 'INSERT INTO memory_audit|DELETE FROM memory_gate_log' flowly` returns `governance.py:638` and `:998`.
- `grep -rn 'owner_rejected_items()' flowly` — `coordinator.py:494`, `:788`, `:897` and `dreamer.py:391`, `:661`; none in `ingest_obsidian_candidate` or `filesystem.py`.
- `grep -rn -E 'WHERE[^"]*scope|scope *= *\?' flowly/memory` — no match. Positive control: `grep -rn -E 'WHERE[^"]*status' flowly/memory` returns `recall.py:78` and `governance.py:491`.
- `grep -rn -E 'from flowly.memory.calibration|calibration import' flowly` — no match. Positive control: `grep -rn 'from flowly.memory.gate import' flowly` returns `coordinator.py:21` among others.
- `grep -n -E 'self.calibrate|self.auto_floor|self.review_floor' flowly/memory/dreamer.py` — the assignments at `:323`, `:324` and `:336` only.
- `grep -rn 'commit_mode' flowly` — `config/schema.py:273` only.
- `grep -rn -E 'def accept|\.accept\(' flowly/agent/tools` — no match. Positive control: `grep -rn -E '\.accept\(' flowly/cli/memory_cmd.py` returns `:80`.
- `grep -n 'refresh' flowly/cli/memory_cmd.py` — `:103` in `feedback`, the `refresh` command, and the `dream` and `import` callbacks; none in `accept`, `reject`, `correct` or `undo`.
- `grep -n -E 'asked=' tests/test_memory_gate_guarantees.py` — no match. Positive control: `grep -n -E 'from_agent=' tests/test_memory_gate_guarantees.py` returns `:47`.
- `grep -n 'asked' flowly/memory/importer.py` — one comment at `:150`; the prompt does not request the field.
- `grep -rln -w 'as_of' tests` — no match. Positive control: `grep -n -w 'as_of' flowly/memory/knowledge_graph.py` returns `:318`, `:336`.
- `grep -rnoiE 'arxiv|bibtex|@article|@misc|doi\.org|CITATION' . --exclude-dir=.git` — hits in research skills, the arXiv search skill, tool code, user docs and their tests; none in `flowly/memory` or `README.md`, and no paper describing Flowly.

## History

**2026-12-16** — [`631659ad62c586b8c4a3af3f9f51b7c4b123193a`](https://github.com/Nocetic/flowly/commit/631659ad62c586b8c4a3af3f9f51b7c4b123193a) — 726 commits on, at the head of `main`, dated 15 December 2026. An owner-evidence gate now sits in front of every writer but Obsidian ingest; a governed `memory_append` writes no file note; the prompt withholds notes and triples whose item is not active; `reject` closes the triple. That retires the live-capture finding, the empty-session bypass and the returning rejected value. `tombstone` is added; `human_review` is withdrawn, because the writing model's own `stated` or `asked` label decides whether a write is queued at all. New findings: the writer's own label picks the queue, `asked` precedes the import rule, and `memory_forget` accepts any owner line. Screened: no auto-run surface, five build-time execution points, three unpinned surfaces, and `pyproject.toml` and `uv.lock` inside the cooldown. Nothing installed or run.

**2026-09-30** — [`a5dc7c3045ec54bf0151fdba7b89f285b1ba8d9c`](https://github.com/Nocetic/flowly/commit/a5dc7c3045ec54bf0151fdba7b89f285b1ba8d9c) — first reading, at the head of `main`, a commit dated 17 September 2026. Five marks: `trust_state`, `bitemporal`, `audit_log`, `human_review`, `negative_eval`. Screened before reading: no auto-run surface, five build-time execution points (three `setup.py`, two `conftest.py`), three unpinned surfaces (two `package.json`, one skill `requirements.txt`), nothing inside the cooldown, and no agent-instruction file. Read with `grep` and `sed`; nothing installed, built or run. Only the memory subsystem is covered.
