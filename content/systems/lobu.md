---
title: "Lobu"
eyebrow: "Org-wide event log behind a compiled read predicate"
description: "An event-sourced Postgres memory for an organisation's agents, whose every read compiles one scope value into SQL that mirrors the source system's own ACL."
root: ../..
page_kind: system
source_name: "lobu-ai/lobu"
source_url: https://github.com/lobu-ai/lobu
archive_name: "lobu-ai--lobu"
revision: 5fc6e2cd8f833002312579daf747a2b2f6ddc39a
revision_url: https://github.com/lobu-ai/lobu/commit/5fc6e2cd8f833002312579daf747a2b2f6ddc39a
analyzed_at: 2026-12-06
licence: "Apache-2.0 in LICENSE and in the 20 package manifests that name a licence; the web front end at packages/owletto is a private submodule whose terms the tree does not state"
size: "414,618 non-test lines of TypeScript in 2,524 .ts files under packages/, across nineteen workspace packages plus the private packages/owletto submodule; 367 SQL migrations; release 26.0.1"
activity: "5,502 commits on main dated 19 May 2025 to 6 December 2026, 5,205 of them by one author among 45 author entries; a release-please changelog from 2.7.0 (18 March 2026) to 26.0.1 (6 December 2026)"
tests: "1,308 test files under packages/, 1,057 of them in packages/server, counted by file name; CI runs the integration suites in four shards against Postgres 18 with pgvector; none run for this reading"
capabilities: "tombstone, bitemporal, scope_enforced, audit_log, human_review, negative_eval"
capability_evidence:
  tombstone: "governed identity associations on the entity graph | packages/server/src/utils/identity-association.ts:174-201, :395-406, db/migrations/20261007010000_identity_association_guards.sql:36-46 | an agent's or automation's proposal to link two records as one identity is a governed write; a human rejecting the queued `entity_change` run, or withdrawing a live identity edge, leaves a decision that `loadPairDecisions` looks up by the normalised entity pair and the evidence keys that supported it. When an agent or automation proposes the same pair again with unchanged or reduced support, the answer is `suppressed` — *\"Unchanged or reduced support was already rejected or withdrawn\"* — and new support routes to a person rather than applying. The suppression is keyed on the assertion, not on the proposal record, so a fresh proposal walks into it; a guard trigger refuses deletion of a withdrawal record on a live pair. The scope is narrow: it covers identity links between records, keyed on entity ids, and nothing equivalent exists for event text, which is masked by record and can be saved again | packages/server/src/__tests__/integration/entities/identity-association.test.ts:370-386, which rejects an agent's link, asserts the dry-run re-proposal previews `suppressed` and the real one returns `approval_suppressed: true` after an unrelated resync, then gives both records new evidence and asserts the same link is queued for review"
  bitemporal: "the events log, its recall filters and the Automation window | db/migrations/00000000000000_baseline.sql:862-863, packages/core/src/contracts/tools/save-memory.ts:101-106, packages/server/src/tools/save_content.ts:737, packages/server/src/utils/content-search/params.ts:94-95, packages/server/src/utils/content-search/search-path.ts:498-499, packages/server/src/utils/execute-data-sources.ts:74-81, :815-821 | every row carries `occurred_at` — `save_memory`'s documented \"when the event actually happened\", defaulted to now when omitted — beside the insert-stamped `created_at`, and neither is overwritten because `events` is append-only under a DELETE-blocking trigger. `search_memory` and `read_knowledge` bind `since`/`until` to `occurred_at`. An Automation's data window binds the other axis: rows stored in `[windowStart, windowEnd)` on `created_at`, minus any row whose successor was itself stored before `windowEnd`, which is an as-of-record-time read of what the store held. Retirement is a separate appended row whose own `created_at` dates it | packages/server/src/__tests__/integration/events/delete-content-tombstone.test.ts, which asserts the superseding row and the masking of its target"
  scope_enforced: "every content recall seam — search_memory, read_knowledge, get_content, query_sql and the SDK query path | packages/server/src/authz/scope.ts:10-23, :39-54, packages/server/src/authz/connection-visibility.ts:1-8, :65-89, packages/server/src/authz/resource-visibility.ts:1-44, :202-214, :234-249, packages/server/src/authz/acl-state.ts:13-49, packages/server/src/utils/content-search/visibility.ts:129-159, packages/server/src/utils/content-search/search-path.ts:408-413, :505, :511 | one `AuthzScope { organizationId, principal, agentId, personalMemoryPrincipal }` compiles ANDed SQL fragments onto a query that reads `current_event_records`: the tenant, then `compileConnectionFkVisibility` admitting a connection-sourced row only when `vc.visibility = 'org' OR vc.created_by = $principal`, then `compileResourceVisibility`, which requires the principal's `$member` entity to hold a live `member_of` edge to every `$resource` entity the row links — `NOT (linked && ARRAY(resources EXCEPT satisfied))`, so a summary drawn from two repositories is readable only by a member of both — with each edge backed by a `manual` claim or by a connection whose ACL graph is `full` and `fresh` within `ACL_STALE_AFTER_MINUTES`. A stamped row on a stale or ungraphed authority is dropped, and an unstamped row on a graphed connection fails closed. Member SQL runs under a restricted role with row-level security as a second, coarser layer | packages/server/src/__tests__/integration/authz/github-repo-visibility.test.ts:175-181, packages/server/src/__tests__/integration/events/derived-event-envelope.test.ts:412-432"
  audit_log: "tool-invocation audit events in the same append-only log the memories live in | packages/server/src/tools/audit.ts:320-328, :337-356, :370-431, packages/server/src/tools/execute.ts:654-660, :685-691, packages/server/src/tools/constants.ts:15 | `executeToolInSpan` calls `recordToolInvocationAudit` on the success and the throw path of every dispatched tool, appending an `events` row with `semantic_type = 'audit'`, `origin_type = 'tool_invocation'`, a SHA-256 of the arguments, a sanitised preview in which every leaf but a schema-declared literal is replaced by a sentinel, the duration, the outcome, the acting `agent_id` and the turn's run. That covers the memory mutations — `save_memory`, `manage_entity` and the `run_sdk` script that carries `client.knowledge.delete` — for every OAuth or PAT caller, which includes every MCP agent and every managed agent turn. The gap is stated in the code: a generic tool called on a browser session or anonymously returns `null` and writes nothing | packages/server/src/__tests__/integration/mcp/tool-invocation-audit.test.ts:109-129, which asserts the row exists with its hash, that the preview carries the sentinel and not the probe string, and that the MCP session id is recorded"
  human_review: "the entity-mutation gate over the typed entity graph | packages/server/src/authz/entity-mutation-gate.ts:1-38, :243-283, packages/server/src/authz/approval-interceptor.ts:1-19, packages/server/src/utils/entity-field-merge.ts:97-206, packages/server/src/auth/direct-user-context.ts:24-36, packages/server/src/tools/admin/manage_operations/handlers/approvals.ts:964-978, :1327, :1653, :1867, :1958, packages/server/src/tools/admin/entity-field-approval.ts:812-959, packages/server/src/tools/mcp_app.ts:740-762, :938-998 | an agent or automation write to an entity runs `runMutationGate`; the approval interceptor turns a denied or escalated change into a `DeferredMutation` queued post-commit as an approval run. `computeFieldMerge` returns an automation's write to a human-owned field as `blocked`. `requireHumanApprovalContext` admits only `isHumanDecision`: a `userId` with no `agentId`, `clientId`, `mcpSessionId`, acting Automation or token-derived session, and it is the first call in all four approve and reject handlers. An escalated card whose live value drifted is skipped whole. The MCP App path clears the three identity fields only after redeeming a capability that is issued and accepted solely for an authorization-code client whose redirect URIs are all https on a non-loopback host | packages/server/src/__tests__/integration/authz/entity-approval-atomic-apply.test.ts:189-239, :317-364"
  negative_eval: "content recall under the resource gate, and member SQL under row-level security | packages/server/src/__tests__/integration/authz/github-repo-visibility.test.ts:175-181, packages/server/src/__tests__/integration/events/derived-event-envelope.test.ts:412-432, packages/server/src/__tests__/integration/authz/search-memory-visibility.test.ts:374-397, packages/server/src/__tests__/integration/cross-org/query-sql-function-escape.test.ts:76-83 | two events are linked to two repo entities and the ACL graph is built; a collaborator on repo A asserts `ids.has(eventAId)` true and `ids.has(eventBId)` false in the same result. The derived-event case is stronger: the same principal over the same fixture recalls a derived event, the sync is aged 90 minutes, and the next recall must not contain it. `query_sql` under the restricted role must return exactly the home workspace's event and not another workspace's event tagging a home record. Two neighbouring cases — a requester with no `$member` entity, and a dropped ACL state — assert only absence and do not earn the mark on their own. The suite runs under a real Postgres in CI behind a guard that fails the job when zero tests ran | the same files, plus scripts/assert-vitest-report-clean.mjs and .github/workflows/ci.yml:918"
stack_storage: "postgres"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "An immutable `events` row — title, payload text or JSON, `semantic_type`, `occurred_at`, provenance columns for connector, connection, feed, run, client and author, an `entity_ids` array and a `supersedes_event_id` edge — beside a typed entity graph whose rows carry a jsonb body, per-field human-ownership controls, normalised identity claims and governed identity links"
  storage: "One Postgres database with pgvector: `events` append-only under a DELETE-blocking trigger, `event_embeddings` as per-chunk 768-dimension vectors fed by an outbox, a generated `search_tsv` column, and entity, identity, relationship, ACL, run and approval tables, with row-level security on the tables member SQL can read"
  retrieval: "Hybrid on one SQL statement: a text rank bounded to [0,1] — half an escaped substring match, half normalised `ts_rank_cd` — weighted against the best-matching chunk's cosine at a default 0.6 vector weight, with an exact vector scan for small scopes and an ANN index above, over a candidate set an entity filter expands through identity-graph joins; identical content collapsed to its best copy; filters for entity, semantic type, classification, date on `occurred_at`, automation and per-agent scope"
  write: "`save_memory` appends synchronously and returns an id that is lexically searchable at once; an insert trigger enqueues the event in an embedding outbox drained by a one-minute cron and back-to-back batches, reported to the caller as `indexing_status`. Connector ingest supplies its vector inline. No LLM on the hot path, and no inferred mention edges"
  update_delete: "Append-only throughout: a correction is a new row carrying `supersedes_event_id` and inheriting the target's resource requirements, a delete is a `tombstone`-typed empty row doing the same, a unique partial index allows one superseder per target, and `current_event_records` masks every superseded row from all recall. Identity links rejected or withdrawn by a person are remembered by pair and evidence and suppress an agent's re-proposal. Nothing is physically removed except an organisation cascade or a workspace purge"
  scoping: "ANDed SQL predicates compiled from one `AuthzScope` — tenant, private-versus-org connection ownership, and `member_of` membership of every source-system resource a row links, mirrored from GitHub and Slack and failing closed while the ACL sync is stale — plus a per-agent `metadata->>'agent_id'` filter on `search_memory`'s content arm, a per-entity-type read policy pushed into the entity query, and row-level security under a restricted role for member SQL"
  integration: "A remote MCP server with eleven tools over OAuth, three of them app-only and hidden from clients without MCP Apps; a `connect` CLI for Claude Code, Codex, OpenCode, Antigravity and Cursor; a Claude Code and Codex plugin pointing at the hosted server; a capability-scoped TypeScript SDK sandbox behind `query_sdk`/`run_sdk`; REST and OpenAPI; and Lobu's own persistent agents, whose turns run a recall-and-capture plugin and a pre-compaction memory flush"
  background: "Cron jobs on the server: an embedding outbox drained every minute with an outbox reconciler, ACL graph re-sync, classifier reconciliation, approval expiry, feed polling and scheduled automations; a worker drains runs and an embeddings service holds the model"
  trust: "Provenance is thorough — connector, connection, feed, run, OAuth client, author and acting agent on every row, with a server-owned `_lobu_` metadata namespace stripped from caller input — and epistemic status is absent: no memory carries a state that withholds it from being believed, and classifier confidences are returned and never filtered on"
  strengths: "The scope predicate is worked out to an unusual depth: one compiler, composed fragments, a three-state ACL split that fails closed on a stalled sync, all-of membership for derived content, row-level security behind member SQL, and end-to-end tests that pair each exclusion with a positive control in the same result"
  risks: "Correction of an event is masking, not refusal — retired text can be saved again as a new live head, and only identity links remember a rejection; the per-agent fence narrows a Lobu specialist's own recall to what it wrote; and the plugin's auto-capture appends quoted turn excerpts into the shared org store with no extraction; the web front end and approval card bundle ship from a private submodule"
---

## 1. Executive Summary

Lobu is a shared organisational memory for agents, built as an event-sourced Postgres application: connector polls, webhooks, device signals, agent writes and tool invocations all land as immutable rows in one `events` table, get linked to a typed entity graph, and are served back through a remote MCP server that ChatGPT, Claude Code, Codex and Lobu's own persistent agents query. What sets it apart is the read predicate, which mirrors each source system's own access list into SQL and fails closed when that mirror goes stale. What is weak is correction: an event is masked by record, so the same text saved again is a new live head.

**Licence.** The Apache-2.0 grant covers a tree whose web application is a private submodule. `packages/owletto` points at a repository that returns 404 to the public, CI reads it with a deploy key, and the release image builds both the single-page app and the MCP-App bundles from it (`docker/app/Dockerfile:171-172`), under terms the tree does not state. A build without the key gets a stub manifest and empty `dist` directories (`.github/actions/setup-submodule/action.yml:36-56`). The server, the memory and the authorisation code a reader can audit are complete; the screens through which a person reviews and resolves an approval in the shipped product are not.

**The scope predicate is the reason to read this repository.** Every read seam that can surface connector-sourced data compiles its visibility clause in one place, from one value. `AuthzScope` carries the organisation, the principal, the agent and a personal-memory owner (`packages/server/src/authz/scope.ts:10-23`); `compileConnectionFkVisibility` turns it into "org-visible, or this principal's own private connection"; and `compileResourceVisibility` turns it into a `member_of` test that mirrors the *source* system's access control — a GitHub repo's collaborator list, a Slack channel's membership — into SQL on the recall path. The ACL state has three values, and the split is the part to steal: a connection never graphed takes the older per-connection fence, a freshly graphed one requires membership of every linked resource, and one onboarded but not currently enforcing *"fails closed"* (`packages/server/src/authz/acl-state.ts:41-49`).

**Correction is masking on an append-only log.** `client.knowledge.delete` inserts an empty `tombstone`-typed event whose `supersedes_event_id` points at the target; `save_memory` with `supersedes_event_id` does the same with a replacement body. A partial unique index allows one superseder per target, a trigger blocks a top-level `DELETE FROM events`, and the `current_event_records` view that every search branch reads is `WHERE superseded_by IS NULL`. The supersession is keyed on the record, so retired text saved again returns as a live head.

**Human review sits on the entity graph, and it carries the system's one value-level refusal.** An agent's or automation's entity write runs through a pluggable mutation gate whose interceptor defers a denied or escalated change into a durable approval run, and an automation's write to a human-owned field is returned as `blocked`. Approval admits only a signed-in person with no agent, OAuth client, MCP session or Automation behind the call. An identity link — "these two records are the same person" — that a person rejects or withdraws is remembered by the pair and its evidence, and an agent proposing it again is answered `suppressed`. That is the `tombstone` mark, and it covers identity links only.

**Two findings cut against the product story.** For Lobu's own managed agents, `search_memory`'s content arm is fenced to `events.metadata->>'agent_id' = ctx.agentId`, so a specialist recalls only what it wrote, and the organisation's connector history reaches it through entities, its bound channels and explicit `read_knowledge` or `query_sql` calls. And the turn plugin that gives those agents automatic memory captures each exchange as quoted excerpts of up to 800 characters per role under a `semantic_type: 'observation'` row, with no extraction or summarisation — transcript slices accumulating in the store the organisation's decisions live in.

## 2. Mental Model

A memory is an **observation with provenance**, not a fact. The unit is an `events` row: a title and a payload, a `semantic_type` chosen from the organisation's own registry, an `occurred_at` the writer states and a `created_at` the insert stamps, plus columns naming the connector, connection, feed, run, OAuth client, creating user and acting agent that produced it (`db/migrations/00000000000000_baseline.sql:847-887`). The table's comment states the contract: *"Append-only event log — the primary data substrate… Never DELETE; supersede with a tombstone row that points at the original."*

**A row has two states, and neither is about truth.** It is a live head while `superseded_by IS NULL`, and it is masked once something supersedes it. No `candidate`/`verified`/`rejected` column exists in the schema, no confidence threshold sits on the read path, and no row can be held on record while disbelieved. What the system tracks instead is *who said so*, down to a server-owned `_lobu_` metadata namespace stripped from caller input so a member cannot forge an audit discriminator (`packages/server/src/tools/save_content.ts:599-604`).

**Belief is therefore a function of the reader, not of the row.** The same live head is returned to one member and dropped for another, decided per query by predicates compiled from the caller's `AuthzScope`. That is the design's epistemic claim: a shared store where "what is known" is not a property of the store.

**The entity graph is where an observation becomes a maintained value.** Entities carry a jsonb body keyed by their type's schema, a `field_controls` map marking fields a human owns, and identity claims in `entity_identities` that connector events resolve against at read time. It is the only layer with a correction workflow. An automation proposing a change to an owned field is blocked into an approval card, and a human approving, rejecting or letting it expire decides what the entity says. A rejected *field* value is not remembered; a rejected *identity link* is.

```mermaid
%% caption: nothing is edited or deleted — a correction is a new row that stamps the old one superseded and the masking view removes it from every recall arm, while what a caller sees of the live set is decided again on each query by a predicate compiled from one AuthzScope; the only refusal that outlives a re-proposal is on identity links, keyed on the pair, and event text has none
flowchart TD
  I["observation: connector,<br/>webhook, device signal<br/>or an agent's save_memory"] --> A["append to events<br/>occurred_at from writer<br/>created_at = now"]
  A --> H["live head<br/>superseded_by IS NULL"]
  H --> V{"same tenant?"}
  V -->|"no"| D1["dropped"]
  V -->|"yes"| V2{"connection org-visible,<br/>or the principal's own?"}
  V2 -->|"no"| D2["dropped"]
  V2 -->|"yes"| V3{"row links $resource<br/>entities?"}
  V3 -->|"yes"| V4{"member_of every one,<br/>on a fresh enforced<br/>ACL graph?"}
  V4 -->|"no, or sync stale"| D3["dropped"]
  V4 -->|"yes"| R["returned by<br/>search_memory"]
  V3 -->|"no: never-graphed<br/>connection only"| R
  R --> C["correction: superseding<br/>save_memory, or<br/>client.knowledge.delete"]
  C --> T["new row appended;<br/>one superseder<br/>per target"]
  T --> M["masked from every<br/>recall arm by<br/>current_event_records"]
  M --> X["same text saved again<br/>is a new live head:<br/>nothing keyed on it"]
  X ~~~ F{"on the entity graph,<br/>an agent or automation<br/>proposes a change"}
  F -->|"owned field, or<br/>approval policy"| Q["durable approval run,<br/>queued post-commit"]
  Q -->|"signed-in human,<br/>value not drifted"| E["entity updated"]
  Q -->|"field change<br/>rejected"| K["field keeps its value;<br/>proposal not kept<br/>as refused"]
  Q -->|"identity link<br/>rejected"| S["pair and evidence<br/>remembered; agent's<br/>re-proposal suppressed"]
```

## 3. Architecture

**One database, three processes.** Postgres with pgvector holds everything — events, embeddings, the embedding outbox, entities, identities, relationships, ACL state, runs, approvals, OAuth and sessions. The app image (`ghcr.io/lobu-ai/lobu-app`) serves the gateway, the MCP endpoint, REST, the scheduler and the web UI built from the private submodule. A worker image drains runs — automation turns, agent turns, embedding batches. An embeddings service holds `Xenova/bge-base-en-v1.5` at 768 dimensions on the CPU through transformers.js (`packages/server/src/utils/embeddings.ts:17-20`), and its single-threadedness is the constraint the dispatcher is written around: one embedding run at a time across all organisations by default (`packages/server/src/scheduled/trigger-embed-backfill.ts:66-80`).

**The two published deployment paths differ on recall.** The Helm chart deploys app, worker and embeddings service and wires `EMBEDDINGS_SERVICE_URL` into both deployments (`charts/lobu/templates/deployment.yaml:109-116`, `worker-deployment.yaml:101-104`). `docker-compose.example.yml` starts Postgres, the app and a view validator, and sets no embeddings URL. A default compose deployment therefore runs the lexical arm alone. When the URL is set and the service fails, recall logs *"query embedding failed; recall falls back to text-only ranking"*, increments a counter, and reports `coverage.reason: 'query_embedding_unavailable'` to the caller (`packages/server/src/utils/embeddings.ts:356-372`, `packages/server/src/tools/search.ts:305-308`).

**Minimum to boot** is `DATABASE_URL`, a 32-byte `ENCRYPTION_KEY`, a 32-byte `BETTER_AUTH_SECRET` and the externally visible `PUBLIC_GATEWAY_URL`. No model provider key is required at boot. The store is ordinary Postgres and fully inspectable by hand; `query_sql` exposes a member-safe read-only slice of it as a tool.

**Member SQL runs under its own database role.** `query_sql`, `client.query`, metrics, entity segments and Automation sources switch into the `NOLOGIN` role `lobu_member_sql` for their transaction and set the workspace and principal as transaction-local settings (`packages/server/src/utils/bounded-read.ts:73-81`). The migration that introduced it requires `CREATEROLE` or a one-time grant from a database administrator, and says so in its header (`db/migrations/20261113170000_member_sql_rls.sql:29-32`).

**The `packages/owletto` submodule is private.** It holds the web front end and the MCP-App bundles. Nothing under `packages/server` imports it; tests and comments name its paths, and it was left uninitialised here.

## 4. Essential Implementation Paths

- **Write.** `save_memory` → `saveContent` (`packages/server/src/tools/save_content.ts`) validates `semantic_type`, strips reserved `_lobu_` keys (`:599-604`), resolves any `{name}` entity references to exactly one live readable record or returns them as `unlinked` (`packages/server/src/utils/entity-name-references.ts:68-103`), stamps `agent_id` from the bound context last (`:620-629`), validates a `supersedes_event_id` target and copies its resource requirements onto the successor (`:502-548`, `:390-400`), recovers from the concurrent-supersede unique violation (`:754-793`), inserts through `insertEvent`, and returns `indexing_status` (`:866-874`). A per-turn idempotency key replays the first memory when a turn repeats an identical save (`:256`).
- **Delete and correct.** `client.knowledge.delete` (`packages/server/src/sandbox/namespaces/knowledge.ts:79-84`, reachable through the `run_sdk` MCP tool) → `deleteContentImpl` inserts one empty `tombstone` event per target carrying `supersedes_event_id` (`packages/server/src/tools/delete_content.ts:101-120`). Removing a `guidance` row is owner/admin-gated through `assertCanRemoveGuidance`.
- **Append-only enforcement.** `db/migrations/20260610040000_events_append_only_guard.sql` installs a `BEFORE DELETE` trigger that raises unless `pg_trigger_depth() > 1` (an organisation cascade) or the transaction has set `lobu.allow_event_delete`; the one application caller of that setting is the batched workspace purge (`packages/server/src/workspace/purge.ts:164`).
- **Retrieval.** `search_memory` → `searchImpl` → `gatherLocalRecall` fans out events through `fetchContentSnippets`, channel transcripts, source-feed coverage, source entity types and a pending-embedding count (`packages/server/src/tools/search.ts:2072-2148`). `searchContentBySingleQuery` builds the one SQL statement.
- **Scope compilation.** `buildConnectionVisibilityClause` (`packages/server/src/utils/content-search/visibility.ts:129-159`) composes `compileConnectionFkVisibility` and `compileResourceVisibility`, binding their parameters in order so every caller's `$N` indexing survives. It is spliced into the search path (`search-path.ts:408-413`, `:511`), the list path, `get_content` and `buildScopedQuery`.
- **Masking.** Every candidate and result branch reads `current_event_records`, last redefined as `… FROM public.events e WHERE e.superseded_by IS NULL` with `security_invoker = true` (`db/migrations/20261115120002_drop_events_linked_org_ids.sql:68-109`).
- **Approval.** `runMutationGate` (`packages/server/src/authz/entity-mutation-gate.ts:243-283`) is called from `manage_entity` create and delete, `entity-management.updateEntity`, automation keyed-entity promotion, and the identity link and unlink gates (`packages/server/src/utils/identity-association.ts:269`, `:391`). A `defer` decision returns a `DeferredMutation` whose `queue()` closure runs strictly post-commit.
- **Resolution.** `manage_operations` `approve`/`reject` → `requireHumanApprovalContext` (`packages/server/src/tools/admin/manage_operations/handlers/approvals.ts:964-978`), first in `handleApprove` (`:1327`), `handleReject` (`:1653`) and both batch handlers (`:1867`, `:1958`), → `applyEntityFieldChangeProposal` (`packages/server/src/tools/admin/entity-field-approval.ts:812-959`). The MCP App path reaches the same handler through `resolve_approval` after redeeming a host-bound capability (`packages/server/src/tools/mcp_app.ts:938-998`).
- **Audit.** `executeTool` (`packages/server/src/tools/execute.ts:415`) wraps every dispatch and calls `recordToolInvocationAudit` on the success and the exception path (`:654-660`, `:685-691`).
- **Background.** `packages/server/src/scheduled/jobs.ts` registers cron jobs against durable rows; the embedding dispatcher is at `:273-282`.
- **Agent turn.** `runAgentTurn` builds the turn memory hooks when the turn declares memory (`packages/connector-worker/src/agent-turn/guest-entry.ts:395-416`), which drive `@lobu/plugin-memory`'s `beforeAgentStart` recall and `agentEnd` capture through the `PluginHost`.

## 5. Memory Data Model

| Table | Holds |
| --- | --- |
| `events` | `id` (bigserial), `organization_id`, `entity_ids` bigint[], `origin_id`, `title`, `payload_type`, `payload_text`, `payload_data`, `attachments`, `metadata`, `score`, `author_name`, `source_url`, `occurred_at`, `created_at`, `origin_type`, `connector_key`, `connection_id`, `feed_key`, `feed_id`, `run_id`, `semantic_type`, `client_id`, `created_by`, the `interaction_*` approval columns, `supersedes_event_id`, a stored `content_length`, and a generated `search_tsv` weighting title `A` and body `B` |
| `event_embeddings` | `(event_id, embedding_model, chunk_index)` → a 768-dimension `vector`, so one event carries N chunk vectors |
| `event_embedding_outbox` | one row per event awaiting a vector, with `attempts` and `next_attempt_at`; enqueued by an insert trigger and dequeued when the event is superseded |
| `entities` | `organization_id`, `entity_type_id`, `slug`, `name`, jsonb `metadata` keyed by the type's schema, `field_controls`, `content`, a 768-dimension `embedding`, a generated `content_tsv`, `parent_id`, `deleted_at` |
| `entity_identities` | normalised identifier claims — `namespace`, `identifier`, `scope_key`, `source_connector`, `deleted_at` — under a live-unique partial index |
| `entity_relationships` | typed edges with `confidence`, `source`, a `_lobu_claims` ownership map in metadata and `deleted_at`; `purpose = 'authorization'` types are writable only by the ACL syncs, and `purpose = 'identity'` edges carry their decision record and are guarded against deletion while the pair is live |
| `authz_source_acl_state` | per-connection `acl_support`, `freshness_state` in `fresh`/`stale`/`unknown`/`failed`, `last_synced_at` — the triple the read gates consult |
| `write_approval_policies` + `write_policy_action_effects` | scope and principal headers with `(action, effect)` children, `effect` in `auto`/`approval`/`deny`/`disabled`, plus audience, condition, hook and scope-key columns |
| `runs` | the durable approval and execution record — `approval_status`, `action_input` (the frozen proposal, and for identity links the remembered pair support), `action_output`, `parent_run_id` |
| `turn_write_receipts` | a claimed-or-done receipt per agent-turn write whose own storage has no idempotency key, pruned after use |
| `agents` | a persistent specialist's `soul_md`, `user_md`, `identity_md`, starters and egress config |

**Scoping is layered and the layers are different kinds of object.** `organization_id` is a column on essentially every table and a predicate on essentially every query. Connection visibility is a row property (`visibility` plus `created_by`) resolved as a subquery. Resource membership is a *graph* property, joined through `entity_relationships` at read time. Per-agent memory is `events.metadata->>'agent_id'`, a jsonb key with a partial index and extended statistics on the expression (`db/migrations/20261120020000_events_live_org_agent_idx.sql`, `20261120050000_events_agent_id_expr_stats.sql`). Per-agent instructions are text columns on the `agents` row — the one place the boundary is physical rather than predicated.

**Two timelines, both populated, both queried.** `occurred_at` is the writer's statement of when the thing happened and `created_at` is the insert stamp; neither is ever overwritten, because the row is never updated. Recall binds `occurred_at`. An Automation's data window binds `created_at` — *"the arrival axis, never `occurred_at`"* — and drops any row whose successor was stored before the window closed, so a run sees what the store held at its window's end (`packages/server/src/utils/execute-data-sources.ts:74-81`, `:815-821`). The change feed in `get_content` reads the same axis (`packages/server/src/tools/get_content/changes.ts:120-140`). What is missing is a general as-of parameter on `search_memory`.

## 6. Retrieval Mechanics

**One statement, two arms, weighted linearly.** With a query embedding, `combined_score = text_rank * (1 - w) + COALESCE(best_sim, 0) * w`, with `w` defaulting to 0.6 and clamped to `[0,1]` (`packages/server/src/utils/content-search/search-path.ts:611`, `:622-628`). `text_rank` is bounded to `[0,1]`: half an escaped substring match, half `ts_rank_cd` under normalisation 32, *"so repeated terms cannot overwhelm cosine similarity"* (`:583-591`); the substring half is disabled for queries over 200 characters. `best_sim` is the maximum cosine over the event's chunk vectors for the configured model, and a row with no comparable chunk scores zero on that arm rather than falling back to an unweighted text score (`:551-569`). Candidates come from an exact vector scan when the scope holds at most 4,096 events, an ivfflat ANN branch above that, a GIN-served `@@` branch and a trigram substring branch (`:86`, `:701-718`).

**Ties and duplicates are handled deliberately.** `(f.id % 997) ASC` spreads near-ties before `COALESCE(occurred_at, created_at) DESC`, and the comment names near-duplicate conversation sessions as the case an occurrence-time fallback collapses onto the newest cluster (`:599-605`). Recall passes `collapse_identical_content`, which keeps the best-scoring copy of identical title and text (`:832-858`). Snippets are a query-centred `ts_headline` passage. The `min_similarity` knob defaults to 0.3 (`:349-352`), and its history is written at the seam: it was hardcoded to 0.4 there, so *"sweeping 0 → 1.0 never changed the result set"*; the seam passes `undefined` so the one clamped copy applies (`packages/server/src/tools/search.ts:1506-1513`).

**The transcript arm is much cruder than the events arm.** `fetchConversationSnippets` drops a stopword list and terms of two characters or fewer, keeps at most eight terms, and ANDs an `ILIKE '%term%'` per term over `channel_messages`, ordered by `occurred_at DESC` — no FTS index, no vector, no ranking (`packages/server/src/tools/search.ts:1650-1724`). It runs only for an agent caller, over the channels that agent is bound to; an ungraphed connection's channels are readable only by their recorded owner, and stale ones fail closed (`:1643-1644`).

**Entity-type read policy is a predicate in the entity query.** `entityReadPolicySql` is pushed into the entity search's `WHERE` before the limit (`packages/server/src/authz/entity-read-policy.ts:24-35`, `packages/server/src/tools/search.ts:2883`), and `filterEntitiesByReadPolicy` remains as a presentation guard that also honours per-record denials (`:2346-2358`). The events content arm carries no read-policy predicate.

**Failure modes.** The entity-scoped and query-scoped arms are conjunctive, so `{ entity_id, query }` never returns transcripts. A floor of 0.3 on `bge-base` over-recalls on short queries. And the per-agent content fence is silent in both directions: a Lobu specialist searching its own memory gets nothing from the organisation's connector stream (`search.ts:2460`, `search-path.ts:505`), while a human's PAT search over the same workspace returns the agent's rows plus everything else.

## 7. Write Mechanics

**Writes are synchronous, cheap and non-extractive.** `save_memory` validates, resolves any named entity references, inserts and returns; no model runs on the path. Linking is caller-asserted: an `entity_ids` entry given as `{name}` links only when exactly one live, readable, non-system record has that name, case-insensitively, at most twenty names per call, and anything ambiguous comes back as `unlinked` (`packages/server/src/utils/entity-name-references.ts:68-103`). Nothing infers relationships from saved text; the commit that removed the fuzzy linker on 12 November 2026 calls it *"fuzzy substring linking writing durable graph edges nobody asserted"*. Connector ingest uses declarative `attributions` rules that normalise identifiers, look them up in `entity_identities` and create on miss when `autoCreate` is set.

**Lexical retrievability is immediate; semantic retrievability waits for the outbox.** `search_tsv` is a generated column, so a saved memory matches the text arm on the next query. An `AFTER INSERT OR UPDATE OF superseded_by` trigger enqueues a non-empty event in `event_embedding_outbox` and removes a superseded one (`db/migrations/20261203175000_event_embedding_outbox.sql`).

The dispatcher ticks every minute by default, clamped to `[1, 60]`, queues the next batch as soon as one finishes, and serves organisations least-recently-first with exponential backoff (`packages/server/src/scheduled/trigger-embed-backfill.ts:41-56`, `:66-80`). A reconciler pages through 5,000 rows at a time to catch anything the trigger missed. The two incidents that set the bounds stay in the comments: a discovery scan that *"hit 14.5s and took prod down"* on 22 June 2026, and *"embed_backfill 0-completed for hours"* on 24 June 2026 (`:61-62`, `:71-72`). On an idle instance the lag to vector-searchable is about one tick; under backlog it is unbounded above, because the queue is serial at one embeddings service.

**Update is append; there is no in-place edit of a memory.** The only mutation `insertEvent` performs on an existing row is a volatile-state patch of `score` and a narrow metadata set for a connector re-sync. A superseding event inherits its predecessor's connector and feed lineage and its resource requirements, so a correction cannot widen who may read it (`packages/server/src/utils/insert-event.ts:584`, `:652-681`).

**Deduplication is by key at write time and by content at read time.** `idempotency_key` returns the original event, connector re-ingest dedupes on `origin_id`, and a turn that repeats an identical save replays the first. A model that saves the same fact in two turns, or in different words, writes twice; recall collapses exact duplicates and nothing collapses paraphrases.

**Malicious input is filtered in one place, and it is the right place.** `guidance` is the only content injected into an agent's system prompt, and `loadOrgGuidanceBlock` requires `connection_id IS NULL AND connector_key IS NULL` — both, because a webhook writes `connector_key='webhook:<id>'` with a null `connection_id` and its `semantic_type` is caller-configurable, so either check alone would let a webhook token holder write into every agent's prompt (`packages/server/src/utils/org-guidance.ts:110-124`). Authorship and removal are both owner/admin-gated.

### Operational cost

The agent blocks on one insert and a bounded name lookup. Org guidance is capped at 3,000 characters with a deterministic truncation marker and ordered by `id ASC` with no timestamps or counts, so it stays inside the cached system-prompt prefix (`packages/server/src/utils/org-guidance.ts:25-28`, `:88-93`). The per-turn recall block is the opposite: `@lobu/plugin-memory` prepends up to six content snippets and three entities as a `<lobu-memory>` block in front of the user message on every turn (`packages/plugin-memory/src/index.ts:204-233`), which changes the prefix each turn. No background pass re-reads or rewrites the whole store; the corpus-scale job is the embedding outbox, and it is bounded per batch.

## 8. Agent Integration

**Eleven tools on the MCP surface**, of which the memory hot path is `search_memory` and `save_memory`, with `search_sdk`, `query_sdk` and `query_sql` for reads, `run_sdk` for writes through a capability-scoped TypeScript sandbox, and `open_view` (`packages/server/src/tools/registry.ts:411-503`). The other four are MCP-App tools, three of them `visibility: ['app']` and hidden from clients that do not support MCP Apps (`:532-590`, `packages/server/src/mcp-handler.ts:480-484`). `read_knowledge` and `delete_knowledge` are reached as `client.knowledge.read` and `client.knowledge.delete` inside a script. The registry comment explains why `save_memory` alone among the data tools mounts a card: *"its single durable write is itself the final result a person inspects"* (`registry.ts:400-403`).

**The agent is expected to save and search explicitly.** The workspace instruction block says *"You have persistent memory. Use it proactively — don't wait to be asked"* and lists the organisation's entity and relationship types (`packages/server/src/utils/workspace-instructions.ts:216`). A direct MCP client receives capability documentation only; tenant-authored guidance is restricted to managed-agent prompts so that it cannot *"steer an unrelated host"* (`:221-223`).

**Lobu's own agents get automatic memory, and it is thin.** `beforeAgentStart` calls `search_memory` with the prompt, cut at 2,000 characters on a word boundary, adds the last exchange to the query when the prompt is a short follow-up that points back, and prepends the result. `agentEnd` fires a `save_memory` whose body is a header — *"Conversation excerpts, not a full transcript"* — then `User (verbatim excerpt)` and `Assistant (generated response, not user assertions)`, each JSON-quoted to 800 characters with a head-and-tail truncation marker, as `semantic_type: 'observation'` with run and message ids in `payload_data` (`packages/plugin-memory/src/index.ts:234-277`). The labelling is careful: the store records which half a person said. The save is started and not awaited, and the promise is retained so `settle()` can await it at teardown (`:166-187`). The connector-worker's memory module header describes a 2,000-character capture bound, which the plugin does not apply (`packages/connector-worker/src/agent-turn/memory.ts:10`).

**Compaction is handled well.** `resolveMemoryFlushConfig` is on by default with a 4,000-token soft threshold below the compaction point, a system prompt of *"Session nearing compaction. Store durable memories now."* and an instruction to reply `NO_REPLY` if there is nothing to store (`packages/core/src/memory-flush.ts:13-20`). `memoryFlushDue` counts `compaction` entries on the branch against a `lobu.memory_flush_state` entry, so exactly one flush fires per compaction cycle (`:89-108`); its caller is the turn loop (`packages/connector-worker/src/agent-turn/guest-entry.ts:747`).

**Adapting this to another agent is the easy direction.** The memory surface is a remote MCP server behind OAuth; `lobu connect` writes client config for Claude Code, Codex, OpenCode, Antigravity and Cursor and prints manual steps for ChatGPT and Claude Desktop (`packages/cli/src/commands/connect/agent-detect.ts:47-97`), and `claude-plugin/` packages the hosted server as a Claude Code and Codex plugin. Adapting *away* is the hard direction: the tools assume Lobu's entity types, semantic-type registry and SDK.

## 9. Reliability, Safety, and Trust

**Provenance is the system's strength and its substitute for epistemic state.** Every row names its connector, connection, feed, run, OAuth client, creating user and acting agent, the `_lobu_` namespace is server-owned, and the audit event carries a SHA-256 of the arguments and a preview in which every leaf but a schema-declared literal is replaced by a sentinel (`packages/server/src/tools/audit.ts:337-356`). None of it expresses uncertainty: no field on a memory says "recorded, not believed". `event_classifications.confidences` are projected into results and filtered nowhere; `entity_relationships.confidence` is filtered only by a caller-supplied threshold on relationship listing (`packages/server/src/utils/relationship-reads.ts:275`). `trust_state` is withheld on that.

**The nearest thing to a trust state is about permissions, not truth.** `authz_source_acl_state.freshness_state` is a four-valued discrete state read on the retrieval path, and it withholds rows. What it withholds them from is *visibility*: it answers "is our copy of GitHub's access list current enough to rely on", which cannot turn out to be false about the memory. It is credited on the scope side.

**The resource gate is all-of, and it covers what the server itself wrote.** The predicate admits a row only when the caller is `member_of` every `$resource` entity the row links, compiled as `NOT (linked && ARRAY(resources EXCEPT satisfied))` (`packages/server/src/authz/resource-visibility.ts:242-244`). The header states the consequence: *"A derived summary of two repos is readable only by a member of both — membership in one is not enough"* (`:23-25`). That is the right shape for a memory that is a derivation, since an any-of gate hands a whole summary to someone entitled to half its inputs.

`EXCEPT` is chosen because *"a NULL never subtracts a resource"*, where `NOT IN` would read a NULL as a grant (`:226-228`). The gate is connection-independent, so a server-authored summary carrying resource stamps and a `NULL` connection is gated exactly as a synced GitHub row is. A retired resource remains a requirement and cannot satisfy one, *"so retirement never publishes their content"* (`:20-21`).

**The fail-closed edges are explicit.** An unattributed row on a graphed connection takes no legacy path — *"a missing stamp is not proof of workspace visibility"* — and on a never-graphed chat connection the legacy arm also requires the principal to own the connection (`:10-15`, `:202-214`). The one arm that ignores freshness is the approval card: an interaction event is readable by any organisation member in every graph state, because hiding an approval when an ACL sync has stalled wedges the operation it gates. Connector sync never writes `interaction_type`, so no synced content can ride that exemption.

**Row-level security is a second layer for member SQL, and it is coarser than the first.** The migration's reason is precise: scope CTEs are inlined, so *"an error raised by that row's value answers a yes/no question about it"*, whereas *"Row-level security quals are security barriers"* applied before any non-leakproof caller predicate (`db/migrations/20261113170000_member_sql_rls.sql:4-10`). The events policy binds the workspace and live, visible connections and carries no resource or ACL-freshness term (`db/migrations/20261114120000_events_owner_only_visibility.sql:17-23`), so it backs the application predicate rather than replacing it. Recall — `search_memory`, `read_knowledge`, `get_content` — runs as the owning role, which bypasses row-level security, and relies on the compiled predicate alone.

**The scope story's limits.** The mark covers the read path. Embedding keys are scoped by model, not by tenant, which is correct here because the vectors live in tenant-predicated tables. Deletion is masking, so no scoped-copy question arises — and neither does erasure: an organisation cascade or a workspace purge are the only paths that physically remove an event.

**Prompt injection is fenced off the system prompt and open on the recall path.** The `guidance` fence is careful and correct. But `save_memory` accepts arbitrary text from any write-scoped caller, `search_memory` returns it, and the plugin prepends it to the next turn's prompt inside a `<lobu-memory>` block. A memory written by one agent is an instruction candidate for the next.

**The human-only approval invariant holds on every path, and on one of them it rests on the host.** `requireHumanApprovalContext` admits only `isHumanDecision`: a `userId` with no agent, OAuth client, MCP session, acting Automation or token-derived session behind it (`packages/server/src/auth/direct-user-context.ts:24-36`). The MCP App resolver reaches the same handler by clearing the three identity fields after redeeming a capability (`packages/server/src/tools/mcp_app.ts:979-985`).

That capability is issued in the card's result `_meta` and accepted only for an authorization-code client whose redirect URIs are all https on a non-loopback host — on the stated reasoning that such a client's *"bearer never reaches the model or a local program"* (`:740-762`, `packages/server/src/tools/mcp-app-capability.ts:64-76`). Until 17 November 2026 any connected client received it, and the upstream fix states the consequence: a client could *"read the in-card approval capability from get_approval, and call resolve_approval with it in the next call, which approves as a human"* (commit `a7328e54f`). On a hosted web client the invariant holds as long as that host keeps result `_meta` and app-only tools away from its model.

**A released hold is not a review.** A run held by a "Check" guardrail is released by the requesting agent itself through `confirm`, with a statement, turning `check` into `auto`; the migration says *"No human ever sees it"*, and if the policy has moved to requiring approval the run is withdrawn instead (`packages/server/src/tools/admin/manage_operations/handlers/confirm.ts:158-195`). It never resolves a `pending` approval, and the `human_review` mark does not rest on it.

**Concurrency is handled where it was hit.** A unique partial index guarantees one superseder per target, and the loser of a race gets a clean error or, for an identical replay, the first result. Embedding writers take `FOR NO KEY UPDATE` on the event before touching `event_embeddings`, with the lock order documented as events → event_embeddings everywhere. Approval application shares the terminal transaction, with committed tests for the rollback of each shape. Identity links serialise competing joins across concurrent requests.

**One refusal outlives a re-proposal, and it is on identity links.** When a person rejects a queued identity link or withdraws a live one, the decision is kept with the normalised pair and the evidence that supported it, and `loadPairDecisions` reads it back on the next proposal (`packages/server/src/utils/identity-association.ts:174-201`). An agent or automation proposing the same pair without new evidence gets `suppressed`; with new evidence the proposal goes to a person, who may reconsider (`:395-406`). A guard trigger refuses deletion of a withdrawal record while both records exist (`db/migrations/20261007010000_identity_association_guards.sql:36-46`).

The rubric asks for a record keyed on the rejected value so later extraction cannot re-assert it: here the value is the assertion "A is B", the key is that pair, and a fresh proposal record walks into the suppression rather than past it. `tombstone` is credited on that and on nothing else. The key uses entity ids, so deleting and recreating a record escapes it.

**Withheld marks, and why.** `trust_state` — no discrete epistemic status exists on a memory, and the search for the usual vocabulary across `packages/server/src` and `db/migrations` returns nothing. For events, `tombstone` would need the same refusal on text, and the supersession record is keyed on `supersedes_event_id`, a record id; re-saving retired text produces a new live head. The near-miss on fields is `entities.field_controls`: once a human owns a field, an automation's write to it is blocked and re-surfaces as a card, a durable refusal keyed on the *field*, so the same rejected value can be proposed again indefinitely and only its silent application is prevented.

## 10. Tests, Evals, and Benchmarks

**The suite is large and the CI gate is well defended.** 1,308 test files under `packages/`, 1,057 of them in `packages/server`. Integration tests run against Postgres 18 with pgvector in a service container, in four shards, with `pool: "forks"` and one worker (`.github/workflows/ci.yml:735-748`). The gate that matters is `scripts/assert-vitest-report-clean.mjs`, wired at `ci.yml:918`: Vitest's exit code is not trusted, the JSON report is parsed, and the run fails unless it reports zero failed tests and suites and *"zero tests ran — refusing to treat that as green"* is not the case. Its docstring names the incident behind it, a run that went green while printing "Test Files 5 failed" because an exit hook registered by an imported dependency overwrote the exit code.

**The visibility tests that carry the marks pair each exclusion with a control in the same result.** `github-repo-visibility.test.ts` seeds two events on two repo entities, builds the access graph, and asserts a collaborator on repo A sees A and not B in one recall (`:175-181`); it also re-runs through the production `syncGithubConnectionAcl`. `derived-event-envelope.test.ts` recalls a derived event for its owner, ages the sync 90 minutes, and asserts the same principal over the same fixture no longer recalls it (`:412-432`).

`search-memory-visibility.test.ts` holds five caller shapes over one connection fixture with `toContain` beside `not.toContain`, content recall cases with in-result controls (`:374-397`), and an exact `content_count` comparison. `query-sql-function-escape.test.ts` asserts that member SQL returns exactly the home workspace's event, that every relation the restricted role can read carries a restrictive policy, and that a function-based side channel returns the same empty result on hit and miss (`:76-133`). Two cases beside them — a requester with no `$member` entity, and a dropped ACL state — assert only absence.

**Approval behaviour is tested at the transaction boundary.** `entity-approval-atomic-apply.test.ts` asserts that a card with one stale escalated field commits none of the rest (`:189-239`), that a `$name` rollback takes the metadata half with it, and — as an explicitly labelled `CONTROL` — that a hold card with no escalation applies its live fields (`:317-364`). Refusal of a non-human approver is asserted for an exchanged PAT and a missing `userId` (`operations-approval-batch-scope.test.ts:465-496`), and the MCP-App capability is refused once a client is no longer hosted (`mcp-app-resources.test.ts:1306`).

**Ranking has regression tests and no relevance eval.** `search-ranking-scale.test.ts` asserts text-only results stay ranked when no query embedding is available and that an entity's semantic match outranks repeated keywords; `search-memory-recall-dedupe.test.ts` covers the identical-content collapse. `scripts/bench-vector-recall.sql` measures ANN recall@k against an exact sort, which is index fidelity rather than relevance, and `docs/design/search-workspace-bounded.md` records recall@30 tables for that comparison. A case-insensitive search of the tree for `locomo|longmemeval|hotpotqa|msc benchmark|memgpt|mem0` matches one file, `search-path.ts`, in the tiebreaker comment. The 0.6 vector weight and the 0.3 floor are set by no committed relevance measurement.

**No paper.** A case-insensitive search of the tree for `arxiv`, `bibtex`, `@inproceedings` and `@article` returns nothing, and there is no `CITATION.cff`.

**What I would want before trusting this.** A relevance regression on the hybrid weights, since two constants decide every recall. A value-keyed refusal for event text with a test that retired text, re-saved, is distinguishable from a fresh memory. And an assertion that an agent-bound `search_memory` returns connector-sourced events, or a test pinning that it does not as intended behaviour.

## 11. For Your Own Build

### Steal

- **Compile the scope predicate in one function and call it from every read seam.** `connection-visibility.ts` is the whole connection rule, and its header lists the seams it serves; they differ only in parameter-index bookkeeping, which the composing helper absorbs.
- **Split ACL enforcement three ways, not two.** Never-graphed, enforced, and onboarded-but-not-enforcing must be separate states, because `NOT IN (enforced)` silently makes the stale case permissive. Write the stale case as failing closed and say so in the type's comment.
- **Require membership of every input for derived content.** An all-of gate over the resources a summary was drawn from is the only shape that does not leak the half a reader is not entitled to, and `EXCEPT` rather than `NOT IN` keeps a NULL from reading as a grant.
- **Put row-level security behind any SQL surface you expose to members.** Inlined scope CTEs let a caller's predicate run on another tenant's row first; a restrictive policy on a dedicated role is applied before it.
- **Remember a rejected identity link by the pair and its evidence.** A merge proposal a person refused should come back suppressed until the evidence changes, and should go to a person when it does.
- **Gate CI on the test report, not the exit code.** A few dozen lines that parse the JSON and refuse a run with zero tests catch a dependency's exit hook turning a red run green.
- **Fire one memory flush per compaction cycle**, keyed on a marker that counts compactions.
- **Make an approval card refuse a stale value.** Carry the snapshot the proposal was built on and skip the card when the live value has drifted.

### Avoid

- **Don't let "append-only" stand in for "correctable".** Masking the old row answers "stop showing me this" and not "this value is wrong"; without a record keyed on the value, the next writer re-asserts it.
- **Don't capture turn excerpts into a shared store unsummarised.** Labelled and bounded excerpts are better than raw pairs, and they make the organisation's decisions compete for rank with slices of chat, growing with conversation rather than with knowledge.
- **Don't issue a "human approved" capability to a surface a model can read.** The approval invariant here depended for two months on a capability any connected client received; tie it to a client whose bearer cannot reach the model.
- **Don't ship a documented threshold the callee overrides.** A hardcoded floor at the seam made a published `min_similarity` knob inert across its range, caught and fixed here with the reasoning left in the file.

### Fit

This is a company system, not a library, and it costs what a company system costs: Postgres with pgvector and a role that needs `CREATEROLE` or an administrator, a worker, an embeddings service, OAuth, and a Helm chart that means it. The design's centre of gravity is *permission*, not *recall* — the deepest thinking in the tree is about who may see a row, and the retrieval side is a competent hybrid with two unmeasured constants. That is the right trade for many agents and many people over one organisation's connected systems, where a leak is unrecoverable and a mediocre ranking is an inconvenience.

Take it if five agents and forty people need the same context under different permissions. Walk away if the problem is one person's memory on a laptop, or if you need a retrieval engine, or if you need to audit or modify the web UI your reviewers will use — that part is not in the tree. The authz directory transfers on its own: the predicate compiler and the three-state ACL split fit a system a hundredth of this size.

## 12. Open Questions

- **What is the write-to-vector-searchable lag on a populated multi-tenant instance?** One serial dispatcher in front of one embeddings service bounds nothing under backlog; measuring it needs a running deployment.
- **Is the per-agent content fence intended to exclude connector events from a specialist's recall?** The comment at the write path reads as deliberate, the product description promises shared history to every agent, and no committed test pins either reading.
- **How often is an approval card resolved rather than expired?** `expire-pending-approvals` is a scheduled job; whether people or the timeout drain the queue is a question about a deployment.
- **Does a hosted MCP client keep result `_meta` and app-only tools away from its model?** The human-only invariant on the MCP App path rests on it, and it is a property of ChatGPT's or Claude's host, not of this tree.
- **What licence governs `packages/owletto`?** The release image ships it and the tree does not say.

## Appendix: File Index

**Storage and schema**
- `db/migrations/00000000000000_baseline.sql` — `events` (`:847-887`) and its table comment, `entities`, `entity_identities`, `entity_relationships`, `event_embeddings`, `agents`, `idx_events_superseded_by` (`:3996`)
- `db/migrations/20260610040000_events_append_only_guard.sql` — the DELETE-blocking trigger
- `db/migrations/20261115120002_drop_events_linked_org_ids.sql:68-109` — the masking view as last defined
- `db/migrations/20261113170000_member_sql_rls.sql`, `20261114120000_events_owner_only_visibility.sql` — row-level security for member SQL
- `db/migrations/20261203175000_event_embedding_outbox.sql` — the embedding outbox and its trigger
- `db/migrations/20261007010000_identity_association_guards.sql` — identity-edge guards, including the withdrawal-record delete refusal
- `db/migrations/20261120020000_events_live_org_agent_idx.sql`, `20261120050000_events_agent_id_expr_stats.sql` — the per-agent fence's index and statistics
- `db/migrations/20260628000000_authz_source_acl_state.sql` — ACL enforcement state
- `db/migrations/20260623050000_drop_entity_field_projection.sql` — a projection removed for having no reader

**Write path**
- `packages/core/src/contracts/tools/save-memory.ts`
- `packages/server/src/tools/save_content.ts`
- `packages/server/src/utils/insert-event.ts`
- `packages/server/src/utils/entity-name-references.ts`
- `packages/server/src/tools/delete_content.ts`
- `packages/server/src/utils/entity-field-merge.ts`
- `packages/server/src/utils/entity-management.ts`
- `packages/server/src/utils/identity-association.ts`
- `packages/server/src/workspace/purge.ts`

**Retrieval path**
- `packages/server/src/tools/search.ts`
- `packages/server/src/utils/content-search/search-path.ts`
- `packages/server/src/utils/content-search/list-path.ts`
- `packages/server/src/utils/content-search/params.ts`
- `packages/server/src/utils/content-search/fts.ts`
- `packages/server/src/utils/embeddings.ts`
- `packages/server/src/utils/execute-data-sources.ts`
- `packages/server/src/tools/get_content/handler.ts`
- `packages/server/src/tools/get_content/changes.ts`
- `packages/server/src/utils/bounded-read.ts`

**Scope and authorization**
- `packages/server/src/authz/scope.ts`
- `packages/server/src/authz/connection-visibility.ts`
- `packages/server/src/authz/resource-visibility.ts`
- `packages/server/src/authz/acl-state.ts`
- `packages/server/src/authz/entity-read-policy.ts`
- `packages/server/src/authz/entity-mutation-gate.ts`
- `packages/server/src/authz/approval-interceptor.ts`
- `packages/server/src/auth/direct-user-context.ts`
- `packages/server/src/utils/content-search/visibility.ts`

**Context assembly**
- `packages/server/src/utils/org-guidance.ts`
- `packages/server/src/utils/workspace-instructions.ts`
- `packages/plugin-memory/src/index.ts`
- `packages/connector-worker/src/agent-turn/memory.ts`
- `packages/connector-worker/src/agent-turn/guest-entry.ts`
- `packages/core/src/memory-flush.ts`

**Background workers**
- `packages/server/src/scheduled/jobs.ts`
- `packages/server/src/scheduled/trigger-embed-backfill.ts`
- `packages/server/src/scheduled/reconcile-embedding-outbox.ts`
- `packages/server/src/scheduled/expire-pending-approvals.ts`
- `packages/server/src/authz/github-acl-sync.ts`
- `packages/server/src/authz/slack-acl-sync.ts`

**MCP, API and SDK**
- `packages/server/src/tools/registry.ts`
- `packages/server/src/mcp-handler.ts`
- `packages/server/src/tools/execute.ts`
- `packages/server/src/tools/audit.ts`
- `packages/server/src/tools/mcp_app.ts`
- `packages/server/src/tools/mcp-app-capability.ts`
- `packages/server/src/tools/admin/manage_operations/handlers/approvals.ts`
- `packages/server/src/tools/admin/manage_operations/handlers/confirm.ts`
- `packages/server/src/tools/admin/entity-field-approval.ts`
- `packages/server/src/sandbox/namespaces/knowledge.ts`
- `packages/cli/src/commands/connect/agent-detect.ts`
- `claude-plugin/.mcp.json`
- `docker/app/Dockerfile`, `.github/actions/setup-submodule/action.yml` — the private submodule in the build

**Tests and evals**
- `packages/server/src/__tests__/integration/authz/github-repo-visibility.test.ts`
- `packages/server/src/__tests__/integration/authz/search-memory-visibility.test.ts`
- `packages/server/src/__tests__/integration/authz/slack-channel-visibility.test.ts`
- `packages/server/src/__tests__/integration/events/derived-event-envelope.test.ts`
- `packages/server/src/__tests__/integration/cross-org/query-sql-function-escape.test.ts`
- `packages/server/src/__tests__/integration/entities/identity-association.test.ts`
- `packages/server/src/__tests__/integration/authz/entity-approval-atomic-apply.test.ts`
- `packages/server/src/__tests__/integration/mcp/tool-invocation-audit.test.ts`
- `packages/server/src/__tests__/integration/events/delete-content-tombstone.test.ts`
- `packages/server/src/__tests__/integration/tools/search-ranking-scale.test.ts`
- `scripts/assert-vitest-report-clean.mjs`
- `.github/workflows/ci.yml`

**Recorded searches** (run at the tree root of an uninitialised-submodule checkout at the pin; each grounds an absence claim above)

```sh
git grep -l -i -E "locomo|longmemeval|hotpotqa|msc benchmark|memgpt|mem0"          # 1 file, a comment in search-path.ts
git grep -n -i -E "arxiv|CITATION\.cff|@inproceedings|@article"                    # no matches
ls CITATION*                                                                       # no such file
git grep -n -i -E "'(candidate|verified|unverified|disputed|refuted)'" \
  -- 'packages/server/src/*.ts' db/migrations                                     # no matches; '(fresh|stale)' returns 16
git grep -n -E "confidence" -- packages/server/src/utils/content-search \
  packages/server/src/tools/search.ts                                             # projected only, never in a WHERE
git grep -n -E "min_confidence" -- packages/server/src                             # declared in content-query-filters.ts, read nowhere
git grep -n -E "superseded_by IS NOT NULL" -- packages/server/src/tools/save_content.ts \
  packages/server/src/utils/insert-event.ts                                       # no matches: nothing on the save path consults a retired row
git grep -n -E "autoLinkEvent|auto-linker" -- packages                            # no matches; 12 at the previous pin
git grep -n -E "'mentions'" -- packages/server/src ':!**/__tests__/**'             # no matches: nothing writes inferred mention edges
git grep -n -E "lobu_member_sql|member_sql_org" -- 'packages/*.ts' ':!**/__tests__/**'  # bounded-read.ts only
git grep -n -E "fence:" -- packages/server/src/utils/content-search \
  packages/server/src/tools/search.ts packages/server/src/tools/get_content      # no matches: recall runs outside the restricted role
git grep -n -E "EMBEDDINGS_SERVICE_URL" -- docker-compose.example.yml             # no matches
git grep -n -E "events_block_direct_delete" -- db/migrations                      # 3 hits, all in the guard migration
git grep -n -E "from ['\"]@lobu/owletto" -- '*.ts' '*.tsx'                        # no matches: nothing imports the private submodule
```

## History

**2026-12-06** — re-pinned to [`5fc6e2cd8f833002312579daf747a2b2f6ddc39a`](https://github.com/lobu-ai/lobu/commit/5fc6e2cd8f833002312579daf747a2b2f6ddc39a), 1,564 commits on. `tombstone` is awarded for identity links only ([section 9](#9-reliability-safety-and-trust)); the other five marks hold with new anchors. Two published claims were wrong at the previous pin. `human_review` was credited while any connected MCP client could read the approval card's capability and resolve its own queued write as a human, a path upstream closed on 2026-11-17 in `a7328e54f`; the mark was over-credited at that pin. And "no read path binds `created_at`" was false, because Automation windows read on record time. A quote in section 1 existed at neither pin, and the MCP surface was eleven tools, not fourteen. Licence paragraph written. Screened first; nothing was installed, built or run, and the private submodule was left uninitialised.

**2026-09-19** — re-pinned to [`462df8b7843f71fad0789b637e02d74370afaffb`](https://github.com/lobu-ai/lobu/commit/462df8b7843f71fad0789b637e02d74370afaffb), 12 commits on across 133 files, of which two touch `authz` and neither is a file any mark rests on. All five marks stand with their anchors re-verified. `human_review`'s producer test was re-read rather than carried: `requireHumanApprovalContext` is still at `approvals.ts:940`, still refuses a context carrying `agentId`, `clientId` or `mcpSessionId`, still requires a `userId`, and is still the first thing all four of the approve and reject handlers call (`:1455`, `:1811`, `:2022`, `:2113`). In a sweep that has withdrawn this mark from two dozen reports for an approve verb sitting on the producer's own surface, this is the shape that forecloses it by refusing the caller rather than by hiding the verb. Screened again first; nothing was installed and no suite was run.

**2026-09-16** — [`54e49072e4b2937f2ca0a6599269bdd3b959e7f9`](https://github.com/lobu-ai/lobu/commit/54e49072e4b2937f2ca0a6599269bdd3b959e7f9) — re-read after 102 commits. Twelve of the seventeen anchored files were byte-identical at both commits and needed no re-reading — the baseline schema, the `save_memory` contract, the write path, the search parameters, the scope compiler, the connection-visibility compiler, the visibility assembly, the tool dispatcher and its constants, the mutation gate, the approval interceptor and the field-merge rule. The five that moved were re-read in full. All five marks hold, and the resource gate is materially stronger; that change is written up in section 9. Three corrections follow from it. The `compileResourceVisibility` evidence described an any-of membership test, which is now an all-of one, and described the gate as covering connector-sourced events, which it no longer is. And the `negative_eval` record cited the wrong positive control: the no-graph case it named as proving the predicate does not hide everything now asserts the opposite — stamped content fails closed without a fresh authority — so the control is the `toBe(true)` sitting beside the `toBe(false)` in the enforced case, which is the stronger form anyway because both run on the same result. Line anchors in sections 6 and 9 moved with their files. Re-screened at this commit: five auto-run surfaces, two build-time execution paths, 34 floating versions, twelve manifests inside the cooldown. Nothing was installed, built or run, and the `packages/owletto` submodule was again left uninitialised.

**2026-09-12** — [`d3131ab5095e317f4222788273e39d761ae0474d`](https://github.com/lobu-ai/lobu/commit/d3131ab5095e317f4222788273e39d761ae0474d) — first reading, at a commit dated 12 September 2026. Screened before reading: five auto-run surfaces (`.claude/settings.json` PreToolUse hooks, three `.claude/hooks/*.sh` scripts, `.claude-plugin/marketplace.json`, `server.json`, `.gitmodules`), 34 dependency manifests inside the seven-day cooldown, 34 unpinned manifest surfaces, two build-time execution hooks, and two agent-directed files (`AGENTS.md`, `CLAUDE.md`) read as data. Every auto-run surface was read: all three hooks are project-local guards — one blocks edits under `dist/`, one rewrites npm invocations to bun, and one refuses a truncated `pg_indexes`/`pg_constraint`/`pg_policies` query whose conclusion would be an absence, with the false-positive incident that motivated it written into the file. None reaches the network or reads outside the repository. The tree was read, never built, nothing was installed and nothing was run; the `packages/owletto` submodule was left uninitialised. Licence is Apache-2.0 per `LICENSE`.
