---
title: "legends-empire"
eyebrow: "A Markdown vault an agent writes only through hash-locked, journaled transactions, with frontmatter facts that stay draft until a bundle certifies them"
description: "A standard-library Python vault engine: agent-composed Markdown writes applied as hash-locked, journaled transactions, BM25 search, and frontmatter facts gated by certification."
root: ../..
page_kind: system
source_name: "avalonreset/legends-empire"
source_url: https://github.com/avalonreset/legends-empire
archive_name: "avalonreset--legends-empire"
revision: 93d24a513004c67f90394bd4a4aae2f472f9e745
revision_url: https://github.com/avalonreset/legends-empire/commit/93d24a513004c67f90394bd4a4aae2f472f9e745
analyzed_at: 2026-12-19
licence: "MIT in LICENSE with the copyright line of the claude-obsidian upstream, NOTICE naming the fork's author, agreeing with CITATION.cff and the marketplace manifest; no third-party runtime code; no rider"
size: "27,606 lines of Python in 32 files under claude_empire, 4,294 in 18 files under legends_vault_steward and 6,612 in 19 files under scripts; 27,997 lines of tests in 67 files plus fixtures"
activity: "101 commits from 5 September to 10 December 2026, 63 by Benjamin Samar and 38 under avalonreset or Avalon Reset; version 0.4.4, tagged v0.4.4 on 2 December 2026, three README and funding commits before the pin"
tests: "886 test functions in 63 Python test files plus 4 shell test scripts, each file run in isolation by make test; test.yml runs make test on Ubuntu and macOS for Python 3.11 to 3.14 on pushes and pull requests to main, and a 24-file subset on Windows"
capabilities: "trust_state, audit_log, negative_eval"
capability_evidence:
  trust_state: "ontology facts in note frontmatter, read by ontology need | claude_empire/ontology.py:668-765, :1061-1150, claude_empire/cli.py:436-451 | a fact key listed in a note's certified_owner or certified_evidence list is certified, every other fact is draft, and the index derives stale from review_after or a failed evidence hash and conflict from disagreeing values; need returns ok false with exit 10 for draft, 12 for conflict and 13 for stale, so an automated step can refuse to act on it | tests/test_ontology.py:152-188 (missing 11, stale 13, draft 10 on one fixture). Limits: the BM25 search, ask and the session-start hot cache do not consult the state, and the agent can prepare and apply a certification itself"
  audit_log: "the transaction runtime, one record per applied operation under .vault-meta/transactions | claude_empire/transaction.py:4050-4114, :5163-5275, :5038-5042 | apply_bundle writes bundle.json, then journal.json with each path's original and new SHA-256, the operation type, the approval hash and epochs, then changed-paths.json at commit; a prior completed operation id with another bundle is refused, the directory is reserved from every bundle's writes, and no product code removes a completed record; backups/ keeps each replaced file's prior bytes | tests/test_transaction.py:1727-1742 (operation id reuse refused). Limits: no actor is recorded, the journal file is rewritten through prepared, applying and complete, the store is a gitignored local directory, and edits made outside the engine are not seen"
  negative_eval: "the hybrid retrieval script and the session-start injection | tests/test_retrieve.py:980-1040 | a page is chunked and indexed, then deleted; retrieve must return no candidate and report stale_candidates_skipped as 1, which proves the BM25 stage found the page and the currency check removed it | same; tests/test_hooks.py:104-158 (a project config naming another vault must not inject that vault's hot cache, and the same vault is injected once consent names it exactly)"
stack_storage: "files"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A Markdown note in wiki/ written by the agent, with flat frontmatter; optional entity_id, fact.* keys and certification lists turn it into ontology records; immutable source bytes in .raw/; a source ledger and a claim ledger as JSON beside the notes"
  storage: "Plain files in a user-chosen vault: wiki/ notes, .raw/ content-addressed captures, wiki/meta/ledgers/*.json; .vault-meta/ holds transaction journals with backups, the ontology index, BM25 index, chunk files, the capture queue and locks"
  retrieval: "Okapi BM25 over paragraph chunks of wiki pages with optional per-chunk prefixes, a page-hash currency check that drops stale chunks, optional cosine rerank on a local Ollama embedding model, dedupe by page; separately a deterministic entity, alias and fact lookup over the ontology index"
  write: "No model in the core. The agent composes a transaction bundle of create or replace writes with expected prior hashes, runs inspect for an approval hash and apply with it; the engine locks the vault, journals, backs up, writes atomically and rolls back on failure"
  update_delete: "A write replaces a file only when its expected hash matches; no delete mode exists, .raw/ payloads are create-only, capture never removes inbox files, and the deletion-proposal helper has no caller outside tests"
  scoping: "One vault per directory, chosen by flag, environment variable or workspace config; no scope key on any record; ontology roots and exclusions decide which notes are indexed as facts"
  integration: "A CLI routed through the separate cto-legends router; SessionStart hook that injects wiki/hot.md only under an explicit environment opt-in, and a Stop hook that reports interrupted transactions; standalone retrieval scripts"
  background: "None scheduled. Capture runs as a durable queue with claim tokens and stale-lock recovery; index and chunk builds run on demand; optional Git checkpoint of one completed transaction"
  trust: "Ontology facts are draft, certified-owner, certified-evidence, stale or conflict, and need refuses all but certified; claim-ledger assessments are validated on write and read by no retrieval path; retrieved and injected text is labelled as data"
  strengths: "Every product-mediated mutation is a hash-locked, journaled, recoverable transaction with a per-operation record and backups; raw evidence is create-only; certified facts pin their evidence by content hash"
  risks: "The approval hash is printed to the same caller that applies it, so plan review is a convention; nothing can delete a note, and every replaced version stays in transaction backups; search ignores fact state and note status"
---

## 1. Executive Summary

legends-empire is a fork of `claude-obsidian` that turns a folder of Markdown
into a vault a coding agent writes through one engine. The agent drafts a JSON
bundle of whole-file creates and replaces, each pinned to the file's expected
prior SHA-256. The engine locks the vault, journals the plan, backs up every
file it replaces, writes atomically and rolls back on any failure. The notable
part is that engine, and the fact layer built on it. Frontmatter facts are
draft until a bundle lists them as owner- or evidence-certified, and
`ontology need` refuses a draft, stale or conflicting fact with a distinct
exit code. The weak part is that nothing in the code separates the agent from
the person. The approval hash comes back from the command the agent runs, so
review is a convention. No mode deletes a note, and every replaced version
stays in the transaction store.

**Licence.** The MIT grant in `LICENSE` names only the upstream author,
`AgriciDaniel (AI Marketing Hub)`, and the fork's own copyright sits in a
separate `NOTICE`, so a redistributor needs both files. No rider restricts
analysis, the package bundles no third-party runtime code, and the GPL-2.0 CSS
snippets `ATTRIBUTION.md` lists are not in the tree.

The core is standard-library Python 3.11 with no runtime dependency. Retrieval
is a pure-Python BM25 index over paragraph chunks of wiki pages, optionally
reranked by a local Ollama embedding model, and an LLM-written chunk prefix is
available only behind `--allow-egress`. A large share of the tree serves the
separate AI Marketing Hub Home layout and the release pipeline; neither was
read in depth. `CITATION.cff` describes the software and no paper is cited.

## 2. Mental Model

The vault is the memory and the agent is the only author the code expects. A
**note** is a Markdown file under `wiki/` with flat frontmatter. A **source**
is a byte-exact capture under `.raw/captured/`, named by its SHA-256 and never
replaced (`claude_empire/transaction.py:3729-3737`). Between them sit two JSON
ledgers: a source ledger with a review status per source, and a claim ledger
with an assessment per falsifiable claim (`claude_empire/ledgers.py:39-48`).

A note becomes a belief in one of two ways, and they are not connected. The
first is by being in the vault: search returns any current wiki chunk, whatever
the note's `status` says. The second is through the **ontology**. A note with
`entity_id` or `about` contributes `fact.<field>` keys, and each key's state is
derived on index from two frontmatter lists
(`claude_empire/ontology.py:668-765`):

```text
fact.x present, in no list               -> draft
fact.x in certified_owner                -> certified-owner    (stale once review_after passes)
fact.x in certified_evidence             -> certified-evidence (stale if the evidence hash fails)
two notes disagree, no certified primary -> conflict
certified primary disagrees with others  -> others marked superseded in the index
```

A fact stops being one when its note is replaced without it. Nothing retracts
a whole note: the engine has no delete mode, and the only removal in the
product is rollback of a file the failed transaction itself created
(`claude_empire/transaction.py:3720-3723`, `:4472-4483`).

The claim ledger is a second, stricter vocabulary. An `accepted` claim needs a
review date and fresh, active, non-synthetic support; a high-risk one needs two
independent sources; a contradicted one needs `contested` or adjudication notes
(`claude_empire/ledgers.py:1094-1166`). Those rules run when a transaction
writes the ledger and when lint reads it. No retrieval or injection path reads
an assessment.

```mermaid
%% caption: Every product write is a hash-pinned bundle the agent drafts; certification state lives in frontmatter and only the need gate reads it
flowchart TD
  agent["Agent drafts bundle:<br/>create or replace,<br/>expected prior hash"]
  agent --> inspect["transaction inspect:<br/>validate, return<br/>approval_sha256"]
  inspect -->|"hash returned<br/>to the same caller"| apply["transaction apply<br/>--approved-plan-sha256"]
  apply --> lock["MutationLock on vault;<br/>re-check every hash"]
  lock --> journal["bundle.json, journal.json,<br/>backups/ of old bytes"]
  journal --> write["atomic writes;<br/>rollback on failure"]
  write --> result["changed-paths.json:<br/>record of the operation"]
  write --> notes["wiki/ notes with<br/>fact.* frontmatter"]
  write --> raw[".raw/ captures:<br/>create-only"]
  notes --> index["ontology index:<br/>draft, certified,<br/>stale, conflict"]
  index --> need{"ontology need"}
  need -->|"certified"| ok["exit 0"]
  need -->|"draft, stale,<br/>conflict, missing"| refuse["exit 10 to 13,<br/>ok false"]
  notes --> chunks["chunks with<br/>page_body_hash"]
  chunks --> bm25["BM25 query"]
  bm25 --> cur{"page hash<br/>matches disk?"}
  cur -->|"no"| drop["skipped as stale"]
  cur -->|"yes"| hits["hits, optional<br/>Ollama rerank"]
  notes --> hot["wiki/hot.md"]
  hot -->|"only with<br/>env opt-in"| ctx["SessionStart context,<br/>labelled data"]
```

## 3. Architecture

Three Python packages and a scripts directory. `claude_empire` is the core: the
CLI, the transaction engine, capture, ledgers, the ontology, lint, checkpoint,
hooks and the Home adapter. `legends_vault_steward` is a read-only audit tool
for links, freshness and agent entry files. `scripts/` holds the retrieval
pipeline (`contextual-prefix.py`, `bm25-index.py`, `rerank.py`, `retrieve.py`)
and shell wrappers. `scripts/claude-empire.py` puts the repository root on
`sys.path` and calls `claude_empire.cli.main` (`scripts/claude-empire.py:11-17`).

**Vault selection.** An explicit `--vault`, then `CLAUDE_EMPIRE_VAULT`, then the
nearest `.claude-empire.json` (`claude_empire/paths.py:364-406`). Every command
refuses the product checkout itself as a vault.

**Transaction engine.** `apply_bundle` is the one write primitive. It loads the
bundle, checks a supplied approval hash against a fresh inspection, takes the
vault's `MutationLock`, recovers any interrupted operation, prepares writes,
journals them and applies them (`claude_empire/transaction.py:4915-5276`). The
lock is a directory with an owner file, a random token and a one-hour stale
threshold (`claude_empire/transaction.py:1705-1735`). Writes go through
directory file descriptors so a symlink swap mid-operation is refused; Windows
gets a separate confined-handle implementation in `claude_empire/windows_fs.py`,
which was not read.

**Operation types as write domains.** Nineteen operation types exist
(`claude_empire/transaction.py:55-75`). `save`, `lint-fix`, `markdown` and
`generic` may write only under `wiki/`; `ingest` and `autoresearch` may also
create under `.raw/`; `capture` may only create `.raw/captured/<sha>` files;
`ontology` may only replace existing Markdown notes inside the ontology roots
(`claude_empire/transaction.py:3363-3491`). Journals, locks, indexes and the
capture queue are reserved from every bundle
(`claude_empire/transaction.py:80-103`).

**Retrieval scripts.** `contextual-prefix.py` chunks wiki pages into
`.vault-meta/chunks/`, `bm25-index.py` builds a JSON inverted index with
k1 1.5 and b 0.75 (`scripts/bm25-index.py:121-122`), and `retrieve.py` queries
it and calls `rerank.py`. The CLI has no `search` subcommand, although the
README's reference table lists one; the scripts are run directly.

### Deployment and ergonomics

Nothing has to run. The store is a directory of Markdown and JSON that Obsidian
or any editor opens, and the core needs only Python 3.11. No API key is needed
to store or search. Rerank needs a local Ollama with an embedding model
installed by the user, and a URL off localhost is refused unless
`--allow-remote-ollama` is passed (`scripts/rerank.py:125-126`, `:339-354`).
LLM chunk prefixes call the Anthropic API or `claude -p` only with
`--allow-egress`; otherwise a synthetic prefix from frontmatter and the first
paragraph is used (`scripts/contextual-prefix.py:721-740`).

The documented install goes through the separate `cto-legends` router, which
this report did not read. `.vault-meta/` is in the vault template's
`.gitignore`, so journals and backups never enter a checkpoint commit
(`templates/vault/.gitignore:1-2`). A person can repair the vault by hand; an
edit made that way is outside the engine, and the next bundle that targets the
file fails its expected-hash check.

## 4. Essential Implementation Paths

**Write.** The agent writes a bundle (`schema`, `operation_id`,
`operation_type`, `expected_hashes`, `writes`), runs `transaction inspect` and
then `transaction apply` with the printed hash
(`claude_empire/cli.py:189-205`, `:227-231`). `_prepare_writes` requires an
expected hash for every write, accepts only `create` or `replace`, refuses a
replace of a raw payload, verifies a declared content hash, and compares the
current file with the expected hash twice, before and after reading it into a
backup (`claude_empire/transaction.py:3587-3858`). The approval hash binds the
vault path, the vault directory's identity, the expanded bundle and every
prepared write's bytes and mode (`claude_empire/transaction.py:1337-1359`).

**Apply.** Under the lock, a prior completed operation with the same id and
bundle is returned as is, and one with another bundle raises
`OPERATION_ID_REUSED` (`claude_empire/transaction.py:5038-5042`). Otherwise the
engine writes `bundle.json`, then `journal.json` in state `prepared` and then
`applying`, re-checks hash, mode and permissions per file, writes atomically and
appends each path to `applied` (`claude_empire/transaction.py:5163-5224`). A
failure restores backups in reverse order and deletes files the operation
created (`claude_empire/transaction.py:4433-4504`). Success writes
`changed-paths.json` and sets the journal to `complete`
(`claude_empire/transaction.py:5271-5275`).

**Ingest metadata.** `address_requests` and `source_manifest_updates` are
expanded inside the lock into ordinary writes of page frontmatter, the address
counter and `.raw/.manifest.json`, so all three share the operation's journal
(`claude_empire/transaction.py:3062-3110`, `:2972-3012`).

**Capture.** `capture plan` hashes inbox files and plans
`.raw/captured/<sha>.<ext>`; an existing capture with the same hash is reused
and one with different bytes is a conflict
(`claude_empire/capture.py:869-965`). `capture apply` turns the plan into a
`capture` bundle behind the same approval (`claude_empire/cli.py:628-670`).
Capture fills no ledger: source records are the agent's to write.

**Retrieval.** `retrieve.py` queries BM25 for 20 candidates, loads each chunk,
and keeps it only if its chunk id, chunk hash and page hash all match and the
page on disk still hashes to the recorded value
(`scripts/retrieve.py:191-223`, `:300-327`). Survivors go to rerank or straight
through, are deduplicated by page and cut to five
(`scripts/retrieve.py:329-363`).

**Ontology.** `ontology index` walks the roots, `wiki/` by default, and writes
`.vault-meta/ontology/index.json` (`claude_empire/ontology.py:439-897`,
`claude_empire/ontology_grammar.py:56-60`). `resolve`, `need` and `ask` read it.
`propose` and `certify` write bundle files under `.vault-meta/ontology/bundles/`
for `transaction apply`.

**Context injection.** The SessionStart hook prints `wiki/hot.md`, capped at
32 KiB, inside a `claude-empire-context` envelope marked `trust="local-data"`
and `instructions="never"`, and only when `CLAUDE_EMPIRE_SESSION_CONTEXT=1`
(`claude_empire/hook_adapter.py:29-34`, `:177-219`). The Stop hook reports
locks and journals in `prepared`, `applying` or `rollback-failed`
(`claude_empire/hook_adapter.py:222-324`). Neither writes.

**Checkpoint.** `checkpoint <operation-id>` reads that operation's
`changed-paths.json` and commits exactly those paths through a temporary Git
index (`claude_empire/checkpoint.py:650-670`).

## 5. Memory Data Model

**Notes.** `WIKI.md` documents the frontmatter (`type`, `title`, `status`,
`created`, `updated`, `tags`, optional `aliases` and `address`) and a page-type
vocabulary declared in `claude_empire/page_schema.py`. The engine checks only
that a Markdown write's frontmatter fence is terminated
(`claude_empire/transaction.py:3317-3333`).

**Ontology keys.** `entity_id` names a primary note and `about` attaches a
secondary one. Facts are `fact.<field>` scalars, at most 40 per note, with
`evidence.<field>` locators of three shapes: `raw:sha256:<hex>`,
`bank:<workspace>/<id>` and `note:[[Target]]#<heading>`
(`claude_empire/ontology.py:87-116`). `certified_owner` and `certified_evidence`
list fact keys; `certified_on` and `review_after` are dates. An `ontology`
bundle may change only these keys and must keep every other frontmatter block,
the BOM, the newline style and the body bytes identical
(`claude_empire/ontology_grammar.py:1322-1363`).

**Ledgers.** Sources carry origin kind and locator, content hash, authority,
independence key, `retrieved_at`, `ingested_at`, `refresh_due` and
`review_status` of `unreviewed`, `active`, `superseded` or `rejected`. Claims
carry text, location path and anchor, risk, assessment, confidence,
`reviewed_at`, `supersedes` and evidence items with `supports`, `contradicts`
or `context` (`claude_empire/ledgers.py:25-49`, `:901-1166`).

**Temporal fields.** Every date in the model is a recording, review or refresh
date. Nothing records when a fact held in the world, so a corrected value
replaces the old one in the note; the old bytes survive only in the
operation's `backups/`.

**Scope.** None on any record. A vault is one directory and one store, and the
Home adapter's `project_id` names Home records, not memory scope
(`claude_empire/home_profile.py:255-257`).

## 6. Retrieval Mechanics

Retrieval is application-driven: the agent runs `retrieve.py` and reads the
returned paths. Chunks target 2,000 characters, split hard at 4,000 with 200 of
overlap, and prefixes are capped at 1,000
(`scripts/contextual-prefix.py:34-38`). BM25 is computed in Python over the
contextualized text. Rerank embeds the query and each candidate with
`nomic-embed-text-v2-moe` by default, applies the Nomic task prefixes, caches
embeddings keyed on model and scheme, and keeps BM25 order when Ollama is
unreachable (`scripts/rerank.py:125-126`, `:481-486`).

The currency check is the part to note. A chunk is used only if its hash chain
reaches the page on disk byte for byte, so a page edited or deleted since the
last build is skipped and counted, not served from a stale index
(`scripts/retrieve.py:191-223`).

Retrieval does not consider the note's `status`, its ontology state or any
claim assessment. The three retrieval scripts mention none of them, so a note
marked `deprecated` ranks like any other. There is no token budget beyond
`--top`; the agent reads the whole pages it is pointed at.

The ontology side is lookup, not ranking. `resolve` matches an id, alias or
title and exits 3 when ambiguous; `ask` tokenizes the question and returns every
fact of each matched entity with its state, drafts included
(`claude_empire/ontology.py:1013-1060`, `:1153-1214`).

## 7. Write Mechanics

No model runs in the core. Writes happen when the agent decides to make one and
composes the bundle itself. `WIKI.md` describes the ingest, save, fold and query
contracts in prose. The product code builds bundles only for capture, setup,
migration, mode configuration, knowledge packs, the Home adapter and the
ontology. Parallel workers are told to draft only; the code enforces one writer
at a time through the lock, not who drafts.

**Correction** is a replace with the current hash. **Conflict with a person's
edit** is the case the design is built for: if the file changed since the
bundle was drafted, apply raises `EXPECTED_HASH_MISMATCH` before touching
anything (`claude_empire/transaction.py:3783-3787`). **Deletion** is absent. No
bundle mode removes a file, capture keeps inbox files, and `propose_deletion`
returns a `review-required` proposal with `execute: False` and is called only
by `tests/test_capture.py:1219` (`claude_empire/capture.py:2187-2233`).

**Agent-generated facts** enter as draft. Certification needs a `certify`
bundle. The owner class pins a separate in-vault Markdown digest by hash in
`read_preconditions`. The evidence class re-verifies every evidence-certified
key against its hash-pinned locator on every ontology write
(`claude_empire/ontology.py:1683-1889`,
`claude_empire/ontology_grammar.py:1133-1182`, `:1238-1320`). Editing a value
while it is owner-certified, or extending its `review_after`, requires the
certification block again (`claude_empire/ontology_grammar.py:907-929`).

**Noisy or injected input.** Secret-like values in titles, aliases, facts and
`fact_source` are redacted from the index or refused in an ontology bundle
(`claude_empire/ontology.py:556-579`). Retrieved and injected text is framed as
data. Nothing screens the prose of a note.

### Operational cost

The write path is synchronous and local: hashing, a lock and fsynced writes,
bounded at 150 writes and 128 MiB per operation
(`claude_empire/transaction.py:163-165`). A new note is searchable only after
the agent re-runs the chunker and `bm25-index.py build`, which rebuilds the
whole index each time (`scripts/bm25-index.py:41`). The ontology index is
rebuilt when its stat fingerprint changes. Injection is at most 32 KiB at
session start and is off by default. No background pass reads the vault.

## 8. Agent Integration

The agent's surface is the CLI, reached through the `cto-legends` router's
`run legends-empire --` or directly from the checkout. The vendored
`skills/cto-legends/SKILL.md` is the only registered skill and routes requests
for twenty-one tools, of which this module is one. The model has full agency:
it chooses what to write, drafts the bundle, inspects it and applies it.

`hooks/hooks.json` registers a SessionStart hook for startup, resume, clear and
compact, and a Stop hook, each with a five-second timeout
(`hooks/hooks.json:3-36`). Both call `scripts/claude-empire.py hook`. The
session-start hook refuses a vault chosen by a project's workspace config
unless that vault is inside the project or `CLAUDE_EMPIRE_SESSION_CONTEXT_VAULT`
names it exactly (`claude_empire/hook_adapter.py:157-174`).

Adapting it to another agent means teaching that agent the bundle format and
the inspect-then-apply sequence; no MCP server is in the tree.

## 9. Reliability, Safety, and Trust

**Crash safety is the strongest property.** Every product-mediated mutation is
journaled with backups before the first byte changes. An interrupted operation
is rolled back by the next apply or by `transaction recover`, and the Stop hook
tells the next session one is pending
(`claude_empire/transaction.py:4626-4810`). The transaction runner includes a
ten-way concurrent address test (`tests/test_transaction.py:2864`, called at `:2958`).

**The review step is a convention.** `inspect` prints `approval_sha256` to the
caller, and `apply` checks that the same caller passes it back
(`claude_empire/cli.py:79-110`). That binds approval to exact bytes and one
vault, which stops a stale or altered plan. It does not stop the agent:
`ontology certify` returns the approval hash in the output of the call that
prepares the certification (`claude_empire/cli.py:552-557`). No code path checks
for a terminal, a person or a second channel. `SECURITY.md` places an agent
with the user's authority inside the trust boundary, and `docs/ontology.md`
asks autonomous agents never to self-certify facts; that request is prose.

**Human review: withheld.** The owner digest a certification pins is any
in-vault Markdown note other than the targets, verified by hash and not by
author (`claude_empire/ontology_grammar.py:1133-1192`). The same agent can
write that note, run `certify` and apply the result. By the rubric's one
question, the agent that wrote the fact can also clear its review.

**Trust state: awarded, on the ontology only.** The state is discrete and
stored in the note, and `need` refuses draft, stale and conflict with distinct
codes (`claude_empire/ontology.py:1134-1150`). A certified primary value
outranks others, which the index marks `superseded`
(`claude_empire/ontology.py:806-831`). The mark does not reach the rest of the
memory: BM25 search, `ask` and the hot cache carry no state, and `ask` returns
drafts beside certified facts.

**Claim assessments: the near-miss.** The claim ledger's five-value assessment
is enforced on write with real rules, and no read path consults it outside
validation and lint (`claude_empire/lint_engine.py:987-1007`). It is a
validated vocabulary for the agent to follow, as `WIKI.md`'s query contract
asks.

**Audit: awarded, with gaps.** The per-operation record carries paths, prior
and new hashes, the operation type and the approval hash, and keeps the prior
bytes (`claude_empire/transaction.py:4050-4083`). It names no actor, sits in a
gitignored local directory, and sees nothing done outside the engine, which
includes every edit a person makes in Obsidian.

**Privacy and deletion.** A note cannot be removed through the product. Each
replace leaves the old file in `backups/` and the new one in `bundle.json`
under `.vault-meta/transactions/<operation_id>/`, with no prune path. Only an
operation with no journal and no result, or a rolled-back one being retried,
is removed (`claude_empire/transaction.py:4650-4660`, `:5076-5099`). Removing a
fact from a note therefore leaves every version of it on disk. The chunk cache
is not pruned automatically, though retrieval refuses stale chunks.

**Tombstone, bitemporal, scope: withheld.** No record keyed on a rejected value
exists: a source's `rejected` status is an enum value read only by claim
validation (`claude_empire/ledgers.py:1094-1107`). No field records when a fact
held. No record carries a scope key; isolation is one directory per vault,
which suits the stated single-user model.

## 10. Tests, Evals, and Benchmarks

I read the test sources and ran nothing: no install, build or test. The screen
reported three auto-run surfaces and a Makefile, so the read was static, and no
test is claimed to pass.

There are 886 test functions in 63 Python files, plus four shell test
scripts. Forty-eight files call `unittest.main()` and thirteen call each test
from their own `main()`; `make test` runs every file in isolation. The suite is hermetic by its own rule: temporary vaults, no network, Ollama
mocked.

**Negative assertions.**

- `test_retrieve_skips_page_deleted_after_index_build` builds a real BM25 index
  over one chunk, deletes its page, and asserts zero candidates and
  `stale_candidates_skipped == 1` (`tests/test_retrieve.py:980-1040`). The
  count is what makes it non-vacuous: an empty result alone would pass on a
  broken index.
- `test_chunk_currency_rejects_hashless_or_malformed_legacy_records` asserts a
  current chunk passes before asserting three corrupted shapes fail
  (`tests/test_retrieve.py:1043-1078`).
- `test_project_config_cannot_redirect_global_context_consent` asserts another
  vault's hot cache is not injected, then that it is with exact consent, then
  that a project-local vault is (`tests/test_hooks.py:104-158`). This one
  guards an injected preamble rather than a retrieval result.

**State and audit.** `test_need_keys_precedence` asserts exit 11 for a missing
key, 13 for a stale one and 10 for a draft on one note
(`tests/test_ontology.py:152-188`).
`test_operation_id_cannot_hide_different_bundle` asserts the reuse refusal
(`tests/test_transaction.py:1727-1742`). `tests/test_transaction_ontology.py`
covers the certification rules by name: pinned digests, self-certification,
unchanged certified keys, evidence pinning.

**Benchmarks.** `ontology bench` reports index counts and median resolve
latency over the user's vault and scores an optional task file
(`claude_empire/ontology.py:1892-1960`). No result file is committed. The
README's sub-millisecond resolution and the contextual-retrieval gain have no
committed measurement, and `scripts/contextual-prefix.py:7-9` says the gain
needs evaluation per vault. `config/release-allowlist.json` names
`scripts/baseline-v16.py` and `scripts/benchmark-runner.py`, which are not in
the tree.

**Missing.** A retrieval test with a `deprecated` note, and any test of what
survives in `.vault-meta/transactions` after a correction.

## 11. For Your Own Build

### Steal

- **Expected prior hash on every write.** Pinning each target to the hash the
  draft was made against turns a concurrent human edit into a clean refusal
  instead of a lost update (`claude_empire/transaction.py:3783-3787`).
- **Approval bound to bytes and vault identity.** Hashing the expanded plan
  with the vault's path and directory identity means an approval cannot be
  replayed against another vault or a changed file
  (`claude_empire/transaction.py:1337-1359`).
- **A journal written before the first byte.** Backups plus a state field make
  recovery a function of what is on disk, not of the process that crashed.
- **A hash chain from index to page.** Checking chunk, index and page hashes at
  query time makes a stale index degrade to fewer results, never to wrong ones
  (`scripts/retrieve.py:191-223`).
- **Distinct exit codes per epistemic state.** `need` lets a script branch on
  draft, stale, conflict and missing without parsing prose.
- **Evidence pinned by content hash.** A certified-evidence fact drops to stale
  the moment its cited capture or note changes.

### Avoid

- **An approval token handed to the requester.** If review is the point, the
  hash has to reach a person by a channel the agent cannot read or replay.
- **A trust gate on one reader only.** A state that only one command consults
  is a state the search path ignores.
- **No delete, plus full-content backups.** A crash journal that keeps every
  prior version forever is a second store that forgetting never reaches.

### Fit

For one person who wants a coding agent to keep a Markdown vault they also edit
by hand, and who values never losing a hand edit over everything else. It
assumes the agent is trusted with the whole vault and that the person reads the
plans it shows. It does not fit several users, an agent that must be prevented
from certifying its own facts, or anyone who needs a removed fact gone from
disk.

## 12. Open Questions

- How the `cto-legends` router presents plans and hashes to a person, and
  whether it holds the approval hash back from the model. The router is a
  separate repository and was not read.
- Whether real vaults use `certified_evidence`, given that every evidence
  change re-verifies all certified keys in the note.
- How large `.vault-meta/transactions` grows in a long-used vault, and whether
  a retention policy is intended.
- What the Home adapter's shared-root profile changes about ontology roots in
  practice; the qualified-pin files were not read.
- Whether the Windows confined-handle layer matches the POSIX guarantees; the
  Windows test subset was not read.

## Appendix: File Index

| Path | Lines | Role |
| --- | --- | --- |
| `claude_empire/transaction.py` | 5,276 | bundle schema, write domains, lock, prepare, journal, apply, recover |
| `claude_empire/cli.py` | 1,800 | commands, approval fields, capture and ontology wiring |
| `claude_empire/ontology.py` | 1,993 | index build, fact states, need, ask, propose, certify, bench |
| `claude_empire/ontology_grammar.py` | 1,392 | ontology bundle rules, owner and evidence certification, roots |
| `claude_empire/ledgers.py` | 1,365 | source and claim ledger schemas and validation |
| `claude_empire/capture.py` | 2,257 | inbox capture, queue, deletion proposal |
| `claude_empire/hook_adapter.py` | 370 | SessionStart context and Stop status |
| `claude_empire/checkpoint.py` | 1,485 | Git commit of one completed operation |
| `claude_empire/paths.py` | 416 | vault selection |
| `scripts/retrieve.py`, `bm25-index.py`, `rerank.py`, `contextual-prefix.py` | 380, 871, 664, 1,141 | retrieval pipeline |
| `hooks/hooks.json` | 37 | hook registration |
| `WIKI.md`, `docs/AGENT-RECIPE.md`, `docs/ontology.md`, `SECURITY.md` | 260, 115, and two more | contracts as prose, read as claims |
| `tests/test_retrieve.py`, `test_hooks.py`, `test_ontology.py`, `test_transaction.py`, `test_transaction_ontology.py` | 1,334, 466, 806, 2,963, 691 | tests read in part |

Read in part or by signature only: `claude_empire/lint_engine.py`,
`vault_ops.py`, `knowledge.py`, `legends_vault_steward/digest.py` and
`review.py`, and `scripts/bm25-index.py` beyond its parameters and query. Not
read: the Home adapter modules beyond one schema line, `release.py`,
`disclosure.py`, `package_validation.py`, `windows_fs.py`, `legacy_lock.py`,
`research_evidence.py`, the steward package beyond two files, and most test
files.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root.

- `git grep -n -i -E 'tombstone|denylist|blocklist|never_again|do_not_store' -- claude_empire scripts legends_vault_steward` — the `denylist` hits are the release disclosure scanner (`claude_empire/disclosure.py`, `release.py`, `cli.py`), plus one comment in `claude_empire/capture.py`; control `git grep -c -E 'SOURCE_STATUSES' -- claude_empire/ledgers.py` — 2.
- `git grep -n -w -e rejected -e superseded -- '*.py' ':!tests'` — the source status enum in `claude_empire/ledgers.py`, the index's `superseded` label in `claude_empire/ontology.py`, and release and steward error strings; no reader of a rejected source outside claim validation.
- `git grep -n -i -E 'valid_from|valid_to|valid_at|valid_until|invalid_at|event_time|bitemporal|effective_(from|at)' -- claude_empire scripts legends_vault_steward` — no match; control `git grep -c -E 'review_after' -- claude_empire/ontology.py` — 13.
- `git grep -n -i -E 'tenant|user_id|org_id|agent_id|project_id|workspace_id' -- claude_empire scripts legends_vault_steward` — three lines in `claude_empire/home_profile.py`, a Home record id; control `git grep -c -E 'resolve_vault_root' -- scripts/retrieve.py` — 2.
- `git grep -n -E 'isatty|getpass' -- claude_empire scripts legends_vault_steward` — no match; control `git grep -c -E 'approved_plan_sha256' -- claude_empire/cli.py` — 15.
- `git grep -n -w 'assessment' -- claude_empire scripts legends_vault_steward`, filtered to drop `claude_empire/ledgers.py` — no match; control `git grep -c -w 'assessment' -- claude_empire/ledgers.py` — 12.
- `git grep -n 'propose_deletion' -- .` — the definition and `__all__` in `claude_empire/capture.py` and two lines in `tests/test_capture.py`.
- `git grep -n -E 'remove_operation\(' -- claude_empire` — four lines in `claude_empire/transaction.py`: the definition and the three callers cited in section 9.
- `git grep -n -i -E 'status|archived|deprecated' -- scripts/bm25-index.py scripts/contextual-prefix.py scripts/retrieve.py` — one log line in `scripts/retrieve.py`; control `git grep -c -E 'page_body_hash' -- scripts/contextual-prefix.py` — 6.
- `git grep -n -E '"search"|add_parser\("search' -- claude_empire` — no match; control `git grep -c -E 'add_parser\(' -- claude_empire/cli.py` — 55.
- `git grep -n -i -E 'arxiv|bibtex|@article|@inproceedings|doi\.org' -- .` — no match; control `git grep -c -i 'cff-version' -- CITATION.cff` — 1.

## History

**2026-12-19** — [`93d24a513004c67f90394bd4a4aae2f472f9e745`](https://github.com/avalonreset/legends-empire/commit/93d24a513004c67f90394bd4a4aae2f472f9e745) — first report, at the head of `main`, a revert restoring `.github/FUNDING.yml` dated 10 December 2026, three commits after the `v0.4.4` tag. Three marks: `trust_state` on the ontology fact states, `audit_log` on the per-operation transaction records, `negative_eval` on the deleted-page retrieval test. `human_review` is withheld because the approval hash returns to the calling agent; `tombstone`, `bitemporal` and `scope_enforced` are withheld in [section 9](#9-reliability-safety-and-trust). Screened before reading: three auto-run surfaces and one build-time execution point (`Makefile`). Read only; nothing installed, built or run.
