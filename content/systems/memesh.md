---
title: "MeMesh"
eyebrow: "Local SQLite memory with a trust-gated briefing for coding agents"
description: "A local SQLite memory for Claude Code and Codex: verbatim conversation capture, project-scoped FTS5 recall, one trust gate on unasked injection, reviewed proposals."
root: ../..
page_kind: system
source_name: "PCIRCLE-AI/memesh"
source_url: https://github.com/PCIRCLE-AI/memesh
archive_name: "PCIRCLE-AI--memesh"
revision: 78f679ce9c47723d3b13e41941495e95a092ff42
revision_url: https://github.com/PCIRCLE-AI/memesh/commit/78f679ce9c47723d3b13e41941495e95a092ff42
analyzed_at: 2026-12-16
licence: "MIT"
size: "50,873 lines of TypeScript in src/, 4,704 of them the cross-machine messaging network, and 7,662 lines of hook scripts"
activity: "3,192 commits on main by five contributor identities, one of them dependabot, 24 December 2025 – 4 December 2026"
tests: "394 Vitest files with about 6,100 cases in 122,487 lines"
capabilities: "trust_state, scope_enforced, human_review, negative_eval"
capability_evidence:
  trust_state: "metadata.trust trusted or untrusted, with an import source, gating every unasked injection | src/core/work-topology.ts:219-226, src/core/operations.ts:422-431, src/core/briefing-pools.ts:78-82, src/core/prompt-recall.ts:331, scripts/hooks/pre-edit-recall.js:362 | `isAutoInjectable` returns false for `trust: 'untrusted'` or `provenance.source: 'import'`; the session-start hook and the briefing tool (one shared selection), the prompt-recall hook and the pre-edit hook pass every candidate through it. Import stamps untrusted unless the file carries this folder's own HMAC signature; a note folder other than the session's own Claude Code memory folder stays untrusted without `--trust`; a `remember` without an explicit override leaves an untrusted row's metadata as it was | explicit recall is not gated by the marker, though its default scope leaves out other projects' untrusted rows. Hook-captured conversation turns and commits carry no marker and pass. Test: tests/cli/remember-onto-imported-memory.test.ts:82-109"
  scope_enforced: "a project: tag row per memory, applied as a predicate on every automatic read and on default recall | src/core/briefing-pools.ts:261-266, src/core/recent-index.ts:65-78, scripts/hooks/pre-edit-recall.js:346-354, src/core/project-scope.ts:68-86, src/transports/mcp/handlers.ts:796-836 | the briefing pools, the prompt-recall candidates and the pre-edit lookup select `tag IN` the project's ids; MCP recall with no selector binds the project from MEMESH_PROJECT_ROOT or the client's workspace roots and applies `projectScopeFilter` | the default recall scope also returns any project's trusted decisions, lessons and preferences by design; `cross_project` or an explicit tag lifts it; at briefing level full a labelled foreign section adds five rows from other projects. Test: tests/core/recall-project-scope.test.ts:35-63"
  human_review: "work_package proposals wait in dream_proposals until a CLI or loopback HTTP accept | src/core/dreamer.ts:344-348, src/core/dreamer.ts:666-700, src/transports/cli/cli.ts:2801-2860, src/transports/http/server.ts:1201-1250 | the agent's `work_package` submit inserts a `pending` row and returns `review_authority: 'human'` with no action; nothing reads a pending proposal as memory, and only `applyProposal` creates the entity. `applyProposal` and `rejectProposal` are called from `memesh dream accept`/`reject` and two loopback HTTP routes, and none of the twelve MCP tools carries either verb | the CLI verb has no TTY or actor check and the loopback API needs no token, so an agent with a shell could accept its own proposal. The `improvement` tool's receipt hands the agent the literal `memesh dream accept` command (src/core/product-improvements.ts:156-176). The agent can also bypass the queue with `remember`. Test: tests/mcp-work-package-runtime.test.ts:16-250"
  negative_eval: "a briefing index, explicit recall and three automatic surfaces asserted to leave out other projects' and untrusted memories beside a present control | tests/core/briefing.test.ts:681-738, tests/core/recall-project-scope.test.ts:35-63, tests/core/recall-project-scope.test.ts:111-119, tests/cli/remember-onto-imported-memory.test.ts:82-109 | the index fixture asserts three own memories present and another project's decision, a global, an archived row and a commit absent; recall-project-scope asserts exact result lists that include project A and exclude project B's fact and B's untrusted and folder decisions; the import case asserts a foreign sentence absent from the real SessionStart hook, `memesh briefing` at full and the prompt-recall hook, with a control that the same surfaces show a trusted memory | the CLI case runs against the committed dist/ build, so it tests what was last built rather than src/"
stack_storage: "sqlite"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A named entity with a type, an optional title, a list of observation strings, tags and typed relations; each user prompt and assistant reply is a conversation entity; metadata JSON carries trust, provenance, replaced history and pin"
  storage: "One SQLite file at ~/.memesh/knowledge-graph.db with a contentless FTS5 index, shared by the MCP server, the CLI, the HTTP server and nine hook scripts"
  retrieval: "FTS5 BM25 over the bound project plus other projects' trusted decisions, lessons and preferences, reranked by relevance, recency, frequency, confidence and recall impact; session start injects a trust-gated block within 8,000 bytes and each prompt adds up to two matching memories"
  write: "Explicit remember, learn and task_state tools; hooks store every user prompt and assistant reply verbatim with credentials redacted, and every commit; imports and foreign note folders arrive untrusted, the session's own Claude Code memory folder trusted; work packages stage pending proposals"
  update_delete: "Append by name, replace with up to 20 prior versions in metadata, supersedes relations archive the target; forget archives an entity or deletes one observation; auto-captured commits unused for 14 days are archived; an archived conversation turn is not captured again"
  scoping: "A project tag derived from the git remote, joined on every automatic read; explicit recall defaults to the bound project plus no-project, global and other projects' trusted decisions, lessons and preferences; cross_project spans every project"
  integration: "Claude Code and Codex plugins with nine hook scripts, a memory-editing pane and a skill; an MCP server with twelve tools; a CLI; a loopback HTTP API; a Hermes memory provider"
  background: "No model calls. Confidence decays by 0.9 for rows unaccessed for 30 days, at most daily on open; session start compresses weekly capture noise and archives unused auto-captured commits at most daily; the Stop hook counts whether injected memories were cited"
  trust: "A trusted or untrusted marker and an import source gate every unasked injection; appending to or replacing an untrusted memory keeps it untrusted; captured conversation carries no marker; work-package proposals stay out of the graph until a person accepts them"
  strengths: "One trust gate on every automatic path, with end-to-end must-not cases and a positive control; recall scoped to the bound project by default; agent-message bodies stripped before conversation capture; committed LongMemEval per-question results that recompute"
  risks: "Captured assistant replies carry no trust marker, so text an assistant repeats becomes injectable project memory; the forgotten-observation hash guards entity names nothing writes; guard and relation proposals have appliers and no producer; valid_from and valid_until are never written; the accept verb has no actor check"
---

## 1. Executive Summary

MeMesh is a local memory and messaging layer for coding agents, shipped as a
Claude Code plugin, a Codex plugin, an MCP server, a CLI and a loopback HTTP
API over one SQLite file. Memories are named entities with observations, tags
and relations. Two hooks store every user prompt and every assistant reply
verbatim, credentials redacted; agents add decisions, lessons and preferences
through `remember` and `learn`. Session start, file edits and each new prompt
pull a project-scoped selection back into context.

What is notable is the discipline around what reaches a model unasked. One
predicate, `isAutoInjectable`, decides it for the session-start hook, the
pre-edit hook, the prompt-recall hook and the MCP `briefing` tool. Imported
memories and notes from folders nobody vouched for are recallable and never
injected, and appending to one or replacing it leaves it untrusted.
Agent-prepared consolidations wait in a proposal queue with no accept verb on
the agent's tool surface.

What is weak sits at the edges of the same gate. A captured conversation turn
carries no trust marker, so text an assistant repeats in a reply becomes
injectable project memory for the next session and the next prompt. The
forgotten-observation hash that keeps a deleted line from being restated
guards entity names no code at this pin writes. Two proposal kinds, guard and
relation, have appliers and no producer.

The messaging subsystem — exact-recipient agent conversations, native Codex
delivery and a cross-machine network through a relay — is as large as the
memory layer and is not covered here, because a message is not a claim that
can be corrected.

Four marks: `trust_state`, `scope_enforced`, `human_review` and
`negative_eval`. Section 9 names the three withheld and qualifies each award.

## 2. Mental Model

A memory is an **entity**: a unique name, a type such as `decision`,
`lesson_learned`, `preference`, `commit` or `conversation`, an optional title,
and a list of observation strings. Tags carry the project (`project:` plus a
derived identity), the session and role of a conversation turn, and file
references. Relations are free-form labels, two of which act: `supersedes`
archives its target, and `contradicts` annotates both ends as a conflict
whenever they are recalled together (`src/core/operations.ts:476-486`;
`src/storage/conflicts.ts`).

**A memory holds two independent states.** `entities.status` is `active` or
`archived`, and every read filters archived rows unless asked not to.
`metadata.trust` is `trusted` or `untrusted`, and an untrusted row, or one whose
`provenance.source` is `import`, is withheld from every path that injects
without being asked (`src/core/work-topology.ts:219-226`). The first state
answers whether a memory is current; the second, whether anything has vouched
for it.

**Becoming a belief is the write path's choice of marker.** A `remember` that
creates a name through MCP, HTTP or the CLI stamps `trusted` and
`provenance.source: 'local'` (`src/core/operations.ts:42-56`). Hook captures —
conversation turns and commits — carry no marker, which the gate reads as
allowed. A JSON import is untrusted unless the file carries a valid HMAC from
this folder's own export secret (`src/core/export-signature.ts`). The Stop hook
reads the session's own Claude Code memory folder as trusted
(`scripts/hooks/_stop-notes.js:213`); any other note folder is untrusted
unless the person passes `--trust` (`src/core/note-ingest.ts:694-707`).

**Writing more does not vouch.** A `remember` on an existing untrusted name
leaves its stored metadata as it was unless the caller passes `trustOverride`,
which no MCP, HTTP or CLI schema exposes (`src/core/operations.ts:422-431`).
Appending text to an imported memory, or replacing it, leaves it untrusted.
The paths that make an existing memory trusted are a signed import of this
folder's own export, the own-folder note read, and a delegation verdict of
`accepted` recorded through the CLI (`src/core/delegation.ts:231`, `:291`).

**Agent-prepared memories take a third route.** `work_package` hands the agent
a bounded, redacted package of recent transcript turns or a week's cluster of
memories, and its `submit` action inserts a `pending` row in `dream_proposals`
(`src/core/dreamer.ts:232-395`). A pending proposal is not an entity, and no
read path consults it. `memesh dream accept` or the loopback accept route turns
it into one, and for a calendar digest archives the sources it summarises.

**A memory stops being one in five ways.** `forget` archives the entity and
removes it from the FTS index; a `supersedes` relation archives the target; an
accepted digest archives its sources. Session start archives auto-captured
commits nobody used for 14 days and folds weeks of at least 20 capture rows
into a weekly summary (`src/core/lifecycle.ts:95-113`, `:276-369`). And
`replace: true` files the old observations under `metadata.replaced_history`,
at most 20 versions and 64 KB (`src/core/replaced-history.ts:20-28`). A plain
`remember` of an archived name reactivates it (`src/knowledge-graph.ts:637`).
An archived conversation turn is skipped when a queued copy of it is replayed
(`scripts/hooks/_shared.js:837-852`).

**Observation-level forget leaves a hash on one class of entity, and nothing
creates that class.** Removing an observation from a `session-insight` entity
named `session-<id>-files`, `-fixes` or `-summary` writes the SHA-256 of its
text into `metadata.forgotten_observation_hashes`, and an untrusted write or a
hook restatement of that entity drops any listed line
(`src/knowledge-graph.ts:1565-1571`, `:779-789`;
`scripts/hooks/_shared.js:1963-1968`). The Stop hook stores conversation turns
instead, so only databases written before MeMesh 4.13.0 hold such entities.

Confidence is a float from 0.01 to 1.0. It rises by 0.05 when a trusted write
adds a new observation to an existing active memory, decays by 0.9 for rows
unaccessed for 30 days, and ranks. It filters nothing.

```mermaid
%% caption: how a MeMesh entity gets its trust marker, reaches a session unasked, and stops being current
flowchart TD
    subgraph SRC["writers"]
        direction TB
        RM["remember on a new name<br/>via MCP, HTTP or CLI"]
        HK["UserPromptSubmit and Stop<br/>store each turn verbatim;<br/>post-commit stores commits"]
        IM["unsigned import,<br/>foreign note folder"]
        WP["work_package submit"]
        RM ~~~ HK ~~~ IM ~~~ WP
    end
    RM --> TR["active, trust: trusted"]
    HK --> NM["active, no trust marker"]
    IM --> UT["active, trust: untrusted"]
    UT -- "remember append<br/>or replace" --> UT
    WP --> PP["dream_proposals row,<br/>status pending"]
    PP -- "dream accept, CLI<br/>or loopback route" --> NM
    PP -- "dream reject" --> RJ["status rejected,<br/>no entity"]
    TR --> G{"isAutoInjectable and<br/>project tag matches?"}
    NM --> G
    UT --> G
    G -- "yes" --> INJ["session start, briefing,<br/>prompt recall, pre-edit"]
    G -- "no" --> RC["explicit recall only"]
    INJ ~~~ AR
    NM -- "forget, supersedes,<br/>14 days unused commit" --> AR["archived: hidden,<br/>removed from FTS"]
    AR -- "remember again" --> TR
```

## 3. Architecture

Everything runs locally on Node 22, 24 or 26 at the minor versions the README
names. The store is one SQLite file, `~/.memesh/knowledge-graph.db`, opened by
the MCP stdio server (`src/mcp/server.ts` → `src/transports/mcp/handlers.ts`),
the CLI (`src/transports/cli/cli.ts`), the Express HTTP server that `memesh
serve` starts (`src/transports/http/server.ts`) and the nine hook scripts
`hooks/hooks.json` registers. A Claude Code Mod, `hooks/native-memory.js`,
renders a memory-editing pane through the same MCP server. All of them share
`src/core/operations.ts`, and the hook writers and the core share one entity
write kernel (`src/storage/entity-write.ts`).

The schema lives in `src/storage/schema.ts`, which a build step copies into
`scripts/hooks/_generated/` so the hooks and the core open the same bytes.
Memory tables are `entities`, `observations`, `relations` and `tags`
(`src/storage/schema.ts:22-56`), with `status`, `confidence`, `namespace`,
`title`, access counters and recall-hit counters added by per-column
migrations. Proposals live in `dream_proposals` (`src/db.ts:499`). The
conversation-message store and the network tables are out of scope here.

The keyword index is a **contentless FTS5 table**, `entities_fts`, over name,
title and observations with `unicode61 remove_diacritics 1` and CJK
pre-segmentation (`src/storage/schema.ts:161-169`; `src/storage/fts-index.ts`).
Contentless means a delete must repeat the exact text that was indexed, so
every mutation that changes indexed text reads the old text and rewrites the
row inside one immediate transaction. When the index was built by an older
segmentation, search falls back to scanning stored text and says so in the
result (`src/knowledge-graph.ts:1137-1143`).

Nothing runs in the background as a process. Opening the database runs the
migrations and a confidence decay throttled to once a day (`src/db.ts:338`;
`src/core/lifecycle.ts:22-59`). Session start runs the weekly compression and
the unused-capture archive, each throttled to once a day
(`scripts/hooks/session-start.js:1763-1767`). The hooks are short-lived
processes with 3- to 10-second timeouts.

### Deployment and ergonomics

- Running: nothing beyond the SQLite file. `memesh serve` starts the HTTP API
  on 127.0.0.1:3737 when wanted.
- Offline: fully for memory. The README states MeMesh needs no separate AI
  model, and the retrieval code has no model or embedding call. Cross-machine
  messaging uses a relay, `relay.memesh.ai` by default, only after a machine
  joins a network.
- API key: none. A bearer token is created only when the HTTP server binds a
  non-loopback address (`src/transports/http/server.ts:1384-1400`).
- Install: `/plugin install memesh@pcircle-memesh` in Claude Code, `codex
  plugin add memesh@pcircle-memesh`, or `npm install -g @pcircle/memesh`.
- Updates: MeMesh installs new releases automatically by default, major
  versions included, after checking npm provenance against the release
  workflow and `main`; `SECURITY.md` says that check covers where a release
  came from and not what it contains, and names the setting that turns it off.
- Repair: `memesh doctor` probes hooks, capture liveness and index health;
  `memesh repair` salvages a damaged file; `memesh export` writes signed JSON.

## 4. Essential Implementation Paths

**Explicit write.** MCP `remember` validates with Zod, resolves the session's
bound project (`src/transports/mcp/handlers.ts:81`) and calls `remember`, which
runs `rememberInTransaction` inside `db.transaction(...).immediate()`
(`src/core/operations.ts:82-91`). It refuses more than one project tag, a tag
that contradicts the declared project, and a change to another project's
memory (`:275-291`); refuses `replace` on an archived memory (`:303-308`);
captures and clears the old version for `replace` (`:330-369`); calls
`kg.createEntity` (`:392-399`); stamps or keeps metadata (`:422-447`); and
archives every `supersedes` target (`:476-486`). `createEntity` is `INSERT OR
IGNORE` on the name and reactivates an archived row
(`src/knowledge-graph.ts:444`, `:637`).

**Hook capture.** `user-prompt-intent.js` stores the whole prompt as
`conversation-<hash>` tagged `role:user` (`scripts/hooks/user-prompt-intent.js:46-63`);
`session-summary.js` stores the last assistant reply tagged `role:assistant`
(`scripts/hooks/session-summary.js:32-86`). Both go through
`captureConversation`, which redacts credentials, drops the body of any MeMesh
agent message quoted in the turn, and queues the turn to a private directory
when the database is locked (`scripts/hooks/_shared.js:903-942`).
`post-commit.js` stores each commit through `captureEntity`
(`scripts/hooks/post-commit.js:222`).

**Search.** `recall` → `recallForAgent` → `recallEnhanced` → `searchAndScore`
→ `KnowledgeGraph.searchWithFacts` (`src/core/operations.ts:576-597`;
`src/knowledge-graph.ts:1075-1200`). The search runs an FTS5 match ordered by
BM25 `rank` with an id tiebreak, filters `status = 'active'`, applies either an
explicit tag or `projectScopeFilter` (`src/core/project-scope.ts:68-86`), and
puts an exact name or title match first. `rankEntities` then reorders by the
five-factor score (`src/core/scoring.ts:74`). The agent view caps each entity
at 8 KB and the response at 32 KB (`src/core/recall-agent-view.ts:26-30`).

**Context assembly.** The SessionStart hook and the MCP `briefing` tool both
call `selectBriefingPools` (`src/core/briefing-pools.ts:226-395`), the hook
through its generated copy (`scripts/hooks/session-start.js:82`, `:1307`). The
pools are the last assistant reply from up to three project sessions, the
project's decisions then score-ranked memories, three commits, five lessons,
five memories with no project, three own-folder preferences or feedback notes
of other projects, and global and foreign rows at level `full`. The opening is
capped at 8,000 UTF-8 bytes (`src/core/work-topology.ts:828`). The
`prompt-recall.js` hook scores FTS candidates from the project and no-project
rows by IDF coverage and injects up to two within 4 KiB
(`src/core/prompt-recall.ts:46-48`, `:300-331`). `pre-edit-recall.js` injects
memories tagged with the edited file and project
(`scripts/hooks/pre-edit-recall.js:346-362`).

**Correction and forgetting.** `forget` with an `observation` calls
`removeObservation`, which deletes the earliest matching row and rewrites the
FTS row (`src/knowledge-graph.ts:1521-1587`); without one it calls
`archiveEntity` (`:1492-1519`). `replace` keeps the prior version, and so does
`import` with `overwrite` (`src/core/serializer.ts:1050-1060`). The editing
pane saves through `remember` with `replace: true`
(`src/core/native-memory-editor.ts:79`).

**Proposals.** `executeWorkPackage` prepares a package, stages a submission and
returns `review_authority: 'human'` (`src/core/dreamer.ts:232-395`).
`applyProposal` dispatches by kind to relation, guard, product-improvement,
transcript or calendar-digest appliers (`:666-700`); `rejectProposal` sets
`rejected` with a reason (`:995`). Their callers are `memesh dream accept` and
`reject` (`src/transports/cli/cli.ts:2801-2860`) and
`POST /v1/dream/proposals/:id/accept` and `/reject`
(`src/transports/http/server.ts:1201-1250`).

**Integration.** `hooks/hooks.json` registers the hook commands and the editing
module; `.claude-plugin/mcp.json` starts the MCP server.
`extensions/hermes-memesh` with `src/core/hermes-provider.ts` adapts the store
to Hermes Agent.

## 5. Memory Data Model

| Field | Where | Notes |
| --- | --- | --- |
| name | `entities.name` | unique; the idempotency key; a name another project owns is written as `name@<project>` |
| type, title | `entities` | free-form type up to 100 characters; `conversation` for captured turns |
| status | `entities.status` | `active` or `archived`; filtered on every read by default |
| confidence | `entities.confidence` | 0.01–1.0; bumped by trusted new observations, decayed daily, ranked |
| namespace | `entities.namespace` | `personal`, `team` or `global`; `global` rows get their own pool |
| access and recall counters | `entities` | `access_count`, `last_accessed_at`, `recall_hits`, `recall_misses` |
| valid_from, valid_until | `entities` | declared, never written |
| observations | `observations` | one row per string, `created_at` each |
| tags | `tags` | `project:`, `session:`, `role:`, `file:` and free tags; `source:` is reserved |
| relations | `relations` | typed edges; `supersedes` and `contradicts` act |
| metadata | `entities.metadata` JSON | `trust`, `provenance`, `replaced_history`, `forgotten_observation_hashes`, `pin`, `signal_score`, `auto_archive` |

**Scope is a tag, not a column.** The project identity comes from
`getProjectName`: the canonical git remote, else the repo root, else the cwd,
each rendered as a readable label plus a hash, and one checkout may be read
under several ids (`src/core/paths.ts`). Hook captures stamp it, and MCP writes
take it from the bound workspace. A memory with no project tag reaches every
project's briefing through the no-project pool.

**Provenance is metadata.** `source_host` is stamped on first insert only
(`src/core/operations.ts:443`). Note files record a relative path, content
hash and folder digest. Imported bundles are filtered through a deny-list of
bookkeeping keys, and `forgotten_observation_hashes`, `pin`, `signal_score`
and `replaced_history` are accepted only on a fresh entity after a validator
(`src/core/serializer.ts:160-172`, `:245-256`).

**There is no temporal validity.** `valid_from` and `valid_until` were added by
a migration and are written by nothing; `src/core/scoring.ts:9-13` says so and
records that the factor built on them was removed because it scored a
constant.

## 6. Retrieval Mechanics

Explicit recall is FTS5 only. Terms present in most of the corpus are dropped
through an `fts5vocab` view and at most 32 terms survive. The window is
ordered by BM25 before the `LIMIT`, an exact name or title match is moved
first, and `rankEntities` scores relevance by BM25 position (0.30), recency
(0.25), frequency (0.18), confidence (0.17) and a Laplace-smoothed
recall-impact ratio (0.10).

**Recall is scoped by default.** With no `project`, `tag` or `cross_project`,
the MCP tool binds the project from `MEMESH_PROJECT_ROOT` or the client's
workspace roots and refuses when a set root cannot be resolved
(`src/transports/mcp/handlers.ts:796-836`). The scope is that project, rows
with no project, global rows not marked untrusted, and from any project its
decisions, lessons and preferences that are trusted and not from a memory
folder (`src/core/project-scope.ts:68-86`). Another project's facts, commits,
conversations and handoffs stay out.

The session-start block has no query. It ranks each pool with the same scorer
and runs the trust filter after a wide fetch, because a cap before the filter
let one blocked class consume the window. The block sits in
`additionalContext` at session start, and after compaction, when SessionStart
fires again. The prompt hook adds up to two memories to a prompt and excludes
the current session's own conversation turns, task state, digests and the
evidence-layer types.

**Recall impact is measured, not assumed.** Injected lines carry `[mem:ID]`
handles, and the Stop hook matches cited handles in the transcript to
increment `recall_hits` or `recall_misses` (`src/storage/conflicts.ts`
comment on `trackAccess`). A memory the agent keeps ignoring sinks.

The failure modes are the ones keyword search has: a paraphrase with no shared
term misses. Conversation turns from other sessions of the same project are
prompt-recall candidates, so a long verbatim reply that shares the prompt's
rare words can take one of the two slots.

## 7. Write Mechanics

Explicit writes are synchronous: one immediate SQLite transaction, no model
call, retrievable by the next query. Conversation turns are written at
UserPromptSubmit and Stop with 3- and 10-second timeouts and are retrievable
by the next prompt; a locked database queues the turn and the next hook
replays it. Work-package proposals wait for a person indefinitely.

**Capture is total by default.** Every prompt and every assistant reply is
stored whole, with credential-shaped strings redacted on every write path and
a write refused when new text sits beside part of a private key. The project's
documented rule is that saving is on unless the user asks for something to be
removed, after which the agent calls `forget`.

**Dedup is by name and by exact observation text.** Re-remembering a name
appends only observations not already stored, except for the lesson family,
whose ordered `Error:`/`Fix:` blocks may repeat. The `note` form derives the
name from the text, so the same note twice is one memory.

**Conflicts are declared, never inferred.** `contradicts` must be written by a
caller; nothing compares content.

**Filtering is for credentials, control characters and quoted agent
messages.** Nothing screens a claim for truth or for injected instructions on
the MCP path. Injected blocks are fenced as untrusted background data and
stripped of control and bidi characters.

### Operational cost

- Write: synchronous and local; no extraction step exists.
- Background: a daily confidence decay on open, and at session start a daily
  weekly-noise compression and an archive of unused auto-captured commits. No
  pass rewrites the store wholesale.
- Read: bounded. The session-start block is capped at 8,000 UTF-8 bytes, a
  prompt injection at 4 KiB, and recall at 32 KB. The session-start block sits
  ahead of the conversation; the prompt injection rides with each user turn,
  after any cached prefix.

## 8. Agent Integration

Claude Code gets the most: the plugin registers nine hook scripts in
`hooks/hooks.json`, the MCP server, a `/memesh` skill and a memory-editing
pane. SessionStart injects the block and surfaces waiting messages;
UserPromptSubmit stores the prompt and adds matching memories; PreToolUse on
Edit and Write injects file-relevant memories and evaluates lesson guards;
PreToolUse on Bash evaluates guards; PostToolUse records commits; Stop stores
the reply, ingests the memory folder, counts citations and holds the turn for
waiting agent messages. The Codex plugin registers its own hook set.

The MCP surface has twelve tools: `work_package`, `remember`, `recall`,
`forget`, `export`, `import`, `learn`, `task_state`, `briefing`,
`user_patterns`, `improvement` and `message`
(`src/transports/mcp/handlers.ts:116-475`). The agent is told saving is on by
default and is expected to call `remember` for decisions and preferences and
`learn` for lessons.

Adapting it to another agent means calling `briefing` at session start and
`remember`/`recall` explicitly, with `MEMESH_PROJECT_ROOT` set so recall and
writes bind a project.

## 9. Reliability, Safety, and Trust

**The auto-injection gate has one owner and four callers.** `isAutoInjectable`
is a leaf module the hooks import through a generated copy, so the
session-start hook, the briefing tool, the prompt hook and the pre-edit hook
cannot diverge on what reaches a model unasked. It fails closed on unparseable
metadata, which a committed case pins (`tests/core/briefing.test.ts:766-780`).

**Captured conversation passes the gate by default.** A conversation turn
carries no trust marker, and the gate reads absence as allowed. The last
assistant reply of each recent session leads the next session's block, and
other sessions' turns are prompt-recall candidates. Text a tool returned and
the assistant repeated therefore reaches later sessions as project memory,
fenced as untrusted data but unasked. Agent-message bodies are stripped first;
other quoted text is not.

**Declared and unwired, three times.** `applyGuardProposal` writes
`metadata.guard` on a lesson, which `guard-check.js` and `pre-edit-recall.js`
evaluate, and `applyRelationProposal` creates relations; the three `INSERT
INTO dream_proposals` statements write digest and product-improvement kinds
only. `valid_from` and `valid_until` have no writer. The forgotten-observation
hash has a writer and two consumers, all keyed to an entity name pattern that
no code at this pin produces.

**Concurrency is taken seriously.** Hook processes, the MCP server, the HTTP
server and the CLI share the file. Writes take immediate transactions, a
locked conversation write is queued and replayed, migrations back off, and
read-only opens stay readers.

**Entity deletion is soft; observation deletion is not.** `forget` on a name
archives, and the text stays in the row and in exports. `forget` with an
`observation` deletes that row outright. `replace` and `import --merge
overwrite` keep the prior version in `replaced_history`.

**The loopback API has no authentication**, by stated design: process-owner
semantics are the boundary, and a Host and same-site check blocks browser pages
and DNS rebinding (`src/transports/http/server.ts:408-460`). Any local process,
including an agent's shell, can call every route.

Capability marks:

- `trust_state` — awarded. Two values plus an import source, filtering every
  unasked read, and a write path that does not promote. The limits are the
  marker-less conversation capture above and explicit recall, which returns
  an untrusted row of the bound project when asked.
- `scope_enforced` — awarded on the automatic read paths and on default
  recall, each of which applies the project tag as a predicate. The default
  recall scope deliberately includes other projects' trusted decisions,
  lessons and preferences, and `cross_project` lifts it.
- `human_review` — awarded on the `work_package` queue: the producing agent
  holds `prepare`, `submit` and `defer`, and the accept and reject verbs are on
  the CLI and the loopback HTTP routes only. Neither checks the actor, so an
  agent with a shell can reach them. The `improvement` tool's receipt names the
  accept command to the agent that staged the proposal
  (`src/core/product-improvements.ts:156-176`), so that channel fails the test
  on its own. `remember` bypasses the queue entirely.
- `negative_eval` — awarded; evidence in section 10.
- `tombstone` — withheld. The forgotten-observation hash is value-keyed and
  consulted, and it covers only `session-insight` entities named
  `session-<id>-files`, `-fixes` or `-summary`, which nothing in the tree
  creates. A forgotten conversation turn or decision is archived, keyed on the
  record, and a plain `remember` reactivates it.
- `bitemporal` — withheld. The columns exist and nothing writes them.
- `audit_log` — withheld. Memory mutations leave no event record.
  `replaced_history` keeps up to 20 prior versions on the row and drops the
  oldest; `dream_proposals` keeps reviewed proposals with `reviewed_at` and a
  reason; the auto-archive run record keeps the first 100 ids; the message
  store's `events` table records messages, not memories.

## 10. Tests, Evals, and Benchmarks

I installed, built and ran nothing from the tree. I read the tests and the
committed result files at the pin, and recomputed the LongMemEval mode A
metrics from the committed per-question JSON with a Python script of my own.

**The negative cases.** `closes the block with the durable-memory index`
(`tests/core/briefing.test.ts:681-738`) seeds the project's memories plus
another project's decision, a global, an archived row and a commit, asserts
three own lines are in the index at level `full`, then asserts the other four
are not. `tests/core/recall-project-scope.test.ts:35-63` asserts exact result
lists for explicit recall: project A gets its fact and the global one, never
B's fact, and B gets the mirror image. `:111-119` asserts B's untrusted and
memory-folder decisions stay out of A's recall while B's trusted decision is
returned. Exact-list equality means an empty result fails.

**The trust cases.** `tests/cli/remember-onto-imported-memory.test.ts:82-109`
imports a bundle through the built CLI, appends to it with `remember`, and
asserts the foreign sentence is absent from the real SessionStart hook,
`memesh briefing` at level `full` and the prompt-recall hook; its control case
asserts the same three surfaces show a trusted memory, so the absence can
fail. It runs against the committed `dist/`. `excludes what the
auto-injection gate blocks` (`tests/core/briefing.test.ts:782-799`) asserts an
imported memory is absent from the briefing beside a present decision, and
that `recall` with `cross_project` returns it.
`tests/core/remember-trust-washing.test.ts:28-40` pins the no-promotion rule
at the function level.

**The prompt hook.** `tests/hooks/prompt-recall.test.ts:427-430` and
`:493-507` assert an empty output for another project's memory and for
untrusted or imported ones. Each assertion is on an empty string; the positive
control for the same prompt is a separate case (`:110-125`).

**Harnesses around the suite.** `scripts/audit/memory-invariants.mjs` runs
read-only SQL invariants against a real graph. A monthly workflow
(`.github/workflows/mutation-audit.yml`) runs sampled mutation testing.

**LongMemEval.** `benchmarks/longmemeval/` commits the runner, methodology and
nine per-question result files, and `RESULTS.md` labels them a historical
measurement of v4.2.11 that does not measure the current release. I
recomputed `results/mode-A-2026-07-31T04-52-22.json`: R@5 95.60% from the
ranked session ids over 500 questions, R@10 97.80% and MRR 0.8929 from the
per-question fields, matching `RESULTS.md`. The task is session retrieval
from a haystack of about 50 sessions, so only relevance does any work.
`RESULTS.md` attributes its Zep and Mem0 baselines to the LongMemEval paper
([arXiv:2410.10813](https://arxiv.org/abs/2410.10813)); this reading did not
check that paper for them.

**Not covered.** No case asserts a captured assistant reply is kept out of any
surface, and no case exercises the forgotten-observation hash against a
writer that runs at this pin. No paper describes the system.

## 11. For Your Own Build

### Steal

- **One predicate for "may this be injected unasked", owned once and imported
  by every automatic path**, failing closed on metadata it cannot parse.
  Explicit recall is a different question and can stay open.
- **Make trust survive writes.** A write that did not decide trust must leave
  the stored marker alone; only an explicit, out-of-band decision promotes.
- **Test the absence end to end with a control.** Import, append, then assert
  the sentence is missing from every injecting surface, beside a case proving
  those surfaces show a trusted memory.
- **Strip another agent's message body before storing a turn as user speech.**
  A message relayed into a session is not something the person said.
- **Stage agent consolidations as proposals the agent cannot apply**, with the
  sources retained beside the digest for the reviewer.
- **Measure whether injected memories are used.** Citation handles in the
  injected block and a Stop-time match against the transcript turn ranking
  into feedback.

### Avoid

- **Absence of a marker read as trust.** A capture path that writes no marker
  inherits the gate's default, and verbatim capture of model output is the
  path that most needs one.
- **A tombstone keyed to a producer.** A rejection record scoped to entity
  names one writer produced outlives that writer and protects nothing.
- **Appliers with no producer.** Guard and relation proposals keep an accept
  path and a PreToolUse evaluator alive for rows nothing creates.
- **A review receipt that tells the producer how to approve.** Put the accept
  command in the reviewer's surface, not in the agent's tool result.

### Fit

This suits a developer running Claude Code or Codex on one machine who wants
every exchange kept and decisions, lessons and preferences carried between
sessions, projects and tools, with no service to run and no model bill. The
single-file store and FTS-only recall keep behaviour predictable and
inspectable by hand. The cost is surface and churn: a 51,000-line TypeScript
core plus hooks, a messaging router, a cross-machine network and an
auto-updater that installs major versions by default. Teams needing per-user
isolation, semantic recall, an event history of memory changes, or a store
that keeps only what someone chose to keep will not find them here.

## 12. Open Questions

- Is the absence of a trust marker on captured assistant replies intended,
  given that the briefing's handoff section injects them verbatim?
- Do databases in the field hold guard proposals or active guards from the
  retired proposer, and does anything plan to produce them again?
- Is the forgotten-observation hash meant to extend to conversation turns, or
  to be retired with the snapshots it was written for?
- Do the Zep and Mem0 figures in `RESULTS.md` measure the same
  session-retrieval R@5 as MeMesh's own row?

## Appendix: File Index

- **Schema and storage:** `src/storage/schema.ts`, `src/db.ts`,
  `src/storage/fts-index.ts`, `src/storage/entity-write.ts`,
  `src/storage/memory-mutation.ts`, `src/storage/conflicts.ts`.
- **Write path:** `src/core/operations.ts`, `src/knowledge-graph.ts`,
  `src/core/note-ingest.ts`, `src/core/serializer.ts`,
  `src/core/export-signature.ts`, `src/core/native-memory-editor.ts`,
  `src/core/delegation.ts`.
- **Hooks:** `hooks/hooks.json`, `hooks/native-memory.js`,
  `scripts/hooks/_shared.js`, `scripts/hooks/session-start.js`,
  `scripts/hooks/session-summary.js`, `scripts/hooks/user-prompt-intent.js`,
  `scripts/hooks/prompt-recall.js`, `scripts/hooks/pre-edit-recall.js`,
  `scripts/hooks/_stop-notes.js`, `scripts/hooks/post-commit.js`.
- **Retrieval and assembly:** `src/core/scoring.ts`, `src/core/briefing.ts`,
  `src/core/briefing-pools.ts`, `src/core/project-scope.ts`,
  `src/core/prompt-recall.ts`, `src/core/recent-index.ts`,
  `src/core/work-topology.ts`, `src/core/recall-agent-view.ts`.
- **Review:** `src/core/dreamer.ts`, `src/core/product-improvements.ts`,
  `src/core/guards.ts`.
- **Background:** `src/core/lifecycle.ts`.
- **Transports:** `src/transports/mcp/handlers.ts`,
  `src/transports/mcp/project-context.ts`, `src/transports/cli/cli.ts`,
  `src/transports/http/server.ts`.
- **Tests and evals:** `tests/core/briefing.test.ts`,
  `tests/core/recall-project-scope.test.ts`,
  `tests/cli/remember-onto-imported-memory.test.ts`,
  `tests/core/remember-trust-washing.test.ts`,
  `tests/hooks/prompt-recall.test.ts`, `tests/mcp-work-package-runtime.test.ts`,
  `scripts/audit/memory-invariants.mjs`, `benchmarks/longmemeval/`.

### Recorded searches

Checked against the checkout at the pinned revision.

- `git grep -n -E 'valid_from|valid_until' -- src scripts/hooks ':!scripts/hooks/_generated'` — the two `addColumn` lines at `schema.ts:253-254`, the column list at `schema.ts:134`, and comments in `scoring.ts:9-10` and `types.ts:115`, `:493`; no writer or reader.
- `git grep -n -E 'INSERT INTO dream_proposals' -- src scripts ':!scripts/hooks/_generated'` — `dreamer.ts:194` (calendar digest), `dreamer.ts:344` (transcript digest), `product-improvements.ts:291`; no guard or relation kind.
- `git grep -n -E 'applyProposal\(|rejectProposal\(' -- src scripts extensions ':!scripts/hooks/_generated'` — `cli.ts:2819`, `:2849`, `server.ts:1212`, `:1244`, plus the definitions and one internal reject at `dreamer.ts:954`.
- `git grep -n -E "^    name: '[a-z_]+'" -- src/transports/mcp/handlers.ts` — twelve tools; none accepts or rejects a proposal.
- `git grep -n -E 'trustOverride|trust' -- src/transports/schemas.ts` — no match, so no `remember` schema carries a trust field; the same pattern matches fifteen lines in `src/core/operations.ts`.
- `git grep -n -E 'isAutoInjectable|isTrustedForAutoContext' -- src scripts/hooks ':!scripts/hooks/_generated'` — the leaf, the hook wrapper, `briefing-index.ts`, `briefing-pools.ts`, `prompt-recall.ts`, `pre-edit-recall.js`, and comments in `db.ts` and `lesson-engine.ts`; not `operations.ts` or `knowledge-graph.ts`, so explicit recall is ungated by the marker.
- `git grep -n -E 'forgotten_observation_hashes' -- src scripts/hooks ':!scripts/hooks/_generated'` — writer `knowledge-graph.ts:1567-1570`; readers `knowledge-graph.ts:781-788` and `_shared.js:1963`; import validation in `serializer.ts`.
- `git grep -n -E "type: 'session-insight'|'session-insight'," -- src scripts/hooks extensions ':!scripts/hooks/_generated'` — type lists in `analytics.ts`, `dreamer.ts`, `kg-backfill.ts`, `lifecycle.ts`, `work-topology.ts` and `SESSION_SNAPSHOT_TYPES` in `_shared.js`; no writer. The same command at `dd77d78ec061be4757e43c5a244de88a88a69649` also matches the producers `session-summary.js:473`, `:487`, `:509` and `session-insight.ts:223`, `:236`, `:249`.
- `git grep -n -E 'captureEntity\(' -- scripts/hooks src extensions ':!scripts/hooks/_generated'` — the definition, `post-commit.js:222` and `writeConversationLocked` at `_shared.js:843`.
- `git grep -n -E 'CREATE TABLE IF NOT EXISTS' -- src` — `dream_proposals`, the four memory tables, `memesh_metadata`, `hook_runs`, session alias tables, the network tables and the message store's `conversations`, `messages` and `events`; no memory event or audit table.
- `git grep -n -i -E 'arxiv|bibtex|@article|@misc|doi\.org' -- . ':!dist' ':!*package-lock.json'` — one hit, the baseline table in `benchmarks/longmemeval/RESULTS.md`; no `CITATION.cff`.

## History

**2026-12-16** — [`78f679ce9c47723d3b13e41941495e95a092ff42`](https://github.com/PCIRCLE-AI/memesh/commit/78f679ce9c47723d3b13e41941495e95a092ff42) — 275 commits on, through v4.13.2. `tombstone` withdrawn: v4.13.0 (29 November 2026) replaced the Stop hook's snapshot entities with verbatim conversation capture, so the forgotten-observation hash guards names nothing writes ([§9](#9-reliability-safety-and-trust)). Two criticisms were fixed upstream in v4.13.0 and are removed: a `remember` on an untrusted memory keeps it untrusted, and the session's own note folder is trusted. Explicit recall is scoped to the bound project by default, with committed must-not cases. The Web Dashboard and PreCompact hook are gone; a prompt-recall hook was added. Screened before reading: 4 auto-run surfaces (`.claude-plugin/`, its `plugin.json`, `hooks/`, `hooks/hooks.json`), 1 build-time execution point (npm `prepublishOnly`), none inside the cooldown, 1 floating surface with a lockfile; `AGENTS.md` and `CLAUDE.md` read as data.

**2026-09-28** — [`dd77d78ec061be4757e43c5a244de88a88a69649`](https://github.com/PCIRCLE-AI/memesh/commit/dd77d78ec061be4757e43c5a244de88a88a69649) — first reading, at the head of `main`, a commit dated 28 September 2026 (UTC). Five marks: `tombstone`, `trust_state`, `scope_enforced`, `human_review`, `negative_eval`. Screened before reading: 3 auto-run surfaces (`.claude-plugin/`, `hooks/`, `hooks/hooks.json`), 2 build-time execution points (npm `prepublishOnly` in two manifests), 5 dependency files inside the cooldown — every file in a depth-1 clone dates to the tip — and 3 floating surfaces; `AGENTS.md` and `CLAUDE.md` were read as data. No `filter=` in `.gitattributes`, no submodules. Read with `git grep` and `sed`; nothing installed, built or run. The agent-messaging subsystem is out of scope and only the memory layer is covered.
