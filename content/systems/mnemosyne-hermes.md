---
title: "Mnemosyne Hermes"
eyebrow: "A downstream Hermes provider distribution: a vendored, heavily patched provider over a patched engine, plus a standalone SQLite store"
description: "A Hermes memory-provider distribution that vendors and patches the Mnemosyne provider and engine, gates every edit by hash, and ships a small keyword store."
root: ../..
page_kind: system
source_name: "juanmackie/mnemosyne-hermes"
source_url: https://github.com/juanmackie/mnemosyne-hermes
archive_name: "juanmackie--mnemosyne-hermes"
revision: 31fe48b7081142fd7d4ad29f8146d82c440d34b1
revision_url: https://github.com/juanmackie/mnemosyne-hermes/commit/31fe48b7081142fd7d4ad29f8146d82c440d34b1
analyzed_at: 2026-12-15
licence: "MIT in LICENSE (Copyright (c) 2025 Mnemosyne Contributors); the vendored provider and the engine patches are MIT, Abdias J (AxDSan), per NOTICE and integrations/hermes-provider/LICENSE.upstream; no rider"
size: "Python: 11,036 lines in the vendored provider package (6,833 in its __init__.py), 11 engine patches of 4,268 lines against mnemosyne-memory 3.15.1, and 3,621 lines in the standalone lite store; the engine itself is a pinned dependency and is not in the tree"
activity: "2,292 commits from 26 October 2025 to 14 December 2026. The first 1,550, by Rand Arete to 23 November 2025, build a Rust product; none follow until 20 August 2026, after which 742 commits under Juan Mackie identities, a pi-agent identity and other agent identities turn it into a Hermes provider distribution (3.0.0 on 27 September 2026, 3.1.0 on 14 December 2026)"
tests: "57 Python files under tests/ (24,886 lines, 706 test_ functions); the CI engine-contract job installs the pinned engine, applies the patches and runs them with the engine required, plus a 14-case prefetch evaluation"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "the provider's in-tree reads over the engine store | integrations/hermes-provider/hermes_memory_provider/__init__.py:467-490, :3706-3711, :5281-5290, :5899-5908; integrations/engine-patches/core-beam.py.patch:1575-1592 | the recent-session prefetch source and the identity read filter session_id = ? on the Hermes-assigned session; mnemosyne_validate and the update fallback resolve a row only through the engine's session-or-global clause, and the patched engine get carries the same clause from one runtime snapshot. Limits: the agent widens any row with scope='global', MNEMOSYNE_CROSS_SESSION collapses the engine clause, and the main recall predicate is engine code outside this tree | tests/test_provider_db_path.py:507-509, tests/test_engine_recall_precision.py:195-208"
  negative_eval: "engine recall and the provider's prefetch, as committed cases | tests/test_engine_recall_precision.py:195-208, tests/test_engine_recall_scope.py:96-115, bench/hermes_prefetch_eval.py:37 | a row written by another session is asserted absent from a recall whose result is asserted to hold three expected ids; a lexical hit from another domain is asserted present in the baseline and absent under the score floor; fourteen prefetch cases fail on any forbidden label, foreign session and expired rows among them, and the CI engine-contract job runs all three with the engine required | tests/test_engine_recall_precision.py, tests/test_engine_recall_scope.py, bench/hermes_prefetch_eval.py"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "An engine row: each user and assistant turn, cut to its first 500 or 800 characters, with a [USER] or [ASSISTANT] prefix, agent-written facts, mirrored Hermes MEMORY.md and USER.md entries, triples, and episodic summaries the engine's sleep writes. The lite store keeps one text row per memory in a namespace"
  storage: "The mnemosyne-memory engine's SQLite file under the Hermes home, with FTS5 and sqlite-vec; the provider adds an audit_log table and a native-mirror mapping table to that file, a review-ledger JSONL beside it, and pending JSON files under pending/memory. The lite store is a separate SQLite file with FTS5"
  retrieval: "Engine recall, FTS5 and sqlite-vec fused with importance and recency, patched to calibrate cosine and scope the vector arm; the provider prefetch adds a recent-session source, label narrowing and a relative score floor, capped at 8,000 characters. Lite: FTS5 BM25 with a substring fallback"
  write: "sync_turn writes every qualifying turn synchronously under a lock in one deferred transaction; tool writes through mnemosyne_remember and the other tools; Hermes built-in memory writes mirrored; optional write approval stages writes to JSON files"
  update_delete: "mnemosyne_update, invalidate, validate and forget act by id behind the session-or-global clause; a native remove or replace retires only the mirror row the provider owns; the engine's content dedup stays session-local"
  scoping: "Hermes session id with a global escape, applied by the engine and by the provider's own reads; a separate shared surface database; per-profile owner on mirror mappings. Lite: a caller-chosen namespace"
  integration: "A Hermes MemoryProvider with four tools exposed by default and 30-plus on opt-in, lifecycle hooks, a hermes mnemosyne CLI, an installer, seven cron jobs; the lite store has a CLI and a four-tool MCP stdio server"
  background: "Engine sleep every tenth synced turn in a thread and nightly from cron across all sessions; weekly integrity, hygiene and monthly compaction jobs"
  trust: "Veracity and trust_tier labels are stored and rendered beside a row and used for ranking; a manual review CLI proposes corrections and records outcomes in a sidecar ledger, and applies nothing"
  strengths: "Every divergence from upstream is a hash-gated, dated ledger entry; the engine is refused unless its source hashes match audited patches; turn capture is atomic; a native correction retires exactly the mirror the provider owns; committed must-not cases run against the real engine in CI"
  risks: "The audit table is best-effort and skipped by sync_turn, batch, apply_pending, triples and cron sleep; the write-approval queue is drained by a tool the agent holds; the main read predicate and the store live in a dependency; local additions equal to 78.8% of the upstream provider are carried as a snapshot"
---

## 1. Executive Summary

Mnemosyne Hermes is a distribution layer, not a memory engine. It ships a
vendored, heavily patched copy of the Hermes provider from `mnemosyne-memory`
3.15.1, eleven audited patches to that engine, an installer, and a separate
keyword store with an MCP server. The engine itself, reviewed as
[Mnemosyne](../mnemosyne/), is a pinned dependency. The notable part is the
discipline around a downstream fork: every local edit is a dated, hash-gated
ledger entry, and the engine is refused unless its bytes match audited
digests. The weak part is what the provider adds to the memory itself: an
audit table that most write paths skip, and a write-approval queue the agent
drains with its own tool.

The history has two products in 2,292 commits. The first 1,550, from
26 October to 23 November 2025, are a Rust memory and orchestration system by Rand Arete.
Nothing follows until 20 August 2026, when commits under Juan Mackie's
identities begin, joined from 23 August by a `pi-agent` identity. The 3.0.0
release on 27 September 2026 removes the Rust tree and the orchestration code
(`CHANGELOG.md:386-476`). The README calls `rand/mnemosyne` *"a different
project that shares the name"* and, in the same item, the Rust product this
repository was a rewrite of (`README.md:379-381`). Only the Python
distribution is at the pin.

## 2. Mental Model

A memory is an engine row. Three producers write rows: the provider's
`sync_turn` after every turn, the agent through `mnemosyne_remember` and its
siblings, and Hermes's built-in memory through `on_memory_write`. A turn is
stored as its first 500 user and 800 assistant characters, at importance 0.5
and 0.15 (`integrations/hermes-provider/hermes_memory_provider/__init__.py:525-550`,
`:4016-4044`).
Nothing is believed or doubted: `veracity` and `trust_tier` are labels the
prefetch prints beside a row (`:3880-3884`) and the engine uses to rank.

A row is visible to its session and to every session once its scope is
`global`; the default scope is `session` (`:2209`). It stops being served when
it is superseded, expired, deleted, or consolidated into an episodic summary
by the engine's sleep. A Hermes `MEMORY.md` entry the user removes retires
only the engine row whose mapping the provider recorded for it
(`:6446-6480`, `:6700-6722`).

With `memory.write_approval` on, a tool write is staged as a JSON file and
waits (`:136-167`, `:4515-4532`). The staged reply tells the model to call
`mnemosyne_apply_pending`, which commits it. The review CLI proposes a
correction for one memory against a supplied transcript excerpt, records the
operator's verdict in a JSONL ledger, and applies nothing
(`integrations/hermes-provider/PATCHES.md:640-648`).

```mermaid
%% caption: Every write lands in the engine's session-scoped store; the audit row is written on some paths and skipped on others, and the approval queue's exit is an agent tool
flowchart TD
  turn["sync_turn<br/>every turn, first<br/>500 and 800 chars"]
  tool["mnemosyne_remember<br/>agent tool"]
  native["on_memory_write<br/>Hermes MEMORY.md"]
  tool --> gate{"write_approval<br/>on?"}
  gate -->|"yes"| staged["pending/memory/<br/>id.json"]
  staged --> apply["mnemosyne_apply_pending<br/>agent tool"]
  gate -->|"no"| row
  apply -->|"no audit row"| row
  turn -->|"one deferred<br/>transaction,<br/>no audit row"| row
  native -->|"mapping row"| row
  row["Engine working_memory<br/>scope session<br/>or global"]
  row --> sleep["Engine sleep:<br/>every 10th turn,<br/>nightly cron"]
  sleep --> epi["Episodic summary"]
  row --> read{"session_id = ?<br/>OR scope global"}
  epi --> read
  read --> pre["Prefetch block<br/>8,000 chars max"]
  pre --> prompt["Next Hermes turn"]
  tool -->|"best-effort"| audit["audit_log row"]
```

## 3. Architecture

Two things ship and they share no code. The provider
(`integrations/hermes-provider/`) is a Hermes `MemoryProvider` with id
`mnemosyne`, installed as a plugin directory under `$HERMES_HOME/plugins`.
It imports the engine (`mnemosyne.core.beam.BeamMemory`) from the Hermes
virtualenv, where `install.sh` installs `mnemosyne-memory[embeddings]>=3.15.1,<3.16`
and applies the eleven patches (`integrations/hermes-provider/pyproject.toml:16`,
`scripts/apply_engine_patches.py`). The lite surface (`src/mnemosyne_lite/`)
is a standalone SQLite FTS5 store with a CLI and an MCP stdio server, and is
not a Hermes provider (`SECURITY.md:5-10`). The provider package is 11,036
lines of Python, 6,833 of them in `__init__.py`; the eleven engine patches are
4,268 lines; the lite store is 3,621.

The engine's SQLite file holds working, episodic, embedding, entity and triple
tables. The provider adds `audit_log` (`hermes_memory_provider/audit.py:37-51`)
and `mnemosyne_hermes_native_mirror_mappings` (`__init__.py:6560-6564`) to the
same file, writes `<db>.review-ledger.jsonl` beside it
(`review_ledger.py:50-53`), and stages approvals under
`$HERMES_HOME/pending/memory`.

### Deployment and ergonomics

Nothing has to run besides Hermes. No API key is needed to store or recall;
the engine's consolidation uses the model Hermes is already configured with.
`./install.sh --dry-run` then `./install.sh` installs the provider, the
engine and its patches, registers seven cron jobs, and runs
`hermes mnemosyne doctor --no-fix` before committing (`README.md:69-110`).
`doctor` hashes the resolved engine files against
`integrations/engine-patches/manifest.json` and fails on drift
(`PATCHES.md:651-660`). The store is one SQLite file, backed up daily with
fourteen snapshots retained; it is repairable with SQLite tools, not by hand
in an editor.

## 4. Essential Implementation Paths

- **Turn capture.** `sync_turn` (`__init__.py:3979-4077`) skips cron,
  subagent and background contexts, then writes the user and assistant text,
  and tool messages when opted in, inside `_atomic_sync_turn_writes` under the
  Beam lock (P38, `PATCHES.md:586-595`). Every tenth turn it starts the
  engine's sleep in a thread (`:4071-4073`, `:4319`).
- **Tool writes.** `_handle_remember` stages or calls `beam.remember`
  (`:4515-4549`); `_handle_batch`, `_handle_triple_add`
  (`:5405-5421`), `_handle_scratchpad_write` and the canonical and persona
  tools write through engine helpers.
- **Native mirror.** `on_memory_write` (`:6446-6530`) writes a mirror row
  and a mapping keyed on profile owner, session and native entry id;
  `_retire_native_mirror` (`:6624-6730`) invalidates only an owned row, and
  only once no other mapping points at it.
- **Retrieval.** `_handle_recall` (`:4629`) calls `beam.recall`, then label
  narrowing and a zero-result retry (P48 to P53). `prefetch`
  (`:3299`) and `_prefetch_bank` (`:3728`) build the injected block.
- **Correction.** `_handle_update`, `_handle_invalidate`, `_handle_validate`
  (`:5281-5330`) and `_handle_forget` (`:5937-5953`) act by id behind
  `_visible_memory_clause` (`:5899-5908`) or the patched engine's own clause.
- **Approval.** `_stage_pending_write` (`:151-167`) and
  `_handle_apply_pending` (`:5557`), with an exclusive `.applying` claim (P36).
- **Engine patches.** `integrations/engine-patches/*.patch`, applied by
  `scripts/apply_engine_patches.py` only to source matching the manifest's
  original digests.

## 5. Memory Data Model

The engine's `working_memory` row carries `id`, `content`, `source`,
`session_id`, `scope`, `importance`, `veracity`, `trust_tier`,
`valid_until`, `superseded_by`, `metadata_json` and timestamps; the provider
reads those columns directly (`__init__.py:479-487`). The schema is the
engine's and is not in this tree.

The provider's own tables:

```text
audit_log(event_id, timestamp, action, memory_id, bank, scope, profile,
          session_id, source_tool, tokens_used, reason, metadata_json)
mnemosyne_hermes_native_mirror_mappings(mapping_id, target, source,
          hermes_session_id, owner_id, native_entry_id, content_sha256,
          engine_memory_id)
lite memories(id, content, namespace, importance, context, summary,
          keywords, created_at, access_count, last_accessed)
```

`audit_log` holds ids, hashes and bounded metadata from an allowlist, never
content (`audit.py:22-27`). The review ledger holds review and outcome
events with SHA-256 hashes of the original, the evidence and the replacement,
and no memory text (`PATCHES.md:646`).

Time is `valid_until` on a row, an expiry date the agent may supply. The
triple tools take `valid_from` and `valid_until`, and
`_handle_triple_add` passes `None` when the agent omits `valid_from`, leaving
the default to the engine (`:5409`, `:5417`). The triple tools are outside the
default exposure.

## 6. Retrieval Mechanics

Recall is the engine's hybrid of FTS5 and sqlite-vec with importance and
recency. The patches change it materially: calibrated distance-to-cosine
across int8, float32 and bit stores, a vector admission threshold of 0.80
for rows with no lexical match, prefix matching for FTS terms of four or more
characters, and a vector arm that resolves the caller's visible rowids first
so that `k` means k of the visible rows (`integrations/engine-patches/README.md:11-60`).

The prefetch, which Hermes injects every turn, merges the memory bank with a
recent-session source: up to two of this session's latest `[USER]` rows that
share a token with the query or clear a cosine of 0.45 (`__init__.py:467-490`,
P61 to P66). A relative score floor of 0.45 drops weak trailing rows (P58).
The whole block is capped at 8,000 characters, identity and model context
included (`:704-716`), and raw tool and delegation captures are excluded by
default.

Each P-entry carries its own measured reason in `PATCHES.md`, and several
record a development and a holdout figure. Those are the project's synthetic
fixtures, not production traffic, and the results files say so
(`bench/HERMES_PREFETCH_RESULTS.md:3`).

## 7. Write Mechanics

Turn capture is synchronous on Hermes's sync executor: the turn's rows and
their entity enrichment commit together or not at all, and a row is
retrievable as soon as the transaction commits. The engine's sleep runs in a
background thread every tenth turn, with the provider lock released during
model calls (P22), and nightly from cron with `--all-sessions`
(`scripts/maintenance/mnemosyne-maintain.py:953-975`). That nightly pass runs
database-wide, so its model cost follows the day's unconsolidated rows across
every session.

Writes are additive. The engine merges an exact duplicate within the same
session; the patch comment states that this lookup *"selects only this
session"* (`integrations/engine-patches/core-beam.py.patch:1368-1370`). A
value written again in another session is a new row.

Deletion is by id: `mnemosyne_forget` calls `forget_working`, and
`mnemosyne_validate` with `action='delete'` issues a `DELETE` behind the
visibility clause (`__init__.py:5314-5318`). The lite store's `consolidate`
deletes byte-identical rows within a namespace, and only with
`auto_apply` (`src/mnemosyne_lite/storage.py:1355-1435`).

Nothing filters what the agent writes beyond a secret-redaction pass on the
lite store's turn capture (`src/mnemosyne_lite/redact.py`).

## 8. Agent Integration

The provider exposes four tools by default: `mnemosyne_remember`,
`mnemosyne_recall`, `mnemosyne_stats` and `mnemosyne_forget`
(`__init__.py:1950-1955`). `memory.mnemosyne.tools: ["*"]` exposes all of
`ALL_TOOL_SCHEMAS`, including `mnemosyne_validate`, `mnemosyne_apply_pending`,
the shared-surface tools and the triple tools (`:1935-1946`, `:2641-2667`).
Hermes calls `prefetch` before a turn, `sync_turn` after it, and
`on_pre_compress`, `on_session_end`, `on_delegation` and `on_memory_write` at
their events.

The engine's own `mnemosyne mcp` server is a second door to the same file.
One patch narrows its `tools/list` to the 28 MCP-callable tools
(`integrations/engine-patches/README.md:18`). It runs outside the provider,
so none of the provider's audit or mirror logic applies to it.

The lite MCP server offers four tools over its own file and takes the
namespace from the call (`src/mnemosyne_lite/tools.py:153-166`).

## 9. Reliability, Safety, and Trust

**The audit table is best-effort, and most write paths do not call it.**
`AuditLog` describes itself as append-only with writes that are
*"best-effort so audit trouble never breaks memory mutations"*
(`audit.py:67-73`), and `_audit_event` swallows every exception
(`__init__.py:2286-2295`). Remember, shared remember and forget, sleep,
invalidate, validate, update, forget, import, canonical remember and task
progress record an event. `sync_turn`, `_handle_batch`, `_handle_apply_pending`, the triple tools,
`_handle_forget_canonical`, the scratchpad tools, native-mirror retirement and
the cron sleep record none. A forget whose owner cannot be resolved deletes
with no event (`:5942-5949`). This is why `audit_log` is withheld.

**The approval queue's exit is on the producer's surface.** With
`write_approval` on, `_handle_remember` stages the write and answers
*"Write staged for approval. Use mnemosyne_apply_pending to commit."*
(`:4531`). `mnemosyne_apply_pending` is a registered tool that *"bypass[es]
the write_approval gate"* (`:5557-5562`). The tree holds no other drain of
`pending/memory`. Under the default four tools nothing in this tree drains the
queue at all. Either way `human_review` is withheld.

**Trust is a label.** `veracity` and `trust_tier` reach the prefetch as a
printed tag (`:3880-3884`) and the engine's ranking; no read in this tree
excludes a row by either. The engine's recall takes a veracity filter
(`bench/PRECISION_SCOPE_ANALYSIS.md:11`), and `_handle_recall` forwards only
`top_k`, the temporal arguments, `explain` and three weights (`:4644-4654`).
`trust_state` is withheld.

**The fork discipline is the strongest thing here.** Every vendored file that
differs from upstream must carry a `# LOCAL PATCH:` marker and a ledger entry,
and `tests/test_vendored_provider.py` fails on an undeclared hash change
(`PATCHES.md:8-18`). The ledger records 4,109 net added lines, 78.8% of
the upstream provider's 5,217, that a patch-regeneration commit once dropped
a hunk and left `main` red for two weeks, and a decision dated 2026-11-10 to
become a formal fork (`PATCHES.md:520-560`).

**Scope is a conversation boundary for one user.** The session id comes from
Hermes, not from a tool argument. The agent can publish any fact to every
session with `scope='global'`, and `MNEMOSYNE_CROSS_SESSION` turns the
engine's clause off for the whole store.

## 10. Tests, Evals, and Benchmarks

The tree holds 57 Python files under `tests/`, with 706 `test_` functions. The engine-contract CI job installs the
provider and its pinned engine, applies the patches, and runs
`./test-all.sh --require-engine`, `scripts/checks.sh` and
`bench/hermes_prefetch_eval.py --require-pass`
(`.github/workflows/python-ci.yml:80-145`). Without the engine the
engine-backed files print a skip and pass, so a local run without it asserts
less than CI does.

The negative cases are real and populated.
`tests/test_engine_recall_precision.py:195-208` writes a high-importance
matching row from another session and asserts it absent from a recall whose
three expected ids are asserted present, then repeats the assertion under the
score floor and the polyphonic path (`:244`, `:304`).
`tests/test_engine_recall_scope.py:96-115` asserts a cross-domain lexical hit
is present without the floor and gone with it. The prefetch evaluation's
fourteen cases fail on any forbidden label (`bench/hermes_prefetch_eval.py:37-42`).

`tests/test_provider_lifecycle.py:177-470` pins native mirror retirement,
including owner separation and the refusal to delete by text alone.
`tests/test_provider_pending.py:71` pins the single-apply claim. The engine
contract lane asserts that one memory's history holds `remember`, `update` and
`validate_attest` events and a worker thread's event
(`tests/test_provider_engine_contract.py:1529-1555`); it drives only paths that
call `_audit_event`. `tests/test_provider_audit.py` tests the table's reads,
bounds and refusals.

There is no paper. The `bench/` results are the project's own synthetic
fixtures, recorded with commits and fixture hashes. I read them and ran
nothing.

## 11. For Your Own Build

### Steal

- **Carry a downstream patch layer as a ledger the tests enforce.** A marker
  at each changed site, an entry with date, reason and upstream status, and a
  hash gate that fails on anything undeclared.
- **Refuse an engine you have not audited.** Hash the dependency's files at
  install and at every health check, and name the repair in the failure.
- **Retire a mirror by ownership, not by text.** Record which source entry
  produced which row, and remove the row only when its last mapping goes.
- **Write a turn's rows in one transaction**, so a retry starts clean.
- **Put a hard character ceiling on the whole injected block**, identity
  context included.

### Avoid

- **An audit table that is best-effort and opt-in per handler.** The paths
  that skip it here are the automatic ones, which are the ones a person most
  needs to reconstruct.
- **A staged-approval reply that names the commit tool to the model.** If the
  model holds the verb, the queue is a delay.
- **A second process on the same store** whose writes bypass the first one's
  bookkeeping.

### Fit

This suits one person running Hermes who wants the Mnemosyne engine with
operational hardening: installer, health checks, crons, backups, bounded
injection. It assumes a maintainer willing to carry additions of 78.8% over
a snapshot and to re-audit every engine release. Anyone who needs to explain
why the store believes something, or to keep the agent from approving its
own writes, should not adopt it as is. Anyone forking a memory dependency
should read `PATCHES.md` first.

## 12. Open Questions

- Does Hermes itself drain `pending/memory/` through a person-facing command,
  as the record's `subsystem: "memory"` field suggests? Nothing in this tree
  does.
- What default does the engine 3.15.1 give a triple's `valid_from` when the
  provider passes `None`?
- Will the planned formal fork move audit writes into the engine's own
  transaction?

## Appendix: File Index

- **Provider:** `integrations/hermes-provider/hermes_memory_provider/__init__.py`
  (`sync_turn`, `prefetch`, `_prefetch_recent_session_users`, tool handlers,
  `on_memory_write`, `_retire_native_mirror`), `audit.py`, `review_ledger.py`,
  `source_check.py`, `evidence.py`, `cli.py`.
- **Ledger and provenance:** `integrations/hermes-provider/PATCHES.md`,
  `VENDORED_FROM.json`, `NOTICE`.
- **Engine patches:** `integrations/engine-patches/*.patch`, `manifest.json`,
  `README.md`, `scripts/apply_engine_patches.py`.
- **Operations:** `install.sh`, `scripts/maintenance/mnemosyne-maintain.py`,
  `scripts/maintenance/install-crons.sh`.
- **Lite store:** `src/mnemosyne_lite/storage.py`, `schema.py`, `tools.py`,
  `mcp.py`.
- **Tests and evals:** `tests/test_engine_recall_precision.py`,
  `tests/test_engine_recall_scope.py`, `tests/test_provider_db_path.py`,
  `tests/test_provider_lifecycle.py`, `tests/test_provider_pending.py`,
  `bench/hermes_prefetch_eval.py`, `bench/hermes_prefetch_cases.json`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root.

- `git grep -n -E '_audit_event\(' -- integrations/hermes-provider/hermes_memory_provider/__init__.py` — the definition and twelve call sites, in the remember, shared remember and forget, sleep, invalidate, validate, remember-canonical, task-progress, update, forget and import handlers; none in `sync_turn`, `_handle_batch`, `_handle_apply_pending`, `_handle_triple_add`, `_handle_triple_end`, `_handle_forget_canonical`, the scratchpad handlers or `_retire_native_mirror`.
- `git grep -n -E 'pending" / "memory"|pending/memory' -- .` — `__init__.py:134`, `:155`, `:1557`, `:5570` and `tests/test_provider_pending.py:74`; the stager and `_handle_apply_pending` are the only code that touches the directory.
- `git grep -n -E 'veracity' -- integrations/hermes-provider/hermes_memory_provider` — schema text, argument passing and one SELECT list (`:481`); no WHERE clause on it. `git grep -n -E 'trust_tier' -- integrations/hermes-provider/hermes_memory_provider` — the same SELECT and the prefetch tag at `:3880`.
- `git grep -n -i -E 'delete from audit_log|drop table.*audit_log' -- integrations scripts src` — no match; control `git grep -c -i 'audit_log' -- integrations/hermes-provider` matches.
- `git grep -n -i -c 'audit' -- src/mnemosyne_lite` — no match; control `git grep -c 'namespace' -- src/mnemosyne_lite` matches.
- `git grep -n -i -E 'arxiv|bibtex|@article|@misc' -- .` — citations of others' papers in `docs/levelup/C_embeddings.md` and `PATCHES.md:769`; no paper of this project's own.
- `git ls-files 'tests/*.py' | wc -l` — 57; control `git ls-files 'bench/*' | wc -l` — 64.
- `git grep -c -E '^def test_|^    def test_' -- 'tests/*.py'`, summed — 706.

## History

**2026-12-15** — [`31fe48b7081142fd7d4ad29f8146d82c440d34b1`](https://github.com/juanmackie/mnemosyne-hermes/commit/31fe48b7081142fd7d4ad29f8146d82c440d34b1) — first report, at the 3.1.0 release commit dated 14 December 2026. Two marks, `scope_enforced` and `negative_eval`; `audit_log`, `human_review` and `trust_state` withheld ([section 9](#9-reliability-safety-and-trust)). Screened before reading: an `AGENTS.md` addressed to agents, read as data, and four unpinned dependency surfaces. Read with `git grep` and `sed`; nothing installed, built or run. The engine is read through this tree's patches and the existing [Mnemosyne](../mnemosyne/) report, not cloned.
