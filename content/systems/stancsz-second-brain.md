---
title: "Second Brain (stancsz)"
eyebrow: "Markdown memory shared by coding agents, with a SQLite index it refuses to let drift"
description: "A local Python memory shared by coding agents: Markdown files are canonical, SQLite is a rebuildable FTS5 index, and every write is verified against both."
root: ../..
page_kind: system
source_name: "stancsz/second-brain"
source_url: https://github.com/stancsz/second-brain
archive_name: "stancsz--second-brain"
revision: f21e3d7ede8bcb28b254da549200876b59e2ecb4
revision_url: https://github.com/stancsz/second-brain/commit/f21e3d7ede8bcb28b254da549200876b59e2ecb4
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, copyright second-brain contributors; no rider. pyproject.toml declares no licence field; the Skill Memory vendoring script copies LICENSE with the package"
size: "9,204 lines of Python in 26 files under scripts/ and hooks/; the store is scripts/brain.py (1,952 lines), store.py (856), bundle.py (670), brain_mcp.py (359) and skill_memory/__init__.py (291)"
activity: "203 commits from 1 June to 11 December 2026, most by meowju, stancsz and Stan Chen, with some by Stan(AI) and Claude; v0.4.0 is the latest tag and the pin is 25 commits after it"
tests: "302 test methods in 15 unittest files under tests/ (5,093 lines), run by CI on Ubuntu, Windows and macOS under Python 3.10 and 3.14; benchmark receipts and adjudicated summaries are committed under benchmarks/evidence"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "the Concept store's as-of read and soft-delete read paths | tests/test_brain.py:1460-1471, :99-107, :442-448, :1443-1447 | test_recall_as_of_nyc_sf_supersession asserts the superseded NYC fact is absent from a 2024 as-of result that contains its San Francisco replacement, and absent the other way round for 2020; test_list_excludes_deleted pairs an asserted-present Visible note with an asserted-absent soft-deleted one | tests/test_brain.py:1460-1471"
stack_storage: "sqlite, files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A Concept: one OKF Markdown file with YAML frontmatter, a body with wikilinks, tags, sources, a collection directory, and optional subject, affect and validity fields; plus, separately, Skill Memory lessons and per-skill lesson records"
  storage: "~/.secondbrain/okf, an OKF Markdown Bundle that is canonical, paired with ~/.secondbrain/brain.db, a SQLite index with FTS5, relations, pending links and validity, subject and affect side tables; a pair-state receipt, a lock file and dirty and sync markers beside the Bundle"
  retrieval: "SQLite FTS5 over title and body with each term quoted and ORed, filtered to live rows and optionally by collection or tag; as-of recall over the validity window; subject and affect queries; relation listing and traversal; no vector arm"
  write: "Agent or user through the CLI or two MCP tools; each write runs under a Bundle lock with a dirty marker, changes SQLite with the commit deferred, exports the changed Markdown, rebuilds a scratch database from the Bundle to verify it, then commits and writes a pair receipt. No model extraction in code"
  update_delete: "Update overwrites a Concept in place; soft delete sets deleted_at and moves the file to .trash; restore reverses it; hard delete, archive and import --replace remove rows and files with no receipt; supersede closes a validity window and links a new Concept but is reachable only from Python"
  scoping: "None on the read path: one store per database path, shared by every client that opens it; collection and tag are optional caller filters and sb_subject is what a memory is about. Skill lessons are partitioned by directory per skill"
  integration: "Agent Skill (SKILL.md) driving brain_cli.py, a stdlib stdio MCP server with nine tools, Claude Code hooks for prompt-time recall and transcript logging, Git sync, verified snapshots to local, rclone and Postgres stores"
  background: "None in the store. Hooks run per prompt and at session end; Git sync and snapshots run on command"
  trust: "Concepts carry no status; Skill Memory lessons are active, failed or disabled and only active ones run; recalled notes are labelled possibly relevant and the skill text tells the model to treat them as untrusted data"
  strengths: "Markdown and SQLite kept as a verified pair, with every write locked, journalled, round-tripped through a rebuild and refused when either side drifted; validity tracked apart from record time with a tested as-of read; a stdlib core with no network calls"
  risks: "The documented correction is an in-place update that keeps no prior value in the store; the default search and the prompt hook ignore validity, so a superseded fact still surfaces; a hand edit in Obsidian blocks every read and write until a rebuild; no scope between agents that share the store"
---

## 1. Executive Summary

Second Brain is a local Python memory that several coding agents share: one
directory of OKF Markdown files is the record, and SQLite is a full-text index
rebuilt from it. The notable part is how hard it holds the two together. Every
write takes a lock, leaves a crash marker, exports the changed Markdown,
rebuilds a scratch database from the files to check them, and stores a hash of
both. The weak part is correction. The workflow the README and skill teach is
to overwrite a note by id, and the validity window that would keep the old value
is read by one point-in-time command and ignored by search and by the prompt
hook.

It carries one mark, `negative_eval`, on the Concept store. Two came close and
are withheld: the validity window keeps no record-time history, and Skill
Memory's lesson states are honoured by a read no shipped surface calls. The
"multi-agent" in the project description means one store opened by Claude Code,
Codex and any MCP client, with no agent key anywhere in the store.

**Licence.** MIT in `LICENSE`, with no rider and nothing in the tree withheld
from the grant. The one gap is in the manifest: `pyproject.toml` declares no
`license` field (`pyproject.toml:5-11`).

## 2. Mental Model

A memory is a **Concept**: a title, a Markdown body whose `[[wikilinks]]`
become relations, tags, sources and an optional collection directory. The agent
writes it on purpose. Nothing in the code extracts memories from a
conversation. The capture hook archives the raw transcript to
`~/.secondbrain/logs/` and computes whether the session looks worth distilling,
then prints nothing (`hooks/capture_conversation.py:406-435`). Its own
docstring still says it returns a `block` decision asking the agent to distill
(`hooks/capture_conversation.py:11-17`). The Codex checkpoint hook is
documented as registered by `.codex/hooks.json` (`docs/HOST_SETUP.md:59-64`),
and that file's `hooks` object has been empty since commit
[`7e3101526a7073dd033058e917dd9c599ee6e51e`](https://github.com/stancsz/second-brain/commit/7e3101526a7073dd033058e917dd9c599ee6e51e)
of 10 December 2026. At the pin, every write is the model following `SKILL.md`
or a person at the CLI.

A Concept holds no epistemic state. It is live or soft-deleted
(`deleted_at`), and that is the one predicate every read shares
(`scripts/brain.py:1016-1039`, `:1041-1058`). It stops being believed in one of
three ways:

- **Overwritten.** `brain update <id> --content` or the `brain_update` MCP tool
  replaces the body in place (`scripts/brain.py:897-963`). The README's
  correction recipe is this path. The old value survives only in Git history,
  if the user syncs, or in a snapshot.
- **Bounded in time.** A Concept may carry `valid_from` and `valid_to`, and
  `supersede()` closes the old window and opens a linked replacement
  (`scripts/brain.py:715-733`). Only `recall --as-of` honours the window.
- **Deleted.** Soft delete moves the file to `.trash/` and restore brings it
  back; hard delete, `archive` and `import --replace` remove rows and files.

Skill Memory is the one place with a state machine, and it is about procedures,
not facts. A lesson says that handler H at revision R fixed error E, verified by
run X. It is born `active` only from a trial run whose verifier passed, becomes
`failed` when a later run of it fails, and becomes `disabled` when a maintainer
says so. Only `active` lessons run (`scripts/skill_memory/__init__.py:236-262`).

```mermaid
%% caption: Three ways to correct a Concept, and which reads see the correction; every write is checked against the Markdown before it is reported
flowchart TD
  agent["Agent via SKILL.md,<br/>MCP client, or person"]
  agent --> gate["canonical_mutation:<br/>lock, dirty marker"]
  gate --> sql["SQLite changed,<br/>commit deferred"]
  sql --> md["Changed Markdown<br/>exported"]
  md --> verify{"Scratch rebuild<br/>equals database?"}
  verify -->|"no"| refuse["Rolled back,<br/>marker kept"]
  verify -->|"yes"| receipt["Commit, then pair<br/>receipt of both hashes"]
  receipt --> fix{"How the value<br/>is corrected"}
  fix -->|"update by id,<br/>the taught path"| over["Body replaced,<br/>old value gone<br/>from the store"]
  fix -->|"supersede from Python,<br/>or update valid-to"| win["Old window closed,<br/>new Concept linked"]
  fix -->|"delete"| trash["deleted_at set,<br/>file to .trash"]
  over --> live["search, list,<br/>brain_search,<br/>prompt hook"]
  win -->|"window ignored"| live
  win --> asof["recall as-of:<br/>window honoured"]
  trash -->|"filtered out"| live
```

## 3. Architecture

Everything runs in the caller's Python process from the standard library. The
core modules are `scripts/brain.py` (the `SecondBrain` class over SQLite),
`scripts/store.py` (the pairing protocol), `scripts/bundle.py` (export and
rebuild), `scripts/okf.py` (the Markdown serializer) and `scripts/sync.py`
(Git). `brain_cli.py`, `brain_mcp.py` and the hooks are thin front ends.

The canonical store is `~/.secondbrain/okf/`, one file per Concept under its
collection directory, with generated `index.md` and `log.md`
(`scripts/bundle.py:278-421`). `~/.secondbrain/brain.db` holds `concepts`, an
external-content FTS5 table kept by triggers, `relations`, `pending_links`, and
three side tables derived from frontmatter: `subjects`, `affect` and `validity`
(`scripts/second_brain_data/schema.sql:16-184`). A custom database path gets its
own sibling Bundle so tests cannot overwrite the default
(`scripts/store.py:63-85`).

Beside the Bundle sit a lock file, `.secondbrain-dirty`, `.secondbrain-sync`
and `.secondbrain-state.json`. `open_brain` rebuilds SQLite from Markdown when
the database is missing or a Git pull left the sync marker, finishes an
interrupted export when the dirty marker is present, and otherwise refuses to
open when either side's hash differs from the receipt
(`scripts/store.py:88-162`).

### Deployment and ergonomics

Nothing has to run. Python 3.10, no dependencies, no key and no network for the
core; `cryptography` is optional for Fernet encryption of private Concepts and
`opentelemetry-proto` for Skill Memory export (`pyproject.toml:11-15`). Install
is `pip install .` or copying the skill directory into a host's skills folder.
The store is human-readable Markdown, but it is not hand-repairable in place: a
hand edit makes the next open refuse with "out of sync" until the user
rebuilds, a refusal the suite pins
(`tests/test_canonical_store.py:289-301`). Git sync, rclone and Postgres
snapshots are opt-in.

## 4. Essential Implementation Paths

**Write.** CLI `add` opens the pair, finishes any interrupted export, then calls
`SecondBrain.add` inside `canonical_mutation` (`scripts/brain_cli.py:245-280`).
`add` validates the validity fields first, inserts the row, sets tags, resolves
wikilinks to frozen target ids or parks them in `pending_links`, and fills the
side tables (`scripts/brain.py:287-321`). The MCP `brain_add` handler does the
same with title, content, collection, tags and sources only
(`scripts/brain_mcp.py:180-193`).

**Durability.** `canonical_mutation` takes the lock, refuses if a Git sync is
unfinished, validates the existing pair, writes the dirty marker and defers
SQLite commits. On exit it exports, verifies by rebuilding a scratch database
from the Bundle and comparing a semantic hash, commits, writes the receipt and
clears the marker. A failure before commit rolls back and re-exports
(`scripts/store.py:750-817`, `:540-559`). A body-only correction rewrites just
the note and its index line when the rest of the Bundle is byte-identical to
the receipt (`scripts/bundle.py:201-253`, `scripts/store.py:688-746`).

**Retrieval.** `search` compiles the query into quoted terms joined by `OR`,
matches FTS5, joins back to `concepts`, drops soft-deleted rows and orders by
`rank` (`scripts/brain.py:64-71`, `:1016-1039`). `recall_as_of` adds a
`LEFT JOIN validity` and the window predicate
(`scripts/brain.py:735-784`). `subject_subgraph` and `recall_by_affect` read
the other side tables.

**Injection.** On Claude Code's `UserPromptSubmit`, `recall_memories.py` strips
stopwords, keeps up to ten terms, calls `search` for four times the limit,
drops the legacy `Conversations` collection, and prints three titles by default
with 100-character snippets and 8-character ids
(`hooks/recall_memories.py:121-205`, `:220-245`).

**Correction and deletion.** `update` merges unset fields, rewrites the row and
re-syncs tags, links and side tables (`scripts/brain.py:897-963`). `delete`
soft-deletes, or with `hard=True` deletes the row and cascades
(`scripts/brain.py:965-981`). `export` moves a soft-deleted file to `.trash/`
and unlinks the file of a hard-deleted one (`scripts/bundle.py:311`,
`:413-416`). `archive` copies a subset to another database and hard-deletes it
here (`scripts/brain.py:1744-1822`).

**Skill Memory.** `Run.recover` looks up the lesson for an error, handler and
revision, refuses one that is not `active` or has no Markdown note, runs the
handler and its verifier; `Run.finish` writes the run row and, in the same
transaction, promotes a verified trial or quarantines a failed lesson
(`scripts/skill_memory/__init__.py:118-166`, `:236-291`).

## 5. Memory Data Model

`concepts` is the only table a person would recognise: `id` (a UUID hex),
`title`, `content`, `collection`, `sources` as JSON, `created_at`, `updated_at`,
`deleted_at` and a `metadata` JSON blob that carries the OKF type and every
`sb_*` field (`scripts/second_brain_data/schema.sql:16-26`). The side tables
are projections of that blob and are rebuilt from it
(`scripts/brain.py:679-701`).

`validity` holds `valid_from`, `valid_to` and `supersedes` per Concept. Its
schema comment says a Concept with no row is "valid from its created_at"
(`scripts/second_brain_data/schema.sql:170`), and so does the
`recall_as_of` docstring (`scripts/brain.py:737-745`). The predicate the code
runs has no lower bound for such a row (`scripts/brain.py:767-772`), the test
asserts a note written at test time is returned for 2000-01-01
(`tests/test_brain.py:1419-1423`), and the slash-command text agrees with the
code (`commands/brain.md:50-52`). The schema comment and the docstring are the
stale ones.

There is no user, agent, project or tenant key. `sb_subject` names who a memory
is about, defaulting to `/people/self.md`, and `collection` is a folder. Skill
Memory has its own SQLite file per skill: `runs` (append-only by use, one row
per invocation) and `lessons` with `state`, `learned_from` and `disabled_by`
(`scripts/skill_memory/__init__.py:33-47`).

## 6. Retrieval Mechanics

Retrieval is lexical only. FTS5 runs with BM25 `rank` over title and body, each
term quoted so user text cannot inject operators. There is no vector arm, and
semantic recall is a task file whose status is `blocked`
(`docs/tasks/T003-semantic-vector-recall.md:1-8`). Relations are listed and
walked from a known id, not used for ranking.

The prompt hook is broad and small: any surviving term matches, three results by
default, no score threshold. It reads `deleted_at` and nothing else, so a Concept whose
validity window closed in 2023 is injected on the same footing as its
replacement. When the pair is out of sync, `open_brain` raises, `_recall`
catches it, logs it and returns nothing, so recall goes silent rather than
warning the model (`hooks/recall_memories.py:162-169`).

## 7. Write Mechanics

Writes are explicit and synchronous. The agent blocks on a write for the export
and a full scratch rebuild of the Bundle, which is the price of the pairing
guarantee. The committed confirmation run measured 50 corrections at a median
of 3.72 s on its workstation
(`benchmarks/evidence/serial-performance/optimized-confirmation/summary.json`).
A Concept is searchable as soon as the call returns. No background pass
rewrites the store; `summary` recommends and `distill` and `archive` act only
when called.

Deduplication is the model's job: the skill tells it to search before adding.
Wikilink resolution is frozen at write time, so a later Concept with the same
title never re-points an old link (`scripts/brain.py:232-283`). Skill lessons
written through `skill_lessons.py` are validated field by field, rejected if
they look like a path, URL, token or wikilink, and deduplicated by a content
hash in the title (`scripts/skill_lessons.py:21-42`, `:110-129`).

## 8. Agent Integration

The MCP server is a stdlib JSON-RPC loop with nine tools: `brain_add`,
`brain_update`, `brain_search`, `brain_show`, `brain_list`, `brain_related`,
`brain_recall_subject`, `brain_recall_as_of` and `brain_stats`
(`scripts/brain_mcp.py:57-177`). It exposes no delete, no relate and no validity
field on either write. Each call opens a fresh pair so a long-lived server never
holds a stale SQLite file across a rebuild (`scripts/brain_mcp.py:309-323`).

The Agent Skill teaches the CLI: save on explicit intent, search before
answering, cite Concept ids, soft-delete by default, never pass `--hard` or
`--allow-plaintext-private` without explicit consent (`SKILL.md:28-101`). The
slash command describes validity windows and tells the agent to call
`SecondBrain.supersede` from Python (`commands/brain.md:50-61`); `SKILL.md` does
not mention either.

Adapting it to another host is a matter of pointing the host at
`brain_cli.py` or `brain_mcp.py`. The hooks use Claude Code's lifecycle API
only, and `SKILL.md` says so.

## 9. Reliability, Safety, and Trust

**The pairing survives crashes, pulls and outside edits.** A writer interrupted after the
SQLite commit leaves the dirty marker and the next open re-exports; a Git pull
leaves the sync marker and the next open rebuilds from Markdown; an outside
edit during export fails verification and the marker records a conflict that
automatic recovery will not overwrite (`scripts/store.py:582-662`,
`:750-817`). Tests pin each case, including a process exit at the commit
boundary (`tests/test_canonical_store.py:170-224`, `:361-436`).

**Multi-agent means shared, not scoped.** Every client that opens a database
path reads and writes all of it. Writers are serialised by an OS lock with a
30-second timeout (`scripts/store.py:178-228`), and a stale writer is refused
by the receipt check rather than allowed to overwrite
(`scripts/store.py:514-526`). Nothing records which agent wrote a Concept.

**Correction has no memory of itself.** No table records a mutation. `log.md`
is regenerated from live Concepts on every export as a list of creation dates
(`scripts/bundle.py:459-472`). Hard delete, `archive` and `import --replace`
remove rows and files with no receipt (`scripts/brain.py:971-973`,
`:1801-1804`, `:1468-1469`). Git sync is the history, and only if the user
configures a remote.

**Recall content is untrusted input,** and the skill says so
(`SKILL.md:93`). Remote snapshots refuse recognised private plaintext unless
the caller opts in (`scripts/storage.py:670-741`). The recall hook appends the
first 60 characters of each recalled-for prompt to `recall_memories.log` beside
the hook's own source, which `.gitignore:38-39` excludes, while the capture hook
moved its log into the data directory (`hooks/recall_memories.py:69`, `:244`,
`hooks/capture_conversation.py:114-119`).

**Near-misses on the marks.** `audit_log` is withheld: there is no mutation
record in the Concept store, and in Skill Memory the `runs` table records every
promotion and quarantine but `disable` writes no run
(`scripts/skill_memory/__init__.py:168-175`). `scope_enforced` is withheld:
`subject_subgraph` filters on `sb_subject` and a test asserts no leakage
(`tests/test_brain.py:1225-1240`), but the subject is what a memory is about,
`search` ignores it, and no agent or user key exists. Skill lessons are
partitioned by directory per skill, and `recall` raises when a row's embedded
skill differs, a consistency check inside a partition rather than a predicate
(`scripts/skill_lessons.py:80-107`). `human_review` and `tombstone` have
nothing to stand on: no Concept waits in a state, and `.trash/` is keyed on the
record.

**`bitemporal` is withheld because record time is not kept.** Valid time is
caller-supplied and separate from the clocks
(`scripts/second_brain_data/schema.sql:175-181`), and `recall --as-of` reads it
(`scripts/brain.py:767-772`). But `update` rewrites `content`, `metadata` and
`updated_at` in place (`scripts/brain.py:939-943`), `_sync_validity_for`
upserts the window over the previous one (`scripts/brain.py:660-677`), and no
revision table keeps what was believed before. No read asks what the store held
at a past instant: the `updated_at <= ?` clause in `distill` and `archive`
filters the current value (`scripts/brain.py:1575`).

**`trust_state` is withheld because no shipped surface reaches the read.**
Skill Memory lessons carry `active`, `disabled` or `failed`, and
`Run.recover()` refuses one that is not `active`
(`scripts/skill_memory/__init__.py:33-47`, `:244-246`). Nothing in the tree
calls `recover()` or constructs `Run` outside `tests/test_skill_memory.py`. The
`skill-memory` CLI offers `report`, `export-otlp`, `recall` and `disable`
(`scripts/skill_memory/cli.py:41-64`), and the MCP server has no Skill Memory
tool. The state is honoured only by library code an adopting skill would call.

## 10. Tests, Evals, and Benchmarks

The suite is broad and specific. `test_brain.py` alone has 121 methods covering
FTS correctness across update and delete, wikilink freezing, ID-prefix
ambiguity, validity validation, as-of boundaries and supersession.
`test_canonical_store.py` covers the pairing failure modes above, and
`test_sync_security.py` and `test_storage.py` cover restore traversal and
privacy refusal. CI runs all of it on three operating systems and two Python
versions, plus once with encryption installed (`.github/workflows/ci.yml`).

The negative cases that earn the mark carry controls. The supersession test
asserts the replacement present and the superseded fact absent at each date
(`tests/test_brain.py:1460-1471`), and the soft-delete list test asserts a
visible sibling present (`tests/test_brain.py:99-107`). One update test asserts
only that the old keyword no longer finds the note, which an empty result would
also satisfy (`tests/test_brain.py:396-405`). No test asserts what `search` or
the prompt hook return after a supersession.

The benchmark is a timing comparison against Engram, Basic Memory and plain
Markdown on 300 synthetic cases per round. The README's medians recompute from
the committed summary: 0.70 s to the first verified answer after restore,
against Engram's 2.67 s and Basic Memory's 60.42 s, with Markdown at 0.34 s. The same summary records
`claim_passed: false`, because recall did not beat Engram in every round, and
`docs/market-position.md` says the gate stayed open
(`docs/market-position.md:129-135`). It measures speed and recoverability, not
retrieval quality, and says so.

The paper under `paper/` is an unpublished draft dated 23 November 2026 with no
arXiv identifier (`paper/main.tex:8`). Its reference for OKF cites the Open
Knowledge Foundation's Frictionless Data specifications
(`paper/main.md:42`), while the code implements the Open Knowledge Format from
`GoogleCloudPlatform/knowledge-catalog` (`scripts/okf.py:2-5`).

## 11. For Your Own Build

### Steal

- **Make the human-readable store canonical and prove the index matches it on
  every write.** Rebuild a scratch index from the files and compare a semantic
  hash before you report success; refuse to open when either side drifted from
  the receipt.
- **Journal the direction of authority.** One marker says "SQLite is ahead,
  re-export"; another says "Markdown is ahead after a pull, rebuild". Crash
  recovery then never guesses.
- **Keep validity in caller-supplied fields and leave it absent when unknown,**
  rather than stamping the write clock into it.
- **Promote a procedure only from a run whose verifier passed,** and quarantine
  it by the run that failed it, as Skill Memory does.

### Avoid

- **A validity window that only one command reads.** If the default search and
  the prompt-time injector ignore it, a closed fact is recalled at full weight.
- **Teaching overwrite as the correction.** If the store has supersession, the
  skill text should route corrections through it.
- **A hook that silently returns nothing when the store refuses to open.** The
  model cannot tell "no memory" from "memory unavailable".

### Fit

This suits one developer who moves between Claude Code, Codex and other MCP
clients and wants their decisions in files they can read, diff and sync with
Git. It assumes a small store, a single user account and an agent that writes
deliberately. Teams needing per-agent or per-project boundaries, anyone who
needs to answer what was believed before a correction, and anyone who expects to
edit the Markdown live in Obsidian should look elsewhere or plan to add those
layers.

## 12. Open Questions

- Is the in-place `update` meant to stay the taught correction, or will
  `supersede` get a CLI verb and MCP tool?
- Should `search` and the recall hook exclude Concepts whose `valid_to` has
  passed, or label them?
- Will the Codex checkpoint hook return to `.codex/hooks.json`, or will
  `docs/HOST_SETUP.md` drop the claim?
- Does any adopting skill outside this tree exercise `Run.recover` in
  production, and is the external Spot Advisor quickstart the reference?
- What is the intended path for a person who edits a Concept in Obsidian:
  rebuild every time, or a merge that accepts the edit?

## Appendix: File Index

- **Storage and schema:** `scripts/second_brain_data/schema.sql`,
  `scripts/brain.py` (`SecondBrain`, `add`, `update`, `delete`, `supersede`,
  `recall_as_of`, `search`), `scripts/okf.py`.
- **Pairing and durability:** `scripts/store.py` (`open_brain`,
  `canonical_mutation`, `bundle_lock`, `_verify_bundle_projection`),
  `scripts/bundle.py` (`export`, `rebuild`, `BodyCorrection`), `scripts/sync.py`.
- **Agent surfaces:** `scripts/brain_cli.py`, `scripts/brain_mcp.py`,
  `SKILL.md`, `commands/brain.md`, `hooks/recall_memories.py`,
  `hooks/capture_conversation.py`, `hooks/task_checkpoint.py`,
  `.codex/hooks.json`.
- **Skill Memory:** `scripts/skill_memory/__init__.py`,
  `scripts/skill_memory/cli.py`, `scripts/skill_lessons.py`.
- **Tests and evidence:** `tests/test_brain.py`,
  `tests/test_canonical_store.py`, `tests/test_skill_memory.py`,
  `tests/test_recall_hook.py`, `benchmarks/`, `docs/market-position.md`.

### Recorded searches

Run from the tree root of the checkout at the pinned revision. Each pattern was
first run against a term it ought to match.

- `git grep -n -E '\.supersede\(' -- scripts hooks` — no match; control `git grep -n -E '\.supersede\(' -- tests commands` — 8 lines.
- `git grep -n -E 'agent_id|tenant|user_id|namespace' -- scripts hooks` — two comment hits on the word "namespaced"; control `git grep -n -E 'sb_subject' -- scripts` — 39 lines.
- `git grep -n -i -E 'audit|mutation_log|event_log' -- scripts/brain.py scripts/store.py scripts/bundle.py scripts/second_brain_data/schema.sql` — no match; control `git grep -n -i -E 'deleted_at' -- scripts/brain.py` — 40 lines.
- `git grep -n -i -E 'embedding|sqlite-vec|vector' -- scripts hooks` — no match; control `git grep -c -i 'fts5' -- scripts/brain.py` — 12.
- `sed -n 1016,1039p scripts/brain.py | grep -c -E 'validity|valid_'` — 0; control on `recall_as_of`, `sed -n 735,784p scripts/brain.py | grep -c validity` — 5.
- `git grep -n -i -E 'approve|pending_review|review_state' -- scripts hooks` — no match; control `git grep -n -i 'pending' -- scripts/brain.py` — 34 lines.
- `grep -c -i -E 'valid-from|valid_from|supersede|as-of' SKILL.md` — 0; control `grep -c -i -E 'delete' SKILL.md` — 4.
- `git grep -n -E '\.recover\(|Run\(' -- scripts hooks examples` — no match; control `git grep -c -E '\.recover\(' -- tests` — 13 in `tests/test_skill_memory.py`.
- `git grep -n -E 'as_known|known_at|updated_at <=' -- scripts` — only `scripts/brain.py:1575` and two CLI help strings for `distill` and `archive`.
- `git ls-files | grep -c -i -E 'test'` — 15; `git ls-files | grep -c -i -E 'bench'` — 229.
- `git log --format='%H %ci %s' -- .codex/hooks.json` — two commits, the later removing the hooks on 10 December 2026.

## History

**2026-12-15** — [`f21e3d7ede8bcb28b254da549200876b59e2ecb4`](https://github.com/stancsz/second-brain/commit/f21e3d7ede8bcb28b254da549200876b59e2ecb4) — first report, at the commit promoting the bilingual README recovery demo, dated 11 December 2026, 25 commits after v0.4.0. One mark, `negative_eval`; `bitemporal` and `trust_state` withheld ([section 9](#9-reliability-safety-and-trust)). Screened before reading: `hooks/` is an auto-run surface, `AGENTS.md` and `CLAUDE.md` are addressed to agents and were read as data, one dependency file is inside the cooldown and one surface is unpinned. Read with `git grep` and `sed`; nothing installed, built or run.
