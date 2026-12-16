---
title: "Cairntir"
eyebrow: "Verbatim drawers per project, corrected by appending, with one read path that drops what was superseded"
description: "A local SQLite memory server for coding agents: verbatim drawers by project, append-only corrections and settled predictions, and owner-issued grants that filter every read."
root: ../..
page_kind: system
source_name: "pnmcguire480/cairntir"
source_url: https://github.com/pnmcguire480/cairntir
archive_name: "pnmcguire480--cairntir"
revision: 85868b338c6b22d33b9a4556cd4120259a24e565
revision_url: https://github.com/pnmcguire480/cairntir/commit/85868b338c6b22d33b9a4556cd4120259a24e565
analyzed_at: 2026-12-15
licence: "MIT in LICENSE (Patrick McGuire), agreeing with pyproject.toml; no rider"
size: "54,976 lines of Python in 92 modules under src/cairntir; the memory core is memory/store.py (3,191 lines), mcp/backend.py (1,468), mcp/server.py (1,425), access.py (1,865), handoff.py (700), learning.py (563) and context.py (293)"
activity: "296 commits from 8 April to 4 December 2026, 277 by Patrick McGuire, 4 by Pnmcguire480 and 15 by dependabot; package version 1.14.1"
tests: "244 test files with about 1,981 test functions under tests, run by CI on Ubuntu, macOS and Windows across Python 3.11 to 3.13 with a coverage floor of 87; an opt-in LongMemEval-style R@5 subset under tests/eval"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "drawer store, project (wing) key and owner-issued grants | src/cairntir/memory/store.py:2926-2928 (`DrawerStore.search`), :2375-2391 (`context_candidates`), src/cairntir/access.py:968-1028 (`ScopedStore._matches`, `_rows`), :1168-1187 (`_list`), :1372-1400 (`search`), src/cairntir/mcp/server.py:1371-1378 (`_amain` binding the grant) | owner mode: recall, session_start and handoff put `wing = ?` into the sqlite-vec prefilter or the SQL read; with CAIRNTIR_GRANT_FILE set, the MCP server and CLI wrap the store in ScopedStore, whose reads keep only rows matching a grant's wing, rooms and drawer ids and withhold any row whose references point outside them, and a hidden successor still suppresses its visible predecessor without being named. Limits: wing is optional on recall, cross_recall reads every wing by design, session_start lists IDENTITY drawers from every wing in owner mode (src/cairntir/memory/retrieval.py:79), and grants are issued only through the Python API issue_grant | tests/unit/test_handoff.py:116-129, tests/unit/test_sharing_acceptance.py:219-229, :388-406"
  negative_eval: "task-mode handoff, wing-scoped handoff and grant-scoped reads | tests/unit/test_context_acceptance.py:278-283, :306-316, :238-260, tests/unit/test_handoff.py:116-129, tests/unit/test_sharing_acceptance.py:388-406 | populated assertions: a drawer superseded by a successor is absent from task-mode evidence and listed as excluded with reason superseded; with two live successors both are served as an unresolved conflict and the original is excluded; expired, future-valid, secret and injection-shaped matches leave no trace in the raw payload; handoff for one wing returns its own IDENTITY drawer and not another wing's; under a grant, session_start, handoff, cross_recall, audit and timeline omit a canary written in an unscoped room and wing while task handoff returns exactly the scoped drawer | the same files"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A drawer: verbatim text in a wing (project) and room (topic), one of four retrieval layers, free JSON metadata with optional code anchors, an optional claim and predicted outcome, and a write receipt naming host, capture path, session, model, an origin label, visibility, sensitivity and an optional validity window"
  storage: "One SQLite file with sqlite-vec: drawers, chunked vectors in vec_drawers, portable identity records, idempotent workflow runs, procedure tables and grants; automatic backups before migrations and on a schedule"
  retrieval: "sqlite-vec nearest neighbours over chunks with wing, room, layer and validity prefilters, reranked by a belief-mass and surprise divisor; a four-layer session listing; a budgeted handoff of whole drawers; file-anchor recall; a task mode that scans the wing, scores exact, semantic and anchor matches and returns receipts"
  write: "Only explicit calls: cairntir_remember, settle, correct, discover, a CLI, a spool-polling capture daemon and opt-in transcript recovery with --write; synchronous, embedded locally on write, no LLM"
  update_delete: "No drawer is deleted. Corrections, settlements and discovery transitions append a successor with supersedes_id; layer, anchors, belief mass, access counts and the legacy trust label are updated in place"
  scoping: "Wing on every row, applied as a filter on recall, handoff, session_start and task mode; cross_recall and identity-layer drawers span wings by design; owner-issued grants restrict a process to wings, rooms or drawer ids"
  integration: "MCP stdio server with 22 tools and handshake instructions; setup for Claude Code, Cline, Codex, Copilot CLI, Cursor, Gemini CLI, OpenCode and Qwen Code; a typer CLI; a grant-bound Claude SessionStart brief; Obsidian and Blender add-ons"
  background: "None by default; an opt-in local Dream worker writes advisory proposals to its own pending table, and a capture daemon turns spool files into drawers"
  trust: "Write receipts carry an origin label (agent_generated, user_asserted and others) set by the opening process; derived drawers are withheld when a source is superseded; discoveries carry a lifecycle state the agent sets; nothing waits on a person"
  strengths: "Corrections bound to a source hash and portable identity; settlement that appends an observation and keeps the verdict separate from the surprise; a task-mode read that excludes superseded, expired, secret and injection-shaped drawers and reports conflicts and its own scan bounds; grants enforced below every read"
  risks: "Only task-mode handoff drops superseded drawers, so recall, session_start and the default handoff serve corrected values beside their corrections; a rejected discovery's promoted ancestor stays in the essential layer; validity fields have no setter on any tool or command; procedure promotion waits on a callback no product surface supplies"
---

## 1. Executive Summary

Cairntir is a local memory server for coding agents. It keeps verbatim
*drawers* in one SQLite file with sqlite-vec, organised by wing (project) and
room (topic), and serves them over MCP to Claude Code, Codex, Cursor, Qwen Code
and other hosts. Nothing is deleted. A correction, a settled prediction or a
discovery transition appends a successor that points at its predecessor. The
notable part is task-mode handoff, which drops superseded, expired, secret and
injection-shaped drawers, reports conflicts and its own scan limit, and is pinned
by populated tests. The weak part is that the other read paths do not share
that filter. `cairntir_recall`, `session_start` and the default handoff serve a
corrected drawer beside its correction.

The design takes MemPalace's wing, room and drawer vocabulary and adds
falsifiable predictions, settlements and calibration on top
(`docs/lineage/mempalace.md`). Correction is identity-bound: `cairntir_correct`
refuses unless the caller supplies the source's portable identity and the
SHA-256 of its exact content. Scoped sharing is a bearer grant read from a file
at startup, enforced by a facade that refuses every store method it does not
implement.

**Licence.** MIT in `LICENSE`, matched by `pyproject.toml`, with no rider.
The grant covers what the wheel ships, which includes the two add-ons, the
Claude plugin manifest and the recipe documents (`pyproject.toml:87`).

## 2. Mental Model

A drawer is a quoted record, not a belief. It holds the text an agent or a
person chose to keep, plus a receipt saying which host, process, session and
model wrote it (`src/cairntir/provenance.py:54-70`). The MCP server stamps its
writes `agent_generated` and the CLI stamps `user_asserted`
(`src/cairntir/mcp/server.py:1361-1368`, `src/cairntir/cli.py:341-350`). That
label records which process opened the store. It does not record who typed.

**A drawer becomes memory only by an explicit call.** The handshake tells every
host that nothing is saved unless it calls `cairntir_remember`
(`src/cairntir/hosts.py:132-146`). There is no extraction and no model on the
write path.

**A drawer stops being current by being superseded, never by being removed.**
Three verbs append a successor with `supersedes_id`. `cairntir_correct` binds
to an exact source (`src/cairntir/agent_correction.py:109-113`) and refuses a
source that already has a successor, so a stale reader cannot fork the chain
(`:123-126`). `cairntir_settle` appends an observation that records the verdict
(`held`) apart from the surprise (`delta`), and leaves the verdict unrecorded
rather than guessed when only a delta is given
(`src/cairntir/mcp/backend.py:309-426`). Discovery transitions append a new
leaf (`src/cairntir/learning.py:184-231`).

**Whether a superseded drawer is still served depends on the read.** Task-mode
handoff walks each family, marks every ancestor of a current leaf
`superseded`, and returns two live successors as an unresolved conflict
(`src/cairntir/context.py:214-262`). The default handoff drops settled
predictions and closed questions from their own sections and nothing else
(`src/cairntir/handoff.py:489-560`). Recall, `session_start` and the rest of the
handoff annotate each drawer with a currentness label,
which is `historical` or `current` only for drawers whose text starts with
`decision:` and `unresolved` for everything else
(`src/cairntir/decision_currentness.py:15`, `:61-79`).

**A derived drawer is withheld when its source moves.** A drawer that names its
sources under `metadata.derived_from` is `needs_review` once any source has a
successor and `unknown` when a source is unreadable
(`src/cairntir/derivation.py:97-124`). Recall replaces its body with a notice,
and handoff moves it to review receipts (`src/cairntir/mcp/backend.py:534-545`,
`src/cairntir/handoff.py:379-389`). The status is recomputed on every read.

**Discoveries are the one place a lifecycle state is stored.** A discovery is a
drawer in room `discoveries` whose metadata carries `discovery_state`:
`signal`, `candidate`, `corroborated`, `promoted`, `rejected` or `expired`, with
a transition table (`src/cairntir/learning.py:23-53`). `session_start` lists
active discoveries, the leaves in `candidate`, `corroborated` or `promoted`
(`:386-389`, `src/cairntir/mcp/backend.py:791`).

**Belief mass ranks and never filters.** `reinforce` and `weaken` move a float
that divides the vector distance, floored at 0.1 so a weakened drawer is never
dropped (`src/cairntir/memory/belief.py:48-70`).

```mermaid
%% caption: Every write appends; only the task-mode handoff drops what a later drawer superseded, and a grant filters below all reads
flowchart TD
  w["remember, settle,<br/>correct, discover"]
  w --> d["drawers row:<br/>verbatim, never deleted,<br/>write receipt"]
  d --> s["Later drawer with<br/>supersedes_id"]
  s --> g["ScopedStore when a<br/>grant file is set:<br/>wing, rooms, ids"]
  g --> q{"Which read?"}
  q -->|"handoff task=..."| t["Task mode: exclude<br/>superseded, expired,<br/>secret, suspicious"]
  t --> c["Two live successors:<br/>both served,<br/>conflict unresolved"]
  q -->|"recall, session_start,<br/>default handoff"| l["Predecessor served<br/>beside its correction,<br/>labelled unresolved"]
  l ~~~ disc
  disc["Discovery promoted,<br/>later rejected"]
  disc --> rej["Rejected leaf:<br/>on_demand, dropped<br/>from Active discoveries"]
  disc --> anc["Promoted ancestor:<br/>still essential,<br/>listed every session"]
```

## 3. Architecture

Cairntir is a Python 3.11+ package with three entry points: `cairntir-mcp`, a
stdio MCP server (`src/cairntir/mcp/server.py:1336-1407`); `cairntir`, a typer
CLI with setup, handoff, recall, import, export, recover, reason and Dream
commands (`src/cairntir/cli.py`); and a capture daemon that polls a spool
directory (`src/cairntir/daemon/capture.py`). All three open the same
`DrawerStore` over one SQLite file.

The store loads sqlite-vec, keeps drawer text in `drawers` and chunk vectors in
the `vec_drawers` virtual table, with wing, room, layer, trust and
`valid_until` copied onto each vector row as prefilter columns
(`src/cairntir/memory/store.py:254-276`, `:915-934`, `:2289-2302`). Embeddings
are local, through FastEmbed by default. The schema is at version 8 and
migrates forward only, taking a backup first (`:125`, `:874-888`, `:1145-1179`).

Much of the tree is not memory. PALADIN verification runs, ideation planning,
managed Codex sessions, CodeGlass teach-back, hotfix cases and recipes account
for most of the 54,976 lines and store their records as drawers. This report
reads the store, the MCP surface, the read paths, corrections, discoveries,
grants and their tests.

### Deployment and ergonomics

Nothing runs besides the MCP subprocess the host launches. `pip install
cairntir` and `cairntir setup` initialise the store and register the server with
the hosts it detects. Storing needs no API key; the first embedding may
download a model, after which the server forces Hugging Face offline
(`src/cairntir/mcp/server.py:1349-1350`). The store is SQLite and readable with
any client, though vectors and portable records must stay consistent, which
`cairntir doctor` checks. Scoped mode needs a grant token in a file named by
`CAIRNTIR_GRANT_FILE`; without it the process is the owner.

## 4. Essential Implementation Paths

- **Capture.** `CairntirBackend.remember` validates anchors and a capture
  origin, builds a `Drawer` and calls `DrawerStore.add`
  (`src/cairntir/mcp/backend.py:218-299`). `add` refuses content carrying a
  swallowed tool-call envelope, embeds each chunk, and inserts the row, its
  chunks, its vectors and a portable identity in one transaction
  (`src/cairntir/memory/store.py:2218-2312`).
- **Semantic recall.** `DrawerStore.search` runs a sqlite-vec `MATCH` with
  `valid_until`, trust, wing, room and layer clauses, falls back to a full
  scan when chunks of the same drawers fill the engine's 4,096 limit, touches
  each hit, and reranks by belief (`:2885-2974`).
- **Session context.** `session_start` loads IDENTITY drawers from every wing,
  ESSENTIAL drawers of the wing, and active discoveries
  (`src/cairntir/memory/retrieval.py:79-82`, `src/cairntir/mcp/backend.py:775-811`).
  Default `handoff` composes predictions, identity, essential deltas, open
  questions, anchored drawers and recent activity for the wing under a
  character budget, whole drawers or none (`src/cairntir/handoff.py:351-455`).
- **Task mode.** `compose_task_context` scans the wing, excludes by validity,
  sensitivity, injection signals, malformed anchors and derivation status,
  scores exact, cosine at 0.75 and anchor matches, walks supersession families,
  and renders JSON whose total size, receipts included, fits the budget
  (`src/cairntir/context.py:129-293`).
- **Correction.** `correct_agent` checks the source's identity and hash, refuses
  secrets, predictions, typed drawers and stale sources, and appends the
  successor once per idempotency key through `execute_once`
  (`src/cairntir/agent_correction.py:54-172`).
- **Grants.** `issue_grant` stores a token hash with scopes and capabilities;
  `bind_grant` wraps the store in `ScopedStore`, whose `__getattr__` refuses any
  method it does not define (`src/cairntir/access.py:185-269`, `:929-931`).
- **Tests.** `tests/unit/test_context_acceptance.py`,
  `tests/unit/test_sharing_acceptance.py`, `tests/unit/test_handoff.py`,
  `tests/unit/test_learning.py`.

## 5. Memory Data Model

```text
drawers(id, wing, room, content, layer, metadata JSON, created_at,
        claim, predicted_outcome, observed_outcome, delta, supersedes_id,
        last_accessed_at, access_count, belief_mass, trust, valid_until,
        provenance JSON)
vec_drawers(chunk_id, embedding, drawer_id, wing, room, layer, trust, valid_until)
portable_records(identity UUID, drawer_id, record JSON)
workflow_runs(idempotency_key, operation, request_hash, state, attempt_count, result, error)
procedure_records, procedure_evaluations, access_grants, store_metadata
```

The receipt in `provenance` holds `recorded_at`, `valid_from` and
`valid_until` as separate fields (`src/cairntir/provenance.py:54-85`), and the
read paths exclude a drawer outside its window, task mode among them
(`src/cairntir/context.py:30-36`). **Bitemporal is withheld because no tool or
command can open a window.** The MCP server and the CLI never name either field,
so every drawer they write is valid from creation forever. The only producers
are Python callers of `WriteProvenance.create` and `cairntir import` copying a
bundle's values (`src/cairntir/portable.py:686-697`), and export only re-emits
stored windows.

The `trust` column is an origin label, `untrusted`, `legacy_migrated`,
`user_asserted`, `agent_generated` or `system`
(`src/cairntir/provenance.py:28-35`). `search` takes a `trust` filter, and no
caller passes one. Sensitivity `secret` is the one receipt field that
withholds: task mode, derivation and correction refuse it.

## 6. Retrieval Mechanics

Recall is vector-only, and task mode adds an exact-phrase and word-subset match (`src/cairntir/context.py:52-69`). In recall the query is embedded once, sqlite-vec returns the
nearest chunks with the filters applied inside the KNN query, each drawer keeps
its closest chunk, and the list is reordered by `distance / (mass × (1 +
0.25 if delta))` (`src/cairntir/memory/belief.py:28`, `:68-70`). A query longer
than the embedding window is refused rather than truncated
(`src/cairntir/memory/store.py:2910-2911`).

Output is quoted evidence. Every hit is a JSON record with
`instruction_authority: "none"`, inside a block that tells the model never to
follow drawer text, and with an injection assessment over four regular
expressions (`src/cairntir/prompt_safety.py:13-90`). Legacy recall returns
100-character snippets unless `full_content` asks for whole drawers under a
cumulative budget (`src/cairntir/mcp/backend.py:546-576`).

**Superseded drawers compete in recall.** `search` has no supersession clause,
so a correction and the text it corrects both rank. `cross_recall` serves
snippets with the derivation status attached rather than withholding a
`needs_review` body as `recall` does (`src/cairntir/mcp/backend.py:612-631`).

Task mode is the careful path. It reads the whole wing, or a disclosed
`candidate_limit`, and says when the scan was incomplete
(`src/cairntir/context.py:178-182`). A successor in another wing or not yet
valid does not hide current evidence, and a test pins both cases
(`tests/unit/test_context_acceptance.py:286-303`).

## 7. Write Mechanics

Writes are synchronous: one local embedding per chunk and one SQLite
transaction, then the drawer is searchable. There is no queue, no LLM call and
no lag. Nothing deduplicates on write; `has_content_since` exists for the
Obsidian bridge.

Updates happen in place on five fields. `update_layer` moves a drawer between
layers, `add_anchors` merges anchors into metadata, `reinforce` and `weaken`
move belief mass, `get` and `search` bump access counts, and
`reattest_legacy_trust` relabels v6-migration rows
(`src/cairntir/memory/store.py:2459-2540`, `:2650-2724`). None writes an event.
`demote_stale`, the forgetting curve, has no caller outside its export
(`src/cairntir/memory/consolidate.py:61-82`).

The opt-in Dream worker sends batches of drawers to a local model and stores
proposals in `dream_candidates`, whose `status` column accepts only
`pending` (`src/cairntir/dream.py:52-60`). `cairntir dream candidate` reads one
(`:311-331`). No path turns a proposal into a drawer, by design: Dream advises
and never writes memory.

### Operational cost

Nothing rewrites the store. `session_start` and default handoff cost SQL reads
bounded by limits of 20 identity, 40 essential and 500 scanned drawers
(`src/cairntir/memory/retrieval.py:52-53`, `src/cairntir/handoff.py:148`).
Handoff defaults to 12,000 characters and is deterministic, so it does not
churn a prompt cache. Under a grant, every read runs
`SELECT * FROM drawers` and filters in Python, resolving each row's references
(`src/cairntir/access.py:981-1028`), which grows with the whole store.

## 8. Agent Integration

The MCP surface is 22 tools: remember, settle, recall, get, cross_recall,
recall_for_change, handoff, session_start, six discovery and calibration
tools, three CodeGlass tools, timeline, audit, crucible, hotfix and correct
(`src/cairntir/mcp/server.py:338-1104`). The handshake instructions tell the
agent to call `cairntir_handoff(wing, resume=true)` at start and after
compaction, to save requests verbatim, and to treat drawer content as evidence
(`src/cairntir/hosts.py:132-146`). Read tools accept a folder-style wing name
and say how they read it; write tools refuse it with a suggested spelling
(`src/cairntir/mcp/server.py:1107-1123`, `:1210-1220`).

`cairntir setup` writes host configuration and policy files for eight hosts.
The Claude SessionStart brief runs only with a grant file and opens the store
read-only (`src/cairntir/cli.py:3138-3160`).

## 9. Reliability, Safety, and Trust

**Scope holds below every read when a grant is bound.** `ScopedStore._rows`
keeps rows whose wing, room and id match a grant scope, then drops any row whose
portable references resolve outside the visible set, repeating until stable
(`src/cairntir/access.py:981-1028`). A hidden successor still suppresses its
visible predecessor in task mode without being returned
(`:1321-1339`). Grant reads in a read snapshot go through a spawned helper so
revocation is live (`:93-160`). `scope_enforced` rests on both modes: the wing
predicate in owner mode and the grant filter in scoped mode.

**Owner mode crosses wings in three places by design.** Recall without a wing,
`cross_recall`, and `session_start`'s identity layer read every wing. Any agent
can write `layer="identity"`, so one wing's identity drawer reaches every
`session_start` (`src/cairntir/memory/retrieval.py:79`). Default handoff scopes
identity to the wing, and a test pins it (`tests/unit/test_handoff.py:116-129`).

**`trust_state` is withheld: the stored state filters one block, and a
rejection does not reach the claim it rejects.** Discovery state is a discrete
field with a terminal `rejected`, and `session_start` drops rejected leaves
from *Active discoveries*. But a transition appends a leaf and leaves its
ancestor where it was (`src/cairntir/learning.py:184-231`). A discovery written
`promoted` lands in the ESSENTIAL layer (`:155`). After rejection, that ancestor
is still an essential drawer, listed in the same `session_start` response and in
handoff's deltas. The agent also sets state freely: `cairntir_discover` accepts
`promoted` at creation for `user` and `cairntir` novelty, and
`cairntir_discovery_transition` is on the same surface
(`src/cairntir/mcp/backend.py:813-868`). Automatic scan results are written as
`candidate`, an active state, under a heading reading *"human review required"*
(`src/cairntir/learning.py:328`, `src/cairntir/mcp/backend.py:948`).

**`human_review` is withheld: the one approval gate has no product caller.**
`ProcedureBook.promote` refuses unless an `operator_approval` callback returns
`True` for the exact revision and evaluation hashes
(`src/cairntir/procedures.py:1182-1214`). Every construction of `ProcedureBook`
under `src/` passes no callback, and no MCP tool or CLI command reaches
`promote`. The documentation shows the callback as code the embedding
application writes (`docs/evaluated-procedures.md:47-60`), so the reviewer is
whatever that function decides. Discoveries, the agent-facing lifecycle, have
no gate at all.

**`audit_log` is withheld.** Content is append-only and the receipts are
immutable, but the five in-place updates above leave no record, and
`workflow_runs` updates its own rows. **`tombstone` is withheld:** a correction
supersedes a record, and the corrected text can be remembered again as a new
drawer that nothing compares with it.

**Injection.** Drawer text is always quoted with a boundary, and task mode
excludes drawers matching the injection patterns. Recall and `session_start`
flag them and serve them.

**Disclosure.** `SECURITY.md` asks for private reports through GitHub
advisories. I found no authorisation or data-exposure defect to report.

## 10. Tests, Evals, and Benchmarks

The suite is large and specific. `test_context_acceptance.py` pins task mode:
superseded originals excluded with a reason, branching successors as a
conflict, inapplicable successors not hiding evidence, and four exclusion
reasons leaving nothing in the raw payload
(`tests/unit/test_context_acceptance.py:238-316`). Each negative case seeds a
drawer that matches the task and asserts its exclusion receipt, so it cannot
pass on an empty scan. `test_sharing_acceptance.py` asserts that a scoped
`search` with `limit=1` returns the in-scope drawer among twelve hidden ones,
and that five backend reads omit an out-of-scope canary while task handoff
returns exactly the scoped drawer (`tests/unit/test_sharing_acceptance.py:219-229`,
`:388-406`). These earn `negative_eval`.

No test asserts that recall or `session_start` omits a superseded drawer, which
matches the code. `tests/unit/test_learning.py` covers transitions and the
learning log and not the ESSENTIAL ancestor.

`docs/benchmarks/longmemeval.md` reports R@5 at 96.38% (453/470) on
LongMemEval_S cleaned for version 1.13.0 on 12 November 2026, retrieval only,
with a hash-embedder control scoring 6/30. The script is committed
(`scripts/longmemeval_bench.py`); the per-question results file is not, so the
figure does not recompute from the tree. No paper is cited. I ran nothing:
read only; nothing installed, built or run.

## 11. For Your Own Build

### Steal

- **Bind a correction to the exact bytes it corrects.** Require the source's
  stable identity and content hash, and refuse a source that already has a
  successor.
- **Keep the verdict apart from the surprise** when settling a prediction, and
  record no verdict rather than infer one from prose.
- **Make the context read report what it left out**: excluded ids with reasons,
  omitted ids for budget, unresolved conflicts and whether the scan was
  complete.
- **Enforce a grant in a facade that refuses unknown methods**, so a new store
  method is denied until someone writes its scoped version.

### Avoid

- **One supersession filter on one read path.** Put "is there a live
  successor" in the store's read function, or every new surface serves
  corrected text.
- **A lifecycle that appends a leaf and leaves the ancestor's layer alone.** A
  rejection has to move what made the claim visible.
- **Validity fields with no setter.** A window nothing can open reads as
  bitemporal and behaves as `created_at`.

### Fit

Cairntir suits one developer running several coding hosts against one machine,
who wants explicit saves and a deterministic handoff, and will use task mode
for anything where a corrected value matters. Its scoped mode is real and
expensive at size, since every read scans the store in Python. Anyone who needs
memory written for them, contradiction resolution across all reads, or a
person in the admission path should choose a different design.

## 12. Open Questions

- Will the superseded filter move from `compose_task_context` into `search` and
  the layer listings, or is the legacy path kept as it is on purpose?
- Should a discovery transition demote its ancestor out of ESSENTIAL?
- Is there a planned CLI or MCP route to `ProcedureBook.promote`, and who
  supplies the approval callback when there is?
- Will `remember` or `import` expose `valid_from` and `valid_until`?

## Appendix: File Index

- **Storage and schema:** `src/cairntir/memory/store.py`, `src/cairntir/provenance.py`, `src/cairntir/memory/taxonomy.py`, `src/cairntir/portable.py`.
- **Write path:** `src/cairntir/mcp/backend.py` (`remember`, `settle`, `correct`), `src/cairntir/agent_correction.py`, `src/cairntir/learning.py`, `src/cairntir/daemon/capture.py`.
- **Retrieval:** `src/cairntir/memory/retrieval.py`, `src/cairntir/memory/belief.py`, `src/cairntir/memory/anchors.py`.
- **Context assembly:** `src/cairntir/handoff.py`, `src/cairntir/context.py`, `src/cairntir/decision_currentness.py`, `src/cairntir/derivation.py`, `src/cairntir/prompt_safety.py`.
- **Scope:** `src/cairntir/access.py`.
- **Background and review:** `src/cairntir/dream.py`, `src/cairntir/procedures.py`, `src/cairntir/memory/consolidate.py`.
- **MCP and CLI:** `src/cairntir/mcp/server.py`, `src/cairntir/hosts.py`, `src/cairntir/cli.py`.
- **Tests:** `tests/unit/test_context_acceptance.py`, `tests/unit/test_sharing_acceptance.py`, `tests/unit/test_handoff.py`, `tests/unit/test_learning.py`.
- **Not read beyond grep:** `paladin_*`, `ideation_*`, `managed*`, `codex_managed.py`, `hotfix.py`, `codeglass.py`, `study.py`, `obsidian*.py`, `recipes/`, `reason/`, the add-ons and `plans/`.

### Recorded searches

Run from the tree root at the pinned revision. Each was paired with a pattern
that matches.

- `git grep -n -i -E 'tombstone|blocklist|denylist'` — no match; control `git grep -c -E 'supersedes_id' -- src` matches in access.py and agent_correction.py.
- `git grep -n -E 'DELETE FROM drawers'` — only `scripts/verify_mutations.py` and fault injections under `tests/`; control `git grep -c -E 'DELETE FROM' -- src` matches dream.py, dream_controller.py and store.py (vectors and chunks during reindex).
- `git grep -n -E 'valid_from|valid_until' -- src/cairntir/mcp src/cairntir/cli.py` — no match; control `git grep -c -E 'valid_from' -- src/cairntir/context.py` returns 1.
- `git grep -n -E 'valid_until=|valid_from=' -- src` — copies of an existing receipt in agent_correction.py, obsidian_bridge.py, questions.py and portable.py, two cost-estimate fixtures in cost.py, and provenance.py itself.
- `git grep -n -E 'operator_approval='` — docs/evaluated-procedures.md, plans/ and tests only; nothing under src.
- `git grep -n -E 'demote_stale' -- src scripts` — the definition and the `memory/__init__.py` export only.
- `git grep -n -E '(store|_store|_owner|self)\.search\(' -- src` — five callers, none passing `trust=`.
- `git grep -n -i -E 'audit_log|mutation_log|event_log|memory_events|drawer_events' -- src` — no match; control `git grep -c -E 'workflow_runs' -- src/cairntir/memory/store.py` matches.
- `git grep -n -E 'update_layer\(' -- src` — `access.py:1406` (scoped passthrough) and `consolidate.py:81` (inside `demote_stale`).
- `grep -n -i -E 'renamed|formerly|previously known' README.md CHANGELOG.md` — no match.

## History

**2026-12-15** — [`85868b338c6b22d33b9a4556cd4120259a24e565`](https://github.com/pnmcguire480/cairntir/commit/85868b338c6b22d33b9a4556cd4120259a24e565) — first report, at the commit telling every connected host that memory is saved only on request (pull request 190), dated 4 December 2026, version 1.14.1. Two marks, `scope_enforced` and `negative_eval`; `trust_state`, `bitemporal` and `human_review` withheld as near-misses ([section 9](#9-reliability-safety-and-trust)). Screened before reading: auto-run surfaces in `.claude-plugin/`, `.codex/config.toml`, `.cursor/`, `.mcp.json` and `.vscode/settings.json`, and seven `conftest.py` files that execute under pytest; no licence rider. Read with `git grep` and `sed`; nothing installed, built or run.
