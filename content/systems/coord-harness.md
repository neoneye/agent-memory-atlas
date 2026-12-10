---
title: "COORD-Harness"
eyebrow: "A coordination database whose decisions are the memory, and whose review queue has no reviewer"
description: "A local SQLite coordination harness for Claude Code and Codex whose decision log dates and supersedes rulings and feeds a review queue nothing drains."
root: ../..
page_kind: system
source_name: "0marm0/COORD-Harness"
source_url: https://github.com/0marm0/COORD-Harness
archive_name: "0marm0--COORD-Harness"
revision: 1d8512b022fa9d7a87225a90541a69b570e36f02
revision_url: https://github.com/0marm0/COORD-Harness/commit/1d8512b022fa9d7a87225a90541a69b570e36f02
analyzed_at: 2026-12-10
licence: "MIT in LICENSE, agreeing with pyproject.toml; no rider. The tree is an extraction from a private source, and the accepted-memory store's inputs are produced outside it"
size: "81,929 lines of Python in 134 modules under src/coordharness; the memory is coord/coord_db.py (12,436 lines, decisions and closeout), coord/mcp_coord_server.py (5,979) and knowledge/ (7,262 over ten modules)"
activity: "102 commits from 28 August to 26 October 2026, all by one author, the first an initial standalone release; version 0.1.0, untagged"
tests: "216 Python test files with 1,935 test functions, plus Swift tests for the native apps; seven test files under tests/knowledge"
capabilities: "audit_log, bitemporal, scope_enforced"
capability_evidence:
  audit_log: "the decision log, which is rows in coord.db's events table | src/coordharness/coord/coord_db.py:11381-11470, :6926-6931, src/coordharness/coord/schema.sql:118-136 | post_decision_event writes every ruling, and every supersession of one, as a new events row stamped with db_now, actor and session_id; a supersession names its parent by supersedes_event_id and changes nothing in it, and no statement in src, scripts or tools updates or deletes an events row. Append-only by convention: migration 002 counts updates and deletes on events and no trigger refuses them | none"
  bitemporal: "the decision log | src/coordharness/coord/coord_db.py:11481-11498, :11532-11660, src/coordharness/coord/mcp_coord_server.py:5606-5632, :4423-4442 | a decision carries an agent-supplied valid_from beside the ts its insert stamps; head resolution at as_of walks back from each chain's newest version to the first one already valid, so a successor with a valid_from later than its insert leaves its parent in force until then, and get_decision_context exposes as_of over MCP. Limits: there is no valid_to, as_of reads validity over the log as it stands and never consults ts, and stale_if fences are stored and never passed by any caller | none"
  scope_enforced: "the decision log | src/coordharness/coord/coord_db.py:11364-11376, :11652-11655, :11300-11314, src/coordharness/coord/mcp_coord_server.py:4423-4442 | each decision stores a validated scope, global or initiative:id or module:key, and get_decision_context filters heads to the scope the caller names by exact match, so a module:A ruling is absent from a module:B read; the per-claim capsule reads decisions WHERE work_id=? for the claimed row. Limits: the scope is optional and reader-chosen, and the session-start capsule (board_context.load_recent_decisions) reads every scope | none"
stack_storage: "sqlite, files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A decision event: a one-line ruling with scope, binds, refs, optional valid_from and stale_if, and an optional supersedes_event_id. Beside it, a memory proposal row offered from a decision marked as a candidate, a fact ledger row, and an accepted-memory note version built from Claude project memory files"
  storage: "coord.db, one SQLite WAL file holding work rows, claims, sessions and the append-only events table where decisions live; knowledge.db holding the facts table, an FTS5 index over project Markdown and the memory_proposals queue; and a content-addressed accepted-memory generation directory under .coordharness"
  retrieval: "Decision heads resolved in Python from the whole events table, filtered by work_id, scope and as_of; a federated knowledge_search over board rows, facts, FTS5 sections, artifacts, accepted-memory atoms and proposals still in proposed, under named byte and hit budgets; no vector arm"
  write: "An agent posts a decision over MCP; at session_closeout, current decisions marked memory_candidate become proposals unless a near-duplicate exists in the accepted-memory mirror. Review, promotion to a fact and accepted-memory builds are library functions with no CLI or MCP caller"
  update_delete: "A decision is superseded by a later decision naming it; two successors of one parent resolve to the higher event id and the loser is reported as a conflict. Nothing deletes an event. Facts are overwritten in place by upsert and superseded with valid_to stamped at record time. A proposal's status changes in place"
  scoping: "One project per coord.db on one machine. Decisions carry global, initiative or module scope, applied when a reader names it; proposals carry project, agent, global or work scope, filtered by source work id in knowledge_search; accepted-memory notes carry a subject plane that no product caller filters on"
  integration: "A stdio MCP server with 37 declared tools, decision, get_decision_context, session_closeout, knowledge_search, facts_query and the proposal reads among them; the coord CLI; byte-identical Claude Code and Codex skill packages; a loopback read-only web board and native macOS and iOS clients"
  background: "None for memory. Proposal production runs inside session_closeout after its blockers pass, and failed writes leave receipts replayed at the next closeout"
  trust: "Decisions have no status but superseded. Proposals have five statuses and only proposed is ever written by a product path; the self-review refusal compares two caller-supplied strings. Accepted-memory notes default to authority_state exact at read, from declarations nothing in the tree writes"
  strengths: "Rulings are append-only events with explicit supersession, validity time and a conflict report for forked chains; proposals carry hashed evidence back to the exact coord.db and event; failed proposal writes are receipted and replayed against current heads so a superseded ruling cannot resurface; public board surfaces never fetch prose columns"
  risks: "The review queue fills and nothing in the product drains it, so the fact ledger has no product writer; unreviewed proposals reach knowledge_search; superseded accepted-memory notes are retrieved because no caller passes a lifecycle filter; stale_if is stored and never read; decision heads, scope and as_of have no test"
---

## 1. Executive Summary

COORD-Harness is a local coordination layer that lets a Claude Code session
and a Codex session work one repository through one SQLite file, with claims,
leases, handoffs and proof-gated completion. Its working memory is the
decision log: an agent posts a ruling as an append-only event that can be
dated with `valid_from`, scoped to a module or initiative, and superseded by a
later ruling, and the next session boots from the current heads. The weakness
is everything downstream of that log. A ruling marked as a memory candidate
becomes a proposal in a review queue that no CLI verb or MCP tool can review,
so the fact ledger the README leads with has no product writer.

The coordination half is the more carefully built half. Completion requires a
declared artifact in Git's index, a verdict from the authoring lane does not
count, and the one human override, `coord sign-off`, reads its answer from the
controlling terminal and refuses when that is not a TTY
(`src/coordharness/coord/cli.py:168-240`). None of that machinery reaches
memory. `review_proposal` refuses only a reviewer string equal to the
proposal's `source_actor` string, and has no caller outside tests
(`src/coordharness/knowledge/memory_proposals.py:343-388`).

The README is candid about the boundary: its maturity table marks facts and
full-text retrieval as Preview and says *"knowledge indexing and
accepted-memory bootstrap remain library workflows"* (`README.md:1090`). The
same row says the MCP server does not create the fact ledger; `build_server`
does, and a test asserts it
(`src/coordharness/coord/mcp_coord_server.py:5168-5171`,
`tests/test_mcp_preflight_fact_store.py:136`).

**Licence.** MIT, and the grant covers an extraction rather than the system it
came from. `tools/extract/manifest.json` lists 112 *"Ported files with private
source paths and edit text omitted"*. The accepted-memory builder consumes a
`coordharness.accepted-memory-generation.v4` source, a G1 acceptance file
whose status must be `PASS_FROZEN_LIVE`, and a declarations file, and nothing
in the tree writes any of the three
(`src/coordharness/knowledge/accepted_memory_r4.py:108-117`, `:575`). A reader
can read that store's reader and cannot produce its input.

## 2. Mental Model

There are four things that look like memory, and only the first is fed by a
path an agent can reach.

**A decision is a ruling with identity.** The `decision` MCP tool takes a
`ruling`, an optional `work_id`, a `scope` of `global`, `initiative:<id>` or
`module:<key>`, `refs`, `binds`, an optional `valid_from` timestamp, optional
`stale_if` fence names, an optional `supersedes_event_id`, and a
`memory_candidate` boolean (`src/coordharness/coord/mcp_coord_server.py:5606-5632`).
It is stored as one `events` row of kind `decision`
(`src/coordharness/coord/coord_db.py:11381-11470`). It stops being believed
when a later decision names it in `supersedes_event_id`, or, at a given
`as_of`, when its own `valid_from` has not yet arrived. It is never deleted.

**A head is computed, not stored.** `_resolve_decision_heads_and_conflicts`
reads every decision, builds the supersession graph, drops closed cycles with a
warning, and walks back from each chain's newest version to the first one
valid at `as_of` (`src/coordharness/coord/coord_db.py:11532-11660`). When two
decisions supersede the same parent, the higher event id wins and the other is
returned under `conflicts` rather than silently dropped (`:11594-11610`). The
boot capsule and the per-claim capsule show heads only; a superseded ruling
listed in a closeout is rendered with `[SUPERSEDED by event N]`
(`src/coordharness/coord/board_context.py:257-297`, `:1565-1600`).

**A proposal is a candidate fact waiting for a reviewer who never comes.**
At `session_closeout`, after its blockers pass, every current head posted by
the closing session family with `memory_candidate=true` is offered to
`memory_proposals` (`src/coordharness/coord/coord_db.py:12196-12220`,
`src/coordharness/knowledge/proposal_producer.py:88-137`). It enters as
`proposed`. The schema allows `accepted`, `rejected`, `parked` and
`superseded` (`src/coordharness/knowledge/memory_proposals.py:17`), and the
only writer of those is `review_proposal`, which nothing in `src`, `scripts`
or `tools` calls.

**A fact and an accepted note are read-side stores.** `facts` is a
supersession-chained ledger with `valid_from` and `valid_to`
(`src/coordharness/knowledge/facts.py:38-63`); its only in-package writer is
`promote_proposal_to_fact`, which requires an accepted proposal and has no
caller (`memory_proposals.py:414-427`). The accepted-memory store is a
generation directory built by `build_generation` from inputs nothing in the
tree produces. Both are searched on every `knowledge_search`.

```mermaid
%% caption: Decisions are the live memory; the proposal queue they feed is never drained by a product path, so the fact ledger behind it stays empty, and accepted memory is filled from outside the tree
flowchart TD
  agent["Agent over MCP:<br/>decision tool"]
  agent --> ev["events row, kind decision<br/>ts, actor, scope,<br/>valid_from, supersedes"]
  ev --> heads{"Head resolution<br/>at as_of"}
  heads -->|"superseded or<br/>not yet valid"| kept["Kept in the log,<br/>not a head"]
  heads --> caps["Boot and claim capsules,<br/>get_decision_context"]
  caps ~~~ mark
  mark["Current head with<br/>memory_candidate=true"]
  mark --> close["session_closeout,<br/>after its blockers"]
  close --> gate{"Near-duplicate in<br/>.agents/accepted-memory?"}
  gate -->|"yes"| drop["Not proposed"]
  gate -->|"no"| prop["memory_proposals<br/>status proposed"]
  prop --> ks["knowledge_search:<br/>proposed rows only"]
  prop --> review["review_proposal:<br/>no CLI or MCP caller"]
  review -.-> facts["facts ledger:<br/>no other writer"]
  facts --> ks
  ks ~~~ ext
  ext["Accepted-memory inputs:<br/>written by nothing<br/>in the tree"]
  ext --> gen["build_generation,<br/>library call only"]
  gen -->|"no lifecycle filter"| ks
```

## 3. Architecture

`coordharness` is a Python package with six console scripts: `coord`,
`coord-mcp`, `coord-board`, `coord-jobs`, `coord-models` and `coord-reaper`
(`pyproject.toml`). Its only runtime dependency is `zstandard` on Python
below 3.14; the MCP server needs the `[mcp]` extra.

Memory lives in two SQLite files and one directory under the project's
`.coordharness` state directory (`src/coordharness/config.py:156-166`).
`coord.db` holds the coordination schema (`src/coordharness/coord/schema.sql`)
and three migrations; decisions are rows in its `events` table
(`schema.sql:118-136`). `knowledge.db` holds `facts`, the FTS5 table
`knowledge_fts` over project Markdown under `docs`, `src`, `tests`, `.agents`,
`.claude`, `AGENTS.md` and `CLAUDE.md`
(`src/coordharness/knowledge/kfts.py:66-78`), and `memory_proposals`. The
accepted-memory store is a directory of immutable generations with
`objects/<sha256>.md`, `note_versions.jsonl`, `atoms.jsonl` and a `CURRENT`
pointer moved under compare-and-swap.

Around the files sit read-only surfaces: a loopback web board, a terminal
board, macOS and iOS clients. The board's public `ContextV1` and `TimelineV1`
documents select only structural columns and never fetch event prose
(`tests/test_board.py:519`, `:681`).

### Deployment and ergonomics

Nothing runs besides the process; no API key is needed to store anything.
`pip install` and `coord demo` seed a synthetic board. The MCP server creates
`coord.db` and the empty fact ledger on start
(`src/coordharness/coord/mcp_coord_server.py:5165-5171`). The FTS index is
built by `kfts.rebuild_index`, which every `knowledge_search` reply names
under `index_refresh` with `automatic: false` (`:4786-4795`). Both databases are
plain SQLite, inspectable with any client. The trust model is one user on one
machine, stated in `SECURITY.md` and `docs/threat-model.md`.

## 4. Essential Implementation Paths

**Decision write.** `decision` (MCP, `mcp_coord_server.py:5606-5632`) →
`_tool_decision` resolves the caller-declared `actor` and `session_id`,
registers the session and calls `post_decision_event`
(`mcp_coord_server.py:3482-3546`). That validates the scope
(`coord_db.py:11364-11376`), refuses a `supersedes_event_id` that is not an
existing decision (`:11419-11434`), builds the payload and calls `post_event`,
which inserts with `ts = db_now(conn)` (`:6926-6931`). There is no CLI verb
for decisions.

**Decision read.** `get_decision_context(work_id, scope, as_of)` returns heads
and conflicts (`mcp_coord_server.py:4423-4442`). The claim capsule reads the
claimed row's decisions and keeps heads only (`coord_db.py:11300-11314`).
The boot capsule's `recent_decisions` reads decisions and other event kinds
across all rows and drops non-head decisions
(`board_context.py:257-297`). The MCP `preflight` tool is a separate
orientation path that does not call `build_capsule`, as the project's own
`docs/context-and-memory.md` §4 states.

**Proposal production.** `session_closeout` (MCP, `:5635-5655`) →
`coord_db.session_closeout` posts the closeout event, ends the session,
replays earlier failure receipts and calls `produce_session_memory_proposals`
(`coord_db.py:12083`, `:12196-12250`). Candidates are current heads from the
session family carrying the exact `memory_candidate` payload
(`proposal_producer.py:81-137`). Scope maps work-bound rulings to `work`,
global to `global`, and module or initiative to `project`, with the original
kept as `authoritative_scope` in provenance (`:140-145`, `:199-209`).

**Dedup gate.** `kfts.find_similar_memory` searches FTS5 rows whose
`source_path` is under `.agents/accepted-memory` and rejects a candidate whose
term coverage reaches 0.5 (`kfts.py:665-711`; `proposal_producer.py:180-196`).
It does not consult `memory_proposals` or `facts`.

**Proposal store.** `propose_memory` normalises, requires an
`evidence_pointer` or provenance, applies the per-thread cap and upserts on
`content_hash` (`memory_proposals.py:194-297`).

**Review and promotion.** `review_proposal` and `promote_proposal_to_fact`
(`memory_proposals.py:343-427`). No caller in the product.

**Federated retrieval.** `knowledge_search` builds `default_context_providers`
and runs `ContextFederator.search` under a named profile's budget
(`mcp_coord_server.py:4636-4700`,
`src/coordharness/knowledge/context_federator.py:1036-1062`).

**Tests.** `tests/knowledge/test_memory_proposal_producer.py` (eligibility,
scope mapping, dedup, failure replay, stale resolution),
`tests/knowledge/test_knowledge_read_surface.py`,
`tests/knowledge/test_accepted_memory_r4.py`,
`tests/test_public_generalization.py:65-87` (self-review refusal).

## 5. Memory Data Model

**Decision payload** (`coord_db.py:11441-11457`): `ruling`, `binds`, `scope`,
`schema_version`, `source`, optional `memory_candidate`
`{schema: coordharness.memory-candidate.v1, kind: fact}`,
`supersedes_event_id`, `valid_from` (float seconds) and `stale_if` (up to 16
strings). The row adds `event_id`, `ts`, `actor`, `session_id`, `work_id`,
`trust` (`agent` or `external` on the public path) and `refs_json`.

**Proposal row** (`memory_proposals.py:21-47`): `kind` in correction,
preference, fact, procedure, context; `confidence` defaulted by kind;
`scope` in project, agent, global, work; `status`; `evidence_pointer`;
`provenance_json`; `source_actor`, `source_thread_id`, `source_work_id`;
`seen_count`; `reviewed_by`, `reviewed_at`, `review_note`. `content_hash` is
UNIQUE over kind, scope, source work id, and lower-cased whitespace-normalised
statement and value (`:110-125`). The producer's provenance carries an
evidence contract hashing the event receipt together with a binding of the
exact `coord.db` file by path, device and inode
(`proposal_producer.py:35-57`, `:148-167`).

**Fact row** (`facts.py:38-63`): `status` in live, superseded, closed, dark,
parked, corrected; `supersedes` and `superseded_by`; `updated_at` as
transaction time; `valid_from` and `valid_to` as validity time. `upsert_fact`
defaults `valid_from` to now and overwrites in place (`:201-259`);
`supersede` stamps `valid_to` with the moment it runs (`:262-298`).

**Accepted-memory note version** (`accepted_memory_r4.py:563-640`): logical
path under `claude-project-memory/`, `subject_plane` in product, harness,
infrastructure, shared; `authority_state` exact or quarantined_unknown;
`lifecycle` in current, historical, superseded, quarantined; `boot_eligible`;
and a `version_id` hashing content with its predecessor.

## 6. Retrieval Mechanics

Decisions are not ranked; heads are listed newest first and filtered by
`work_id`, `scope` and `as_of` when the caller names them
(`coord_db.py:11652-11658`). Head resolution reads every decision in the
database on every call (`:11547-11550`), which is linear in the log.

`knowledge_search` is lexical. Each provider scores its own hits; `kfts` and
`facts` share the tokenisation in `query_scoring.py`. The federator
deduplicates and cuts to the profile's hit and byte budget
(`context_federator.py:158-161`), from
`orient` at 6 hits and 5,000 bytes to `forensic` at 40 and 40,000, the last
refused without `manual=true`. Hits are pointers and snippets; full text
comes from `read_note`.

Three provider behaviours decide what an agent sees:

- **Proposals are retrieved before review.** `MemoryProposalProvider` selects
  `WHERE status=?` with `proposed`, so an unreviewed candidate matching the
  query is a hit, labelled `memory_proposal`, and nothing else in the queue is
  (`context_federator.py:745-756`, `:891-903`).
- **Facts exclude superseded and corrected rows by default**
  (`facts.py:494-500`), over a table no product path writes.
- **Accepted memory filters on authority only.** The provider's default keeps
  `authority_state` exact, and leaves `subject_planes` and `lifecycles` unset
  unless given (`context_federator.py:571-592`, `:528-542`).
  `default_context_providers` forwards both as `None`, and `knowledge_search`
  never passes them, so historical and superseded notes are returned, with
  current ones scored 8 points higher (`:1041-1058`,
  `mcp_coord_server.py:4697`).

## 7. Write Mechanics

Decisions are written on the hot path by an explicit tool call, synchronously,
one insert; a decision is a head as soon as the call returns unless its
`valid_from` is in the future. No model extracts anything.

Proposals are written at `session_closeout`, after the closeout fence, and only
for rulings the agent marked; unmarked decisions, notes, heartbeats and
summaries never become proposals
(`tests/knowledge/test_memory_proposal_producer.py:154-171`). A re-proposal of
the same content hash increments `seen_count` and leaves `status`,
`reviewed_by` and `statement` untouched (`memory_proposals.py:254-271`). That
is the shape of a value-keyed rejection record, and section 9 says why it is
not one. A failed write leaves a typed `memory_proposal_failure` receipt in
`coord.db`; the next closeout replays it, first recomputing heads so a ruling
superseded meanwhile resolves as stale (`coord_db.py:11729-11778`, `:11822-11969`,
`test_memory_proposal_producer.py:268-318`).

The per-thread cap compares `created_at`, written as
`%Y-%m-%dT%H:%M:%SZ`, against SQLite's `datetime('now','-1 day')`, which
renders with a space (`memory_proposals.py:51`, `:244-248`). Every row dated
on the cutoff's calendar day therefore counts, so the window is between 24 and
48 hours, not 24. No test exercises the cap.

### Operational cost

Nothing calls a model. A decision is one insert; reading heads re-reads every
decision event. Closeout runs one FTS query per candidate. Nothing rewrites a
store in the background. Injection is bounded by the capsule's
`MAX_CAPSULE_BYTES = 6_144` and the profile budgets.

## 8. Agent Integration

The MCP server declares 37 tools, 36 exposed by default
(`mcp_coord_server.py:64-71`). Memory-relevant ones: `decision`,
`get_decision_context`, `session_closeout`, `knowledge_search`, `read_note`,
`facts_lookup`, `facts_query`, `knowledge_index_status`,
`memory_proposals_list` and `memory_proposals_get`. No tool reviews, accepts,
rejects or promotes a proposal, and none writes a fact.

Writer calls must pass `actor` and `session_id`; the server refuses to treat
its own environment as caller identity, and refuses a session id whose prefix
names another lane (`mcp_coord_server.py:658-700`). The actor is still a name
the caller declares. Byte-identical skill packages under
`.agents/skills` and `.claude/skills` tell a client to run `coord preflight`
first, and `.claude/commands/coord-close.md` ships a close-out command; they
were read as data.

## 9. Reliability, Safety, and Trust

**The review gate is a string comparison with no door.** The README's claim
that proposals *"cannot be accepted by their own author"* (`README.md:191`)
holds inside `review_proposal`: it refuses when `reviewer.lower()` equals the
stored `source_actor` (`memory_proposals.py:367-371`). Both are names a caller
supplies, and the test that proves the refusal accepts the same proposal under
`reviewer="reviewer-b"` in its next call
(`tests/test_public_generalization.py:65-87`). In the product the question
does not arise, because no surface calls the function.

**`human_review` — withheld.** The rubric asks for a state an actor the
producer cannot be resolves. The queue state exists and fills; the resolving
verb is a library call taking a free-text reviewer, with no CLI, MCP, board or
native-client route. The terminal-bound `coord sign-off` is the shape this
mark asks for, and it is spent on work review, not memory.

**`trust_state` — withheld, three near-misses.** Proposals carry five
statuses, and retrieval keeps only `proposed`, but no product path writes any
other. Facts carry six statuses and search excludes two, over a table nothing
in the product writes. Accepted-memory notes carry `quarantined_unknown`,
which the default read filters out (`context_federator.py:571-592`), but the
declarations that set it are produced by nothing in the tree. Decisions have
supersession and nothing else; `stale_if` would withhold a ruling while a
named fence is active, and no caller passes a fence
(`coord_db.py:11644`, `:11697-11706`).

**`tombstone` — withheld.** Because the upsert never touches `status`, a
rejected proposal proposed again stays rejected and counts the repeat. The key
includes `scope` and `source_work_id`, so the same ruling closed out from
another work row hashes differently and enters as `proposed`. The dedup gate
consults the accepted-memory mirror, not rejected proposals. And no product
path rejects anything.

**`negative_eval` — withheld.**
`test_federator_filters_accepted_memory_before_ranking_and_preserves_compact_metadata`
seeds two notes, retrieves one, and asserts the `harness`-plane `historical`
note is not returned (`tests/knowledge/test_accepted_memory_r4.py:227-254`).
It is a well-formed negative assertion against a configuration no product
caller builds: `knowledge_search` passes no planes or lifecycles, so the note
the test excludes would be returned. The board's prose-redaction tests guard a
projection, and the producer's stale-resolution test guards a write.

**Correction paths do not meet.** Superseding a decision does not touch a
proposal made from it once written; only a failed write's replay re-checks
heads. Superseding a fact does not touch the proposal it came from. The
accepted-memory store is rebuilt from external inputs, not from either.

**Concurrency.** Decisions are single inserts in WAL mode. The
accepted-memory pointer moves under a lock and an `expected_current`
compare-and-swap. Proposal upserts rely on the UNIQUE constraint.

**Privacy.** Decision rulings are prose in `events.title` and the payload. The
public board documents never select those columns. Nothing deletes a decision,
so a ruling posted with a secret in it stays in `coord.db`.

## 10. Tests, Evals, and Benchmarks

I ran nothing from the repository. The tree commits 216 Python test files with
1,935 test functions; the share touching memory is small.

Covered: proposal production end to end against real `coord.db` and
`knowledge.db` files, including scope mapping, unmarked decisions, blocked and
empty closeouts, dedup rejection, failure receipts and replay, and stale
resolution of a superseded ruling (`tests/knowledge/test_memory_proposal_producer.py`).
The read surface is covered with a byte fingerprint asserting reads write
nothing, hostile filter inputs, and limit bounds
(`tests/knowledge/test_knowledge_read_surface.py`). Accepted-memory builds,
atomisation, CAS publish and rollback are the best-covered module
(`tests/knowledge/test_accepted_memory_r4.py`).

Not covered: head resolution, `valid_from`, `as_of`, scope filtering,
conflict reporting and `get_decision_context` have no test; decisions enter
the suite only as fixtures for the producer. The proposal cap has no test.
`current_value`, `supersession_chain` and the fact conflict resolver are
named by no test, which the project's own `docs/context-and-memory.md` §6
states. No benchmark harness, retrieval-quality eval or paper citation is
committed; the searches are in the appendix.

## 11. For Your Own Build

### Steal

- **Make a ruling an event and supersession a pointer.** The old ruling stays
  readable, the head is computed, and a fork is reported as a conflict with
  both ids rather than resolved silently.
- **Put validity time on the ruling, not the row.** A successor recorded now
  with a future `valid_from` leaves its parent in force until then, with no
  scheduled job.
- **Bind a proposal's evidence to the exact source database and event.** Hash
  the event receipt with the file's path, device and inode, so a proposal
  copied to another project cannot cite the wrong `coord.db`.
- **Receipt a failed memory write and replay it against current heads.** The
  replay cannot resurrect a ruling superseded since the failure.
- **Never fetch the prose columns on a public read.** Selecting four columns
  and serving three is harder to regress than selecting all and dropping some.

### Avoid

- **A review queue whose reviewer is a library function.** If no surface a
  person uses can drain it, the queue is a log of what the agent wanted
  remembered, and the store behind it stays empty.
- **A self-review check that compares two caller-supplied names.** It stops a
  slip, not a decision.
- **Optional read filters that every caller omits.** A lifecycle filter that
  only a test sets is a test of a configuration nobody runs.
- **Surfacing unreviewed candidates in the same search as reviewed memory.**
  A label in metadata is weaker than not serving them.
- **Lexicographic time windows across two timestamp formats.**

### Fit

Adopt this for what it is: a coordination harness for two or more coding
agents on one machine, with a decision log that is the useful memory. A team
that wants agents to agree on rulings, see which superseded which, and date a
change of policy gets that at this commit over MCP. A team that wants reviewed,
correctable facts gets a schema, a queue and a reader, and would have to write
the reviewer surface and the fact writer itself. Anyone who needs multiple
users or a hosted deployment is outside the stated trust model.

## 12. Open Questions

- Is a reviewer surface for `memory_proposals` planned for the CLI or the
  native clients, and would it be terminal-bound like `coord sign-off`?
- What produces the accepted-memory v4 source generation, the G1 acceptance
  file and the declarations in the private source, and will any of it be
  published?
- Should `knowledge_search` pass `lifecycles={"current"}` to the
  accepted-memory provider, and should it serve `proposed` rows at all?
- Is `stale_if` meant to be read by the capsule or by `get_decision_context`,
  and who names the fences?
- Should the README row stating that the MCP server does not create the fact
  ledger follow `build_server`, which does?

## Appendix: File Index

- **Storage/schema:** `src/coordharness/coord/schema.sql`,
  `src/coordharness/coord/migrations/`, `src/coordharness/knowledge/facts.py`,
  `src/coordharness/knowledge/memory_proposals.py`,
  `src/coordharness/knowledge/accepted_memory_r4.py`.
- **Write path:** `src/coordharness/coord/coord_db.py`
  (`post_decision_event`, `post_event`, `session_closeout`,
  `_record_memory_proposal_failures`),
  `src/coordharness/knowledge/proposal_producer.py`.
- **Retrieval:** `coord_db.py` (`_resolve_decision_heads_and_conflicts`),
  `src/coordharness/knowledge/context_federator.py`,
  `src/coordharness/knowledge/kfts.py`,
  `src/coordharness/knowledge/read_surface.py`.
- **Context assembly:** `src/coordharness/coord/board_context.py`,
  `coord_db.py` (claim capsule).
- **MCP/CLI:** `src/coordharness/coord/mcp_coord_server.py`,
  `src/coordharness/coord/cli.py`.
- **Tests:** `tests/knowledge/`, `tests/test_public_generalization.py`,
  `tests/test_mcp_preflight_fact_store.py`, `tests/test_board.py`.

### Recorded searches

Run with `git grep` from the tree root at the pinned revision. Each absence
was paired with a control that matches.

- `git grep -n -E 'review_proposal\(|promote_proposal_to_fact\(' -- src scripts tools` — the two definitions only; control `git grep -n -E 'propose_memory\(' -- src` matches `proposal_producer.py:211`.
- `git grep -n -E 'upsert_fact\(|facts\.supersede\(' -- src scripts tools` — the definition and `memory_proposals.py:427`, inside the uncalled promotion.
- `git grep -n -E 'build_generation\(|publish_current\(|rollback_current\(' -- src scripts tools` — definitions and `rollback_current`'s internal call only.
- `git grep -n -E 'accepted-memory-generation\.v4|PASS_FROZEN_LIVE' -- src scripts tools` — the two validators in `accepted_memory_r4.py`; no writer.
- `git grep -n -E 'accepted_memory_(lifecycles|subject_planes)=' -- src scripts tools` — no match; control `git grep -n -E 'accepted_memory_store' -- src` matches `context_federator.py:1041`.
- `git grep -n -E 'stale_fences=' -- src` — three internal forwards in `coord_db.py`; no caller supplies a fence.
- `git grep -n -i -E '(UPDATE|DELETE FROM)[[:space:]]+events' -- src scripts tools` — no match; control `git grep -c -i -E 'INSERT INTO events' -- src/coordharness/coord/coord_db.py` — 33.
- `git grep -n -E 'get_decision_context|resolve_decision_heads|valid_from|stale_if' -- tests`, excluding `tests/usage` and `tests/lints` — no match; control `git grep -c 'post_decision_event' -- tests` — 3, in the producer test.
- `git grep -n -E 'proposal cap|5/24h' -- tests` — no match.
- `git grep -n -i -E 'renamed|formerly|previously known' -- README.md CHANGELOG.md` — no match.
- `git grep -n -i -E 'arxiv|bibtex|doi\.org|locomo|longmemeval' -- .` — no match; `git ls-files | grep -i -E 'bench|eval|CITATION'` — `docs/assets/context-retrieval.svg` and `tests/test_prose_citations.py`, neither a benchmark; control `git grep -c -i 'mermaid' -- README.md` — 5.

## History

**2026-12-10** — [`1d8512b022fa9d7a87225a90541a69b570e36f02`](https://github.com/0marm0/COORD-Harness/commit/1d8512b022fa9d7a87225a90541a69b570e36f02) — first report, at the usage-reconciliation fix merged as #9, dated 26 October 2026. Three marks, `audit_log`, `bitemporal` and `scope_enforced`, all on the decision log; `human_review`, `trust_state`, `tombstone` and `negative_eval` withheld with reasons in [section 9](#9-reliability-safety-and-trust). Screened before reading: four auto-run surfaces (`.claude-plugin/`, `.codex/config.toml`, `.devcontainer/devcontainer.json`, `.mcp.json`), read as data. Read only with `git grep` and `sed`; nothing installed, built or run. One `sqlite3` comparison of two literal strings checked the cap's timestamp formats.
