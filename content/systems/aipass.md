---
title: "AIPass Playground"
eyebrow: "A budget on how often memory may speak"
description: "A Python agent workspace whose branches keep capped JSON memory and per-branch ChromaDB stores; a pure rate function decides when manager seats hear stored decisions."
root: ../..
page_kind: system
source_name: "AIOSAI/aipass-playground"
source_url: https://github.com/AIOSAI/aipass-playground
archive_name: "AIOSAI--aipass-playground"
revision: 6184a31618fd26d08e58c212f90aea8cf4ba87a5
revision_url: https://github.com/AIOSAI/aipass-playground/commit/6184a31618fd26d08e58c212f90aea8cf4ba87a5
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with pyproject.toml; no rider, and CONTRIBUTING.md sets process rules only"
size: "600,490 lines of Python across the repository (377,209 at the first reading's pin, 0d27e5e, by the same count); the memory package is 44,254 of them, 16,224 outside its tests; 18 top-level packages under src/aipass"
activity: "3,888 commits from 27 February to 3 December 2026, 1,876 of them after 15 September 2026, almost all under the AIOSAI and AIPass author names; release 0.1.1 of aipass-playground"
tests: "665 test_*.py files across the repository (446 at 0d27e5e by the same count), 46 of them in the memory package with 1,740 test functions; CI runs lint only since 8 November 2026, with the pytest workflow renamed ci.yml(full_disabled)"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "memory vector stores, search read path | src/aipass/memory/apps/handlers/search/query_executor.py:124-170, src/aipass/memory/apps/handlers/storage/chroma_subprocess.py:412-453, src/aipass/memory/apps/modules/search.py:55-119, src/aipass/memory/apps/handlers/intake/plans_processor.py:369-378 | plans_processor stamps each plan chunk with branch: <owner>; when the caller's own store is the shared global store (the @memory seat), caller_local_store sets owner, _search_vectors keeps that branch's collections and queries flow_plans with where branch = owner, and the plan-ID pin drops rows whose metadata branch differs; search global takes an optional --branch that selects collections by owner. Limits: every other seat's default search reads its own <branch>/.chroma, a physical partition chosen by the verified caller's name, with no predicate; the JSON hot tier is a file per branch read by path; --branch on search global is opt-in | src/aipass/memory/tests/test_search_extras.py:331-352, src/aipass/memory/tests/test_chroma_source_match.py:341-346, :499-505"
  negative_eval: "memory vector stores, search read path | src/aipass/memory/tests/test_search_extras.py:331-352, src/aipass/memory/tests/test_chroma_source_match.py:341-358 | the owner case hands the plan-ID pin a memory row and a wren row and asserts the search returns only the memory row; the branch case runs --branch aipass over a fake store that also holds aipass_site_local and asserts results come from aipass_local and aipass_observations alone, and that a prefix naming no branch reaches no collection. Limits: both run against a faked Chroma client or subprocess, so the where clause is asserted as an argument rather than executed by Chroma; no case covers a local store or the JSON tier | none"
stack_storage: "chroma, files"
stack_retrieval: "vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A typed JSON entry in a branch's .trinity/local.json or observations.json (key learning, session, todo, observation) with a per-field character cap; rolled entries become vectors in ChromaDB; separately, a rated Compass decision in devpulse's SQLite store"
  storage: "JSON files per branch as the hot tier; on rollover, a ChromaDB store in each branch's own .chroma and a global store at memory/.chroma, written through a subprocess; Compass in one SQLite FTS5 file"
  retrieval: "Semantic search of the caller's own branch store by default; the global store for the @memory seat and the verified admin only; a plan-ID pin by metadata. Compass decisions reach manager seats through should_surface, a pure rate function"
  write: "Agents edit their own .trinity files under a hook that refuses over-cap entries and over-budget files; a session-start child rolls entries past the keep-count into both stores and trims the file after the global write"
  update_delete: "Entries are edited or rolled out of the JSON file; vectors are upserted by content hash and no product path deletes one; Compass supersedes by archiving the corrected decision"
  scoping: "Branch: a directory and a store per branch, chosen by the verified caller's name; a branch metadata predicate where the global store doubles as @memory's own; admin-only global reads with an optional branch filter"
  integration: "A drone @memory CLI, Claude Code, Codex and OpenCode hooks that gate .trinity writes and inject Compass decisions, a session-start background child, a watcher and a cross-branch template push"
  background: "One detached rollover and pool run per session behind a single-flight lock, an optional file watcher, and plan vectorisation"
  trust: "Entry caps and file budgets gate shape and size; nothing on an entry is epistemic; Compass carries a rating and an active or archived status"
  strengths: "Typed per-field caps enforced at the edit hook and audited read-only by lint; a surfacing rate function that returns its reason; a write fence; the default search reads only the caller's own store"
  risks: "A rollover trims the file even when its local write fails, so the branch's own search misses those entries until backfill-local runs; surfacing budgets reset per context window and session, so one decision resurfaced 46 times in 28 days"
---

## 1. Executive Summary

AIPass Playground is a local multi-agent workspace whose agents, called
branches, keep their own memory as capped JSON files and roll the overflow into
a per-branch ChromaDB store and a global one. The notable mechanism is that
recall is rationed: a pure function refuses a relevant stored decision because
too many have surfaced, too few messages have passed or a cooldown is running,
and returns the reason. The weak part is the vector tier's consistency: a
rollover trims the file once the global store holds the entries, even if the
branch's own store, the one its default search reads, did not take them.

**The repository was renamed.** It moved from `AIOSAI/AIPass` to
`AIOSAI/aipass-playground`, and the package became `aipass-playground` at
0.1.0 after being published as `aipass` up to 2.8.42
([`a3bc72190fe5026853626011c68440b7f8242946`](https://github.com/AIOSAI/aipass-playground/commit/a3bc72190fe5026853626011c68440b7f8242946),
1 December 2026). Every repository address followed the next day
([`509579223b99867d2e90785ca526d878209a027f`](https://github.com/AIOSAI/aipass-playground/commit/509579223b99867d2e90785ca526d878209a027f)).

The rename stops at the distribution name. The import is `aipass`, the two
commands are `drone` and `aipass`, and the home folder and `AIPASS_` variables
keep their names (`pyproject.toml:6`, `:102-104`). `CHANGELOG.md` opens on
"changes to AIPass" and `LICENSE` names "AIPass contributors". The README at
the 15 September 2026 pin carried no "Playground".

**Licence.** MIT in `LICENSE`, agreeing with `license = "MIT"` in
`pyproject.toml`. No rider and no contributor agreement; `CONTRIBUTING.md`
asks for an issue first and pull requests against `dev`. Nothing the grant
invites people to read is withheld: the memory code, its tests and the
governance sample are committed in plain text.

The surfacing rule is small enough to quote. `DEFAULT_CONFIG` is five values,
and `should_surface(item_id, relevance_score, state, config)` returns
`(bool, reason, new_state)` and "never mutates *state*"
(`src/aipass/memory/apps/handlers/governance/engine.py:19-25`, `:38-47`):

```python
{
    "enabled": True,
    "threshold": 0.3,
    "max_surfaces_per_session": 5,
    "min_messages_between": 10,
    "cooldown_seconds": 300,
}
```

A candidate can clear the threshold and be refused for the budget, the
spacing, the cooldown or for having surfaced already. Relevance is necessary
and not sufficient. [Token Savior](../token-savior/) learns a bandit over the
list one tool returns and injects a fixed top three; this engine gets most of
the way with four counters and no model.

The second mechanism is a typed size contract. Each entry type has fields with
character caps, each file a character budget, and a hook refuses an agent's
edit that authors an over-cap entry. `drone @memory lint` audits the same
rules read-only.

## 2. Mental Model

A memory is an entry an agent wrote into its own branch's `.trinity` files:
`key_learnings`, `sessions` and `todos` in `local.json`, `observations` in
`observations.json`. The startup grounding tells the agent to read those files
first (`src/aipass/hooks/apps/modules/grounding_content.py:28`), so the hot
tier is believed by being in the file. Nothing on an entry says whether it is
true. The `status` field on a session is free text capped at 40 characters
(`src/aipass/memory/apps/handlers/json/config_loader.py:92-105`).

An entry leaves the agent's view by rolling over. When a section passes its
keep-count (15 sessions plus three auto-compact snapshots, 15 key learnings,
15 observations), the oldest entries are embedded and written to two ChromaDB
stores, then trimmed from the file (`config_loader.py:154-159`). After that
they are reachable only by search. Todos roll to a backlog file instead.

A third kind of memory sits outside the memory package and is the one the
surfacing engine governs. Compass is devpulse's store of rated decisions
(`good`, `bad`, `impressive`, `interesting`) with an `active` or `archived`
status; a correction supersedes the old decision by archiving it in the same
transaction (`src/aipass/devpulse/apps/handlers/compass/store.py:26-28`,
`:150-198`). Recall reads active rows only (`:485`).

The symbolic fragment tier, with its LLM deduplicator that could return
`Delete`, is parked. `modules/symbolic.py` is a stub that raises
`SymbolicTierParked` for any attribute and exits 1 for the old subcommands,
naming the date 2026-08-14 and pointing at Compass
(`src/aipass/memory/apps/modules/symbolic.py:9-15`, `:25`, `:52-56`).

```mermaid
%% caption: an agent's edit passes the entry-cap gate into its branch's JSON files; rollover moves the oldest entries into the branch's store and the global store and trims the file after the global write; search reads the caller's own store; a separate pure function rations how often stored decisions reach a manager seat
flowchart TD
    W["agent Edit or Write<br/>to its .trinity JSON"] --> G{"edit_gate:<br/>entry caps, file budget"}
    G -->|"over cap"| R1["refused, entry named"]
    G -->|"within caps"| H["branch hot tier<br/>local.json, observations.json"]
    H --> T{"session-start child:<br/>past the keep-count?"}
    T -->|yes| E["oldest entries embedded<br/>all-MiniLM-L6-v2"]
    E --> L["branch .chroma<br/>failure only logged"]
    E --> GL["global memory/.chroma"]
    GL --> TR["file trimmed after<br/>the global write"]
    TR ~~~ Q
    Q["drone @memory search"] --> C{"verified caller,<br/>else cwd branch"}
    C --> OWN["caller's own store;<br/>@memory: its own rows"]
    OWN ~~~ QG
    QG["search global"] --> CG{"@memory seat or<br/>verified admin?"}
    CG -->|no| R2["refused, exit 2"]
    CG -->|yes| ALL["every branch's rows,<br/>--branch optional"]
    ALL ~~~ D
    D["active Compass decision<br/>FTS5, rare-token score"] --> S{"should_surface:<br/>threshold, budget,<br/>gap, cooldown, seen"}
    S -->|refused| R3["reason returned;<br/>three kinds logged"]
    S -->|allowed| I["injected into a<br/>manager seat's prompt"]
```

## 3. Architecture

The repository is 18 packages under `src/aipass/`, one per agent, and `memory`
is one of them. Memory's code is handlers under `apps/handlers/` (governance,
intake, json, monitor, rollover, schema, search, storage, templates, tracking,
vector) behind modules under `apps/modules/`, with the package door
`src/aipass/memory/__init__.py` as the import surface for other branches.

All ML runs out of process. `handlers/storage/lane.py` resolves a memory
virtualenv interpreter and `run_json()` sends a JSON request on stdin to
`chroma_subprocess.py` or `embed_subprocess.py`. The main process imports
neither chromadb nor fastembed, so an index crash does not take the agent with
it.

Every write is fenced. `fence_write` refuses a path outside the AIPass root and
every declared external branch, logging the refusal and recording it in the
operation log (`src/aipass/memory/apps/handlers/write_fence.py:45-72`).

### Deployment and ergonomics

Linux only, per the README. The memory extra pulls `numpy`, `chromadb` and
`fastembed` (`pyproject.toml:52-56`), and the embedding model downloads once
from Hugging Face or a mirror; offline with an empty cache, search refuses. No
API key is needed to store or search memory, and the memory package calls no
model. The hot tier is plain JSON a person can read and repair; the vector
stores are ChromaDB directories. Install is `pipx install aipass-playground`
then `aipass install`, which also writes hooks and deny rules into the user's
Claude Code settings.

## 4. Essential Implementation Paths

**Write.** An agent edits `.trinity/local.json` with its own Edit or Write
tool. The hook `edit_gate` diffs the changed entries against memory's
`entry_limits`, refuses authored over-cap entries when `enforce` is true (the
shipped default, `config_loader.py:73`), refuses a whole file over its budget,
and refuses shell writes to the same files
(`src/aipass/hooks/apps/handlers/security/edit_gate.py:271-305`, `:557-597`).
Memory's own writer, `write_memory_file`, fences the path, applies the same
check, and writes through a temp file and `os.replace`
(`src/aipass/memory/apps/handlers/json/memory_files.py:53-126`, `:214-263`).

**Rollover.** A session-start hook calls `spawn_background()`, which starts one
detached child per session behind a lock in the temp directory
(`src/aipass/memory/apps/handlers/intake/auto_process.py:122`). The child runs
`execute_rollover()`: extract the oldest entries, embed, store in the branch's
`.chroma`, store in the global store, then `commit_trimmed`
(`src/aipass/memory/apps/handlers/rollover/orchestrator.py:135-285`). A
damaged file is reported in a `damaged` list and does not trigger
(`src/aipass/memory/apps/handlers/monitor/detector.py:368-457`).

**Plans and pool.** `process_plans` chunks archived plans, tags each chunk
with its project and owning branch, and stores it in the global `flow_plans`
and in the owner's local `flow_plans`
(`src/aipass/memory/apps/handlers/intake/plans_processor.py:282-432`). Files
dropped in `memory_pool/` become `memory_pool_docs`.

**Search.** `drone @memory search <query>` and `search global <query>`, in
`src/aipass/memory/apps/modules/search.py:38-122`, over
`handlers/search/query_executor.py` and `_search_vectors` in
`handlers/storage/chroma_subprocess.py:427-483`.

**Surface.** `compass_recall.handle` runs on every prompt in a manager seat,
asks Compass for three candidates, and passes each through `should_surface`
with the hooks.json knobs (`src/aipass/hooks/apps/handlers/prompt/compass_recall.py:113-163`).

## 5. Memory Data Model

The hot tier is typed configuration. Each entry type names its file, container,
measured field and a field map with types and caps: a key learning is a number,
a 10-character date, an 80-character key and a 200-character value
(`src/aipass/memory/apps/handlers/json/config_loader.py:70-131`). Whole files
have budgets of 32,000 characters for `local.json` and 17,000 for
`observations.json` (`:135-137`), and `budget.py` computes the worst legal file
at a keep-count so a cap and a count cannot be raised past the budget together.
Per-branch overrides deep-merge over the defaults.

A vector carries its branch twice. Each collection is named
`<branch>_<type>` and created with `branch` and `type` metadata
(`src/aipass/memory/apps/handlers/storage/chroma_subprocess.py:48-64`); plan
chunks in the shared `flow_plans` carry `branch` per row. IDs are a hash of
source file and text, so rolling the same entry twice is an upsert.

A memory entry and a vector carry no status, confidence, supersession or
validity field. Compass has `status`, `supersedes` and a `times_surfaced`
counter, and its rating is a label rather than a filter: recall excludes
archived rows and ranks the rest.

## 6. Retrieval Mechanics

**The default search reads one store: the caller's own.**
`caller_local_store()` asks the verified-caller rail for a name, falls back to
the branch directory the caller's cwd sits in, and resolves that branch's
`.chroma` without creating it; a branch with no store answers that nothing has
rolled yet (`src/aipass/memory/apps/handlers/search/query_executor.py:148-170`).
`--branch` is refused on this form (`src/aipass/memory/apps/modules/search.py:99-101`).
The rail's name is `AIPASS_CALLER_BRANCH` as drone stamps it, else a passport
walk up `AIPASS_CALLER_CWD`
(`src/aipass/ai_mail/apps/handlers/users/verified_caller.py:36-58`).

**Where one store holds every branch, a key predicate takes over.** The global
store is also the @memory seat's local store. For that seat
`caller_local_store` sets `owner`, and `_search_vectors` keeps only collections
the owner holds and queries `flow_plans` with `where={"branch": owner}`
(`src/aipass/memory/apps/handlers/storage/chroma_subprocess.py:427-453`). The
plan-ID pin applies the same owner filter to rows it fetched by metadata
(`query_executor.py:124-145`).

**The global form is gated, then optionally narrowed.** `search global` runs
only for the @memory seat or the verified admin, which is @devpulse with a
five-leg grant check, and refuses anyone else with exit 2 before the model
loads (`src/aipass/memory/apps/modules/search.py:91-97`,
`src/aipass/memory/apps/handlers/cli/caller_gate.py:29-59`,
`verified_caller.py:115-123`). It reads every collection unless `--branch`
names one, and `_branch_collections` bounds that match by the owners in the
store, so `--branch aipass` does not reach `aipass_site_local`.

That earns `scope_enforced` on the narrower evidence: a stored `branch` key is
applied as a row predicate on @memory's default read and as an owner bound on
the admin's filtered read. For every other branch the boundary is a separate
store per branch, which is a physical partition, and the JSON tier is a file
read by path.

**Ranking is cosine with a floor.** Similarity is `1 - distance/2`, results
under 0.40 are dropped, and a query naming a plan ID pins that plan's chunks to
the top by metadata (`query_executor.py:64-86`, `:124-145`).

**Surfacing is the second stage, and it applies to Compass, not to vector
search.** `should_surface` has one product caller, the `compass_recall` hook
(`src/aipass/hooks/apps/handlers/prompt/compass_recall.py:142`). Candidates
come from an FTS5 match scored as m / (4 + m) over the rare tokens a prompt
shares with a decision, so one shared word scores 0.2 and stays under the 0.3
threshold (`src/aipass/devpulse/apps/handlers/compass/store.py:449-528`).
Builder seats hear nothing: the hook returns early unless the seat's passport
is a manager's (`compass_recall.py:106-117`).

## 7. Write Mechanics

Writes are synchronous file edits by the agent, gated at the hook before they
land. A write is judged by what it authors: an entry byte-identical to what is
on disk is carried debt, logged and let through, so a gate cannot block
rollover on text rollover may not shrink (`memory_files.py:85-103`). The gate
refuses past the cap plus a 10% tolerance and warns on passing entries close
to the cap.

Rollover is the only writer of vectors from the hot tier, and it runs off the
prompt path in a detached child. The lag before a rolled entry is searchable is
the next session start, or the watcher if it runs. The child re-reads only
files past their keep-count; no pass rewrites the whole store.

**The two-store write has one order and one gap.** The global write is
primary. A local write that fails is logged at WARNING, "a local failure does
not restore", and the file is trimmed once the global write succeeds
(`src/aipass/memory/apps/handlers/rollover/orchestrator.py:237-280`). The
branch's default search then lacks those entries while they sit in the global
store, which that branch cannot read. `rollover backfill-local` copies the
missing rows, as a dry run unless `--apply`.

Vectors are deleted on no product path. `delete_by_source` exists in the store
subprocess and no product code sends that operation; `merge_collection` drops
a source collection only after every id reads back from the target, and has
no CLI verb (`chroma_subprocess.py:273-294`, `:374-396`). There is no
rejected-value record: an entry an agent deletes from its file leaves the hot
tier, and a rolled copy stays in both stores.

## 8. Agent Integration

`drone @memory <command>` routes to the modules: `search`, `verify`, `lint`,
`health`, `rollover`, `push`, `limits`, `fleet`, `roots`, `watch`, `templates`,
`todo`, `governance` (introspection only) and the parked `symbolic`. Hooks for
Claude Code, Codex and OpenCode gate `.trinity` writes, spawn the session-start
child and inject Compass decisions. Verbs that write for another branch, such
as `rollover run --branch` and `push`, go through the same `caller_gate` as
`search global`.

The model's agency over memory is direct file editing within caps. It decides
what to write; rollover decides what leaves the file; search is a command it
chooses to run. Compass injection is automatic and rationed.

## 9. Reliability, Safety, and Trust

**Scope — awarded**, per section 6, on the owner predicate and the admin's
branch bound. The everyday boundary is a store per branch.

**Negative eval — awarded.** `test_the_owner_reaches_the_store_and_the_pin_keeps_only_its_plans`
hands the pin a `memory` row and a `wren` row and asserts the result is the
memory row alone (`src/aipass/memory/tests/test_search_extras.py:331-352`).
`test_branch_does_not_reach_a_longer_owner` runs `--branch aipass` over a store
that also holds `aipass_site_local` and asserts the results come from the
aipass collections only (`src/aipass/memory/tests/test_chroma_source_match.py:341-346`).
Both run over fakes that return a row per collection queried, so an exclusion
that failed would show.

**Trust state, tombstone, bitemporal — no.** Compass's `active`/`archived` is
supersession, and its rating ranks nothing out.

**Audit log — withheld.** `log_operation` appends to a per-module operations
log, but the log is truncated to a maximum entry count and records a file name
and an outcome, not what changed
(`src/aipass/prax/apps/handlers/json/json_service.py:456-494`).

**Human review — withheld, and the near-miss is the lint command.**
`drone @memory lint` is read-only and `rollover check` is a dry run. Both put
work in front of a person; neither holds a memory until a person resolves it.
They adjudicate size, not content.

**What the surfacing log records.** The engine writes a `governance_surface`
operation for each item it lets through and nothing for a refusal
(`engine.py:89-95`). Its caller logs three refusal kinds at INFO, the budget,
the spacing and the cooldown, and drops below-threshold and already-surfaced
(`compass_recall.py:34-35`, `:147-148`). So the constants can be tuned against
the budget refusals, and the threshold cannot.

**The budget is per context window, and the memory of what surfaced is per
session.** State lives in a temp file keyed by the Claude session id. A new
context window resets the counts and keeps `surfaced_ids`
(`compass_recall.py:38-54`, `:87-103`). A new session starts fresh, so the
same decision can surface again the next day. The committed sample shows the
cost: one decision surfaced 46 times in 28 days.

**The shipped config doubles the cap.** The repository's own
`.aipass/hooks.json` sets `max_per_session: 10` for `compass_recall`, and the
hook maps that knob onto `max_surfaces_per_session`, so the default of five
applies only where no project config sets it (`compass_recall.py:27-32`,
`:73-84`).

**Rollover can leave a branch's own search short**, per section 7: the trim
follows the global write, not both.

## 10. Tests, Evals, and Benchmarks

**No paper**, and no retrieval benchmark in the memory package. The memory
package has 46 test files with 1,740 test functions, and the repository 665
test files. CI on GitHub runs lint alone since 8 November 2026: the workflow's
header says the pytest matrix "sits beside it as ci.yml(full_disabled), unread
by Actions", and tests run locally and on the daemon's schedule
(`.github/workflows/ci.yml:3-7`). A green check on a pull request says nothing
about the suite.

What the tree carries beside the suite is the governance engine's own
production output.
`src/aipass/memory/artifacts/dplan_0297_governance_sample_20260814.json` holds
278 surfacing records from 16 July to 14 August 2026, scraped from
`logs/engine.log` and `logs/engine.log.1` so a tuning document's derivation
table stays checkable after log rotation.

Its metadata block is the part to copy. The capture found 278 records where the
plan it supports had reported 273, and it sets `"count_matches_dplan": false`
and explains the gap: the plan was saved at 07:37 on the last day, and the last
five records of that day were logged after it. A published figure, a recount
that disagrees, and the arithmetic that reconciles them sit in the artifact.

Read against the defaults in force then, the sample says three things. Every
surfaced item scored between 0.50 and 0.90, median 0.75, so nothing near the
0.30 threshold reached the log. The cap bound: 203 records are a session's
first surfacing and 12 are a fifth. The cooldown does not describe what a
person experiences: of 277 intervals, 55 are under 300 seconds and 30 under a
minute, the shortest 8 seconds, because the state is per session.

The project found the cap binding too.
[`9594a1a861db6834efa2364b938e756bce59fe72`](https://github.com/AIOSAI/aipass-playground/commit/9594a1a861db6834efa2364b938e756bce59fe72)
(14 September 2026) records that recall "went silent after five surfacings"
because the hook passed no config, and it made the hook pass the knobs, log
refusals and reset the budget per context window. The sample predates it.

78 distinct items produced the 278 events, and the tail is heavy: one surfaced
46 times and another 37. `surfaced_ids` prevents that within a session and
nothing prevents it across sessions.

**I ran nothing.** The figures above come from reading the committed JSON.

One test convention in the memory suite is worth lifting. Tests out of service
lived in `tests/parked/` behind a `collect_ignore_glob` conftest, because
renaming a file to `…(disabled).py` does not stop pytest collecting it. The
parked directory left the tree "with the tests that only proved the park"
([`ee95b4da3ef53d8ae48610a09287f702c98c1980`](https://github.com/AIOSAI/aipass-playground/commit/ee95b4da3ef53d8ae48610a09287f702c98c1980),
17 November 2026).

## 11. For Your Own Build

### Steal

- **Budget how often memory may speak, not only what it says.** A threshold, a
  cap, a message gap, a cooldown and a seen-list, evaluated as a pure function
  that returns a reason, turns "is this relevant" into "is this worth
  interrupting for".
- **Return the reason with the decision, and log the refusals you tune on.**
  A log of what surfaced cannot tell you which knob held the rest back.
- **Type the memory entry and cap each field.** A cap on a 200-character value
  and an 80-character key, with a whole-file budget computed from the worst
  legal entry, makes growth a configured property.
- **Judge a write by what it authors.** Refusing only changed entries lets a
  rollover run that cannot shrink old text.
- **Read the caller's own store by default and make the global read a separate
  verb.** An admin search that has to be typed is harder to reach by accident
  than a filter one forgets.
- **Run the embedded vector store in a subprocess.** A crash in the index stays
  in the child.

### Avoid

- **Do not trim the source after one of two writes.** If a branch searches its
  local store, the trim should follow the local write too, or the entry is
  reachable only through a store the branch may not read.
- **Do not key surfacing memory to the conversation.** A seen-list that dies
  with the session lets the same item interrupt every morning.
- **Do not let a declared knob go unread.** `max_per_session: 10` sat in
  hooks.json from 16 July to 14 September 2026 while the engine applied five.

### Fit

This suits someone adopting AIPass Playground as a whole workspace. The memory
package is bound to branches, passports, drone's caller stamp and the hooks
that enforce its caps; lifted alone, it loses the gate that makes its entry
limits real. The design assumes one machine, one owner and agents on the same
filesystem, with boundaries enforced by hooks rather than by the operating
system.

`handlers/governance/engine.py` is the file to read regardless: a 103-line pure
function encoding a question few memory designs ask.

## 12. Open Questions

- **How often does a local rollover write fail in practice?** The orchestrator
  logs it and reports `local_stored`; the tree holds no count of it.
- **Should below-threshold refusals be logged?** Without them the 0.3 threshold
  has no evidence beside it.
- **Do project configs change the other knobs?** The root hooks.json sets
  only the cap; projects may set more.
- **What does a branch with no local store see?** Search answers that nothing
  has rolled, while its rolled entries sit in the global store until
  `backfill-local --apply`.

## Appendix: File Index

**Surfacing governance** — `src/aipass/memory/apps/handlers/governance/engine.py`
(`DEFAULT_CONFIG` `:19-25`, `new_state` `:28`, `should_surface` `:38`),
`src/aipass/memory/apps/modules/governance.py`,
`src/aipass/hooks/apps/handlers/prompt/compass_recall.py`,
`src/aipass/devpulse/apps/handlers/compass/store.py`, `.aipass/hooks.json`

**Entry limits and lint** — `src/aipass/memory/apps/handlers/json/config_loader.py`,
`entry_limits.py`, `budget.py`, `memory_files.py`, `lint_handler.py`,
`src/aipass/memory/apps/modules/lint.py`, `limits.py`,
`src/aipass/hooks/apps/handlers/security/edit_gate.py`

**Rollover** — `src/aipass/memory/apps/handlers/rollover/orchestrator.py`,
`extractor.py`, `backfill.py`, `handlers/monitor/detector.py`,
`handlers/intake/auto_process.py`, `src/aipass/memory/apps/modules/rollover.py`

**Search and stores** — `src/aipass/memory/apps/modules/search.py`,
`handlers/search/query_executor.py`, `handlers/storage/chroma_subprocess.py`,
`handlers/storage/lane.py`, `handlers/vector/embed_subprocess.py`,
`handlers/intake/plans_processor.py`, `handlers/write_fence.py`

**Caller identity** — `src/aipass/memory/apps/handlers/cli/caller_gate.py`,
`src/aipass/ai_mail/apps/handlers/users/verified_caller.py`,
`src/aipass/drone/apps/handlers/router_handler.py`

**Parked** — `src/aipass/memory/apps/modules/symbolic.py`,
`handlers/symbolic/__init__.py`

**Measurement** — `src/aipass/memory/artifacts/dplan_0297_governance_sample_20260814.json`

**Tests** — `src/aipass/memory/tests/test_search.py`,
`test_search_extras.py`, `test_chroma_source_match.py`

**Documentation** — `src/aipass/memory/docs/vector_search.md`,
`rollover_pipeline.md`, `cli_surface.md`

### Recorded searches

Run with `git grep` and `git ls-files` from the tree root at the pinned
revision, which has no `.gitmodules`. Each pattern was first run against a term
it ought to match.

- `git grep -n -i -E 'openai|anthropic|completions|litellm|ollama' -- src/aipass/memory ':!src/aipass/memory/tests'` — no match, so the memory package calls no model; control `git grep -c -i 'openai' -- pyproject.toml` — 1.
- `git ls-files | grep -i -E 'deduplicat'` — no match; control `git ls-files | grep -c -i -E 'symbolic'` — 3, the stub, its handler package and a test.
- `git grep -n -E 'should_surface[(]' -- src ':!*/tests/*'` — the definition, a help string in `modules/governance.py:30` and `compass_recall.py:142`; no other caller.
- `git grep -n -E '"delete_by_source"' -- src ':!*/tests/*'` — the dispatcher in `chroma_subprocess.py` only; no product code sends it.
- `git grep -n -E 'delete_collection|collection[.]delete' -- src ':!*/tests/*'` — `chroma_subprocess.py:294` and `:396` only, the delete-by-source and merge operations.
- `git grep -n -i -E 'arxiv|bibtex|@article|@misc|doi[.]org' -- '*.md' '*.cff'` — no match, and `git ls-files | grep -i -c citation` — 0, so no paper is cited; control `git grep -c -i 'pypi' -- README.md` — matches.
- `git grep -n -i -E 'longmemeval|locomo|bench' -- src/aipass/memory` — no benchmark harness in the memory package; control `git grep -c -i 'similarity' -- src/aipass/memory/apps` — matches.
- `git grep -n -E 'tombstone|valid_from|valid_until' -- src/aipass/memory ':!src/aipass/memory/tests'` — no match; control `git grep -c 'supersedes' -- src/aipass/devpulse/apps/handlers/compass/store.py` — matches.
- `git grep -n -E 'pytest' -- .github/workflows/ci.yml` — the header comment's "pytest matrix" only, so the live CI workflow runs no test; control `git grep -c 'ruff' -- .github/workflows/ci.yml` — 2.

## History

**2026-12-15** — [`6184a31618fd26d08e58c212f90aea8cf4ba87a5`](https://github.com/AIOSAI/aipass-playground/commit/6184a31618fd26d08e58c212f90aea8cf4ba87a5) — 1,876 commits on; the repository is renamed `AIOSAI/aipass-playground` and the distribution `aipass-playground` ([section 1](#1-executive-summary)). The AUDN deduplicator was parked on 2026-08-14 at [`8bd53d6c49c3e83eddb383fd0e93524149725581`](https://github.com/AIOSAI/aipass-playground/commit/8bd53d6c49c3e83eddb383fd0e93524149725581), citing this atlas, so the dedup risk was stale at the previous pin and is removed. The claims that surfacing state is unpersisted and refusals unlogged were wrong: the hook persisted state from 16 July and logs three refusal kinds from 14 September. Search became local-first at [`7392f8cad4318b6d0a2d56e46ec3a40db8945469`](https://github.com/AIOSAI/aipass-playground/commit/7392f8cad4318b6d0a2d56e46ec3a40db8945469); `scope_enforced` stands on an owner predicate ([section 6](#6-retrieval-mechanics)); `negative_eval` is added, one case present at the previous pin. Screened: 72 files, 3 auto-run surfaces, 26 build-time execution points, none in cooldown, 6 unpinned; nothing run.

**2026-09-17** — [`f9c4d6e4c05621a6366690c9e9d81d94106c9c81`](https://github.com/AIOSAI/AIPass/commit/f9c4d6e4c05621a6366690c9e9d81d94106c9c81) — re-read after 217 commits. Three of the four anchored files are byte-identical, including the query executor and the search test; `config_loader.py` gained 88 lines. The branch scope key was re-derived rather than carried: memory files are still read by path under the branch directory, and `_check_entry_counts` still recovers the branch from `file_path.parent.parent.name`, now at `memory_files.py:227`. The mark holds. Nothing was installed, built or run.

**2026-09-07** — [`f9c4d6e4c05621a6366690c9e9d81d94106c9c81`](https://github.com/AIOSAI/AIPass/commit/f9c4d6e4c05621a6366690c9e9d81d94106c9c81) — re-pinned 151 commits on, release v2.8.1. The memory package grew by 16,760 lines, 13,000 of them tests: `handlers/monitor/registry_scope.py` (696 lines) defines the fleet once as core, passport-declared residents and declared-root externals, `roots_file.py` writes the `AIPASS_ROOTS.json` anchor, `handlers/templates/trinity_push.py` (1,059 lines) replaces the retired templates lane with a gated push that carries a receipt per branch, a rollover normalizer lands beside the extractor, and `modules/fleet.py`, `push.py` and `roots.py` are the new public doors. The scope key is unchanged — a branch, structural on the hot tier — and the surfacing governance, entry limits, rollover and symbolic paths this report describes read the same; what changed is which branches the lanes reach. One mark stands on the same evidence. Screened before reading: three auto-run surfaces under `.claude/`, thirty build-time execution points, one manifest inside the seven-day cooldown, nothing installed or run.

**2026-08-20** — [`f9bf2d6a60710c51b85da093fd104785d88b2a3b`](https://github.com/AIOSAI/AIPass/commit/f9bf2d6a60710c51b85da093fd104785d88b2a3b) — second reading, 117 commits on. Screened again before reading: three auto-run surfaces under `.claude/` and multiple `conftest.py` build-time execution points; nothing was installed and no test was run. `governance/engine.py` is byte-identical in its decision logic and `DEFAULT_CONFIG` still reads `{0.3, 5, 10, 300}`, so the report's central claim needed no change. The claim that needed changing is section 10's: a 28-day sample of the engine's own surfacing log is committed as an artifact, and reading it against the defaults produced the cooldown finding in that section. The refusal-logging asymmetry in section 9 was established by reading every return path in `should_surface`. Scope mark re-checked at this pin and unchanged; `stack_source` promoted from `seeded` to `reviewed`.

**2026-08-09** — [`0d27e5ef282fca141c08c1d76fa3a8647a3eeea4`](https://github.com/AIOSAI/AIPass/commit/0d27e5ef282fca141c08c1d76fa3a8647a3eeea4) — first reading. Screened before reading; the tree was read, never installed, and no test was run.
