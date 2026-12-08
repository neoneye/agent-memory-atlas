---
title: "Instar"
eyebrow: "Persistent Claude Code agents whose opt-in privacy mode gives each person a sandboxed memory folder"
description: "Persistent Claude Code agents over Telegram: a SQLite knowledge graph journaled to JSONL, and an opt-in mode that sandboxes each person's memory folder."
root: ../..
page_kind: system
source_name: "JKHeadley/instar"
source_url: https://github.com/JKHeadley/instar
archive_name: "JKHeadley--instar"
revision: 0bb3cc33d637bec43eed113400ec612b4b2ee9d7
revision_url: https://github.com/JKHeadley/instar/commit/0bb3cc33d637bec43eed113400ec612b4b2ee9d7
analyzed_at: 2026-12-08
licence: "MIT in LICENSE (copyright 2026 SageMind AI), agreeing with package.json and the three packages' manifests; no rider"
size: "1,154,471 lines of TypeScript in 3,282 files under src; the memory package src/memory is 12,610 lines in 22 files, and the privacy boundary sits in src/users and src/core/memorySessionPolicy.ts"
activity: "8,513 commits on main from 16 February to 8 December 2026 per the GitHub commits API; the contributors API puts EchoOfDawn (2,430), github-actions[bot] (2,288) and JKHeadley (1,808) first; version 1.3.2215"
tests: "6,421 *.test.ts files under tests, with vitest configurations for unit, integration, e2e, contract and push suites; none run for this report"
capabilities: "audit_log"
capability_evidence:
  audit_log: "the knowledge graph, state/semantic.db | src/memory/SemanticMemory.ts:853-867, :1042, :1146, :1188, :1231, :1500, :1896, :1919, :2115 | appendToJournal appends one JSON line per remember, rememberWithEvidence, addEvidence, connect, forget with its reason, verify and supersede to semantic.jsonl beside the database; appendFileSync is the file's only writer, and open replays it after corruption. Limits: decayAll's confidence rewrites and expiry deletions and deleteEntitiesByUser write no line, import records counts and not rows, a failed append is swallowed, no line names an actor, and replay reads five of the eight action names, so entities born through rememberWithEvidence do not survive a rebuild | tests/unit/semantic-memory-corruption-recovery.test.ts:153-176"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "Four kinds. A knowledge-graph entity (fact, person, project, tool, pattern, decision, lesson) with a confidence float, edges and optional evidence rows; every channel message per Telegram topic with a rolling LLM summary; episode digests and session syntheses as JSON files; and markdown the agent writes itself, .instar/MEMORY.md and Claude Code's auto-memory folder"
  storage: "state/semantic.db (SQLite, FTS5, optional sqlite-vec with all-MiniLM-L6-v2) beside an append-only state/semantic.jsonl; state/topic-memory.db rebuilt from channel JSONL logs; state/episodes; .instar/MEMORY.md and .instar/agent-memory; per-audience folders under ~/.instar/memory-scopes when privacy is on"
  retrieval: "FTS5 over the graph with stopwords dropped and an OR fallback when the AND query is empty, re-ranked by text match, confidence, access recency and verification recency, plus cosine similarity when vectors load; BFS over edges; the topic's last messages and summary at session start; a session-start hook that assembles 2,000 tokens from the graph and episodes"
  write: "Immediate and unreviewed: the agent curls POST /semantic/remember with the agent token, a background sentinel extracts entities from session activity with an LLM at confidence 0.7, and the decision journal, dispatch executor and evolution learnings write entities with evidence; the agent edits MEMORY.md as a file"
  update_delete: "forget deletes an entity and its edges and journals the id with a reason; supersede adds an edge and halves the old confidence; verify refreshes last_verified; decay on demand multiplies confidence by a half-life and deletes past expires_at; the GDPR erasure function has no caller"
  scoping: "One agent per install. Opt-in memory privacy gives a person's private chat or a shared place its own memory folder, sandboxed, and refuses that session every memory route; otherwise every session reads the whole store, and the userId filters on graph and topic reads are passed by no product caller"
  integration: "A server supervising real Claude Code or Codex processes in tmux, reached from Telegram, Slack, WhatsApp, iMessage and an app; bash hooks inject topic history, the working-memory assembly and the head of MEMORY.md at session start and after compaction; the agent uses the HTTP API with curl"
  background: "A session-activity sentinel digests running sessions with an LLM every 30 to 60 minutes and at session end, materialising entities into the graph; rolling topic summaries on session end; decay only when called"
  trust: "A confidence float that ranks and, with minConfidence, filters; supersession halves it; no state withholds a fact, nothing is reviewed before it is used, and the default write leaves the owner empty and the scope shared-project"
  strengths: "A privacy boundary drawn at what a session can reach rather than at what each store remembers to filter: per-audience folder, OS sandbox, a default-deny route list for the session token, hooks that branch on the scope; a mutation journal that rebuilds the graph after corruption, with the corrupt file quarantined and a marker left"
  risks: "Privacy is off unless the owner turns it on, and with it off every session reads every person's facts; the graph's own owner and scope columns are written by one route and read by none; the journal's replay drops evidence-born entities and supersession's confidence cut; first write wins on a name, so a later digest never updates a fact"
---

## 1. Executive Summary

Instar is a server that keeps Claude Code or Codex agents running for a person
over Telegram, Slack, WhatsApp, iMessage and its own app. It schedules jobs,
supervises sessions in tmux and gives them memory. The memory is layered: a
SQLite knowledge graph with FTS5 and optional vectors, every channel message
per topic with rolling summaries, LLM digests of session activity, and
markdown the agent writes. The notable part is the privacy boundary. When the
owner turns it on, a session serving one person or a shared group gets its own
memory folder under an OS sandbox and a token the server refuses on every
memory route. The weak part is that it is off by default, and the stores'
own per-user filters are written and never called.

The graph journals its writes, but not its decay, to an append-only JSONL
file, and rebuilds itself from that file after corruption. The rebuild reads
five of the eight action names the journal writes, so the rows created with
provenance are the ones a rebuild loses. Nothing a memory writer produces waits for a person.

## 2. Mental Model

**A memory is whatever a writer put in a store, believed at once.** There are
four stores and none holds a status. A graph entity carries a `confidence`
float, `last_verified` and an optional `expires_at`
(`src/memory/SemanticMemory.ts:875-891`). The float ranks every search and
filters one when a caller sets `minConfidence`. A topic message is a record of
what was said. A digest is an LLM's account of a stretch of session. A line
in `.instar/MEMORY.md` is the agent's own note.

**Facts enter from three directions.** The agent posts to `/semantic/remember`
with the agent token (`src/server/routes.ts:9214-9234`). The session-activity
sentinel asks an LLM for entities in each stretch of a session and remembers
them at confidence 0.7 (`src/monitoring/SessionActivitySentinel.ts:560-617`).
The decision journal, dispatch executor and evolution learnings write with
evidence rows naming their source (`src/memory/SemanticMemory.ts:1163-1196`).
None of the three sets `ownerId`, so an entity's owner is empty, and its scope
is the default `shared-project` (`:1034-1035`) unless the decision journal is
constructed with another (`src/core/DecisionJournal.ts:262-271`). The one writer that sets a private owner
is the Claude and ChatGPT history import (`src/server/routes.ts:3851-3855`).

**A fact stops counting in four ways.** `forget` deletes the row and its edges
(`src/memory/SemanticMemory.ts:1133-1147`). `supersede` adds a `supersedes`
edge and halves the old confidence (`:1905-1921`). `decayAll` multiplies
confidence by a half-life of 30 days, 90 for lessons, and deletes rows past
`expires_at`; nothing schedules it (`:1813-1876`). A decayed or superseded
fact still appears unless the caller filters on confidence. The sentinel
deduplicates by name, keeping the first entity's content
(`src/monitoring/SessionActivitySentinel.ts:575-591`): a later digest that
learns more about "Tom" attaches to the old row and changes nothing in it.

**Who sees a memory is decided by the place, when privacy is on.** A private
chat's audience is that person. A group's audience is everyone who reads it,
so even the owner's private memory stays out of a channel. Anything not
recognised resolves to `none`, which loads nothing
(`src/users/MemoryAudience.ts:20-32`, `:49-60`).

```mermaid
%% caption: every writer lands at once in one shared graph and its journal; the per-person boundary is a folder and a sandbox around the session, not a filter in the store
flowchart TD
  subgraph writers ["Writers, none reviewed"]
    direction TB
    w1["Agent curl<br/>POST /semantic/remember"]
    w2["Session sentinel<br/>LLM digest, conf 0.7"]
    w3["Decision journal,<br/>evolution learnings<br/>rememberWithEvidence"]
    w1 ~~~ w2 ~~~ w3
  end
  writers --> db["semantic.db<br/>owner empty,<br/>scope shared-project"]
  db --> jl["semantic.jsonl<br/>append-only journal"]
  jl --> rb["Corrupt on open:<br/>replay remember,<br/>connect, forget, verify"]
  rb -->|"evidence-born<br/>rows dropped"| db
  db --> who{"Session start:<br/>audience?"}
  who -->|"open, owner,<br/>system"| wm["working-memory hook<br/>search, no userId:<br/>whole store"]
  who -->|"person, place, none<br/>privacy on"| tok["mps_ token<br/>memory routes 403"]
  tok --> folder["autoMemoryDirectory<br/>memory-scopes/agent/<br/>person- or place-hash"]
  folder --> box["OS sandbox reads<br/>this folder only"]
```

## 3. Architecture

Instar is one Node.js server per agent, installed with `npx instar`, with a
CLI, a localhost HTTP API behind a bearer token, a dashboard and companion
apps. Each conversation runs as a real Claude Code or Codex process in tmux,
started with `--dangerously-skip-permissions` unless memory privacy rewrites
the launch (`src/core/memorySessionPolicy.ts:129-145`). State lives under the
agent's `.instar/` directory.

The memory package is `src/memory/`. `SemanticMemory` is the graph:
`entities`, `edges`, an external-content FTS5 table kept in sync by triggers,
and `entity_evidence` with `ON DELETE CASCADE`
(`src/memory/SemanticMemory.ts:871-966`). Vectors come from an ONNX
all-MiniLM-L6-v2 model loaded through Transformers.js and stored with
sqlite-vec; either failing leaves FTS5 alone
(`src/memory/EmbeddingProvider.ts:1-13`). `TopicMemory` holds every message
per topic in `state/topic-memory.db` with FTS5 and `topic_summaries`, rebuilt
from the channel JSONL logs (`src/memory/TopicMemory.ts:1-19`, `:519-577`).
`EpisodicMemory` writes digests as JSON files under `state/episodes/`.
`AgentOwnedMemory` links every login's Claude Code auto-memory folder to
`.instar/agent-memory`, so the agent keeps one auto-memory across
subscription logins (`src/core/AgentOwnedMemory.ts:1-21`).

The graph does not travel between machines. The state registry lists
`semantic.db`, `episodes` and `semantic.jsonl` as a derived cache with
transport `none` (`src/data/state-coherence-registry.json:1687-1708`).
Preferences, learnings and knowledge-base rows have replicated stores of
their own, which this report did not read.

### Deployment and ergonomics

Nothing beyond Node.js 20 and a signed-in Claude Code, Codex or Gemini CLI is
required. The graph and topic stores need `better-sqlite3`, installed by a
`postinstall` script that patches the native module. The embedding model
downloads on first use, about 80 MB, and its absence costs only the vector
arm. Memory privacy needs Claude Code's sandbox: on Ubuntu two packages and an
administrator step. Without it a scoped session refuses to start
(`src/core/SessionManager.ts:2203-2205`). The stores are inspectable: JSONL,
JSON and markdown beside the SQLite files.

## 4. Essential Implementation Paths

- **Capture.** `SemanticMemory.remember` inserts the row, journals it, and
  embeds in a promise nothing awaits (`src/memory/SemanticMemory.ts:999-1074`).
  `rememberWithEvidence` wraps insert and evidence in one transaction and
  journals a single consolidated line (`:1163-1196`), checking a per-producer
  kind allowlist and a narrowing-only privacy tier (`:1315-1381`).
- **Extraction.** `SessionActivitySentinel.materializeEntities` reuses an
  entity found by case-insensitive name and type, or remembers a new one, then
  connects relationships it can resolve by name
  (`src/monitoring/SessionActivitySentinel.ts:560-617`).
- **Retrieval.** `search` builds a strict AND query without stopwords and,
  only when that is empty, an OR query, and records which served
  (`src/memory/SemanticMemory.ts:139-152`, `:1557-1632`). `searchHybrid`
  runs KNN first and passes the similarities into `search`
  (`:1715-1752`).
- **Context assembly.** The session-start hook calls
  `/context/working-memory` with the agent token
  (`src/core/PostUpdateMigrator.ts:22382-22383`).
  `WorkingMemoryAssembler.searchAndMerge` searches the full query and up to
  five terms and boosts multi-term hits by 1.1
  (`src/memory/WorkingMemoryAssembler.ts:556-600`). A Telegram session's
  bootstrap carries `formatContextForSession(topicId, 50)`
  (`src/commands/server.ts:1818-1828`). Compaction recovery prints the first
  50 lines of `.instar/MEMORY.md` (`src/core/PostUpdateMigrator.ts:23628-23640`).
- **Correction.** `forget`, `verify`, `supersede` and `decayAll` above, over
  HTTP at `/semantic/forget/:id`, `/semantic/verify/:id`,
  `/semantic/supersede` and `/semantic/decay`
  (`src/server/routes.ts:9247-9362`).
- **Recovery.** `open` runs `integrity_check` and a probe read of every
  plain table, renames a corrupt file aside with a marker, and replays the
  journal up to 50 MB (`src/memory/SemanticMemory.ts:649-757`).
- **Privacy boundary.** `planMemorySession` computes place, audience and
  scope folder for every interactive spawn and writes the session's settings
  file (`src/core/SessionManager.ts:2192-2221`); `buildMemorySessionSettings`
  and `applyMemorySessionLaunch` turn that into Claude Code flags
  (`src/core/memorySessionPolicy.ts:57-90`, `:129-145`).

## 5. Memory Data Model

```text
state/semantic.db
  entities(id, type, name, content, confidence, created_at, last_verified,
           last_accessed, expires_at, source, source_session, tags, domain,
           owner_id, privacy_scope DEFAULT 'shared-project')
  edges(id, from_id, to_id, relation, weight, context, created_at)
  entity_evidence(evidence_id, entity_id, kind, source_id, path, line_start,
                  line_end, weight, confidence, privacy_tier, note, updated_at)
state/semantic.jsonl   {action, timestamp, ...} one line per journaled write
state/topic-memory.db
  messages(topic_id, message_id, text, from_user, user_id,
           privacy_scope DEFAULT 'private', channel_message_id, origin, ...)
  topic_summaries(topic_id, summary, purpose, last_message_id, updated_at)
~/.instar/memory-scopes/<agentId>/person-<16 hex> | place-<16 hex>
```

Provenance is a free-text `source` (`session:ABC`, `user:Justin`, `import:…`)
and, for three producers, typed evidence rows with file and line. Eleven
relation types include `supersedes`, `contradicts` and `verified_by`
(`src/server/routes.ts:9207-9210`); no code in `src/memory` reads the
`contradicts` relation. Time is `created_at`,
`last_verified` and `expires_at`: when the system recorded and last confirmed
a fact, not when it held. Messages carry a per-row privacy scope defaulting to
`private`, read only by the unused per-user queries.

## 6. Retrieval Mechanics

The score is `0.5·fts + 0.3·confidence + 0.1·access + 0.1·verified-recency`
without vectors, and `0.4·fts + 0.3·confidence + 0.1·access + 0.2·cosine`
with them; vector-only hits score from confidence, access and cosine
(`src/memory/SemanticMemory.ts:1636-1703`). The stopword list exists because,
per the comment, FTS5's implicit AND made recall of natural sentences return
nothing (`:103-122`). Strategy is recorded on every call, so a caller can tell
a semantic answer from a keyword one.

Injection is bounded. The working-memory assembly caps knowledge at 800
tokens, episodes 400, relationships 300 and 2,000 overall
(`src/memory/WorkingMemoryAssembler.ts:104-110`). The opt-in pre-prompt
recall caps at five entries and 1,200 characters behind a 2-second race
(`src/core/PromptBuildRecall.ts:49-58`). That recall prints `entry.description`
beside each name, and graph entities have no such field, so the block lists
names only (`:228`; `src/core/types.ts:9228-9273`). Its test supplies
`description` in a fake (`tests/unit/PromptBuildRecall.test.ts:85-86`). The
hook that posts to it is shipped as `.claude/hooks/instar/before-prompt-recall.js`
in this repository, for operators to copy; neither the scaffold nor the
migrator installs it.

No search, assembly or context route passes a user. `search` applies
`buildPrivacySqlFilter` only when `options.userId` is set
(`src/memory/SemanticMemory.ts:1597-1605`), and the HTTP routes, the
assembler and the recall call it without one (`src/server/routes.ts:9283`,
`:9300`, `:9410`; `src/memory/WorkingMemoryAssembler.ts:570`, `:581`;
`src/core/PromptBuildRecall.ts:160`). The privacy spec states the same:
*"There is also unused code for marking data private. Nothing calls it"*
(`docs/specs/memory-privacy.eli16.md:9`).

## 7. Write Mechanics

Graph writes are synchronous SQLite inserts on the request, then a journal
append; the embedding follows in an unawaited promise, so an entity is
searchable by keyword at once and by vector when the model returns. Sentinel
extraction runs in the background every 30 to 60 minutes and at session end,
so a conversational fact is in the graph within the hour, with failed digests
queued for retry. Rolling topic summaries are an LLM call on session end. No
pass rewrites the whole graph on a schedule; `decayAll` reads every row but
runs only when called.

Deduplication is by name for the sentinel and by `source` for migrations
(`src/memory/SemanticMemory.ts:1513-1544`). The agent's own route does
neither. Nothing checks a new fact against an old one. Correction-loop
preferences, when the owner enables them, are upserted by a dedupe key into
`.instar/preferences.json` and injected at session start with no review
(`src/core/PreferencesManager.ts:1-25`, `src/core/correctionLearningMode.ts:7-20`).

## 8. Agent Integration

The agent is told to write `.instar/MEMORY.md` as its primary memory and that
Claude Code's auto-memory is a bonus (`src/scaffold/templates.ts:371-377`),
and to search `/semantic/search` for past learnings
(`src/scaffold/conversationSearchGuidance.ts:7-8`). It reaches the graph with
curl and the agent token, which every unscoped session inherits as
`INSTAR_AUTH_TOKEN` (`src/core/PostUpdateMigrator.ts:22368-22373`). Compaction
is handled by a hook that re-injects working memory and the head of
`MEMORY.md`. The MCP package `packages/threadline-mcp` serves agent-to-agent
messaging and was not read past its specs.

## 9. Reliability, Safety, and Trust

**The privacy boundary is drawn around the session.** With `memoryPrivacy`
enabled on an agent several people reach, the place sets the audience
(`src/users/MemoryPrivacy.ts:427-443`), and a `person`, `place` or `none`
audience gets a folder named by a hash, created `0700` outside the agent home
(`:446-456`; `src/users/MemoryAudience.ts:220-241`). The session's settings
set that folder as `autoMemoryDirectory`, deny file tools on every top-level
entry of the agent home except `CLAUDE.md` and `.claude`, and run Bash in a
sandbox that denies reading the home, the agent home and the temp roots and
fails if unavailable (`src/core/memorySessionPolicy.ts:57-90`).

The session's token,
`mps_…`, is checked against a default-deny list with no memory or history
route on it (`src/server/middleware.ts:566-575`;
`src/server/memorySessionGuard.ts:1-11`, `:127-141`). The hooks withhold
`.instar/MEMORY.md` from such a session (`src/core/PostUpdateMigrator.ts:22288-22300`,
`:23628-23640`). An audience change drops the resume, so an old transcript
read by another audience does not come back (`src/users/MemoryPrivacy.ts:463-471`,
`src/core/SessionManager.ts:10273-10276`).

**That boundary is the near-miss for `scope_enforced`, and the mark is
withheld.** It is real, and against a `grep` over a shared file it is stronger
than a filter, but it is a physical partition: one folder per person or place,
with no key on a record and no predicate on a query. The token refusal is
authorisation. The key-based filters in `SemanticMemory` and `TopicMemory`
that would earn the mark have no product caller (§6), and the mode is off by
default.

**It is opt-in, and with it off nothing separates people.** `audienceFor`
returns `open` when disabled (`src/users/MemoryPrivacy.ts:440-443`), and the
migrator writes `enabled: false` into any existing config that lacks it
(`src/core/PostUpdateMigrator.ts:19771-19782`). A team share turns it on
(`src/server/AgentServer.ts:8937-8940`). On a one-person agent, private chats
stay `open` by design. In every unscoped session the graph, topic search and
`MEMORY.md` are one pool.

**The graph's privacy columns are a second, dormant boundary.** The import
route writes `privacyScope: 'private'` with the owner, and no read passes a
user, so the column changes no result; with privacy off on an agent several
people reach, an imported private fact is in every session's search.
`eraseUserData`, the GDPR erasure, has no caller in `src`, and
`deleteEntitiesByUser` writes no journal line, so a rebuild after it would
restore the rows (`src/users/GdprCommands.ts:94-122`;
`src/memory/SemanticMemory.ts:1444-1467`).

**The journal is a mutation record and an incomplete recovery source.** Every
remember, evidence write, connect, forget, verify and supersede appends a line
(`src/memory/SemanticMemory.ts:853-867`), and `appendFileSync` is its only
writer. Replay handles `remember`, `connect`, `forget`, `verify` and
`supersede`, the last as a no-op on the stated grounds that the confidence
update is replayed from its own entry (`:2167-2213`). No such entry exists:
`supersede` writes the halved confidence only inside its own line
(`:1919`). `rememberWithEvidence`, `addEvidence` and `import` are not
replayed. A rebuild therefore restores superseded facts at full confidence
and loses every entity written with evidence, from the decision journal,
the dispatch executor and evolution learnings. Decay and expiry write
nothing, so a rebuild also restores expired rows. A failed append is
swallowed. This earns `audit_log` with those limits: the record of what
changed is there, and the rebuild that trusts it reads a subset.

**No memory waits for a person.** `human_review` is withheld. Every writer
lands its row at once, and the agent holds the forget, verify and supersede
verbs on the same token. The nearest surface is the topic-profile
confirmation, which applies only on an authenticated operator's exact *yes*
to a delivered message (`src/core/handleProfileProposalReply.ts:4-31`). It
governs a topic's framework, model and thinking mode, not memory, and its
queue is a process-memory `Map` with a five-minute TTL
(`src/core/ProfileProposalRequests.ts:31-38`). Evolution proposals move to
`approved` through `PATCH /evolution/proposals/:id` on the agent's own token
(`src/server/routes.ts:35214-35232`).

**Trust is a float.** `trust_state` is withheld: no column withholds a fact,
and `contradicts` edges change nothing at read time. `bitemporal` is
withheld: there is no valid-time field. `tombstone` is withheld: `forget`
journals an entity id, and `DeletionIntentLog` tombstones record keys for
replication, so nothing stops a later digest re-deriving a forgotten fact.

**The security model is stated plainly.** `SECURITY.md` says sessions run
with `--dangerously-skip-permissions` and that safety rests on hooks, an LLM
gate and a localhost API. An unscoped session holds the agent token and can
rewrite or delete any memory over HTTP.

## 10. Tests, Evals, and Benchmarks

The tree carries 6,421 test files. I ran none of them, and installed, built
and ran nothing. For memory, the relevant ones read as follows.

`tests/unit/semantic-memory.test.ts:452-476` stores a 0.2- and a 0.9-confidence
fact that both match "GraphQL" and requires `minConfidence: 0.5` to return
exactly the second. The result is populated and both HTTP search routes pass
`minConfidence` through, but it tests a threshold filter, an ordinary recall
test. `tests/integration/semantic-privacy.test.ts:98-145`
and `tests/unit/topic-memory-privacy.test.ts:240-258` assert, over populated
sets, that each user's context holds their own and shared items and not
another's private ones. They pin the per-user filters that §6 shows no product
path calls, so they assert nothing about a read path that runs. These are the
near-miss for `negative_eval`, and the mark is withheld.

`tests/e2e/semantic-memory-lifecycle.test.ts:741-781` forgets a fact over
HTTP and asserts the same query, which matched before, returns nothing. The
corruption suite seeds two `remember` calls, garbles the file and asserts both
come back (`tests/unit/semantic-memory-corruption-recovery.test.ts:153-176`);
no case replays a `rememberWithEvidence` line, which is where the replay gap
sits. The privacy spawn tests check the launch flags, the `mps_` token and the
settings file (`tests/integration/memory-privacy-spawn.test.ts:217-231`).

No paper is cited and no LongMemEval or LoCoMo harness or result is committed.
The README's *about 2,000 people* for Dawn, the agent Instar grew from, is a
product claim with nothing in the tree behind it.

## 11. For Your Own Build

### Steal

- **Draw the privacy boundary around what a session can reach.** A
  per-audience memory folder, an OS sandbox on the session, and a separate
  default-deny token for the server close leaks a store-level filter misses,
  such as a `grep` over a shared file.
- **Let the place decide the audience, and fail closed.** A group's audience
  is its readers, so the owner's private memory stays out of a channel even
  when the owner asks there. An unrecognised place loads no memory.
- **Record which retrieval strategy served a query.** A keyword answer and a
  semantic one look alike; a field naming the strategy shows when the vector
  path stopped running.
- **Quarantine a corrupt database by renaming it and leave a marker file,**
  then rebuild from a journal.

### Avoid

- **A journal whose replay reads a subset of what the writer writes.** Derive
  the replay's action list from the writer's, or fail the rebuild on an
  unknown action instead of skipping it silently.
- **Ownership columns that one writer fills and no reader consults.** A
  `private` flag a search never filters on is a promise to the user that the
  next unscoped session breaks.
- **First write wins on a name.** Reusing an entity by name without merging
  its content means the graph never learns more about anything it has met.
- **A test fake carrying a field the real type lacks.** The recall block's
  test passes; production prints names only.

### Fit

This suits an owner running one long-lived agent for themselves or a small
team, who wants it reachable from a phone and remembering across sessions, and
who accepts an agent that runs with full permissions on their machine. The
memory is convenient rather than governed: facts are believed on arrival,
corrected by an agent that holds every verb, and kept apart per person only
once the owner opts in. Anyone serving several people should enable privacy
first and read §9 before trusting the graph's own columns. Anyone who needs
reviewed or correctable memory should start from the
[governed write gateway](../../patterns/governed-write-gateway/) pattern
instead.

## 12. Open Questions

- Is the replay's omission of `rememberWithEvidence`, `addEvidence` and
  `import` known, and is the `supersede` comment meant to describe a
  journal line that was later merged away?
- Will the graph's `owner_id` and the per-user topic queries be wired, or
  removed in favour of the folder boundary?
- Is `eraseUserData` meant to be reached from a channel command, and should it
  journal its deletions?
- What does a scoped session's Claude Code write into its auto-memory folder,
  and does anything ever consolidate those folders?
- Not read: `packages/threadline-core`, `threadline-mcp` and `witness`; the
  dashboard, console and site; the replicated stores for preferences,
  learnings and knowledge; `KnowledgeManager`; `EpisodicMemory` internals and
  the digest and summary prompts; most of `src/server/routes.ts` (54,157
  lines) and `src/core/SessionManager.ts` outside memory planning.

## Appendix: File Index

- **Storage and schema:** `src/memory/SemanticMemory.ts`,
  `src/memory/TopicMemory.ts`, `src/memory/EpisodicMemory.ts`,
  `src/memory/VectorSearch.ts`, `src/memory/EmbeddingProvider.ts`,
  `src/core/AgentOwnedMemory.ts`, `src/data/state-coherence-registry.json`.
- **Write path:** `src/server/routes.ts` (`/semantic/*`, imported history),
  `src/monitoring/SessionActivitySentinel.ts`, `src/memory/MemoryMigrator.ts`,
  `src/core/PreferencesManager.ts`.
- **Retrieval and context:** `src/memory/WorkingMemoryAssembler.ts`,
  `src/core/PromptBuildRecall.ts`, `src/commands/server.ts`
  (`spawnSessionForTopic`), `src/core/PostUpdateMigrator.ts`
  (`getSessionStartHook`, `getCompactionRecovery`).
- **Privacy boundary:** `src/users/MemoryAudience.ts`,
  `src/users/MemoryPrivacy.ts`, `src/core/memorySessionPolicy.ts`,
  `src/core/SessionManager.ts` (`planMemorySession`),
  `src/server/memorySessionGuard.ts`, `src/server/middleware.ts`,
  `src/users/GdprCommands.ts`.
- **Tests:** `tests/unit/semantic-memory.test.ts`,
  `tests/integration/semantic-privacy.test.ts`,
  `tests/unit/topic-memory-privacy.test.ts`,
  `tests/unit/semantic-memory-corruption-recovery.test.ts`,
  `tests/e2e/semantic-memory-lifecycle.test.ts`,
  `tests/integration/memory-privacy-spawn.test.ts`,
  `tests/e2e/memory-privacy-lifecycle.test.ts`,
  `tests/unit/PromptBuildRecall.test.ts`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E 'eraseUserData|exportUserData' -- src` — the two definitions in `src/users/GdprCommands.ts` only; control `git grep -c eraseUserData -- tests` — two test files.
- `git grep -n -E '(search|searchHybrid|getRelevantContext)\([^)]*userId' -- src` — `src/memory/SemanticMemory.ts:2343`, the pass-through inside `getRelevantContext`; control `git grep -n -E 'search\([^)]*minConfidence' -- src` matches `src/server/routes.ts:9283`.
- `git grep -n -E 'formatContextForUser|getRecentMessagesForUser' -- src` — definitions and one internal call in `src/memory/TopicMemory.ts`; no other caller.
- `grep -n 'appendToJournal(' src/memory/SemanticMemory.ts` — the definition and eight calls (`:1042`, `:1146`, `:1188`, `:1231`, `:1500`, `:1896`, `:1919`, `:2115`); none in `decayAll` or `deleteEntitiesByUser`.
- `grep -n -E "case '" src/memory/SemanticMemory.ts` — replay cases `remember`, `connect`, `forget`, `verify`, `supersede` at `:2168-2209`, plus the privacy-scope switch at `:2520-2527`.
- `grep -n -E 'jsonlPath' src/memory/SemanticMemory.ts | grep -E 'write|unlink|truncate|rename'` — no match; the journal's one write is `appendFileSync` at `:863`.
- `git grep -n -E 'decayAll\(|semantic/decay' -- src` — the CLI command and the HTTP route; no scheduled caller.
- `git grep -l 'derived-semantic-memory'` — `src/data/state-coherence-registry.json` only; its retention entry has no runtime reader.
- `git grep -l 'prompt-recall'` — the repository's `.claude/hooks/instar/before-prompt-recall.js`, docs, site, upgrades, tests, `src/core/PromptBuildRecall.ts` and `src/server/routes.ts`; nothing under `src/templates` or `src/scaffold`.
- `sed -n '9228,9274p' src/core/types.ts | grep -c description` — 0; `MemoryEntity` has no `description`.
- `git grep -n -i -E 'pending|approv|quarantin|review' -- src/memory src/knowledge src/core/PreferencesManager.ts src/core/AgentOwnedMemory.ts src/users/Memory*.ts` — `EpisodicMemory`'s queue of failed LLM digests, a deletion-intent import and comments; no review state on a memory.
- `git grep -n -i -E 'valid_from|validFrom|valid_at|invalid_at|valid_to' -- src/memory` — no match; control `git grep -c last_verified -- src/memory/SemanticMemory.ts` — 16.
- `git grep -l -i -E 'longmemeval|locomo'` — no match; control `git grep -l -i fts5 -- src/memory` matches.
- `git grep -n -i -E 'arxiv|bibtex|@article|@misc' -- README.md CITATION.cff docs/*.md` — no match, and no `CITATION.cff`; control `git grep -c -i citation -- docs/INSTAR-DESIGN-PRINCIPLES-AND-LESSONS.md` — 3.
- `git grep -n contradicts -- src/memory` — no match; control `git grep -n supersedes -- src/memory` matches `SemanticMemory.ts:1155`.

## History

**2026-12-08** — [`0bb3cc33d637bec43eed113400ec612b4b2ee9d7`](https://github.com/JKHeadley/instar/commit/0bb3cc33d637bec43eed113400ec612b4b2ee9d7) — first report, at the head of `main` (a monitoring commit, #4427, dated 8 December 2026). One mark: `audit_log` on the graph's journal with its replay gaps. `scope_enforced` is withheld because the opt-in privacy boundary is a folder per audience, a physical partition, and `negative_eval` because the populated exclusion cases test a threshold filter or per-user filters no product path calls ([section 9](#9-reliability-safety-and-trust), [section 10](#10-tests-evals-and-benchmarks)). Screened before reading, from a clone of depth 200: three `.claude/hooks` entries, `.claude/settings.json` and `settings.local.json` hooks launching `npx`, and `.mcp.json` starting MCP servers through `npx`; `postinstall`, `prepare` and `prepublishOnly` scripts; `package.json` and `package-lock.json` inside the cooldown. Read with `git grep` and `sed`; nothing installed, built or run. Commit counts are from the GitHub API.
