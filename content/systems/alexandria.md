---
title: "Alexandria"
eyebrow: "A coding-agent memory server where every change is journaled and every read carries one partition predicate"
description: "An AGPL Rust MCP memory server on embedded SurrealDB: agents store facts into owned partitions, every change is journaled, and model rewrites await owner approval."
root: ../..
page_kind: system
source_name: "cebarks/alexandria"
source_url: https://github.com/cebarks/alexandria
archive_name: "cebarks--alexandria"
revision: 074b8fa087961a3b5baa069027b8bf77f4c50a5f
revision_url: https://github.com/cebarks/alexandria/commit/074b8fa087961a3b5baa069027b8bf77f4c50a5f
analyzed_at: 2026-12-03
licence: "AGPL-3.0-or-later in LICENSE and Cargo.toml, with an appended exception for linking SurrealDB, which it describes as BSL 1.1"
size: "157,482 lines of Rust: the storage crate 60,712, the MCP server and web UI 62,540, the binary 16,908, the embedding pipeline 10,230, the engine 6,745 and two tools 347; 903 lines of SurrealQL in 17 migrations; 8,502 lines of TypeScript, Python and shell in the client companions"
activity: "215 commits dated 14 August to 25 November 2026, 138 under the maintainer's account, 71 under a second account and the rest from two others and Dependabot; the GitHub repository was created on 17 August; workspace version 0.2.0"
tests: "1,453 Rust test attributes (24 marked ignore), 141 TypeScript cases in the pi companion and 119 Python test functions; CI runs the workspace under two feature sets, the companions, two scorers and a container smoke test; none run here"
capabilities: "scope_enforced, audit_log, human_review, negative_eval"
capability_evidence:
  scope_enforced: "facts — `workspace`, `scope` and `project` on each row, from the account behind the credential | crates/alexandria-storage/src/repos/scope.rs:53-118, crates/alexandria-storage/src/repos/scoped_memory.rs:33, :294-327, crates/alexandria-storage/src/access.rs:729-757, crates/alexandria-mcp/src/scope_service.rs:362-406 | the account comes from the bearer token or the stdio identity; a read resolves to Personal, one owned project, both, or every owned project, and one conjunct with the live predicate is spliced into the kNN statement itself, so the nearest rows are the nearest eligible rows; Unassigned is readable only by an explicit review selection | crates/alexandria-storage/tests/scoped_retrieval_test.rs:390-427, :433-480, :610-643. Limits: any agent token of an account may name any of its projects or ask for all of them; the boundary is the storage API, since the schema notes that an embedded root session ignores SurrealDB PERMISSIONS"
  audit_log: "`semantic_operation` and `semantic_snapshot` | crates/alexandria-storage/src/schema/v009_accounts_scopes.surql:261-393, crates/alexandria-storage/src/repos/mutation_repo.rs:3198-3206, crates/alexandria-mcp/src/server.rs:2207-2230, :2950-2983 | every store, import, update, delete, scope move, collapse, appraisal, refinement application and revert writes one journal row with actor, presenting credential, expected and actual effects, and pre- and postimage snapshots holding the full text, in the same transaction as the change | crates/alexandria-mcp/tests/journaled_writers_test.rs:550-626, :875-949, :1145-1199. Limits: append-only by code, not by the database; the row is finished by an UPDATE inside its own transaction, and a revert sets `reverted_by` on the original once; heat and access writes are not journaled"
  human_review: "refinement proposals from a configured model, and scope proposals from the agent | crates/alexandria-storage/src/schema/v011_refinement.surql:32-36, :51-72, crates/alexandria-storage/src/schema/v009_accounts_scopes.surql:235-255, crates/alexandria-mcp/src/debug/refinement.rs:570-577, :640-679, crates/alexandria-mcp/src/debug/collections.rs:700-740, crates/alexandria-mcp/src/debug/web.rs:483-491, crates/alexandria-mcp/src/auth/service.rs:100-124 | a model's rewrite, consolidation, split, supersession or noise verdict lands as a pending proposal and changes no memory until the owner approves its exact revision through a cookie-and-CSRF browser session that an agent token cannot open; the agent's propose_memory_scope moves nothing until the owner decides; the seventeen MCP tools hold no approve verb | crates/alexandria-mcp/tests/refinement_authority_test.rs:207-216, :471-515, crates/alexandria-mcp/src/debug/collections.rs:2598-2660. Limits: the agent's own store_memory, update_memory and delete_memory take effect at once; refinement is off until an operator configures a route and the owner consents; an owner may hand approval to a second model when the operator's ceiling allows it"
  negative_eval: "kNN retrieval — another account, an unselected project, deleted and quarantined rows | crates/alexandria-storage/tests/scoped_retrieval_test.rs:390-427, :433-480, :572-607, :610-643 | each case seeds the excluded rows closer to the query than the eligible ones and requires the read to return exactly the eligible ids, under both the indexed and the exact scan | the same file. Limits: the cases call the storage seam, not the MCP tool; the floor, activation and recall's cluster pass are covered by other tests"
stack_storage: "kv"
stack_retrieval: "vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A fact: text with tags, a writer-set confidence, one embedding, an owner account, workspace and partition (Personal, one project, or Unassigned), a semantic revision, and visibility as deleted or quarantined"
  storage: "Embedded SurrealDB 4.0.1 on SurrealKV: facts, raw documents, heat rows, clusters and centroids, graph edges, sessions, reminders, accounts and credentials, the semantic journal with snapshots, classification and refinement proposals, and a maintenance log"
  retrieval: "Cosine kNN over local MiniLM or Granite embeddings with the partition and live predicates inside the statement, exact re-rank and a similarity floor; recall ranks cluster centroids first, then members of one cluster; heat is recorded but does not rank"
  write: "The agent calls store_memory or import_document with a target partition; a hosted call naming none is refused before embedding; the fact, its heat, provenance, cluster membership, centroid, session link and journal row commit in one transaction; no model call"
  update_delete: "update_memory rewrites the fact in place and keeps the old text as a hidden snapshot linked by derived_from; delete_memory sets deleted; both journal pre- and postimages; no path erases a fact or its journal snapshots"
  scoping: "One workspace per account; Personal, project and Unassigned partitions; the account from the credential, the partition from the request, and one conjunct in every scoped read; Unassigned reaches only a review listing"
  integration: "Seventeen MCP tools over HTTP with bearer tokens or over stdio as a trusted local owner; a signed-in web UI for review, history and settings; a Claude Code skill and recall hook, a pi companion and a Hermes provider, none of which writes automatically"
  background: "HTTP mode runs heat sweep, cluster split and merge, byte-identical collapse and cold-memory confidence demotion per partition; an opt-in refinement worker sends selected memories to a configured model and stores proposals"
  trust: "Writes by the agent are live at once; a model's proposed changes wait for the owner or for a second model the owner chose; quarantine hides a memory from every read; confidence is stored and demoted but read by no retrieval path"
  strengths: "One partition predicate built in one place and placed inside the kNN statement; a transactional journal with full pre- and postimages for every semantic change; a review gate on model rewrites that the agent's credential cannot reach"
  risks: "Agent writes are never reviewed; any token of an account reads all its projects; journal snapshots keep deleted text indefinitely; an administrator can reset an owner's credentials and sign in as them; the embedded engine is under the BSL"
---

## 1. Executive Summary

Alexandria is an agent memory server written in Rust: one process over an
embedded SurrealDB store, serving seventeen MCP tools over HTTP or stdio, with a
signed-in web UI and client companions for Claude Code, pi and Hermes. An agent
stores a fact into a named partition of its owner's workspace, and retrieval is
cosine kNN over local embeddings. No model is called on the write or read path.

Notable: the partition is enforced in one place. A single `WHERE` conjunct is
built from the caller's resolved partitions and spliced into the kNN statement
itself (`crates/alexandria-storage/src/repos/scope.rs:100-106`,
`crates/alexandria-storage/src/repos/scoped_memory.rs:319-327`). Every semantic
change commits a journal row with full before and after snapshots in its own
transaction. Rewrites a configured model proposes wait for the owner's browser
session.

Weak: what the agent itself stores, edits or deletes is never reviewed. Any
token of an account can read every project of that account. The journal keeps a
deleted memory's text with no path to erase it. The heat model is recorded on
every read and ranks nothing.

Four marks are present and three are withheld
([section 9](#9-reliability-safety-and-trust)).

**Licence.** `LICENSE` is the AGPL-3.0 text followed by a *Linking Exception for
SurrealDB*, which lets a combined work with SurrealDB, *licensed under the
Business Source License 1.1*, be distributed *under terms of your choice*
provided the BSL is honoured for SurrealDB (`LICENSE:663-680`). Every build
embeds that engine (`Cargo.toml:46`), so the program that runs is not wholly
under the copyleft the README presents as closing the network-service loophole
(`README.md:672-675`). No copyright holder is named anywhere in the tree; the
exception is granted by *the copyright holders of Alexandria*, unnamed. No rider
against analysis was found in `LICENSE`, `README.md`, `AGENTS.md`, `CLAUDE.md` or
`docs/`. There is no `SECURITY.md`.

## 2. Mental Model

A memory is a fact: a string the agent chose to keep, with tags, an embedding
and a confidence the writer sets. It belongs to one account's workspace and to
exactly one partition — Personal, one project, or Unassigned
(`crates/alexandria-storage/src/schema/v009_accounts_scopes.surql:403-412`). It
is believed from the moment it is stored. There is no candidate state, no
validity interval and no supersession status on the row.

It stops being retrievable in two ways. `deleted` hides it, and is what
`delete_memory` and a duplicate collapse set. `quarantined_at` hides it from
every live read while the owner can inspect it, and its only production writer
is an approved refinement that judged the fact noise
(`crates/alexandria-storage/src/repos/refinement_repo/application.rs:550-556`).
An edit keeps the fact's identity, rewrites its text, and stores the old text as
a hidden copy linked by `derived_from`.

Change that does not come from the agent waits. A configured model's proposal
to rewrite, consolidate, split, supersede or quarantine is a pending row, and so
is the agent's own proposal to move a fact between partitions. The owner decides
both in the web UI.

```mermaid
%% caption: agent writes are admitted, targeted and journaled in one transaction and are live at once; reads splice one partition predicate into the kNN; model rewrites and scope moves wait for the owner
flowchart TD
    AG["Agent MCP call<br/>bearer or stdio"] --> TGT{"write target<br/>named?"}
    TGT -- "hosted, none" --> REF["refused before<br/>embedding"]
    TGT -- "yes" --> TX["one transaction:<br/>fact, cluster, journal"]
    TX --> PART["live fact in Personal<br/>or one project"]
    TX --> JR["semantic_operation<br/>pre and postimages"]
    AG --> SEL["read selection:<br/>auto, project, assigned"]
    SEL --> KNN["kNN with partition<br/>conjunct and LIVE"]
    PART --> KNN
    KNN --> RANK["exact cosine<br/>and floor"]
    RANK --> CTX["agent context"]
    WK["refinement model<br/>if configured"] --> PEND["proposal pending"]
    AG --> PROP["propose_memory_scope"]
    PROP --> PEND
    PEND --> OWN{"owner browser<br/>session decides"}
    OWN -- "approve" --> TX
    OWN -- "dismiss" --> DIS["dismissed"]
    PEND --> SEC["second model, if<br/>owner opted in"]
    SEC --> TX
```

## 3. Architecture

Five crates. `alexandria-storage` owns the SurrealDB connection, the seventeen
migrations, the repositories and the access layer that turns a credential into
an owner and a read selection into partitions. `alexandria-engine` holds the
clock-free algorithms: clustering, heat, recall, import chunking, dreaming rules
and refinement validation. `alexandria-pipeline` wraps the embedding providers,
MiniLM through Candle by default and Granite through Burn as an opt-in.
`alexandria-mcp` joins engine to storage: the tool handlers, the journaled apply
service, the refinement worker and the web UI. `alexandria` is the binary, its
configuration, the dreaming scheduler and the maintenance commands.

### Deployment and ergonomics

One binary. With `transport = "http"` it serves `/mcp` behind bearer tokens and
`/debug` behind account sessions, runs the dreaming scheduler, and, if
refinement is configured, the refinement worker
(`crates/alexandria/src/main.rs:555-560`, `crates/alexandria/src/dreaming.rs:1-9`).
Over stdio it serves one trusted local owner with no scheduler. SurrealKV is
single-writer, so `dream`, `bench-retrieval` and the in-place re-embedding need
the server stopped (`README.md:90-92`). A first account is created by the
`bootstrap-owner` command, since enrollment is by invitation only
(`crates/alexandria/src/main.rs:43-53`). The first run downloads the MiniLM
weights from Hugging Face; a Containerfile ships an Alpine image.

## 4. Essential Implementation Paths

- **Admit.** `admit_write_target` refuses a hosted write that names no target
  before anything is authorized or embedded; a trusted local caller defaults to
  Personal (`crates/alexandria-mcp/src/server.rs:1809-1843`,
  `crates/alexandria-mcp/src/scope_service.rs:305-340`).
- **Store.** `store_journaled` chooses a cluster, then commits the fact, heat,
  provenance, cluster membership, centroid, session link and journal row as one
  change set (`crates/alexandria-mcp/src/server.rs:2568-2696`,
  `crates/alexandria-mcp/src/mutation.rs:1-37`).
- **Retrieve.** `retrieve_core` embeds the query, asks `ScopedMemoryRepo::nearest`
  for `limit` plus slack, re-ranks by exact cosine and drops rows under the floor
  (`crates/alexandria-mcp/src/server.rs:3448-3546`).
- **Predicate.** `ScopeFilter::conjunct` and the `LIVE` constant are the one
  spelling of which rows a read may see
  (`crates/alexandria-storage/src/repos/scope.rs:93-118`,
  `crates/alexandria-storage/src/repos/scoped_memory.rs:33`).
- **Update and delete.** Both build a plan with an expected revision and commit
  it through the apply service (`crates/alexandria-mcp/src/server.rs:2891-2983`,
  `:2207-2230`).
- **Journal.** `CREATE_OPERATION_SQL` and `FINISH_OPERATION_SQL`, and the
  snapshot writer beside them (`crates/alexandria-storage/src/repos/mutation_repo.rs:3198-3206`,
  `:3359`).
- **Review.** `approve`, `dismiss`, `defer` and `revert` on refinement
  proposals, and `decide` on scope proposals, all take a `BrowserSession`
  (`crates/alexandria-mcp/src/debug/refinement.rs:570-604`,
  `crates/alexandria-mcp/src/debug/collections.rs:700-705`).

## 5. Memory Data Model

`fact` carries `content`, `confidence` (default 0.5), `embedding`, `tags`,
`created_at`, `metadata` and `deleted`
(`crates/alexandria-storage/src/schema/v001_initial.surql:11-18`), plus
`quarantined_at` (`v008_dreaming.surql:22`) and the ownership columns `account`,
`workspace`, `scope`, `project` and `semantic_revision` (`v009_accounts_scopes.surql:403-412`).
The ownership columns are optional so that pre-v009 rows load; an unowned row
matches no scoped reader, and the ownership migration assigns such rows to
Unassigned (`crates/alexandria-storage/src/ownership_migration/snapshot.rs:150-157`).

Around the fact: `raw` documents linked by `extracted_from`, `heat_state` with
heat, stability and access counts, `cluster` with a centroid and three revision
guards, `memory_edge` between facts, sessions, reminders, accounts, one
workspace per account, projects and their aliases, and credentials of kind
browser, agent, invite or recovery (`v009_accounts_scopes.surql:62-196`).

The journal is two tables. `semantic_operation` holds the workspace, the acting
account, the presenting credential, one of twelve kinds, an operation key unique
per workspace, a request fingerprint, expected and actual effects, the affected
partitions and ids, pre- and postimage references with digests, and revert links
(`v009_accounts_scopes.surql:261-298`). `semantic_snapshot` holds a fact's full
text, tags, confidence, partition, visibility, embedding and relations, or the
equivalent for an edge, cluster or reminder (`:300-393`).

## 6. Retrieval Mechanics

`retrieve_memories` resolves a selection — `auto` is Personal plus a named
project, `assigned` is Personal plus every owned project, never Unassigned
(`crates/alexandria-mcp/src/scope_service.rs:362-406`,
`crates/alexandria-storage/src/access.rs:729-757`). The kNN statement is
`SELECT * FROM fact WHERE {LIVE} AND {conjunct} AND embedding <|k,…|> $q`,
indexed through HNSW when boot defined the index and exact otherwise
(`crates/alexandria-storage/src/repos/scoped_memory.rs:319-327`). The result is
re-ranked by cosine alone (`crates/alexandria-engine/src/search.rs:21-36`) and
cut at `retrieve_min_similarity`. A `session_id` narrows the candidates to that
session's rows inside the same partitions.

`recall` ranks the caller's clusters by centroid, returns representatives and a
handle, and a second call ranks the members of one cluster
(`crates/alexandria-mcp/src/server.rs:1853-1950`). Both reads record an access
on the returned rows and warm their graph neighbours' heat. Heat ranks nothing,
which the README states (`README.md:8`), and neither does `confidence`:
`retrieve_core` never reads it (recorded search below).

## 7. Write Mechanics

The agent decides what to store, through tool descriptions that ask it to store
proactively (`crates/alexandria-mcp/src/server.rs:363-365`). None of the client
integrations writes on its own; the Claude extraction hook is a no-op that warns
(`contrib/claude/hooks/alexandria-extract.sh:2-12`), and the Hermes provider
carries an extraction module that only its tests call.

A store is synchronous. The text is embedded on the request path, a cluster is
chosen against `cluster_join_threshold`, and the change set commits in one
transaction with up to three preparations when a centroid moved underneath
(`crates/alexandria-mcp/src/mutation.rs:30-37`). The fact is retrievable as soon
as the call returns. An update re-embeds when the text changed and revectors the
fact's cluster in the same commit (`crates/alexandria-mcp/src/server.rs:2966-2975`).

### Operational cost

One local embedding per store and per query; no model call. In HTTP mode the
dreaming scheduler runs five jobs on separate cadences, each capped in rows per
pass and rotated fairly across partitions. Cluster split and merge refuse owned
data and run only over legacy rows (`README.md:102`). Collapse soft-deletes
byte-identical duplicates and appraisal lowers a cold, never-retrieved fact's
confidence to 0.2; both journal their changes
(`crates/alexandria/src/dreaming.rs:768`, `:857`,
`crates/alexandria-engine/src/dreaming/appraise.rs:24`). Nothing rewrites the
whole store.

## 8. Agent Integration

Seventeen tools: store, retrieve, recall, update, import and delete; three
session tools; four reminder tools; and `resolve_project`, `list_projects`,
`list_unassigned_memories` and `propose_memory_scope`
(`crates/alexandria-mcp/src/server.rs:352-876`). The server's `initialize`
instructions tell the agent when to read and write (`:878-894`). Over HTTP each
call carries an agent bearer token; the credential table separates agent tokens
from browser sessions, so one cannot be presented as the other
(`crates/alexandria-mcp/src/auth/service.rs:100-124`).

Reminders are prospective memory: due-ness is evaluated when a client calls
`check_reminders`, and read paths carry a due summary. The pi companion recalls
before each prompt; the Claude Code hook recalls from Personal unless a project
id is configured.

## 9. Reliability, Safety, and Trust

### One predicate, inside the scan

`ScopeFilter` is built from the resolved partitions, selects nothing when none
resolved, and names a project by id so `scope = 'project'` cannot read a
sibling project (`crates/alexandria-storage/src/repos/scope.rs:53-118`). It sits
inside the kNN statement, not after it, so a caller with few rows is not starved
by another account's closer vectors. The schema states why the boundary is code:
an embedded root session ignores SurrealDB `PERMISSIONS`
(`v009_accounts_scopes.surql:36-40`).

### What waits and what does not

The gate covers changes the agent did not write. A refinement proposal binds the
consent and approval mode it was made under; approval applies exactly the
displayed revision, and the routes take a browser session
(`crates/alexandria-mcp/src/debug/refinement.rs:640-679`). The agent's own
`store_memory`, `update_memory` and `delete_memory` take effect at once, so
memory content an agent writes is never reviewed. `delete_memory` refuses an
Unassigned row, which only the owner's page may delete
(`crates/alexandria-mcp/src/server.rs:2194-2201`).

When the operator allows automatic approval and the owner selects
`secondary_llm`, a second model call may approve the exact candidate, except
contradictions (`crates/alexandria-mcp/src/refinement/worker.rs:801-830`,
`crates/alexandria-engine/src/refinement/policy.rs:313-317`). The `alexandria
refinement approval secondary-llm` command sets that preference from a shell on
the host.

### Reach inside an account

One workspace per account, and every agent token of the account may name any of
its projects or ask for `assigned`. `list_unassigned_memories` hands Unassigned
text to the agent, though no recall reaches it. An administrator can issue a
recovery link for another account and sign in as that owner, and
`admin_recovery_log` records the issuance (`README.md:250-252`).

### Nothing is erased

Deletion sets a flag, and each journal row keeps the deleted text in its
preimage. No statement in the tree deletes a fact, a snapshot or a journal row.

### Marks

- **`scope_enforced`** — present. Account from the credential, partitions from
  the request, one conjunct inside the kNN; the limit is that partitions divide
  one owner's data, and every token of the owner reaches all of them.
- **`audit_log`** — present. `semantic_operation` with snapshots, written in the
  change's own transaction by every semantic writer and never deleted;
  append-only by code rather than by the database.
- **`human_review`** — present. Model-proposed rewrites and agent-proposed scope
  moves wait for the owner's browser session, which the agent's token cannot
  open and no tool approves. It does not cover the agent's own writes.
- **`negative_eval`** — present. Populated kNN cases require another account's,
  an unselected project's, and hidden rows to stay out, with closer vectors.
- **`trust_state`** — withheld. Visibility is live, deleted or quarantined, and
  quarantine marks noise rather than doubt; no state says a stored fact is
  unverified, and `confidence` is a float no read consults.
- **`bitemporal`** — withheld. `created_at` and the journal's `committed_at` are
  record times; nothing holds when a fact was true.
- **`tombstone`** — withheld. A deleted fact's text stored again is a new live
  row; collapse matches live duplicates only.

## 10. Tests, Evals, and Benchmarks

The tree carries 1,453 Rust test attributes, 24 of them `#[ignore]`; the
suites cited below run against an in-memory embedded SurrealDB. CI runs formatting, clippy, the
workspace under two feature sets, CPU-only tests, the companions' suites, two
Python scorers, `cargo deny` and a container smoke test
(`.github/workflows/ci.yml`). I ran none of them.

The negative cases are in `crates/alexandria-storage/tests/scoped_retrieval_test.rs`.
Each seeds excluded rows nearer the query than the eligible ones and asserts the
exact id list under both scans: a Personal-only read omits the owner's project
rows (`:390-427`), a Personal-plus-project read omits the other project
(`:433-480`), deleted and quarantined rows stay out (`:572-607`), and another
account's rows never appear (`:610-643`). Plan tests check that the index is
used under the predicate. None of these can pass on an empty result.

The journal is tested through the MCP surface: a store writes one operation, an
update journals content, vector and lineage with a hidden snapshot, a delete
journals one visibility effect with one pre- and one postimage, and one owner's
journal is never another's
(`crates/alexandria-mcp/tests/journaled_writers_test.rs:550-626`, `:875-949`,
`:1145-1199`). Refinement authority tests pin that a pending proposal changes
nothing until approved (`crates/alexandria-mcp/tests/refinement_authority_test.rs:207-216`).

`bench-retrieval` and the Granite pilot publish score distributions in
`docs/minilm-test-data.md` and `docs/granite-test-data.md`; the refinement
scorer runs nine owner-reviewed cases against three stand-in proposals. No paper
describes Alexandria; `docs/security-findings.md` reviews someone else's paper
as threat background.

Cases to want first: the negative kNN cases through the `retrieve_memories`
tool with two tokens of one account, and a deleted fact's text stored again.

## 11. For Your Own Build

### Steal

- **Build the scope predicate once and put it inside the vector query.** A
  filter applied after `k` returns fewer rows by an amount someone else controls.
- **Refuse an untargeted write before embedding it.** The refusal costs nothing
  and leaves nothing to clean up.
- **Journal the change in its own transaction, with full snapshots.** Expected
  and actual effects side by side make a partial write visible.
- **Bind approval to a revision.** A stale proposal is refused, not applied over
  a fact that moved.

### Avoid

- **Do not let a field nobody reads look like a ranking input.** Appraisal
  demotes `confidence`, and retrieval never reads it.
- **Do not keep deleted text in the audit trail with no erase path** where users
  will ask for deletion.
- **Do not leave public unscoped methods beside the scoped ones.** The interim
  arms have only test callers at this pin, and nothing stops the next caller.

### Fit

Fits a person or a small group running one self-hosted server for several
coding agents, who wants a defensible partition boundary, a history of every
change, and model-driven cleanup they approve. The Rust is careful and heavily
tested, and the storage engine's licence and single-writer lock come with it.

Walk away if agents must not write unreviewed memory, if tokens must be limited
to one project, if deletion must erase, or if lexical recall matters.

## 12. Open Questions

- Whether `confidence` is meant to reach ranking, given that appraisal lowers it.
- Whether a per-token project restriction is planned for hosted accounts.
- Whether the MCP instructions, which say nothing applies a scope proposal, are
  meant to describe the owner's classification page that does.

## Appendix: File Index

- Schema: `crates/alexandria-storage/src/schema/v001_initial.surql`,
  `v008_dreaming.surql`, `v009_accounts_scopes.surql`, `v011_refinement.surql`
- Scope and access: `crates/alexandria-storage/src/repos/scope.rs`,
  `crates/alexandria-storage/src/repos/scoped_memory.rs`,
  `crates/alexandria-storage/src/access.rs`, `crates/alexandria-mcp/src/scope_service.rs`
- Tools and retrieval: `crates/alexandria-mcp/src/server.rs`,
  `crates/alexandria-engine/src/search.rs`
- Journal: `crates/alexandria-storage/src/repos/mutation_repo.rs`,
  `crates/alexandria-storage/src/repos/mutation_repo/quality.rs`,
  `crates/alexandria-mcp/src/mutation.rs`
- Review: `crates/alexandria-mcp/src/debug/refinement.rs`,
  `crates/alexandria-mcp/src/debug/collections.rs`,
  `crates/alexandria-mcp/src/refinement/worker.rs`,
  `crates/alexandria-engine/src/refinement/`,
  `crates/alexandria-storage/src/repos/refinement_repo/application.rs`
- Auth: `crates/alexandria-mcp/src/auth/service.rs`,
  `crates/alexandria-mcp/src/debug/web.rs`, `crates/alexandria-mcp/src/debug/guard.rs`
- Background: `crates/alexandria/src/dreaming.rs`,
  `crates/alexandria-engine/src/dreaming/`
- Tests: `crates/alexandria-storage/tests/scoped_retrieval_test.rs`,
  `crates/alexandria-mcp/tests/journaled_writers_test.rs`,
  `crates/alexandria-mcp/tests/refinement_authority_test.rs`

### Recorded searches

Run from the repository root at the pinned commit with `/usr/bin/git grep`.
`.gitmodules` is absent.

- **No validity time.** `git grep -n -i -E 'valid_from|valid_to|valid_at|as_of|bitemporal' -- 'crates/*.rs' 'crates/*.surql'`
  returns one test name containing `valid_token`
  (`crates/alexandria-mcp/src/debug/guard.rs:717`).
- **No lexical arm.** `git grep -n -i -E 'bm25|fulltext|full_text|search::score|SEARCH ANALYZER' -- 'crates/*.rs' 'crates/*.surql'`
  returns nothing.
- **No value-keyed tombstone.** `git grep -n -i -E 'tombstone|blocklist|denylist|rejected_value' -- 'crates/*.rs' 'crates/*.surql'`
  returns one doc comment, `crates/alexandria-storage/src/repos/scoped_memory.rs:368`.
- **No schema guard on the journal.** `git grep -n -E 'PERMISSIONS|DEFINE EVENT' -- 'crates/*.surql'`
  returns only the comment at `v009_accounts_scopes.surql:36-37`; the same
  pattern over `crates/*.rs` hits test fixtures and doc comments only.
- **The journal is updated in two places and deleted in none.**
  `git grep -n -E '(UPDATE|DELETE|UPSERT)[^;]{0,40}semantic_(operation|snapshot)' -- 'crates/*.rs'`
  returns `mutation_repo.rs:3203`; `git grep -n 'SET reverted_by' -- 'crates/*.rs'`
  returns `mutation_repo/quality.rs:652`.
- **Confidence ranks nothing.** `sed -n 3448,3694p crates/alexandria-mcp/src/server.rs | grep -c -w confidence`
  returns 0, where the same range holds `similarity` twice;
  `git grep -n -w confidence -- crates/alexandria-engine/src/recall crates/alexandria-engine/src/search.rs`
  returns nothing, and the same over `crates/alexandria-engine/src/dreaming/appraise.rs` returns 7 lines.
- **No approve verb for the agent.** `git grep -n -c -E '#\[tool\(' -- crates/alexandria-mcp/src`
  returns 17, all in `server.rs`;
  `git grep -n -i -E 'async fn (approve|decide|apply|promote|resolve_proposal)' -- crates/alexandria-mcp/src/server.rs`
  returns nothing.
- **Hermes extraction has no product caller.** `git grep -n -E 'run_extraction' -- contrib/hermes`
  returns the definition at `contrib/hermes/alexandria/extraction.py:135` and
  test files only.
- **No paper.** `CITATION.cff` is absent;
  `git grep -n -i -E 'arxiv|doi\.org|bibtex' -- . ':!*.lock' ':!*package-lock.json' ':!crates/alexandria-mcp/assets'`
  returns nothing.

## History

**2026-12-03** — [`074b8fa087961a3b5baa069027b8bf77f4c50a5f`](https://github.com/cebarks/alexandria/commit/074b8fa087961a3b5baa069027b8bf77f4c50a5f). First reading, from the 2026-12-03 triage shortlist, at the head of `main` reached on 2026-12-03; the shortlist had assessed `8af3bdf1ce82`, which the depth-1 clone does not hold. Screened: one auto-run surface (a committed `.githooks/pre-commit`, inert unless `core.hooksPath` points there); no build-time execution point; nothing inside the cooldown; one floating surface (`contrib/pi/extensions/alexandria/package.json`, four caret ranges with a lockfile beside it); `AGENTS.md` and `CLAUDE.md` read as data. Nothing was installed, built or run, and none of the 1,453 Rust tests was run. Four marks ([section 9](#9-reliability-safety-and-trust)).
