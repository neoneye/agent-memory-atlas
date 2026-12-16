---
title: "Agora KB"
eyebrow: "A markdown wiki in git that one gated curator writes for every agent"
description: "A self-hosted markdown-and-git knowledge base where agents append to an immutable inbox and one curator, a model behind deterministic gates, files it into a wiki."
root: ../..
page_kind: system
source_name: "handochan/agora-kb"
source_url: https://github.com/handochan/agora-kb
archive_name: "handochan--agora-kb"
revision: 0f1243dffa55ff400fb59e98cb729015121efb0a
revision_url: https://github.com/handochan/agora-kb/commit/0f1243dffa55ff400fb59e98cb729015121efb0a
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE, agreeing with pyproject.toml; no rider; vendored htmx (0BSD) and force-graph (MIT) are named in one-line headers"
size: "40,641 lines of Python in 71 modules under src/agora_kb; the memory core is core/inbox.py (887 lines), core/wiki.py (1,708), core/gold.py (999), curator/worker.py (2,838), curator/apply.py (2,301) and curator/plan.py (734)"
activity: "237 commits from 13 June to 6 September 2026, all by one maintainer under three author identities; version 0.1.0b1, no tag cut"
tests: "2,574 test functions in 98 files under tests (59,625 lines), run by CI on ubuntu-latest and macos-latest with Windows allowed to fail"
capabilities: "trust_state, negative_eval"
capability_evidence:
  trust_state: "curated wiki — note status and the gold standing-context pack | src/agora_kb/curator/apply.py:1787-1850, src/agora_kb/curator/plan.py:83-87, :692-717, src/agora_kb/core/gold.py:610-655, src/agora_kb/curator/worker.py:1387 | _apply_contested, validate_plan check 9, PackAssembler._eligible, rebuild_gold_packs | tests/core/test_gold.py:230-248. status is a closed enum active, stub, contested, deprecated; MARK_CONTESTED, an op only the curator's validated plan reaches, sets contested with contested_by and contested_at, and the gold pack that kb_context, the agora://gold resource and the gold_context prompt serve admits only status active and confidence other than low. Limits: kb_query ranks contested at the same 0.0 adjustment as stub or no status and its hits carry no status field (src/agora_kb/core/wiki.py:1612-1624, :735-747), and no curator op moves an existing note to deprecated or back to active"
  negative_eval: "curated wiki — kb_query read path (Wiki.query) | tests/core/test_wiki_lexical_evidence_146.py:132-147, tests/core/test_wiki.py:153-159 | Wiki.query lexical-evidence gate and per-hit floor | test_146_husk_never_outranks_a_note_that_actually_matches asserts status ok and the substantive note present, then a map-linked husk note absent from the same hits. The cases assert relevance, not correction or scope; the contested-exclusion test is on the gold pack, a projection"
stack_storage: "files"
stack_retrieval: "lexical, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A markdown note with YAML frontmatter under wiki/ in a git repository: concept notes, one dated journal per curator run date, maps of content, and human-owned people notes; below it, immutable inbox events and raw/ captures the notes cite"
  storage: "A git repository of markdown: raw/, wiki/, index.md and log.md committed on a curated branch; a git-ignored _kb/ spool holding the per-writer inbox, processing and processed events, state.json, harvest cursors, a parsed-note cache and gold packs"
  retrieval: "Deterministic, model-free BM25F over title, aliases, tags, headings, summary and body, unioned with a two-hop link walk from the index and maps, a lexical-evidence gate and a 0.18 floor; status adds 0.10 for active and subtracts 0.15 for deprecated"
  write: "Agents call kb_remember, the web face uploads, the harvester pulls other agents' memory files as low-confidence candidates; all append immutable inbox events. A scheduled curator claims a batch, a model plans closed-vocabulary ops, deterministic code applies and validates, and one commit is published by compare-and-swap"
  update_delete: "No delete op: CREATE_THEME, APPEND_DAILY, MERGE_INTO_THEME, MARK_CONTESTED, DROP, NOOP. A merge appends below existing prose; a contest sets status contested; a drop writes no note and logs the candidate id. Retraction means rewriting git history by hand"
  scoping: "One git repository per knowledge base, chosen by the --repo argument; a target field on inbox events is stamped and never read; no scope key on notes or on kb_query; the harvester refuses a connector whose scope differs from the repo kind"
  integration: "A stdio MCP server with seven tools (kb_remember, kb_query, kb_read, kb_neighbors, kb_context, kb_status, kb_curate), a gold resource and prompt, the agora CLI, an unauthenticated FastAPI and HTMX web face on loopback, launchd and systemd units"
  background: "agora watch runs the curator on a 03:00 daily cron, at an inbox depth of 10, or after 30 idle minutes; each run claims up to 32 candidates, makes two model passes, rebuilds the reader cache and gold packs; harvest is a separate scheduled command"
  trust: "Inbox events are capture or candidate with high, medium or low confidence; a candidate may only merge, contest or be dropped. Notes carry status active, stub, contested or deprecated; the gold pack admits only active, non-low, non-harvest notes; queries rank and do not filter"
  strengths: "A model that only proposes a closed-vocabulary plan while deterministic code applies it, lints it and gates the final diff to an allowlist; an immutable inbox with crash-recoverable claims and a derived retry budget; byte-reproducible retrieval with a recorded ranking golden"
  risks: "Contested notes rank like unreviewed ones in kb_query and its hits carry no status; a wrong merge is permanent by design; the review_mode setting and the forced review mode are unwired; kb_remember and web upload write unredacted, and the default curator runs outside the sandbox"
---

## 1. Executive Summary

Agora KB is a self-hosted knowledge base for coding agents, kept as markdown in
a git repository. Agents append facts to an immutable inbox over MCP, and a
scheduled curator model files them into a wiki searched by deterministic lexical
ranking. The notable part is the write boundary. The model only proposes a plan
in a closed six-op vocabulary; code applies it, lints it, logs it to `log.md`,
refuses any diff outside an allowlist and publishes one commit by
compare-and-swap. The weak part is correction. A note the curator marks
`contested` leaves the standing context pack, but `kb_query` scores it like any
untriaged note and shows no status. No path removes or supersedes a wrong note
short of a person rewriting git history.

The repository is unusually explicit about its own limits.
`docs/LIMITATIONS.md` is titled a data-safety contract and states that
deletion and correction do not exist; `SECURITY.md` lists each defence beside the
limit it leaves. Most claims below can be checked against those documents as
well as the code, though their line anchors refer to older commits.

**Licence.** Apache-2.0, the unmodified text with `Copyright 2026 dochan` in the
appendix, agreeing with `pyproject.toml`; no rider and no contributor agreement.
The two vendored browser libraries, `htmx.min.js` 2.0.4 and
`force-graph.min.js` 1.51.4, each name their upstream licence (0BSD and MIT) in a
one-line header, and the MIT permission notice itself is not in the tree. No
release is tagged, so the grant covers whatever `main` holds when it is cloned.

## 2. Mental Model

**A capture is an event, not a belief.** `kb_remember`, a web upload and the
harvester each append one immutable markdown file to
`_kb/inbox/<writer>/<id>.md` (`src/agora_kb/core/inbox.py:213-232`). Its
lifecycle is its location: `inbox/`, then `processing/<run-id>/`, then
`processed/<date>/` or `failed/<date>/<run-id>/`. Nothing on the read path sees
an event. A fact becomes retrievable only when a curator run files it into
`wiki/`.

**Events arrive in two kinds.** A `capture` is an agent or person asserting
something. A `candidate` with `confidence: low` is what the harvester writes when
it reads another agent's memory files without being asked
(`src/agora_kb/harvester/harvester.py:473-486`). The curator's plan validator
lets a gated candidate only merge into an existing note, contest one or be
dropped; it may never create a note (`GATE_ALLOWED_OPS`,
`src/agora_kb/curator/plan.py:79-81`, enforced at `:719-732`).

**A note is what the curator decided, and it has a status.** The model's plan
picks one of six ops per candidate (`src/agora_kb/curator/plan.py:52-63`).
`CREATE_THEME` writes a concept with the status the plan names, defaulting to
`active` (`src/agora_kb/curator/apply.py:954`). `MERGE_INTO_THEME` unions
provenance and appends a new region below existing prose. `MARK_CONTESTED` sets
`status: contested`, unions `contested_by` and stamps `contested_at`
(`src/agora_kb/curator/apply.py:1841-1850`). `DROP` writes nothing.

**How a note stops being acted on.** Only one transition exists for an existing
note: to `contested`. The plan validator accepts a `status` on a merge
(`src/agora_kb/curator/plan.py:692-717`), and `_apply_merge` never reads it, so
no curator op deprecates a note or clears a contest. `deprecated` arises only on
creation or by hand. A contested note leaves the gold pack and stays in search.
Nothing dies: the op vocabulary has no delete, by the comment above it
(`src/agora_kb/curator/plan.py:50-51`).

**People notes are the human exception.** `wiki/people/**` is excluded from the
curator's write allowlist and from every gold pack, and stays fully readable
through `kb_query` and `kb_read`. It is authored memory, not reviewed memory.

```mermaid
%% caption: Agora KB admits a fact only through a model plan graded by deterministic gates; a contested note leaves the standing pack and stays in search
flowchart TD
  subgraph writers [Writers append events]
    direction TB
    rem["kb_remember, web upload:<br/>kind capture"]
    harv["harvester:<br/>kind candidate,<br/>confidence low"]
    rem ~~~ harv
  end
  writers --> inbox["_kb/inbox/writer/id.md<br/>immutable, append-only"]
  inbox --> claim["claim under lock:<br/>FIFO, writer:event_key<br/>dedup, cap 32"]
  claim --> plan["PASS 1: model plan<br/>six-op vocabulary"]
  plan --> gate{"validate_plan<br/>candidate gate,<br/>status enum"}
  gate -->|"fails"| retry["back to inbox;<br/>failed/ after 3"]
  gate -->|"CREATE, MERGE"| note["note status active<br/>or plan-named"]
  gate -->|"MARK_CONTESTED"| cont["status contested,<br/>contested_by, _at"]
  gate -->|"DROP, NOOP"| gone["no note;<br/>event to processed/"]
  note --> pub["lint, log.md entry,<br/>final-diff allowlist,<br/>CAS one commit"]
  cont --> pub
  gone --> pub
  pub --> query["kb_query: contested<br/>scored like stub,<br/>no status in hit"]
  pub --> gold["gold pack: status<br/>active only, no low,<br/>no harvest origin"]
```

## 3. Architecture

A Python 3.12 package, `agora-kb`, installed from a source checkout with `uv`.
`src/agora_kb/core/` holds the inbox, the read path (`wiki.py`), gold packs,
layout and git access. `src/agora_kb/curator/` holds the run loop, plan
validation, apply, claim, requeue and the OS sandbox adapters.
`src/agora_kb/faces/` holds the MCP server and the web face, and
`src/agora_kb/harvester/` the connectors that read other agents' files. The
`auth` package is a two-line docstring (`src/agora_kb/auth/__init__.py:1-2`).

The knowledge base is a git repository. `raw/`, `wiki/`, `index.md` and
`log.md` are committed on a curated branch that the curator advances by
compare-and-swap (`src/agora_kb/curator/worker.py:1285`). `_kb/` is
git-ignored: the inbox spool, `state.json`, harvest cursors, the parsed-note
cache and the gold packs. The curator's brain is a subprocess described in
`adapters.yaml`: an Ollama model by default, or any headless CLI agent, routed
per pass.

### Deployment and ergonomics

Storing a capture needs only the process and a git repository. Curating needs a
model: by the README's figures, about 23 GB on disk for the default local Ollama
model, or a hosted CLI agent that sends knowledge-base content off the machine.
`agora doctor` runs a sandbox self-test and reports, per pass, whether the
configured brain is actually confined. In the shipped default it is not, because
the adapter declares `network: loopback` (`src/agora_kb/config.py:804`) and
confinement applies only to `network: none` (`src/agora_kb/curator/subprocess_backend.py:377`).

The store is plain markdown, readable in Obsidian and repairable with an editor
and git. Native Windows cannot run it. Uncurated captures live only in the
git-ignored spool, so `agora sync` does not back them up.

## 4. Essential Implementation Paths

- **Capture.** `Inbox.write` creates one file atomically with an exclusive
  create (`src/agora_kb/core/inbox.py:224-320`, `:429-442`). The MCP writer
  identity is server configuration, not an argument
  (`src/agora_kb/faces/mcp_server.py:130-153`). Retry idempotency checks only
  pending events of the same writer (`_find_by_event_key`, `:444-457`).
- **Harvest.** `check_scope` refuses a connector unless its scope equals the
  repo's `scope_lock` and kind (`src/agora_kb/harvester/harvester.py:69-96`);
  facts are redacted at the connector, then written as gated candidates with the
  content hash as `event_key` (`:473-486`).
- **Claim.** Under `curator_lock`, the claim snapshots the inbox in id order and
  drops any `writer:event_key` already recorded in `state.event_keys`
  (`src/agora_kb/curator/claim.py:219-236`).
- **Plan and apply.** `build_bundle` groups claimed events by content hash and
  gives the model a read-only `related/` view from `query_lexical`
  (`src/agora_kb/curator/bundle.py:195-215`). `validate_plan` runs ten checks
  (`src/agora_kb/curator/plan.py:323`); `apply_plan` performs every structural
  write (`src/agora_kb/curator/apply.py:1203-1340`).
- **Publish.** The run lints, appends `log.md`, asserts the final diff
  (`_assert_final_diff_allowlisted`, `src/agora_kb/curator/worker.py:1249`,
  defined at `:2035`), commits and compare-and-swaps the branch, then rebuilds
  the reader cache and gold packs (`:1377-1388`).
- **Retrieval.** `Wiki.query` delegates to `query_lexical`
  (`src/agora_kb/core/wiki.py:789-895`). `kb_query` wraps it, and `kb_read`,
  `kb_neighbors` and `kb_context` are registered beside it
  (`src/agora_kb/faces/mcp_server.py:1507-1597`).
- **Recovery.** `recover` walks the manifest truth table
  (`src/agora_kb/curator/worker.py:1421`); `_fail` returns events to the inbox
  inside the retry budget (`:1546`), which is derived from retained `error.json`
  records (`:1740`); `agora requeue` moves terminal failures back
  (`src/agora_kb/curator/requeue.py:222`).

## 5. Memory Data Model

```text
_kb/inbox/<writer>/<id>.md        immutable event
  id, source, writer, cwd, target, domain, tags, created,
  kind: capture | candidate, confidence: high | medium | low,
  event_key, content_sha256, raw_ref, attachments
wiki/concepts/<slug>.md           concept note
  title, kind, kb, subjects, aliases, tags, created, updated,
  status: active | stub | contested | deprecated, summary,
  sources, source_links, related, origin, confidence,
  contested_by, contested_at, body_status
wiki/notes/<yyyy>/<mm>/<date>.md  one journal per run date
wiki/maps/<subject>.md            map of content per subject
wiki/people/**                    human-owned, never curator-written
raw/<domain>/<event_id>.md        the capture text a note cites
raw/_blob/<ab>/<sha256>.<ext>     original bytes, content-addressed
log.md                            curator run log
_kb/state.json                    counters, event_keys, published_runs
```

Provenance is strong. A note's `sources:` lists the `raw/` captures it was
written from, and `kb_read` opens them. `confidence` on a note is the worst
value across its merged events, computed by the worker, never the model
(`src/agora_kb/curator/apply.py:936-944`). Time is `created`, `updated` and
`contested_at`, all record time; no field says when a fact held. `target` is
stamped onto events and read by nothing (recorded search).

## 6. Retrieval Mechanics

Retrieval is deterministic and model-free by contract. BM25F scores six fields
with fixed weights, and a structural term rewards notes close to a map or the
index (`src/agora_kb/core/wiki.py:66-103`). A note with no lexical evidence is
dropped even when structurally strong, and every hit must clear the 0.18 floor
(`:872-877`). Order is total, so two runs return identical bytes. The default
limit is 20 hits.

Status ranks; it does not filter. `_fm` adds 0.10 for `active`, subtracts 0.15
for `deprecated`, and gives `contested`, `stub` and a missing status the same
0.0 (`src/agora_kb/core/wiki.py:1612-1624`). `SearchHit` carries repo, path,
anchor, line, excerpt, match reason and score, and no status
(`:735-747`). An agent sees that a note is contested only if it opens it with
`kb_read`, where the frontmatter and the `> [!contested]` callout appear.

The gold pack is the other channel: a 2,000-token default slice of the
highest-scoring eligible concept notes (`src/agora_kb/core/gold.py:132`),
rebuilt after each publish and served byte-identically by `kb_context`, a
resource, a prompt and `GET /api/gold/{pack}`. Its eligibility rule is the filter
the query lacks (`:610-655`). Nothing injects it automatically; the user adds an
include line to an agent's configuration.

## 7. Write Mechanics

A capture blocks for one file write and returns. Lag before it is retrievable is
the curator schedule: by default a 03:00 daily cron, an inbox depth of 10, or 30
minutes idle with a backlog (`src/agora_kb/curator/triggers.py:57-59`). A run
claims at most 32 content groups (`src/agora_kb/curator/constants.py:71`) and
makes two model passes, a plan and then prose for the regions it flagged.
`kb_curate` lets the agent run one synchronously.

No pass rewrites the store. Each candidate's `related/` view is a lexical query
over the whole wiki, and the gold rebuild scores every note, both without a
model. Deduplication is by exact normalised content within a run, and by
`writer:event_key` across runs. The planning model decides semantic merges, and
`query_lexical` is pinned so that choice stays reproducible, because a wrong
merge is permanent (`src/agora_kb/core/wiki.py:807-826`).

Agent-generated facts are trusted as captures. `kb_remember` and web upload go
straight in as `kind: capture` with no redaction. Only harvested facts are
scrubbed and gated. The model never writes `log.md`, `raw/`, `_meta/` or git
internals: the diff gate rejects the run if it does.

## 8. Agent Integration

Seven MCP tools over stdio. Writing is `kb_remember`; reading is the
`kb_query` then `kb_read` then `kb_neighbors` loop each tool docstring
describes; `kb_context` fetches standing context; `kb_status` and `kb_curate`
run the engine. The agent holds `kb_curate` but no verb that edits a note,
resolves a contest or deletes anything. `DESIGN.md` lists `kb_query(question,
scope?)` (`docs/DESIGN.md:276`); the registered tool takes only `question`
(`src/agora_kb/faces/mcp_server.py:1508`).

The harvester is the second integration: connectors read other agents' memory
files and session transcripts (for example `~/.claude/**/MEMORY.md`), strip
Agora's own sentinel spans, redact, and queue candidates. The sentinel span on
every gold pack lets a re-harvested pack drop out whole, which closes the
verbatim half of a pack, memory, harvest loop.

## 9. Reliability, Safety, and Trust

**The write boundary is the strongest thing here.** The plan validator, the
apply step, lint, a prose-diff check and the final-diff allowlist are all
deterministic, and the published state is a pure function of their inputs. A
model that writes off-allowlist, plants a symlink or edits `log.md` fails the
whole run and publishes nothing. This is the
[governed write gateway](../../patterns/governed-write-gateway/) pattern with a
model inside it rather than an agent in front of it.

**Correction has no machinery.** No op deprecates a note or clears a contest,
and a merge's declared status is validated and discarded. A wrong merge cannot
be undone by the system, and `docs/LIMITATIONS.md` §2 says retraction means
rewriting history by hand on every clone. A DROP leaves only the candidate id in
`log.md`; the text stays in the git-ignored spool, which no backup covers.

**Rejected values come back.** Nothing keyed on a dropped value stops it
returning. `state.event_keys` does block an identical harvested fact from the
same connector, but it records every delivery rather than rejections, and its
own module calls it a derived cache (`src/agora_kb/core/state.py:1-6`,
`:18-20`). An agent that re-asserts a dropped fact through `kb_remember` has no
key at all.

**Review is declared and unwired.** `agora repo init` writes
`review_mode: direct` and nothing reads it (recorded search). The forced review
mode that the reduced-isolation fallback promises is open as issue 91, by
`SECURITY.md`. `human_review` is withheld: no memory waits in a state for a
person, and the one withholding state, `contested`, is set by the model and
cleared by no one.

**Scope is the repository.** One knowledge base is one git repository, chosen at
server start. That is a physical partition, so `scope_enforced` is withheld.
The README's role- and subject-level access control (`README.md:77-78`) is
`ADR-0036`, status Proposed. The web face has no authentication and relies on a
loopback bind, a Host allowlist and an Origin check, as `SECURITY.md` §3(a)
states.

**`audit_log` is withheld: the run log counts, it does not record.** Each
published curator run appends one `log.md` entry from deterministic code,
naming the run, its base commit, per-op counts and contested targets
(`src/agora_kb/curator/worker.py:2796-2838`). Created and merged notes are
counted, not named, so the entry cannot say which note changed or what it
said before; the git commit beside it can, and git history is a different
mechanism from a mutation record in the system's own store.

**Injection is a stated non-goal.** A curated note can carry injected text out
through every read tool. The gold pack excludes harvest-origin notes and wraps
itself in sentinels; nothing classifies instruction-shaped prose.

## 10. Tests, Evals, and Benchmarks

The suite is large and specific: 2,574 test functions across 98 files. It covers
the plan validator check by check, apply, the final-diff gate, crash recovery,
requeue, the sandbox self-test and the read path. I ran none of it and
installed, built and ran nothing.

The retrieval contract has a recorded golden. `tests/rank_golden/` holds 44
queries over a fixture corpus, including ten negatives whose subject is absent,
with full recorded hit lists for both wiki schemas, the older one frozen, and a gate that asserts exact
ranks. Regressions are pinned as tests, and the known residual is a
`strict=True` xfail rather than a comment
(`tests/core/test_wiki_lexical_evidence_146.py:150-163`).

`negative_eval` rests on a populated case:
`test_146_husk_never_outranks_a_note_that_actually_matches` asserts `status ==
"ok"` and the substantive note present, then the empty map-linked husk absent
(`tests/core/test_wiki_lexical_evidence_146.py:132-139`). It asserts relevance,
not correction or scope. The one test that a contested note is withheld
(`tests/core/test_gold.py:230-248`) is on the gold pack, a projection.

Missing before I would trust correction: a test that a contested note is marked
or excluded in `kb_query` output; a test of `worker._append_log` itself, since
`tests/curator/test_worker.py` never mentions `log.md`; and a test that a
dropped fact re-captured through `kb_remember` is not filed again. No paper or
external benchmark is cited; the README and docs contain no arXiv or DOI
reference.

## 11. For Your Own Build

### Steal

- **Let the model plan in a closed vocabulary and let code apply it.** Validate
  the plan as data, perform every write deterministically, then check the final
  diff against an allowlist, so success depends on the gates and not the model.
- **Gate imported memory by kind at the validator.** A harvested candidate that
  may merge or contest but never create is cheaper than any classifier.
- **Derive the retry budget from retained failure records,** not a counter on
  the event, so a requeue grants exactly one more attempt and cannot loop.
- **Pin the write path's search separately from the read path's.** The view a
  planner merges against should never move because someone tuned ranking.
- **Record a ranking golden with its negatives,** and pin a known defect as a
  strict xfail.

### Avoid

- **A withholding state that only one consumer honours.** If search returns a
  contested note with no status, the agent treats it as true.
- **A plan field the validator accepts and the applier ignores.** It reads as a
  capability in review and does nothing at run time.
- **Idempotency keys standing in for rejection.** A delivery cache is not a
  record of what was refused, and it vanishes with the cache.

### Fit

This suits one person or a small team who want a git-reviewable wiki that agents
feed and a local model tidies, and who will correct mistakes by editing markdown
themselves. It assumes a resident model of tens of gigabytes or a hosted CLI
agent, and a maintainer willing to read `log.md` and diffs. It does not suit
anyone who needs forgetting, per-user access control, or a contested fact kept
out of an agent's answers.

## 12. Open Questions

- Is `MERGE_INTO_THEME`'s `status` meant to be applied, so that a plan can
  deprecate the note a new fact supersedes?
- Will `kb_query` hits carry `status`, or exclude `contested` by default, as the
  gold pack does?
- Does `review_mode`, written at init, have a planned reader, and is it the
  same mechanism as the forced review mode in issue 91?
- How is a contested note meant to return to `active`: by a person editing the
  file, or by a future op?

## Appendix: File Index

- **Storage and schema:** `src/agora_kb/core/models.py`, `core/inbox.py`,
  `core/layout.py`, `core/state.py`, `schema/templates/kb_schema_v2.md`,
  `docs/DATA-MODEL.md`.
- **Write path:** `faces/mcp_server.py` (`remember`), `harvester/harvester.py`,
  `harvester/connectors.py`, `core/redact.py`.
- **Curator:** `curator/worker.py`, `curator/claim.py`, `curator/bundle.py`,
  `curator/plan.py`, `curator/apply.py`, `curator/constants.py`,
  `curator/requeue.py`, `curator/triggers.py`, `curator/subprocess_backend.py`.
- **Retrieval and context:** `core/wiki.py`, `core/gold.py`,
  `core/index_cache.py`.
- **Tests:** `tests/core/test_wiki.py`,
  `tests/core/test_wiki_lexical_evidence_146.py`, `tests/core/test_gold.py`,
  `tests/curator/test_apply.py`, `tests/curator/test_restamp.py`,
  `tests/rank_golden/`.
- **Not read:** the ingest extractors and vault importer beyond containment,
  `adapters/ollama_brain.py` beyond its status enum, the isolation backends,
  the web templates and dashboard, `cli.py` beyond the isolation wiring, and
  the Korean-language `DEPLOY-TEAM.md` and `STRATEGY-2026-08.md`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E 'review_mode' -- src` — `config.py:569` (allowed key) and
  `:744` (init default `"direct"`), plus two lint signatures in the schema
  templates; no reader. Control `git grep -c -E 'allow_reduced_isolation' -- src`
  matches in `cli.py`, `config.py` and `curator/isolation/__init__.py`.
- `git grep -n 'disp.status' -- src` — `apply.py:954` and `:1011` (create
  concept and journal) and three lines of `plan.py`; nothing in
  `_apply_merge` (`apply.py:1714-1786`).
- `git grep -n -E 'target ==|\.target([^[:alnum:]_]|$)|target !=' -- 'src/*.py'` —
  `core/models.py:298` (the stamp) and an unrelated path variable in
  `ingest/vault_import.py:899`.
- `git grep -n -i -E 'valid_from|valid_to|valid_until|valid_at|as_of|observed_at' -- 'src/*.py'`
  — no match; control `git grep -c -i -E 'contested_at' -- 'src/*.py'` matches
  in `apply.py` and `lint.py`.
- `git grep -n -i -E 'tombstone|blocklist|denylist|suppress' -- 'src/*.py'` —
  redaction allow/deny literals, path-safety comments and CLI output; no record
  keyed on a rejected value.
- `git grep -n -i -E 'import sqlite3|embedding|faiss|chromadb|qdrant|lancedb' -- 'src/*.py'`
  — two comments about error-message formatting; no vector or SQLite store.
- `git grep -n -E 'log\.md|_append_log' -- tests/curator/test_worker.py` — no
  match; control `git grep -c -E 'log\.md' -- tests/curator/test_restamp.py`
  — 11.

## History

**2026-12-15** — [`0f1243dffa55ff400fb59e98cb729015121efb0a`](https://github.com/handochan/agora-kb/commit/0f1243dffa55ff400fb59e98cb729015121efb0a) — first report, at `0f1243d` (the merge of the repo-upgrade restamp branch, dated 6 September 2026). Two marks: `trust_state` and `negative_eval`; `audit_log`, `human_review`, `scope_enforced` and `tombstone` withheld as near-misses ([section 9](#9-reliability-safety-and-trust)). Screened before reading: six files scanned, no auto-run surface, nothing inside the cooldown, no build-time execution and no unpinned surface, with `uv.lock` committed. Read with `git grep` and `sed`; nothing installed, built or run.
