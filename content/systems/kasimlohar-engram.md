---
title: "engram (kasimlohar)"
eyebrow: "Hash-anchored Markdown memory whose gates are commands the agent is asked to run"
description: "A standard-library Python CLI keeping agent memory as hash-anchored Markdown in Git, with ingress, write and tenant-filtered egress gates run as separate commands."
root: ../..
page_kind: system
source_name: "kasimlohar/engram"
source_url: https://github.com/kasimlohar/engram
archive_name: "kasimlohar--engram"
revision: f55b85166f8b3ed446ebc1c64d1d4d677789a5c9
revision_url: https://github.com/kasimlohar/engram/commit/f55b85166f8b3ed446ebc1c64d1d4d677789a5c9
analyzed_at: 2026-12-14
licence: "Apache-2.0 in LICENSE (the terms without a copyright line), agreeing with pyproject.toml; no rider"
size: "9,078 lines of Python in 25 modules under src/engram, standard library only; validate.py (1,593 lines) and egress.py (989) are the largest; 1,011 lines of tests"
activity: "32 commits by one author, Kasim Lohar, from 9 to 11 December 2026, eleven of them merges of the author's own pull requests; version 0.5.0"
tests: "30 pytest functions in five files under tests/, run by .github/workflows/ci.yml; Neo4j is replaced by an in-memory fake"
capabilities: "bitemporal, scope_enforced, negative_eval"
capability_evidence:
  bitemporal: "wiki nodes and typed edges, through the optional Neo4j projection | templates/schema/engram.yaml:74-89, :167-179, src/engram/validate.py:669-683, src/engram/sync_graph.py:185-189, src/engram/graph_query.py:227-313 | valid_from and valid_to on a node and on each typed edge, written in frontmatter from the source's own dates, beside generated.at as the page's record time; `engram query as-of` and `engram egress graph as-of` keep only nodes and edges valid at the given instant. Limits: both timestamps are writer-declared and no code stamps either; no read asks what the vault recorded at a time; the as-of read needs Neo4j | tests/test_graph_sync_and_query.py:144-169, run against a fake client that re-implements the validity filter in Python rather than the Cypher"
  scope_enforced: "egress read, search and graph | src/engram/egress.py:47-96, :589-595, :719-760, :848-850 | every hit is re-authorised against the node's own frontmatter: its tenant must equal the caller's and the caller's roles must meet its acl, else the hit is dropped and counted in redacted_by_rbac. Limits: tenant and roles are command arguments with no authentication behind them; grep, qmd and `engram query`, which the shipped skill names for retrieval, apply no tenant unless one is passed | tests/test_security_gates.py:161-191"
  negative_eval: "egress read and search, the tenant boundary; egress read, the high-stakes block | tests/test_security_gates.py:161-191, :194-226 | a default-tenant reader is refused partner-settlement-keys.md, which a partner-alpha sec-ops caller then reads; a search for its terms must not return it while redacted_by_rbac shows it was in the populated candidate set; a seeded poisoned node must come back CONSENSUS BLOCKED under --high-stakes | tests/test_security_gates.py"
stack_storage: "files, graph"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A Markdown node of type Concept, Entity, Decision, MOC or ResearchNote with YAML frontmatter: status, trust_tier, tenant, acl, sources with SHA-256, typed edges with optional validity, stale_after; a .claims sidecar binds each claim to a hashed line span of a source"
  storage: "A Git-tracked vault directory: _sources for sanitised evidence and ingress receipts, research for drafts, wiki for canonical nodes, .claims, _archive, _quarantine, _errors/error_book.yaml, _attestations, metrics.jsonl; Neo4j and a qmd index are rebuildable projections"
  retrieval: "egress search runs qmd BM25 or lex plus vec hybrid, or a substring scan when qmd is absent, then re-authorises each hit; egress read opens one path; Neo4j expand, path, as-of and analytics are bounded at three or five hops"
  write: "The host agent writes Markdown with its own file tools; ingress sanitises and stores sources; write-gate is a five-stage check run as a separate command; merge-queue reruns validation and four of the stages before a fast-forward merge"
  update_delete: "Edit in place under Git; supersedes edges with valid_to and status deprecated; resolve apply-merge moves the absorbed page to _archive and rewrites links; no delete command"
  scoping: "tenant and acl in every node's frontmatter, filtered by the egress commands against a tenant and roles the caller passes; engram query takes both as optional"
  integration: "A CLI with twenty subcommands, Claude Code, Antigravity and OpenCode hooks that block edits to _sources and _archive and run validate after a write, four skills, a post-commit reindex hook, and a read-only stdio MCP server over the graph queries"
  background: "None scheduled; dream, consolidate and reindex are commands, dream and consolidate in a throwaway Git worktree"
  trust: "trust_tier trusted, semi-trusted or untrusted from the ingress allowlist, capped by the cited sources' tiers at the write gate; claim span hashes recomputed by validate; an untrusted node is blocked only under --high-stakes"
  strengths: "Claim-to-line-span SHA-256 sidecars that fail validation when a source drifts; a per-hit tenant and acl re-check on every egress read; deterministic, model-free gates with fail-closed defaults; a merge queue that re-validates the rebased tree"
  risks: "The write gate is not on the write path: the hook lets the agent write wiki directly and the gate's PASS writes nothing; tenant, roles and source trust are caller-declared; the quarantine lesson file is written in a format its reader does not parse; error-book rules close on runs that never checked them"
---

## 1. Executive Summary

engram is a command-line toolkit, standard-library Python, that keeps a coding
agent's long-term knowledge as Markdown nodes in a Git repository. The notable
part is evidence binding: each claim in a `.claims` sidecar carries the SHA-256
of the exact source lines it rests on, and validation fails when those lines
change. The weak part is that its gates are commands the agent is asked to run.
The installed hook lets the agent write `wiki/` directly, and the five-stage
write gate prints PASS and writes nothing.

The rest of the design follows from one choice: the host agent does all the
writing and the package only checks. There is no model call anywhere in
`src/engram`. Ingress sanitises and hashes a source; validate checks schema,
links, hashes, staleness and an instruction budget for `AGENTS.md`; egress
re-authorises every retrieved node against its own tenant and ACL before
wrapping it in a random nonce. Three marks: `bitemporal`, `scope_enforced` and
`negative_eval`. The repository is three days old at the pin, all of it from
one author.

## 2. Mental Model

A memory is a page. A `Concept`, `Entity`, `Decision` or `MOC` node in `wiki/`,
or a `ResearchNote` draft in `research/`, with frontmatter declaring its sources
by path and hash, its trust tier, tenant, ACL and a `stale_after` instant
(`templates/schema/engram.yaml:14-47`, `:64-131`). Beneath the page, a sidecar
in `.claims/` lists claims, each bound to a `#Lstart-Lend` span of a file in
`_sources/` and the hash of those lines (`src/engram/validate.py:1030-1196`).
The page is what the agent reads; the sidecar is what makes it checkable.

**How a page becomes a belief.** The agent writes it. Skills tell it to ingest
the source through `engram ingress`, draft in `research/` with `status: draft`,
bind claims, then promote to `wiki/` after `engram write-gate` passes
(`integrations/common/skills/engram-ingest/SKILL.md:11-15`). A `stable` page in
`wiki/` must carry a `verified` entry, a `human:<id>` or `process:<id>` string
and a time (`src/engram/validate.py:621-624`, `:649-667`). No code writes
`verified`, `generated` or `valid_from`: every lifecycle field is authored.

**How it stops being one.** Four ways, none of them a delete. A newer decision
declares `supersedes` and the old one is set `deprecated` with a `valid_to`, as
the demo's decisions 0001 and 0002 show
(`examples/demo-vault/wiki/decisions/0001-adopt-token-bucket-limits.md:4-9`). A merge moves the absorbed page into
`_archive/` and rewrites every link to it (`src/engram/resolve.py:295-347`). A
passed `stale_after` fails validation with `STALE:` (`src/engram/validate.py:685-694`).
A source edit under a claim makes the claim stale and the page fails the run
(`src/engram/validate.py:1150-1172`). Only the merge takes a page out of what
egress serves; the other three leave it readable, marked in its own
frontmatter or reported by validate.

**Conflict is text.** A disagreement is a `> CONFLICT:` callout naming both
sources. Validate warns on any callout without a `Resolution:` line
(`src/engram/validate.py:906-953`), and the write gate refuses one unless the
caller passes `--human-conflict-approved` (`src/engram/write_gate.py:196-209`).
The resolution is another line of Markdown the agent can write.

```mermaid
%% caption: the agent writes the vault with its own file tools; the hook guards only the evidence folders, the write gate is a separate check, and the tenant filter sits on the egress commands
flowchart TD
  ext["External text"] --> ing["engram ingress<br/>caller names the URI"]
  ing --> src["_sources/ + receipt<br/>tier from allowlist"]
  src --> edit["Agent Edit or Write<br/>on a vault path"]
  edit --> hook{"pre-write hook"}
  hook -->|"_sources or _archive"| blocked["Blocked"]
  hook -->|"wiki or research"| node["Node + .claims sidecar<br/>valid_from, trust_tier,<br/>tenant, acl"]
  node ~~~ gate
  gate["engram write-gate<br/>five stages, when run"]
  gate -.->|"PASS writes nothing"| node
  node --> mq["merge-queue<br/>validate + stages 1, 2, 3, 5"]
  mq --> main["main branch"]
  main --> eg["engram egress<br/>tenant and acl per hit"]
  main --> raw["grep, qmd, engram query<br/>no tenant unless passed"]
  eg --> ctx["Agent context,<br/>nonce-wrapped"]
  raw --> ctx
  eg -.->|"--high-stakes block"| q["Record in _quarantine/<br/>node stays in wiki/"]
```

## 3. Architecture

One Python package, `engram`, with `dependencies = []` and one console script
(`pyproject.toml:36`, `src/engram/cli.py:31-64`). Twenty subcommands dispatch to
one module each. Everything durable is files in the vault directory, which is
meant to live in a Git repository, normally as `engram/` inside the project the
agent works on.

Two projections are optional and rebuildable. `qmd`, an external Node tool,
indexes the vault for BM25 and hybrid search; `reindex` registers one collection
for the vault and one per `wiki/tenants/<t>` directory if any exist
(`src/engram/reindex.py:48-63`). Neo4j 5 holds a graph of documents, sections,
sources and typed edges, synced by content hash and deleted when the Markdown
is (`src/engram/sync_graph.py:218-251`), reached over its HTTP API with
`urllib` (`src/engram/neo4j_client.py:67-78`).

Git is part of the runtime, not only storage. `dream` and `consolidate` create a
worktree under `.worktrees/` on a new branch and remove it if nothing changed
(`src/engram/dream.py:189-216`, `src/engram/consolidate.py:99-144`), and
`merge-queue` serialises integration behind a `mkdir` lock in `.git`
(`src/engram/merge_queue.py:38-56`).

### Deployment and ergonomics

Nothing has to run for the core: validate, ingress, write-gate, egress over the
substring fallback, dream and error-book work on a bare directory. Hybrid search
needs Node.js 22 and `qmd`; graph traversal and as-of need Neo4j, for which a
`docker-compose.yml` binds 127.0.0.1 with a default password of
`engram-local`. No API key is needed to store anything, because nothing here
calls a model. Install is `pip install -e .` from a clone. The store is plain
Markdown, YAML and JSON that opens in Obsidian and can be repaired by hand, at
the cost of recomputing hashes. The GitHub Actions template installs
`pip install engram` (`integrations/github-actions/engram-ci.yml:12`); whether
that PyPI name is this project cannot be told from the tree.

## 4. Essential Implementation Paths

**Capture.** `ingress.ingest` matches the caller's `--source-uri` against
`schema/allowlist.yaml` with `fnmatch`, deny by default, and takes the tier the
first matching rule names (`src/engram/ingress.py:57-76`). It strips zero-width,
bidi, HTML comments, hidden CSS and suspicious base64, redacts keys, tokens,
SSNs, emails and phone numbers (`:92-144`), and writes
`_sources/<date>-<slug>.md` and a receipt in `_sources/.ingress/` (`:185-205`).
The URI is a label: nothing fetches it.

**Promotion.** `write_gate.check_candidate` runs five stages against a
candidate file and a target path (`src/engram/write_gate.py:212-248`):

1. ingress flags on the cited sources are resolved;
2. every source exists with a matching hash, and every claim span matches;
3. the declared tier is no higher than the weakest tier the sources' ingress
   receipts record, and no lower than the page it would overwrite;
4. a review JSON names a `reviewer_model` different from the extractor and
   says `approve`;
5. no conflict callout is open.

A failure copies the candidate and a JSON reason into `_quarantine/` (`:32-65`).
A pass prints a line and returns 0 (`:331`). The caller then writes the file.

**Integration.** `merge-queue` refuses changes to `log.md`, `AGENTS.md` or
`wiki/mocs/` without a flag and changes outside a declared `--owns` list,
rebases, runs `validate_vault` and `check_ci` on the rebased tree, and merges
fast-forward (`src/engram/merge_queue.py:101-149`). `check_ci` reruns stages 1,
2, 3 and 5 over every committed `wiki/` page; stage 4, the review, has no
committed artifact to check (`src/engram/write_gate.py:251-275`).

**Retrieval.** `egress_search` asks qmd for `max(limit*4, 15)` hits, capped at
50, or scans `wiki/` and `research/` for query terms when qmd is absent, then
calls `_authorize_doc` on each hit and drops the ones it refuses
(`src/engram/egress.py:547-626`). `egress_read` does the same for one path
(`:398-502`). `egress_graph` runs the Neo4j query with the tenant
and roles and, for expand and as-of, re-authorises the returned documents from
disk (`:696-845`).

**Context assembly.** Each returned snippet is wrapped in
`<<<RECALLED_MEMORY_NONCE_<hex> path= trust_tier= tenant=>>>` and its closing
twin, with 16 random bytes per read (`src/engram/egress.py:99-107`). Nothing
injects memory on its own: the Claude Code `SessionStart` hook for `compact`
prints a two-line reminder to load the skill (`src/engram/hook.py:18-21`,
`:158-160`).

**Correction.** By editing the page, adding a `supersedes` edge and
deprecating the old one, or by `resolve apply-merge` (`src/engram/resolve.py:295-347`).
`resolve apply-different-from` writes a symmetric `different_from` edge, which
the duplicate scorer then skips for that pair (`src/engram/resolve.py:166-168`).

**Maintenance.** `dream` finds broken bundle links and repairs the unambiguous
ones, recomputes claim hashes, audits MOC coverage and page-size budgets, and
scores duplicate pairs, all in a worktree, opening a GitHub pull request with
`--open-pr` (`src/engram/dream.py:219-393`). `error-book` keeps recurring
failures as prompt constraints that retire after clean runs
(`src/engram/error_book.py:142-387`).

## 5. Memory Data Model

The schema is LinkML in `schema/engram.yaml`, compiled to JSON Schema and SHACL
by `compile-schema`, and validated by a hand-written subset JSON Schema checker
(`src/engram/validate.py:495-570`). Required on every node: `type`, `title`,
`status`, `generated`, `stale_after`, `trust_tier`, `tenant`, `acl`, `sources`
(`templates/schema/engram.yaml:64-131`).

- **Status:** `draft`, `stable`, `deprecated`, `archived`
  (`templates/schema/engram.yaml:28-38`). Only `export-catalog` filters on it,
  exporting `stable` pages that carry `verified`
  (`src/engram/export_catalog.py:47-53`).
- **Trust tier:** `trusted`, `semi-trusted`, `untrusted`, ranked 2, 1, 0
  (`src/engram/ingress.py:21`).
- **Time:** `generated.at` for when the page was written; `valid_from` and
  `valid_to` on the page and on each typed edge for when it held
  (`templates/schema/engram.yaml:74-89`, `:167-179`); `stale_after` for when it
  must be re-verified.
- **Edges:** `depends_on`, `supersedes`, `contradicts`, `related`, `same_as`,
  `different_from`, each a path or a `{target, valid_from, valid_to}` mapping
  (`src/engram/validate.py:380-413`).
- **Claims:** `{id, span, span_sha256, status}`, the span a bundle path with a
  line range (`src/engram/validate.py:999-1023`).
- **Scope:** `tenant` a string and `acl` a list of role names. The graph sync
  defaults a missing tenant to `default` (`src/engram/sync_graph.py:183`), while
  egress refuses a node whose tenant is empty (`src/engram/egress.py:84-85`).

Beside the nodes sit four logs of different kinds. `_errors/error_book.yaml`
holds failure entries with a five-value status. `_attestations/` holds receipts
whose digest is an unkeyed SHA-256 of the record's own fields
(`src/engram/attest.py:22-24`, `:98-100`), so `attest verify` proves the
record is self-consistent, not who wrote it. `metrics.jsonl` is appended by
ingest, quarantine, egress, dream, error-book and attest events
(`src/engram/metrics.py:15-24`). `log.md` is prose the agent is told to append.

## 6. Retrieval Mechanics

Retrieval is tool-mediated: the agent decides to call it. The shipped skill
names five routes. The first three are `grep`, `qmd search` and `qmd query`;
the fourth is following links by hand; the fifth is `engram query` and
`engram egress` (`integrations/common/skills/engram/SKILL.md:13-19`). The
Claude Code and Antigravity MCP examples register qmd's HTTP server directly
(`integrations/claude-code/mcp.example.json:1-8`). The vault's own `AGENTS.md`
template routes conceptual recall through `engram egress search --mode hybrid`
instead (`templates/AGENTS.md:37-38`).

The tenant and ACL filter therefore runs where egress runs. `_authorize_doc`
reads the node's frontmatter from disk for every hit, so a stale index cannot
leak a node whose ACL changed (`src/engram/egress.py:47-96`). A path outside
`wiki/` and `research/`, such as a raw source, is readable only by
`engram-admin` in tenant `default` (`:60-70`). `engram query` takes `--tenant`
and `--roles` as optional filters (`src/engram/graph_query.py:574-576`).

Ranking is qmd's or, without it, ten points per distinct query term present
plus the raw count, over the whole node file (`src/engram/egress.py:512-544`).
There is no fusion inside engram, no recency term and no reranker; the hybrid
call passes `--no-rerank` (`:571`). Graph reads are bounded: three hops for
expand and as-of, five for path, 100 results (`src/engram/graph_query.py:25-27`).

`--high-stakes` adds three checks per candidate, run in a thread pool: hidden
characters, HTML comments and claim-hash drift, plus any `untrusted` node; the
built-in signatures and the lesson file's; and footnotes that name no declared
source (`src/engram/egress.py:134-222`). Any reason blocks the node, appends a
line to `_quarantine/lessons.md` and writes a JSON record (`:225-257`). The node
file stays in `wiki/`, and a read without the flag returns it.

The lesson file does not feed back. The loader keeps only lines shaped
`` - `sig:<name>`: `<regex>` `` (`src/engram/egress.py:25`, `:114-131`); the
recorder writes `` - `<timestamp>` node=`<path>` reasons=… ``
(`:238-241`). No line the recorder writes matches the loader, and the four
signatures `init` seeds share names with the built-ins and are skipped as
duplicates (`src/engram/init_vault.py:42-53`, `src/engram/egress.py:115-125`).

Failure modes follow from the design. A search that falls back to the
substring scan returns a five-line window around the first line containing a
query term. A `deprecated` or `draft` page comes back like any other, carrying
its status only in the page text, since the wrapper header names path, tier
and tenant.

## 7. Write Mechanics

Writes happen in the hot path, by the agent, with its own file tools. The
pre-write hook blocks `Edit` and `Write` on `_sources/` and `_archive/` and
returns 0 for every other vault path (`src/engram/hook.py:172-179`); the
post-write hook runs `validate --file` and reports findings as context, also
returning 0 (`:181-211`). A page lands in `wiki/` whether or not `write-gate`
ran.

Ingress overwrites. The destination is `_sources/<date>-<slug>.md` for the
UTC day of the ingest, written with `write_text`, so a second ingest under the
same slug on the same day replaces the source and its receipt
(`src/engram/ingress.py:179-205`). Every page citing the first version then
fails validation with `SOURCE DRIFT`, which is the hash binding doing its job
on the store's own write.

Deduplication is offline. `resolve` scores page pairs from typed-neighbour
Jaccard, untyped-neighbour Jaccard and lexical overlap, with vetoes for MOCs,
supersession, contradiction and numbered decisions
(`src/engram/resolve.py:114-219`). It proposes; `apply-merge`,
`apply-same-as` and `apply-different-from` are separate verbs.

The error book is procedural memory for the agent's own mistakes. A failure
recorded twice gets a constraint text and status `constrained`
(`src/engram/error_book.py:206-211`), and `ingress` and `dream` prepend active
constraints to their output (`src/engram/ingress.py:217-219`,
`src/engram/dream.py:245-246`). `verify_and_close` raises the clean streak of
every active entry in scope whose root cause is not in the run's failure set,
and closes it at three (`src/engram/error_book.py:353-375`). `dream` reports
only three causes (`src/engram/dream.py:286-292`), so an entry about any other
cause, such as a `factual_extraction` error, closes after three dream runs that
never examined it.

### Operational cost

Nothing blocks on a model, because none is called. A write costs the agent's
own tokens to produce the page, sidecar hashes and review JSON. A page is
retrievable by the substring fallback the moment it is on disk, and by qmd or
Neo4j after `reindex`, which the post-commit hook starts in the background
(`integrations/common/post-commit:20-24`). `validate` and `dream` re-read and
re-hash the whole vault on every run. A read returns `limit` snippets, five by
default; `egress read` returns the whole file.

## 8. Agent Integration

`engram integrate` installs per-platform kits without overwriting existing
files: a pointer `CLAUDE.md` or a `CLAUDE.engram.md` beside an existing one,
merged hook entries, four skills, and an optional post-commit hook. It marks
`engram-ingest` and `engram-dream` with `disable-model-invocation: true`
(`src/engram/integrate.py:25-30`), which in Claude Code keeps the model from
invoking those skills on its own.

The agent's agency is total. It holds a shell, so every subcommand is in reach,
including `write-gate --human-conflict-approved`, `egress --roles engram-admin`
and `error-book verify`. The integration's guard is the pre-write hook on the
two immutable folders, matched on the tool's path argument
(`src/engram/hook.py:56-134`); a shell command writing there is not seen by it.

The read-only MCP server exposes `graph_expand`, `graph_path`, `graph_as_of`
and `graph_analytics` over stdio with read-only annotations
(`src/engram/graph_mcp.py:12-70`). Adapting the kit to another agent needs only
a hook that passes a file path on stdin.

## 9. Reliability, Safety, and Trust

**Provenance is the strong part.** A source is hashed at ingest, the hash is
recorded on every page citing it, and each claim is pinned to a line range by
its own hash. Drift under any of them is a validation error, and a page that
claims `verified` with a stale claim is a separate error
(`src/engram/validate.py:1186-1193`). The binding is to bytes: a whitespace
change to a cited source line invalidates every claim on it.

**Trust is declared, then bounded.** The tier comes from the URI string the
caller passes to ingress (`src/engram/ingress.py:170-175`, `:230`). The write
gate keeps a page's declared tier at or below the weakest tier its sources'
ingress receipts record, and refuses to overwrite a higher-tier page with a
lower one (`src/engram/write_gate.py:132-159`). Both checks run at `write-gate` and in
`merge-queue`, not on the agent's write, although `SECURITY.md:15` describes
the gate as blocking canonical `wiki/` writes.

**The review stage checks a string.** Stage 4 compares `reviewer_model` with
`extractor_model`, case-folded, and requires `verdict: approve` in JSON the
caller supplies inline or by path (`src/engram/write_gate.py:164-193`,
`:284-285`). Nothing establishes that a second model produced it. `human_review`
is withheld: the conflict approval is a flag on the same command
(`:287`), `verified: human:<id>` is a string in frontmatter, and the agent can
write the `Resolution:` line that closes a conflict. The nearest thing to a
person in the loop is `dream --open-pr`, a GitHub pull request carrying the
dream pass's link repairs (`src/engram/dream.py:333-357`).

**Scope holds on egress and nowhere else.** The `scope_enforced` mark rests on
`_authorize_doc`, applied per hit on read, search and both filtered graph
verbs. Tenant and roles are arguments: the boundary separates callers who
pass different values, and an agent with a shell picks its own. `SECURITY.md`
describes the filter as keyed on the caller's tenant and roles
(`SECURITY.md:18`), which is accurate for egress.

**Trust state is withheld.** `trust_tier` is discrete, and under
`--high-stakes` an `untrusted` node is blocked
(`src/engram/egress.py:174-175`). Without the flag the tier is a label in the
wrapper header, and `status: deprecated` filters only the catalog export. The
tier is also a property of the cited source's claimed origin rather than of the
claim, and nothing moves a node between tiers but an edit.

**Audit is withheld.** `metrics.jsonl` is append-only and records ingests,
quarantines, error-book transitions and attestations, but not a write to a
`wiki/` page, which is the memory. Git history is the record of those, and
`log.md` is prose the agent appends by instruction.

**Tombstone is withheld.** `different_from` is a durable record of a rejected
merge, consulted by the duplicate scorer, and keyed on two page paths rather
than on a value. Quarantine records are written and counted
(`src/engram/metrics.py:27-31`) and read by nothing on a write path.

**Concurrency** is handled by convention plus two locks. The merge queue's lock
is an atomic `mkdir`; the consolidate partition check reads existing lock files
and then writes its own, so two starts in the same instant can both pass
(`src/engram/consolidate.py:83-93`).

## 10. Tests, Evals, and Benchmarks

The suite is 30 pytest functions, run on every push by
`.github/workflows/ci.yml:33-34`, followed by validate, schema drift, attest
verify, export and the benchmark on the demo vault. I ran none of it.

What is tested against product code:

- ingress stripping and redaction, and a denied URI
  (`tests/test_security_gates.py:17-49`);
- the write gate's stage 3 refusal, stage 4 fail-closed on bad JSON and on a
  same-model review, and a full pass (`:52-158`);
- the egress tenant boundary and the high-stakes block (`:161-226`);
- claim-span drift, orphan and duplicate detection and the instruction budget
  (`tests/test_validate_and_schema.py`);
- the error-book lifecycle, dream link repair, attestation tamper detection,
  catalog filtering and a merge queue in a temporary Git repository
  (`tests/test_tier5_workflows.py`);
- hook exit codes per platform (`tests/test_integrations.py`).

The negative cases are non-vacuous. The search case asserts the partner node
is absent from hits and that `redacted_by_rbac` is at least one; the partner
node is the demo vault's only non-default tenant, so the count proves it was in
the candidate set and dropped. The read case pairs the refusal with a
successful read of the same file by the authorised caller.

The graph tests do not reach Neo4j or its Cypher. `FakeNeo4jClient` matches
substrings of each statement and returns Python-computed rows, including its
own validity filter for as-of (`tests/test_graph_sync_and_query.py:16-128`). The
as-of assertions test the fake's semantics; the RBAC clause and validity
predicates in `graph_query.py` are not executed by any test.

The benchmark, `engram bench`, runs ten golden tasks on the demo vault
(`examples/demo-vault/eval/golden_tasks.yaml`). Accuracy is the share of
expected strings present in the assembled context, with no answer generated
(`src/engram/benchmark.py:249-259`). Citation alignment is zero for the grep and
decomposition baselines by construction, since both hard-code
`verified_claims` to 0 (`:84`, `:132`). The compile cost
behind the README's break-even figure (`README.md:172`) is estimated as 1.25
times the source token count, floor 1,000, unless metrics recorded one
(`:294-315`). The vault
and the tasks come from the same author, so the numbers describe the pipeline
running rather than a comparison.

No paper is cited in the tree. A-MemGuard and MINJA are named in the README and
`SECURITY.md` without a reference. The "3-path parallel consensus" they
describe (`README.md:178`) is the three deterministic checks in section 6.

Tests to want: the write gate on the agent's actual write path; the Cypher
against a real Neo4j; a lesson recorded by egress and matched on the next read;
an error-book entry outside dream's three causes staying open through dream
runs.

## 11. For Your Own Build

### Steal

- **Bind each claim to a hashed line span of its source**, stored beside the
  page, and fail validation when the span moves. It turns "the source changed"
  from a silent drift into a build error, and costs no model.
- **Re-authorise every hit from the record itself, not the index.** Reading
  tenant and ACL from frontmatter per hit means a stale qmd or Neo4j index
  cannot serve a node whose ACL changed.
- **Cap a page's trust at its weakest cited source**, and refuse a lower-tier
  overwrite of a higher-tier page.
- **Wrap recalled text in a per-read random delimiter** that carries path, tier
  and tenant, so the reader can tell memory from instruction.
- **Re-validate the rebased tree in the merge queue**, not the branch, before a
  fast-forward.

### Avoid

- **A gate the writer is asked to call.** If the agent writes the store with its
  own tools, the gate belongs in the hook that sees the write, or the store
  belongs where only the gate can write.
- **A review stage that checks names in JSON the caller supplies.** It guards
  against a slip, not against the producer approving itself.
- **A defence whose recorder and loader disagree on format.** Add one test that
  records an anomaly and asserts the next read matches it.
- **Retiring a rule on runs that did not test it.** Count a clean run only for
  causes the run checked.
- **Testing a query language against a fake that re-implements it.** The fake
  checks itself.

### Fit

This suits one developer or a small team that already keeps decisions in a Git
repository and wants the agent's notes held to the same review as code, with
hashes rather than trust standing behind each claim. The maintenance budget is
real: every claim needs a span and a hash, and every source reformat
invalidates them. It is not a multi-tenant access boundary while tenant and
roles come from the caller. Anyone wanting automatic recall or extraction
should choose another system: here the agent does all of that, and engram checks its work.

## 12. Open Questions

- Will the write gate move into the pre-write hook, or the vault behind a
  writer only the gate holds, so that stages 4 and 5 bind the write?
- Is the lesson recorder meant to write `sig:` lines, and should a blocked
  node also leave `wiki/` or change status?
- Is `pip install engram` in the Actions template this project's PyPI name?
- Should `verify_and_close` take the set of causes a run checked, not only the
  set that failed?
- Will the graph tests run against the Neo4j the compose file starts?

## Appendix: File Index

- **Storage and schema:** `templates/schema/engram.yaml`,
  `src/engram/compile_schema.py`, `src/engram/init_vault.py`,
  `src/engram/sync_graph.py`, `src/engram/neo4j_client.py`.
- **Write path:** `src/engram/ingress.py`, `src/engram/write_gate.py`,
  `src/engram/hook.py`, `src/engram/resolve.py`,
  `integrations/common/skills/engram-ingest/SKILL.md`.
- **Validation:** `src/engram/validate.py`, `src/engram/attest.py`.
- **Retrieval and context:** `src/engram/egress.py`, `src/engram/graph_query.py`,
  `src/engram/graph_mcp.py`, `src/engram/reindex.py`,
  `integrations/common/skills/engram/SKILL.md`, `templates/AGENTS.md`.
- **Maintenance:** `src/engram/dream.py`, `src/engram/consolidate.py`,
  `src/engram/merge_queue.py`, `src/engram/error_book.py`,
  `src/engram/export_catalog.py`, `src/engram/metrics.py`.
- **Integration:** `src/engram/integrate.py`, `integrations/`.
- **Tests and evals:** `tests/`, `src/engram/benchmark.py`,
  `examples/demo-vault/eval/golden_tasks.yaml`, `.github/workflows/ci.yml`.

### Recorded searches

Run from the tree root at the pin. Where a search is meant to find nothing,
a control shows the pattern matching something.

- `git grep -n -i -E 'openai|anthropic|litellm|ollama|requests\.|urllib\.request|http\.client' -- src` — only `src/engram/neo4j_client.py:9`, `:67`, `:78`, the Neo4j HTTP client; no model call. Control: `git grep -c -i -E 'urllib' -- src` matches two files.
- `git grep -n -E 'check_candidate'` — the definition, the CLI at `src/engram/write_gate.py:316`, and four calls in `tests/test_security_gates.py`; no caller in `hook.py` or any integration.
- `git grep -n -E 'write_gate|write-gate' -- src/engram/hook.py integrations/opencode/plugins/engram.js` — no match. Control: the same pattern over `src/engram/merge_queue.py` matches.
- `git grep -n -E 'check_ci|write-gate --ci'` — `src/engram/merge_queue.py:128`, the CLI at `src/engram/write_gate.py:293`, and the README; the vault CI template does not call it.
- `git grep -n -E 'verified' -- src | grep -v -E 'verified_claims|is_verified'` — readers in `validate.py` and `export_catalog.py`, the JSON Schema entry in `compile_schema.py`, and help strings; no writer.
- `git grep -n -E 'valid_from' -- src | grep -v -E 'graph_query|sync_graph'` — parsing and validation in `validate.py`, schema in `compile_schema.py`, export and benchmark reads, an MCP tool description; no code assigns it.
- `git grep -n -E '_quarantine' -- src` — writers in `write_gate.py` and `egress.py`, the file count in `metrics.py:27-31`, scaffold entries in `init_vault.py` and `validate.py`, the lesson loader at `egress.py:117`; nothing reads a JSON record's content.
- `git grep -n -E 'LESSON_SIG_RE|lessons' -- src` — the pattern at `egress.py:25`, the loader at `:114-131`, the recorder at `:233-243`, the seed in `init_vault.py`.
- `git grep -n -E 'log\.md' -- src` — the seed in `init_vault.py:216`, partition guards in `consolidate.py:26` and `merge_queue.py:103`, link roots and a required path in `validate.py`; no code appends to it.
- `git grep -n -i -E 'arxiv|bibtex|@article|@misc|citation\.cff|doi\.org'` — only the arXiv allowlist rule in `templates/schema/allowlist.yaml:16` and its demo copy, which also serve as the control.
- `git grep -n -E '"status"|\.status|status ==|status !=|deprecated|archived' -- src | grep -v error_book` — the only read that excludes on node status is `export_catalog.py:48`; `graph_query.py:443` flags a supersession whose target is not deprecated.

## History

**2026-12-14** — [`f55b85166f8b3ed446ebc1c64d1d4d677789a5c9`](https://github.com/kasimlohar/engram/commit/f55b85166f8b3ed446ebc1c64d1d4d677789a5c9) — first report, at `f55b851` (a README punctuation fix, dated 11 December 2026, after the 0.5.0 release merges of 10 December). Three marks, `bitemporal`, `scope_enforced` and `negative_eval`, with `human_review`, `trust_state` and `audit_log` withheld in [section 9](#9-reliability-safety-and-trust). Screened before reading: `tests/conftest.py` as the one auto-loaded surface, one dependency file inside the cooldown and one unpinned surface. Read with `git grep` and `sed`; nothing installed, built or run.
