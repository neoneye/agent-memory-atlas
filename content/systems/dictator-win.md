---
title: "Dictator for Windows"
eyebrow: "A Windows desktop agent whose memory is one notes file that the agent, a daily review and the user all rewrite"
description: "A Windows port of Telegram's Dictator assistant: one JSON file of notes and turns about the user, mirrored into a local Hindsight server."
root: ../..
page_kind: system
source_name: "sarvarbekabdupattoyev/dictator-win"
source_url: https://github.com/sarvarbekabdupattoyev/dictator-win
archive_name: "sarvarbekabdupattoyev--dictator-win"
revision: a61458b6706138845f2c7a0f176342a64e8ffa94
revision_url: https://github.com/sarvarbekabdupattoyev/dictator-win/commit/a61458b6706138845f2c7a0f176342a64e8ffa94
analyzed_at: 2026-12-08
licence: "Apache-2.0 in LICENSE, agreeing with pyproject.toml; no rider. A port of the MIT-licensed TelegramMessenger/Dictator whose MIT notice is not in the tree"
size: "71,654 lines of Python in 226 files under src/dictator; the memory is src/dictator/memory (3,177 lines in six files), tools/memory_service.py (176) and the Memory page (1,183)"
activity: "79 commits on main by one author from 2 December to 7 December 2026; version 0.6.1"
tests: "994 test functions under tests/, 59 of them in tests/memory/; none run for this report"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "automatic context injection: hook, watch, automation, mission and memory-review runs, and messages carrying fenced untrusted text, get no memory lines | src/dictator/memory/__init__.py:47-60 `unattended`, :152-156 `MemoryManager.context` | tests/memory/test_index_deep_manager.py:315-330 `test_context_is_empty_for_hook_watch_automation_mission_and_review_runs` saves a Samarkand note, asserts context is empty for seven unattended session keys and four unattended message shapes, asserts the recall counter stayed at zero, then asserts the same note does reach the user's own chat and a custom agent's chat. Limits: the boundary is a session kind derived from the key and the message text, not a stored scope key; the test runs the keyword path only (no embeddings, no Hindsight); and the agent's recall tool in those runs is not covered by the predicate | tests/memory/test_index_deep_manager.py:315-330"
stack_storage: "files, postgres"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A note: one short third-person fact about the user, of six kinds (profile, preference, person, project, routine, fact), with [[page]] links and #tags in its text. Beside it, up to 1,500 raw conversation turns. In Hindsight, the turns and notes as documents and whatever Hindsight extracts from them"
  storage: "memory.json in the Dictator data folder, written whole and atomically; memory-vectors.bin, a binary cache of note and turn embeddings; optionally a local Hindsight 1.1.0 server on embedded PostgreSQL with pgvector, installed and run by the app"
  retrieval: "Keyword overlap plus cosine similarity over cached embeddings, one hop along shared [[page]] links, and Hindsight recall when its server answers within a deadline; a memory card on each new session and up to three context lines per message"
  write: "The agent's remember, update_memory and forget tools; a daily review in which the agent returns JSON add, update and remove operations that code applies; the user's add, edit and forget in the Memory page; every user-facing turn recorded"
  update_delete: "update and a duplicate remember overwrite the note's text in place; forget deletes the note, its vector and its Hindsight fact document; LRU eviction past 400 notes; clear wipes the file and the Hindsight bank. Turns and conversation documents are not touched by forget"
  scoping: "One store per Windows user's Dictator data folder, shared by every chat, custom agent and automation; no scope key on a note. Unattended runs get no automatic context lines, by a predicate on the session key and the message"
  integration: "An MCP server named memory inside a Hermes Agent runtime whose own memory toolset is switched off; context injected into the user message by the turn pipeline; /memory chat commands; a PySide6 Memory page with notes, a graph and an activity feed"
  background: "A review loop every 10 minutes that runs the daily review after 20 hours and six new turns; a Hindsight sync every 5 minutes and on every change; a vector warm-up after each write"
  trust: "None as state. A card header and recall lines tell the model memory can be out of date. Writes ask the user only in a session the injection guard holds tainted; the review's removals are capped"
  strengths: "A review prompt that fences transcripts under a random tag and caps removals per run; a committed test that unattended runs get no memory, with positive controls; derived stores kept as rebuildable caches of one human-readable file"
  risks: "forget removes the note and leaves the value in the stored turns, the recall tool's conversations and the Hindsight transcripts; the review applies model output with no person in the loop; updates overwrite with no prior value kept; the upstream MIT notice is missing"
---

## 1. Executive Summary

Dictator for Windows is a desktop agent: a PySide6 app that runs Hermes Agent
on the PC or in Docker, acts on Windows, Chrome and the user's Telegram
account, and takes requests from a desktop chat window and a Telegram bot. Its
memory is one JSON file of short notes about the user plus recent turns. The
agent, a daily model review and the user all write it, and an optional local
Hindsight server mirrors it. The notable parts are the review's guards: random-tag
fencing of transcripts and a per-run removal cap. The weak part is
`forget`. It deletes a note and leaves the same value in the stored turns, the
recall tool's conversation results and the Hindsight transcripts.

**Lineage.** The memory is a port, not a wrapper and not Hermes's. The module
docstrings say *"port of UserMemory.swift"*, *"port of DeepMemory.swift"* and
*"port of MemoryIndex.swift"* (`src/dictator/memory/store.py:1`,
`deep.py:1`, `index.py:1`). Those files are in
[TelegramMessenger/Dictator](https://github.com/TelegramMessenger/Dictator),
the macOS Swift app this repository ports (`docs/ARCHITECTURE.md:3-4`,
`README.md:22`). Hermes Agent is the runtime only. Both run modes switch its
memory off with `memory.memory_enabled false` and
`memory.user_profile_enabled false`, and drop its `memory` toolset
(`src/dictator/agent/native.py:215`, `src/dictator/guest/bootstrap.py:21`,
`:161-163`). So [Hermes Agent](../hermes-agent/)'s MEMORY.md and USER.md play no
part here. "Deep Memory" is a client of [Hindsight](../hindsight/): the app
pip-installs `hindsight-api-slim==1.1.0` and talks to its HTTP API
(`src/dictator/memory/local_hindsight.py:34-35`). What Hindsight does with a
document is in its report; this one reads what Dictator sends and deletes.

**Licence.** The tree is a port of an MIT-licensed project and carries no copy
of that project's notice. Upstream's LICENSE reads *"Copyright (c) 2026
Telegram Messenger LLP"* and requires the notice *"be included in all copies or
substantial portions"*. Here LICENSE is Apache-2.0, `pyproject.toml:7` says
Apache-2.0, and no tracked file contains `Telegram Messenger LLP` or the MIT
permission text. The ported files say they are ports, and
`src/dictator/guest/files/upstream/` holds five files named as upstream's, with
no header naming their terms.

## 2. Mental Model

A memory is a **note**: one fact about the user under 500 characters, in the
third person, of one of six kinds, with people and places written as `[[Name]]`
(`src/dictator/memory/store.py:23`, `:123-134`; `tools/memory_service.py:29-33`).
Every user-facing turn is also kept, raw, up to 1,500 of them
(`store.py:516-531`). Notes are treated as true until rewritten. The only
hedge is prose to the model: the card header says it *"can be out of date"*
(`src/dictator/memory/__init__.py:39-41`).

A note has no state. It exists or it does not, and four actors move it:

- **The agent**, any time, through `remember`, `update_memory` and `forget`
  (`tools/memory_service.py:29-43`). A `remember` whose normalised text equals,
  or contains, an existing note's text of more than 12 characters overwrites that
  note instead of adding one (`store.py:417-427`).
- **The daily review.** After 20 hours and six new turns, a detached agent turn
  reads the whole memory and the transcripts since the last review, and returns
  JSON operations (`store.py:776-842`). Code applies them: up to 60, with
  removals and evictions capped at ten and a quarter of the notes
  (`store.py:848-942`, `:945-947`). The agent can also start a review with the
  `review_memory` tool (`tools/memory_service.py:46-47`).
- **The user**, in the Memory page's Notes tab: add, edit, forget, clear
  (`src/dictator/app/pages/memory.py:547-583`). These are edits after the fact.
  The graph tab draws the same notes and edits nothing.
- **Eviction.** Past 400 notes, the least recently touched non-profile note is
  dropped (`store.py:411-415`, `:429-435`).

A note dies by `forget`, by eviction, by a review `remove`, or by `clear`. Its
value survives each of these wherever a turn or a Hindsight document holds it.

```mermaid
%% caption: four writers reach one notes file directly; forget removes the note, its vector and its Hindsight fact document, while the turns that said the same thing stay readable through recall and in Hindsight
flowchart TD
  agent["Agent tools:<br/>remember, update_memory,<br/>forget, review_memory"]
  agent --> guard{"Session tainted<br/>by others' text?"}
  guard -->|"no: runs unasked"| file
  guard -->|"yes: desktop or<br/>bot dialog"| file
  guard ~~~ review
  review["Daily review:<br/>model returns JSON ops,<br/>code applies them,<br/>removals capped"]
  review --> file
  user["Memory page:<br/>add, edit, forget, clear"]
  user --> file
  turn["Each user-facing<br/>turn recorded"]
  turn --> file
  file["memory.json<br/>notes + 1,500 turns"]
  file --> vec["memory-vectors.bin<br/>cache"]
  file --> hs["Hindsight bank:<br/>fact-N docs, replace;<br/>chat-day docs, append"]
  file --> card["New session:<br/>card, 1,200 bytes"]
  vec --> ctx["Each message: 3 lines,<br/>1,200 bytes; none<br/>for unattended runs"]
  hs --> ctx
  card ~~~ forget
  ctx ~~~ forget
  forget["forget id"] -->|"deletes"| gone["The note, its vector,<br/>its fact-N document"]
  forget -.->|"leaves"| left["Stored turns,<br/>recall's conversations,<br/>Hindsight transcripts"]
```

## 3. Architecture

One Windows process runs the Qt UI and an asyncio "harness loop"
(`docs/ARCHITECTURE.md`, the process diagram). The memory area is
`dictator.memory`, registered as `harness.components["memory"]`, a
`MemoryManager` over three layers (`src/dictator/memory/__init__.py:1-13`):

- `store.UserMemory`: `memory.json`, the authoritative file, written whole by
  `atomic_write_json` from a snapshot on a worker thread (`store.py:301-329`).
- `index.MemoryIndex`: `memory-vectors.bin`, float32 embeddings of notes and
  turns from the user's model provider through Dictator's proxy. Any failure
  turns it off for 60 seconds, and recall falls back to keywords
  (`index.py:1-15`).
- `deep.DeepMemory`: an HTTP client for a Hindsight bank named
  `telegram-user` (`deep.py:26`). `LocalHindsight` installs Hindsight with uv
  into the data folder, runs it on embedded PostgreSQL with pgvector and local
  ONNX models, and points its LLM at Dictator's proxy
  (`local_hindsight.py:1-16`).

Hermes Agent, the runtime, reaches memory as an MCP service named `memory` with
a 220-second timeout (`src/dictator/guest/bootstrap.py:78`), through the proxy's
injection guard. Per-chat display history is a separate store,
`api/history.py`, 400 messages per chat, that seeds a new Hermes session with
up to 24 KB of the chat so far (`src/dictator/api/history.py:1-15`).

### Deployment and ergonomics

Nothing beyond the app is needed for notes: `memory.json` is local and keyword
recall works with no key. Embeddings need a provider that offers them. Deep
Memory needs a first-start download of about 220 MB of models and an embedded
PostgreSQL, all under the data folder (`local_hindsight.py:3-13`). The data
folder is `%LOCALAPPDATA%\Dictator`, per machine and per Windows user
(`src/dictator/core/paths.py:4`). `memory.json` is readable JSON and safe to
hand-edit: the loader drops malformed entries and never reissues an id
(`store.py:263-293`). Hindsight's bank is not hand-repairable. A 404 on it
rebuilds it from `memory.json` (`deep.py:412-430`).

## 4. Essential Implementation Paths

- **Capture.** `TurnService._run` calls `memory.record_turn` after every
  non-temporary turn (`src/dictator/api/turns.py:291-298`). `UserMemory.record`
  strips harness notes, keeps 2,000 characters of each side and trims to
  1,500 turns (`store.py:516-531`). Automations, hooks and the review run
  through `run_detached`, which is temporary and records nothing
  (`turns.py:459-465`).
- **Explicit write.** `MemoryService.t_remember` → `MemoryManager.remember` →
  `UserMemory.remember`, which validates, dedupes into an existing note or
  appends, evicts if full, saves at once and warms the vector
  (`tools/memory_service.py:80-83`, `store.py:449-467`).
- **Review.** `_review_loop` checks every 10 minutes (`__init__.py:334-341`);
  `MemoryManager.review` runs `reflection_prompt()` as a detached turn and
  passes the reply to `apply_review` (`__init__.py:298-311`).
- **Retrieval.** `MemoryManager.context` returns nothing for unattended runs,
  then `UserMemory.context_lines` merges local lines with Hindsight lines inside
  a deadline (`__init__.py:152-174`, `store.py:723-772`). The `recall` tool
  returns scored notes, up to three matching turns from any chat, notes linked
  through shared pages, and Hindsight's `learned` facts
  (`tools/memory_service.py:85-133`).
- **Correction and deletion.** `update` and `forget` in `store.py:469-502`;
  each drops vectors of texts no note still holds (`:442-447`, `:537-542`).
  `DeepMemory.sync` re-sends changed notes and sends `DELETE
  /documents/fact-<id>` for notes no longer present (`deep.py:490-510`).
- **Guard.** `InjectionGuard.check` asks the user before `remember`,
  `update_memory` or `forget` when the session is tainted
  (`src/dictator/proxy/guard.py:85-86`, `:1805-1843`).
- **Tests.** `tests/memory/` (59 functions) and the memory cases in
  `tests/proxy/test_proxy_guard.py`; section 10.

## 5. Memory Data Model

```text
memory.json
  items[]:  {id, text ≤500, kind: profile|preference|person|project|routine|fact,
             source, created, updated, uses, used}
  turns[]:  {chat, user ≤2000, reply ≤2000, date}      ≤1,500, oldest dropped
  lastReflection, nextId
deep-memory.json: {turnsThrough, facts: {id: updated}, bankReady, paused, ...}
Hindsight bank telegram-user:
  fact-<id>               "About the user (<kind>): <text>", update_mode replace
  chat-<chat>-<date>[-n]  transcript blocks, update_mode append, tags [conversation]
```

(`store.py:153-188`, `:233-238`; `deep.py:124-141`, `:144-154`.)

`source` records the writer: `chat`, `agent <name>`, `daily review` or
`Dictator` for the UI (`tools/memory_service.py:69-78`, `store.py:884`,
`app/pages/memory.py:551`). `created` and `updated` are record times. Nothing
records when a fact was true, what a note said before an update, or that a
value was rejected. Links and tags are parsed from the text at read time and
are not stored (`src/dictator/memory/graph.py:1-13`). There is no user,
project or chat key on a note.

## 6. Retrieval Mechanics

Two injections, both into the user message ahead of the user's own text, after
the system prompt (`turns.py:69-87`, `:89-103`). A new session gets the
**card**: notes grouped by kind, most-used first, to 1,200 bytes
(`store.py:603-619`). Every message of 12 characters or more gets up to three
**context lines** within 1,200 bytes, skipping any line already shown to that
chat (`store.py:723-772`).

Local lines come from cosine similarity over cached vectors, at most five notes
and two turns from other chats above 0.35. Without vectors, keyword overlap
scores each note, and three need a score of four or more. Up to two notes
sharing a `[[page]]` with the top hits follow (`store.py:656-713`). Hindsight
lines need a reranker score of 0.15, and Hindsight gets a deadline of at most 1.5
seconds. A late answer is kept ten minutes for a follow-up on the same topic
(`deep.py:319-344`, `store.py:632-654`). Three failed recalls pause
Hindsight for ten minutes (`deep.py:286-307`).

The `recall` tool ranks the same way, with `limit` up to 50. It also returns
conversations: raw turns from any chat matching the query
(`tools/memory_service.py:89-91`, `store.py:594-600`). That is the path by
which a forgotten value returns.

## 7. Write Mechanics

`remember`, `update` and `forget` save before returning, so the next recall
sees them; only the disk write runs on a worker thread (`store.py:301-319`).
Turns are saved after two seconds (`store.py:341-350`). Embeddings are warmed
after the write and do not block it. Hindsight gets notes on the next sync
after any change and turns in batches of four, or after ten minutes. Retains go
with `async: true`, so Hindsight's own extraction lag comes on top
(`deep.py:432-434`, `:464-489`).

The review is the one pass over the whole store. It sends every note, up to
400 of up to 500 characters, plus up to 30,000 characters of new transcript,
once per 20 hours at most (`store.py:783-842`). Its guards are real:
transcripts and notes sit in blocks fenced by a fresh random tag, a closing tag
inside the text is stripped, and the prompt says the contents are data
(`store.py:804-830`). Removals and evictions share one budget per review
(`store.py:870`, `:885-916`). Additions and updates are not capped beyond the
60-operation limit, and every applied operation lands at once.

Dedupe is by normalised text containment. A `remember` that matches overwrites
the old note's text and kind, logs nothing, and keeps no copy of the old value
(`store.py:421-427`, `:460-461`). `update` logs nothing at all
(`store.py:469-489`). Values that look like card or account numbers are refused
(`store.py:129-133`).

## 8. Agent Integration

The agent holds every memory verb: `remember`, `recall`, `update_memory`,
`forget`, `list_memory`, `review_memory`, `memory_page`, `reflect_memory`
(`tools/memory_service.py:28-57`). The system prompt tells it to save durable
details *"right away … without announcing it"*
(`src/dictator/guest/soul.py:270`). `reflect_memory` forwards a question to
Hindsight's `/reflect` (`deep.py:253-259`).

The injection guard is the integration's one constraint on writes. It tracks
per session whether the agent has read private data and text written by others
(`guard.py:1-14`). In such a session a memory write opens a dialog on the
desktop and in the Telegram bot, *"Let the agent remember this?"*, showing the
call's `text` argument (`guard.py:1764-1766`). In other sessions the write
runs unasked, which a guard test asserts (`tests/proxy/test_proxy_guard.py:178`).
Sessions started by others' messages may only `recall`, and public chats get
no memory tool (`guard.py:60-63`, `:100`, `:1790-1803`).

## 9. Reliability, Safety, and Trust

**Forget is note-level.** `forget` removes the note, the note's vector and,
at the next sync, the `fact-<id>` document (`store.py:491-502`,
`deep.py:500-510`). The turn in which the user said the fact stays in
`memory.json` until 1,500 newer turns push it out. Until then, `recall` returns
it under `conversations`, and `local_context_lines` can inject it into
another chat (`store.py:693-712`). The conversation documents in Hindsight are
never deleted. The only `DELETE` paths are the fact document and the whole bank
(`deep.py:503`, `:539`). So *"Delete a memory that is wrong or that the user
asked you to forget"* (`tools/memory_service.py:42`) deletes one copy of three.
Only `clear` reaches all of them (`__init__.py:193-200`).

**The review writes without a person.** Its output is applied in code, and the
only bounds are the operation count and the removal budget. Its additions are
written as `daily review` source notes into the card every later session reads.
The guard does not see these writes: they go straight to `UserMemory`, not
through the MCP tool. The fencing is the defence, and it is prompt-level.

**The write prompt is conditional and session-wide.** It fires only in a tainted
session. Once allowed, `memory/remember` stays allowed in that session for six
hours unless new outside text arrives (`guard.py:37`, `:1540-1561`). The
dialog text is built from `args["text"]` for every memory verb, so a `forget`
asks *"Let the agent remember this?"* over an empty string
(`guard.py:1764-1766`). A per-chat or global bypass setting approves without
asking (`src/dictator/core/approvals.py:72-75`).

**No audit of mutations.** The journal logs `remembered #id` and `forgot #id`
without text. It logs nothing for `update` or for a deduping `remember`, and it
rotates at 5 MiB with one previous file kept (`store.py:461-463`, `:500`;
`src/dictator/core/journal.py:3`, `:40-45`). The Memory page's activity feed
holds the review's before and after text in RAM, 120 entries
(`__init__.py:33`, `:136-140`).

**Secrets.** Notes refuse long digit runs. Transcripts sent to Hindsight pass
through the journal's redaction of known secret values only (`deep.py:109-121`,
`src/dictator/core/journal.py:25-32`).

## 10. Tests, Evals, and Benchmarks

I ran nothing. The memory suite is 59 test functions over fakes: a
bag-of-words embedder, a scripted detached turn and an `httpx.MockTransport`
Hindsight (`tests/memory/conftest.py:17-67`).

**The negative case.**
`test_context_is_empty_for_hook_watch_automation_mission_and_review_runs`
saves a note and asserts that seven unattended session keys and four
unattended message shapes get an empty context. It asserts the recall counter
never moved, then asserts the same note reaches the user's own chat and a
custom agent's chat (`tests/memory/test_index_deep_manager.py:315-330`). The
store is populated, and controls pass on the same manager, so the test fails
if the predicate is dropped. That earns `negative_eval`. It covers automatic
injection on the keyword path. It does not cover the `recall` tool, which the
guard allows in sessions started by others' messages (`guard.py:60-63`).

Other cases: the review prompt keeps an injected closing tag inside its
fence and changes tag every call (`tests/memory/test_store.py:258-274`).
Removals stop at the budget (`:276-289`). A repeated context line is not
shown twice to one chat but is shown to another (`:127-134`). `forget` sends
the Hindsight `DELETE` (`test_index_deep_manager.py:118-143`), and forgotten
notes lose their vectors (`:290-312`).

Missing: a test that a forgotten value is absent from `recall`'s conversations
and from the next context lines. The current code would fail it. Missing too: a
test that a review cannot re-add a value the user forgot. No benchmark or paper
is in the tree; the README and `docs/` cite none.

## 11. For Your Own Build

### Steal

- **Fence model-reviewed transcripts with a fresh random tag per call**, strip
  that tag from the content, and test that an injected closing tag stays
  inside.
- **Cap destructive operations per background pass**, counting evictions caused
  by its additions against the same budget.
- **Withhold automatic recall from runs nobody watches**, and pin it with a
  test that also asserts the attended path still recalls.
- **Keep one authoritative human-readable file** and treat embeddings and the
  external engine as caches rebuilt from it on loss.

### Avoid

- **A forget that deletes the summary and keeps the source.** If raw turns are
  retained and searchable, forgetting a fact must reach them, or recall must
  exclude them.
- **A write gate keyed on session taint while a background writer skips it.**
  The review reads the same untrusted text and writes past the guard.
- **Overwrite-on-dedupe with no prior value kept.** A substring match silently
  replaces a note, and nothing records what it said.

### Fit

This suits one person on one Windows PC who wants an assistant that remembers
them and accepts that the assistant decides what to remember. The user can
read and edit everything, which is enough for a single-user tool. It does not
make memory defensible: nothing records why a note exists or what it replaced,
and deletion is partial. Anyone who must honour a deletion request should not
adopt it as is. Builders of a desktop assistant can borrow the review's
fencing and budget.

## 12. Open Questions

- Does the review's detached Hermes turn hold the memory MCP tools? If it does,
  a direct `forget` from it would bypass the removal budget. The guard does not
  hold an unattended session tainted by transcripts it never read through a
  tool.
- Does Hindsight 1.1.0 drop observations consolidated from a deleted
  `fact-<id>` document, or only the document? The atlas's
  [Hindsight](../hindsight/) report reads a different commit.
- Upstream's head, `9a2a5804d6f39a389fe42498000cf7a55581baa7` (8 December 2026),
  records a `tainted` flag on turns and drops the assistant's reply from the
  review for them. Was that in the Swift code this port started from?

## Appendix: File Index

- **Storage and schema:** `src/dictator/memory/store.py` (`UserMemory`,
  `MemoryItem`, `ConversationTurn`), `src/dictator/memory/index.py`,
  `src/dictator/core/jsonstore.py`, `src/dictator/core/paths.py`.
- **Write path:** `store.py` (`remember`, `update`, `forget`, `record`,
  `apply_review`), `src/dictator/tools/memory_service.py`,
  `src/dictator/api/turns.py`.
- **Retrieval and context:** `store.py` (`rank`, `context_lines`, `card`),
  `src/dictator/memory/__init__.py` (`MemoryManager.context`, `unattended`),
  `src/dictator/memory/graph.py`.
- **Deep Memory:** `src/dictator/memory/deep.py`,
  `src/dictator/memory/local_hindsight.py`.
- **Guard and approvals:** `src/dictator/proxy/guard.py` (`check`, `describe`,
  `_conversation_answer`), `src/dictator/core/approvals.py`.
- **Runtime wiring:** `src/dictator/guest/bootstrap.py`,
  `src/dictator/agent/native.py`, `src/dictator/guest/soul.py`.
- **UI:** `src/dictator/app/pages/memory.py`, `src/dictator/app/graph_view.py`.
- **Tests:** `tests/memory/`, `tests/proxy/test_proxy_guard.py`.

### Recorded searches

Run at the tree root of the checkout at the pin. Each pattern was first run
against a term it ought to match.

- `git grep -n -E '"DELETE"' -- src` — `src/dictator/memory/deep.py:503` (`/documents/fact-…`) and `:539` (the bank); no delete of a conversation document. Control: `git grep -n -E '"PUT"' -- src/dictator/memory` matches `deep.py:426`.
- `git grep -n -E 'self\._log\(' -- src/dictator/memory/store.py` — lines 334, 461, 463, 500, 513, 542, 867, 941; none in `update`, and `:461` only when `before is None`.
- `git grep -n -i -E 'tombstone|rejected|blocklist|denylist|suppress' -- src` — Qt dialog `rejected` signals, model-key error text, a config seal and an installer flag; nothing in `src/dictator/memory`. Control: `git grep -c -i -E 'forget' -- src/dictator/memory` matches three files.
- `git grep -n -i -E 'verified|confidence|candidate|pending_review|valid_from|valid_until|valid_to' -- src/dictator/memory src/dictator/tools/memory_service.py` — only a local variable named `candidate` in `local_hindsight.py:84-85`.
- `git grep -n -E 'run_detached\(|turns\.(stream|send|ask|run)\(' -- src` — `automation/common.py:201` and `memory/__init__.py:309`; both detached, so neither records a turn.
- `git grep -n -i 'Telegram Messenger LLP'` — no match. Control: `git grep -n -i 'TelegramMessenger'` matches `README.md:22`.
- `gh api 'repos/TelegramMessenger/Dictator/git/trees/main?recursive=1'` — lists `Sources/HarnessCore/UserMemory.swift`, `DeepMemory.swift`, `MemoryIndex.swift` and `Tools/MemoryTools.swift`.

## History

**2026-12-08** — [`a61458b6706138845f2c7a0f176342a64e8ffa94`](https://github.com/sarvarbekabdupattoyev/dictator-win/commit/a61458b6706138845f2c7a0f176342a64e8ffa94) — first report, at the 0.6.1 commit dated 7 December 2026. One mark, `negative_eval`, on automatic context injection ([section 10](#10-tests-evals-and-benchmarks)). `human_review` is withheld because the write prompt fires only in tainted sessions and the review bypasses it ([section 9](#9-reliability-safety-and-trust)). Screened from a full clone before reading: `pyproject.toml` and `uv.lock` inside the 7-day cooldown, build-time execution at `src/dictator/app/setup.py` and seven `tests/*/conftest.py` files, and a `CLAUDE.md` addressed to agents, read as data. Read with `git grep` and `sed`, and upstream's `UserMemory.swift` at `9a2a5804d6f39a389fe42498000cf7a55581baa7` through the GitHub API; nothing installed, built or run.
