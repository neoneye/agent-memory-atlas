---
title: "Mirabase"
eyebrow: "A citation can move before the fact changes"
description: "Mirabase tracks quotes across file versions and checks rejected statements again when extraction commits. A stale citation can outlive its grace period."
root: ../..
page_kind: system
source_name: "mirabase/mirabase"
source_url: https://github.com/mirabase/mirabase
archive_name: "mirabase--mirabase"
revision: 4d45ceb4548832f0a8812ac646531801ae99f07b
revision_url: https://github.com/mirabase/mirabase/commit/4d45ceb4548832f0a8812ac646531801ae99f07b
analyzed_at: 2026-12-29
licence: "Apache-2.0. NOTICE identifies an MIT test and the dependencies shipped in the container. Contributions require DCO sign-off."
size: "3,904 tracked files, including 1,862 TypeScript files under apps/mirabase-engine/src"
activity: "361 commits from 8 to 26 December 2026 at v0.12.0"
tests: "760 files ending in .test.ts under the engine's src directory. I inspected selected cases without running them."
capabilities: "tombstone, trust_state, bitemporal, scope_enforced, audit_log, negative_eval"
capability_evidence:
  tombstone: "Rejected fact in the developer API | apps/mirabase-engine/src/cloud-api/memory-commands.ts:375-388, consolidation/fact-suppressions.ts:62-94, :146-177, consolidation/entry-distillation.ts:1126-1134 | Rejection fingerprints the statement and source quotes. The distillation commit rechecks under a shared lock. Quote matching is local to the entry. | developer-api/memory-governance.concurrency.test.ts:248-274"
  trust_state: "Candidates for document facts | cloud-api/document-review.ts:25-41, consolidation/entry-distillation.ts:752-761, cloud-api/memory-commands.ts:355-388, cloud-api/memory-index-read.ts:57-93 | An MCP edit produces pending candidates. Review promotes or rejects them. The confirmed index filters the lifecycle state. | developer-api/mcp-provenance-context.acceptance.test.ts:82-158"
  bitemporal: "Claim intervals | migrations/core-baseline-ddl.ts:2061-2071, memory/semantic-kernel.ts:163-168, :256-310, cloud-api/memory-commands.ts:300-312, cloud-api/memory-index-read.ts:73-87 | A validity cutoff supplied by PATCH can differ from the recording interval of the claim revision. The index checks validity against the current time. | developer-api/dreams-m2-followup.test.ts:82-116"
  scope_enforced: "Space memory index | cloud-api/memory-index-read.ts:57-96, cloud-api/document-review.ts:25-41 | The index selects visible entries in the requested collection before grouping by cell and statement. The same text can have different citation ids for two readers. | developer-api/memory-index.test.ts:192-208"
  audit_log: "Developer API governance decisions | cloud-api/memory-commands.ts:388, cloud-api/memory-proposals.ts:290, :335, access/access-events.ts:166-189, :258-267, lifecycle/access-event-retention.ts:6-44 | Reviews and proposal decisions append access events in their transaction. Retention removes expired events after 365 days by default. | developer-api/memory-proposals.test.ts:213-223"
  negative_eval: "Edited document in MCP context | ingest/stage-distill.ts:550-563, consolidation/entry-distillation.ts:1126-1188 | An edited sentence is absent from the returned context while the new location and citation are required. The untouched memory retains its id. | developer-api/mcp-provenance-context.acceptance.test.ts:119-161, developer-api/memory-index.test.ts:251-269"
stack_storage: "postgres"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A versioned entry, an extracted fact and a claim revision with a row per distinct supporting quote"
  storage: "PostgreSQL for facts, provenance, search and history. S3-compatible object storage for bytes."
  retrieval: "Reciprocal rank fusion across enabled text, vector, fact and relation branches. A separate confirmed index groups visible facts."
  write: "Publication moves quote anchors before scheduling extraction. The commit rechecks suppressions."
  update_delete: "An edit can retire a fact. API forget hides a group for a restore window. Erasure and rejection also constrain later extraction."
  scoping: "Tenant, Space, read roots and private memory scope. The index filters before choosing citation ids."
  integration: "REST, MCP and a generated MEMORY.md index"
  background: "Distillation jobs, stale support checks, retention sweeps and optional cleanup"
  trust: "Pending document candidates need confirmation. Conversation directives must match user text."
  strengths: "Rejection can stop extraction that began before the review committed"
  risks: "Repeated quotes select the first occurrence. A stale source elsewhere can block retirement."
---

## 1. Executive Summary

Mirabase gives agents a shared file store and memories extracted from the files. When a sentence moves, its citation can follow it without another model call. When the sentence disappears, the old answer can remain available while a worker prepares its replacement.

**Check the evidence and the answer separately.** A stale quote, a rejected candidate and a forgotten memory have distinct effects on retrieval. The most useful protection against a late extraction lives in the transaction that accepts its output.

Paths below are relative to `apps/mirabase-engine/src/` unless marked otherwise.

## 2. Mental Model

A file says the backup tapes are in the north warehouse. An agent edits it to say south. Publication changes the file version and marks the north quote stale. Whether north remains eligible depends on the next job, the other sources and the writer's authority.

```mermaid
%% caption: A changed document can move a citation, leave a fact waiting for replacement or retire it during publication.
flowchart TD
    P["Publish changed file"] --> Q{"Quote found?"}
    Q -->|yes| L["Move live anchor<br/>to first occurrence"]
    Q -->|no| S["Mark support stale"]
    S --> T{"Can extraction run?"}
    T -->|no| R["Check other support"]
    T -->|yes| W["Old fact may be served<br/>while job runs"]
    W -->|commit| C["Check suppressions<br/>and review policy"]
    W -->|grace elapsed| R
    R --> D{"Other support?"}
    D -->|yes| K["Keep fact"]
    D -->|no| X["Retire owned fact"]
    C --> N["Write eligible facts<br/>and retire displaced ids"]
```

## 3. Architecture

The TypeScript engine serves REST and MCP callers. The object store writes source bytes through an S3 client. PostgreSQL holds the parsed text, entries, versions, extraction ledger, facts, claims and evidence. The worker pool runs extraction and maintenance separately from the request that supplies a file (`object-store/s3.ts:191-215`, `ingest/stage-publish.ts:112-125`, `:214`, `server-runtime.ts:313`).

The source can survive a memory correction. A reader with file access may deliberately request the old version even after the corrected memory wins. Removing a derived answer and erasing the original file are separate operations.

## 4. Essential Implementation Paths

| Question | Follow |
| --- | --- |
| Can a file produce a confirmed fact? | `cloud-api/document-review.ts:25-41` and `consolidation/entry-distillation.ts:752-761` |
| Who moves the quote? | `ingest/stage-distill.ts:550-563` → `consolidation/entry-distillation.ts:642-646` → `memory/provenance.ts:342-397` |
| Who can refuse a late write? | `consolidation/fact-suppressions.ts:77-94` and `consolidation/entry-distillation.ts:1126-1138` |
| When does stale support expire? | `memory/forgetting.ts:43-67` → `cloud-api/memory-lifecycle-sweep.ts:54-79` |
| Where does an API forget end? | `cloud-api/memory-forgetting.ts:121-136` → `cloud-api/forgotten-retention.ts:178-220` |

## 5. Memory Data Model

**The unit of support is a distinct quote in an entry.** A provenance row keys on tenant, memory kind, memory id, entry id and quote hash. Repeating the same sentence twice in one entry gives a single key. A distilled fact without a citation to its own entry gets an empty quote there. A newly inserted live row can therefore have null offsets (`memory/provenance.ts:88-111`, `:123-169`).

`written_version_id` preserves the initial version while `version_id` follows publication. For changed content, PostgreSQL `strpos` locates the first exact occurrence. `octet_length` converts the prefix and quote into byte offsets. The edit can leave a perfectly matching citation in the wrong paragraph (`memory/provenance.ts:342-397`).

The claim has separate validity and recording intervals. A fact revision closes `recorded_to` and a new claim can carry an independently supplied `valid_from`. An API caller can set `valid_to` without rewriting the recording date (`migrations/core-baseline-ddl.ts:2061-2071`, `memory/facts.ts:164-217`, `memory/semantic-kernel.ts:163-168`, `:256-310`, `cloud-api/memory-commands.ts:300-312`).

## 6. Retrieval Mechanics

The search pipeline fuses ranked candidates from text, dense retrieval and enabled fact and relationship branches. The embedding branches depend on a configured index (`recall/retrieval-candidates.ts:242-270`).

With dreaming enabled, the server includes distilled facts in `MEMORY.md`. The legacy format omits them (`cloud-api/resources/memory-file.ts:79-92`, `developer-api/memory-index.test.ts:145-161`).

**The confirmed memory index filters before choosing a citation.** It limits entries to the reader's visible part of a Space, joins the extraction ledger to active facts, checks confirmation and applies the latest claim's validity window. Only then does it group equal statements within a memory scope and select a representative id. Two readers can see identical wording with different references (`cloud-api/memory-index-read.ts:57-96`).

That query has no requirement that the quote be live. A stale support row can coexist with an active, confirmed fact and a current validity window.

## 7. Write Mechanics

**The grace period depends on scheduling.** Publication compares the new hash with the extraction ledger. An unchanged hash lets the engine move supporting rows together. Changed text triggers quote lookup. If extraction is disabled, unconfigured or excluded, publication calls the retirement check immediately (`ingest/stage-distill.ts:506-515`, `:550-563`, `consolidation/entry-distillation.ts:642-646`, `:697`).

Otherwise the worker rechecks suppression and withdrawal before writing the extracted set in a transaction. An identified replacement can create an `updates` edge and close the old claim. A conversational directive records `forgets`. A reversible API forget records `forgotten`. I found `extends` in a test fixture and neither `extends` nor `derives` in a production relation write (`ingest/stage-distill.ts:1156`, `:1283`, `consolidation/entry-distillation.ts:1126-1188`, `consolidation/directive-retirement.ts:324`, `memory/provenance.ts:75`, `:981-994`).

**A rejected sentence can stop a write in flight.** Review takes an exclusive lock and records fingerprints of the statement and its supporting quotes. Extraction takes the shared lock before checking the generated facts. A matching statement can be suppressed across the Space or private scope, while the quote fingerprint follows the individual entry. An entry-only erase narrows that reach (`cloud-api/memory-commands.ts:375-388`, `cloud-api/memory-governance.ts:579-594`, `:742-743`, `consolidation/fact-suppressions.ts:62-94`, `:146-177`, `memory/suppression-scopes.ts:19-31`).

## 8. Agent Integration

MCP file writes produce candidates even when the underlying key has `memory:confirm`. A client without review permission cannot supply confirmation in the document. The REST review route checks that capability. A suitably privileged client can call the route, which makes this a credential boundary without a guarantee of independent human review (`cloud-api/document-review.ts:25-41`, `cloud-api/resources/developer-memory-routes.ts:277-285`).

For a conversational forget request, the engine compares the model's quotes with user turns after removing marked quotations and code. It checks the primary keyword against a request in the user's words. Plain pasted prose can look like the user's instruction. The batch policy selects immediate application only for a confirmed non-MCP conversation (`ingest/stage-distill.ts:1387-1402`, `memory/directive-guard.ts:37-46`, `:358-407`, `cloud-api/entry-ingest.ts:346-362`).

## 9. Reliability, Safety, and Trust

**A second stale source can block retirement.** After a default grace period of 6 hours, the sweep selects facts owned by the entry named in their distilled id. Another entry with live **or stale** source support disqualifies a fact. The second entry cannot retire it through that sweep either, because it does not own the id. If both excerpts disappear and neither job completes, elapsed time alone cannot settle the fact (`memory/forgetting.ts:43-67`, `memory/provenance.ts:759-783`, `consolidation/entry-distillation.ts:554-602`).

The worker skips locked entries and checks support again under lock. Unused memories can only be reported. Cleanup for aged, fully retired support defaults to reporting and requires `MIRABASE_MEMORY_FORGETTING=apply` for erasure. API forget has its own restore window, 30 days by default, followed by a separate erasure sweep with retries (`memory/forgetting-policy.ts:20-28`, `:55-61`, `cloud-api/memory-lifecycle-sweep.ts:54-79`, `:124-163`, `cloud-api/forgotten-retention.ts:42`, `:163-220`).

Governance writes append an access event in the decision transaction. The developer API retention job removes events after 365 days by default. This audit tells an operator that review occurred. It does not preserve the old sentence indefinitely (`access/access-events.ts:166-189`, `:258-267`, `lifecycle/access-event-retention.ts:6-44`).

## 10. Tests, Evals, and Benchmarks

I read the fixtures and ran none. The MCP acceptance test edits the warehouse, retrieves the old file, confirms the new candidate and checks the actual context for the new location and the absence of the old one. The untouched fact keeps its id (`developer-api/mcp-provenance-context.acceptance.test.ts:82-161`).

A concurrency test pauses a second extraction, rejects a candidate from the first and resumes the job. It requires exactly one statement to survive and excludes the rejected wording. A separate test checks that undo preserves a manually supplied validity cutoff (`developer-api/memory-governance.concurrency.test.ts:248-274`, `developer-api/dreams-m2-followup.test.ts:106-116`).

The cleanup fixture inserts 100 protected entries ahead of one due entry. One of the protections is an aged stale quote in a different entry. The test requires exactly that last entry to be retired. A follow-up scan with a limit of 1 must find nothing else due. It seeds the rows directly, so it leaves the two-file editing sequence untested in that fixture (`memory/forgetting.test.ts:24-55`).

The [project's LoCoMo figures](https://github.com/mirabase/mirabase/blob/4d45ceb4548832f0a8812ac646531801ae99f07b/docs/benchmarks.md) cover a v1 API with hosted reranking. They do not measure the v2 edit and retirement paths.

## 11. For Your Own Build

### Steal

Test a correction while extraction is waiting for its model. Require both the absence of the old statement and survival of an unrelated one.

### Avoid

Treating a live quote as evidence of which occurrence the writer meant. Keep surrounding text or an occurrence identifier for repeated sentences.

### Fit

This design suits a shared file service where citations must follow edits. A system with strict freshness requirements should decide whether to serve facts whose last live source just disappeared.

## 12. Open Questions

If the only remaining support is stale in a second file, which worker should resolve the disagreement? Should the answer mention the pending edit until that decision lands?

## Appendix: File Index

- `memory/provenance.ts` tracks quote anchors and relation records.
- `consolidation/entry-distillation.ts` controls replacement and retirement.
- `cloud-api/memory-index-read.ts` builds the visible fact list.
- `memory/forgetting.test.ts:24-78` checks selection under a batch limit.

### Recorded searches

- `git grep -niE 'relation: .(extends|derives).|INSERT INTO memory_relations|UPDATE access_events|DELETE FROM access_events'` checked relation producers and audit retention.
- `git grep -nEi 'pending_review|memory:confirm|review_state|fact_suppressions|valid_from|recorded_from'` located the reviewer boundary, write gates and temporal fields.
- `git grep -inE 'arxiv|bibtex|@article|@misc|citation|doi.org' -- README* 'docs/*'` led to the benchmark qualifications.

## History

**2026-12-29** — [`4d45ceb4548832f0a8812ac646531801ae99f07b`](https://github.com/mirabase/mirabase/commit/4d45ceb4548832f0a8812ac646531801ae99f07b) — First reading. Screening found committed hooks and an MCP manifest, 59 dependency surfaces inside the cooldown, 8 build-time execution points and 29 unpinned surfaces. I installed and ran nothing from the checkout.
