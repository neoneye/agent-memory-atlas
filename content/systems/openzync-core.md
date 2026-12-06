---
title: "OpenZync Core"
eyebrow: "Facts with a validity window"
description: "A FastAPI memory backend extracting fact triples with validity windows, filtering every fact search at a chosen instant, and refusing retracted triples on re-assertion."
root: ../..
page_kind: system
source_name: "openzync/openzync-core"
source_url: https://github.com/openzync/openzync-core
archive_name: "openzync--openzync-core"
revision: f3c85275c9b9e5b98e3d21ee826737b9d549e955
revision_url: https://github.com/openzync/openzync-core/commit/f3c85275c9b9e5b98e3d21ee826737b9d549e955
analyzed_at: 2026-12-06
licence: "AGPL-3.0-only; the README states that no commercial licence is offered"
size: "90,644 lines of Python outside tests/ and 96,617 in 321 test files; 99 Alembic revisions"
activity: "898 commits on master by two authors and a CI account, 5 June – 6 December 2026; release 1.1.0"
tests: "3,495 test functions: 2,991 unit, 476 integration, 14 eval, 8 security, 5 end-to-end and one at the root; GitHub Actions runs unit and integration on pull requests, and the in-tree GitLab pipeline also runs security; none run for this reading"
capabilities: "tombstone, bitemporal, scope_enforced, audit_log, negative_eval"
capability_evidence:
  tombstone: "the facts service's tombstone scan — the retraction gate consulted on both insert paths | services/facts/persistence.py:53-85, :121-136, :205-220, repositories/fact_repository.py:526-582, services/facts/conflict_matching.py:214-262 | `find_retracted_by_match_keys` fetches the user's and project's rows whose `invalid_at` is set, and `_name_identity_of_fact` buckets them by normalized `(subject, predicate, object)`. Before either insert path writes, `_candidate_conflicts` runs against that bucket — entity ids decide when both sides resolved them, normalized names otherwise — and a match skips the row, logging `fact_invalidation.tombstone_skip` and emitting no event. The scan's docstring draws the boundary: *\"Superseded/expired-only rows (invalid_at NULL) never match — re-assertion after supersession still inserts\"*. The retract route produces the state (routers/facts.py:204-256), and so does the project wipe, which stamps the same column on every fact (repositories/fact_repository.py:949-975) | tests/integration/test_fact_supersession.py:1194 (same triple), :1248 (a case variant whose content differs, so the skip cannot come from the identical-content path); tests/unit/test_fact_invalidation_service.py:1508 (a tombstone wins over a live row), :1551 (the control: neither matches and the insert happens), :1413 and :1444 (batch and repeated re-assertion)"
  bitemporal: "validity time on the fact, held apart from record time and tested on every fact search and listing | models/fact.py:114-122, repositories/fact_repository.py:49-73, repositories/retrieval_repository.py:96-98, repositories/fact_repository.py:1203-1205, services/context_service.py:186-190, :242 | a fact carries `valid_from` and `valid_to` for when it was true and `invalid_at` for a retraction, beside the row's `created_at` and `updated_at`. It is effective at `t` when it is not retracted at `t` and `t` lies in `[valid_from, valid_to)`. `_effective_at_clause` builds that test for four repository methods; both fact search legs, the session listing and the prompt context restate the same three clauses as SQL text. An `as_of` from the context and fact-listing routes reaches the SQL legs and the graph walk. Limits: `valid_from` defaults to insert time, so without an extracted window the two axes coincide; the graph walk closes the window at the upper end with `valid_to >= $as_of` (packages/graph_backend/falkordb.py:1473-1477); and the GiST exclusion constraint forbids overlap only for one triple within one source episode (migrations/versions/0024_add_temporal_exclusion_facts.py:66-80) | tests/integration/test_fact_supersession.py:680-768, tests/integration/test_temporal_conflicts.py:441-498, tests/integration/test_fact_supersession_api.py:225, :333"
  scope_enforced: "a project key on every search leg, a forced per-user row-level security policy, and a membership guard | dependencies/project_auth.py:34, :121, repositories/retrieval_repository.py:54, :95, repositories/fact_repository.py:1201-1202, repositories/episode_repository.py:397-398, services/retrieval/legs.py:96-98, core/rls.py:83-84, :122-187, migrations/versions/0069_drop_org_add_user.py:85-92, :196-262, packages/graph_backend/falkordb.py:272 | `require_project_membership` gates every project-scoped route, admitting active members only. Every SQL search leg filters on `project_id` and the BM25 legs on `user_id` too; each leg runs on its own session bound to the caller by `set_user_context`, and migration 0069 puts a `user_isolation` policy under `FORCE ROW LEVEL SECURITY` on every tenant table, so the vector legs are user-scoped through the policy and the table owner is bound as well. An unbound session reads nothing. The graph leg opens a graph named `openzync_{user_id}_{project_id}`. A superuser or `BYPASSRLS` role passes the policy; the tag-deploy workflow migrates and serves with one URL from a secret (.github/workflows/cd.yml:171, :231-232) | tests/integration/test_rls_tenant_context.py:84 (a NOSUPERUSER NOBYPASSRLS role), :291 (no context reads zero rows), :192-397; tests/security/test_cross_tenant.py:364 (one tenant's project search returns none of another's rows after a positive control; run by .gitlab-ci.yml:159 and by no GitHub Actions job); tests/integration/test_fact_supersession.py:835 (user isolation of the conflict scan)"
  audit_log: "an append-only audit row for every mutating request, written off the request path | middleware/audit.py:194, :301-302, services/worker/tasks/audit_log.py:88, services/audit_log_service.py:40, services/memory/project_wipe.py:146, workers/tasks/merge_duplicate_entities.py:494 | the middleware enqueues a `write_audit_log` job after every request except GET, OPTIONS and the exempt health, metrics and docs paths, carrying the user, the actor and its type, the action, the resource, a redacted details blob and a trace id. The worker inserts into `audit_logs`, and no UPDATE or DELETE on the table exists in the application. The project wipe writes a `memory.wipe` row with its deletion counts and the entity merge one with a before-and-after snapshot. Extraction and LLM invalidation run in the worker and write no audit row. Migration 0069 truncates the table with the rest of the tenant data (migrations/versions/0069_drop_org_add_user.py:148-152) | tests/unit/middleware/test_audit.py:57 (enqueued for a mutating request), :72 (not for GET), :182 (the fields)"
  negative_eval: "a superseded fact given the same embedding as its successor and asserted absent from both fact legs | tests/integration/test_fact_supersession.py:680-768 | the case ingests a claim, supersedes it with new content, writes the identical embedding onto both rows so the superseded one must rank if the filter fails, asserts that the old window closed, then asserts the successor present and the predecessor absent in the vector leg and again in the BM25 leg at a pinned `as_of`, against a real Postgres through testcontainers in the GitHub Actions integration job | tests/security/test_cross_tenant.py:364 (a scope-boundary case with a positive control), tests/integration/test_temporal_conflicts.py:441-498, tests/integration/test_fact_supersession_api.py:333"
stack_storage: "postgres, graph"
stack_retrieval: "vector, lexical, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "Two units. An `episode` is a raw message turn — role, content, metadata, sequence number, embedding, an enrichment status bitmask and a soft-delete flag. A `fact` is what an LLM extracted from it: a subject, predicate and object with types and optional entity ids, a confidence float, the source episode, `valid_from`/`valid_to`/`invalid_at`, a `superseded_by_fact_id` and its own embedding"
  storage: "PostgreSQL with pgvector (768-dimension columns under HNSW cosine indexes), pg_trgm and btree_gist, 99 Alembic revisions; Redis for the ARQ job queues, the ingest claim and the cache; S3-compatible blob storage; a pluggable graph backend defaulting to FalkorDB with one graph per user and project, with SurrealDB beside it"
  retrieval: "Five legs run concurrently, each on its own session bound to the caller — vector over episodes, vector over facts, BM25 over episodes, BM25 over facts, and a breadth-first graph walk — fused by reciprocal rank at k=60 with episodes and facts fused separately and entities bypassing fusion, then an optional cross-encoder rerank. A failed leg degrades the result and is named in it; only all five failing raises. There is no relevance threshold anywhere on the path"
  write: "`POST /v1/projects/{id}/memory` stores the turn inline — archived-project check, idempotency key, an atomic content-hash claim, fail-closed PII redaction, sequence numbers under a session row lock, batch insert, commit — then enqueues the background jobs: one LLM call producing classification, entities, fact triples, structured extractions and contradiction invalidations in a single response, applied in independent savepoints, plus embedding and entity linking. An optional MiniLM gate can skip enrichment for low-signal turns, off by default and fail-open"
  update_delete: "A fact is never edited. Re-asserting the same triple with new content, or an LLM-detected contradiction, closes the predecessor's window with `valid_to = now`; retraction sets `invalid_at`; each is recorded in `fact_invalidation_events` as superseded, llm_invalidated or retracted, and the fourth permitted kind, time_expired, has no writer. The retracted set is consulted before every insert. The project wipe soft-deletes episodes and stamps `invalid_at` on every fact, so each wiped triple becomes a tombstone and the facts stay readable through an earlier `as_of`"
  scoping: "A user and a project column on every record and an active-membership dependency on every project route; every search leg filters on the project, the BM25 legs on the user too, and a forced per-user row-level security policy binds every leg's session, the table owner included; the graph leg opens a per-user-and-project graph. Release 1.1.0 removed organisations"
  integration: "A FastAPI service with twenty-nine router modules, an ARQ worker with sixteen task types on two queues and a cron schedule, a Streamlit chat client, Docker Compose and Helm charts and a Grafana stack. The MCP server, the SDK and the frontend the README advertises are separate repositories"
  background: "Enrichment with contradiction invalidation, embedding of episodes and facts, entity linking, blob text extraction, audit writes, entity merging, community summarisation, observation computation, webhook delivery, user summaries, orphan-blob cleanup, and cron jobs that reconcile stalled enrichment, graph edges and temporal consistency and expire graph edges"
  trust: "A confidence float on a fact, thresholded at 0.3 once at extraction time and offered as a sort key on the fact listings; no status, no state, and no retrieval leg ranks or filters on it"
  strengths: "One effective-at test applied on every fact search and listing, with an as-of instant threaded from the route to the graph walk; a retraction gate keyed on the normalized triple and consulted on both insert paths; forced row-level security tested as a role it binds; a negative test that forces the ranking to fail if the filter does; a cross-tenant search test with a positive control"
  risks: "The project wipe stamps the retraction column on every fact, so wiped facts stay readable through an earlier as_of and every wiped triple is refused if it is said again; the effective-at test is restated at four SQL sites and the graph walk's version closes the window at the upper end; migration 0069 truncates the memory and audit tables of any deployment upgrading through 1.1.0; a superseded triple is inserted again by design; no GitHub Actions job runs the cross-tenant suite; the published LongMemEval figure is a retrieved-context hit rate whose recorded commit graded answers; `episodes.token_count` is returned to clients and written by nothing; the context formatter's community section is always handed an empty list"
---

## 1. Executive Summary

OpenZync Core is the backend of a hosted agent-memory platform: a FastAPI
service over PostgreSQL with pgvector, an ARQ worker, and a pluggable graph
backend that defaults to FalkorDB. One LLM call per turn extracts fact triples
that carry a validity window, every fact search and listing filters on that
window at a chosen instant, and a retracted triple is refused when it is said
again. The weak side is deletion: the project wipe stamps the retraction column
on every fact, so wiped facts stay readable through an earlier `as_of` and every
wiped triple joins the refusal list.

**Licence.** AGPL-3.0-only in `LICENSE` and in `pyproject.toml`. The README
states that no commercial licence is offered and that the AGPL applies equally
to SaaS deployments (`README.md:155`). The `COMMERCIAL-LICENSE.md` that offered
a dual licence was deleted on 19 November 2026 in
[`d51933cd576d533142d992eb881a0f3ad66e919a`](https://github.com/openzync/openzync-core/commit/d51933cd576d533142d992eb881a0f3ad66e919a).

The screen found no auto-run surface, eight build-time execution points (seven
`conftest.py` files and a Makefile), one unpinned surface (`pyproject.toml` with
no lockfile beside it), and `pyproject.toml` inside the seven-day cooldown.
Nothing was installed, built or run, and the read was made from a full clone.

**The memory has two units and the second one is where the design lives.** An
episode is the raw turn. A fact is what one LLM call extracted from it — a
subject, predicate and object, a confidence, and optionally a window saying
when it was true. That call (`workers/tasks/enrich_episode.py:646-664`,
`temperature=0.0`) returns the classification, the entities, the fact triples,
the structured extractions and a list of contradicted facts together. Each
section is applied in its own savepoint, so one bad section does not lose the
others. Facts below a confidence of 0.3 are dropped, as are incomplete triples
and windows born dead with `valid_from >= valid_to`
(`workers/tasks/extract_facts.py:39-117`). An optional in-process classifier can
skip enrichment for low-signal turns; it is off unless a user's configuration
turns it on, and it fails open (`:413-492`).

**Validity time is tested on every fact search and listing.** A fact is
effective at `t` when it is not retracted at `t` and `t` lies inside
`[valid_from, valid_to)`. Both fact search legs apply that test
(`repositories/retrieval_repository.py:96-98`,
`repositories/fact_repository.py:1203-1205`), as do the point-in-time and project
readers, the session listing, the prompt context and the write path's conflict
scan. An `as_of` instant travels from the context and fact-listing routes
through the retriever into the graph backend.

That earns `bitemporal`, with three limits. `valid_from` defaults to insert time, so without an extracted
window the two axes coincide. The test is restated rather than shared:
`_effective_at_clause` (`repositories/fact_repository.py:49-73`) serves four
repository methods, and both search legs and two other readers write the same
three clauses as SQL text. And the graph walk closes the window at the upper
end, `r.valid_to >= $as_of` (`packages/graph_backend/falkordb.py:1473-1477`),
where every SQL site has `valid_to > t`, so an edge whose fact was superseded at
exactly the queried instant is walked while the fact is filtered out.

A GiST exclusion constraint over `tstzrange(valid_from, valid_to)` backs the
application in the database, over a narrower key than its name suggests: the
same triple within one source episode, among rows not retracted
(`migrations/versions/0024_add_temporal_exclusion_facts.py:66-80`). Overlapping
windows for one triple asserted by two episodes are legal.

Four more marks. `scope_enforced` rests on a project key in every SQL search
leg, a per-user row-level security policy forced on the table owner, a
per-user-and-project graph, and a membership guard on every project route.
`audit_log` rests on a middleware that enqueues a durable row for every mutating
request. `negative_eval` rests on a test that gives a superseded fact the *same
embedding* as its successor, so the superseded row must rank if the filter
fails, then asserts it absent from the vector and the BM25 leg
(`tests/integration/test_fact_supersession.py:680-768`). And `tombstone`:
before either insert path writes, `find_retracted_by_match_keys`
(`repositories/fact_repository.py:526-582`) fetches the rows whose `invalid_at`
is set, keyed on the normalized subject, predicate and object, and a match skips
the write (`services/facts/persistence.py:121-136`, `:205-220`).

**A retraction stops its own return and a supersession does not, and the code
draws that line on purpose.** The conflict scan applies the effective-at test
and sees only live rows, so a triple closed by supersession is inserted again.
The docstring of the tombstone scan states the boundary: *"Superseded/expired-only
rows (invalid_at NULL) never match — re-assertion after supersession still
inserts."*

**The project wipe is a retraction of everything.** `DELETE
/v1/projects/{id}/memory` soft-deletes the episodes and stamps `invalid_at` on
every fact in the project (`repositories/fact_repository.py:949-975`), the
column the tombstone gate reads. Every triple the project held becomes a refusal
key: a user who wipes their memory and then says the same thing again has the
turn stored and the fact refused. The stamp is also time-scoped: a fact listing
or context request with an `as_of` before the wipe returns the wiped facts,
because the effective-at test asks whether a fact was retracted *by* `t`. No
test covers either consequence.

**Tenancy is the user.** Release 1.1.0 removed organisations. Migration `0069`
re-keys every tenant table on `user_id`, replaces the organisation policies with
a `user_isolation` policy, and forces row-level security on each table
(`migrations/versions/0069_drop_org_add_user.py:196-262`); `0059` and `0060` had
forced it on the organisation policies first. It does so by truncating
nineteen tables with no backfill, `facts`, `fact_invalidation_events` and
`audit_logs` among them, under a comment that reads *"DEV-ONLY, never prod"*
(`:148-152`), and the tag-deploy workflow runs `alembic upgrade head` on every
deploy (`.github/workflows/cd.yml:231-232`). A deployment upgraded through 1.1.0
starts with no memory and no audit trail.

**The cross-tenant suite runs in one of the two CI pipelines.**
`TestCrossTenantIsolation` holds eight cases, the strongest a search leakage
test with a positive control. The GitLab pipeline in the tree runs
`pytest tests/security/` (`.gitlab-ci.yml:159`); the GitHub Actions workflow
collects `tests/unit/` and `tests/integration/` only. A separate integration
test, which GitHub Actions does run, connects as a role with neither superuser
nor `BYPASSRLS` and asserts the row-level security binding directly.

**The published benchmark measures retrieval, not answers.** The README's
LongMemEval-S table reports 87.1 % overall. The judge that produced it grades
whether the *retrieved context* contains the answer, and credits an abstention
question when the context lacks it (`benchmarks/longmemeval_evaluator.py:59-77`),
so all thirty abstention questions score. That is a recall measure under a model
judge, not the generated-answer accuracy LongMemEval is usually reported in.
Section 10 has the rest.

**Two documented things are not there:** `episodes.token_count` is returned to
every client and written by no code, and the context formatter's community
section is always handed an empty list (`services/retrieval/__init__.py:298`).

## 2. Mental Model

A memory is **a triple with a life**. The turn that produced it is kept, but the
thing retrieval ranks and filters is the extracted fact: subject, predicate,
object, and a window saying when that was so.

A fact stops being true in one of three ways. It can be **superseded**: the same
normalized triple asserted again with different content closes the old window
with `valid_to = now` and names the successor. It can be **contradicted**: the
extraction call lists existing facts the new turn contradicts, and each is
closed the same way whatever its object. Or it can be **retracted**, which
stamps `invalid_at` and is a claim about the record rather than about the world.
All three leave the row and its text in place and append an event with a kind.
Only a retraction blocks the triple from coming back.

Retrieval is a question asked at a moment. The default moment is now, and a
caller can name another; every fact search then asks which facts were effective
then. Nothing is scored on trust — the confidence the extractor assigned drops
the weakest facts at write time, and no retrieval leg consults it.

```mermaid
%% caption: a turn is stored inline and enqueues one LLM call that returns entities, fact triples, structured data and contradicted facts; every fact search applies the same effective-at test at a chosen moment; supersession and contradiction close a window, retraction stamps invalid_at, and the retracted set is checked before every insert, which the project wipe fills with every fact
flowchart TD
    TURN["POST /memory: a turn"]
    INLINE["inline: claim, redact PII,<br/>insert, commit"]
    EP[("episodes")]
    LLM["background: one LLM call<br/>returns entities, triples,<br/>contradicted facts"]
    FILT{"confidence &gt;= 0.3,<br/>window not born dead?"}
    DROP["dropped"]
    TOMB{"triple matches a row<br/>with invalid_at set?"}
    SKIP["skipped, no event"]
    FACT[("facts<br/>valid_from, valid_to,<br/>invalid_at")]
    CLOSE["supersede or contradict:<br/>valid_to = now"]
    RET["retract one fact, or<br/>wipe the project:<br/>stamp invalid_at"]
    Q["read at as_of,<br/>default now"]
    LEGS["five legs at once,<br/>effective-at test,<br/>RLS bound per leg"]
    RRF["fusion, k=60"]

    TURN --> INLINE --> EP --> LLM --> FILT
    FILT -- no --> DROP
    FILT -- yes --> TOMB
    TOMB -- yes --> SKIP
    TOMB -- no --> FACT
    FACT --> CLOSE
    FACT --> RET
    RET -.-> TOMB
    CLOSE ~~~ Q
    Q --> LEGS
    FACT --> LEGS
    LEGS --> RRF
```

## 3. Architecture

A FastAPI monolith in layers: `routers/` (twenty-nine modules) hold the
endpoints, `services/` the business logic, `repositories/` the database access,
`models/` the SQLAlchemy tables, and `core/` the cross-cutting pieces — the
row-level security binding, the LLM client, the enrichment bits and the gate.
`packages/` holds the swappable parts: the graph backends, the reranker, the
community algorithms. The large services are packages of mixins composed into
one class each: `services/retrieval/`, `services/facts/` and
`services/memory/`, with the old module paths kept as re-export shims.
`workers/tasks/` and `services/worker/` are two task trees registered into one
ARQ worker on a high and a low queue.

Sizes: `services` 23,602 lines, `repositories` 9,810, `migrations` 8,953 across
99 revisions, `core` 8,273, `workers` 8,046, `packages` 7,853, `routers` 6,649,
`schemas` 4,564, `middleware` 2,781, `models` 2,175, `dependencies` 1,981,
`domain` 811.

The graph backend isolates tenants physically rather than by predicate: one
graph per user and project, keyed `f"openzync_{user_id}_{project_id}"`
(`packages/graph_backend/falkordb.py:272`). FalkorDB and SurrealDB are the two
backends; the Postgres-native graph backend was removed and its tables dropped
(`migrations/versions/0093_drop_pg_graph_tables.py:33-36`).

### Deployment and ergonomics

- **What has to run:** PostgreSQL with three extensions, Redis, an ARQ worker,
  S3-compatible blob storage, and a model endpoint for enrichment. FalkorDB for
  the graph, or SurrealDB. Compose and Helm charts ship under `infra/`, with a
  Grafana and Prometheus stack.
- **Fully local and offline:** no. The enrichment path needs a model, and
  without it a stored episode never becomes a fact. PII redaction is
  fail-closed: when the user's redaction configuration cannot be fetched, the
  ingest returns 503 and stores nothing
  (`services/memory/pii_redaction.py:26-64`).
- **Hand-repairable:** the store is Postgres with 99 migrations and JSON
  columns; the graph is rebuildable from it.
- **Install:** Compose for development, Helm for a cluster.
  `scripts/init_postgres.sh` creates a migrator role that owns the schema and an
  application role with CRUD grants only (`:137-172`). The tag-deploy workflow
  runs `alembic upgrade head` with the same `OZ_DATABASE_URL` the API reads
  (`.github/workflows/cd.yml:171`, `:231-232`). Forced row-level security binds
  that owner too; a superuser or `BYPASSRLS` role would pass it, and which role
  the secret names is not in the repository.

## 4. Essential Implementation Paths

- **Store a turn.** `services/memory/ingest.py` `IngestMixin.ingest()` runs
  inline and numbered: archived-project check (`:100`), idempotency key
  (`:120`), an atomic content-hash claim through Redis and a unique
  `ingest_dedup` row that is the only dedup gate (`:144`), fail-closed PII
  redaction (`:168`), sequence numbers under a session row lock
  (`services/memory/episode_write.py:17-33`), batch insert, blob upload
  (`:178`), commit (`:201`) and the enrichment, linking and embedding enqueues
  (`services/memory/enqueue_tasks.py:22-24`).
- **Extract.** `workers/tasks/enrich_episode.py` runs one LLM call (`:646-664`)
  returning every section at once and applies each in its own savepoint
  (`:735`, `:781`, `:876`, `:1042`), flipping a bit in an enrichment bitmask
  (`core/enrichment_bits.py`). `workers/tasks/extract_facts.py:39-117` drops
  facts under the 0.3 floor (`:33`), incomplete triples and born-dead windows
  (`:81`), then resolves subject and object against known graph entities
  (`:120-183`).
- **Filter by time.** `repositories/fact_repository.py:49-73` is the predicate
  as a SQLAlchemy expression. Its docstring names the trap it exists for:
  supersession closes a window rather than setting `invalid_at`, *"so filtering
  only on `invalid_at IS NULL` would let superseded facts leak into queries."*
  The same test appears as SQL text in the vector fact leg
  (`repositories/retrieval_repository.py:96-98`), the BM25 fact leg
  (`repositories/fact_repository.py:1203-1205`), the session listing
  (`:1070-1072`) and the prompt context
  (`repositories/prompt_context_repository.py:236-238`).
- **Search.** `services/retrieval/__init__.py:94` `hybrid_search` embeds the
  query once, then runs five legs concurrently through `asyncio.gather`
  (`:224-249`), each on its own session bound to the caller by
  `set_user_context` (`services/retrieval/legs.py:96-98`). A failed leg is
  logged and named in `failed_legs` with `degraded=True`; only when all five
  fail does the search raise (`:260`), and a failed embedding degrades the two
  vector legs (`:181-183`). Fusion is `_rrf_merge`
  (`services/retrieval/fusion.py:158-212`) at `RRF_K = 60`, applied to episodes
  and facts separately while entities bypass it, then an optional cross-encoder.
- **Supersede, contradict or retract.** Supersession closes a window at
  `services/facts/persistence.py:138` and `:223`; the LLM contradiction pass at
  `services/facts/llm_invalidation.py:148`, on unless a user's configuration
  turns it off (`workers/tasks/enrich_episode.py:685-693`). Retraction is
  `POST /facts/{id}/retract` (`routers/facts.py:204-256`), stamping
  `invalid_at` at `services/fact_service.py:355`. All three append to
  `fact_invalidation_events` (`repositories/fact_repository.py:652-694`), whose
  only reader is `get_fact_history` (`:695-782`).
- **Wipe.** `services/memory/project_wipe.py:24-150` checks that the body echoes
  the project id, loads the project under the caller's user scope,
  soft-deletes episodes and facts (`:81-87`), commits, sweeps the project's
  blobs from S3 after the commit, and writes a `memory.wipe` audit row
  (`:146`).
- **Audit.** `middleware/audit.py:301-302` enqueues one job per request that is
  not a GET, an OPTIONS or an exempt path (`:194`);
  `services/worker/tasks/audit_log.py:88` writes the row.
- **Scope.** `dependencies/project_auth.py:34` gates the routes and admits only
  active members (`:121`); `core/rls.py` binds `app.user_id` with
  `set_config(..., true)` and re-applies it after every commit and rollback
  (`:83-84`, `:122-187`); the policies are created in migration `0069`.

## 5. Memory Data Model

An **episode** (`models/episode.py`): id, user, project, session, role,
content, metadata, a 768-dimension embedding, `token_count`, sequence number, an
enrichment status bitmask, a soft-delete flag, and record timestamps.

A **fact** (`models/fact.py:26-156`): id, user, project, content, subject,
predicate, object with their types and optional entity ids, confidence, source
episode, `valid_from`, `valid_to`, `invalid_at` (`:114-122`),
`superseded_by_fact_id` (`:123`), embedding and `embedded_at`.

A **fact invalidation event** (`models/fact_invalidation_event.py`) with a CHECK
restricting its kind to superseded, retracted, llm_invalidated or time_expired
(`0048:126-130`). No code writes `time_expired`.

**Temporal:** two axes, kept apart and both read. `bitemporal` earned.

**Trust:** a confidence float, used once at extraction and offered as a sort key
on the fact listings; no retrieval leg reads it. `trust_state` withheld.

**Scoping:** user and project columns, route guards, per-user-and-project
graphs, and forced row-level security on the user. `scope_enforced` earned.

**Tombstone:** earned — see section 9.

**A column with no writer.** `episodes.token_count` is documented in the model
as the message's approximate token count (`models/episode.py:42`), declared with
a server default of 0 in the migration (`0001:114`), and returned to every API
consumer (`repositories/mappers.py:98`). The insert names nine columns and that
is not one of them (`repositories/episode_repository.py:118-121`); it appears in
the statement only inside the `RETURNING` list (`:125`), read straight back at
`:147`. Every episode reports zero.

## 6. Retrieval Mechanics

Five legs, run concurrently, each on its own database session so the five can
be in flight at once, and each bound to the caller's user before its first
statement. A failing leg degrades the result rather than aborting it, and the
response says which legs failed. Vector legs order by pgvector's raw `<=>`
operator, the form an HNSW index serves, with a module comment saying so
(`repositories/retrieval_repository.py:8-9`, `:58`, `:101`); no query plan was
run for this reading. BM25 legs use `plainto_tsquery` with `ts_rank`; the graph
leg searches matching entities and walks outward under the as-of edge test.

Fusion is reciprocal rank at `k = 60`, and the interesting choice is that
episodes and facts are fused in separate pools while entities skip fusion
entirely — so the raw turn and the extracted claim compete within their own kind
rather than against each other.

**There is no relevance threshold anywhere on the read path.** The only cutoffs
are a result limit, the graph walk's depth and fan-out, and the reranker's top-k
and top-n. The single numeric threshold in the fact pipeline is the 0.3
confidence floor at extraction time. `confidence` is selected into every result
row and is a sort key on the fact listings; no search leg ranks or filters on
it.

**Failure modes.** A stalled enrichment leaves an episode with no facts, which a
cron job reconciles. An embedding that never lands leaves a row invisible to the
vector legs, which require one. A degraded search returns what the surviving
legs found, so a caller that ignores `degraded` cannot tell a quiet memory from
a failed leg. And a fact whose window the extractor did not set is effective
from the moment it was written, which is the right default and erases the
distinction the schema exists to draw.

## 7. Write Mechanics

**The turn is stored before anything is understood.** Persistence, dedup and PII
redaction are inline and synchronous; extraction, embedding and entity linking
are jobs. A model outage costs facts, not turns. A redaction outage costs turns:
content with no known redaction policy is refused with 503 rather than stored.

**One call, four sections, four savepoints.** Classification, entities, facts
and structured extractions come back together and are applied independently, so
a malformed entity list does not cost the facts beside it. The contradiction
list is applied inside the facts savepoint, so a failure rolls back the facts
and the invalidations together. Each success flips a bit in the episode's
enrichment mask, which is what the reconciliation cron reads.

**Correction is a new row.** Nothing edits a fact's text. The deterministic path
supersedes on the same subject, predicate and object with different content
(`services/facts/conflict_matching.py:214-262`). When both the incoming triple
and the stored one carry resolved entity ids, the ids decide; otherwise the
normalized names do. A new object for the same subject and predicate closes the
old fact only if the LLM lists it as contradicted.

**What the write path consults.** The conflict scan applies the effective-at
test and the caller's user and project (`repositories/fact_repository.py:465-524`),
so it sees only live rows. The retracted set is fetched separately
(`services/facts/persistence.py:53-85`) and consulted before either insert path,
so of the closed rows only those with `invalid_at` set speak.

**The wipe writes into that set.** `soft_delete_by_project` stamps `invalid_at`
on every fact in the project not yet retracted
(`repositories/fact_repository.py:949-975`), and `find_retracted_by_match_keys`
selects on `invalid_at IS NOT NULL` (`:578`). So the wipe turns every triple
the project held, superseded ones included, into a tombstone, and writes no
invalidation event for any of them. Nothing purges the soft-deleted rows: the
route's docstring promises a hard purge after a 30-day grace period
(`routers/memory.py:301-302`), and the one purge in the tree is a TODO for user
deletion (`services/user_service.py:480-482`).

### Operational cost

- A write is one transaction plus the enqueues; no model call.
- Enrichment is one LLM call per episode at up to 8,192 output tokens, plus a
  MiniLM inference when the gate is on.
- A search is five concurrent database sessions plus one embedding, and an
  optional cross-encoder pass.

## 8. Agent Integration

The surface is HTTP: twenty-nine router modules covering memory, search,
context, facts, sessions, graph, schemas, webhooks, audit and LLM usage. Context
assembly caches on the user, project, query, as-of instant and sort
(`services/context_service.py:186-190`), then calls hybrid search with that
instant (`:242`).

The README names an MCP server, documented on the project's site. It is not in
this repository: every `mcp` token in the Python is a must-change-password JWT
claim (`services/auth/token.py:190-227`), and the route-usage audit script reads
`openzync-mcp`, `openzync-frontend` and `openzync-python-sdk` as sibling
checkouts (`scripts/audit_route_usage.py:30`). The one interface here is a
Streamlit chat client.

## 9. Reliability, Safety, and Trust

**Bitemporal — awarded.** Validity and record time are separate columns, every
fact search and listing applies the effective-at test, an as-of parameter
reaches the graph backend, and a GiST exclusion constraint forbids overlapping
windows for one triple within one episode. The predicate's docstring explains
why filtering on `invalid_at` alone would be wrong. The explanation lives in one
place and the test in nine: `_effective_at_clause` and its four importers, and
four sites writing it as SQL text. The graph walk writes a fifth version with a
closed upper bound.

**Scope — awarded on the project key and the user policy.** Every SQL search leg
filters on `project_id`, and the two BM25 legs also on `user_id`
(`repositories/fact_repository.py:1201-1202`,
`repositories/episode_repository.py:397-398`). The vector legs carry only the
project key in their SQL; the user key reaches them through the policy, because
each leg's session is bound to the caller before it runs. The policy reads
`app.bypass_rls = 'true' OR user_id = NULLIF(current_setting('app.user_id',
true), '')::uuid` (`migrations/versions/0069_drop_org_add_user.py:85-92`), so a
session with no user bound reads nothing rather than raising, and every table
in the list is forced, so the owner is bound as well. The bypass is set by the
admin, user-management and audit-log routers behind a platform permission and by
the maintenance workers, never on the search path.

**Row-level security is tested against a role it binds.**
`tests/integration/test_rls_tenant_context.py` creates a role with `NOSUPERUSER
NOBYPASSRLS` (`:84`), because the testcontainers role is a superuser and the
policies would be inert. Its cases assert that the user survives a commit and a
rollback, that a session with no context reads zero projects, and that a
binding does not leak through a pooled connection (`:192-397`). It reads the
`projects` table; the search legs themselves are exercised as the superuser,
so what they test there is the SQL filter and the route guard.

**Audit log — awarded.** Every mutating request produces a durable row with
actor, action, resource and trace id, written by a worker so the request does
not pay for it, into a table with no UPDATE or DELETE anywhere in the
application. GET requests are not audited. The wipe and the entity merge write
their own rows (`services/memory/project_wipe.py:146`,
`workers/tasks/merge_duplicate_entities.py:494`). The one statement in the tree
that removes audit rows is migration `0069`'s `TRUNCATE`.

**Negative evaluation — awarded, and the test is better than most here.**
Giving the superseded fact the same embedding as its successor removes the
possibility that the assertion passes because the row ranked badly. It must
rank; the filter is what keeps it out. Both legs are asserted, with the
successor's presence in the same block. The cross-tenant search case adds a
scope-boundary assertion with a positive control first
(`tests/security/test_cross_tenant.py:364`).

**Tombstone — earned, on a gate narrower than the retraction machinery around
it.** A retraction keeps the row, `superseded_by_fact_id` names a successor, and
`fact_invalidation_events` records why each fact died. The consultation is what
earns the mark: `find_retracted_by_match_keys` pulls the user's and project's
rows whose `invalid_at` is set, `_name_identity_of_fact` buckets them on the
normalized `(subject, predicate, object)`, and both insert paths test an
incoming entry against that bucket with the same conflict rule supersession
uses. A match skips the row, logs `fact_invalidation.tombstone_skip` and emits
no event.

Committed cases hold it, and the control is what makes the others mean
something. Re-asserting the same triple is skipped
(`tests/integration/test_fact_supersession.py:1194`). A **case variant** whose
content differs is skipped too, with content chosen so the skip cannot come
from the identical-content path (`:1248`). Mocked unit cases follow: a tombstone
beats a live row (`tests/unit/test_fact_invalidation_service.py:1508`), and
when neither matches the insert happens (`:1551`), the control that stops the
gate passing by refusing everything; batch and repeated re-assertions after a
retraction are skipped (`:1413`, `:1444`). The wipe is a second producer of the
same state, and no test covers what it does to the gate.

**Trust state — withheld.** A confidence float, thresholded once at extraction
and never read by a retrieval leg. There is no status on a fact or an episode;
the constrained status vocabularies in the schema belong to organisation and
project-member lifecycle.

**Human review — withheld.** The only adjudication over memory content is the
retract endpoint, which requires the same `project:write` permission as the
write routes, so the credential that writes can retract. The one interface in
the tree is a chat client; the admin dashboard the README advertises is a
separate repository.

**What is not covered.** No test asserts what the wipe does to the tombstone
gate or to `as_of` reads. The cross-tenant search case runs as the `postgres`
superuser in testcontainers, so it exercises the project filter and the route
guard, not the policy.

## 10. Tests, Evals, and Benchmarks

3,495 test functions: 2,991 unit, 476 integration, 14 in `tests/evals/`, 8 in
`tests/security/`, 5 end-to-end and one at the root. The integration suite runs
against a real Postgres through testcontainers and is the one that carries the
temporal work. GitHub Actions runs unit and integration on pull requests into
`master` (`.github/workflows/ci.yml:143`, `:204`). The GitLab pipeline runs
those and `tests/security/` (`.gitlab-ci.yml:159`); the repository does not show
whether a GitLab instance executes it. The end-to-end tests call the
project-scoped routes and are collected by the Makefile's `pytest tests/`
target (`Makefile:72`) and by no CI job.

`tests/evals/` measures **extraction quality only** — classification, entity
typing and merging, structured extraction and PII detection — against committed
golden files, gated behind a `--run-eval` flag, with no results committed.
Nothing in it measures retrieval.

**The LongMemEval-S result.** `benchmarks/` holds a resumable harness and one
committed run, `benchmarks/results/longmemeval_s_20261010_051940.json`, which
the README's table reproduces (`README.md:31-45`). Recomputed from its 500
per-question rows, the per-category counts match the table: temporal reasoning
133/133, knowledge update 78/78, single-session assistant 56/56, single-session
user 65/70, multi-session 89/133, preference 15/30. Three things about it:

- **It is a retrieval measure.** The judge prompt says *"grade only the
  context, never a model's answer"*
  (`benchmarks/longmemeval_evaluator.py:59-77`): a factual question is correct
  when the retrieved context contains the ground truth, and an abstention
  question when it does not. The thirty abstention questions all score.
- **The recorded commit does not reproduce it.** The file names `9e2fd5e` as
  the commit it ran at. At `9e2fd5e` the evaluator graded a generated answer;
  the context-grading judge was committed in `7f938c8`, at 05:50 UTC on 10
  October, half an hour after the file's own timestamp of 05:19. Of the
  per-question reasonings, 99 name the retrieved context as what they read and
  none names a model answer.
- **The headline and the rows disagree in the third digit.** The rows sum to
  436/500, 0.872; the file's `overall_accuracy` and the README say 0.871.
  `compute_metrics` (`benchmarks/longmemeval_utils.py:301-326`) divides the same
  count by the same total. A README commit of 24 October removed the "(436/500)"
  beside the headline as conflicting with the JSON's rounding.

The coverage `source` in `pyproject.toml` names an `openzync` package that is
not in the tree (`:243`). The CI invocations pass `--cov=` per directory, so the
CI figure is real, and a bare `pytest --cov` measures nothing.

Three fixes in this history say how a defect passed a green suite, and they
share a cause. The wipe test asserted the wipe over httpx's ASGI transport,
while uvicorn rejected the `null` body on the 204 and rolled the wipe back
(`routers/memory.py:309-311`). The mypy step sat after ruff in one job, so a
ruff failure meant it never ran, and the workflow comment recorded 599 type
errors unseen. The Docker images installed an unpinned extra while CI installed
the frozen requirements, so the API crash-looped on a SQLAlchemy release CI had
never run. Each time, what the suite exercised was not what shipped.

## 11. For Your Own Build

### Steal

- **Write the temporal predicate once and import it at every read.** The failure
  this prevents is subtle and common: supersession that closes a window is
  invisible to a filter that checks only a retraction flag. This repository has
  the shared expression and four importers; its other readers restate it, and
  the graph's restatement differs at the boundary, which is the drift a shared
  version exists to stop.
- **Put an exclusion constraint in the database**, and key it as widely as the
  invariant you mean. A GiST constraint over the validity range turns an
  overlapping window into a write error; keyed per episode, it guards only
  within one episode.
- **Thread the as-of parameter all the way down**, including into the graph
  backend. A point-in-time query that is honest in SQL and approximate in the
  graph is worse than not having one.
- **Force row-level security, and test it as a role it binds.** A policy the
  table owner skips is a policy on paper, and a suite run as a superuser cannot
  see the difference.
- **Store the turn before you understand it.** Inline persistence with
  background extraction means a model outage costs facts, not conversations.
- **Apply each section of a multi-part extraction in its own savepoint**, so a
  malformed entity list does not cost the facts that parsed.
- **Give the excluded row the same embedding as the included one in your
  exclusion test.** Otherwise the test passes when ranking happens to bury it,
  and you learn nothing about the filter.

### Avoid

- **One column for "the user rejected this" and "the user deleted everything".**
  A tombstone keyed on the retraction stamp turns a wipe into a list of things
  the system will not learn again, and a time-scoped stamp leaves the wiped
  facts one `as_of` away.
- **A tenancy migration that truncates.** A re-key with no backfill empties the
  memory and the audit trail of any deployment that upgrades through it.
- **Two CI pipelines that disagree about what runs.** The cross-tenant suite is
  collected by one and not the other, and nothing in the test file shows it.
- **Naming a retrieval hit rate after a QA benchmark.** Readers compare it with
  answer accuracy.
- **A test client laxer than the server.** The wipe passed its test and did not
  persist in deployment.
- **Returning a column nothing writes.** Every episode reports a token count of
  zero to every client.

### Fit

Right for a team building a hosted memory where *when was this true* is a real
question and the answer has to survive being asked about the past. The temporal
work is the strongest part and it is done carefully, from the effective-at test
down to the as-of graph walk. Wrong if you need a deletion that removes content,
correction that refuses a superseded value, any notion of a claim's standing
beyond a float, a review surface, or a system that runs without a model.

## 12. Open Questions

- Is the wipe meant to be a retraction? It stamps the column the tombstone gate
  reads and the as-of filter treats as time-scoped, so a wiped project refuses
  its old triples and returns them to an earlier `as_of`.
- Will a *superseded* triple ever be refused on re-assertion? The retracted set
  is consulted and the superseded set is not, which the code states as a choice
  rather than an omission.
- Does the deployed application connect as a superuser? Forced row-level
  security binds the owner and not a superuser, and the tag-deploy workflow
  migrates and serves with one database URL held in a secret.
- What does the LongMemEval run score as generated-answer accuracy? The harness
  at the recorded commit could produce that; the committed result does not.
- Is the confidence float worth keeping? It is computed by the model,
  thresholded once, carried on every row and offered as a sort key, and no
  retrieval leg consults it.

## Appendix: File Index

| Path | What it holds |
| --- | --- |
| `models/fact.py` | The fact table: the triple, `valid_from`/`valid_to`/`invalid_at` (114-122), `superseded_by_fact_id` (123) |
| `models/episode.py` | The turn: content, embedding, enrichment mask, `token_count` (90) |
| `models/fact_invalidation_event.py` | The death record and its constrained kind |
| `repositories/fact_repository.py` | `_effective_at_clause` (49-73), the conflict scan (465-524), the tombstone fetch (526-582), `set_valid_to` (584), `set_invalid_at` (603), the event write (652-694), `get_fact_history` (695-782), the point-in-time reader (818-902), the project wipe (949-975), the session listing (979-1155), the BM25 fact leg (1156-1215) |
| `repositories/retrieval_repository.py` | The vector statements, the HNSW note (8-9) and the fact leg's filter (96-98) |
| `services/facts/` | The tombstone scan (`persistence.py:53-85`) and skips (121-136, 205-220), the conflict rule (`conflict_matching.py:214-262`), LLM invalidations (`llm_invalidation.py:37-226`) |
| `services/retrieval/` | Five concurrent legs (`__init__.py:224-265`), per-leg RLS binding (`legs.py:96-98`), `_rrf_merge` (`fusion.py:158-212`), the community placeholder (`__init__.py:298`) |
| `services/memory/` | Inline ingest (`ingest.py`), PII redaction (`pii_redaction.py`), the wipe (`project_wipe.py:24-150`) |
| `workers/tasks/enrich_episode.py` | The enrichment gate (413-492), the single LLM call (646-664), the invalidation gate (685-693), the savepoint sections (735-1042) |
| `workers/tasks/extract_facts.py` | The 0.3 floor (33), the filters (39-117), entity resolution (120-183) |
| `middleware/audit.py` | The GET and OPTIONS skip (194) and the per-request enqueue (301-302) |
| `core/rls.py`, `dependencies/project_auth.py` | The transaction-local binding and its re-application (83-84, 122-187); the membership guard (34) |
| `migrations/versions/0069_drop_org_add_user.py` | The user re-key, the truncate (148-152) and the forced `user_isolation` policies (196-262) |
| `migrations/versions/0024_add_temporal_exclusion_facts.py` | The GiST exclusion constraint, per source episode (66-80) |
| `packages/graph_backend/falkordb.py` | One graph per user and project (272), the as-of walk (1473-1477) |
| `tests/integration/test_fact_supersession.py` | The negative eval (680-768), user isolation of the conflict scan (835), the tombstone cases (1194, 1248) |
| `tests/integration/test_rls_tenant_context.py` | The non-superuser role (84) and the binding cases (192-397) |
| `tests/security/test_cross_tenant.py` | Eight cross-tenant cases; the search leakage case (364) |
| `benchmarks/` | The LongMemEval harness, the retrieval judge (`longmemeval_evaluator.py:59-77`) and the committed result |
| `.gitlab-ci.yml`, `.github/workflows/ci.yml`, `.github/workflows/cd.yml` | The pipeline that runs `tests/security/` (159), the one that does not, and the deploy migration (231-232) |

**Searches recorded for the negative claims**

```sh
rg -l -i 'tombstone' .                                     # 6 files: the facts service, its repository fetch and two test files
rg -i 'trust_state|verification_status|is_verified|needs_review' .   # none: no status on a memory
rg -n -i "'(pending|candidate|verified|unverified|rejected|approved|disputed)'" --glob '*.py' models migrations   # organisation and project-member lifecycle only
rg -i 'human_review|approve_fact|adjudicate' .             # none
rg -n 'token_count' --glob '*.py' . | rg -v '^\./tests/'   # model, migration, schema, mapper, RETURNING and read-back; no writer
rg -n '_effective_at_clause' --glob '*.py' . | rg -v '^\./tests/'    # one definition, four repository callers
rg -n 'valid_to IS NULL OR' --glob '*.py' . | rg -v '^\./(tests|migrations)/'   # four SQL restatements, two graph queries with >=, one reconcile worker
rg -n 'search_by_vector|search_by_bm25' --glob '*.py' . | rg -v '^\./tests/'   # BM25 pair: the retriever and the prompt renderer; no search_by_vector
rg -n 'soft_delete_by_project' --glob '*.py' . | rg -v '^\./tests/'  # 2 definitions; one caller, the wipe
rg -n 'llm_invalidated|time_expired' --glob '*.py' . | rg -v '^\./(tests|migrations)/'   # llm_invalidated written once; time_expired never
rg -n -i 'purge' --glob '*.py' workers services routers | rg -v -i 'cache|context'   # the wipe route's docstring, a Phase 2 stub in user_service.py, a blob-cache comment; no purge task
rg -n 'tests/security' .github Makefile .gitlab-ci.yml     # .gitlab-ci.yml only
rg -l -i 'mcp' --glob '*.py' .                             # the must-change-password JWT claim, and the route audit script naming openzync-mcp as a sibling checkout
rg -n -i 'FORCE ROW LEVEL SECURITY' --glob '*.py' migrations   # 0059, 0060, 0069, 0071, 0091, 0092
rg -n 'rls_bypass\(|set_bypass_rls\(' --glob '*.py' . | rg -v '^\./(tests|migrations)/'   # admin, users and audit-log routers, invite and user services, maintenance workers; none on the search path
rg -l -i 'wipe' $(rg -l -i 'tombstone|as_of' tests)       # none: no test combines the wipe with the gate or an as_of read
rg -n 'confidence' services/retrieval repositories/retrieval_repository.py packages/reranker | rg -i 'order|where|sort'   # none
rg -n 'log_action\(' --glob '*.py' . | rg -v '^\./tests/'  # the audit worker, the wipe and the entity merge
rg -n -i 'values\(.*content|SET content' --glob '*.py' repositories services workers   # none: no fact text is edited
rg -n 'UPDATE audit_logs|DELETE FROM audit_logs|update\(AuditLog|delete\(AuditLog' --glob '*.py' . | rg -v '^\./tests/'   # none
```

## History

**2026-12-06** — [`f3c85275c9b9e5b98e3d21ee826737b9d549e955`](https://github.com/openzync/openzync-core/commit/f3c85275c9b9e5b98e3d21ee826737b9d549e955) — 250 commits on, 744 files, release 1.1.0. Screened before reading: no auto-run surface, eight build-time execution points, one unpinned surface, `pyproject.toml` inside the cooldown; nothing installed, built or run. No mark moved. Organisations were removed: tenancy is per user under forced row-level security, which binds the table owner and is tested as a non-superuser role, and migration `0069` truncates nineteen tables, memory and audit rows among them ([section 1](#1-executive-summary)). The search legs run concurrently and a failed leg degrades. The commercial dual-licence offer was withdrawn on 19 November. Added: the README's LongMemEval figure is a retrieved-context hit rate, and its recorded commit graded answers ([section 10](#10-tests-evals-and-benchmarks)); the graph walk's as-of test closes the window at the upper end. The HNSW open question is answered in the code.

**2026-09-30** — [`17cea04bdebac1ff7a0c78c2f0b0139bc0bd2d03`](https://github.com/openzync/openzync-core/commit/17cea04bdebac1ff7a0c78c2f0b0139bc0bd2d03) — 57 commits on, 193 files. Screened before reading: no auto-run surface, nine build-time execution points, two unpinned surfaces, `pyproject.toml` and `requirements.txt` inside the cooldown; nothing installed, built or run. No mark moved. Since [`f8c5acd0775301d3b1d2efab344e0eb83f59d47c`](https://github.com/openzync/openzync-core/commit/f8c5acd0775301d3b1d2efab344e0eb83f59d47c) the project wipe persists; it stamps `invalid_at` on every fact, so each wiped triple is a tombstone and stays readable to an earlier `as_of` ([section 7](#7-write-mechanics)). Five published claims overstated the system at the previous pin: the search legs restate the effective-at test rather than import it; no repository search method is on the search path, and the vector pair already took `org_id`; RLS binds only a non-owner role; the GiST constraint is per episode; GET requests are not audited. One understated it: `.gitlab-ci.yml` runs `tests/security/`. Census added.

**2026-09-17** — [`da95554bd9989fdf50858816a0b79bbdd275c816`](https://github.com/openzync/openzync-core/commit/da95554bd9989fdf50858816a0b79bbdd275c816) — re-read 29 commits on, 290 files and +5,226/-1,907. **Marks move from four to five: `tombstone` is earned.** The first finding recorded against this design was that a retracted fact could not stop its own return, and the project closed it. `find_retracted_by_match_keys` fetches rows whose `invalid_at` is set, `_name_identity_of_fact` keys them on the normalized `(subject, predicate, object)`, and both insert paths test an incoming entry against that set before writing — a match skips the row, logs `fact_invalidation.tombstone_skip` and emits no supersession event. It is keyed on the value rather than the row, which is what the mark asks for.

The gate is deliberately narrower than the machinery around it, and the code says so rather than leaving it to be inferred: *"Superseded/expired-only rows (invalid_at NULL) never match — re-assertion after supersession still inserts."* So the risk survives in a sharper form — supersession does not refuse a re-assertion — and section 12's open question is rewritten to ask about that rather than about the dead in general. Four committed cases hold the gate, and the fourth is what makes the others mean something: the same triple skipped, a case variant skipped with the test's own docstring explaining that its content was chosen so the skip cannot come from the identical-content path, a tombstone beating a live row, and — the control — neither matching, insert happens.

The isolation finding is half closed and got stranger. `TestCrossTenantIsolation` carried a class-level `@pytest.mark.skip(reason="Requires real DB + 3 seeded organizations")`; commit `ce40f9f` added the three org fixtures and removed the skip, and the class holds eight cases. `.github/workflows/ci.yml` still invokes only `pytest tests/unit/` and `pytest tests/unit/ tests/integration/`, and no job names `tests/security/` — so the suite is runnable and uncollected, a narrower gap than a skip and a harder one to see, because nothing in the test file shows it.

Eighteen line anchors moved and are corrected against this commit; one was resolved by inferring an offset and then re-checked against the file, which put it two lines from where the inference had it. `dependencies/project_auth.py`, `services/audit_log_service.py`, `models/audit_log.py` and the audit middleware's enqueue at `middleware/audit.py:333-344` are byte-identical or unmoved, so the `audit_log` evidence stands as written. The bitemporal predicate is unchanged and gained a comment separating supersession from retraction. Screened again before reading: no auto-run surface, eight build-time execution surfaces, two unpinned surfaces, one dependency file inside the seven-day cooldown. Nothing was installed and nothing was run.

**2026-09-13** — re-read at the same commit; `cf05de752d903d84c2a56802418bda1e311bb7f2` is still the repository head, so nothing upstream has moved and `analyzed_at` is unchanged. Both of the report's first two findings hold, and **one of them was published wider than the code supports.**

*"The organisation key is missing from the search SQL. All four legs filter on `project_id`"* was wrong. Both BM25 legs take an `org_id` argument and compile `AND organization_id = :org_id` (`repositories/fact_repository.py:1180-1181`, `repositories/episode_repository.py:484-485`); the graph leg selects a per-tenant graph keyed on the organisation; and the conflict scan on the write path filters `Fact.organization_id` at `:569`. The key is absent from exactly two methods — `search_by_vector` in each repository, which take no organisation parameter at all, so a caller could not pass one. The report's own section 12 had this right while section 1 did not, which is the worse direction: a reader meets section 1 first. Section 1, the `scope_enforced` record and the risks line are corrected to the narrower claim.

Two things were added rather than corrected. The row-level security beneath the SQL **fails closed**: the policy reads `current_setting('app.org_id')` without `missing_ok`, so a session where the GUC was never set raises instead of returning rows, and `dependencies/db.py:73-83` writes both settings transaction-locally, so a pooled connection cannot carry one request's organisation into the next. And the skipped suite is the adjacent unasserted case for exactly this gap: `TestCrossTenantIsolation` carries a class-level skip at `tests/security/test_cross_tenant.py:50` and no CI job names that directory, while the conflict scan's organisation isolation *is* covered by a case in `tests/integration/`, which CI does run. The retraction finding is unchanged and its open question stays open.

**2026-09-08** — [`cf05de752d903d84c2a56802418bda1e311bb7f2`](https://github.com/openzync/openzync-core/commit/cf05de752d903d84c2a56802418bda1e311bb7f2) — first reading, at the head of `main`, four days after the last commit. Screened before anything was read: no auto-run surface, seven build-time execution points in `conftest.py` files and a Makefile, two unpinned surfaces, nothing inside the seven-day cooldown; nothing was installed or run, and the read was made from a full clone. Four marks. `bitemporal` rests on one shared predicate rather than on the columns: `_effective_at_clause` is applied by both search legs, the point-in-time reader and the project reader, with a database-level exclusion constraint under it. `scope_enforced` rests on a project key in all four search legs plus row-level security, with the organisation key's absence from that SQL stated in section 9. `audit_log` rests on a per-request enqueue into an append-only table. `negative_eval` rests on a case that gives the superseded row the same embedding as its successor so ranking cannot do the filter's work. `tombstone`, `trust_state` and `human_review` were each examined and withheld, the first with its near-miss in section 9. The reading covers the fact model, the temporal machinery, the ingest and enrichment pipeline, the hybrid retriever and the tenancy layers; the graph backends, the community algorithms, the webhook and blob subsystems and the thirty routers beyond memory, search, facts and audit were treated as context.
