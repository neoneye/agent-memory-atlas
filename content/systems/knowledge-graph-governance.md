---
title: "knowledge-graph-governance (kgg)"
eyebrow: "A write gate with its own graph store that holds, versions and hash-chains what agents propose"
description: "A write gate that checks an agent's proposed graph facts against a schema and vocabulary, holds ambiguous ones, versions changed beliefs and hash-chains every apply."
root: ../..
page_kind: system
source_name: "kkrlstrm/knowledge-graph-governance"
source_url: https://github.com/kkrlstrm/knowledge-graph-governance
archive_name: "kkrlstrm--knowledge-graph-governance"
revision: 1e39f39e682ff1dbdb436656a60474b32f33bcda
revision_url: https://github.com/kkrlstrm/knowledge-graph-governance/commit/1e39f39e682ff1dbdb436656a60474b32f33bcda
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE and NOTICE, agreeing with pyproject.toml; no rider"
size: "4,577 lines of Python in 19 modules under kgg/, the SQLite backend 323 lines and the check registry 628; 1,066 lines of tests and 20 YAML conformance cases"
activity: "11 commits from 3 July to 29 September 2026, all by Kai Karlstrom; version 0.2.0 in pyproject.toml"
tests: "54 pytest functions in five files and 20 conformance cases across 16 guarantees, both run by the committed CI workflow; none run for this report"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "node reads in a schema declaring identity: scoped | kgg/backends/sqlite.py:129-146, :159-190; kgg/backends/neo4j.py read_existing, read_node, read_nodes; kgg/explain.py:107, :120; kgg/engine.py:174-176 | the planner's read_existing, explain's read_node, read_revisions and read_edges, and the contradiction scan's read_nodes all carry scope = ? from the ingest's scope field or explain's --scope. Limits: the default identity is global, where scope is run metadata and no read filters on it; the contradiction ledger and the gap registry carry no scope column, so explain lists another scope's competing claim text for the same kind:key, and an apply in one scope resolves every other scope's active contradictions (section 9) | none; tests/test_hardening.py:83-91 asserts two rows are written, not that a read excludes one"
  negative_eval: "the contradiction ledger's active read and explain's point read | examples/conformance/contradiction-resolution.yaml:53-71; examples/conformance/held-for-approval.yaml:25-48 | after one side of a disagreement is superseded, the active-state read must return no row while the all-state read of the same store returns the resolved row with both snapshots; a held claim applied without approval must not exist on explain's read, and the same read returns it once approved. Limits: no case asserts scope exclusion, and the held case observes a write decision through a point read rather than a filter on a populated search | kgg conformance, run by tests/test_conformance.py:14-19"
stack_storage: "sqlite, graph, files"
stack_retrieval: ""
stack_source: "reviewed"
matrix:
  memory_unit: "A typed graph node keyed by kind and key, or scope, kind and key in a scoped schema, whose props come from a writer's YAML ingest file; edges named by reference fields; prior revisions; a ledger of contradicting node pairs; gap observations naming a missing vocabulary term"
  storage: "SQLite file with nodes, node_revisions, edges, contradictions, gap_observations and gap_resolutions, or Neo4j with KggNode, KggRevision and ledger nodes; proposals as one JSON file per run; audit.jsonl beside them"
  retrieval: "No search. kgg explain reads one node by composite id with its revisions, edges, competing claims and audit entry; kgg contradictions lists the ledger by state; kgg gaps known prints open gap slugs for an extraction prompt"
  write: "A writer, model or script, emits an ingest YAML; kgg ingest runs kernel and schema-declared checks, grades each item ALLOW, REQUIRE_APPROVAL, BLOCK or HALT, saves a proposal and on --apply writes in one transaction"
  update_delete: "A changed node is held unless the item carries supersede: true or is approved, then snapshotted to node_revisions and updated in place; identical re-ingest is a no-op; no path deletes, retracts or expires a node"
  scoping: "identity: global by default, where scope is run metadata; identity: scoped partitions nodes by the ingest's scope and filters node reads on it. The contradiction ledger and gap registry are unscoped"
  integration: "CLI and Python package: ingest, approve, explain, contradictions, gaps, validate-schema, verify-audit, conformance. No MCP server, model call or agent tool; the writer's only interface is the file it produces"
  background: "None. Contradiction reconciliation and gap recording run inside each apply's transaction"
  trust: "Graded verdicts at write; held items wait in a proposal file for kgg approve with a free-text approver name or an --approve-all flag; explain derives verified, unverified or invalidated per read from the audit chain; node status is active or unmapped and filters nothing"
  strengths: "Per-item graded verdicts with a run-level floor; approvals bound to the ingest file's content hash and the schema fingerprint; fail-closed create inside one transaction with the audit written only after commit; near-duplicate keys and changed beliefs held, never merged or overwritten; every README guarantee a runnable conformance case"
  risks: "The writer's own supersede: true skips the changed-belief hold and --approve-all skips every hold unrecorded in the audit; the approver is any string; in a scoped schema the contradiction ledger crosses scopes, one scope's apply resolving another's disagreements; no delete; audit appends unlocked"
---

## 1. Executive Summary

kgg is a deterministic write gate for knowledge graphs that agents write to.
A writer emits a YAML file of proposed nodes; the gate checks it against a
schema and a controlled vocabulary, grades every item, holds the ambiguous
ones, versions changed beliefs and hash-chains each apply. It ships its own
SQLite store and a Neo4j adapter, so the proposal state, the validation and the
versioned write the later reads see are all in this tree. The strong part is
the grading: approvals bind to the file's content hash and the schema
fingerprint, and every README guarantee is a conformance case. The weak part is
who clears a hold. The writer's own `supersede: true` skips the changed-belief
hold, `--approve-all` skips the rest without an audit record, and in a scoped
schema the contradiction ledger crosses scopes.

The memory is a GTM example: accounts, personas and "insights" from sales
calls, under a taxonomy in `examples/gtm/`. The engine is domain-neutral and
imports no database (`kgg/engine.py:1-18`). Nothing in the tree calls a model;
contradiction detection, near-duplicate detection and gap slugs are lexical
and deterministic. There is no retrieval beyond reading one node by id.

**Licence.** Apache-2.0 with a NOTICE, matching `pyproject.toml`, and no rider.
The text grants everything; what the tree withholds is the evidence behind its
calibrations. The README says the code is extracted from a private GTM platform
whose tenant data and policy stay private. Measurements the design rests on,
such as 280 untagged observations producing 223 distinct slugs, and reasons
growing about 65% longer (`kgg/gaps.py:21-35`), cannot be recomputed from
anything committed.

## 2. Mental Model

A memory is a graph node: a kind, a key and a property bag, created only by
passing the gate. A writer's observation becomes a belief in one of four ways.
It is **remembered** when every check allows it. It is **versioned** when a
node with the same identity exists with different content fields and either
the item says `supersede: true` or a person approved the conflict
(`kgg/checks.py:380-408`). It is **held** when a check returns
`REQUIRE_APPROVAL`: an unmapped category, a near-duplicate key, a deprecated
term, or a changed belief without the flag. It is **refused** on `BLOCK` or a
run-level `HALT`, which floors every item in the file (`kgg/checks.py:566-628`).

A held item never touches the graph. It lives as a line in
`proposals/<run_id>.json` with verdict `REQUIRE_APPROVAL` and `approved:
false` until an approval record naming it is appended, and a later
`ingest --apply` of the identical file under the identical schema writes it
(`kgg/proposals.py:127-150`, `kgg/engine.py:180-190`). Editing either file
orphans the approval.

A stored node is `active`, or `unmapped` when it landed without a vocabulary
term; supersession resets it to `active` (`kgg/backends/sqlite.py:220`).
Nothing writes any other status and nothing deletes a node. A belief stops
being current only by being superseded, and the prior version remains in
`node_revisions` with the run that replaced it. Disagreement is kept beside
the belief, not resolved: two active nodes in the same claim slot whose text
trips a negation or antonym detector get a ledger row, and the ledger never
picks a winner. Trust is computed at read time. `kgg explain` calls a node
verified, unverified or invalidated from its run id and the audit chain, and
stores none of it (`kgg/explain.py:57-86`).

```mermaid
%% caption: Every item in a writer's file is graded; held items wait in a proposal file that any named approver or one ingest flag clears, a changed belief the writer marks supersede: true is allowed outright, and an apply lands in one transaction before one audit entry is chained
flowchart TD
  file["Ingest YAML from<br/>an agent or a script"]
  file --> checks["Kernel and schema<br/>checks, graded per item"]
  checks -->|"BLOCK or HALT"| refused["Not written"]
  checks -->|"REQUIRE_APPROVAL"| held["Held in<br/>proposals/run_id.json"]
  checks -->|"ALLOW"| plan["Planned write.<br/>A changed belief the<br/>writer marks supersede:<br/>true arrives here"]
  held --> approve{"kgg approve<br/>--approver any string"}
  approve --> rerun["Same file, same schema,<br/>ingest --apply"]
  rerun --> plan
  held -.->|"ingest --approve-all,<br/>not in the audit"| plan
  plan --> tx["One transaction:<br/>create fails closed,<br/>supersede snapshots"]
  tx --> ledger["Contradiction ledger<br/>reconciled; unscoped"]
  ledger --> audit["audit.jsonl entry<br/>chained after commit"]
  audit --> explain["kgg explain derives<br/>verified, unverified<br/>or invalidated per read"]
```

## 3. Architecture

A Python 3.10+ package, `knowledge-graph-governance`, with one runtime
dependency, PyYAML, and an optional `neo4j` driver. The `kgg` CLI dispatches
eight commands (`kgg/cli.py:479-488`). `engine.py` orchestrates; `checks.py`
holds the kernel registry; `plugins.py` imports schema-declared domain check
packs by module name or by file path beside the schema, executing them
(`kgg/plugins.py:75-87`); `proposals.py`, `audit.py`, `explain.py`,
`contradictions.py`, `gaps.py` and `similarity.py` each own one mechanism.

A `Backend` has five required write methods and an optional read surface that
raises `ReadSurfaceMissing` rather than returning empty
(`kgg/backends/base.py:1-29`). The SQLite backend keeps six tables in one file
(`kgg/backends/sqlite.py:20-89`); the Neo4j backend uses `:KggNode`,
`:KggRevision` via `[:SUPERSEDES]`, `[:REL]` edges, and a composite uniqueness
constraint on scope, kind and key. Proposals and the audit log are files in the
working directory by default.

### Deployment and ergonomics

Nothing runs but the CLI. SQLite needs no server and no key; Neo4j needs a
reachable server and `NEO4J_PASSWORD`. Install is `pip install -e .` from a
clone. Every store is human-readable: SQLite rows with JSON props, JSON
proposals, a JSONL audit, and each can be repaired by hand. There is no daemon,
scheduler or model provider.

## 4. Essential Implementation Paths

- **Write.** `ingest` (`kgg/engine.py:156-217`): structural halt on missing
  `source`, `date` or body; load and validate the schema; load domain check
  packs; `read_existing` for the scope; run checks; look up a prior proposal by
  content hash and schema fingerprint; `resolve_actions`; save the proposal;
  on `--apply`, one `backend.transaction()` running `apply_plans`,
  `record_gap_observations` and `reconcile_contradictions` (`:197-200`).
- **Checks.** Fourteen kernel checks in `CORE_CHECKS`
  (`kgg/checks.py:481-496`), after `normalize_vocab` folds declared synonyms.
  `check_collision` decides no-op, supersede, block or hold
  (`:380-408`); `check_near_duplicate_key` holds a new key above a trigram
  Jaccard threshold, gated on entropy (`:341-377`); `check_protected_guard`
  blocks a foreign owner (`:411-425`).
- **Approval.** `cmd_approve` (`kgg/cli.py:118-190`) finds the proposal by
  run id or by the file's content hash, refuses an ambiguous match across
  schemas, `record_approval` appends `{items, approver, note, schema_hash,
  content_hash, ts}` (`kgg/proposals.py:191-207`), and the CLI appends an
  `approve` audit entry (`kgg/cli.py:176-180`).
- **Versioning.** `SqliteBackend.supersede` copies the current row into
  `node_revisions` with `valid_until` and `superseded_by_run`, then updates the
  node in place with `revision + 1` (`kgg/backends/sqlite.py:205-227`).
  `create` is a plain `INSERT` that raises on an existing identity (`:193-203`).
- **Read.** `explain` (`kgg/explain.py:89-205`): `read_node` by
  identity scope, the audit index, three-state integrity, up to 200 revisions,
  edges, every ledger row naming the node, and the gap slug for an unmapped node.
- **Contradictions.** `scan` buckets active and unmapped nodes by kind and
  claim slot and runs `detect` pairwise; `declared` adds `contradicts:` pairs;
  `reconcile` upserts, reactivates, and resolves every stored active row it did
  not find again (`kgg/contradictions.py:178-291`).
- **Gaps.** Landed unmapped items become `gap_observations`
  (`kgg/gaps.py:167-193`); `aggregate` ranks by distinct scopes; `known_gaps`
  drops rejected and promoted slugs (`:233-256`); `kgg gaps promote` prints a
  vocabulary entry for a person to paste and records the resolution with
  `--apply` (`kgg/cli.py:340-387`).
- **Tests.** `tests/` and `examples/conformance/`, section 10.

## 5. Memory Data Model

```text
nodes            (scope, kind, key) PK, props JSON, is_protected, owner, status,
                 revision, ingest_run_id, provenance_ts, valid_from, slot
node_revisions   scope, kind, key, props, revision, owner, valid_until,
                 superseded_by_run, ingest_run_id
edges            scope, src_kind, src_key, field, dst_kind, dst_key  UNIQUE
contradictions   pair_key PK = sorted(left_id, right_id) + slot; snapshots,
                 owners, sources, run ids, state active|resolved, resolution
gap_observations slug, means, kind, key, item_id, scope, source, run_id
gap_resolutions  slug PK, status open|promoted|rejected, promoted_to, actor
proposals/<run_id>.json   items with verdict, action, approved; approvals[]
audit.jsonl      {prev_hash, ...payload, ts, hash}
```

Scope is a column on nodes, revisions and edges; it is `*` in a global schema
(`kgg/backends/base.py:7-10`). Ledger ids are `kind:key` with no scope
(`kgg/contradictions.py:154-162`). Provenance is the stamp `owner`,
`ingest_run_id`, `source`, `ingested_by` and `provenance_ts`
(`kgg/provenance.py:27-48`); the owner defaults to `$KGG_OWNER` or `$USER`.

Both temporal columns are record time. `valid_from` is `date.today()` at create
and supersede, and `valid_until` is `date.today()` when a revision is
snapshotted (`kgg/backends/sqlite.py:202`, `:216-217`). The ingest's own
`date` field reaches the date-format check and gap observations only
(`kgg/gaps.py:191`). The README says as-of reads are unimplemented.

## 6. Retrieval Mechanics

There is no recall. The read surface answers one question about one node: what
is believed, what was believed before, who disagrees, and whether the audit
backs it. `kgg explain` exits 0, 4 or 5 for verified, unverified and
invalidated, so a script cannot read an unverifiable node as success
(`kgg/cli.py:259-260`). Revisions are capped at 200 and truncation is reported
(`kgg/explain.py:106`, `:160-161`).

An agent's recall happens wherever the adopter reads the graph, outside this
tree. The one read meant for a model is `kgg gaps known`, a slug and meaning
list for the next extraction prompt (`kgg/cli.py:331-338`). It spans every
scope by design, because promotion counts independent scopes.

## 7. Write Mechanics

Writes are explicit, synchronous and batched per file. Nothing extracts: the
writer, a model or a script, produces the YAML, and the gate does not see the
source text. A run is graded per item, so one bad item is refused while its
siblings apply, and a run-level finding floors every item
(`kgg/checks.py:571-579`). A node is readable as soon as the transaction
commits. No background pass exists.

Dedup is exact identity plus an opt-in near-duplicate check that holds and
never merges. Conflict is a hold unless the item opts into supersession.
Nothing deletes, expires or retracts. Gap promotion edits nothing: it prints
the vocabulary entry and a person edits the file, which changes the schema
fingerprint and orphans approvals granted under the old vocabulary
(`kgg/model.py:275-289`).

Operational cost is one SQLite transaction and one file append per apply, plus
a pairwise lexical scan within each claim slot of every node in the scope,
re-run on each apply (`kgg/engine.py:146-153`).

## 8. Agent Integration

None in the tree. There is no MCP server, no tool definition and no prompt; a
search for the usual markers finds nothing (recorded searches). The contract
with an agent is a file format: the agent writes YAML, and a host runs `kgg
ingest`. The README's own diagram routes "Hold for review" to "Human decision",
and the CLI prints the `kgg approve` command line to whoever ran the ingest
(`kgg/cli.py:88-98`). If the host that runs ingest for an agent is the agent's
own shell, it also holds `approve` and `--approve-all`.

## 9. Reliability, Safety, and Trust

No `SECURITY.md` is in the tree, so findings are stated here. Each was found by
reading; I ran nothing.

**The changed-belief hold is cleared by the writer's own file.** An item whose
content changed is held with *"set supersede:true or approve"*, and with
`supersede: true` it is ALLOW (`kgg/checks.py:399-407`). The flag is a key in
the same item the model produced, and the shipped conformance case uses it to
revise a claim with no approval (`examples/conformance/contradiction-resolution.yaml:38-51`).
`check_protected_guard` still blocks a different owner's protected node, and
that owner is the `--owner` string, `$USER` by default (`kgg/cli.py:60`).

**The other holds are cleared by whoever runs the CLI.** `kgg approve` requires
`--approver` and records it unverified, with no terminal or caller check
(`kgg/cli.py:127`, `:173-180`). `kgg ingest --apply --approve-all` approves
every held item in the same call (`kgg/checks.py:587`), and the apply's audit
entry has no field saying so (`kgg/engine.py:203-210`). The proposal file is
plain JSON whose approvals are honoured when their hashes match
(`kgg/proposals.py:127-150`), so an edit to it is an approval. `human_review`
is withheld on all three: the queue is real and durable, and nothing separates
the reviewer from the producer.

**In a scoped schema the contradiction ledger crosses scopes.** Ledger rows
carry `kind:key` ids and no scope, and `read_contradictions` has no scope
predicate (`kgg/backends/sqlite.py:236-243`). `reconcile_contradictions` scans
the current scope's nodes and compares them with every stored row
(`kgg/engine.py:146-148`). Any active row not re-found is resolved with *"one
side changed, was superseded, or no longer conflicts"*
(`kgg/contradictions.py:285-290`). So an apply in scope B resolves scope A's
open disagreements, and A's next apply reactivates them. Explain in scope B
lists every row naming the same `kind:key`, including A's claim text and
source (`kgg/explain.py:178-195`). No test or case runs contradictions under
`identity: scoped`.

**Provenance merges differently per backend.** SQLite stores `{**prov,
**props}`, so an item's own `source` or `ingested_by` replaces the stamp
(`kgg/backends/sqlite.py:310-323`), and `explain` shows that `source`. Neo4j
stores `{**props, **prov}`, so the stamp wins
(`kgg/backends/neo4j.py:242`, `:254`). The SQLite docstring says merging there
makes the two backends answer `explain` the same way; they do not on this key.

**The audit is tamper-evident on one writer.** `append` reads the last hash,
then opens the file for append, with no lock (`kgg/audit.py:48-59`). Two
concurrent applies can chain to the same predecessor, and `verify` then reports
a break that no edit caused. The README lists cross-process concurrency as not
yet handled. The audit is written after commit, so a failed append leaves
landed nodes that `explain` calls unverified, which is the designed reading.
The chain covers its own file and not the graph: `explain` checks that a node's
run id resolves to an intact entry and hashes none of the node's props, so an
edit to a stored row after the apply still reads as verified.

**Explain's status branch has no producer.** `_integrity` invalidates a node
whose status is not `active` or `unmapped` (`kgg/explain.py:65-67`). No path in
the tree writes another status, so the branch fires only for rows written
outside kgg.

**Domain check packs execute code from the schema directory.** A schema's
`checks:` entry can name a sibling `.py` file, which is imported and run
(`kgg/plugins.py:75-87`). Its path is inside the fingerprint and its body is
not, as the README says.

**Marks withheld.** `trust_state`: the three integrity states are derived per
read and stored nowhere, and the stored `unmapped` status is read by explain
as current and scanned by the contradiction detector, so nothing withholds it.
`bitemporal`: both dates are record time (section 5). `tombstone`: a rejected
gap slug leaves `kgg gaps known` and is not refused on the next ingest, and no
value-keyed record exists for a rejected node. `human_review`: above.

**`audit_log` is withheld on what the record leaves out.** `audit.jsonl` is
hash-chained and append-only, with one entry per apply written after commit
and one per named `kgg approve` (`kgg/audit.py:48-92`, `kgg/engine.py:197-210`,
`kgg/cli.py:176-180`). The apply entry lists each create and supersede, and
carries no field for `--approve-all`, so items cleared by that flag land with
no approval anywhere in the chain (`kgg/engine.py:203-210`). It does not say
whether a supersede was approved or was the writer's own `supersede: true`
(`kgg/engine.py:110`, `kgg/checks.py:399-402`). `kgg gaps promote` and `reject`
write the gap registry with no entry (`kgg/cli.py:352-353`, `:384-385`). Edits
to stored nodes go unrecorded and undetected, because `explain` resolves a
run id and hashes no props (`kgg/explain.py:57-86`). A record that some
mutation paths skip does not hold the mark.

## 10. Tests, Evals, and Benchmarks

`tests/` holds 54 pytest functions in five files: the hash chain, proposals,
SQLite apply paths, hardening (composite identity, scoped identity, rollback,
fail-closed create, approval binding to the schema), and extensions
(vocabulary, gaps, contradictions, explain, near-duplicates).
`tests/test_conformance.py:14-19` runs `kgg conformance`, which executes the 20
cases in `examples/conformance/` and fails an empty run. CI runs pytest on
Python 3.10, 3.11 and 3.12 and the conformance suite as its own job. Neo4j is
not exercised in CI, as the README says. I installed and ran nothing.

The cases are written as refusals with expected per-item actions at each step,
and several pair a negative with a positive on the same store.
`contradiction-resolution.yaml` asserts zero active rows after supersession
and then one resolved row on the all-state read (`:62-67`).
`held-for-approval.yaml` asserts the held claim does not exist on explain's
read after an unapproved apply, then that it does after approval (`:31-48`).
`silent-overwrite.yaml` asserts the prior claim is read back from the version
chain. The first two earn `negative_eval`.

Missing: a case running the ledger and explain under `identity: scoped`; a
case that `--approve-all` leaves a trace; an audit append under concurrency.
No paper or benchmark is referenced (recorded searches).

## 11. For Your Own Build

### Steal

- **Bind an approval to the bytes it approved and the policy it was granted
  under.** Hash the proposal file and the schema plus vocabulary; an edit to
  either orphans the approval instead of riding it.
- **Grade per item, with a run-level floor.** One bad item is refused while
  the rest apply, and a malformed file refuses everything.
- **Write the audit only after the transaction commits,** and let the reader
  report a node with no audit entry as unverified rather than fine.
- **Hold near-duplicate keys; never merge them.** Gate on entropy before
  similarity, and pin the calibration pairs in a test.
- **Make every README guarantee an executable case** that names the claim it
  discharges, and run it as its own CI job.

### Avoid

- **A conflict hold the producer clears with a field in its own output.** Put
  the override where the producer cannot write.
- **An approve-all switch on the write command,** or at least record its use
  in the audit entry it skips.
- **A derived ledger keyed without the partition key** that the rows it
  derives from carry.

### Fit

kgg suits a team that writes model extractions into a graph it already runs and
wants refusals with reasons, and a proposal file a person reads before a held
item lands. It assumes the person and the writer are separated by process,
not by code: the approval is a CLI verb any operator can run under any name.
It is not a memory system for recall, and it has no forget. Multi-tenant use
should wait for a scoped ledger. A single-tenant GTM graph fed by batch
extraction is the shape it was built for.

## 12. Open Questions

- Is `supersede: true` meant to stay writable by the model, or is it a
  trusted-writer field the host should strip?
- Should the ledger's ids and `reconcile` take the identity scope, as nodes do?
- Will `--approve-all` be recorded in the apply's audit entry?
- Which backend's provenance merge is intended, item fields over the stamp or
  the reverse?
- Are the gap-slug and reason-length measurements reproducible from any
  published data?

## Appendix: File Index

- **Storage and schema:** `kgg/backends/base.py`, `kgg/backends/sqlite.py`,
  `kgg/backends/neo4j.py`, `kgg/model.py`.
- **Write path:** `kgg/engine.py`, `kgg/checks.py`, `kgg/proposals.py`,
  `kgg/provenance.py`, `kgg/plugins.py`, `kgg/similarity.py`.
- **Read path:** `kgg/explain.py`, `kgg/contradictions.py`, `kgg/gaps.py`.
- **Audit:** `kgg/audit.py`.
- **CLI:** `kgg/cli.py`.
- **Tests:** `tests/`, `kgg/conformance.py`, `examples/conformance/`,
  `.github/workflows/ci.yml`.

### Recorded searches

Run with `git grep` from the tree root at the pinned revision. Each pattern was
first run against a term it ought to match.

- `git grep -n -E 'DELETE|\.delete|remove_node|def forget' -- .` — no match; control `git grep -c -E 'INSERT|UPDATE' -- kgg` matches `kgg/backends/sqlite.py` 12 times.
- `git grep -n -E "status='[a-z]+'|status=\"[a-z]+\"" -- kgg` — `status='active'` in each backend's supersede only; `create`'s status comes from `kgg/engine.py:112`, `active` or `unmapped`.
- `git grep -n -w -E 'flock|fcntl|lockf|filelock|FileLock' -- .` — no match; control `git grep -c -w -E 'sqlite3|hashlib' -- kgg` matches four files.
- `git grep -n -E 'WHERE scope' -- kgg` — seven lines, all in `kgg/backends/sqlite.py` on nodes, revisions and edges; none on contradictions or gaps.
- `git grep -n -i -E 'mcp|tool_call|@tool|register_tool' -- .` — no match; control `git grep -c -i 'agent' -- README.md` matches 15 lines.
- `git grep -n -E 'approve_all' -- kgg/engine.py` — the signature and the `resolve_actions` call; not in the audit payload.
- `git grep -n -E 'audit\.append' -- .` — `kgg/cli.py:176`, `kgg/conformance.py:200`, `kgg/engine.py:203` and `tests/test_kernel.py`; none in `cmd_gaps`.
- `git grep -n -E 'identity:[[:space:]]*scoped' -- .` — `README.md:226` and `tests/test_hardening.py:49`; no conformance case.
- `git grep -n -i -E 'arxiv|doi|bibtex|citation' -- .` — no match; control as the `agent` search above.
- `git grep -n -i -E 'tombstone|rejected_value|blocklist|denylist' -- kgg` — one comment, `kgg/gaps.py:68`, on non-naming slugs.

## History

**2026-12-15** — [`1e39f39e682ff1dbdb436656a60474b32f33bcda`](https://github.com/kkrlstrm/knowledge-graph-governance/commit/1e39f39e682ff1dbdb436656a60474b32f33bcda) — first report, at 1e39f39 (a README commit adding a platform layer label and status line over v0.2.0, dated 29 September 2026). Two marks: `scope_enforced`, `negative_eval`; `human_review` and `audit_log` withheld ([section 9](#9-reliability-safety-and-trust)). Screened before reading with nothing executed: no auto-run surface and one unpinned dependency surface. Read with `git grep` and `sed`; nothing installed, built or run.
