---
title: "MIRSAD"
eyebrow: "A local MCP memory server whose cross-agent contradictions wait for the owner's ruling"
description: "A local SQLite MCP server where agents write facts and decisions, and a second agent's contradicting value waits pending until the owner rules."
root: ../..
page_kind: system
source_name: "amkkoussay/Mersad"
source_url: https://github.com/amkkoussay/Mersad
archive_name: "amkkoussay--Mersad"
revision: a157b41acdeb58875c63e9618fccd3c379e2e22e
revision_url: https://github.com/amkkoussay/Mersad/commit/a157b41acdeb58875c63e9618fccd3c379e2e22e
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with pyproject.toml; no rider"
size: "2,834 lines of Python in five modules under mirsad/: core.py (1,758), mcp_server.py (589), viewer.py (328, mostly the page's HTML and script) and cli.py (151)"
activity: "112 commits from 13 November to 15 December 2026, most by the maintainer and the rest from three outside contributors; package mirsad-mcp 0.3.6.1"
tests: "12 test scripts (1,578 lines) and demo.py, each a script that exits non-zero on a failed check; CI runs all 13 on every push and pull request, and a second job smoke-tests the installed command's tool list"
capabilities: "trust_state, negative_eval"
capability_evidence:
  trust_state: "facts.pending, the challenger flag every standing-value read filters | mirsad/core.py:236-239, :648-667, :699-704, :715-742, :1255-1262, :1137-1147 | _migrate_v3 adds facts.pending; _remember_fact_impl stores a value pending=1 and opens a conflict when the standing value's source_agent differs from the writer's, and leaves it out of the search index; current_fact, fact_at, recall, fact_provenance, list_subjects, graph_snapshot and export_markdown each require pending=0; only resolve_conflict, reached from the CLI resolve command, clears the flag. Limits: whether a write enters the state is decided by the agent name the caller passes, and a challenger the owner rejects is closed with pending=0, which every read then treats as a once-true superseded value | test_core_fixes.py:69-98, test_recall_echo.py:52-61"
  negative_eval: "recall over a store holding a pending challenger, and recall scoped to one subject namespace | test_recall_echo.py:52-61, test_discovery_namespace.py:42-90 | full and compact recall of glacier-station42 must return exactly the primary fact while agent-b's pending 'offline' value for the same subject and predicate is stored; recall('validator baseline', subject_prefix='Project Alpha') must return non-empty facts all on Project Alpha and exactly the Alpha decision while Project Beta holds the same words; both scripts run in CI at .github/workflows/ci.yml:28 and :31 | test_recall_echo.py, test_discovery_namespace.py"
stack_storage: "sqlite"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A fact: subject, predicate and a text value, with four timestamps, the writing agent's name and a pending flag. A decision: title and description with items typed reason, evidence, alternative, effect or outcome, and a supersedes link. An episode: the raw text behind a fact or decision"
  storage: "One SQLite file in WAL mode with foreign keys on: entities, aliases, facts, episodes, decisions, decision items, conflicts, and an FTS5 table that holds current facts, live decisions and episodes"
  retrieval: "FTS5 MATCH over OR-joined topic tokens, plus LIKE patterns of at most 50 bytes on entity name, predicate and value, newest first; decisions scored by phrase and token matches; alias and Arabic-diacritic normalisation; open conflicts attached when the query touches them. No embeddings"
  write: "Explicit MCP or CLI calls, synchronous and model-free. The same author replaces its own value by closing the old window; a different author's value is stored pending with a conflict opened; an identical value is a no-op"
  update_delete: "Facts are closed, never edited. The owner rules on a conflict from the CLI, closing every other current row. The owner's CLI purge permanently deletes matching rows, history and index entries and leaves no record. No delete on the MCP surface"
  scoping: "One shared store for every agent and the owner. recall and list_subjects take an optional subject-name prefix; no other read takes a scope, and source_agent is attribution rather than a filter"
  integration: "FastMCP server with 15 tools over stdio by default or streamable HTTP with an optional bearer token; a CLI carrying resolve, purge and export; a live graph viewer at the HTTP root"
  background: "None"
  trust: "A cross-agent challenger is pending and kept out of every standing-value read until the owner rules at the CLI. Authorship is the caller's own agent argument, so a write under the standing author's name skips the queue"
  strengths: "Deterministic, model-free contradiction handling keyed on authorship; a pending state every standing-value read honours; conflict ruling and purge kept off the MCP surface, with tests that assert it; atomic composite writes; every test script runs in CI"
  risks: "The queue's entry is a caller-declared name; fact_at reports an owner-rejected challenger as true for the dispute window; valid time is the write clock on every shipped surface; any agent can supersede any decision; rulings and purges record no actor"
---

## 1. Executive Summary

MIRSAD is a local MCP server, `mirsad-mcp`, in which several agents and their
owner read and write one SQLite file of facts and decisions. Its notable
mechanism is contradiction handling with no model in it. When a second agent
writes a different value for a subject and predicate, that value is stored
pending, excluded from every standing-value read, and a conflict waits for the
owner to rule at the command line. The weakness is that "a second agent" is
whatever name the caller passes as `agent`. A write under the standing author's
name replaces the value with no conflict, and the project says so in its README.

Decisions are the other first-class unit: a title with typed reasons, evidence,
rejected alternatives, effects and later outcomes, joined in a supersedes
chain. The schema borrows Graphiti's four timestamps, but no shipped surface
accepts a world time, so validity runs from the write clock. Two marks:
`trust_state` for the pending flag every reader filters, and `negative_eval`
for committed recall cases that must exclude a pending value and a neighbouring
namespace.

The test suite is a set of scripts with a `check` helper rather than pytest,
and CI runs every one of them. The ruling path has a correctness gap none of
them exercises: after the owner rejects a challenger, `fact_at` reports the
rejected value as true for the period the dispute was open
([section 9](#9-reliability-safety-and-trust)).

## 2. Mental Model

A memory is a claim an agent made explicitly through a tool call. Nothing is
extracted from conversation, summarised or embedded. There are three kinds:
a **fact** (subject, predicate, text value), a **decision** (a titled unit with
reasons, evidence, rejected alternatives, effects and outcomes) and an
**episode** (raw text a fact or decision traces to). The writing agent's name
is stored on each (`mirsad/core.py:48-81`).

**A fact's state is set by who wrote it relative to who wrote the standing
value.** `_remember_fact_impl` looks up the one current, non-pending row for
the subject and predicate (`mirsad/core.py:603-608`). Writing the same value is
a no-op (`:610-618`). If the writer's name equals the standing row's
`source_agent`, the old row's window is closed and the new value is current at
once (`:668-675`). If the names differ, the new row is stored with
`pending=1`, a conflict row records both values, and the standing value keeps
currency (`:648-667`). A pending row is not put in the search index
(`:699-704`).

**Pending is the one state that withholds.** Every read of standing knowledge
requires `pending=0`: `current_fact`, `fact_at`, the fact arm of `recall`,
`fact_provenance`, the graph snapshot and the Markdown export
(`mirsad/core.py:715-742`, `:1200-1211`, `:1255-1262`, `:1384-1390`,
`:1567-1570`). `timeline` and `subject_brief` show pending rows, flagged
(`:744-789`). The system can therefore say "this is on record and not
believed", which a confidence number would not; the `confidence` column exists
and no MCP or CLI write sets it (`mirsad/core.py:60`, `:559`).

**Only the owner's ruling moves a pending row.** `resolve_conflict` takes a
winner, `standing` or `challenger`, and closes every other current row for the
pair so exactly one remains (`mirsad/core.py:1036-1165`). It is called from the
CLI `resolve` command and from nowhere on the MCP surface (`mirsad/cli.py:59-71`,
`:115-124`). A promoted challenger becomes current and is indexed; a rejected
one is closed with `pending=0` (`mirsad/core.py:1117-1147`).

**A fact dies in one of three ways:** the same author replaces it, a ruling
closes it, or the owner's purge deletes it. Closing keeps the row with
`valid_to` and `expired_at` set. Purge deletes the row, its history and its
index entries (`mirsad/core.py:1585-1715`). A decision dies by supersession,
which any caller can request by passing `supersedes` (`:860-870`).

```mermaid
%% caption: A second agent's value waits pending until the owner rules at the CLI; who counts as a second agent is the name the caller passes, and a rejected challenger is closed as if it had once been true
flowchart TD
  w["remember_fact<br/>subject, predicate,<br/>value, agent"]
  w --> dup{"Value equals<br/>standing value?"}
  dup -->|yes| noop["No-op duplicate"]
  dup -->|no| who{"agent equals the<br/>standing row's<br/>source_agent?"}
  who -->|"yes, or nothing<br/>standing"| cur["Standing row<br/>pending=0, indexed;<br/>old window closed"]
  who -->|no| pend["Challenger row<br/>pending=1, unindexed;<br/>conflict opened"]
  pend --> hide["Kept out of current_fact,<br/>fact_at, recall facts,<br/>graph, export"]
  hide --> cli{"Owner at the CLI:<br/>resolve id --winner"}
  cli -->|challenger| cur
  cli -->|standing| rej["Closed with pending=0;<br/>fact_at returns it<br/>for the dispute window"]
  rej ~~~ imp
  imp["Caller passes the<br/>standing author's name"]
  imp -->|"no conflict"| cur
```

## 3. Architecture

The package is `mirsad`: an engine class `Mirsad` in `core.py`, a FastMCP
server in `mcp_server.py`, an argparse CLI in `cli.py`, and a single-page graph
viewer served as a string from `viewer.py`. The server opens one `Mirsad` on
`MIRSAD_DB`, default `~/mirsad.db`, at import (`mirsad/mcp_server.py:33-34`).

Storage is one SQLite file with WAL, a ten-second busy timeout and foreign keys
switched on per connection, one connection per thread
(`mirsad/core.py:161-189`). Eight ordinary tables and an FTS5 table
`search_index(kind, title, body)` hold everything (`:33-111`). Each indexed
record keeps its FTS rowid, so a closed fact or superseded decision has its
index row deleted (`:383-392`). Schema version 3 is reached by guarded,
re-runnable migrations (`:146-158`, `:218-310`).

There is no background process. The viewer polls `GET /graph`, which answers
`unchanged` when a counter bumped by every write has not moved
(`mirsad/mcp_server.py:539-550`, `mirsad/core.py:350-359`).

### Deployment and ergonomics

Nothing runs besides the process. No model and no API key are needed to store
or read anything. Install is `pip install mirsad-mcp`; the `mirsad-mcp` command
speaks stdio by default and serves streamable HTTP on 127.0.0.1:8765 when
`MIRSAD_TRANSPORT=streamable-http` (`mirsad/mcp_server.py:564-583`). On HTTP,
`MIRSAD_TOKEN` turns on a constant-time bearer check for every route, and
without a token a Host and Origin guard refuses non-loopback names
(`:52-127`). The store is one SQLite file and the CLI exports it as Markdown or
JSON, so it is inspectable without the server. Code and tests refer to a
Cloudflare D1 deployment whose code is not in this repository
(`mirsad/core.py:420-429`).

## 4. Essential Implementation Paths

- **Fact write.** MCP `remember_fact(subject, predicate, value, agent,
  source_ref)` calls `Mirsad.remember_fact` with `source_agent=agent`
  (`mirsad/mcp_server.py:155-189`). The wrapper rolls back on any exception
  (`mirsad/core.py:549-573`). The body resolves the subject through name,
  normalised name and aliases, branches on the standing row's author, inserts,
  auto-links the value to an entity whose name it equals, and indexes the row
  unless pending (`:575-713`).
- **Decision write.** MCP `record_decision` passes title, author, items,
  entities and an optional `supersedes` id; it exposes no `status`, so every
  decision is `accepted` (`mirsad/mcp_server.py:284-331`). Superseding sets the
  old decision's status and unindexes it (`mirsad/core.py:852-900`).
  `record_outcome` appends an outcome item (`:902-913`).
- **Retrieval.** `recall` runs an FTS5 query and a LIKE query over facts, then
  `why` over decisions, then attaches open conflicts that touch the query
  (`mirsad/core.py:1213-1318`). `current_fact`, `fact_at`, `timeline` and
  `subject_brief` are keyed lookups (`:715-789`).
- **Conflict.** `open_conflicts` is an MCP tool (`mirsad/mcp_server.py:475-493`);
  `resolve_conflict` is called only by the CLI (`mirsad/cli.py:115-124`).
- **Delete.** `purge_matching` matches terms by normalised substring across
  every table and the index, dry-run unless `--yes`, called only by the CLI
  (`mirsad/core.py:1585-1715`, `mirsad/cli.py:134-146`).
- **Tests.** Twelve `test_*.py` scripts and `demo.py`, all run by
  `.github/workflows/ci.yml:21-35`.

## 5. Memory Data Model

`facts` carries `valid_from`, `valid_to`, `recorded_at` and `expired_at`,
`source_agent`, an optional `episode_id`, `confidence`, `pending` and
`fts_rowid` (`mirsad/core.py:48-61`, `:236-243`, `:281-282`). The current value
for a pair is the row with `valid_to IS NULL AND pending=0`.

`decisions` carries a `status` documented as
`proposed|accepted|rejected|superseded`, `made_by`, and two-way supersedes
links (`mirsad/core.py:62-72`). Only `accepted` and `superseded` are produced:
the MCP tool omits the parameter and the one write of a literal status is the
supersede (`:866`). `decision_items` holds the typed rationale with
`recorded_by` per item (`:73-81`).

`conflicts` stores the subject as the caller typed it, both fact ids, a
generated detail line naming both values and authors, and the owner's
resolution text (`mirsad/core.py:87-98`, `:653-667`). It has no column for who
resolved it. `entity_aliases` and the `name_norm` columns give case- and
Arabic-diacritic-insensitive resolution (`:394-513`).

Scope is absent from the model: there is no user, project or tenant column.
The design is one shared memory for every assistant and the owner, and a
namespace is a naming convention on subject names.

## 6. Retrieval Mechanics

Recall is lexical. The query is split into tokens with a bilingual stop list,
joined as an FTS5 `OR`, and ranked by FTS rank (`mirsad/core.py:406-418`,
`:1227-1233`). In parallel, each token, the whole query and its resolved
entity name become LIKE patterns over entity name, value and predicate, capped
at 50 bytes for D1 (`:429-452`, `:1234-1262`). The fact arm filters
`pending=0` and nothing else, so closed and superseded rows are returned with
`currently_valid` false. `why` scores decisions by phrase and token matches,
including linked entity names, and returns every match with its full chain
(`:959-1017`).

`subject_prefix` narrows facts, decisions and conflicts to subjects whose
normalised name starts with the prefix, and drops episode and decision text
hits it cannot attribute (`mirsad/core.py:1249-1289`). It is optional and
applies to `recall` and `list_subjects` only.

Uncertainty reaches the reader: when a query names a subject or either value
in an open conflict, the result carries a `conflicts` list
(`mirsad/core.py:1298-1315`). There is no token budget beyond the `limit` of
10 per arm; `compact=true` drops index copies of facts already listed
(`:1263-1272`).

## 7. Write Mechanics

Writes are hot-path, synchronous and model-free: a handful of SQLite
statements in one transaction. The README's own benchmark, run with
`benchmark.py`, reports medians under a millisecond for writes; no result file
is committed. A new standing fact is searchable on commit. No background pass
rewrites the store; the migration to schema 2 rebuilt the index once from
current rows (`mirsad/core.py:286-309`).

Deduplication is exact-value only: a repeated standing value, or a repeated
pending value from any author, returns the existing row (`mirsad/core.py:610-639`).
A side effect is that the standing author cannot adopt a pending challenger's
exact value: the write returns the pending duplicate.

An episode is created when the caller passes `source_ref`, with the text
`subject predicate value`, and it is indexed whether or not the fact is
pending (`mirsad/core.py:641-643`, `:361-376`).

Nothing filters agent input beyond types and the LIKE escaping. Tool
descriptions ask agents to store durable facts and never to write under
another name (`mirsad/mcp_server.py:167-169`, `:174-187`).

## 8. Agent Integration

Fifteen MCP tools: four writes (`remember_fact`, `record_decision`,
`record_outcome`, `add_alias`) and eleven reads, each with ToolAnnotations
(`mirsad/mcp_server.py:144-152`). Memory is tool-mediated: nothing is injected
automatically, which the README states. Every write takes the caller's own
name as `agent`. The two verbs that change memory without an agent are on the
CLI only: `resolve` and `purge`. `resolve_conflict` was an MCP tool until
release 0.3.6.1 on 15 December 2026, and the CI package job asserts it is
absent from the installed server (`.github/workflows/ci.yml:67`). Adapting it
for another agent is pointing an MCP client at the command.

## 9. Reliability, Safety, and Trust

**The review queue is entered on a declared name.** `pending=1` is set only
when `old["source_agent"] != source_agent` (`mirsad/core.py:649`), and
`source_agent` is the `agent` string from the tool call. An agent that passes
the standing author's name takes the same-author branch and replaces the value
with no conflict. The README and SECURITY.md both say the agent name is
client-declared and the token authenticates the deployment, not the agent
(`README.md:219`, `SECURITY.md:52`, `:61`). This is why `human_review` is
withheld: the pending state waits for an actor the agent cannot be, and the
agent chooses whether to enter it.

**`fact_at` reports a rejected challenger as true.** When the owner rules for
the standing value, the challenger is closed with `valid_to` set to the ruling
time and `pending=0`, keeping its `valid_from` at the proposal time
(`mirsad/core.py:1137-1147`). For any instant between proposal and ruling,
both rows satisfy `fact_at`'s window test, and `ORDER BY recorded_at DESC`
picks the challenger (`:734-741`). The rejected value is returned as what was
true, during the period the standing value was being served as current. The
same row appears in `timeline` and `recall` exactly as a superseded value
does. No committed test calls `fact_at` after a standing ruling.

**Valid time is the write clock.** `valid_from` defaults to `_now()`
(`mirsad/core.py:598`) and neither the MCP tool nor the CLI `fact` command
accepts one (`mirsad/mcp_server.py:155-189`, `mirsad/cli.py:26-30`). Only
`test_fact_at.py` passes `valid_from`. The one place the two clocks differ is
a ruling for the challenger with no intervening change: the standing value's
`valid_to` is backdated to the challenger's `valid_from` while `expired_at` is
the ruling time (`mirsad/core.py:1108-1114`). Both are clock readings of
writes. No read queries record time, and the `fact_at` tool description says
it does not answer "what did we believe then" (`mirsad/mcp_server.py:230-234`).
So `bitemporal` is withheld.

**Decisions have no conflict path.** Any caller can pass `supersedes` with any
decision id; the old decision is marked superseded and unindexed with no check
of its author and no owner step (`mirsad/core.py:860-870`). The queue that
protects a one-line fact does not protect a decision with its rationale.

**Rulings and purges leave no actor.** `conflicts` stores the resolution text
and time and no resolver (`mirsad/core.py:1148-1151`); a purge returns counts,
deletes matching conflicts too, and writes nothing (`:1669-1715`). There is no
mutation log: the closed fact rows are the history, and purge removes them.
`audit_log` is withheld.

**Smaller leaks of the pending state.** A pending challenger written with a
`source_ref` has its episode, whose text is the challenged value, indexed and
returned by `recall` as an episode hit (`mirsad/core.py:641-643`, `:373`).
A conflict stores the subject as typed, so one opened under an alias is
missing from `subject_brief` and from the viewer's conflict ring, which match
on the canonical name (`:657`, `:785-786`, `:1469-1470`).

**No tombstone.** After a standing ruling, a different agent writing the
rejected value again opens a fresh conflict, so the value cannot win silently
by that route; the new conflict is not linked to the earlier ruling. The
standing author can write the rejected value with no conflict at all. Purge
deletes the value and keeps nothing keyed on it.

**Concurrency and integrity** are handled with care: per-thread connections
with WAL (`mirsad/core.py:162-189`), composite writes in one transaction with
rollback (`:549-573`, `:824-836`), foreign keys enforced, and a ruling and its
conflict close committed together (`:1068-1155`). HTTP is loopback by default
with the guards in [section 3](#3-architecture).

## 10. Tests, Evals, and Benchmarks

Twelve `test_*.py` scripts and `demo.py` print PASS or FAIL per check and exit
non-zero on a failure; CI runs all thirteen on every push and pull request
(`.github/workflows/ci.yml:21-35`). `test_mcp.py` starts the server over HTTP
and talks to it with the official MCP client. A second CI job installs the
package and asserts the stdio command lists fifteen tools without
`resolve_conflict` (`:37-68`).

What they establish about memory: the pending semantics and both ruling
outcomes (`test_core_fixes.py:69-130`), one current row after a ruling with an
intervening change (`test_resolve_owner_only.py:60-104`), `fact_at` windows
for same-author rewrites (`test_fact_at.py:41-72`), purge reaching history,
episodes and the index (`test_auth_purge.py:121-138`), and the absence of
resolve and purge from the tool list (`test_resolve_owner_only.py:143-148`,
`test_auth_purge.py:154-157`).

Two negative retrieval cases are non-vacuous and earn the mark.
`test_recall_echo.py:52-61` stores a pending `offline` challenger beside a
`ready` fact for the same subject and asserts recall's facts are exactly the
`ready` row. `test_discovery_namespace.py:79-86` requires non-empty facts, all
on Project Alpha, and exactly the Alpha decision, while Project Beta holds the
same words. A third, `test_core_fixes.py:81-83`, asserts no recalled fact has
the pending value with `all(...)` over a result the query may leave empty.

Missing: `fact_at` after a standing ruling; a write under the standing
author's name; a decision superseded by another agent; a conflict opened under
an alias; a pending challenger's episode in `recall`. The README's latency
table is reproducible with `benchmark.py` and has no committed output, and its
multi-agent usage figures are prose. No paper is cited.

## 11. For Your Own Build

### Steal

- **Key contradiction handling on authorship, not arrival order.** A value
  from a different writer waits beside the standing one instead of replacing
  it, with no model in the decision.
- **One filter for "believed", applied everywhere.** A single column every
  standing-value read tests is easier to audit than per-path status logic.
- **Keep the adjudicating verb off the agent's surface and test its absence.**
  A CI step that lists the installed server's tools turns a design rule into a
  regression check.
- **Make a ruling close every current row for the key**, not just the one the
  conflict opened against, and return what it closed.
- **Store the decision as one unit** with typed reasons, rejected alternatives
  and later outcomes, and unindex it when superseded.

### Avoid

- **Routing on a writer name the writer supplies.** If authorship decides
  whether a write is reviewed, it has to come from the transport, not the
  arguments.
- **Collapsing "rejected" into "superseded".** A proposal the owner refused
  was never true; give it a state or keep it out of valid-time reads.
- **Four timestamp columns with one clock behind them.** Either accept a world
  time on the write surface or name the column for what it holds.
- **Protecting facts and not decisions.** A supersede verb with no author
  check undoes a reviewed rationale in one call.

### Fit

This suits one person running a few assistants against one local file who
wants their disagreements surfaced rather than overwritten, and who will rule
on them at a terminal. The guarantee is against an agent that follows its tool
description, not one that names itself as another. Multi-user or multi-tenant
use is out of reach: there is no scope column and no identity below the
deployment token. Anyone who needs semantic recall or extraction from
conversation will have to build it above this; the roadmap lists both.

## 12. Open Questions

- Is the OAuth item on the roadmap meant to replace the `agent` argument, so
  that the pending branch keys on an authenticated principal?
- Should a challenger the owner rejects keep a distinct state, or should
  `fact_at` exclude rows closed by a standing ruling?
- Is the D1 deployment's code the same engine, and does it carry the same
  `pending` filter on every read?
- Should `record_decision`'s `supersedes` open a conflict when the superseded
  decision has another author?

## Appendix: File Index

- **Storage and schema:** `mirsad/core.py` (`SCHEMA`, `SCHEMA_VERSION`,
  `_migrate_v2`, `_migrate_v3`, `_open_connection`).
- **Write path:** `mirsad/core.py` (`remember_fact`, `_remember_fact_impl`,
  `record_decision`, `record_outcome`, `add_alias`, `_add_episode`).
- **Retrieval:** `mirsad/core.py` (`recall`, `why`, `current_fact`, `fact_at`,
  `timeline`, `subject_brief`, `list_subjects`, `fact_provenance`).
- **Conflict and delete:** `mirsad/core.py` (`open_conflicts`,
  `resolve_conflict`, `purge_matching`), `mirsad/cli.py`.
- **MCP and HTTP:** `mirsad/mcp_server.py` (tools, `BearerTokenMiddleware`,
  `_host_ok`, `main`), `mirsad/viewer.py`.
- **Tests:** `test_core_fixes.py`, `test_recall_echo.py`,
  `test_discovery_namespace.py`, `test_resolve_owner_only.py`,
  `test_fact_at.py`, `test_auth_purge.py`, `demo.py`,
  `.github/workflows/ci.yml`.
- **Policy:** `SECURITY.md`, `README.md`, `CHANGELOG.md`.

### Recorded searches

Run with `git grep` at the pinned revision from the tree root; each pattern was
first checked against a term it should match.

- `git grep -n -E 'valid_from[[:space:]]*='` — `mirsad/core.py:568`, `:598`, `:1123` and six lines in `test_fact_at.py`; no MCP or CLI caller.
- `git grep -c '@mcp.tool' -- mirsad/mcp_server.py` — 15.
- `git grep -n -E 'resolve_conflict\(|purge_matching\(' -- mirsad` — the two definitions in `core.py` and one call each in `cli.py:121` and `cli.py:143`.
- `git grep -n -i -E 'audit|resolved_by|event_log' -- mirsad` — no match; control `git grep -c -i 'conflict' -- mirsad/core.py` — 57.
- `git grep -n -E 'status=' -- '*.py'` — the pass-through at `core.py:832`, the supersede at `:866` and conflict-status lines; no write of `proposed` or `rejected`.
- `git grep -n -E 'subject_prefix' -- mirsad` — `recall` in `core.py` and the `recall` tool in `mcp_server.py`; no other reader.
- `git grep -n -E 'DELETE FROM' -- mirsad` — `core.py:289` (index rebuild), `:392` (unindex), `:1685` (purge).
- `git ls-files | grep -i -E 'wrangler|worker|\.ts$|\.js$'` — no match; no D1 deployment code in the tree.
- `git grep -n -i -E 'arxiv|bibtex|doi\.org'` — no match.

## History

**2026-12-15** — [`a157b41acdeb58875c63e9618fccd3c379e2e22e`](https://github.com/amkkoussay/Mersad/commit/a157b41acdeb58875c63e9618fccd3c379e2e22e) — first report, at `a157b41` (the merge of pull request #25, which exposes `fact_at` over MCP and the CLI, dated 15 December 2026). Two marks, `trust_state` and `negative_eval`; `human_review` and `bitemporal` withheld ([section 9](#9-reliability-safety-and-trust)). Screened before reading: `server.json` and `smithery.yaml` are auto-run surfaces, `pyproject.toml` is inside the cooldown, it and `requirements.txt` leave `mcp[cli]<2` unpinned, and nothing executes at build time. Read with `git grep` and `sed`; nothing installed, built or run.
