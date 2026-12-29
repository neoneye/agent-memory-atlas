---
title: "AgenticOS"
eyebrow: "Correct the past without losing the original answer"
description: "A PostgreSQL claim ledger separates when a fact applied from when the agent learned it, alongside editable notes scoped to the conversation audience."
root: ../..
page_kind: system
source_name: "vstorm-co/agenticos"
source_url: https://github.com/vstorm-co/agenticos
archive_name: "vstorm-co--agenticos"
revision: c798ddf042b4e88325716a239f7e8da60c9d780a
revision_url: https://github.com/vstorm-co/agenticos/commit/c798ddf042b4e88325716a239f7e8da60c9d780a
analyzed_at: 2026-12-29
licence: "Apache-2.0 for AgenticOS. The project documents separate AGPL-3.0-only or commercial terms for PyMuPDF in the backend image."
size: "13,234 tracked files. The 9 Python files in backend/app/services/memory total 5,016 lines. Backend version 1.135.0."
activity: "1,854 commits from 28 July to 29 December 2026 under 38 author names on the pinned history."
tests: "413 test functions across 21 backend test files matching test_memory*.py. I inspected the fixtures and did not run them."
capabilities: "trust_state, bitemporal, scope_enforced, audit_log, human_review, negative_eval"
capability_evidence:
  trust_state: "claim ledger | backend/app/services/memory/_claims.py:311-361 and :663-673, backend/app/repositories/memory_claim.py:354-364 | remember marks competing agent assertions disputed. The private profile selects only current claims in effect. Explicit recall can expose both alternatives with a disputed label, and consolidation can promote a later sourced claim | backend/tests/integration/test_memory_claims.py:133-146 and :1130-1171"
  bitemporal: "claim ledger | backend/app/services/memory/_claims.py:425-471, backend/app/repositories/memory_claim.py:341-390 and :839-887 | amend_observation empties the original interval and inserts a replacement for its old extent. create and set_status append revisions. With as_of and known_at, search reads the latest status and end known by that cutoff. Undated starts fail the historical predicate | backend/tests/integration/test_memory_enterprise.py:100-178"
  scope_enforced: "claim ledger | backend/app/agents/memory_scope.py:89-125, backend/app/services/memory/_runtime.py:228-257, backend/app/repositories/memory_claim.py:95-106 and :451-470 | The audience determines the scope and agent pairs. Runtime checks private membership and search applies organization, allowed pairs and visibility before ranking. A shared project transcript excludes the personal pairs | backend/tests/integration/test_memory_runtime.py:569-598"
  audit_log: "claim ledger | backend/app/services/memory/_runtime.py:411-441, backend/app/services/memory/facade.py:1108-1136, backend/app/core/audit.py:218-280 | A correction appends memory.claim.corrected to app_admin_audit_logs with actor and target in the mutation transaction. record_audit links the entry to the previous organization entry and advances a checkpoint. Automatic extraction uses claim revisions without the same per-claim audit action | backend/tests/integration/test_memory_runtime.py:638-686"
  human_review: "claim ledger | backend/app/agents/capabilities/memory_files/__init__.py:79-96, backend/app/services/agent_runner.py:1740-1813 and :11344-11385, backend/app/services/approvals.py:522-650 | In an unwaived chat share_memory parks a proposed wider copy as a ToolApproval. The decision service refuses internal run credentials and resume requires resolution. Authorized full web chat consent can preapprove it. Private remember writes directly | backend/tests/test_always_asking_approvals.py:82-115 and :520-545"
  negative_eval: "claim ledger | backend/tests/integration/test_memory_runtime.py:569-598 | test_a_project_chat_recalls_the_projects_claims_and_none_of_the_persons seeds two Friday statements and calls the actual tool. It requires the project launch in the answer and forbids the personal absence. An empty answer fails | backend/tests/integration/test_memory_runtime.py:569-598"
stack_storage: "postgres"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "Dated claims with optional typed values, objects and evidence, plus named notes"
  storage: "PostgreSQL claims, revisions, source links, note bodies and audit entries"
  retrieval: "Matched terms and subject or object filters for claims, PostgreSQL full-text ranking for notes"
  write: "Explicit tools, personal edits, queued extraction and workflow observations"
  update_delete: "Supersede, amend a closed interval, retract or erase through source links"
  scoping: "Organization and audience-derived scope paired with an optional agent ID"
  integration: "Pydantic AI memory_files capability, private prompt overview, HTTP routes and workflow node"
  background: "One extraction attempt per queued run, changed scopes checked every 15 minutes"
  trust: "Disputes stay out of automatic profiles. Sharing can wait for a separate approver"
  strengths: "A historical correction preserves the answer available before it was made"
  risks: "A later run ID can settle conflicting undated claims without corroboration"
---

## 1. Executive Summary

AgenticOS is a self-hosted agent runtime with a PostgreSQL ledger of claims and a separate store of editable notes. A person can correct a closed interval and recover both answers to the same historical question. For undated claims, a background pass can settle disagreement on the strength of a later run ID.

The distinction matters for an operator explaining a decision. A test records a headcount of 20 for 1 July 2020, corrects it to 22 and keeps a separate observation of 40 for 2026. A query for that day in 2020 returns 22. Adding the knowledge cutoff captured before the correction returns 20. A query in the gap returns nothing (`backend/tests/integration/test_memory_enterprise.py:100-178`).

**Licence.** The project's deployment guide identifies PyMuPDF in the default backend image as the component carrying AGPL-3.0-only terms or a commercial licence. It flags section 13 for modified network deployments. The repository's Apache-2.0 grant and the image inventory describe different sets of code (`LICENSE`, `backend/pyproject.toml:112`, `docs/licenses.md:145-170`).

## 2. Mental Model

A claim answers a question about a subject, optionally attached to an object. A note keeps a body of text under a name. A claim can be disputed. A note can be hidden or edited.

For a named subject, an ordinary agent assertion that conflicts with a person's current claim becomes disputed. If two ordinary agent assertions disagree, both can become disputed. The private overview omits them. An explicit search can show both with a warning (`backend/app/services/memory/_claims.py:311-361`, `:663-673`, `backend/app/agents/capabilities/memory_files/_toolset.py:696-714`).

Correction has greater authority than ordinary assertion. The agent's `correct_memory` stores the new claim with origin `agent` but takes the explicit correction path, which can supersede a person's statement. The distinction between remembering and correcting matters even with identical text (`backend/app/services/memory/_runtime.py:365-441`, `_claims.py:394-412`).

```mermaid
%% caption: correcting a closed interval leaves two answers for the same day, selected by the knowledge cutoff
flowchart TD
    A["Headcount 20<br/>1 July 2020 only"] --> B["Save original interval<br/>and first revision"]
    B --> C["Person corrects that day<br/>to 22"]
    C --> D["Append revision for 20<br/>end equals start"]
    D --> E["Insert 22 with the<br/>original start and end"]
    E --> F{"Query 1 July 2020"}
    F -->|known before edit| G["Read old revision<br/>20"]
    F -->|latest knowledge| H["Read corrected interval<br/>22"]
```

## 3. Architecture

Vstorm’s [memv](../memv/#6-retrieval-mechanics) also tracks when a fact applied and when the system believed it. Its public retrieval API can include expired statements. AgenticOS lets the caller choose a specific past state of knowledge with `known_at`.

The Compose deployment runs migrations, the API, a worker, Redis and PostgreSQL with pgvector. The claim query uses PostgreSQL text predicates and the note query uses full-text search. The vector extension also serves document retrieval, a separate concern (`docker-compose.yml:36-58`, `:145-151`).

The agent binds `memory_files`. Explicit writes call the database service in the tool invocation. Automatic extraction additionally needs an enabled maintenance role with a model profile and a worker. Consolidation runs deterministic Python over changed scopes (`backend/app/services/memory/extraction.py:282-320`, `backend/app/worker/tasks/memory_tasks.py:71-98`).

## 4. Essential Implementation Paths

Paths in this section start at `backend/app/`.

| Operation | Follow the call |
| --- | --- |
| Agent writes a fact | `agents/capabilities/memory_files/_toolset.py` → `services/memory/_runtime.py:113-159` → `_claims.remember` |
| Turn completes | `services/agent_runner.py:9655` → `queue_extraction` → `worker/handlers.py:216` → `services/memory/extraction.py:552-769` |
| Person fixes the past | `api/routes/v1/memory.py:541-545` → `MemoryService.correct_claim` → `_claims.amend_observation` → `repositories/memory_claim.py` |
| Agent searches | `MemoryToolset.recall` → `services/memory/_runtime.py:213-316` → `_claims.recall` → `repositories/memory_claim.py:413-471` |
| Workflow observes a property | `workflows/nodes/memory_observe/_handler.py:29-42` → `services/memory/workflow.py:315` → `services/memory/sources.py` |
| Person erases memory | `api/routes/v1/memory.py:580-586` → `services/memory/facade.py:1558-1617` → `repositories/memory_claim.py:945-1020` |

## 5. Memory Data Model

Each `MemoryClaim` carries an organization, a scope key and an optional agent ID. A personal key with no agent ID represents a profile usable across agents. Adding the agent ID narrows the claim to that relationship. A room uses the room key and agent ID (`backend/app/agents/memory_scope.py:77-125`).

A statement can carry a scalar value, a subject, an object, a typed relation to another object or structured decision details. A replacement links to a predecessor through `supersedes_id`. Copies and consolidated claims name source IDs in `derived_from` (`backend/app/db/models/memory_claim.py:129-235`).

Three kinds of date serve different purposes.

- `effective_from` and `effective_to` delimit the half-open interval in the world.
- `observed_at` starts the first revision. Each subsequent `known_from` dates a saved status and interval end.
- `confirmed_at` records the latest effective time at which a source repeated a value. It protects that observation from late delivery ([section 7](#7-write-mechanics)).

A historical correction shortens the original interval to zero length and writes a new claim covering its former extent. The prior revision preserves the former end. The revision table holds status and end time, so it cannot reconstruct every column of an old row (`backend/app/services/memory/_claims.py:425-471`, `backend/app/db/models/memory_claim.py:380-391`).

## 6. Retrieval Mechanics

**The audience determines which claims can compete.** A room reads its own agent pair. A shared project transcript can read project and organization claims while omitting personal ones. In private, the runtime checks membership and can add group keys. SQL filters by organization, scope and agent together before limiting (`backend/app/agents/memory_scope.py:97-125`, `backend/app/services/memory/_runtime.py:228-257`, `backend/app/repositories/memory_claim.py:451-470`).

**A historical query needs a dated start.** Present recall accepts an open start. The `as_of` predicate requires `effective_from <= as_of`, which excludes a null start. A fact visible today can therefore disappear from a dated query for today. Supplying `known_at` additionally selects the latest revision at or before that cutoff, including its status for ranking. The tool refuses `known_at` on its own (`backend/app/repositories/memory_claim.py:81-92`, `:341-390`, `:443-469`, `backend/app/agents/capabilities/memory_files/_toolset.py:524-536`).

Claim search takes up to 8 distinct terms of at least 3 characters. It counts terms matching the statement, subject or object name by substring. Ties prefer current status, then later observation, then ID. A subject or object filter can carry a search with no usable words. Runtime recall defaults to 8 claims (`backend/app/services/memory/_claims.py:676-708`, `backend/app/repositories/memory_claim.py:427-470`).

With `include_notes`, an undated search without a subject or related-object filter can add up to 4 note names and descriptions. PostgreSQL ranks matches in the name twice as heavily as those in the description or body. The agent calls `read_memory` to see the body (`backend/app/repositories/memory.py:319-364`, `backend/app/services/memory/_runtime.py:162-194`, `backend/app/agents/capabilities/memory_files/_toolset.py:551-567`).

## 7. Write Mechanics

**The write paths demand different evidence.** The agent can call `remember` directly and wait for the database write. The background extractor must supply a quote of at least 4 characters found in a single user utterance. It checks scalar values and ISO dates against that quote. The check establishes that the words occurred. A paraphrase can change their meaning (`backend/app/agents/capabilities/memory_files/_toolset.py:430-465`, `backend/app/services/memory/extraction.py:211-239`).

The runner queues eligible completed turns by run ID. The worker checks membership and erasure again after the model returns, then links a matching message ID and quote when the proof came from a message. The job has a 5-minute timeout and 1 attempt. The caller can finish before the claim exists, and a failed job can leave the conversation without extracted claims (`backend/app/worker/jobs.py:1184-1194`, `backend/app/services/memory/extraction.py:690-774`).

**A repeat can change the outcome without adding a claim.** Suppose a workflow reports A on day 1 and A again on day 10. The second observation advances `confirmed_at` on the same row. If B dated day 5 arrives next, it becomes disputed and A keeps its open end. Without the second timestamp, day 5 would look like the latest observation (`backend/app/services/memory/sources.py:93-124`, `:148-198`, `backend/tests/integration/test_memory_enterprise.py:1140-1179`).

**An unresolved dispute can settle without another write from a person.** Every 15 minutes the worker selects changed scopes. It processes up to 100 subjects per batch and saves a cursor. Candidates exclude object claims, dated intervals, typed values and decision episodes (`backend/app/worker/schedules.py:133`, `backend/app/repositories/memory_claim.py:739-754`, `backend/app/services/memory/_claims.py:743-768`).

For conflicting eligible inferences without a controlling person claim, a strictly later observation can win if it names a run, conversation, observation source or mail event. A run ID alone qualifies. An agent repeating a mistake on another run can therefore settle the dispute without an independent witness (`backend/app/services/memory/_claims.py:721-735`, `:778-805`).

## 8. Agent Integration

The private overview selects up to 40 current claims in effect, considers the first 20 and reserves 100 of 1,800 characters for its heading. It adds a separate note index with a default limit of 12. Both blocks are fenced as data. A room can use tools without having its notes placed in instructions (`backend/app/agents/capabilities/memory_files/_capability.py:122-176`, `_config.py:19-35`, `backend/app/services/memory/_claims.py:49-50`, `:640-673`).

**Review applies to a proposed wider copy.** In an unwaived chat, `share_memory` parks the call before the handler copies a claim to a project or organization. `correct_memory` uses that gate for a wide claim. The approval card resolves the live claim within the run's readable scopes. A person can inspect the statement before it reaches that audience (`backend/app/agents/capabilities/memory_files/__init__.py:79-96`, `_approval.py:39-104`, `backend/app/agents/factory.py:657-658`).

The runner persists the request, and resume refuses pending decisions. `ApprovalService.decide` rejects internal run credentials. Ordinary standing and remembered consent cannot answer this request. A signed-in person with decision permission can select `APPROVE_EVERYTHING` in a non-room web chat if the organization allows waivers. That setting can authorize the copy without individual review (`backend/app/services/agent_runner.py:1740-1813`, `:5572-5593`, `:7125-7127`, `:9275`, `:11344-11350`, `backend/app/services/approvals.py:522-650`).

## 9. Reliability, Safety, and Trust

**Audit and replay serve different purposes.** A correction appends an organization audit entry in the same transaction. The runtime records IDs for the old and new claims, actor, run and agent, leaving the statements out of the audit details. The audit writer links entries and advances a checkpoint. Extraction instead writes the claim and initial revision. Counting correction events cannot measure all claim changes (`backend/app/core/audit.py:218-280`, `backend/app/services/memory/_runtime.py:425-441`, `backend/app/repositories/memory_claim.py:839-887`).

**Erasure follows copies.** Forgetting a person removes personal notes and claims, traverses `derived_from` through successive generations and removes the erased IDs from copies with surviving sources. Independent mail evidence can also preserve an observation. A shared fact can survive one contributor's erasure (`backend/app/services/memory/facade.py:1590-1617`, `backend/app/repositories/memory_claim.py:945-1020`).

A run admitted before erasure may resume with old text. The database stamps the run with a transaction snapshot. Before saving, the runtime checks the erasure audit against that snapshot as well as the start time. This covers a delete that began before the run but committed after its snapshot (`backend/app/db/models/agent_run.py:545-548`, `backend/app/services/memory/_native.py:123-157`, `backend/app/repositories/audit_log.py:250-306`).

**Rejected-value tombstone withheld.** Retraction can restore merged sources while leaving a consolidation key in place. The key hashes scope, agent, subject and source IDs. A different set of source IDs can express the same value without matching that key. The erasure check guards stale runs, and a subsequent run can learn the value again (`backend/app/services/memory/_claims.py:476-495`, `:738-740`, `:806-828`).

The note store keeps up to 50 prior bodies when replacing content. Suppression hides a name from active search, but a write under that name can revive it with fresh content (`backend/app/repositories/memory.py:213-269`, `backend/app/services/memory/_native.py:233-264`).

## 10. Tests, Evals, and Benchmarks

The strongest isolation fixture gives the same word, Friday, to a personal sick-leave claim and a project launch. A shared conversation calls `MemoryToolset.recall`. The test requires the launch and excludes sick leave. Returning an empty string fails (`backend/tests/integration/test_memory_runtime.py:569-598`).

The consolidation test seeds 2 disputed rows directly with distinct run IDs. It checks that the later row wins and the older interval closes. The separate disagreement case writes through `remember` and checks that both claims are disputed. The cases cover successive decisions separately (`backend/tests/integration/test_memory_claims.py:133-146`, `:1130-1171`).

The project's local smoke report describes a queued extraction, repeat delivery and replay after erasure (`evals/memory/LOCAL-SMOKE-2026-11-27.md:8-12`). The controlled LongMemEval harness calls the worker directly with note writes disabled and queries the resulting claims. It omits queue latency and the agent's choice of tools (`evals/memory/maintenance.py:137-150`, `:182-206`, `evals/memory/AGENTICOS-MEM0.md:22-34`).

I found no AgenticOS memory paper in the publication search below. I read the code and committed results. I did not run AgenticOS, its tests or its benchmarks. The integration fixture skips an unreachable database locally and raises in CI (`backend/tests/integration/conftest.py:146-161`).

## 11. For Your Own Build

### Steal

- Test a correction by fixing the event date and moving only the knowledge cutoff. Include a gap between intervals.
- Store the most recent confirmation time even when a repeat would otherwise be a duplicate.
- Check the audience when constructing both the standing prompt and the tool's search scope.

### Avoid

A run ID tells you where to investigate. Require evidence independent of the disputed assertion before letting recency decide a consequential fact.

### Fit

Study this design for a team product that already operates a transactional database and workers and needs to explain past decisions. A single-user notebook would carry the cost of audience resolution, approvals and background maintenance for little benefit.

## 12. Open Questions

- How often does the next consolidation promote a disputed inference that a person later corrects?
- How much does enabling notes and agent-selected tools change the controlled replay's answer quality and latency?

## Appendix: File Index

| Concern | Files under `backend/app/` |
| --- | --- |
| Models and history | `db/models/memory_claim.py`, `db/models/memory.py`, `repositories/memory_claim.py` |
| Writes and search | `services/memory/_claims.py`, `_runtime.py`, `_native.py`, `sources.py`, `repositories/memory.py` |
| Prompt and tools | `agents/memory_scope.py`, `agents/capabilities/memory_files/`, `agents/capabilities/approval/_capability.py` |
| Worker | `worker/tasks/memory_tasks.py`, `worker/jobs.py`, `services/memory/extraction.py` |
| Review and erasure | `services/approvals.py`, `services/memory/facade.py`, `repositories/audit_log.py` |

## Appendix: Recorded Searches

From the repository root at the pinned revision.

```sh
git grep -niIE 'memvee?|predict.calibrate' -- '*.py'
git grep -niIE 'tombstone|rejected.value|rejection.key|suppression.key|consolidation_key|retracted'
git grep -niIE 'arxiv|bibtex|@article|@misc|citation.cff|doi.org|leaderboard' -- 'README*' 'docs/*' 'evals/memory/*'
git grep -nE 'always_requires_approval|always_asks_when|full_chat_consent|key_internal' -- '*.py'
git grep -nE 'record_audit|MemoryClaimRevision|memory_erased_since|memory_snapshot' -- '*.py'
git grep -nE 'effective_from|confirmed_at|known_at|derived_from|consolidation_cursor' -- '*.py'
```

The Python search found no memv integration. The tombstone hits include collection teardown and delivery IDs. The memory model comparison cites external model evaluations. The approval, audit and time searches lead to the producer and consumer paths above.

## History

**2026-12-29** — [`c798ddf042b4e88325716a239f7e8da60c9d780a`](https://github.com/vstorm-co/agenticos/commit/c798ddf042b4e88325716a239f7e8da60c9d780a) — First reading. I screened 3 automatic surfaces, the Claude marketplace and plugin manifests and a Stop hook checking documentation drift. The screen also flagged 7 build-time entries, 5 dependency files in cooldown and 2 manifests with floating ranges. I installed and ran nothing from the checkout. The [review gate](#8-agent-integration) applies to wider publication and the [retraction key](#9-reliability-safety-and-trust) depends on source IDs.
