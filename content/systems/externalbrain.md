---
title: "External Brain"
eyebrow: "A self-hosted MCP server and webapp that turns coding-agent sessions into typed rules shared across tools, projects and an organisation"
description: "A self-hosted MCP server and webapp that extracts typed coding rules from agent sessions into Postgres and pgvector, shared across tools, projects and organisation members."
root: ../..
page_kind: system
source_name: "bejranonda/ExternalBrain"
source_url: https://github.com/bejranonda/ExternalBrain
archive_name: "bejranonda--ExternalBrain"
revision: d03e538854c733d71aba5fa5fcdef6715c68690b
revision_url: https://github.com/bejranonda/ExternalBrain/commit/d03e538854c733d71aba5fa5fcdef6715c68690b
analyzed_at: 2026-12-14
licence: "MIT in LICENSE (copyright 2026 bejranonda and External Brain contributors); no rider. .github/SECURITY.md asks for private disclosure through GitHub advisories"
size: "About 55,000 lines of TypeScript outside tests: the MCP server 3,357, the core package 11,498 (kea.ts 984, kra.ts 451, scope-filter.ts 502, autoskill.ts 926), the worker 1,267 and the Next.js webapp 39,457; a 702-line Prisma schema and 22 migrations"
activity: "379 commits from 2 June to 8 December 2026, nearly all by Werapol Bejranonda under three author names; latest tag v2.25.2 on 1 December 2026; the author's hosted trial closed on 14 December 2026 and the repository stays open for self-hosting"
tests: "110 Vitest files with about 1,130 cases and 37 Playwright specs; the database-backed suites skip without PostgreSQL, and CI runs them against a pgvector service with REQUIRE_TEST_DB=1 so a skip fails"
capabilities: "scope_enforced, human_review, negative_eval"
capability_evidence:
  scope_enforced: "Knowledge semantic retrieval behind brain_start_session, brain_retrieve_knowledge and brain_ask_oracle | packages/core/src/kra.ts:142-236, packages/core/src/oracle.ts:119-185, packages/core/src/scope-filter.ts:229-241, :418-502, apps/mcp-server/src/auth.ts:23-59, apps/mcp-server/src/org-scope.ts:33-62 | buildOwnerGate emits \"ownerUserId\" = $2, bound to the user the Bearer token hashes to, and ANDs it in front of buildRawProjectFilterV2, whose project, deletedAt and visibility arms follow; the only widening is visibility = 'org' rows in projects of an org whose membership getAccessibleProjectIds re-reads server-side. Limits: the project is chosen by the caller among the user's projects for an unscoped token; the webapp listing uses buildKnowledgeWhereV2, whose project arm admits a teammate's project-visibility row that MCP retrieval refuses; find_skill and the Skill resources filter on owner only | apps/mcp-server/src/__tests__/cross-user-isolation.test.ts:283-311, :357-384, packages/core/src/__tests__/owner-gate.test.ts"
  human_review: "autoskill proposals | packages/core/src/autoskill.ts:65-131, :617-661, apps/web/app/api/autoskill/proposals/[id]/route.ts:11-96, apps/web/lib/brain/auth.ts:50-58, apps/mcp-server/src/tools/index.ts:24-41 | the worker writes AutoskillProposal rows at the schema default pending from the session's logged events; applyProposal has one caller, a webapp route that resolves the user from a NextAuth session, and the MCP server registers no proposal verb while its Bearer tokens authenticate no webapp route. Limits: the agent's own brain_teach_knowledge and KEA extraction write knowledge with no queue; a browser toggle stored in localStorage applies every high-tier proposal when the page loads; the dev auth shim resolves any request to the first user where an operator enables it | none"
  negative_eval: "project-scope boundary on MCP session search, the style tool and action items | apps/mcp-server/src/__tests__/cross-user-isolation.test.ts:283-311, :357-384, packages/core/src/__tests__/action-items.test.ts:135-157 | the same user's session in another project is found by an unscoped search and must not appear for a token bound to a different project; a reflex returned to the unrestricted token must not appear for a token bound to another project; another project's action item and a rule row must not appear in a project's task listing. None of these runs kra.retrieve, whose owner gate is pinned by SQL-string assertions only | apps/mcp-server/src/__tests__/cross-user-isolation.test.ts"
stack_storage: "postgres"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A Knowledge row: a typed rule (reflex, recipe, heuristic, principle, anti_principle, action_item) with trigger text, rule text, rationale, an optional rejected alternative, tags, confidence, outcome counters and a decay score. Beside it: sessions with their events, Skill markdown bundles, a user's peer card and autoskill proposals"
  storage: "PostgreSQL with pgvector through Prisma: Knowledge and Skill with a 1536-dimension embedding column, Session and SessionEvent, SessionKnowledgeApplication, AutoskillProposal, AuditLog, organisations, projects and hashed MCP tokens; pg-boss queues in the same database"
  retrieval: "pgvector top 50 under an owner gate, a project and visibility filter, deletedAt and decayScore above 0.3, re-ranked by 0.7 similarity plus success, recency, context fit and confidence, capped at three per type and at a 0.45 floor; Postgres full-text over session prompts and events; an Oracle that answers from 12 rules and 10 sessions with citations"
  write: "brain_teach_knowledge writes a rule at confidence 1.0 synchronously; brain_report_session_outcome stores up to five learnings and enqueues KEA, which extracts up to three findings per session in the worker, and autoskill, which writes proposals; a daily cross-session KEA pass; webapp create, edit, fork and promote"
  update_delete: "Soft delete through deletedAt: the webapp, brain_retire_knowledge with an audit snapshot, supersession by a new decision, and the nightly duplicate merge; decay lowers decayScore daily; an admin reset and project deletion hard-delete; nothing stops KEA re-extracting a retired rule"
  scoping: "Owner user from the token on every read; project from the token, a membership-checked id or a name; visibility private, project or org, with org rows crossing users only inside orgs whose membership is re-read; per-token capability allow-list"
  integration: "An MCP server over stdio or Streamable HTTP with 14 tools and four resources, Bearer tokens hashed at rest and HTTP sessions bound to their token; install snippets for Claude Code, Cursor, Windsurf, Copilot, Antigravity and Gemini CLI; a REST API and a Next.js webapp"
  background: "pg-boss worker: KEA per closed session, autoskill per closed session, nightly decay, duplicate merge, weekly obsolescence and health snapshots, daily cross-session KEA, embedding backfill every ten minutes"
  trust: "No epistemic state: confidence and decayScore are floats, a decay below 0.3 drops a row from injection but not from the Oracle, and a low-effectiveness flag is a tag nothing reads; user-taught rules start at 1.0; autoskill proposals wait for a person in the webapp"
  strengths: "One owner gate in front of every semantic read with org widening derived from membership the server re-reads; project resolution shared by three tools; retire that soft-deletes, snapshots the whole row into an insert-only log and needs a named replacement for a teammate's row; proposal approval off the agent's surface"
  risks: "The nightly duplicate merge joins rows across projects, visibility and the decision exemption, untested and unaudited; KEA dedup ignores retired rows, so a retired rule can be re-extracted; the agent's own teach path is neither reviewed nor audited; the Oracle reads rows that decay has removed from injection"
---

## 1. Executive Summary

External Brain is a self-hosted MCP server and Next.js webapp that keeps one
store of coding rules for several agents, projects and teammates. An agent
opens a session with its task, is handed up to five matching rules, logs
events, and reports learnings at close. A worker then extracts typed rules,
proposes skill changes, decays unused rules and merges duplicates. The
notable part is the read boundary. One owner gate, bound to the token's user,
sits in front of every semantic query. Org sharing widens it only by
membership the server re-reads. The weak part is the background passes, which
do not keep the boundaries the read path keeps. The nightly merge joins
duplicates across projects and visibility without a test or an audit row, and
extraction will re-learn a rule a user retired.

The agent is the main writer: it teaches rules and submits learnings, and
the worker mines a session summary only when none were sent. Knowledge is a ranked candidate for injection
rather than a belief: nothing marks a rule as doubted, only less used. A
person enters at two places. Autoskill proposals wait in the webapp until
someone applies them, and a teammate's rule can be retired only by naming the
rule that replaces it.

The repository documents its own defects at unusual length.
`docs/KNOWN_ISSUES.md` and `docs/APPROACH.md` record each audit finding, the
fix and how the defect passed review. Source comments name the issue a
predicate came from. That makes the code cheap to audit and the history easy
to follow. It does not attempt validity time, a value-keyed tombstone or an
epistemic state.

**Licence.** MIT, with the full grant in `LICENSE` and no rider. The tree
honours it: the migrations, tests, benchmark harnesses and deployment files
are committed. `.github/SECURITY.md` asks that vulnerabilities go through
GitHub's private advisory channel rather than public issues.

## 2. Mental Model

A memory is a **Knowledge row**: a trigger, a rule and a rationale, typed as
one of `reflex`, `recipe`, `heuristic`, `principle`, `anti_principle` or
`action_item` (`packages/db/prisma/schema.prisma:227-293`). A rule has an
owner, an optional project, a `scope` naming who it is about and a
`visibility` naming who may see it. Action items are tasks and are kept out
of semantic retrieval by one shared predicate (`packages/core/src/kra.ts:31`).

**A rule enters four ways.** The agent teaches one directly with
`brain_teach_knowledge`, at confidence 1.0
(`apps/mcp-server/src/tools/teach.ts:216-232`). The agent submits learnings
at session close, and the worker's KEA either refines them through a judge or
mines the session summary when none were sent
(`packages/core/src/kea.ts:157-265`). A daily cross-session pass looks for
patterns repeated across a user's recent sessions
(`packages/core/src/kea.ts:519-612`). And a person applies an autoskill
proposal in the webapp (`packages/core/src/autoskill.ts:617-661`). A user
decision taught with `scope: "project"` and a `decision` tag becomes
`visibility: "org"`, which is how a teammate's agent sees it
(`apps/mcp-server/src/tools/teach.ts:211-220`).

**A rule fades by arithmetic.** `decayScore` is recomputed nightly from days
since last use, on a 90-day half-life that halves for rules with five or more
outcomes and poor effectiveness, and doubles for good ones
(`packages/core/src/evolution.ts:26-31`, `:80-139`). Injection drops a rule
below 0.3 (`packages/core/src/kra.ts:221`). Decisions are exempt
(`packages/core/src/evolution.ts:35-37`, `:96`). Outcomes move counters, not
states: `knowledgeUsed` at close and every rule injected into the session bump
`successCount` or `failureCount`
(`apps/mcp-server/src/tools/report.ts:197-235`,
`packages/core/src/knowledge-stats.ts:77-103`).

**A rule dies by `deletedAt`, and never by verdict.** Five paths set it: the
webapp's delete, `brain_retire_knowledge`, supersession by a new decision, the
nightly duplicate merge, and an admin reset
(`packages/core/src/knowledge-retire.ts:207-212`,
`packages/core/src/knowledge-stats.ts:45-68`,
`packages/core/src/evolution.ts:203-221`). No path records the rejected
value where extraction would see it. KEA's duplicate check reads live rows
only (`packages/core/src/kea.ts:845`), so the same rule extracted from the next
session is written again as new.

```mermaid
%% caption: Four writers and three gates: what the agent and the worker write goes live at once, a proposal waits for a person, and a retired rule is invisible to the extractor that could write it again
flowchart TD
  subgraph writers ["Writers"]
    direction TB
    teach["brain_teach_knowledge<br/>confidence 1.0, live now"]
    kea["KEA in the worker<br/>refine or mine, up to 3"]
    prop["autoskill proposal<br/>status pending"]
    teach ~~~ kea ~~~ prop
  end
  prop --> person{"Person in the webapp<br/>NextAuth session"}
  person -->|"apply"| row
  person -->|"reject"| rej["status rejected"]
  writers --> row["Knowledge row<br/>owner, project,<br/>visibility, scope"]
  row --> gate{"Owner gate<br/>ownerUserId = token user<br/>or org row in a<br/>verified org"}
  gate --> filt{"Project filter<br/>deletedAt IS NULL<br/>decayScore over 0.3"}
  filt --> inject["brain_start_session<br/>top 5 injected"]
  row --> night["Nightly merge<br/>same owner, cosine 0.92<br/>any project or visibility"]
  night -->|"younger row"| dead["deletedAt set<br/>no audit row"]
  row --> retire["brain_retire_knowledge<br/>deletedAt and<br/>AuditLog snapshot"]
  retire --> dead
  dead -.->|"dedup reads live rows only"| kea
```

## 3. Architecture

A pnpm and Turborepo monorepo in TypeScript. `apps/mcp-server` is the MCP
server, `apps/worker` runs pg-boss jobs, `apps/web` is a Next.js 16 webapp
with its REST API, and `packages/core` holds the extraction, retrieval,
scope, decay and audit logic all three share. `packages/db` is the Prisma 7
client.

Everything durable is in one PostgreSQL database with the `vector` extension:
Knowledge, Skill, Session and SessionEvent, the injection ledger
`SessionKnowledgeApplication`, autoskill proposals, the audit log,
organisations, projects, members, invites and MCP tokens stored as SHA-256
hashes (`apps/mcp-server/src/auth.ts:23-59`). pg-boss keeps its queues in the
same database. A full-text GIN index over session prompts is a migration
(`packages/db/sql/session-fts-index.sql`).

The model calls go to a configurable chain: Gemini, GLM, OpenAI, Anthropic
and DashScope for chat, and an embedding provider for the 1536-dimension
vectors (`packages/core/src/llm.ts`, `packages/core/src/embedding.ts`). A
backfill job re-embeds every row whose `embeddingModel` differs from the
active model, every ten minutes (`apps/worker/src/index.ts:470`).

### Deployment and ergonomics

Docker Compose on one VM (`deploy/docker-compose.yml`): Postgres with
pgvector, the webapp, the MCP server, the worker and a scheduled database
backup, with Redis and a Caddy proxy behind an `edge` profile. An embedding provider
key is needed before a rule can be stored with a vector, and a chat key for
KEA, autoskill classification and the Oracle; with no embedding provider a
session still opens and returns no rules
(`apps/mcp-server/src/tools/start-session.ts:239-248`). A fresh deployment is
locked until an auth mode is chosen (`apps/web/lib/brain/auth.ts:50-89`). The
store is not hand-repairable as files. It is, however, exportable from the
webapp as JSON and Markdown and importable into another instance, which is
what the author's own hosted trial asked its users to do before it closed
(`docs/SUNSET.md`).

## 4. Essential Implementation Paths

**Session open and injection.** `brain_start_session` resolves the project
with the shared `resolveProjectForCall`, creates the session row, then calls
`kra.retrieve(prompt, context, 5)` with the org scope from `resolveOrgScope`
and returns the formatted bundle as `relevantKnowledge`
(`apps/mcp-server/src/tools/start-session.ts:111-132`, `:161-176`,
`:206-249`). Retrieval failure is logged and the session opens without rules.
An open-action-item block is added when `V2_ACTION_ITEMS` is on (`:259-288`).

**Retrieval.** `fetchCandidates` embeds the prompt and runs one pgvector
query for 50 candidates under the owner gate, the action-item exclusion and
the project filter (`packages/core/src/kra.ts:142-236`). `scoreItem` weighs
similarity 0.7 and success, recency, context fit and confidence 0.08, 0.08,
0.08 and 0.06 (`:268-328`). `diversify` stops at a 0.45 score floor and
takes at most three per type (`:358-372`). `recordInjection` writes the
`injected` ledger only for a session the caller owns, and bumps `usageCount`
(`:415-451`).

**Close and extraction.** `brain_report_session_outcome` stores up to five
learnings as events, closes the session, computes a session quality score,
bumps counters and enqueues `kea.extract` and `autoskill.run`
(`apps/mcp-server/src/tools/report.ts:168-276`). The worker runs KEA with
concurrency one: user decisions bypass the judge and are tagged `decision`,
other learnings go through the refine judge, and a session with none is mined
(`packages/core/src/kea.ts:157-217`). `applyQualityFilter` keeps findings at
confidence 0.7 or more, of minimum length and not generic, and drops a near
duplicate after bumping the existing row (`:811-866`). `persist` writes each
finding, its embedding and its `extracted_from` ledger row in one transaction
(`:872-937`).

**Correction.** `brain_retire_knowledge` and `retireKnowledgeById` retire an
own row freely and a teammate's only with a live, visible `replacedById`
(`packages/core/src/knowledge-retire.ts:137-250`). `brain_teach_knowledge`'s
`supersedesKnowledgeId` retires the caller's own predecessor in the same
project and routes a teammate's through the retire path
(`apps/mcp-server/src/tools/teach.ts:262-290`). The webapp patches tags,
scope and confidence, and soft-deletes (`apps/web/app/api/knowledge/[id]/route.ts:95-141`).

**Background.** The worker schedules decay at 02:00, the duplicate merge at
03:00, obsolescence and health snapshots weekly, cross-session KEA at 06:00
and the abandoned-session sweep at 07:00 (`apps/worker/src/index.ts:456-471`).

## 5. Memory Data Model

`Knowledge` carries `ownerUserId`, `ownerTeamId`, `ownerProjectId`, `scope`
and `visibility`, the texts, a pgvector `embedding` with its
`embeddingModel`, `confidence`, three counters, `decayScore`, `createdAt`,
`confirmedAt`, `lastUsedAt`, `deletedAt`, `extractedBy`, `sourceSessionIds`
and `parentKnowledgeId` (`packages/db/prisma/schema.prisma:227-293`).
`visibility` is `private`, `project` or `org`, distinct from `scope`, and
`originProjectId` preserves the project an org rule was created in.

There is one time axis. `createdAt` and `confirmedAt` are record times,
`lastUsedAt` drives decay, and `deletedAt` ends a row. Nothing records when a
rule became or stopped being true. Lineage is one pointer:
`parentKnowledgeId` names the predecessor a supersession or a retire with a
replacement retired, and `sourceSessionIds` names the sessions a rule came
from.

`GraphEdge` declares a `contradicts` and a `supersedes` relation
(`packages/db/prisma/schema.prisma:439-456`). Its three writers in
`packages/core/src/graph.ts` have no caller, and `detectContradictions`
returns an empty list (`packages/core/src/evolution.ts:223-232`).

`Skill` holds whole markdown bundles with a `stage` of `inbox`, `notes`,
`knowledge` or `wisdom` (`packages/db/prisma/schema.prisma:299-336`). The
only writer is autoskill's internal-skill route, which writes `notes`, so the
`brain://user/active-skills` resource, filtering on `knowledge` and `wisdom`,
has nothing to return (`packages/core/src/autoskill.ts:869-879`,
`apps/mcp-server/src/resources.ts:111-128`).

`MCPToken` binds a token to a user and optionally to an org and a project,
with a capability allow-list where empty means unrestricted
(`packages/db/prisma/schema.prisma:524-571`). Deleting a project cascades its
tokens rather than unscoping them.

## 6. Retrieval Mechanics

Retrieval is pure vector similarity with re-ranking. There is no lexical arm
over rules and no graph expansion despite the module header's claim
(`packages/core/src/kra.ts:7`). The lexical arm exists for sessions only:
`brain_session_search` runs `websearch_to_tsquery` over prompts and event
payloads, with an `ILIKE` fallback
(`apps/mcp-server/src/tools/session-search.ts:41-120`).

**The scope key on each read path.**

- **Semantic retrieval** (session open, `brain_retrieve_knowledge`, the
  Oracle). The user is the one the Bearer token hashes to
  (`apps/mcp-server/src/auth.ts:31-58`). `buildOwnerGate` emits
  `"ownerUserId" = $2` and is ANDed in front of the project filter
  (`packages/core/src/scope-filter.ts:229-241`). The filter's `project` arm
  carries no owner predicate, and the gate is what keeps it from returning a
  teammate's project rows (`:491-496`). The gate widens to
  `visibility = 'org'` rows in a list of project ids that `resolveOrgScope`
  derives from the project's own `organizationId` and a fresh
  `OrganizationMember` read, failing to owner-only on any error
  (`apps/mcp-server/src/org-scope.ts:33-62`,
  `packages/core/src/org.ts:1087-1105`).
- **Project.** A project-bound token's project replaces the requested one,
  and a different requested id throws `FORBIDDEN_PROJECT`
  (`apps/mcp-server/src/scope.ts:59-68`, `:200-214`). For an unscoped token
  the caller chooses: an id must pass `userCanAccessProject`, a name must
  match one of the user's projects, and a read never creates a project
  (`:216-252`). Nothing the caller passes widens the owner gate.
- **Session search, the style tool and resources** pin `userId` and add the
  token's project when one is bound
  (`apps/mcp-server/src/tools/session-search.ts:30-33`,
  `apps/mcp-server/src/tools/style.ts:16-38`,
  `apps/mcp-server/src/resources.ts:86-144`). `brain_find_skill` filters on
  owner alone because `Skill` has no project column, which its header states
  (`apps/mcp-server/src/tools/find-skill.ts:35-44`, `:89-96`).

The webapp reads a different predicate. Its knowledge listing uses
`buildKnowledgeWhereV2`, whose project arm also has no owner predicate and no
owner gate in front, so an org member sees a teammate's `visibility: project`
rows in the active project (`apps/web/app/api/knowledge/route.ts:37-50`,
`packages/core/src/scope-filter.ts:367-380`). MCP retrieval does not serve
those rows. `docs/GUIDELINES.md:50` names the two helper generations and the
reason for each. A reader must know which surface a claim is about.

**What else filters.** `deletedAt IS NULL` is inside every branch of the raw
filter. `decayScore > 0.3` is in KRA's query and absent from the Oracle's, so
the Oracle can cite a rule injection has stopped serving
(`packages/core/src/kra.ts:220-222`, `packages/core/src/oracle.ts:169-172`).

Injection is bounded at five rules at session open and twenty on request.
The bundle is returned in the tool result, not in the system prompt, so it
does not touch a provider's prefix cache.

## 7. Write Mechanics

**Synchronous on the agent's path:** teach, retire, log events and the close
call, none of which calls a model. Closing stores learnings and enqueues
jobs. **Deferred:** KEA and autoskill run in the worker after close with
concurrency one, so a learning becomes retrievable once its job is picked up
and embedded, typically seconds to minutes. A cross-session rule waits for the
06:00 pass.

**Extraction.** The prompts are committed and exported so the eval harness
replays them exactly (`packages/core/src/kea.ts:75`, `:268`). A per-user
daily quota stops extraction with `extractionStatus: skipped_quota` rather
than failing silently (`packages/db/prisma/schema.prisma:360-381`). Findings
the model scopes `community_candidate` are stored as `user`
(`packages/core/src/kea.ts:900-901`).

**Dedup and merge.** On write, a finding within cosine 0.85 of a live row of
the same owner and type bumps that row's confidence by 0.02 and adds a
success (`packages/core/src/kea.ts:833-866`). Nightly,
`consolidateDuplicates` selects every live row of an owner with no project,
visibility or tag predicate, and merges any same-type pair above 0.92 into
the older row (`packages/core/src/evolution.ts:142-222`). Three consequences
follow from the code. A rule in project B can be retired into a rule in
project A. An org-visible decision younger than a private rule disappears
from teammates. And the decision exemption that decay honours does not apply.
The merge writes no audit row and no committed test exercises it.

**Whole-store passes.** Decay pages over every live row in batches of 1,000
nightly, and obsolescence halves `decayScore` weekly for framework rules
unused for 180 days (`packages/core/src/evolution.ts:39-78`, `:234-253`).
Neither calls a model. The merge compares every pair of an owner's rows in
process, so its cost grows with the square of a user's corpus.

**Agent-generated facts.** The agent's learnings and taught rules are trusted
as written, at 0.7 to 1.0. `assertNoLeakedMarkup` refuses a field containing
tool-call markup, after two corrupted rows were found in the author's own
store (`apps/mcp-server/src/tools/teach.ts:42-74`).

## 8. Agent Integration

Fourteen MCP tools: session open, close and event logging; teach, retire and
retrieve; the Oracle; skill and session search; style; project create, list
and active; and `brain_whoami` (`apps/mcp-server/src/tools/index.ts:24-41`).
Four `brain://` resources. Over HTTP every method, `initialize` included,
needs a Bearer token checked against the database before a transport is
allocated, and each MCP session is bound to its bootstrap token with a
constant-time compare (`apps/mcp-server/src/index.ts:312-400`).

The protocol is in the tool descriptions: open a session with the prompt,
apply the returned rules, pass their ids back as `knowledgeUsed`, and close
with learnings (`apps/mcp-server/src/tools/start-session.ts:52`). Injection
at session open exists because the author measured no separate retrieval call
in 22 sessions (`:190-196`). The webapp serves install snippets and an
agent-readable onboarding page per client. Adapting another MCP client is
configuration, not code.

## 9. Reliability, Safety, and Trust

**Authentication.** Tokens are hashed, revocable, expirable and rotatable
with a grace period, and a deleted project or org cascades its tokens
(`apps/mcp-server/src/auth.ts:31-44`,
`packages/db/prisma/schema.prisma:558-566`). The webapp refuses to serve
until a sign-in mode is configured, and its dev shim is refused under
`NODE_ENV=production` unless an operator overrides it
(`apps/web/lib/brain/auth.ts:36-89`).

**Retire is the best-designed write.** It soft-deletes, writes the whole
prior row into an AuditLog payload, returns the snapshot so an agent can
re-teach a mistake, answers `FORBIDDEN` before `REPLACEMENT_REQUIRED` so it
confirms nothing about rows the caller cannot see, and treats an
already-retired row as not found
(`packages/core/src/knowledge-retire.ts:170-249`). Its visibility check uses
the webapp's predicate, so a teammate's project-visibility row is retirable
with a replacement though MCP retrieval never shows it.

**Audit log: withheld, a near miss.** `AuditLog` is insert-only by contract
and in code (`packages/db/prisma/schema.prisma:640-668`,
`packages/core/src/audit.ts:96-118`). It records the webapp's knowledge
routes (`apps/web/app/api/knowledge/[id]/route.ts:99-141`), the full prior row
on MCP retire (`packages/core/src/knowledge-retire.ts:235-247`), the admin
reset, token and org changes. It does not cover memory mutations, so the mark
is withheld. The agent's own primary write, `brain_teach_knowledge`, writes no
row (`apps/mcp-server/src/tools/teach.ts:216-232`). The nightly merge
soft-deletes rows with no row written (`packages/core/src/evolution.ts:142-221`).
Decay rewrites `decayScore` with no row written (`packages/core/src/evolution.ts:80-139`).
Supersession writes no row (`packages/core/src/knowledge-stats.ts:45-68`).
Outcome counter bumps write no row (`apps/mcp-server/src/tools/report.ts:197-235`).
A KEA run records counts and no knowledge ids (`packages/core/src/kea.ts:241-256`).
The declared `autoskill.approve` and `autoskill.reject` actions have no writer
(`packages/core/src/audit.ts:35-36`). A failed audit insert is logged and
swallowed (`packages/core/src/audit.ts:96-118`).

**Trust.** No state withholds a rule from being acted on. A
`flagged:low-effectiveness` tag is pushed for operator review and no reader
filters on it (`packages/core/src/evolution.ts:116-128`). Decay is a float
threshold on one of two read surfaces.

**Prompt injection.** A session's events and learnings reach KEA's prompt as
JSON, and anything the agent teaches is served to later sessions at confidence
1.0. An org-visible decision reaches teammates' agents. Nothing screens rule
text for instructions.

**Deletion.** Soft delete everywhere except the admin reset and project
deletion. Retired rows keep their embedding. The GDPR erase route is
admin-only and audited.

## 10. Tests, Evals, and Benchmarks

The suites are real and many of them have controls. `cross-user-isolation.test.ts`
creates two users and asserts each MCP tool refuses another user's session
and project. Its scope cases first prove the row is reachable unscoped and
then assert it absent for a token bound to another project
(`apps/mcp-server/src/__tests__/cross-user-isolation.test.ts:283-311`,
`:357-384`). `action-items.test.ts` holds another project's item and a rule
out of a populated listing (`packages/core/src/__tests__/action-items.test.ts:135-157`).
`knowledge-retire.test.ts` covers owner, teammate, non-member, other-org and
project-bound tokens, and that the snapshot lands in AuditLog
(`packages/core/src/__tests__/knowledge-retire.test.ts:117-358`).

The database suites skip without Postgres, and
`ci-db-required.test.ts` turns that skip into a failure when CI sets
`REQUIRE_TEST_DB=1`, which `.github/workflows/ci.yml:205-210` does against a
pgvector service. That closes the self-skipping suite.

What is not tested: `kra.retrieve` against a populated database with a
teammate's project row present. The owner gate is pinned by string
assertions on the emitted SQL (`packages/core/src/__tests__/owner-gate.test.ts`).
No test exercises `consolidateDuplicates` or re-extraction after a retire.

**Benchmarks.** `docs/VALIDATION.md` reports KRA's NDCG@5 at 0.4514 against
cosine at 0.3036 on a 30-case fixture exported from live telemetry by
`packages/core/scripts/export-retrieval-fixture.ts`; the fixture is not
committed, so the figure cannot be recomputed from the tree. A CI gate
compares `WEIGHTS` and `CANDIDATE_POOL_SIZE` across the merge base and
blocks a retune without a re-run (`scripts/check-benchmark-coherence.sh`).
The generation-uplift suite commits its six tasks, its pre-registered README
and both arms' outputs: four passes over six tasks without injected rules and
six with them (`packages/core/generation-uplift/RESULTS.md`). No paper is
cited.

## 11. For Your Own Build

### Steal

- **Put the owner gate in front of the visibility filter as a separate
  predicate,** so an owner-agnostic sharing arm can never stand alone. Derive
  the widening list from membership re-read on the server, and fall back to
  owner-only on any error.
- **Give every tool one project resolver,** with the token's binding first,
  a membership check on an explicit id, and a rule that a read never creates.
- **Retire by snapshot.** Soft-delete, put the whole prior row in an
  insert-only log, return it to the caller, and require a named replacement
  before touching someone else's row.
- **Bind an HTTP MCP session to the token that opened it,** and authenticate
  before allocating a transport.
- **Make a skipped database suite fail in CI** with one canary test keyed on
  an environment variable.

### Avoid

- **A maintenance pass that reads with a narrower predicate than retrieval.**
  A merge keyed on owner alone undoes the project and visibility boundaries
  retrieval keeps, and an exemption honoured by decay but not by merge is no
  exemption.
- **Dedup against live rows only.** A retired value then re-enters through
  the next extraction. Keep the retired text where the writer checks it.
- **Two read predicates for one store** without a test that pins where they
  differ.
- **A declared audit action, graph relation or stage with no writer.** Each
  one reads as coverage.

### Fit

This suits a small team that wants one inspectable rule store for several
coding agents, runs Postgres already, and will keep an embedding and a chat
provider configured. The access model is the reason to choose it. Do not
choose it for correctable memory. A wrong rule is soft-deleted and can come
back, and the nightly merge decides which of two rules survives with no record.
A solo developer gets little from the org machinery and pays for four
services.

## 12. Open Questions

- Should `consolidateDuplicates` keep to one project and one visibility, and
  skip `decision` rows as decay does?
- Should KEA's duplicate check read retired rows, or the retire snapshots, to
  stop re-extraction?
- Is the Oracle meant to read rows below the 0.3 decay threshold?
- Will `autoskill.approve` be written, and will teach and the merge enter the
  audit log?
- After the hosted trial's close on 14 December 2026, who maintains the
  repository?

## Appendix: File Index

- **Schema:** `packages/db/prisma/schema.prisma`, `packages/db/sql/session-fts-index.sql`.
- **Scope and auth:** `apps/mcp-server/src/auth.ts`, `scope.ts`,
  `org-scope.ts`, `capability.ts`, `packages/core/src/scope-filter.ts`,
  `packages/core/src/org.ts`, `apps/web/lib/brain/auth.ts`.
- **Retrieval and injection:** `packages/core/src/kra.ts`,
  `packages/core/src/formatter.ts`, `packages/core/src/oracle.ts`,
  `apps/mcp-server/src/tools/start-session.ts`, `retrieve.ts`, `oracle.ts`,
  `session-search.ts`, `find-skill.ts`, `style.ts`, `resources.ts`.
- **Write and correction:** `apps/mcp-server/src/tools/teach.ts`,
  `retire.ts`, `report.ts`, `packages/core/src/kea.ts`,
  `packages/core/src/knowledge-retire.ts`, `packages/core/src/knowledge-stats.ts`,
  `apps/web/app/api/knowledge/route.ts`, `apps/web/app/api/knowledge/[id]/route.ts`.
- **Background:** `apps/worker/src/index.ts`, `packages/core/src/evolution.ts`,
  `packages/core/src/autoskill.ts`.
- **Review and audit:** `apps/web/app/api/autoskill/proposals/[id]/route.ts`,
  `apps/web/components/brain/autoskill.tsx`, `packages/core/src/audit.ts`.
- **Tests:** `apps/mcp-server/src/__tests__/cross-user-isolation.test.ts`,
  `packages/core/src/__tests__/owner-gate.test.ts`, `knowledge-retire.test.ts`,
  `action-items.test.ts`, `ci-db-required.test.ts`.

### Recorded searches

Run with `git grep` from the root of the checkout at the pinned revision.

- `git grep -n -E 'auditLog\.(delete|deleteMany|update|updateMany)' -- .` — one hit, a cleanup in `packages/core/src/__tests__/kea-audit-writes.test.ts:24`.
- `git grep -n -E 'writeAudit' -- apps/mcp-server/src/tools/teach.ts packages/core/src/evolution.ts packages/core/src/knowledge-stats.ts packages/core/src/autoskill.ts` — no match.
- `git grep -n -E '"autoskill\.approve"|"autoskill\.reject"' -- '*.ts'` — only the union in `packages/core/src/audit.ts:35-36`.
- `git grep -n -E 'applyProposal\(' -- '*.ts' ':!*test*'` — the definition and one caller, `apps/web/app/api/autoskill/proposals/[id]/route.ts:42`.
- `git grep -n -i -E 'autoskill|proposal' -- apps/mcp-server/src ':!*__tests__*'` — tool descriptions and a comment; no proposal verb.
- `git grep -n -E 'addEdge\(|rebuildEdgesForSkill\(' -- '*.ts' '*.tsx'` — the two definitions in `packages/core/src/graph.ts`; no caller.
- `git grep -n -E 'stage: *"(knowledge|wisdom)"' -- '*.ts'` — no match; the writers set `"notes"` (`packages/core/src/autoskill.ts:869`, `:879`).
- `git grep -n -E 'flagged:low-effectiveness' -- '*.ts' '*.tsx'` — the writer only, `packages/core/src/evolution.ts:120`.
- `git grep -n -E 'validFrom|valid_from|validUntil|validTo|valid_to|tombstone|Tombstone' -- '*.ts' '*.prisma' '*.sql'` — 20 hits, every one `valid_token` or `invalid_token`.
- `git grep -n -E 'consolidateDuplicates|mergeInto' -- '*test*'` — no match.
- `git grep -c -E 'decayScore' -- packages/core/src/oracle.ts` — no match.
- `git ls-files | grep -i -E 'fixture|bench'` — the export script, the runner, the benchmark module and its test; no fixture file.

## History

**2026-12-14** — [`d03e538854c733d71aba5fa5fcdef6715c68690b`](https://github.com/bejranonda/ExternalBrain/commit/d03e538854c733d71aba5fa5fcdef6715c68690b) — first report, at d03e538 (a documentation commit on the sunset runbook, dated 8 December 2026). Three marks: `scope_enforced`, `human_review` and `negative_eval`, each with its limit in [section 9](#9-reliability-safety-and-trust); `audit_log` withheld, because the insert-only `AuditLog` omits the agent's teach, the merge and decay. Screened before reading: a `.githooks/` directory that is not enabled, agent instruction files read as data, and seven unpinned dependency surfaces; nothing executed. Read with `git grep` and `sed`; nothing installed, built or run.
