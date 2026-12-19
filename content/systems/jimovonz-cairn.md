---
title: "Cairn (jimovonz)"
eyebrow: "Memory the model writes into every reply, enforced by a Stop hook, where a restated topic is rewritten in place and labelled superseded"
description: "A Claude Code hook system where the model appends a hidden memory block to every reply, stored in SQLite and recalled across projects."
root: ../..
page_kind: system
source_name: "jimovonz/cairn"
source_url: https://github.com/jimovonz/cairn
archive_name: "jimovonz--cairn"
revision: 26969d6eceed92a4ef6119413925708584ea4746
revision_url: https://github.com/jimovonz/cairn/commit/26969d6eceed92a4ef6119413925708584ea4746
analyzed_at: 2026-12-19
licence: "MIT in LICENSE, agreeing with pyproject.toml; CONTRIBUTING.md licenses contributions under MIT; no rider"
size: "41,916 lines of Python in 95 files under cairn and hooks, 34,260 lines of tests in 120 files, and a 1,771-line ARCHITECTURE.md"
activity: "553 commits from 21 March to 12 November 2026 under one author name in two casings; 28 tags from v0.1.0 to v0.17.0, the last on 2 October 2026; the pin is a merge commit"
tests: "1,682 pytest functions in 116 test files; tests.yml runs them on Python 3.10 and 3.12 for pushes and pull requests to main; under pytest the hooks take a synchronous write path that production does not"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "project bootstrap, the session-start injection of standing context | tests/test_project_bootstrap.py:88-137 | six rows in one project, three admissible, one archived row of the admitted project type, a correction and a skill; the test asserts exactly three entries in recency order and that the archived row's text is absent, so only the archive predicate at hooks/prompt_hook.py:414-424 keeps that row out of a populated result | same; tests/test_same_session_gate.py:183-192 drops a same-session row at the render boundary beside a kept one"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A typed one-line entry the model writes into a hidden block at the end of its own reply: fact, decision, correction, preference, person, project, skill or workflow, with topic, keywords, optional facts, depth and a correction trigger phrase"
  storage: "Two SQLite files in WAL mode in the install directory: a durable one with memories, memory_history, confidence_log, memory_annotation_log, correction_triggers, source excerpts, calibration rows and sync tables, an FTS5 index and a sqlite-vec index; and an ephemeral one with metrics, hook state, the write queue and delivery logs"
  retrieval: "Six push paths and one pull: project bootstrap, correction bootstrap, first-prompt and per-prompt hybrid search, cross-project staging, file-keyed gotchas before Read and Edit, plus model-requested search at the Stop hook. MiniLM cosine over content, topic and keyword vectors fused with FTS5 BM25 by RRF, cross-encoder rerank, project as a similarity multiplier"
  write: "The model authors every entry in its reply; a Stop hook blocks a reply without a valid block and re-prompts at most twice. Entries go to a queue drained by a detached process into insert_memories, which matches on type and topic across all projects, then on vector similarity"
  update_delete: "Same type and topic at cosine 0.8 or above rewrites the row in place and sets its archived_reason to its own new text; the model archives any id with a -! update; nightly Haiku merge and contradiction passes archive; CLI soft-delete sets deleted_at; no unarchive"
  scoping: "Project is the lowercased basename of the working directory or CAIRN_PROJECT; it selects the bootstrap and scales other projects' similarity by 0.85 elsewhere; dedup, consolidation and contradiction pairing ignore it; optional LAN sync shares a node's own rows"
  integration: "Global Claude Code hooks for UserPromptSubmit, Stop, SubagentStop, PreToolUse and PostToolUse; a pi bridge and Copilot hooks; a local API proxy that strips the block from responses and re-injects context; an embedding daemon on a Unix socket and a TCP port; a dashboard; a CLI the model is told to call"
  background: "Detached write drain; nightly consolidation at 03:00 and contradiction detection at 03:30 with Haiku through claude -p, both pairwise over every active row; calibration passes after midnight; an hourly code-graph sweep; a Jev judgement over OpenRouter on each turn when a key is found"
  trust: "No status. A float confidence starts at 0.7 and only rises, with zero ranking weight; archived_reason is free text whose presence relabels a row superseded on recall; the model grades and archives what it was shown"
  strengths: "Capture that cannot be skipped because the Stop hook refuses the reply; a proxy that keeps the prompt-cache prefix stable; secret values moved to a mode-600 file before any write; correction triggers matched against the reply itself; every write stamped with its generation prompt version"
  risks: "A restated topic is archived under its own new text and the same-topic match crosses projects; the daemon's unauthenticated TCP listener is on by default and falls back to every interface; the model alone writes, grades and archives memory; README says no cloud while a per-turn judge posts turns to OpenRouter"
---

## 1. Executive Summary

Cairn (jimovonz) makes the coding agent its own memory writer. Every Claude
Code reply ends with a hidden `[cm]` block of typed entries, a Stop hook parses
it, and the reply is refused and re-prompted when the block is missing or
malformed. Entries land in SQLite and come back through several injection paths
in later sessions and other projects. This is a different system from
[Cairn (oritera)](../cairn/), a penetration-testing blackboard that shares only
the name.

What is notable is that capture is a gate rather than a request. The same hook
also blocks replies that defer work, decline without trying, or match a stored
correction's trigger phrase (`hooks/stop_hook.py:638-645`,
`hooks/enforcement.py:496-560`). A local proxy strips the block from the
response stream and puts it back on later requests so the cached prefix stays
byte-stable (`cairn/proxy/request_inject.py:1-19`). Secret values move to a
mode-600 file before a row is written (`hooks/storage.py:365-373`).

What is weak is correction. Writing the same type and topic again with similar
text rewrites the matched row in place and stamps that row's `archived_reason`
with its own new content. The match carries no project predicate, and the
update moves the row into the writer's project (`hooks/storage.py:547-550`,
`:580-591`, `:439-446`). Archived rows are deliberately delivered, labelled
`superseded="true"`, so the newest statement of a topic can reach the prompt
marked as superseded and drop out of the session bootstrap.

One mark: `negative_eval`. Withheld: `tombstone`, `trust_state`, `bitemporal`,
`scope_enforced`, `audit_log` and `human_review`, each with its reason in
[section 9](#9-reliability-safety-and-trust).

The embedding daemon's TCP listener is enabled by default, binds the `docker0`
address or falls back to `0.0.0.0`, and answers recall, write and
hook-execution requests with no authentication (`cairn/config.py:163-164`,
`cairn/daemon.py:536-577`). The repository has no `SECURITY.md`.

No paper is cited and no benchmark result is committed
([section 10](#10-tests-evals-and-benchmarks)).

**Licence.** MIT, in `LICENSE`, *"Copyright (c) 2026 Jimovonz"*, agreeing with
`license = {text = "MIT"}` and the OSI classifier in `pyproject.toml:10`,
`:19`. `CONTRIBUTING.md` states that contributions are licensed under MIT. No
rider and no clause about analysis or training. The installer downloads three
Hugging Face models (`install.sh:281-292`); the tree states the licence of none
of them.

## 2. Mental Model

A **memory** is one entry the model wrote into its own reply: a type from a
fixed list, a topic, one line of content, keywords, optional exact `facts`, and
for a correction an optional **trigger**, a phrase describing what the mistaken
reply looked like (`hooks/parser.py:320-400`). The rules file the installer
copies into `~/.claude/rules` tells the model to capture only knowledge the
current turn introduced (`install.sh:164-174`,
`.claude/rules/memory-system.md:107`). Nothing else authors conversational
memory: no extractor reads the transcript at write time.

A row has three effective states, carried by two columns:

```text
live       archived_reason NULL or '', deleted_at NULL
archived   archived_reason non-empty free text: "superseded: ...",
           "consolidated:N", "superseded: ... (by #N)",
           "stale-assertion: ...", a -! reason, or a CLI reason
deleted    deleted_at set; row, FTS entry, vector, history and excerpt remain
```

**How a thing becomes a belief.** It does not pass through a candidate state.
An entry is live at insert with `confidence` 0.7 (`cairn/config.py:66`).
Confidence is a float the model raises with a `+` on a memory it was shown, and
nothing lowers it except archival, which sets 0 (`hooks/storage.py:253-263`,
`cairn/query.py:624`). Its ranking weight is zero (`cairn/config.py:94`), and
its only use as a condition is the bootstrap's 0.7 floor, which every new row
meets (`hooks/prompt_hook.py:406`).

**How it stops being one.** Archival is one-way: no statement clears
`archived_reason` (Recorded searches). The producers are the model's `-!` on
any id it names, the write path's same-topic and negation checks, the nightly
consolidation and contradiction passes, `cairn-verify-stale --apply`,
re-ingestion and the CLI. An archived row leaves the scoring pool but is not
withheld. `find_similar` keeps it in an archived pool and appends it to the
results (`cairn/embeddings.py:729-737`, `:1135-1138`). `format_entry` renders
it as `superseded="true"` with the reason (`hooks/hook_helpers.py:762-772`).
The design calls this negative knowledge: what was tried and abandoned.

**The defect in the update path.** When the new entry's type and topic match an
existing row and the two texts embed at cosine 0.8 or above, the code calls
`_annotate_archived` on the matched id and then `_update_memory_full` on the
same id (`hooks/storage.py:580-591`). The old text goes to `memory_history`
through a trigger (`cairn/init_db.py:116-121`). The row that holds the new text
carries `archived_reason = "superseded: <new text>"`. From then on it renders
as superseded, and the project bootstrap, which reads live rows only, skips it
(`hooks/prompt_hook.py:389-424`). The one test of this branch reproduces the two
`UPDATE` statements inline rather than calling `insert_memories`, and asserts
that the row with the new content carries the annotation
(`tests/test_integration.py:185-216`).

The diagram follows one entry from the reply to the prompt.

```mermaid
%% caption: The model writes every entry; a restated topic is rewritten in place and labelled superseded, and archived rows are delivered with that label
flowchart TD
  reply["Model reply ends with<br/>a hidden cm block"]
  reply --> stop{"Stop hook:<br/>valid block?"}
  stop -->|"no"| reprompt["reply blocked,<br/>re-prompted, max 2"]
  stop -->|"yes"| queue["pending_writes row,<br/>detached drain"]
  queue --> topic{"same type and topic<br/>in any project?"}
  topic -->|"none"| near{"nearest vector<br/>0.95 or above?"}
  near -->|"yes"| moved["that row rewritten,<br/>moved to this project"]
  near -->|"no"| live["new live row,<br/>confidence 0.7"]
  topic -->|"cosine under 0.8"| live
  topic -->|"cosine 0.8 or above"| inplace["same row rewritten,<br/>archived_reason set<br/>to its own new text"]
  live -->|"model -!, nightly<br/>Haiku, CLI"| arch["archived: free-text<br/>reason, one-way"]
  live --> ranked["ranked by cosine,<br/>BM25 and reranker"]
  ranked --> prompt["entry injected<br/>into the prompt"]
  arch --> label["injected beside it<br/>as superseded=true"]
  inplace --> label
  live -->|"CLI --delete"| del["deleted_at set,<br/>text kept in the row"]
```

## 3. Architecture

The system is a set of Python hook scripts and supporting processes installed
into a home-directory checkout. `hooks/` holds the five hook entry points and
their shared modules: the parser, storage, retrieval, enforcement and the write
queue. `cairn/` holds the schema, embeddings, the daemon, the CLI
(`query.py`), consolidation, the proxy, sync, calibration, ingestion, the
dashboard and the Jev gate.

**Persistence.** `cairn/cairn.db` is the durable store, overridable with
`CAIRN_DB_PATH` (`hooks/hook_helpers.py:34`). `cairn-ephemeral.db` beside it
holds instrumentation and rebuildable state: metrics, hook state, the write
queue and delivery logs (`cairn/init_db.py:22-31`, `cairn/config.py:739`).
Every writer imports `pysqlite3` and refuses the standard-library build unless
`CAIRN_ALLOW_STDLIB_SQLITE=1`, citing WAL corruption under mixed SQLite
versions (`cairn/init_db.py:4-16`). Vectors are 384-dimension MiniLM floats
stored as blobs and in a `vec0` table (`cairn/init_db.py:104-113`).

**Processes.** The embedding daemon owns the sentence-transformer, the
cross-encoder and the NLI model, answers on a Unix socket, and caches the
normalised vector matrices for search (`cairn/daemon.py:180-200`,
`:321-530`). It also starts a TCP listener on port 47390 by default
([section 9](#9-reliability-safety-and-trust)). The proxy listens on
loopback port 8789 and forwards to Anthropic (`cairn/config.py:779-780`). The
dashboard binds loopback port 8420 (`cairn/dashboard.py:2131-2141`). Optional
LAN sync runs a server with Ed25519 pairing when `CAIRN_SYNC_ENABLED=1`
(`cairn/sync/identity.py:167-180`).

**Background work.** The installer writes cron entries for consolidation at
03:00, contradiction detection at 03:30, calibration passes after midnight, an
hourly code-graph sweep and a proxy keep-alive every five minutes
(`install.sh:431-495`). The two nightly memory passes call
`claude -p --model haiku` as a subprocess (`cairn/consolidate.py:144-180`,
`:646-652`).

### Deployment and ergonomics

`install.sh` creates a venv, installs PyTorch and the ranged dependencies,
initialises the database, downloads the MiniLM embedder, a MiniLM
cross-encoder and an NLI cross-encoder, starts the daemon, writes the hooks
into `~/.claude/settings.json` for every session, and installs the cron jobs
(`install.sh:58-75`, `:156-235`, `:251-297`). It runs on one machine with no
API key; the Haiku passes use the user's Claude Code login. A GPU is optional.

The store is SQLite and readable with `query.py`, which lists, searches, shows
history, archives, updates and soft-deletes by id
(`cairn/query.py:2176-2202`). Retrieval fails open, so a stopped daemon means a
turn without injection rather than a blocked session
(`cairn/embeddings.py:839-848`). The project's own `.claude/settings.json` is
an empty object; the hooks are global, written by the installer from
`templates/global-settings.json`.

## 4. Essential Implementation Paths

**Capture.** The Stop hook reads the last assistant message and calls
`parse_memory_block` (`hooks/stop_hook.py:456`). The link-definition form
`[cm]: # '{...}'` is decoded with salvage passes for broken JSON
(`hooks/parser.py:66-214`, `:320-370`). A reply with no block is blocked with a
minimal example (`hooks/stop_hook.py:638-645`).

**Write.** Confidence updates and entries go to `_enqueue_or_apply_confidence`
and `_enqueue_or_insert` (`hooks/stop_hook.py:771-786`). In production these
insert a `pending_writes` row in the ephemeral database and spawn
`drain_queue.py` detached; under pytest, detected by `PYTEST_CURRENT_TEST`,
they call the store directly (`hooks/stop_hook.py:43-81`,
`hooks/write_queue.py:28-78`). The drain takes a file lock, processes rows in
sequence order and drops a row after three failures
(`hooks/drain_queue.py:35`, `:60-139`).

**Insert.** `insert_memories` moves secrets out, caps the batch at five entries
by type priority, and rejects content under ten characters or matching an
"I don't know" pattern (`hooks/storage.py:365-384`, `:166-176`, `:517-520`).
It embeds `"{project} {type} {topic} {content}"` and the topic separately
(`:522-544`). Then it looks for a row with the same type and topic, in any
project (`:547-550`). With no such row it checks the nearest vector: at 0.95 or
above it overwrites that row; between 0.6 and 0.95 with a negation mismatch it
archives the neighbour and inserts (`:596-623`).

**Contradiction at write time.** `_has_negation_mismatch` compares word sets
for negation words and directional pairs such as `use` against `avoid`
(`hooks/storage.py:179-195`). In the distinct-variant branch a mismatch
archives the old row before the new one is inserted (`:565-578`).

**Feedback.** A `cu` entry `"17:+"`, `"17:-"` or `"17:-!:reason"` reaches
`apply_confidence_updates`. With the sync columns present it appends a
`confidence_log` row, recomputes confidence from the whole log, and for `-!`
sets `archived_reason` to the reason (`hooks/storage.py:225-273`,
`cairn/sync/changeset.py:526-556`). It mirrors the event into
`memory_annotation_log` (`hooks/storage.py:276-291`).

**Retrieval.** `hybrid_search` runs `find_similar` and an FTS5 query over
topic, content, keywords and facts, fuses them by RRF with `k` 60, and splits
the result into project and global lists (`hooks/retrieval.py:158-369`).
`find_similar` embeds a project-prefixed variant, a bare variant and fourteen
type-prefixed variants in one daemon call, takes the best variant per row, adds
topic and question-form vectors, and applies garbage, relative, diversity and
cross-encoder gates (`cairn/embeddings.py:706-1143`, `:774-794`).

**Injection.** `build_context_xml` drops same-session rows whose turn is in the
window, a superseded row whose superseder is present, earlier snapshots of a
topic and push-suppressed rows, then renders `<cairn_context>` with one
`<entry>` per memory (`hooks/hook_helpers.py:937-965`). The proxy, when on,
appends the per-prompt block to the last user message inside
`<system-reminder>` tags (`cairn/proxy/request_inject.py:193-224`).

**Correction triggers.** A correction entry with `tr` stores the phrase and its
vector (`hooks/storage.py:661-675`). Before allowing a stop, the hook embeds
the last 500 characters of the reply and blocks it when the vector matches a
live correction's trigger above threshold (`hooks/enforcement.py:496-560`,
`hooks/stop_hook.py:1264-1282`).

**Background passes.** `execute_consolidation` inserts the Haiku summary as a
new row with the newest member's type, topic and project, and archives every
member with `consolidated:N` and `superseded_by`
(`cairn/consolidate.py:225-276`). `execute_supersession` archives the older
member of a pair Haiku judged superseded (`cairn/consolidate.py:738-752`).

**CLI.** `--add`, `--update`, `--archive` and `--delete` call `add_memory`,
`update_memory`, `archive_memory` and `delete_memory`
(`cairn/query.py:2178-2202`). Delete sets `deleted_at`; archive sets
confidence 0 and the reason (`cairn/query.py:548-560`, `:612-631`).

## 5. Memory Data Model

`memories` began with id, type, topic, content, embedding and two timestamps,
and grew by migration to session, project, confidence, archived reason,
associated files, keywords, facts, origin UUID, user and team ids,
`source_ref`, `deleted_at`, `push_suppressed` and `superseded_by`
(`cairn/init_db.py:39-53`). Sync added node ids, a Lamport clock, `visibility`
defaulting to `team`, and the embedding model version
(`cairn/init_db.py:209-220`). `topic_embedding` is a second vector column
(`cairn/init_db.py:442-443`).

Beside it:

- `memory_history`: memory id, old content, session and time, written by a
  `BEFORE UPDATE OF content` trigger (`cairn/init_db.py:58-67`, `:116-121`).
- `confidence_log`: one row per `+`, `-` or `-!` with origin, reason, node,
  user, session and Lamport value; confidence is derived from it
  (`cairn/init_db.py:235-247`).
- `memory_annotation_log`: the same feedback keyed on the local id, plus
  `archive` and `flag` rows from the source-ref archive and the stale check
  (`cairn/init_db.py:331-342`, `cairn/query.py:698-701`,
  `cairn/verify_stale.py:182-197`).
- `correction_triggers`: phrase and vector per correction
  (`cairn/init_db.py:92-101`).
- `memory_source_excerpt`: lines of the reply that produced a memory, kept for
  recovery after the transcript is purged (`cairn/init_db.py:317-327`,
  `hooks/stop_hook.py:111-150`).
- `calibration_rows`: a separate store of how to interact with the user, with
  `superseded_by` and follow counters (`cairn/init_db.py:375-396`).

**Scope.** `project` is the lowercased basename of the working directory, or
`CAIRN_PROJECT` when set; the home directory falls back to a VS Code workspace
folder (`hooks/hook_helpers.py:366-389`). Two checkouts named `api` in
different paths share a project. `user_id` and `team_id` are written by the
sync path and read by no retrieval query (Recorded searches).

**Time.** `created_at` and `updated_at` only. Ranking's recency weight is zero
(`cairn/config.py:96`). No column records when a fact was true.

**Separation.** Types are a column, not tables. A correction is a memory of
type `correction`; a session handoff is type `project` with topic
`session handoff`, requested every ten turns (`hooks/prompt_hook.py:806-822`).
Ingested documents carry a JSON `source_ref` naming the chunk, which the
nightly passes skip (`cairn/embeddings.py:262-266`).

## 6. Retrieval Mechanics

Retrieval is automatic on every prompt and on demand when the model declares a
`context_need`.

| Path | When | Read | Cap |
| --- | --- | --- | --- |
| Project bootstrap | first prompt | live rows of the project: newest handoff, facts and decisions at confidence 0.7 or above, project and preference rows | 1 + 15 + 5 (`cairn/config.py:251-256`) |
| Correction bootstrap | first prompt | top live corrections | 5 (`cairn/config.py:257`) |
| Layer 1 | first prompt | `hybrid_search` on the prompt | per scope |
| Layer 1.5 | later prompts | `hybrid_search` at 0.55, skipped on the same topic | 3 (`cairn/config.py:324-330`) |
| Layer 2 | after a stop | `hybrid_search` with the current project excluded | 3 (`cairn/config.py:82`) |
| Layer 3 | `context_need` in the block | `retrieve_context`, then the reply is re-prompted with results | 7 + 7 (`cairn/config.py:77-78`) |
| Gotchas | before Read, Edit, Write | live rows whose `associated_files` hold the path; basename matches only within the project | dampened after 10 deliveries (`cairn/config.py:295`) |

**Scoring.** `composite_score` is 0.50 × similarity, scaled by 0.85 for another
project's row unless the type is `person` or `preference`, plus 0.15 × keyword
overlap; confidence and recency weights are 0 (`cairn/embeddings.py:459-484`,
`cairn/config.py:93-99`). RRF adds a boost proportional to the fused rank,
larger for a row both lanes found (`hooks/retrieval.py:275-302`). In the split,
other projects' rows pass the same similarity threshold as the current
project's, and a project row more than 0.20 below the best global one loses its
slot (`hooks/retrieval.py:309-345`, `cairn/config.py:99`).

**Archived rows.** The semantic lane builds them a separate pool, keeps those
within 0.7 of the best active similarity, and appends them after the active
results (`cairn/embeddings.py:1041-1050`, `:1135-1138`). The FTS lane does not
filter `archived_reason` at all (`hooks/retrieval.py:233-245`).
`_suppress_superseded_pairs` drops an archived row only when its reason names a
superseder `by #N` present in the same result, which only the nightly
supersession writes (`hooks/hook_helpers.py:877-900`,
`cairn/consolidate.py:744`).

**Failure modes in the code.** The same-topic update path sends a topic's
newest text through the archived lane. Keyword overlap counts a substring match
in either direction, so a short query term matches every keyword that contains
it (`cairn/embeddings.py:448-456`).

## 7. Write Mechanics

The model writes; code filters and merges. There is no extraction prompt
because the generation prompt is the extraction prompt, versioned as
`GENERATION_PROMPT_VERSION` and stamped into `source_ref`
(`hooks/stop_hook.py:84-97`). `archive_by_source_ref` retracts every row a
prompt version or ingest wrote, with a dry run and a refusal of a pattern that
matches everything (`cairn/query.py:634-704`).

Other writers use their own `INSERT`: ingestion, the calibration analyser,
consolidation, the CLI and sync (Recorded searches). The daemon's
`cairn_remember` calls the CLI's `add_memory`, which does not call the secret
extractor (`cairn/daemon.py:509-520`, `cairn/query.py:563-610`).

**Deduplication.** Exact identity is type plus topic, across the whole store.
A semantic match at 0.95 rewrites the neighbour's content and project and keeps
its type and topic (`hooks/storage.py:601-609`). The module states its own
limit: anything below the threshold always inserts and is never consolidated by
this path (`hooks/storage.py:334-339`). That string names 0.85; the constant is
0.95 (`cairn/config.py:58`).

**Delete.** Soft only. `delete_memory` sets `deleted_at` and leaves the
content, the FTS row, the `vec0` row, the history rows and the excerpt
(`cairn/query.py:548-560`). Every read filters on `deleted_at`. Sync ships the
deletion as a tombstone on the origin id (`cairn/sync/changeset.py:199-214`,
`:349-367`).

**Model-generated facts.** All of them are. The checks on content are the
length and pattern gate, secret extraction, and, when an OpenRouter key is in
the environment or `~/.pi/agent/auth.json`, the Jev judge
(`cairn/jev_gate.py:139-162`). Jev asks whether each entry's details match the
turn; a flagged entry becomes a one-shot obligation for the next turn to
restate or rebut, and *"Nothing is deleted"* (`cairn/jev_gate.py:1-29`).

### Operational cost

The Stop hook is synchronous: the reply is held while parsing, the enforcement
checks and, with a key, one Jev call bounded at four seconds run
(`hooks/stop_hook.py:1173-1195`, `cairn/jev_gate.py:489`, `:591-596`). The
per-entry assessment is spawned detached with a 20-second call timeout
(`cairn/jev_gate.py:52`, `hooks/stop_hook.py:1299-1313`). Each re-prompt is a
model turn, capped at two per turn (`cairn/config.py:222`). The insert is
deferred to the drain, so the next prompt's retrieval can run before the turn's
rows exist (`hooks/write_queue.py:1-27`). I did not measure the lag.

The nightly passes read every active row. `find_clusters` compares each row
with every later one in Python (`cairn/embeddings.py:279-294`), and the
contradiction pass does the same for cross-topic pairs above 0.70, then sends
up to 2,000 unassessed pairs to Haiku (`cairn/consolidate.py:437-554`,
`cairn/config.py:711-712`). The similarity work grows with the square of the
store, not with the day's activity.

Injection per prompt is bounded by the caps above. With the proxy, the stable
bootstrap sits in the system prompt under a moved cache breakpoint and the
volatile block follows the last breakpoint (`cairn/proxy/request_inject.py:157-224`,
`cairn/proxy/server.py:221-258`). Without the proxy, hook output enters the
transcript.

## 8. Agent Integration

Claude Code is the primary host, through global hooks
(`templates/global-settings.json:1-60`). `hooks/pi_bridge.py` runs the same
block through the pi agent, and Copilot hook templates and a transcript adapter
cover VS Code. Dev containers reach the host daemon over TCP, with a `hook`
action that runs the host's hook scripts on the container's payload
(`cairn/daemon.py:460-493`).

The model has full agency over memory. It writes every entry, rates every
memory it was shown, archives any id with `-!`, and declares when it needs more
context. The CLI's `--archive`, `--update` and `--delete` are ordinary shell
commands (`cairn/query.py:2191-2202`). `CAIRN_MODE=read-only` exists so the
background audit agent's own turns do not re-enter capture
(`hooks/hook_helpers.py:991-996`).

Subagents are detected by `agent_id` and skip enforcement; their entries are
stored under the parent session with a `subagent:` source tag
(`hooks/stop_hook.py:384`, `:551-566`). Compaction is handled by a watermark: a
same-session memory is withheld while its originating turn is in the window and
admitted after a compaction removes it (`hooks/hook_helpers.py:656-700`).

Adapting it to another agent means reproducing the block grammar, the blocking
stop hook and the transcript adapter. A host without a stop hook that can
refuse a reply loses the guarantee that defines the design.

## 9. Reliability, Safety, and Trust

**Provenance.** A row carries its session, its project, the generation prompt
version and a verbatim excerpt of the producing reply, and `--context` recovers
the transcript lines (`hooks/stop_hook.py:111-150`). That ties a belief to the
turn that wrote it. It does not record whether the turn's content came from the
user, a tool result or a fetched page.

**Prompt-injected memories.** Anything the model says in a turn it can write as
a memory. The Jev judge compares an entry with the turn, so a planted
instruction that the turn itself contains passes. The proxy wraps injected
memory in `<system-reminder>` tags so that it reads like Claude Code's own
harness context, and its docstring gives that as the reason
(`cairn/proxy/request_inject.py:193-206`). A memory derived from a hostile page
can return to later sessions in every project with that framing.

**Network surface.** `CAIRN_TCP_LISTENER_ENABLED` defaults to true
(`cairn/config.py:163-164`). The daemon binds the address of `docker0`, or
`0.0.0.0` when the interface or the Linux `ip` command is missing
(`cairn/daemon.py:536-577`, `:611-619`). The handler checks no credential.
`cairn_recall` returns semantic search results from the store, `vector_search`
returns rows with their content, `cairn_remember` inserts a memory with a
caller-chosen project, and `hook` runs a hook script with the caller's payload
and transcript body (`cairn/daemon.py:347-355`, `:460-520`). On a bridge
network any container can read and write the host's memory; on a host without
`docker0`, any machine that reaches port 47390 can. The dashboard's POST
routes, including sync pairing approval, check no `Origin` header
(`cairn/dashboard.py:2059-2120`).

**Concurrency and loss.** A queue row that fails three times is deleted and
logged as poison (`hooks/drain_queue.py:114-123`). Under the async default, the
excerpt snapshot runs after the enqueue and before the drain has inserted the
turn's rows, so it may attach the reply to earlier rows of the session
(`hooks/stop_hook.py:780-792`, `:111-122`).

**Privacy.** Secret extraction runs on the stop-hook sink and on excerpts, and
`protect` rewrites an existing database, history last (`cairn/secrets.py:1-23`,
`:251-275`). Deletion is soft. With a key, the Jev gate posts redacted turn
text, entries and delivered memories to
`https://openrouter.ai/api/alpha/decisions` (`cairn/jev_gate.py:45`,
`:165-176`). The README says *"No cloud. No API keys."* and *"No additional
LLM calls"* (`README.md:16`); the Jev calls and the nightly Haiku passes are
model calls.

**Marks.**

- **`tombstone` — withheld.** The nearest thing is the correction trigger: an
  embedded phrase that blocks a reply resembling it
  (`hooks/enforcement.py:496-560`). It guards what the model says, not what the
  store accepts. `insert_memories` consults no record of a rejected value, and
  a `-!` annotation is on the row (Recorded searches).
- **`trust_state` — withheld.** The states are live, archived and deleted, with
  no candidate state; `archived_reason` is prose, and archived rows are
  delivered on the semantic and FTS lanes with a label rather than filtered.
  `confidence` is a float with zero ranking weight.
- **`bitemporal` — withheld.** One time axis (Recorded searches).
- **`scope_enforced` — withheld.** The project bootstrap filters
  `project = ?` (`hooks/prompt_hook.py:389-424`). Every query layer returns
  other projects' rows with a 0.85 multiplier, Layer 2 asks for them, and the
  same-topic write match, the semantic dedup and both nightly passes run
  without a project predicate (`hooks/storage.py:547-550`,
  `cairn/embeddings.py:250-270`, `cairn/consolidate.py:456-474`). The key
  selects standing context; it does not bound a read.
- **`audit_log` — withheld.** `memory_history` is version history of the
  content column, with no event kind or new value. `confidence_log` and
  `memory_annotation_log` record feedback, source-ref archives and stale-check
  flags. The write path's supersession, consolidation, contradiction archival,
  CLI archive, CLI delete and the project change on update write no event row
  (Recorded searches).
- **`human_review` — withheld.** The calibration review queue is filled by a
  nightly self-modification pass, and `resolve_review_item` has no caller
  outside a test; resolving an item changes nothing in `calibration_rows`
  (`cairn/calibration_selfmod.py:389-406`). The dashboard shows memories and
  has no memory write route.
- **`negative_eval` — awarded** on the project bootstrap
  ([section 10](#10-tests-evals-and-benchmarks)).

**Uncertainty.** The system can say "superseded, here is why" and cannot say
"on record, not believed". A memory the model flagged as wrong and the newest
restatement of a topic carry the same label.

## 10. Tests, Evals, and Benchmarks

I read the code and the test sources at the pin. Nothing was installed, built
or run; the two `conftest.py` files execute at collection and the installer
registers the hook scripts globally, so no test is claimed to pass.

There are 1,682 `def test_` functions in 116 test files, against the README's
1,656 in 106 and `CONTRIBUTING.md`'s 185 in 11 (`README.md:602`).
`.github/workflows/tests.yml` installs the package with its test extra,
initialises the database and runs `pytest -x` on Python 3.10 and 3.12. The
root `conftest.py` pops `CAIRN_PROXY_ENABLED` before any test imports the
config (`tests/conftest.py:1-20`).

**The negative assertion that earns the mark.**
`test_project_bootstrap_behavioural` inserts three admissible rows, an archived
row of type `project`, a correction and a skill in one project, then asserts
exactly three entries in recency order and that `archived decision` is absent
(`tests/test_project_bootstrap.py:88-137`). Type `project` is admitted by the
capped query, so the archive predicate alone excludes that row. A related case
renders a same-session row and a foreign one and asserts the first is dropped
and the second kept (`tests/test_same_session_gate.py:183-192`).

**What the suite does not reach.**

- The near-variant branch of `insert_memories`: its test reimplements the SQL
  inline (`tests/test_integration.py:185-216`). `test_storage.py` patches the
  embedder to `None`, so `old_sim` is 0 and only the distinct-variant branch
  runs (`tests/test_storage.py:82-94`, `:326-337`).
- The production write path: `_async_writes_enabled` returns false under
  pytest, and no test names `write_queue` or `drain_queue` (Recorded searches).
- Cross-project exclusion on any layer: no test names `exclude_project`.
- The archived lane: no test asserts `superseded="true"` rendering.
- The TCP listener.

**Quality suites.** `test_retrieval_quality.py` and
`test_retrieval_quality_hard.py` build synthetic corpora with distractors and
assert ranking bounds with real MiniLM embeddings. Both skip when the model
cannot load (`tests/test_retrieval_quality.py:35-42`,
`tests/test_retrieval_quality_hard.py:49`); the CI job installs
`sentence-transformers` and does not block the download, so whether they ran
there is not visible in the tree. `test_noise_never_dominates` asserts no noise
memory ranks first for any topical query
(`tests/test_retrieval_quality.py:541-555`).

**Benchmarks.** `bin/cairn-bench-b` launches a Claude Code session with Cairn
disabled, and `cairn/bench_report.py` compares token and time totals of two
transcripts. No result file is committed. The Jev thresholds cite a scratchpad
evaluation that is not in the tree (`cairn/jev_gate.py:22-26`). No paper is
cited (Recorded searches).

Tests I would want first: an `insert_memories` call with a working embedder
that writes a topic twice and asserts the second text is live; a write in
project A and a query from project B on Layer 1.5; and a connection to port
47390 from another address.

## 11. For Your Own Build

### Steal

- **Make capture a precondition of the reply, not a tool the model may call.**
  A stop hook that refuses a reply with no memory block turns "remember to
  save" into a protocol, and the re-prompt cap keeps it from looping
  (`hooks/stop_hook.py:638-645`, `cairn/config.py:222`).
- **Keep injected memory off the cache prefix.** Stable bootstrap in the system
  prompt under the breakpoint, volatile recall after the last breakpoint, and a
  hash check that stops moving the breakpoint once the bootstrap changes
  mid-session (`cairn/proxy/server.py:221-258`).
- **Store a pointer for a secret.** Moving the value to a mode-600 file and
  keeping `$NAME` lets recall say what a credential is for without the value
  reaching the index, an injection or sync (`cairn/secrets.py:1-23`).
- **A correction that guards the next reply.** A trigger phrase embedded with
  the correction catches the mistake in output, where a retrieval-only
  correction waits to be retrieved (`hooks/enforcement.py:496-560`).
- **Stamp the generation prompt version on every write** and give the stamp a
  retraction verb with a dry run (`cairn/query.py:634-704`).

### Avoid

- **Annotating and updating one row in place.** If the old value must keep a
  status, insert the new one; an in-place `UPDATE` behind a version table
  cannot label the old value without labelling the new one.
- **A free-text column as the state.** Several writers put their own prefixes
  into `archived_reason`, and a reader parses it with a regular expression to
  find a superseder.
- **Identity keyed on type and topic without scope.** The model chooses the
  topic string, so collisions across projects are a matter of wording.
- **A convenience listener that falls back to every interface.**
- **Tests that run a different write path from production.**

### Fit

This suits one developer on one machine who lives in Claude Code across many
repositories and wants cross-project recall, and who accepts a daemon, a proxy,
cron jobs and an installer that edits global settings. It assumes the model is
a reliable author and editor of its own memory. Walk away if more than one
person shares the store, if memory must be correctable by someone other than
the model, if a forgotten value must stay forgotten, or if the machine is on a
network you do not control while the TCP listener is on. For a different
project under the same name, see [Cairn (oritera)](../cairn/).

## 12. Open Questions

- How often consecutive statements of one topic embed at 0.8 or above in real
  use, which decides how much live knowledge sits in archived rows. Answering it
  needs the author's database.
- Whether the session handoff, written every ten turns under one type and
  topic, hits the in-place branch and drops out of the bootstrap's handoff
  query, which reads live rows only.
- What the Jev gate's flags have caught.
- Whether the drain keeps up in long sessions, and how often poison rows are
  dropped.
- How sync's last-write-wins treats a row rewritten in place on two nodes.

## Appendix: File Index

| Path | Lines | Role |
| --- | --- | --- |
| `cairn/init_db.py` | 867 | schema, migrations, triggers |
| `hooks/storage.py` | 752 | `insert_memories`, `apply_confidence_updates` |
| `hooks/stop_hook.py` | 1,343 | capture, enforcement, Layers 2 and 3 |
| `hooks/parser.py` | 771 | block grammar and salvage |
| `hooks/write_queue.py`, `hooks/drain_queue.py` | 78, 157 | async write path |
| `hooks/retrieval.py` | 753 | `hybrid_search`, `retrieve_context`, Layer 2 |
| `hooks/prompt_hook.py` | 1,117 | bootstraps, Layers 1 and 1.5, handoff request |
| `hooks/pretool_hook.py` | 634 | file gotchas |
| `hooks/hook_helpers.py` | 1,129 | project resolution, rendering, gates |
| `hooks/enforcement.py` | 582 | stop checks, correction triggers |
| `cairn/embeddings.py` | 1,249 | scoring, `find_similar`, `find_nearest`, clusters |
| `cairn/consolidate.py` | 881 | nightly merge and contradiction passes |
| `cairn/query.py` | 2,258 | CLI |
| `cairn/daemon.py` | 929 | embedding daemon, TCP listener |
| `cairn/proxy/server.py`, `cairn/proxy/request_inject.py` | 651, 340 | cache-aware proxy |
| `cairn/jev_gate.py` | 1,179 | OpenRouter judge |
| `cairn/secrets.py` | 362 | secret pointers |
| `cairn/sync/changeset.py` | 556 | sync merge |
| `cairn/calibration_selfmod.py` | 446 | calibration review queue |
| `cairn/verify_stale.py` | 227 | stale-assertion flagging |
| `cairn/config.py` | 837 | thresholds |

Read in part or by signature only: `cairn/dashboard.py`, `cairn/sync/` beyond
`changeset.py`, `cairn/analyser.py`, `cairn/ingest.py`,
`cairn/contradiction_scan.py`, `cairn/memory_selfmod.py`, `hooks/pi_bridge.py`,
`hooks/posttool_hook.py`, and the test files cited above. Not read: the graph
fleet, org index, interface registry, AST parser, relevance grading, the A/B
harnesses, the `docs/` specs and the remaining test files beyond their names.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root.

- `git grep -n -i -E "archived_reason *= *(NULL|'')|unarchive|restore_memory|--restore" -- 'cairn/*.py' 'hooks/*.py'` — 19 hits, every one a `WHERE ... archived_reason IS NULL OR archived_reason = ''` read. `git grep -n -E 'archived_reason ?= ?\?' -- 'cairn/*.py' 'hooks/*.py'` lists the 14 writers; each binds a reason string. Control `git grep -c -E "archived_reason = \?" -- cairn/query.py` — 2.
- `git grep -n -E 'INSERT INTO (memory_annotation_log|confidence_log|memory_history)' -- 'cairn/*.py' 'hooks/*.py'` — nine hits: the history trigger, two in sync apply, three in `hooks/storage.py` feedback, `cairn/query.py:699` and two in `cairn/verify_stale.py`; none in `consolidate.py`, `contradiction_scan.py`, `archive_memory`, `delete_memory` or the supersession branches of `insert_memories`.
- `git grep -n -i -E 'DELETE FROM|UPDATE memory_history|UPDATE confidence_log|UPDATE memory_annotation_log' -- 'cairn/*.py' 'hooks/*.py'` — 22 hits; none deletes from `memories` or a log table, the one `memories_vec` delete precedes a re-insert (`cairn/embeddings.py:650-652`), and the one `UPDATE memory_history` is a backfill (`cairn/init_db.py:494`).
- `git grep -n -i -E 'tombstone|blocklist|denylist|rejected_value|never_store|do_not_store' -- 'cairn/*.py' 'hooks/*.py'` — eleven hits, all in `cairn/sync/changeset.py` and `cairn/sync/client.py`, the delete-sync tombstone on origin id. Control `git grep -c -E 'INSERT INTO correction_triggers' -- hooks/storage.py` — 1.
- `git grep -n -i -E 'valid_from|valid_to|valid_at|valid_until|invalid_at|event_time|occurred_at|bitemporal|effective_(from|at)' -- .` — no match. Control `git grep -c -E 'created_at|updated_at' -- cairn/init_db.py` — 16.
- `git grep -n -E 'user_id|team_id' -- hooks/retrieval.py hooks/prompt_hook.py cairn/embeddings.py hooks/pretool_hook.py` — no match. Control `git grep -c -E 'user_id' -- hooks/storage.py` — 10.
- `git grep -n -i -E 'quarantin|pending_review|candidate_status' -- 'cairn/*.py' 'hooks/*.py'` — no match. Control `git grep -c -E 'push_suppressed' -- cairn/memory_selfmod.py` — 8.
- `git grep -n 'resolve_review_item(' -- .` — three hits: the definition, a printed hint at `cairn/calibration.py:199` and `tests/test_calibration_selfmod.py:307`.
- `git grep -l -E 'drain_queue|write_queue|CAIRN_HOOK_ASYNC_WRITES' -- tests` — no match. Control `git grep -l -E 'insert_memories' -- tests` — 8 files.
- `git grep -n -E 'exclude_project' -- tests` — no match. Control `git grep -c -E 'exclude_project' -- hooks/retrieval.py` — 4.
- `git grep -n -E 'superseded=' -- tests` — no match. Control `git grep -c -E 'superseded="true"' -- hooks/hook_helpers.py` — 1.
- `git grep -n -E 'INSERT (OR [A-Z]+ )?INTO memories[[:space:](]' -- 'cairn/*.py' 'hooks/*.py'` — seven: `cairn/analyser.py:700`, `cairn/consolidate.py:254`, `cairn/ingest.py:1865`, `cairn/query.py:587`, `cairn/sync/changeset.py:451`, `hooks/storage.py:408` and `:417`.
- `git grep -n -i -E 'arxiv|bibtex|@article|@inproceedings|@misc|doi\.org|CITATION' -- .` — four hits, all the English word "citation" in code and specs; no citation file in `git ls-files`. Control `git grep -c -i -E 'benchmark' -- README.md` — 4.
- `git ls-files | grep -i -E 'security'` — no match. Control `git ls-files | grep -c -i -E 'licen[sc]e'` — 1.

## History

**2026-12-19** — [`26969d6eceed92a4ef6119413925708584ea4746`](https://github.com/jimovonz/cairn/commit/26969d6eceed92a4ef6119413925708584ea4746) — first report, at the merge of `fix/calibration-lag-pi-parity` dated 12 November 2026, the head of `main`. One mark, `negative_eval`. Screened before reading: two auto-run surfaces (an empty `.claude/settings.json` and the `hooks/` scripts the installer registers globally), two build-time `conftest.py` files, unpinned requirement ranges and a `CLAUDE.md` addressed to agents, read as data. Read only; nothing installed, built or run.
