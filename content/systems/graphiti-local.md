---
title: "Graphiti Local"
eyebrow: "A read-only MCP over Graphiti whose agent-proposed facts wait in a reviewed queue"
description: "A wrapper over graphiti-core that serves six read-only MCP tools and routes agent-proposed facts through a CLI queue a person approves."
root: ../..
page_kind: system
source_name: "renezander030/graphiti-local"
source_url: https://github.com/renezander030/graphiti-local
archive_name: "renezander030--graphiti-local"
revision: 9315572c97edacbbd822ecf8e41463ca082c1299
revision_url: https://github.com/renezander030/graphiti-local/commit/9315572c97edacbbd822ecf8e41463ca082c1299
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE, agreeing with pyproject.toml; no rider. Depends on graphiti-core 0.30.2, also Apache-2.0, pinned exactly"
size: "6,509 lines of Python in 24 modules under src/kg_mcp; the memory governance is workspace.py (779 lines), gates.py (129), ingest.py (865) and server.py (572)"
activity: "40 commits from 25 August to 24 November 2026 under three author identities (René Zander, renezander030, KG-MCP Builder); version 0.12.0. Renamed from KG-MCP on 25 August 2026"
tests: "256 test functions in 30 files (5,865 lines); CI runs pytest and ruff. Ladybug cases skip when the database's search extensions are not installed"
capabilities: "tombstone, bitemporal, scope_enforced, human_review, negative_eval"
capability_evidence:
  tombstone: "the proposal queue: a rejected proposal's text refuses any later proposal sharing three quarters of its words in the same group | src/kg_mcp/workspace.py:122-129, :149-171, :309-314, :401-420, src/kg_mcp/gates.py:78-102, src/kg_mcp/config.py:191 | rejection moves the item to archive.jsonl with its reason, and nothing rewrites that file; file_facts runs every fact through rejected_matches (word-set Jaccard against workspace.reject_similarity, default 0.75) and refuses with exit 5, printing the rejection and its reason, unless --supersedes-rejection names a matching id; a fact filed that way never matches an auto_approve rule, so it waits for a person. Limits: the gate sits on kg propose and kg bundle only, so kg-ingest --apply and the LLM extraction a drain runs never consult it, and a rewording under the threshold passes | tests/test_v07_release.py:179-195, tests/test_v09_release.py:208-223"
  bitemporal: "the drain and retire paths: when a fact held is written apart from when the graph learned or ended it | src/kg_mcp/workspace.py:455-475, src/kg_mcp/ingest.py:229-233, :385, :537-573, src/kg_mcp/retrieval.py:22-36, src/kg_mcp/server.py:300-318 | a proposal carries valid_at and learned_at; the drain sends valid_at as the episode's reference time; an approved retirement sets each named edge's invalid_at to the proposal's valid_at and expired_at to the drain time. Reads hide an edge whose invalid_at has passed and filter on valid_at and invalid_at ranges. Limits: the read path filters world time only, with no as-of query on created_at or expired_at; the invalidation an extraction performs is graphiti-core's, at the pinned 0.30.2, which this reading did not open | tests/test_v08_release.py:208-224 (skips without Ladybug)"
  scope_enforced: "the MCP and kg read paths on Neo4j and FalkorDB | src/kg_mcp/server.py:82-102, :211-243, :404-432, src/kg_mcp/config.py:345-354, src/kg_mcp/queries.py:16-26, src/kg_mcp/runtime.py:315-326, :387-393 | every read resolves its groups against graph.groups and the bearer token's grant and passes them to graphiti-core's search as group_ids, which on Neo4j filters on each record's group_id; GroupFilterNeo4jDriver parenthesises graphiti-core's multi-group Lucene filter, which otherwise binds only the last group, and get_episode_entities drops episodes, nodes and edges outside the groups in code. Limits: on FalkorDB each group is also its own database, and on Ladybug the boundary is physical or absent: the single-file layout writes group_id None, allowed_groups returns None and every read sees every group, which config validation admits by refusing a partial token scope there | tests/test_neo4j_group_filter.py:42-54 (the Lucene string sent, not a query against a populated database), tests/test_v04_release.py:90-128"
  human_review: "the proposal queue, approved off the agent's tool surface | src/kg_mcp/server.py:34-36, :257-482, src/kg_mcp/workspace.py:230-298, :401-423, :493-520, :687-752, src/kg_mcp/verify.py:21-48 | the MCP server registers six read tools and no write, approve or drain verb, and kg verify fails if a tool name contains add, write, delete, clear, approve, drain, ingest or propose; kg propose queues a fact pending, and only kg-workspace approve, a separate entry point, moves it, binding the approval to a SHA-256 of the proposal's content so an edit after approval is not drained. Limits: approve checks no actor and no terminal and records no approver, so any process with a shell clears the queue; the digest carries no key, so whoever writes pending.jsonl can mint an approved item; an operator-listed auto_approve rule of kind said approves at filing on a --said string the caller supplies; kg-ingest --apply writes the graph with no queue; and the person approves a sentence, while the drain's LLM extraction can end other facts the person never saw | tests/test_server.py:17-20, tests/test_v09_release.py:48-56"
  negative_eval: "the read path's current-fact filter, and the per-group Ladybug token scope | tests/test_v04_release.py:137-148, tests/test_v05_multi_user.py:229-254 | current_edges over three edges, one invalidated a second earlier, asserts the returned uuids are exactly one and two and that one was suppressed; a token granted alice searches a layout holding Alice's and Bob's invoice facts and asserts exactly Alice's comes back, that naming bob is refused, and that Bob's file was never opened. Limits: the second case skips without Ladybug's search extensions, and no case runs a scoped read against a populated Neo4j or FalkorDB | the tests are the mechanism"
stack_storage: "graph, files"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A Graphiti episode and the entity nodes and temporal fact edges extracted from it; before that, a proposal: one sentence, or a bundle of sentences from one source, with a fact type, provenance, source, link, valid_at and learned_at, in a JSONL queue"
  storage: "graphiti-core 0.30.2 on embedded LadybugDB (one file, or one file per group named by the group's SHA-256), FalkorDB (one database per group) or Neo4j; the workspace directory holds pending.jsonl, archive.jsonl, the ingest ledger, receipts and failures"
  retrieval: "graphiti-core's hybrid edge and node recipes (BM25 and cosine fused by RRF, or reranked by graph distance from a centre node), or BM25 alone with --keyword; candidates at three times the limit, facts with a past invalid_at dropped unless asked for, optional cross-encoder rerank with a score floor, results capped at 100"
  write: "kg propose, bundle and retire queue reviewable items behind deterministic gates; kg-workspace approve and drain land them through graphiti add_episode, or retire named edges with no model call; kg-ingest writes documents directly, or stages them into a throwaway graph for per-fact accept or refuse"
  update_delete: "Revise and invalidate are new episodes worded as corrections that graphiti-core's extraction resolves; retire sets invalid_at and expired_at on named edges deterministically; retract retires what one drained proposal alone supports. No path deletes a node, edge or episode"
  scoping: "graph.groups is an allow-list every read and write checks, narrowed per HTTP bearer token; a key filter on Neo4j, a database per group on FalkorDB, a file per group or no separation on Ladybug; stdio carries no token"
  integration: "Six read-only MCP tools over stdio or token-gated streamable HTTP, the kg CLI emitting JSON by default for agents and scripts, kg-workspace for the reviewer, kg-ingest for documents, and an MCP registry manifest"
  background: "None; ingest and drain run when invoked, one drain per workspace under a file lock and one Ladybug writer under another"
  trust: "Proposals are pending, approved or rejected; approval is bound to a content digest and names no person; rejected text gates later proposals by word overlap; graph facts carry validity times and episode provenance and no status"
  strengths: "No write verb on the agent's MCP surface, pinned by a test and by kg verify; a rejection that refuses its own rewording; deterministic retirement with both clocks; workarounds for graphiti-core defects, several named by upstream issue, each tested"
  risks: "The person approves a sentence and LLM extraction decides what it changes in the graph; the approve command and the queue file are reachable by any shell; on the default local Ladybug layout groups do not separate data; nothing deletes"
---

## 1. Executive Summary

Graphiti Local is a Python package that wraps [Graphiti](../graphiti/)'s
`graphiti-core` 0.30.2 with a read-only MCP server, a JSON-first CLI and a
proposal queue. An agent reads the temporal graph through six tools and cannot
write through any of them. New facts are proposed on the command line, pass
deterministic gates, and wait until a person runs `kg-workspace approve`. A
rejected proposal's words refuse any close rewording later. The weakness is
where the review stops: a person approves a sentence, and the LLM extraction
that lands it decides which existing facts it ends.

The rest of the package is defensive engineering around the engine. It ships
an embedded LadybugDB adapter over graphiti-core's deprecated Kuzu driver,
fixes a Neo4j multi-group search filter, records which embedder wrote a
graph and refuses to mix in another, and bounds every graph call with a
timeout. Several workarounds name the upstream issue they answer. The default
local setup uses Ladybug's single-file layout, where groups are labels and
nothing separates their data.

## 2. Mental Model

A memory is a Graphiti fact edge: a sentence between two entity nodes, with
`valid_at`, `invalid_at`, `created_at` and `expired_at`, and the uuids of the
episodes it came from. Facts are extracted by an LLM from episodes. Nothing in
this package edits an edge's text or deletes one.

**A fact reaches the graph by one of two roads.** The governed road is a
proposal: `kg propose GROUP "fact"` files one sentence, `kg bundle` several
from one source, and `kg retire` names edges that stopped being true. A
proposed fact passes four gates before it is queued: the group must be allow-listed, a
proposal must be one sentence, no API key or credential shape may appear,
and its words must not resemble a rejected proposal's
(`src/kg_mcp/workspace.py:230-298`). The ungoverned road is `kg-ingest
--apply`, which extracts documents straight into the graph
(`src/kg_mcp/ingest.py:401-534`).

**A proposal moves through three states, and only one of them is believed.**

```text
filed ──gates──▶ pending ──approve──▶ approved ──drain──▶ archived, landed
                    │                    │  (bound to content digest;
                    │                    │   edit after approval refuses drain)
                    └──reject──▶ rejected (archive.jsonl, with reason)
                                    │
                                    └─▶ refuses later proposals with ≥0.75 word overlap
                                        unless --supersedes-rejection names it,
                                        and then it always waits for a person
```

An approved item can still be rejected until a drain claims it under the
workspace lock (`src/kg_mcp/workspace.py:387-398`, `:502-520`). Once a
drain lands any of its facts, rejecting it would leave them unreviewed, so
it can only be retired (`:597-619`).

**A fact stops being current in two ways.** An approved `retire` sets
`invalid_at` to when the fact stopped being true and `expired_at` to the drain
time, with no model call (`src/kg_mcp/ingest.py:537-573`). An approved
`revise` or `invalidate` becomes an episode worded *"Correction as of …: …
This supersedes: …"* (`src/kg_mcp/workspace.py:426-431`), and graphiti-core's
extraction decides what to end. Reads drop any edge whose `invalid_at` has
passed (`src/kg_mcp/retrieval.py:22-36`). An ended fact stays in the graph
and returns with `kg ask --history` or `include_invalidated`.

**The review covers the proposal, not the mutation.** An `assert` is just as
much an episode, and extraction may end existing edges it judges
contradicted. A run the project published, at version 0.3.0, records a small
model ending an unrelated reporting-database fact when a documentation fact
arrived (`docs/local-demo-results.md:109-111`). The drain's dry run shows the
episode body and its date (`src/kg_mcp/workspace.py:478-490`), not the edges
it will end.

```mermaid
%% caption: A proposal passes deterministic gates and waits for kg-workspace approve; the drain hands the approved sentence to graphiti-core's extraction, which can end facts the reviewer never saw, while retire ends named edges with both clocks and kg-ingest skips the queue
flowchart TD
  prop["kg propose, bundle,<br/>retire: any shell caller"]
  prop --> gates{"Gates at filing:<br/>allow-listed group,<br/>one sentence, no secret,<br/>word overlap vs rejected"}
  gates -->|"resembles a rejection,<br/>not acknowledged"| refused["exit 5,<br/>nothing queued"]
  gates --> pending["pending.jsonl<br/>status pending"]
  pending --> review{"kg-workspace approve<br/>or reject: no actor,<br/>no terminal check"}
  review -->|"reject"| archive["archive.jsonl<br/>rejected, with reason"]
  archive -.->|"read at every filing"| gates
  review -->|"approve"| bound["approved, bound to<br/>content digest"]
  bound --> drain["kg-workspace drain<br/>--apply"]
  drain -->|"retire"| retire["invalid_at = valid_at<br/>expired_at = now"]
  drain -->|"assert, revise,<br/>invalidate"| extract["graphiti add_episode:<br/>LLM extraction"]
  ingest["kg-ingest --apply:<br/>no queue, no gate"] --> extract
  extract -->|"new edges, and may<br/>end others unreviewed"| graph["Fact edges<br/>valid_at, invalid_at"]
  retire --> graph
  graph --> read["Six MCP read tools, kg ask:<br/>groups filter, past<br/>invalid_at hidden"]
```

## 3. Architecture

One Python package, `graphiti-local`, with six console scripts: `kg` (reads,
proposals, export, doctor, verify), `graphiti-local` (the MCP server),
`kg-ingest`, `kg-workspace` (approve, reject, drain), `kg-ladybug-setup` and
`kg-demo` (`pyproject.toml`). Configuration is one YAML file with environment
and `${file:…}` secret expansion (`src/kg_mcp/config.py:38-55`).

The graph is graphiti-core's, behind one of three drivers chosen in
`_graph_driver` (`src/kg_mcp/runtime.py:329-397`): a portable FalkorDB driver
that creates full-text indexes as DDL FalkorDB 6 accepts, the Ladybug adapter
in `src/kg_mcp/ladybug.py`, or a Neo4j driver that parenthesises the
multi-group Lucene filter. Readers open read-only and never build indexes, so
they coexist with Ladybug's single writer; writers take a file lock beside
the database (`src/kg_mcp/write_lock.py`). The workspace directory holds the
queue and the ingest ledger as JSONL.

### Deployment and ergonomics

The local path needs Ollama with `qwen2.5:7b` and `nomic-embed-text`, and an
embedded Ladybug file; no Docker and no API key. FalkorDB or Neo4j is a
server to run. `kg-demo` answers from a packaged synthetic graph with BM25
alone and calls no model. Reads with `--keyword` need no inference backend;
any write needs the LLM, since every fact is extracted. Install is `uv sync
--frozen` against a committed `uv.lock`. The queue is human-readable JSONL;
the graph is repairable only through the database's own query language.
`kg export` writes a backend-independent JSONL snapshot without embeddings,
and `--restore` replays it under the configured embedder.

## 4. Essential Implementation Paths

- **Proposal.** `kg propose` → `_propose_command`
  (`src/kg_mcp/cli.py:51-76`) → `file_facts`
  (`src/kg_mcp/workspace.py:230-298`). `_config_for` checks the group, and
  `_refuse_secrets` checks every field against `SECRET_SHAPES`
  (`src/kg_mcp/gates.py:18-44`). `_check_fact` runs the sentence split and
  the rejection match (`workspace.py:149-171`), `_approving_rule` consults
  `workspace.auto_approve` (`:309-314`), and the item is appended to
  `pending.jsonl` under the workspace lock.
- **Decision.** `kg-workspace approve|reject` → `_human_set_status`
  (`src/kg_mcp/workspace.py:401-423`). Approval stamps `decided_at` and
  `approved_digest`, a SHA-256 over the canonical JSON of fifteen content
  fields (`src/kg_mcp/gates.py:106-129`). Rejection stamps `decided_by:
  "reviewer"`, keeps the reason and moves the item to `archive.jsonl`.
- **Drain.** `drain(apply=True)` (`src/kg_mcp/workspace.py:627-647`) takes a
  non-blocking drain lock, releases claims a stopped drain left, and
  `_drain_approved` (`:650-669`) checks each item's digest, claims it, and
  lands it. Facts go through `_land` → `ingest_records` with one episode per
  fact, archiving only when every fact landed and recording which did
  (`:572-594`). Retirements go to `retire_edges`, all or nothing
  (`src/kg_mcp/ingest.py:537-573`).
- **Retraction.** `kg retire GROUP --proposal ID` reads the drained item's
  episodes and splits the facts they name into those only it supports, those
  another episode restates, and those it ended
  (`src/kg_mcp/queries.py:257-282`). Only the first are retired; the ended
  ones are listed for their own review, because *"graphiti-core keeps no
  record of what ended a fact"* (`:265-268`).
- **Direct ingest.** `kg-ingest` reads JSONL, JSON, Markdown or a directory,
  chunks at paragraph boundaries, keys each record by a content hash so a
  re-run skips it, retries transient failures with one stable episode uuid,
  and appends receipts and failures (`src/kg_mcp/ingest.py:236-251`,
  `:364-398`, `:401-534`).
- **Staged review.** `kg-ingest --review-output` extracts into a throwaway
  Ladybug file, exports it, and writes one `review` decision row per fact
  edge (`src/kg_mcp/ingest.py:576-666`, `src/kg_mcp/review.py:25-55`).
  `--restore --review-decisions` refuses any row still `review` or
  `contested`, drops refused edges, and promotes the rest
  (`src/kg_mcp/review.py:83-155`).
- **Read.** MCP tools and `kg ask` both call `queries.search_facts`
  (`src/kg_mcp/queries.py:90-144`), which runs graphiti-core's hybrid recipe,
  drops ended edges, and reranks (`src/kg_mcp/retrieval.py:32-67`).
- **Tests.** 256 test functions, most in files named for the release that
  introduced the behaviour (`tests/test_v0*_release.py`).

## 5. Memory Data Model

```text
graph (graphiti-core 0.30.2)
  Episodic   uuid, name, content, source_description (provenance string), valid_at, created_at, group_id, entity_edges[]
  Entity     uuid, name, summary, labels, attributes, name_embedding, group_id
  RELATES_TO uuid, name, fact, fact_embedding, episodes[], valid_at, invalid_at, created_at, expired_at, group_id
workspace/
  pending.jsonl   {id, created_at, domain, fact_type, provenance, source?, link?, valid_at?, learned_at?, said?,
                   operation: assert|revise|invalidate|retire, text, facts?, edges?, supersedes,
                   supersedes_rejection?, retracts?, status, decided_at?, decided_by?, approved_digest?,
                   draining_at?, landed?, episodes?}
  archive.jsonl   the same items once rejected or fully drained, with drained_at and retired lists
  ingest-ledger.jsonl, ingest-receipts.jsonl, ingest-failures.jsonl
```

Provenance reaches the graph as text: `_provenance` joins the fact type,
provenance, source, link, `learned_at` and `said` into the episode's
`source_description` (`src/kg_mcp/workspace.py:434-448`), and `kg edge` prints
it beside each fact. The fact type is fixed at filing and read only by the
auto-approve rules. On Ladybug, ingestion writes `group_id=None`
(`src/kg_mcp/ingest.py:386`), so a single-file graph holds every group's
records under the empty group. The per-group layout names each file by the
group's SHA-256 inside one directory (`src/kg_mcp/config.py:261-281`).

## 6. Retrieval Mechanics

Retrieval is tool-mediated; nothing is injected. `search_memory_facts` and
`kg ask` take a query, groups, a limit of 1 to 100, and optional edge-type,
`valid_at` and `invalid_at` range and centre-node filters
(`src/kg_mcp/server.py:294-344`). The engine runs graphiti-core's
`EDGE_HYBRID_SEARCH_RRF` recipe, BM25 and cosine fused by reciprocal rank, or
`EDGE_HYBRID_SEARCH_NODE_DISTANCE` around a centre node, at three times the
limit (`src/kg_mcp/queries.py:117-134`, `src/kg_mcp/retrieval.py:70-73`).
`--keyword` swaps in a BM25-only config that calls no model
(`src/kg_mcp/retrieval.py:98-119`).

The wrapper then drops edges whose `invalid_at` has passed and reports how
many it suppressed, reranks, and reports `recall_may_be_incomplete` when the
candidate ceiling was hit (`src/kg_mcp/retrieval.py:76-95`). The default
reranker is a passthrough; a cross-encoder reranker keys its scores back to
edges by a queue per fact text, so two edges with the same sentence keep
their own uuids (`:39-67`). On FalkorDB, a multi-group search is reranked as
one list rather than concatenated per group (`src/kg_mcp/queries.py:50-87`).

The read is bounded: every graph call has a 30-second timeout and fails
loudly (`src/kg_mcp/runtime.py:57-64`). `StrictFastMCP` refuses an argument a
tool does not declare, so a misspelled `group_id` errors instead of reading
the default groups (`src/kg_mcp/server.py:157-174`). The failure mode left
is graphiti-core's: a stale fact whose contradiction extraction missed stays
current.

## 7. Write Mechanics

Every write is synchronous and explicit. Filing a proposal takes a file
append and no model call: 0.167 s in the published run
(`docs/local-demo-results.md:21`). Landing it waits for a person and then
for one LLM extraction per fact: 44.6 s for the demo's one fact on a local
`qwen2.5:7b`, and 34.4 s for one ingested note (`:25`, `:19`). The lag
before a proposal is retrievable is therefore the review, then the drain. No
background pass exists and nothing rewrites the graph wholesale.

Deduplication is graphiti-core's entity resolution, with a patch making its
tie-break deterministic: the pinned release keeps the first of equal-scoring
candidates from a set, whose order depends on `PYTHONHASHSEED`
(`src/kg_mcp/dedup.py:10-21`). `kg duplicates` reports entities and facts
that differ only in casing and punctuation, and merges nothing
(`src/kg_mcp/duplicates.py:1-7`).

The staged review cannot resolve against the production graph. It extracts
into an empty throwaway Ladybug file (`src/kg_mcp/ingest.py:598-628`), and
the restore saves records by their staged uuids
(`src/kg_mcp/restore.py:4-7`, `:217`). A promoted entity is therefore a new
node beside any existing one of the same name, and no promoted fact ends a
production fact it contradicts.

Noisy input is filtered at filing for proposals only: one sentence, no
secret shape, no close rewording of a rejection. `kg-ingest` applies none of
these. An extraction that produces no fact leaves the proposal approved and
reported as not landed (`src/kg_mcp/workspace.py:537-547`).

## 8. Agent Integration

The agent holds six MCP tools, all annotated read-only and idempotent:
`search_nodes`, `search_memory_facts`, `get_entity_edge`, `get_episodes`,
`get_episode_entities` and `get_status` (`src/kg_mcp/server.py:34-36`,
`:257-482`). The server's instructions say *"Read-only access to an
allow-listed temporal knowledge graph"* (`:199`). Proposing is a CLI act:
`kg` prints JSON by default and exits non-zero on any refusal with a
distinct code per gate, so an agent with a shell can file and read
proposals without parsing prose (`src/kg_mcp/cli.py:1-6`,
`docs/reference.md:52-59`). Approval lives on a separate entry point,
`kg-workspace`, and the quickstart labels it a human step
(`docs/local-quickstart.md:89-108`).

There is no session hook, no context injection and no compaction handling.
Adapting it to another agent means pointing an MCP client at the stdio
server, and giving the agent the `kg` CLI if it should propose.

## 9. Reliability, Safety, and Trust

**The agent's MCP surface cannot write, and that is pinned twice.**
`tests/test_server.py:17-20` asserts the registry is exactly the six read
tools, and `kg verify` fails any installation where a tool name contains
*add, write, delete, clear, approve, drain, ingest* or *propose*
(`src/kg_mcp/verify.py:21-48`). This earns `human_review` on the no-reach
shape, with the limits below stated in its evidence record.

**The approve verb is a shell command with no actor.** `kg-workspace
approve` checks neither who runs it nor whether a terminal is attached, and
an approval records no approver: `decided_by` is written only for a policy
rule, and displays default to `reviewer` (`src/kg_mcp/workspace.py:301-306`,
`:488`, `:724`). An agent given the `kg` CLI to propose holds the same shell.
The content digest binds an approval to the proposal's text, but it is an
unkeyed SHA-256, so it detects an edit, not a forgery. Anyone who can write
`pending.jsonl` can write an approved item with a matching digest.

**Auto-approval is off by default and trusts the caller when on.**
`workspace.auto_approve` is empty unless the operator lists a rule
(`src/kg_mcp/config.py:194-196`). A `belief` cannot be listed, and
corrections, retirements and facts filed over a rejection always wait
(`:173`, `src/kg_mcp/workspace.py:309-314`). A `source-link` rule approves
on any non-empty `--source` and `--link`, and a `said` rule on any `--said`
text; the reference says the latter *"trusts the caller to pass the
reviewer's own words"* (`docs/reference.md:111-113`).

**Network exposure is gated.** The streamable-HTTP transport refuses to
start without a bearer token (`src/kg_mcp/config.py:124-134`), compares
every configured token in constant time, and binds the matching grant's
groups to the request (`src/kg_mcp/server.py:487-542`). A token may not
grant a group outside `graph.groups`, and on single-file Ladybug it may not
grant a subset at all, because that layout cannot isolate one
(`src/kg_mcp/config.py:302-320`). stdio carries no token, and its reads are
bounded by `graph.groups` alone.

**Scope is a key on Neo4j, a database on FalkorDB, a file or nothing on
Ladybug.** `allowed_groups` returns `None` for any Ladybug read
(`src/kg_mcp/config.py:345-354`), and `group_scopes` sweeps the empty group
too (`src/kg_mcp/queries.py:16-26`). On the single-file layout, `kg ask q
alpha` therefore searches every group's facts, while the payload reports
`groups: ["alpha"]`. The README's multi-user example uses the per-group
layout, where a read opens only its group's file.

**Nothing deletes.** No path removes an episode, node or edge (Recorded
searches). A wrong fact is ended and stays retrievable through history
reads; a fact containing personal data has no erasure path in this package.

**`trust_state` is withheld: the status is on the queue, not the memory.**
A proposal is pending, approved or rejected, and the drain lands only
approved items (`src/kg_mcp/workspace.py:387-423`). Once it lands, the graph
fact carries no status, and nothing in the graph can later mark it doubted
or rejected; retirement is the validity window instead. The staging is what
earns `human_review`.

**Audit: withheld, and the near-miss is close.** `archive.jsonl` is only
ever appended (`src/kg_mcp/workspace.py:375-384`) and holds every rejected
and fully drained proposal with its decision time, episodes and retired
edges. `ingest-receipts.jsonl` holds every episode `kg-ingest` landed. Three
gaps keep it from being a record of mutations. Restore writes the graph and
appends nothing (`src/kg_mcp/restore.py:187-236`). The edges an extraction
ends are recorded nowhere, which `src/kg_mcp/queries.py:265-268` says
outright. And approval rewrites `pending.jsonl` in place
(`src/kg_mcp/workspace.py:76-79`), under a module docstring that reads
*"Append-only proposal queue"* (`:1`).

**Restore may undo a retirement.** A snapshot taken before a retirement
carries the edge with `invalid_at` empty, and restore saves each record by
its original uuid (`src/kg_mcp/restore.py:4-7`). Whether graphiti-core's
save overwrites the stored `invalid_at` was not checked in the engine.

**Embedder drift is refused rather than mixed.** The first write records the
embedder, later writes must match under the same lock, and `kg doctor`
compares the configuration to the record (`src/kg_mcp/fingerprint.py:1-12`,
`src/kg_mcp/runtime.py:430-454`).

## 10. Tests, Evals, and Benchmarks

The suite pins the queue's contract closely: every proposal waits without a
rule, an inference cannot be ruled, changed words unbind an approval, an
approved item can be rejected until claimed, a partly drained bundle cannot,
and a drain skips an item rejected after it read the queue
(`tests/test_v09_release.py:48-261`). The rejection gate has a positive
control: the acknowledged rewording, a different value and a different
subject are all accepted (`tests/test_v07_release.py:179-195`).

`negative_eval` rests on two read-path cases. `current_edges` over three
edges returns exactly the two current ones and counts the ended one
(`tests/test_v04_release.py:137-148`). A token for Alice reads a per-group
layout holding Alice's and Bob's facts and gets exactly Alice's, and Bob's
file is never opened (`tests/test_v05_multi_user.py:229-254`); that case
skips without Ladybug's search extensions.

The Neo4j group filter is tested by the Lucene string sent, not by a query
against a populated database (`tests/test_neo4j_group_filter.py:42-54`). No
committed case exercises the drain's extraction against a real model, so
the collateral-invalidation risk in section 2 has only the published run in
`docs/local-demo-results.md` behind it. That document reports timings from
one machine and one synthetic fixture and says it is not a benchmark. No
paper is cited in the tree. I installed, built and ran nothing.

## 11. For Your Own Build

### Steal

- **Keep every write verb off the agent's tool surface and assert it.** A
  test of the exact registry plus a runtime check for forbidden substrings
  catches the regression that adds one.
- **Bind an approval to a digest of what was approved.** An edit after
  approval then fails the drain instead of landing unreviewed text.
- **Gate a proposal against rejected text by word overlap, and make the
  override cost a person.** The acknowledgement must name the rejection,
  and it disables auto-approval.
- **Retire named edges deterministically, with both clocks.** A correction
  that needs no model is the one a reviewer can predict.
- **Distinct exit codes per refusal,** so an agent learns why it was refused
  without reading prose.

### Avoid

- **Approving the input to an LLM writer.** If extraction decides what a
  fact ends, show the reviewer the planned edge changes, or stage against a
  copy of the live graph and diff it.
- **An unkeyed digest as an approval token.** It proves the content did not
  change, not that a person approved it.
- **Accepting a scope argument on a backend that ignores it,** and echoing
  it back in the response as if it held.

### Fit

This suits one developer or a small team who wants an existing Graphiti
graph readable by agents, and wants nothing to enter it without someone
running a command. The review is real against an agent confined to MCP. It
is a convention against one with a shell. Teams needing erasure, an audit
trail of what extraction changed, or tenant isolation on the embedded
backend should not adopt it as is. Anyone wanting automatic memory from
conversation should look elsewhere: nothing here captures a session.

## 12. Open Questions

- Does graphiti-core 0.30.2's `EntityEdge.save` overwrite `invalid_at` and
  `expired_at`, so that restoring an older snapshot reopens a retired fact?
- Could the drain's dry run show which edges an extraction would end, by
  staging against a copy of the live graph?
- Is the `said` auto-approve rule used in practice, and by which caller?
- Should approval record an approver, or refuse without an interactive
  terminal?

## Appendix: File Index

- **Storage and schema:** `src/kg_mcp/runtime.py` (`_graph_driver`,
  `build_graphiti`, `writing`, `parenthesize_group_filter`),
  `src/kg_mcp/ladybug.py`, `src/kg_mcp/config.py`, `src/kg_mcp/fingerprint.py`,
  `src/kg_mcp/write_lock.py`.
- **Write path:** `src/kg_mcp/workspace.py` (`file_facts`, `retire_facts`,
  `_human_set_status`, `drain`, `_drain_approved`), `src/kg_mcp/gates.py`,
  `src/kg_mcp/ingest.py` (`ingest_records`, `retire_edges`,
  `stage_extraction`), `src/kg_mcp/review.py`, `src/kg_mcp/restore.py`,
  `src/kg_mcp/dedup.py`.
- **Retrieval path:** `src/kg_mcp/queries.py`, `src/kg_mcp/retrieval.py`,
  `src/kg_mcp/reranker.py`.
- **MCP and CLI:** `src/kg_mcp/server.py`, `src/kg_mcp/cli.py`,
  `src/kg_mcp/verify.py`, `server.json`.
- **Tests:** `tests/test_server.py`, `tests/test_v04_release.py`,
  `tests/test_v05_multi_user.py`, `tests/test_v07_release.py`,
  `tests/test_v08_release.py`, `tests/test_v09_release.py`,
  `tests/test_neo4j_group_filter.py`, `tests/test_retraction_history.py`.
- **Not read:** graphiti-core 0.30.2 itself; `src/kg_mcp/demo.py`,
  `doctor.py`, `attributes.py` and `export.py` beyond their headers.

### Recorded searches

Run from the root of the checkout at the pinned revision. Each pattern was
first run against a term it ought to match.

- `git grep -n -E 'isatty|getpass|/dev/tty'` — no match; control `git grep -c -E 'FileLock' -- src` matches in three files.
- `git grep -n -i -w -E 'reviewer_id|approved_by|actor|getuser|USER' -- src` — two docstring words, no approver field; `git grep -n 'decided_by' -- src/kg_mcp/workspace.py` — written at `:305` (policy rule) and `:416` (rejection), read at `:488`, `:724`, `:771`.
- `git grep -n -E 'rejected_for|rejected_matches' -- src` — `gates.py:89` and `workspace.py` only; `ingest.py` does not call the gate.
- `git grep -n -E 'append_locked|_append\(' -- src` — `workspace.py` and `ingest.py` only; nothing in `restore.py`.
- `git grep -n 'archive.jsonl' -- src` — two reads and one append (`workspace.py:381`); no rewrite.
- `git grep -n -i -E 'delete|DETACH|remove_episode' -- src` — index rebuild, a temporary file and the `verify.py` forbidden list; no graph deletion.
- `git grep -n -E 'expired_at *=|expired_at=' -- src` — `ingest.py:569` only.
- `git grep -n -i -E 'arxiv|bibtex|doi\.org|CITATION'` — a test attribute named `citation`; no paper.

## History

**2026-12-15** — [`9315572c97edacbbd822ecf8e41463ca082c1299`](https://github.com/renezander030/graphiti-local/commit/9315572c97edacbbd822ecf8e41463ca082c1299) — first report, at the commit after the 0.12.0 release that stops repairing a Responses-mode answer cut off at the output ceiling, dated 24 November 2026. Five marks; `trust_state` and `audit_log` withheld ([section 9](#9-reliability-safety-and-trust)). Screened before reading: one auto-run surface, `server.json`, an MCP registry manifest launching the PyPI package over stdio; a committed `uv.lock`; nothing inside the cooldown, no build-time execution and no unpinned surface. Read only; nothing installed, built or run.
