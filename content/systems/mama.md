---
title: "MAMA"
eyebrow: "Append-only judgment records under a local owner agent"
description: "A local work agent and Claude Code memory on one SQLite engine, where every belief change is an appended judgment with a scoped event."
root: ../..
page_kind: system
source_name: "jungjaehoon-lifegamez/MAMA"
source_url: https://github.com/jungjaehoon-lifegamez/MAMA
archive_name: "jungjaehoon-lifegamez--MAMA"
revision: 84c126e3fbe4ec5490b2002978959f2085c9fd6c
revision_url: https://github.com/jungjaehoon-lifegamez/MAMA/commit/84c126e3fbe4ec5490b2002978959f2085c9fd6c
analyzed_at: 2026-12-16
licence: "MIT"
size: "126,134 lines of TypeScript and JavaScript outside tests and the viewer UI; the shared engine's source, mama-core/src, is 50,474 of them"
activity: "1,718 commits on main by 8 contributors, 21 November 2025 – 26 November 2026"
tests: "about 3,800 Vitest cases in 427 files (124,126 lines)"
capabilities: "trust_state, bitemporal, scope_enforced, audit_log, negative_eval"
capability_evidence:
  trust_state: "decisions.status, dropped from every recall arm, from the owner session-start read and from the plugin's SessionStart read | packages/mama-core/src/knowledge/search.ts:14 (RECALL_EXCLUDED_STATUSES); packages/mama-core/src/memory/api.ts:1169 and :1191 (vector arm), :1358-1362 (FTS arm), :1476 (fusion), :1719-1737 (graph expansion); packages/standalone/src/runtime/owner-runtime.ts:996-1004; packages/mama-core/src/api/catalog.ts:1710-1786 (memory.retire, the producer) | `status` is CHECK-constrained to active, superseded, contradicted and stale. `memory.retire` appends an amendment that moves a record to stale or superseded with a required reason, and `memory.save` or the MCP `save` with `replaces` supersedes its target; recall drops the three non-active values on every arm and also drops the amendment records themselves | there is no candidate or pending state, so nothing waits; the MCP `search` tool's legacy fallback calls `vectorSearch` with no status list (api.ts:2894-2902); a replaced record's summary returns inside its successor's details as `[Replaced by this record]`"
  bitemporal: "event_datetime beside created_at on every judgment, written by memory.save and read by the graph timeline and as-of views | packages/mama-core/src/memory/api.ts:767, :803; packages/mama-core/src/knowledge/judgments.ts:741-742; packages/mama-core/src/knowledge/graph-query.ts:802-823, :825-868, :1612-1658 | `eventDateTime` on `memory.save` (and `event_date` on the MCP save) lands in `event_date`/`event_datetime`, separate from `created_at`. `graph.query` places a memory's timeline event at `event_datetime`, falling back to `created_at`, and windows it on `from_ms`, `to_ms` and `as_of_ms`; a memory node reports `recordedAt`, `appliesFrom`, an `appliesUntil` from its successor's `created_at`, and `not_yet_effective` when `appliesFrom` is after `as_of` | one event point rather than a validity interval; `appliesUntil` borrows the successor's record time; `stateAtSnapshot` reads the row's current status, so an as-of view dated before a supersession says `replaced`"
  scope_enforced: "memory_scope_bindings on the row, a bound read scope on every catalog memory read | packages/mama-core/db/migrations/018-create-memory-scope-bindings.sql; packages/mama-core/src/memory/api.ts:184-195 (scopeBoundRowsClause), :938-968 (boundReadScopesFor), :1175-1185, :1374-1380, :1747-1755; packages/mama-core/src/api/catalog.ts:1213-1218; packages/standalone/src/runtime/principal-access.ts:186-195 | every judgment binds to its admitted scopes in the write transaction; `memory.search` and the `memory.read:*` actions read through `boundReadScopesFor`, which refuses a scope outside the caller's grant and returns an empty page for an empty one, and recall drops unbound and foreign rows on the vector, FTS, lexical-fallback and graph-expansion arms and on the attached predecessor text. A member's records bind to its own `user` scope and its grants add read partitions | the tier is the action catalog MAMA OS uses; the public MCP server's scopes are an optional model argument documented as 'Omit for global search', and the plugin's SessionStart read has no scope predicate"
  audit_log: "memory_events, one row per judgment append in the same transaction, deleted only by a member's erasure | packages/mama-core/db/migrations/019-create-memory-events.sql; packages/mama-core/src/memory/event-store.ts:35-65; packages/mama-core/src/knowledge/judgments.ts:994-1004; packages/mama-core/src/identity/principal-records.ts:587 | every decisions mutation outside migrations and erasure runs inside `appendJudgmentOnAdapter` (saves, `replaces`, status and outcome amendments, record identity), and that function inserts a `memory_events` row carrying `event_type`, `actor`, `memory_id`, scopes, evidence refs and reason before committing; the appended record's payload keeps the overwritten column values as `replacedValues` | append-only by convention, not by trigger; `records.erase` deletes the events of a member's exclusively personal records and leaves a `principal_erasure_receipts` row with counts only; the event names the new record, so a retirement reaches the retired memory through the `amends` link"
  negative_eval: "a stale and a superseded row absent from a vector search that returns the active row; a project-B predecessor absent from a project-A recall that returns its successor; a retirement absent from default recall and present with history; an erased record absent from recall that returned it before erasure | packages/mama-core/tests/unit/vector-search-status-filter.test.ts:64-85; packages/mama-core/tests/memory/recall-honest-history.test.ts:71-92, :94-121; packages/mama-core/tests/identity/principal-records.test.ts:966-989; packages/mama-core/tests/memory/scope-read-filter.test.ts:93-108 | each case seeds the material that must stay out beside material that must come back and asserts both; the history and erasure cases run `recallMemory` itself | the status case exercises the adapter's vector arm directly; CI runs core with MAMA_FORCE_TIER_3=true (.github/workflows/ci.yml:94-97), which switches the embedding model off, so recall cases there exercise the lexical arm unless they pass an embedder"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A judgment row in the decisions table: topic, kind (decision, preference, constraint, lesson, fact, task, schedule, workflow), summary, details, confidence, status, event date, provenance columns and a JSON payload; guidance kinds carry an applies-when line and workflows ordered steps"
  storage: "One SQLite database per product via node:sqlite, with FTS5 word and trigram indexes, an in-process cosine cache over 1024-dimension e5-large embeddings, and scope-binding, event, receipt, edge and erasure-receipt tables beside it"
  retrieval: "memory.search fuses FTS5 BM25 and vector hits by reciprocal rank with a topic-affinity rescore and optional graph expansion over stated links, dropping non-active statuses and amendment records. The owner session carries the owner policy file, the newest ten active records at start and up to three lessons per turn"
  write: "Explicit: the agent calls memory.save through the action catalog or the MCP save tool. Each save is one command with an idempotent id and one transaction; raw messages and files are stored separately as immutable observations, with no model extraction"
  update_delete: "Append-only for beliefs. replaces supersedes named records, memory.retire appends a stale or superseded amendment with a reason, outcomes append amendments. A member's records.erase deletes or wipes the records bound only to that member, with their events, and keeps a receipt of counts"
  scoping: "Rows bound to global, user, channel or project scopes; owner records bind to the owner's scopes and each member's to its own user scope, with grants adding read partitions. Catalog reads fail closed on an empty grant; the MCP dev-memory surface leaves scopes optional and unscoped by default"
  integration: "MAMA OS runs a Claude or Codex CLI session per person, fed by a durable mailbox from Telegram and source connectors; the Claude Code plugin adds a SessionStart hook and a stdio MCP server"
  background: "No memory consolidation or decay. Connector polling and scheduled reports run in the daemon; no background job rewrites stored judgments"
  trust: "A status column that recall filters; owner rules replaced or retired only from owner-chat turns; provenance stamped from host-attested session facts; untrusted source content wrapped as evidence. No candidate state and no review queue"
  strengths: "Every write is one idempotent command with a receipt and an event row in one transaction; the read bound fails closed; caller-supplied provenance is stripped; secret-shaped input is refused on every recallable write; a member can erase its personal records with a receipt"
  risks: "The agent saves guidance and retires its own learned rules with no person approving either; the dev-memory surface is unscoped by default, its SessionStart read spans every project, and its search fallback passes no status list; MCP user approval is the model's own flag"
---

## 1. Executive Summary

MAMA is two products on one engine. **MAMA OS** is a local daemon that runs a
Claude or Codex CLI session for an owner, and one per registered team member,
fed by Telegram and by connectors such as Slack, Gmail and Trello. It keeps
originals, work items and each person's corrections in SQLite. A **Claude Code
plugin** with an MCP server gives coding sessions a decision memory. Both write
through **mama-core**, whose memory unit is a *judgment*: a row the agent
authors, never edited in place, only superseded or retired by a later appended
record.

What is notable is the write discipline. Every memory mutation outside
migrations and erasure runs through one function, `appendJudgmentOnAdapter`. It
binds scopes, writes an event row and stores an idempotent receipt in one
transaction (`packages/mama-core/src/knowledge/judgments.ts:645-1040`). Reads
through the action catalog are bounded by the caller's grant and fail closed on
an empty one.

What is weak is the Claude Code tier and the absence of any person between the
agent and a belief. The MCP surface is unscoped unless the model passes a
scope, its session-start hook reads across every project, and the model sets
its own `stated_by_user` flag. In MAMA OS the agent saves guidance and retires
its own learned rules from any turn.

This report covers the memory tier: the `decisions` table, its scope bindings,
events, amendments and erasure, and the two products' read paths into it. The
work ledger (commitments), raw observations and the wiki are read only where
they touch memory.

Five marks: `trust_state`, `bitemporal`, `scope_enforced`, `audit_log` and
`negative_eval`. Section 9 names the two withheld and the tier each awarded mark
rests on.

## 2. Mental Model

A memory is a judgment the agent writes. It becomes a belief the moment
`memory.save` commits: the row lands `active` unless the caller names another
status, and no candidate state or extraction step sits between the call and the
belief. Raw conversations and connector messages are not memories. They are
immutable observations, and `ingestConversation` refuses an `extract` option
rather than inferring judgments from them
(`packages/mama-core/src/memory/api.ts:1963-1968`).

**A judgment stops being believed in three ways, and none deletes it.** A later
save naming it in `replaces` sets its `status` to `superseded` and its
`superseded_by` to the new id (`judgments.ts:793-801`). `memory.retire` appends
an amendment record carrying a required reason and moves the target to `stale`
or `superseded` (`api.ts:990-1061`). A caller may also save a row directly as
`stale` or `contradicted`, because `status` is a field of `memory.save`'s input
schema (`packages/mama-core/src/api/catalog.ts:683-687`). Nothing in the tree
writes `contradicted` any other way.

**The amendment is itself a judgment, kept out of belief.** Retiring `X` inserts
a row of kind `fact`, status `active`, topic `judgment/X`, summary *"Status
'stale' applied to X: reason"*, a payload `{amended: X}` and an `amends` link to
`X` (`api.ts:1024-1060`). Default recall and the session-start reads drop every
row whose payload names `amended`; history reads return them (`api.ts:1629-1641`).

**Whose word a rule is decides who may change it.** A lesson, preference,
constraint or workflow saved in an owner-chat turn is an *owner rule*: its
command binding names the owner principal and its host-stamped
`source_message_ref` matches `^(telegram|discord|slack):x:y$`. Replacing or
retiring one is refused unless the current turn is an owner-chat turn
(`packages/standalone/src/runtime/owner-authority.ts:102-140`, `:248-257`).
Rules saved in any other turn are *learned* and any turn may change them.
Standing rules live in a separate owner-policy file, which only an owner-chat
turn may rewrite.

**A member's personal records can be destroyed.** `records.erase` deletes, or
wipes to an `erased_at` shell where something else cites them, every record
bound only to that member's `user` scope (section 7).

```mermaid
%% caption: how a MAMA judgment becomes a belief, the ways it stops being one, and the one path that removes it
flowchart TD
    subgraph W["agent write verbs"]
      direction TB
      S["memory.save<br/>status defaults to active"]
      R["memory.retire<br/>stale or superseded,<br/>reason required"]
      S ~~~ R
    end
    W --> G{"owner-rule guard:<br/>names an owner rule<br/>outside owner chat?"}
    G -- "yes" --> DEN["denied"]
    G -- "no" --> TX["one transaction:<br/>row, scope bindings,<br/>memory_events row, receipt"]
    TX --> ACT["active judgment"]
    TX --> OLD["target superseded<br/>or stale, kept"]
    TX --> AM["amendment row,<br/>payload amended"]
    ACT --> Q1{"memory.search:<br/>scope bound,<br/>non-active statuses and<br/>amendments dropped"}
    OLD -. "summary attached to<br/>successor in reader scopes" .-> Q1
    AM -. "history reads only" .-> Q1
    Q1 ~~~ ER["records.erase<br/>member, two turns"]
    ER --> GONE["personal rows deleted<br/>or wiped, events deleted,<br/>receipt of counts kept"]
```

## 3. Architecture

Four packages in a pnpm workspace. `mama-core` holds storage, migrations,
records, recall, embeddings, the action catalog, dispatch and principal
erasure. `standalone` (MAMA OS) is the daemon: connectors, messenger gateways,
the per-person runtimes, approvals, a wiki writer and a viewer on
`127.0.0.1:3847`. `mcp-server` exposes development memory over stdio.
`claude-code-plugin` ships a SessionStart hook and slash commands and starts
that MCP server with `npx -y @jungjaehoon/mama-server@2.6.5`. The two products
do not share a daemon or a default database (`docs/explanation/architecture.md`).

**Persistence is one SQLite file per product**, opened through `node:sqlite`,
with numbered migrations up to `107-checkpoint-conversation-column.sql`. The
development database defaults to `~/.claude/mama-memory.db`
(`packages/mcp-server/src/server.js:43-51`). Judgments live in `decisions`,
beside `memory_scopes`, `memory_scope_bindings`, `memory_events`,
`command_bindings`, `judgment_commands`, `decision_edges` and
`principal_erasure_receipts`. FTS5 word and trigram tables index them
(`100-decision-trigram-index.sql`). Embeddings are 1024-dimension
`Xenova/multilingual-e5-large` vectors computed in process and searched by
brute-force cosine over an in-memory cache
(`packages/mama-core/src/db-adapter/node-sqlite-adapter.ts:767-815`).

**Each person's agent is a CLI subprocess.** MAMA OS keeps a common session for
the owner and a DM session per member. Owner messages, connector deltas,
scheduled reports and native events reach it through a durable mailbox, and it
acts only through registered actions dispatched back to the daemon. Nothing runs
in the background over memory: no consolidation, decay or re-extraction.

### Deployment and ergonomics

MAMA OS needs a Mac or Ubuntu 24.04, a logged-in `claude` or `codex` CLI and a
Telegram bot. A release's `install.sh` installs its own Node.js and MAMA OS
(`README.md`). The first embedding downloads the e5-large model, about 560 MB
by the changelog's figure. No API key is needed to store anything; the agent's
model calls go through the CLI login. The store is SQLite and readable by hand,
and the viewer serves read-only pages. A wrong memory is fixed by a superseding
save or a retirement, never an edit, so a hand repair is an appended record
like any other.

## 4. Essential Implementation Paths

**Write.** `memory.save` (`catalog.ts:983-1040`) → `saveJudgmentRecord`
(`api.ts:902-928`), which strips any caller `provenance` field and composes it
from host-attested session facts → `saveMemoryInternal` (`api.ts:755-860`) →
`appendJudgment` (`judgments.ts:1058`). The dispatcher first scans the input of
every `recallableWrite` action for secret-shaped material and refuses a match
(`packages/mama-core/src/api/dispatch.ts:165-185`). In MAMA OS both
`memory.save` and `memory.retire` are wrapped by `guardOwnerRules` and
`guardMemberSharedRecords` (`packages/standalone/src/runtime/action-surface.ts:396-411`).
The MCP `save` tool calls the facade `mama.save` → `saveInternal`
(`packages/mama-core/src/mama-api.ts:348-500`) → `saveLegacyMemory`, the same
append.

**The append.** `appendJudgmentOnAdapter` (`judgments.ts:645-1040`) validates
links, amendment targets and scopes against the caller's admitted scopes and
embeds `topic + summary` before opening the transaction. Then, in one
`transactionImmediate`, it inserts the `command_bindings` row (a replayed command
id returns its stored receipt), the `decisions` row with the overwritten values
of any target as `replacedValues` in its payload, one `memory_scope_bindings`
row per scope, links, `replaces` supersessions, amendments, projections,
commitment rows, the `memory_events` row and the `judgment_commands` receipt.

**Recall.** `memory.search` (`catalog.ts:1182-1257`) → `boundReadScopesFor` →
`suggestInAdapter` (`api.ts:2608`) → `recallMemory` (`api.ts:1084-1888`). The
catalog always passes scopes. The MCP `search` tool passes none unless the model
does; when such a call's fused recall returns nothing, `suggestInAdapter` falls
through to an older vector-then-keyword path (`api.ts:2853-3170`).

**Session-start and per-turn injection.** The owner system prompt is a standing
prompt followed by the whole owner-policy file
(`packages/standalone/src/runtime/owner-system-prompt.ts:238-249`). A new session
adds the newest ten active non-amendment records in a 600-character budget
(`owner-runtime.ts:996-1004`, `session-start-context.ts:5`,
`turn-orders.ts:165`). Each turn adds at most three rule-kind lessons ranked by
`memory.search` on the turn's text, each labelled `[owner rule]` or `[learned]`
(`owner-runtime.ts:1031-1062`, `turn-orders.ts:118-140`).

**Retire.** `memory.retire` (`catalog.ts:1710-1786`) strips read-only grants,
bounds scopes, and calls `retireMemoryRecord` (`api.ts:990-1061`), which appends
a judgment whose `amends` entry moves the target's status in the same
transaction and records who retired it.

**Erase.** `records.erase` (`packages/standalone/src/api/member-records.ts:775-830`)
answers a member's own message turn with a preview and a token; a later message
turn presenting the token schedules the job, which exports first and then calls
`erasePrincipalRecords` (`packages/mama-core/src/identity/principal-records.ts:396-698`).

**Claude Code hook.** SessionStart is the plugin's only hook. It prints the
last active checkpoint and the newest active decisions that amend nothing,
from the whole development database
(`packages/claude-code-plugin/scripts/sessionstart-hook.js:61-80`).

## 5. Memory Data Model

| Table | Holds | Notes |
| --- | --- | --- |
| `decisions` | every judgment and amendment | `status` CHECK active, superseded, contradicted, stale; `kind` eight values; `record_kind` legacy, judgment, commitment; `event_date`, `event_datetime`, `created_at`, `updated_at`, `erased_at`; provenance columns `agent_id`, `model_run_id`, `envelope_hash`, `gateway_call_id`, `source_refs_json`, `provenance_json`; `payload_json` for guidance, `amended` and `replacedValues` |
| `memory_scopes`, `memory_scope_bindings` | scope identity and row binding | kinds global, user, channel, project; one binding marked primary |
| `memory_events` | one row per append | `event_type`, `actor`, `memory_id`, `topic`, `scope_refs`, `evidence_refs`, `reason`, `created_at` |
| `command_bindings`, `judgment_commands` | idempotency and receipts | principal, payload hash, receipt JSON, `erased_at` |
| `principal_erasure_receipts` | one row per erasure command | principal, time, state, per-store counts; no content |
| `decision_edges` | supersedes, builds_on, refines, contradicts and more | `created_by`, `approved_by_user` |

**Scope is a binding, not a column.** A judgment carries its scopes as rows in
`memory_scope_bindings`, written in the append transaction
(`judgments.ts:781-788`). The owner's grant spans `global:system`, the owner's
`user` scope, and a `channel` and `project` scope per connector, and an owner
save with no scope binds to all of them
(`packages/standalone/src/runtime/action-surface.ts:286-299`). A member's grant
writes only its own `user` scope and reads any memory partitions the owner
granted it (`principal-access.ts:186-195`). The scope key therefore separates
people, and partitions where the owner grants them, rather than every project.

**Time has two axes.** `created_at` is the record time and `event_datetime` the
time the caller says the thing happened. The graph read derives an interval from
them, described in section 6.

**Provenance is attested, not accepted.** `stripCallerProvenance` removes any
`provenance` field from the input (`packages/mama-core/src/memory/provenance.ts:35-45`),
and the catalog path fills actor, model run, gateway call and source message
from `ActionSessionFacts` (`api.ts:915-926`). The MCP path is the exception:
`handleSave` maps the model's `stated_by_user: true` to `type: 'user_decision'`
(`server.js:486`), which `saveInternal` maps to `user_involvement = 'approved'`
(`mama-api.ts:427`).

## 6. Retrieval Mechanics

`recallMemory` runs two channels and fuses them by reciprocal rank. The vector
channel embeds the query, and each sub-query when the question has *and*/*or*
structure, then asks the adapter for the top 20 (50 for aggregation questions)
with the excluded statuses pre-filtered (`api.ts:1153-1219`). The lexical
channel runs FTS5 BM25 over quoted stemmed tokens, sends Korean, Japanese and
Chinese words to the trigram index, and rescores by topic affinity before
fusion. An in-memory substring scan is the fallback when FTS returns nothing
(`api.ts:1234-1450`). Fusion weights the lexical rank and discounts vector-only
hits (`api.ts:1455-1497`).

**Every arm re-applies status and scope.** A vector hit whose status is in
`EXCLUDED_STATUSES` is skipped, and when scopes are requested a hit with no
binding or no matching binding is dropped (`api.ts:1175-1193`). The FTS arm
reads each row again, skips erased rows, and applies both checks
(`api.ts:1358-1380`). Fusion repeats the status check (`:1476`), amendment
records are removed after fusion (`:1629-1641`), and graph expansion re-filters
status, amendments and scope (`api.ts:1719-1755`). The scope filter runs after
the vector top-K, so a caller whose rows rank below foreign ones gets fewer
results, not foreign ones.

**Replaced text rides with its successor, inside the reader's scopes.** After
the limit, each returned record is looked up by `superseded_by = record.id`, and
each predecessor bound to a requested scope has its summary appended to the
record's details as `[Replaced by this record] …` (`api.ts:1657-1697`). With no
scopes requested, as on an unscoped MCP search, every predecessor is attached.

**The MCP fallback carries no status list.** An MCP `search` with only a query
whose fused recall returns nothing falls to the older path. Its `vectorSearch`
call passes no exclusion list, so a stale or superseded row above the adaptive
threshold can return (`api.ts:2894-2902`); its FTS additions filter only
`superseded_by IS NULL` (`:2985-2987`).

**The graph read carries both time axes.** `graph.query` places a memory's
timeline event at `event_datetime`, falling back to `created_at`, and windows it
on `from_ms` and the lesser of `to_ms` and `as_of_ms`
(`packages/mama-core/src/knowledge/graph-query.ts:802-868`). A memory node
reports `recordedAt`, `appliesFrom` and an `appliesUntil` taken from its
successor's `created_at`, and says `not_yet_effective` when `appliesFrom` is
after the as-of time (`:1612-1658`).

**Injection is bounded except for the policy file.** Session-start decisions
take 600 characters, lessons three per turn clipped to 80 and 360 characters,
and the owner-policy file is appended to the system prompt whole.

## 7. Write Mechanics

Writes are explicit tool calls and block the agent for one embedding and one
SQLite transaction. There is no model extraction on any write path, no
deduplication beyond command-id replay, and no automatic supersession: the
comment at `api.ts:780-781` says matching topic text or vector similarity is
evidence for retrieval, not a link, and `replaces` must name ids. A saved
judgment is retrievable on the next call.

**Updates append.** An outcome change (`memory.update`, or the MCP `update`
tool) appends an amendment judgment that sets `outcome` on the target. A
revision appends a new judgment that supersedes the old. A retirement appends
an amendment. The target row's projection columns move in the same
transaction, the appended record keeps their prior values, and the old row
stays.

**Erasure is the one delete, and it is per member.** `erasePrincipalRecords`
selects records whose every binding is the member's own `user` scope. In one
transaction it removes their embeddings and FTS rows, deletes their events,
edges and scope bindings, and deletes each record or, where a kept record
cites it, wipes it to an `erased_at` shell with empty text
(`principal-records.ts:587-617`). Receipts are wiped, and a
`principal_erasure_receipts` row records counts only. Common owner records and
the development database have no erase verb; there a memory can be retired and
its text stays in the file and the FTS index.

**Agent-generated content is the only content.** In MAMA OS the agent writes
guidance on a person's behalf; the host adds attested provenance and refuses
secret-shaped strings. Source content reaches the agent wrapped as untrusted
evidence. A source-change turn may save a lesson, which is labelled
`[learned]` when later turns are shown it.

### Operational cost

- Write: synchronous, one local embedding (skipped by `memory.retire`, which
  passes no embedder) and one transaction; no LLM call.
- Background: none over memory.
- Read: one query embedding per sub-query, a brute-force cosine scan of the
  cached vectors, one FTS query and per-row status and scope lookups. The
  owner-policy file and session-start block are fixed for a session, which keeps
  the prompt prefix stable; the per-turn lessons sit in the turn text.

## 8. Agent Integration

**MAMA OS.** The owner agent's registry includes eight memory actions:
`memory.save`, `memory.search`, `memory.read:provenance`, `memory.read:record`,
`memory.read:timeline`, `memory.retire`, `memory.checkpoint.list` and
`memory.checkpoint.save` (`action-surface.ts:113-169`). A member's registry adds
`memory.share`, `records.export` and `records.erase` (`:172-201`). The owner
prompt sends a standing correction to `manage.policy.update` and a situational
one to `memory.save`, and asks for withdrawn guidance to be retired
(`owner-system-prompt.ts:180-183`).

**Claude Code.** The MCP server registers `save`, `search`, `update`, `link`,
`get_decision`, `search_decisions_and_contracts` and `case_timeline_range`
(`server.js:77-396`). Its descriptions tell the model to save on *"remember"* or
*"decided"*, to name replaced decisions in `replaces`, and that scopes may be
omitted *"for global search"* (`server.js:256`). The plugin's SessionStart hook
prints recent decisions and the last checkpoint.

**Reuse.** mama-core exports `createCatalog`, `createDispatcher`,
`appendJudgment` and `recallMemory` for other consumers with their own database
and principals (`packages/mama-core/README.md`). `INTENT.md` sets a packed
second consumer as the acceptance check.

## 9. Reliability, Safety, and Trust

**The write boundary is the strongest part.** One function writes judgments,
under an admitted scope set it checks before any write, with a payload-hashed
idempotency key and a receipt. A retried command replays; a conflicting one
fails. Provenance fields come from the host on the catalog path.

**Owner rules are gated by turn; learned rules are not.** Replacing or retiring
an owner rule is refused outside an owner-chat turn, and the owner-policy file
is rewritten only by `manage.policy.update` from such a turn
(`packages/standalone/src/api/owner-policy-actions.ts:142`). Any turn may save a
new rule, including one driven by connector content, and any turn may replace or
retire a learned one. The `[learned]` label and the untrusted-evidence wrapping
are what separate such a rule from the owner's.

**The dev-memory surface is looser.** Scopes are optional there. Saves without
one are unbound, unscoped searches read the whole table, and the SessionStart
hook lists the newest active decisions across every project
(`sessionstart-hook.js:72-80`). The search fallback passes no status list
(section 6). `user_involvement = 'approved'` follows the model's own
`stated_by_user` argument.

**Checkpoints are scoped for members only.** A member's checkpoints bind to its
`user` scope; the owner's stay unscoped and are read with `includeUnbound`
(`action-surface.ts:344-352`). The MCP server refuses a scoped checkpoint read
rather than ignore the scope (`server.js:550-560`).

**Privacy.** A member can make the system forget its personal records, with an
export first and a receipt after. Anything bound to a common scope, and
anything in the development database, can only be retired, so its text stays
in the file, the FTS index and every backup. That follows the stated first
principle, *"Never lose the record"* (`README.md`).

Capability marks:

- `trust_state` — awarded on `decisions.status`; evidence in the record above.
  It rests on the catalog tier: the MCP fallback search ignores status.
- `bitemporal` — awarded on `event_datetime` beside `created_at` with a
  windowed graph read; the limits are in the record.
- `scope_enforced` — awarded on the action-catalog tier, where the bound is not
  optional. The MCP tier's scope is an optional model argument and would not
  carry the mark alone.
- `audit_log` — awarded on `memory_events`, with the erasure exception and its
  receipt stated in the record. `link_audit_log` records edge rejections and
  deprecations beside it.
- `negative_eval` — awarded; section 10.
- `tombstone` — withheld. `memory.retire` is keyed on a record id, and nothing
  consults retired text before a later save, so re-saving a withdrawn
  preference succeeds. The nearest structure, `case_links_revoked_wiki_tombstones`
  in migration 030, is keyed on a case link's source fingerprint, not a memory
  value, and has no writer outside tests. Erasure shells are keyed on a record.
- `human_review` — withheld. A memory lands `active` from the agent's own
  `memory.save`, and `memory.retire` is on the same tool surface. The owner-turn
  guard checks which turn the agent is answering, not a person's decision on the
  record. Approval cards exist for calendar writes and message sends, and no
  memory action is approval-required. The viewer is read-only.

## 10. Tests, Evals, and Benchmarks

Nothing was built or run for this report; everything below is from reading the
tests at the pin.

**Recall-level negatives with controls.** `recall-honest-history.test.ts` saves
a predecessor in project B and its successor in project A. It asserts a
project-A recall returns the successor without the predecessor's text, and that
a recall over both scopes attaches it (`packages/mama-core/tests/memory/recall-honest-history.test.ts:71-92`).
It asserts a retirement is absent from default recall and present with
`includeHistory` (`:94-121`), and that graph expansion skips an amendment
reached through a stated link (`:153-194`). `principal-records.test.ts` recalls
a cited member record through a link, erases the member, and asserts the record
is gone from `recallMemory` and `suggestInAdapter` while the citing record
returns (`packages/mama-core/tests/identity/principal-records.test.ts:966-989`).

**Lower-level negatives.** `vector-search-status-filter.test.ts` seeds an
active, a superseded and a stale row with embeddings, asserts the unfiltered
search returns three, and asserts the filtered search is exactly the active row
(`packages/mama-core/tests/unit/vector-search-status-filter.test.ts:64-85`).
`scope-read-filter.test.ts` asserts a project-A read contains A and not B
(`packages/mama-core/tests/memory/scope-read-filter.test.ts:93-108`). The
`memory.search` scope cases assert the in-scope row is present beside the
excluded one (`tests/api/memory-actions.test.ts:459-480`, `:611-637`).

**Authority cases.** `owner-authority.test.ts` refuses a source-change turn and
a subagent that replace or retire an owner rule, lets any turn change learned
rules, and lets an owner-chat turn change owner rules
(`packages/standalone/tests/runtime/owner-authority.test.ts:125-197`).

**The MCP exclusion test covers a helper.** `search-excludes-replaced.test.js`
asserts `searchByEmbedding` in `src/mama/search-engine.js` leaves out superseded
and stale rows (`packages/mcp-server/tests/unit/search-excludes-replaced.test.js:48-55`).
The registered `search` tool reaches `mama.suggest` instead, whose fallback is
the path in section 6.

**CI switches the model off.** The core, standalone, plugin and MCP test jobs
set `MAMA_FORCE_TIER_3=true` (`.github/workflows/ci.yml:94-97`), which makes the
default embedder throw before the model loads. Recall cases there exercise the
lexical arm unless they pass their own embedder, as the erasure case does.

**Benchmarks.** `CHANGELOG.md` records LongMemEval scores up to 93% on 100
questions for version 0.16.0, 6 April 2026, from a `packages/memorybench/`
harness using conversation extraction. Neither the harness nor any result is in
the tree at this commit, and the extraction it used has been removed. No paper
on MAMA or citation block is in the tree.

## 11. For Your Own Build

### Steal

- **One append function for every mutation, with the event row inside its
  transaction.** When saves, revisions, retirements and outcome changes share
  one writer, "does every change leave a record" is a question about one
  function.
- **An idempotency key that hashes the payload.** A retry with the same command
  id replays the stored receipt; the same id with a different payload fails.
- **Make the read bound fail closed.** An empty grant returns an empty page, and
  an explicit scope outside the grant is an error, not a silent narrowing.
- **Strip caller provenance and stamp it from the host.** A model that can name
  its own source can launder it.
- **Decide a rule's authority from where it was said.** Binding "may this be
  replaced" to the host-stamped source of the save that created it gives owner
  corrections a guard without a review queue.
- **Erase with a receipt that holds counts, not content.** The record of the
  erasure cannot leak what was erased.

### Avoid

- **Gating a fallback differently from the main path.** A status filter on the
  fused recall and none on the path it falls back to makes the filter depend on
  whether the first search found something.
- **A provenance label the model sets.** `stated_by_user` is the model's claim
  that a person said it; a field meant to separate a user's decisions from the
  agent's cannot be set by the agent.
- **An unscoped session-start read beside a scoped search.** The first thing a
  session sees should pass the same predicate as everything it searches for.

### Fit

MAMA OS suits one owner, and a small team that owner registers, on one machine,
who want a work agent that remembers standing instructions and keeps history.
It assumes a messenger bot, a logged-in agent CLI and an operator who can read
SQLite. Non-owner members are marked experimental in the README. The engine
suits anyone designing an append-only memory with receipts who wants a working
reference. A user who needs shared records forgotten, rather than their own
personal ones, should walk away, because common records only retire.

## 12. Open Questions

- Does any path let a person, rather than the agent answering that person,
  retire or approve guidance? None was found in the viewer or the CLI at this
  pin.
- How often does an MCP `search` reach the legacy fallback in practice, and
  does `expandWithGraphInAdapter` there filter retired rows?
- How do the vector top-K and the post-filter scope interact once members'
  records outnumber the owner's in one database?
- What did the removed memorybench harness measure against the recall path?

## Appendix: File Index

- **Schema:** `packages/mama-core/db/migrations/001`, `016`–`021`, `025`, `030`,
  `032`, `075`, `098`, `100`, `102`, `103`, `106`.
- **Write path:** `packages/mama-core/src/knowledge/judgments.ts`,
  `packages/mama-core/src/memory/api.ts:755-1061`,
  `packages/mama-core/src/memory/provenance.ts`,
  `packages/mama-core/src/memory/event-store.ts`,
  `packages/mama-core/src/mama-api.ts:348-500`,
  `packages/mama-core/src/identity/principal-records.ts`.
- **Retrieval:** `packages/mama-core/src/memory/api.ts:184-341`, `:1084-1888`,
  `:2608-3176`; `packages/mama-core/src/knowledge/search.ts`;
  `packages/mama-core/src/knowledge/graph-query.ts`;
  `packages/mama-core/src/db-adapter/node-sqlite-adapter.ts`.
- **Context assembly:** `packages/standalone/src/runtime/owner-runtime.ts`,
  `packages/standalone/src/runtime/session-start-context.ts`,
  `packages/standalone/src/runtime/turn-orders.ts`,
  `packages/standalone/src/runtime/owner-system-prompt.ts`,
  `packages/claude-code-plugin/scripts/sessionstart-hook.js`.
- **API and tools:** `packages/mama-core/src/api/catalog.ts`,
  `packages/mama-core/src/api/dispatch.ts`,
  `packages/standalone/src/runtime/action-surface.ts`,
  `packages/standalone/src/runtime/owner-authority.ts`,
  `packages/standalone/src/runtime/principal-access.ts`,
  `packages/standalone/src/api/owner-policy-actions.ts`,
  `packages/standalone/src/api/member-records.ts`,
  `packages/mcp-server/src/server.js`.
- **Tests:** `packages/mama-core/tests/memory/recall-honest-history.test.ts`,
  `packages/mama-core/tests/identity/principal-records.test.ts`,
  `packages/mama-core/tests/unit/vector-search-status-filter.test.ts`,
  `packages/mama-core/tests/memory/scope-read-filter.test.ts`,
  `packages/mama-core/tests/api/memory-actions.test.ts`,
  `packages/standalone/tests/runtime/owner-authority.test.ts`,
  `packages/mcp-server/tests/unit/search-excludes-replaced.test.js`,
  `.github/workflows/ci.yml`.

### Recorded searches

Checked against the checkout at the pinned revision, from the repository root.

- `git grep -nE 'DELETE FROM (decisions|memory_events|memory_scope_bindings|judgment_commands)([^[:alnum:]_]|$)' -- packages ':!**/tests/**'` — no match; the one delete of those tables is the templated statement below.
- `git grep -n -F 'DELETE FROM ${table}' -- packages ':!**/tests/**'` — `identity/principal-records.ts:539` only, inside `erasePrincipalRecords`.
- `git grep -nE 'UPDATE decisions' -- packages ':!**/tests/**' ':!**/migrations/**'` — three in `judgments.ts`, one in `registry/record-identity.ts`, which `applyProjections` calls inside the append, and the erasure wipe in `identity/principal-records.ts`.
- `git grep -nE 'revoked_wiki_tombstones' -- packages ':!**/migrations/**'` — two test files only.
- `git grep -n -i -E 'tombstone' -- packages/mama-core/src packages/standalone/src ':!**/tests/**'` — adapter comments on dropped tables, erasure counters, a case-membership event name and a registry identity merge; none keyed on a memory value.
- `git grep -nE "approval: '(always|outsideOwnerTurn)'" -- packages/standalone/src packages/mama-core/src` — the calendar write and the two message sends; no memory action.
- `git grep -nE 'vectorSearch\(' -- packages/claude-code-plugin` — no match; the SessionStart hook reads with SQL.
- `git grep -nE 'Replaced by this record' -- packages` — `memory/api.ts:1692-1693`, its test and a changelog line.
- `git grep -nE "status: 'contradicted'|= 'contradicted'|'contradicted' as" -- packages ':!**/tests/**'` — no match.
- `git grep -n -i -E 'consolidat|decay' -- packages/mama-core/src packages/standalone/src ':!**/tests/**'` — the read-time Gaussian recency boost and its options only.
- `git grep -lE -i 'memorybench|longmemeval'` — `.gitignore`, `CHANGELOG.md`, `bun.lock` and one test file; no harness.
- `git grep -nE -i 'arxiv|bibtex|@article|@misc|doi\.org'` — one research note citing the MemGPT paper; nothing on MAMA, and no `CITATION.cff`.

## History

**2026-12-16** — [`84c126e3fbe4ec5490b2002978959f2085c9fd6c`](https://github.com/jungjaehoon-lifegamez/MAMA/commit/84c126e3fbe4ec5490b2002978959f2085c9fd6c) — 550 commits on. Commit `1101ccac`, whose message cites this atlas's review, scoped and relabelled the re-attached predecessor text, kept retirements out of default recall, made the MCP save's user approval depend on `stated_by_user`, and repaired recall tests that could pass empty. `812709ae` refused owner-rule changes outside owner-chat turns. `933ee1f0` added member erasure, so the claim that nothing deletes went stale. The PreToolUse and PreCompact hooks were removed. Marks unchanged; `negative_eval` rests on recall-level cases ([section 10](#10-tests-evals-and-benchmarks)). Screened: 4 auto-run surfaces, 2 build-time execution points, 6 floating surfaces, none inside the cooldown; `AGENTS.md` and `CLAUDE.md` read as data. Nothing installed, built or run.

**2026-11-03** — [`6738c694144313481516333312aec7497bae7a04`](https://github.com/jungjaehoon-lifegamez/MAMA/commit/6738c694144313481516333312aec7497bae7a04) — recorded searches re-run at the same pin. Two recorded searches use `\b` or `\s` under `git grep -E`, which git built on macOS's regex library cannot match, so the part of each pattern using them matched nothing. They are rewritten with `-w` or POSIX classes and re-run. Each returns what its annotation states, and no claim moves.

**2026-11-02** — [`6738c694144313481516333312aec7497bae7a04`](https://github.com/jungjaehoon-lifegamez/MAMA/commit/6738c694144313481516333312aec7497bae7a04) — re-screened at the same pin with plugins below the checkout root followed. The screen had not counted 2 auto-run surfaces, 4 in all: hooks declared inline in `packages/claude-code-plugin/.claude-plugin/plugin.json` on SessionStart, PreToolUse, PostToolUse and PreCompact; MCP servers declared in `packages/claude-code-plugin/.claude-plugin/plugin.json` and `packages/claude-code-plugin/.mcp.json`, launched from packages fetched at run time. The hook and MCP files were read at the pin as data; nothing was installed or run, and no mark changes.

**2026-09-28** — [`6738c694144313481516333312aec7497bae7a04`](https://github.com/jungjaehoon-lifegamez/MAMA/commit/6738c694144313481516333312aec7497bae7a04) — first reading, at the head of `main`, a commit from the same day. Five marks: `trust_state`, `bitemporal`, `scope_enforced`, `audit_log`, `negative_eval`. Screened before reading: two auto-run surfaces (`.claude-plugin/marketplace.json` and an empty `.gitmodules`), two build-time execution points (a husky `prepare` and the plugin's `postinstall`), eight dependency files inside the cooldown — every file in a depth-1 clone dates to the tip — six floating surfaces, and `AGENTS.md` and `CLAUDE.md` recorded as data. Read with `git grep` and `sed`; nothing installed, built or run.
