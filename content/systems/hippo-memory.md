---
title: "Hippo"
eyebrow: "Shared memory for coding agents"
description: "Hippo separates rejecting a queued note from blocking its text across a tenant, and checks who wrote a note before releasing it."
root: ../..
page_kind: system
source_name: "kitfunso/hippo-memory"
source_url: https://github.com/kitfunso/hippo-memory
archive_name: "kitfunso--hippo-memory"
revision: 5c7cb9b73843eb5d50d631ce75f97067928406da
revision_url: https://github.com/kitfunso/hippo-memory/commit/5c7cb9b73843eb5d50d631ce75f97067928406da
analyzed_at: 2026-12-29
licence: "MIT"
size: "157,448 lines in 1,024 TypeScript files under src/"
activity: "2,275 commits from 15 March to 29 December 2026"
tests: "390 *.test.ts files under tests/ (read only)"
capabilities: "tombstone, trust_state, bitemporal, scope_enforced, audit_log, human_review, negative_eval"
capability_evidence:
  tombstone: "Tenant-wide value rejection | src/store/sqlite/review/rejections.ts:232-265, src/base/records/rejection-digest.ts, src/store/sqlite/entries/entry-row.ts:44, src/store/sqlite/review/rejection.ts:136-155 | `hippo reject` commits a normalized digest before scanning for copies. The upsert guard refuses an introduction of the value. A queue rejection has a separate effect on one row. | tests/cli/cli-curate-through-api.test.ts:35-45, tests/entry/entry-writes-conformance.test.ts:212-237"
  trust_state: "Invalidation and consolidation | src/domain/learn/invalidation.ts:264-284, src/base/memory/stale-mark.ts, src/base/memory/merged-row.ts:10, src/domain/consolidate/merge.ts:155, src/domain/consolidate/replay.ts:91 | Invalidation writes `stale` and an `invalidated` tag. That pair excludes the source from a merge. Replay also excludes rows aged out through disuse. | tests/core/sleep-drops-decided-text.test.ts:36-62"
  bitemporal: "Policies and memory versions | src/db/migrations/v33.ts:5-22, src/store/sqlite/records/objects.ts:115-136, src/api/recall/rank-search.ts:141-154, src/domain/search/as-of.ts | Policy creation and supersession times coexist with validity intervals. Recall loads successors by id to determine when a memory stopped applying. | tests/db/policies-store.test.ts:88-115, tests/core/recall-superseded-window.test.ts:71-80"
  scope_enforced: "Recall candidate selection | src/api/recall/rank-search.ts:157-193, src/store/sqlite/recall/search-rows.ts:187-210, src/base/scope/recall-scope.ts | The caller's tenant, scope grants and project feed the search predicates. Default recall excludes the quarantine scope. | tests/core/review-mode-holds-junk.test.ts:71-90, tests/api/recall-named-scope.test.ts"
  audit_log: "SQLite mutation events | src/store/sqlite/connectors/quarantine.ts:149-165 and 301-354, src/store/sqlite/audit/audit.ts:26-33 and 182-199 | Holding and releasing a note append distinct events with tenant, actor and target. A retention prune logs its deletion count in the same transaction. | tests/core/review-mode-holds-junk.test.ts:85-86, tests/entry/entry-writes-conformance.test.ts:212-237"
  human_review: "Flagged shared notes from ordinary member credentials | src/api/memories/remember.ts:154-159 and 368-381, src/api/memories/write-screen.ts:73-105, src/api/auth/quarantine.ts:94-132 and 237-275, src/surface/server/route-table.ts:222-253 | The server holds the note outside its original scope. A member without review grants cannot decide it. Even a delegated member reviewer cannot approve or edit their own flagged instruction. An admin can release it. | tests/api/review-queue-reach.server.test.ts:132-159, tests/api/scope-review.server.test.ts:210-234 and 267-271"
  negative_eval: "Default retrieval after a sleep audit | tests/core/review-mode-holds-junk.test.ts:71-90 | The same query must return the build cache fact and exclude the id of the captured note held for review. | tests/core/review-mode-holds-junk.test.ts:87-89"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A note, rule, fact, summary or action trace with a confidence tier, scope, provenance, validity and strength"
  storage: "SQLite, FTS5, vector index and Markdown mirrors"
  retrieval: "BM25, optional cosine blend, MMR, local graph fusion via RRF and an optional physics ranker"
  write: "Direct remember, transcript capture and connector imports. Flagged shared writes enter quarantine."
  update_delete: "Supersession, dormant retention, forget with derived-copy cleanup, quarantine decisions and a separate tenant-wide value rejection"
  scoping: "Tenant, project, personal and granted scopes on reads. Whole-store HTTP sleep requires a local host admin."
  integration: "CLI, TypeScript API, HTTP, MCP over stdio or HTTP, dashboard and agent hooks"
  background: "Sleep consolidates, deduplicates and audits. Opt-in review holds proposed merges and eligible junk. Dormant retention defaults to 180 days."
  trust: "Stored verified, observed, inferred or stale tier, separate age flag and owner checks on the review queue"
  strengths: "A member cannot approve or edit their own flagged instruction. Approval of a proposed promotion rechecks its source."
  risks: "A queue rejection leaves future writes possible. The value guard matches normalized text. A failure during cleanup can leave copies after the guard commits."
---

## 1. Executive Summary

Hippo 3.41.1 lets coding agents share project memory through a local folder or a team server. A team can give a member review rights while preventing them from approving their own flagged instructions. The main operational risk is choosing the wrong **reject** command.

Suppose an import says the release runs on Tuesday. If this particular source is unreliable, `hippo quarantine reject` keeps the item out of ordinary recall. If the rule itself is wrong wherever it appears in the tenant, `hippo reject --value` can block the same text on future writes. A paraphrase has a different key.

The distinction also matters for automatic housekeeping. With `review.enabled`, a proposed merge waits while its source notes remain in use. By default, sleep makes that decision automatically.

## 2. Mental Model

**Visibility, belief and reuse are separate decisions.** A held note has a confidence tier just like a live note. Hippo keeps it out of default recall by changing its scope. Approval restores the original scope. The reviewer can also edit the text and release a successor.

A stored tier of `verified`, `observed`, `inferred` or `stale` describes the claim. Invalidation skips pinned notes and marks matches `stale` with the `invalidated` tag. The first such change halves their half-life, with a floor of 1 day. The pair keeps that text out of automatic sharing and new merges (`src/base/memory/stale-mark.ts`, `src/domain/sharing/share.ts:361-375`).

A correct but rarely used note can miss rehearsal. After more than 30 days without retrieval, `confidenceFacets` reports `agedOut` alongside the stored tier, exempting pinned and verified notes. The replay sampler collapses both reasons into `stale` and skips them before weighting survivors (`src/base/memory/strength.ts:206-237`, `src/domain/consolidate/replay.ts:76-94`).

```mermaid
%% caption: A reviewer decides whether a held note can return to its scope. The separate value check runs on each new write.
flowchart TD
    W["Screen a member’s<br/>shared note"] --> G{"Tenant digest<br/>matches?"}
    G -->|Yes| B["Refuse the write"]
    G -->|No| S{"Did the screen<br/>flag it?"}
    S -->|Yes| Q["Pending in quarantine<br/>outside default recall"]
    Q --> D{"Review decision"}
    D -->|Reject| H["Row stays hidden<br/>Digest list unchanged"]
    D -->|Approve| A["Restore original scope"]
    A --> L["Eligible for recall"]
    S -->|No| L
```

## 3. Architecture

The Node package requires Node 22.16.0 or later. `hippo init` prepares a project store. The SQLite implementation uses `node:sqlite`, FTS5 and Markdown mirrors. The CLI and stdio MCP server can work directly against local files. A team can run `hippo serve` and give each caller a key (`package.json`, `src/db/sqlite.ts`, `src/server.ts`).

Lexical retrieval works offline. Embeddings default to `auto` with a local provider, and an operator can configure an API provider. A project backup can miss copies shared to the global store. Include both locations when restoring a developer’s working context.

## 4. Essential Implementation Paths

| Operation | Follow the state change |
| --- | --- |
| Save from MCP | `runRememberTool` in `src/surface/mcp/memory-tools.ts` calls the API. `writeRemembered` in `src/api/memories/remember.ts` selects the ordinary write or a write with a review record. |
| Learn from a correction | `extractFromTexts` in `src/surface/capture/extract.ts` identifies rules. `settleRules` in `src/store/sqlite/capture/captures.ts` links displaced rules to successors. |
| Retrieve | `loadRecallPool` in `src/api/recall/rank-search.ts` collects local and global candidates. `searchByEngine` in `src/domain/search/engine.ts` dispatches ranking. |
| Assemble context | `src/surface/cli/context.ts` passes the rendering cost to `contextGet`. `src/api/context/context-render.ts` prices the lines the hook prints. |
| Consolidate | `src/api/sleep/sleep-run.ts` runs the quality audit. `src/domain/consolidate/merge.ts` builds or holds merges. |
| Decide a held item | `src/api/auth/quarantine.ts` checks the reviewer. `src/store/sqlite/connectors/quarantine.ts` changes the queue record and appends the event. |
| Reject a value | `src/surface/cli/rejections.ts` calls `rejectOnHost`. `applyRejection` in `src/store/sqlite/review/rejections.ts` commits the digest before removing copies. |

## 5. Memory Data Model

A `MemoryEntry` belongs to the buffer, episodic, semantic or trace layer. It carries a tenant, owner, scope and origin project. The optional `leadIn` supplies context for a short response. Parent ids link a merge to the notes it combines (`src/base/memory/entry.ts`).

**A replacement can end a note's validity without matching the query.** Search for RabbitMQ after a switch to Kafka. A lexical search can find the RabbitMQ note alone. For `--as-of`, `currentRows` fetches its successor by id from the available stores before comparing `validFrom`. Once Kafka takes effect the old note drops out (`src/api/recall/rank-search.ts:141-154`, `src/domain/search/as-of.ts`).

Policies store a half-open interval `[valid_from, valid_to)` alongside `created_at`, `superseded_at` and `closed_at`. The in-force query checks later versions recursively and excludes closed policies. Closing a policy can therefore remove it from a query about a date before closure (`src/db/migrations/v33.ts`, `src/store/sqlite/records/objects.ts:115-139`, `tests/db/policies-store.test.ts:88-115`).

## 6. Retrieval Mechanics

The CLI passes a tenant into its API context. SQLite builds tenant, scope and project predicates for the candidate window. The caller's own personal scope and grants can expand the default set. Hippo also requests project matches separately when public rows could crowd them out (`src/surface/cli/recall.ts:48-54`, `src/store/sqlite/recall/search-rows.ts:187-210`, `src/api/recall/rank-search.ts:171-193`).

Hybrid search blends BM25 with cosine similarity when embeddings are available. MMR can diversify the head of the result list. With embeddings, `--graph-stream` adds a graph proximity ranking to local reciprocal rank fusion (`src/domain/search/hybrid.ts`, `src/domain/search/rerank.ts`, `src/api/recall/rank-search.ts:236-274`).

Physics ranking is off by default. It uses gravity, momentum and cluster amplification. Historical queries fall back to hybrid search because the particle table stores current positions and masses (`src/base/rank/physics-config.ts:41`, `src/domain/search/physics-search.ts:100-128`).

## 7. Write Mechanics

Direct `remember` waits for the write. An ordinary note can enter lexical search on commit. The API awaits indexing for eligible writes and checks whether background consolidation is due. A held note must first pass review to enter its requested scope (`src/api/memories/remember.ts:323-383`, `src/api/sleep/auto-sleep.ts`).

**Turn order matters when a user changes a rule twice in one session.** The labelled correction parser looks for a reason introduced by “because” in a user's follow-up. Capture can pin the resulting rule. A separate model pass can select rules from the user's sentences (`src/surface/capture/extract.ts:545-568`, `src/surface/capture/command.ts:645-650`, `src/surface/capture/follow-up.ts`).

When turn positions are available, `saidRanks` orders the batch by when the user spoke, placing reversals after plain rules within a turn. A reversal can retire a matching project rule while preserving a later restatement. With a missing position, batch order decides (`src/store/sqlite/capture/captures.ts:143-199`).

Whole-store sleep pages through all tenants for deduplication and the quality audit. Before comparing merge candidates, Hippo groups them by tenant, scope and origin project (`src/domain/consolidate/merge.ts:148-166`, `src/base/scope/recall-scope.ts:449-457`).

**Sleep review defaults off.** The audit can remove eligible errors automatically. With `review.enabled`, sleep holds eligible junk and proposed non-personal merges. A held merge leaves its sources in use and defers shortening their half-lives until acceptance (`src/api/sleep/sleep-run.ts:316-349`, `tests/core/review-mode-holds-merges.test.ts:84-110,129-148`).

**An explicit replacement has a different waiting period.** When a member's `supersede` triggers quarantine, SQLite links the old note to its successor immediately. Default recall can therefore return neither version while review is pending. Approval releases the successor with its instruction warning intact (`src/store/sqlite/connectors/connector-writes.ts:88-101`, `tests/api/member-instruction-frame.test.ts:157-174`).

Decay has a separate recovery path. Faded notes normally go dormant, with 180 days of retention by default. The operator can restore them. A faded note flagged as a secret goes directly to deletion (`src/base/config/config.ts:311-317`, `src/domain/consolidate/decay.ts:45-62`, `src/api/sleep/dormant.ts`).

## 8. Agent Integration

The Claude Code plugin asks for pinned context and 5 recent items on prompt submission, captures state before compaction and requests it on resume. The CLI context budget defaults to 1,500 estimated tokens and reserves space for the rendered headings (`extensions/claude-code-plugin/hooks/hooks.json`, `src/base/util/limits.ts:72`, `src/surface/cli/context.ts:125,289`).

**Choose the transport to match the actor.** Stdio MCP runs as the local operator. HTTP MCP carries the authenticated role and owner. The review protection below applies to member writes on the server. An agent with the local operator's powers sits outside that boundary (`src/surface/mcp/protocol.ts:152-165`).

The HTTP route for whole-store sleep requires a loopback caller and host administrator authority. An admin key for another tenant fails the second check (`src/surface/server/route-table.ts:185-188,332-344`, `src/surface/server/auth.ts:380-389,543-546`).

## 9. Reliability, Safety, and Trust

### Who can release a flagged note?

A member can submit a note through `hippo_remember` or `POST /v1/memories`. For a non-personal write with an ordinary member key, `screenWrite` checks for instruction-like text across content, lead-in and tags. On the SQLite review path it puts a match under `quarantine:private:…`. The same transaction records the original scope, a `pending` decision and a `quarantine` event (`src/api/memories/write-screen.ts`, `src/store/sqlite/connectors/connector-writes.ts:35-52`).

A member with ordinary write access cannot decide the item. The dashboard, CLI and HTTP handlers reach the review API. I found no quarantine decision verb in the MCP registry (`src/surface/mcp/request.ts`, `src/surface/server/routes/admin.ts`, `src/surface/dashboard/dashboard-actions.ts`).

**The check survives giving the writer review rights.** A delegated member needs both read and review access to the restricted scope. For a flagged instruction, `refuseOwnFlagged` bars approval and editing when the writer matches the reviewer or ownership is missing. A writer with that review grant may reject their own item. Admins bypass this owner check (`src/api/auth/quarantine.ts:94-132`).

This earns [human review](../../methodology/atlas-rubric/#human-review-surface) for the member path. It establishes a separate authority for admission. It cannot establish who operates an administrator credential.

**Approval also checks what the reviewer is accepting.** A proposed promotion names its source. If that source disappears, changes text, moves project or scope, or gains a successor, approval returns HTTP 409. Rejection remains available (`src/api/auth/review-source.ts`, `tests/api/promotion-needs-a-yes.server.test.ts:305-320`).

### What survives rejection?

| Operation | Effect on the stored note | Effect on another write |
| --- | --- | --- |
| `hippo forget` | Removes the eligible row and follows derived facts, merges and shared copies. A person's promoted copy can remain and is reported. | The text can be learned again. |
| `hippo quarantine reject` | Marks the queue record rejected and leaves the note in its quarantine scope. | The decision applies to this item. |
| `hippo reject` | Records a tenant-wide value key and removes matching copies in reach, including dormant copies. | A matching introduction fails until the key is lifted. |

The distinction is visible in the writers. `rejectQuarantined` changes `memory_quarantine` and appends `quarantine_reject`. `applyRejection` inserts into `rejected_values`. An id rejection of a row with a lead-in keys the answer together with its context. Rejecting `--value` keys the answer across lead-ins (`src/store/sqlite/connectors/quarantine.ts:339-355`, `src/store/sqlite/review/rejections.ts:232-265`, `src/api/memories/forget.ts`).

The guard hashes NFC-normalized, lowercased text with whitespace collapsed and trimmed. It checks both relevant identities on a new write. Refreshing the same content under the same id and tenant is allowed (`src/base/records/rejection-digest.ts`, `src/store/sqlite/review/rejection.ts:136-179`).

**Blocking a new copy and removing existing copies commit separately.** Hippo commits the digest, scans the tenant in pages, rechecks holders under a write lock, then removes them. If cleanup fails, the guard can be active while old copies remain. Repeating the rejection retries cleanup (`src/store/sqlite/review/rejections.ts:195-265`).

### What the audit proves

A quarantine approval restores scope and appends `quarantine_approve` inside one write transaction. A retention prune deletes old events for one tenant and records its own cutoff and count together. A dry run counts rows. For value rejection, `audit` catches a logging failure and reports it, so a missing event cannot rule out a committed change (`src/store/sqlite/audit/audit.ts:182-199`, `src/store/sqlite/audit/audit-event.ts:17-34`).

## 10. Tests, Evals, and Benchmarks

I read the committed tests and result files. I did not install Hippo, run its tests or repeat the benchmarks.

- **Review authority.** `tests/api/scope-review.server.test.ts:210-234` submits flagged notes over HTTP and MCP. It expects HTTP 403 on self-approval and self-edit, checks that the item remains pending and lets a different reviewer act.
- **Negative retrieval.** `tests/core/review-mode-holds-junk.test.ts:71-90` stores a short capture and a build cache fact. After sleep, the query `nope build cache` must return the fact and exclude the held id. The case at lines 176–188 approves a held row and checks it after 2 more sleeps.
- **Reintroduction.** `tests/entry/entry-writes-conformance.test.ts:212-237` requires a refusal event and an empty readback for the banned write, then checks the successful write event for identical text in another tenant.
- **Validity.** `tests/core/recall-superseded-window.test.ts:71-80` searches for RabbitMQ before and after the Kafka replacement using the same as-of date.

**Does a correction change what the agent does?** Kit Fun So's [AI-PsychosisBench paper](https://kitfunso.github.io/AI-PsychosisBench/paper.pdf) measures the first later opportunity to repeat a mistake. In round 3, the Opus control with saving disabled matched Hippo. An empty store changed the instructions the agent saw. Round 6 seeded both arms with the same 4 unrelated lessons.

With Claude Code's own memory enabled, the [round 6 output](https://github.com/kitfunso/hippo-memory/blob/5c7cb9b73843eb5d50d631ce75f97067928406da/docs/evals/z0-r6/memory-on.txt) gives 22 repeats in 152 opportunities with saving on and 43 in 152 with saving off. The paired estimate across 29 repositories was a reduction of 14.1 percentage points (95% interval 7.6 to 20.6). The [published rates](https://hippo-memory.com/benchmarks/) of 15.5% and 28.4% are fitted means. Subtracting them answers a different statistical question.

The [experiment record](https://github.com/kitfunso/hippo-memory/blob/5c7cb9b73843eb5d50d631ce75f97067928406da/docs/evals/2026-12-24-z0-round6-result.md) identifies a frozen build with package version 1.71.0. Saving includes session-end learning and imports. The experiment estimates the combined effect of saving in that build. It does not isolate the effect of human review in 3.41.1.

## 11. For Your Own Build

### Steal

- Check authorship again on **edit**. A reviewer who can rewrite a held note into an active successor has an admission path.
- Fetch successors by id for historical reads. A correction that replaces every keyword should end the old claim just as reliably as one that shares its vocabulary.
- Give both arms of a saving experiment the same initial store. An empty-state prompt can change the agent's behavior on its own.

### Avoid

- Avoid a single “Reject” button for both declining a source and forbidding a value. Name the affected scope in each control.
- Avoid reporting deletion as complete when the digest commits. Show whether the scan for existing copies finished.

### Fit

Hippo suits teams that want several coding agents to share project conventions and can operate a server for delegated review. A developer using local hooks can keep the storage simple. A team requiring independent approval for every write would need to govern local operator access and the paths that admit ordinary notes automatically.

## 12. Open Questions

- How many useful corrections miss replay solely because a project sat idle for more than 30 days?
- With the same seeded control, how much of the reduction in repeat mistakes survives if session-end imports and Git learning are disabled separately?
- For how long do teams lose access to a rule while a flagged replacement awaits review?

## Appendix: File Index

| Concern | Files |
| --- | --- |
| Schema and mirrors | `src/db/migrations/v11.ts`, `src/db/migrations/v33.ts`, `src/db/migrations/v41.ts`, `src/base/memory/markdown.ts` |
| Capture and correction | `src/surface/capture/extract.ts`, `src/store/sqlite/capture/captures.ts`, `src/api/memories/forget.ts` |
| Recall and context | `src/store/sqlite/recall/search-rows.ts`, `src/api/recall/rank-search.ts`, `src/api/context/context-render.ts` |
| Maintenance | `src/api/sleep/sleep-run.ts`, `src/domain/consolidate/decay.ts`, `src/store/sqlite/audit/hold-junk.ts` |
| Review and tools | `src/api/auth/quarantine.ts`, `src/surface/mcp/request.ts`, `src/surface/server/route-table.ts` |
| Tests and results | `tests/api/scope-review.server.test.ts`, `tests/core/review-mode-holds-junk.test.ts`, `docs/evals/z0-r6/memory-on.txt` |

### Recorded searches

```sh
git grep -inE 'quarantine(Approve|Reject)|approveQuarantined|reviewScopes|quarantine_approve|hippo_approve|hippo_quarantine'
git grep -inE 'quarantine[_ ]reject|rejectQuarantined|quarantineReject[(]|insert into rejected_values'
git grep -inE 'UPDATE[[:space:]]+audit_log|DELETE FROM audit_log|INSERT INTO audit_log'
git grep -nE 'sampleForReplay|isOutOfDate|rejectionDigest|currentEntries[(]|review[.]enabled'
git grep -inE 'arxiv|bibtex|@article|@misc|citation|doi[.:]|paper.pdf' -- README.md docs
```

## History

**2026-12-29** — [`5c7cb9b73843eb5d50d631ce75f97067928406da`](https://github.com/kitfunso/hippo-memory/commit/5c7cb9b73843eb5d50d631ce75f97067928406da) — 1,538 commits on, package 3.41.1. The [member approval gate](#9-reliability-safety-and-trust) earns `human_review`. The other 6 marks stand. The previous summary said 1.31.0 at a 1.41.0 pin and the overview denied a value guard that existed. The cited negative case tested invalidation. A separate recall test supported the mark at that pin. The [sleep audit](#7-write-mechanics) can hold junk and merges for review. [Section 10](#10-tests-evals-and-benchmarks) separates the saving experiment from the release. I screened 6 plugin and server launch surfaces, 10 recent dependency files, 4 build or test hooks and 5 unpinned surfaces. I installed and ran nothing from Hippo.

**2026-09-19** — [`f774b2db885d7f7c87dccb38b7f0ae919b14dc36`](https://github.com/kitfunso/hippo-memory/commit/f774b2db885d7f7c87dccb38b7f0ae919b14dc36) — `trust_state` re-tested against the narrowed line: a state answers whether a memory may be acted on and gets used for filtering, where a confidence number answers how sure and gets used for ranking. The mark stands, and the record that carried it was wrong in both directions. It said `stale` is computed and never stored; `invalidateMatching` writes it onto every matching row (`src/invalidation.ts:138`), halving the half-life and tagging the row `invalidated`, and the supersession path writes it at `src/cli.ts:5195` — the 14 September entry below describes that writer in its own words while the record beside it denied one existed. It also said no test pins the pinned-and-verified exemption; `tests/confidence-display-facets.test.ts:156` and `tests/confidence-tier-preserved.test.ts:78` both do, and both predate the pin that reading used. What the mark actually rests on is narrower and better than what was written down: the stored tier and the derived age-out are two fields, not one (`confidenceFacets`, `src/memory.ts:456-458`), `resolveConfidence` (`:475-477`) is a one-line shim kept for the single caller that needs a scalar, and that caller is the only filter — `sampleForReplay` (`src/replay.ts:105`) drops a stale survivor from consolidation rehearsal. No ranking path reads `confidence` at all: `src/rrf.ts`, `src/salience.ts`, `src/memory-value.ts` and `src/recall-scope.ts` never mention it. That is the passing shape — a state that filters one read path and never enters a score. Section 2, the matrix row, the diagram and the Avoid bullet were rewritten to match. Screened again first: eleven freshness findings are shallow-clone artefacts dating every file to the tip, the three exec findings are the two npm lifecycle hooks and a pytest `conftest.py`, and the licence is unchanged MIT. Nothing was installed and no suite was run.

**2026-09-14** — [`da122e6b07effdc1153f514438d80d028d39dda2`](https://github.com/kitfunso/hippo-memory/commit/da122e6b07effdc1153f514438d80d028d39dda2) — re-read, 52 commits past the previous pin. All six marks stand and each mechanism was re-checked in source. Two fixes land on them directly. **A read was undoing an invalidation.** `hippo invalidate` marks a memory wrong by storing confidence `stale`, and the context path rewrote it — `confidence: e.confidence === 'stale' ? 'observed' : e.confidence` — so one recall restored the tier while the `invalidated` tag stayed on the row, leaving a memory that looked rejected and was treated as observed. The line is gone, the replacement comment states the principle it violated (confidence *"is an epistemic tier"*, not something a read derives), and `tests/invalidation-survives-recall.test.ts` pins it by name. This corpus keeps finding the same class — an archive erased by re-assertion, a record keyed on an id the next write reuses — and this is the sharpest form of it, because reading is the operation least expected to change what it reads. The second fix separates the stored confidence tier from the derived age-out, which is the same distinction one layer down. Beside them the schema gained two hardenings: a trigger rewritten so a `NULL` kind cannot bypass the check substitute, and `UNIQUE(memory_id, archived_at)` on `raw_archive` so re-archiving one id in the same instant cannot produce ambiguous audit rows. Screened again first; nothing was installed and no suite was run.

**2026-08-19** — [`e928179a3b35e8fe5837878aed071d6025ced45c`](https://github.com/kitfunso/hippo-memory/commit/e928179a3b35e8fe5837878aed071d6025ced45c) — re-read six commits on, prompted by hippo's own roadmap publishing a source-verified rebuttal of this report. Two of its three claims hold and are corrected here.

**The bi-temporal paragraph was wrong twice in one sentence.** It said `memories` carries `valid_from`/`valid_to` backfilled from `created`, and that no read-path filter on them was found. Migration 11 adds `valid_from` and `superseded_by` and no `valid_to` at all; `valid_to` exists on `policies` alone (`src/db.ts:1344`). And the filter is there in both recall pipelines — successor `valid_from` mapped at `src/search.ts:429` and `:1113`, entries later than the requested instant dropped at `:433` and `:1117`. "A pair of unused columns" was one column, and it is used. The error understated the system on the axis the report otherwise credits it for.

**`negative_eval` is carried.** The mark was withheld because `src/eval-suite.ts`'s `FeatureTestCase` has no must-not-appear field. That is a fact about one fixture schema, and the rubric asks for committed evaluation cases: `tests/l9-tenant-scoping.test.ts` asserts `not.toContain(bId)` at `:101` and that a second tenant's entry never acquires the first's `invalidated` tag at `:106` and `:495`. Boundary assertions rather than content ones, which is the narrower half of the mark and the half most of the corpus lacks.

The third claim does not apply to this text: the staleness paragraph already records that `resolveConfidence` short-circuits on `pinned` and `verified`, corrected in the 15 August reading. Every mark now carries an evidence record. The screen reported no auto-run file, three manifests inside the cooldown and two `package.json` build hooks; nothing was installed and no test was run.

**2026-08-15** — [`35815a04026c685594e7d80ecb94f73662508186`](https://github.com/kitfunso/hippo-memory/commit/35815a04026c685594e7d80ecb94f73662508186) — re-pinned at release v1.31.0. Screened again before reading: no auto-run surface, several manifests inside the cooldown, build-time execs; nothing was installed or run. [`6d12a00e9d1426d89a53f545dbc297d027068ee0`](https://github.com/kitfunso/hippo-memory/commit/6d12a00e9d1426d89a53f545dbc297d027068ee0) (AT1) added a rejected-value tombstone — a `rejected_values` table (migration v41) keyed on `(tenant_id, digest)` where the digest is a SHA-256 of the normalized content, with no foreign key so the record outlives the memory, and a `checkRejectionGuard` at the single write choke point (`src/store.ts:1172`, and the consolidation batch path at `:1986`) that refuses to re-write a rejected value across capture, import, sync and index rebuild. That earns `tombstone` and reverses this report's former central finding; the residual limit is exact-normalized-value matching, so a paraphrase evades it. The audit op union grew to cover `reject_value`/`reject_refusal`/`unreject_value` and the previously-missing `conflict_resolve`. Two additive features are context: [`2a4619aef20b2e920f8d4e37980b11a91bae0e53`](https://github.com/kitfunso/hippo-memory/commit/2a4619aef20b2e920f8d4e37980b11a91bae0e53) (CS1) installs PreCompact-capture and compact-aware re-injection hooks so working state survives a context compaction, and LC2-E3 adds an opt-in (default-off) learned-value *rescue* veto over the sleep decay pass that can only spare a condemned memory, never condemn one. Size grew to ~50,000 lines of TypeScript; the stack row is promoted from seeded to reviewed. The four prior marks (`trust_state`, `bitemporal`, `scope_enforced`, `audit_log`) were re-verified against `src/memory.ts`, `src/policies.ts`, `src/store.ts` and `src/audit.ts`. No paper exists.

**2026-08-04** — [`a9c7cca3613b6571bfb37ad1fb6c070b7c976197`](https://github.com/kitfunso/hippo-memory/commit/a9c7cca3613b6571bfb37ad1fb6c070b7c976197) — first reading.
