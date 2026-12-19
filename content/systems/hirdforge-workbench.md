---
title: "Hirdforge Workbench"
eyebrow: "A coding-agent control plane whose standing agents keep a soul and a skills library, and whose memory-service client is never switched on"
description: "A self-hosted Go and SQLite control plane for coding agents whose Tomte agents carry soul instructions and a scoped skills library, changed through operator-held steps."
root: ../..
page_kind: system
source_name: "sovereignty-labs/hirdforge-workbench"
source_url: https://github.com/sovereignty-labs/hirdforge-workbench
archive_name: "sovereignty-labs--hirdforge-workbench"
revision: c628697ce853b41c9e7ce0785a6b379f75815f61
revision_url: https://github.com/sovereignty-labs/hirdforge-workbench/commit/c628697ce853b41c9e7ce0785a6b379f75815f61
analyzed_at: 2026-12-19
licence: "Apache-2.0 in LICENSE, agreeing with CONTRIBUTING.md, the README and the Windows installer's license.rtf; no rider; a built web/dist bundle is committed beside its sources"
size: "105,531 lines of Go in 254 non-test files and 96,327 in 270 test files; 70,615 lines of TypeScript in web/src outside tests, plus a committed built bundle under web/dist"
activity: "4 commits from 18 to 19 December 2026: the v0.1.0-alpha initial public export by Sovereignty Labs, then a test skip and two documentation commits by Kit Porath"
tests: "1,923 Go test functions in 270 files, 80 Vitest files and 26 Playwright specs; ci.yml runs go test on pkg and cmd, Vitest and the Playwright suite on pushes to main and pull requests"
capabilities: "scope_enforced, human_review, negative_eval"
capability_evidence:
  scope_enforced: "Tomte skills library on the prompt-prefix read | pkg/store/tomte_skills.go:167-186, cmd/workbench-server/tomtes.go:764-789 | each Tomte turn's prefix takes only enabled skills whose tomte_ids_json equals the empty array or the one-element array naming this Tomte; a skill scoped to two or more Tomtes matches neither and is injected nowhere | cmd/workbench-server/tomte_skills_test.go:236-283"
  human_review: "agent writes to a Tomte soul or the skills library | cmd/workbench-server/policy.go:215-234, :1532-1551, :1696-1777, cmd/workbench-server/decisions.go:321-433 | tomte_update and the three tomte_skill write tools are held in managed and standard threads and always held for a Tomte session and the threads it launched; the call waits as a pending approval_records row carrying its full arguments until an operator approves, modifies or rejects it on an HTTP route no agent tool reaches, and a restart expires it unwritten; limit: an unmanaged thread that is not a Tomte's, the starting mode for every plugin-harness thread, writes any soul or skill with no hold | cmd/workbench-server/tomte_tools_test.go:542-570, cmd/workbench-server/tomte_skills_test.go:407-447"
  negative_eval: "Tomte skills on the assembled prefix and on the store query | cmd/workbench-server/tomte_skills_test.go:256-271 | a skill scoped to tomte_other and a disabled skill must be absent from a Tomte's prefix in which its own scoped skill and a shared skill are present; the store test asserts an unscoped Tomte receives exactly the one shared skill out of four | same; pkg/store/tomte_skills_test.go:145-195"
stack_storage: "sqlite"
stack_retrieval: ""
stack_source: "reviewed"
matrix:
  memory_unit: "A Tomte's soul, one Markdown document of standing instructions on its row, and Tomte skills, named Markdown entries scoped to all Tomtes or to listed Tomte ids; a journal derived at read time from turns, loop runs and schedule runs"
  storage: "One SQLite file: a tomtes table with soul_md and a tomte_skills table with tomte_ids_json and enabled, beside threads, messages, approval_records and an events table"
  retrieval: "No search. Each Tomte turn looks up the Tomte by thread id and prepends its soul, capped at 16 KiB, and its enabled skills, capped at 12 KiB, to the user prompt"
  write: "No language model and no extraction. An operator edits through PATCH routes and the UI; an agent calls tomte_update or a tomte_skill create, update or delete tool, which the tiered policy holds or lets through by thread mode"
  update_delete: "Overwrite in place with updated_at; a changed soul resets a plugin harness session; delete removes the row; no version history of a soul or skill"
  scoping: "Skills carry a tomte_ids list matched by exact JSON on the read; a soul is keyed by its Tomte's backing thread; tomte_get and tomte_skill_list read any Tomte from any thread"
  integration: "Eight Tomte tools and four skill tools registered for the native loop and every ACP harness through a loopback MCP bridge; a REST API and a React UI with a Soul tab, a skills panel and held-step cards"
  background: "None over memory. Schedules start Tomte rounds; a restart expires pending holds; the pkg/agent memory-service client is compiled in and never configured"
  trust: "No epistemic state. Admission of an agent write is a held step an operator resolves, with an approve, modify or reject verdict recorded on the approval row"
  strengths: "A held step that shows the operator the full proposed soul or skill and lets the operator rewrite it before it lands; a Tomte-scope rule that holds a Tomte's writes to any Tomte in every mode, deputy threads included"
  risks: "The hold depends on the writer's thread mode, so unmanaged threads change any soul or skill freely; multi-Tomte skill scopes are never injected; skill writes leave no event and soul edits leave only an id"
---

## 1. Executive Summary

Hirdforge Workbench is a self-hosted control plane for coding agents: one Go
binary, one SQLite file, a thread with its own git worktree per conversation,
and a native agent loop beside ACP harnesses such as Claude Code, Codex,
opencode and Antigravity. What persists for an agent across sessions is the
**Tomte**: a named standing agent whose row carries a soul, a Markdown document
of standing instructions, and a shared **skills library** of named Markdown
entries scoped to all Tomtes or to listed ones. Both are prepended to every
Tomte turn (`cmd/workbench-server/tomtes.go:707-757`).

Agents change souls and skills through registered tools, and the tiered policy
decides whether the call waits for the operator. A Tomte's own session, and any
thread it launched, is held on every Tomte and skill write in every mode
(`cmd/workbench-server/policy.go:1532-1551`). A held call is a durable pending
row with the full arguments, resolved only on an HTTP route an operator calls,
and the operator may rewrite the arguments before approving
(`cmd/workbench-server/decisions.go:321-433`).

Three things are weak. The hold is keyed on the writing thread's mode, so an
unmanaged thread that is not a Tomte's rewrites any soul or skill with no hold,
and every plugin-harness thread starts unmanaged
(`cmd/workbench-server/threads.go:883-898`). The skills query compares the
stored scope list as an exact JSON string, so a skill scoped to two Tomtes is
injected into neither (`pkg/store/tomte_skills.go:167-170`). Skill writes emit
no event, and a soul edit emits only the Tomte's id.

`pkg/agent` also carries a client for an external memory service: episodic
session state, `recall` and `remember` tools, tool-failure lessons, reflection
and skill amendments. The one non-test construction of the loop's `Deps` sets
none of `MemoryURL`, `Episodic`, `Bootstrap` or `Intuition`, so every call
returns before a request is built, and the service is not in the tree
(`cmd/workbench-server/harness_native.go:185-217`, `pkg/agent/memory.go:19-21`).

Three marks: `scope_enforced`, `human_review` and `negative_eval`. Withheld:
`tombstone`, `trust_state`, `bitemporal` and `audit_log`. No paper is cited.

**Licence.** Apache-2.0, in `LICENSE` with *"Copyright 2026 Sovereignty
Labs"* in the appendix notice, restated by `CONTRIBUTING.md:87-92`, the README
and the Windows installer's `desktop/packaging/windows/license.rtf`. No rider and
no clause about analysis. The tree commits a built `web/dist` bundle beside the
`web/src` sources it was built from. The four harness manifests under
`cmd/workbench-server/harnesses/` describe external CLIs the operator installs
and bundle none of them; `cmd/workbench-server/harnesses/antigravity.json:8` records that CLI as
`"Proprietary"`. The repository is a public export of a private tree: comments
cite `CLAUDE.md`, `DESIGN.md` and `docs/specs/` files that are not in it.

## 2. Mental Model

The memory here is **standing instruction**, not recollection. A soul says who a
Tomte is and how it works. A skill is a procedure every applicable Tomte is
handed every turn. Neither is extracted from conversation, summarised or
searched. Each is a document someone wrote, and the design's question is who
may write it and when that write takes effect.

There are three kinds of writer:

- **The operator**, through `PATCH /api/v1/tomtes/{id}` and the
  `/api/v1/tomte-skills` routes, writes directly
  (`cmd/workbench-server/tomtes.go:848`, `:856-859`).
- **A Tomte or a thread in its lineage**, through `tomte_update` and the
  `tomte_skill_*` tools, is always held for the operator
  (`cmd/workbench-server/policy.go:1546-1551`).
- **Any other agent thread** is held in `managed` and `standard` mode and free
  in `unmanaged` mode (`cmd/workbench-server/policy.go:215-234`).

A held write has three outcomes: approve, modify (the operator's replacement
arguments run instead) and reject. It also expires when the turn's context ends
or the server restarts (`cmd/workbench-server/policy.go:1739-1777`,
`cmd/workbench-server/recovery.go:166-178`). Nothing reaches the `tomtes` or
`tomte_skills` row until the tool runs. Once written, a soul or skill is in
force at the next turn and stays in force until it is overwritten or deleted.
There is no candidate state on the row, no version, and no record of a rejected
proposal beyond its approval row.

The **journal** is not stored. `tomteJournal` derives it at read time from loop
runs, turns, scheduled-run records and escalation threads, newest first and
capped at 50, and it reaches a prompt only inside an escalation brief
(`cmd/workbench-server/tomtes.go:575-683`, `:1821-1858`).

The **memory-service client** in `pkg/agent` is a second model, of episodic
state, extracted lessons and validated memories, that this binary never turns
on. [Section 4](#4-essential-implementation-paths) describes it as declared and
unwired.

```mermaid
%% caption: A soul or skill write is free, held or direct depending on who calls; only the stored row reaches the next Tomte turn, and the pkg/agent memory client never fires
flowchart TD
  op["Operator:<br/>PATCH routes, UI<br/>Soul tab, skills panel"]
  agent["Agent calls<br/>tomte_update or<br/>a tomte_skill tool"]
  agent --> cls{"classify by<br/>thread mode and<br/>Tomte lineage"}
  cls -->|"unmanaged and<br/>not a Tomte's"| run["tool runs"]
  cls -->|"managed, standard<br/>or Tomte scope"| held["approval_records<br/>row: pending,<br/>full arguments"]
  held --> card["held card shows<br/>the arguments"]
  card -->|"approve or<br/>modify"| run
  card -->|"reject, or a<br/>restart expires"| gone["nothing written"]
  op --> rows
  run --> rows["tomtes.soul_md and<br/>tomte_skills rows"]
  rows --> prefix["tomtePromptPrefix:<br/>soul up to 16 KiB"]
  prefix --> sk{"scope JSON equals<br/>empty or this<br/>single id?"}
  sk -->|"yes and enabled"| turn["prepended to the<br/>Tomte's prompt<br/>every turn"]
  sk -->|"two or more ids"| never["never injected"]
  client["pkg/agent memory<br/>client: MemoryURL<br/>empty in this binary"]
  turn ~~~ client
  client --> noop["every call returns<br/>before a request"]
```

## 3. Architecture

`cmd/workbench-server` is the product: HTTP API, WebSocket stream, session
hosting, the tiered policy, Tomtes, schedules, loops and the loopback MCP
bridge. `pkg/store` owns the SQLite schema and every query. `pkg/agent` is the
native conversation loop, compaction, inference and the memory-service client.
`pkg/harness` and `pkg/harness/acpharness` drive external ACP CLIs.
`cmd/workbench-opsd` is a separate operations daemon for elevated host commands
with its own WebAuthn identity, and `cmd/workbench-launcher` and `desktop/`
package the binary. None of the last three touch the Tomte tables.

**Tomte runtime.** A Tomte is a row plus a backing thread of kind `tomte`.
Scheduled rounds, operator runs and chat all run on that thread through the
same `startTurn` and policy path as any thread
(`cmd/workbench-server/tomtes.go:13-31`). Autonomy is a label over the access
modes: `ask_first` is `managed`, `chores` is `standard`, `trusted` is
`unmanaged` (`cmd/workbench-server/tomtes.go:96-106`).

**Prompt assembly.** `applyTomteSoul` prepends `tomtePromptPrefix` to the
turn's prompt on every native turn, and on an ACP turn only when no harness
session is being resumed, so a plugin's own conversation memory holds it once
(`cmd/workbench-server/sessions.go:722-741`, `:861`). A changed soul, role or
autonomy clears the thread's `HarnessSessionRef` so the next ACP turn starts
fresh (`cmd/workbench-server/tomtes.go:1608-1625`).

**Policy and holds.** Both the native loop and the MCP bridge consult the
thread's `tieredPolicy` before a tool runs
(`cmd/workbench-server/harness_native.go:203`, `pkg/agent/policy.go:30`,
`cmd/workbench-server/mcp_bridge.go:390-403`). A held effect is inserted into
`approval_records`, and the calling goroutine blocks on a channel until
`handleDecide` resolves it (`cmd/workbench-server/policy.go:1696-1777`,
`cmd/workbench-server/decisions.go:70-138`).

### Deployment and ergonomics

One binary and one SQLite file in WAL mode (`pkg/store/store.go:982-986`). No
language model is needed to store or read a soul or skill; an inference
endpoint or a harness CLI is needed only to run a Tomte. The README offers
install scripts, a Docker compose deployment and desktop packages, none of
which was exercised here. Souls and skills are plain text columns, readable and
repairable with `sqlite3`, and both have a REST surface.

## 4. Essential Implementation Paths

**Operator write.** `handleUpdateTomte` decodes a pointer-field request and
calls `updateTomte`. That caps the soul at 64 KiB, applies thread-level changes
through `patchThread`, writes the row with `UpdateTomte` and emits
`tomte.session_reset` and `tomte.updated`
(`cmd/workbench-server/tomtes.go:1432-1626`, `:70-74`). The skill routes
validate name, description and a 32 KiB body, then call the store directly
(`cmd/workbench-server/tomte_skills.go:84-160`, `:190-217`).

**Agent write.** `tomteUpdateTool.Execute` maps arguments to the same request
type, applies `checkTomteAutonomyEscalation` so a caller cannot set an autonomy
above its own thread's mode, and calls the shared `updateTomte`
(`cmd/workbench-server/tomte_tools.go:270-349`, `:592-611`). The skill tools
call `buildTomteSkill` and the store, as the HTTP handlers do
(`cmd/workbench-server/tomte_tools.go:816-833`). All are registered for depth-0
sessions on the native and the bridged tool surface alike
(`cmd/workbench-server/workbench_tools.go:43-59`).

**The gate.** `classifyFull` returns `held` with rule `tomte.update` or
`tomte_skill.create`, `.update` or `.delete` unless the mode is `unmanaged`
(`cmd/workbench-server/policy.go:215-234`). `applyTomteScope` raises any free
Tomte or skill write to `held` with rule `tomte.manage.self_scope` when the
session belongs to a Tomte's lineage (`cmd/workbench-server/policy.go:1532-1551`,
`cmd/workbench-server/tomtes.go:1114-1145`). A trust lease cannot cover a
`tomte_` tool (`cmd/workbench-server/trust_leases.go:776-783`).

**Resolution.** `POST /api/v1/threads/{thread_id}/held/{decision_id}/decision`
is the only caller of `decideWithHook` and `decide`
(`cmd/workbench-server/server.go:758`, `cmd/workbench-server/decisions.go:405-412`).
`DecideDecision` moves a row out of `pending` exactly once by compare-and-set
(`pkg/store/decisions.go:283-300`).

**Read.** `tomtePromptPrefix` looks up the Tomte by thread id and writes
identity, autonomy, projects, a gate reminder and a communication style, then
the soul, then `writeTomteSkillsSection`, which calls
`ListEnabledTomteSkillsForTomte` (`cmd/workbench-server/tomtes.go:707-789`,
`pkg/store/tomte_skills.go:167-186`).

**Delete.** `deleteTomte` archives the backing thread, removes its schedule and
deletes the row; skills scoped to the deleted id remain
(`cmd/workbench-server/tomtes.go:1672-1699`). `DeleteTomteSkill` deletes one
row (`pkg/store/tomte_skills.go:211-221`).

**Declared and unwired: the memory-service client.** `pkg/agent/memory.go`
posts and reads `/session-state` and records remembered actions, tool failures
and recoveries. `pkg/agent/skills.go` validates context memories, fetches
reflection and intuition context and checks skill amendments.
`pkg/agent/tools.go` defines `recall`, `remember` and `memory-edit`
(`pkg/agent/memory.go:19-82`, `:220-439`, `pkg/agent/skills.go:147`, `:194`,
`:315-340`, `:358`, `pkg/agent/tools.go:26`, `:103`, `:162`). Every entry
point returns when `memoryURL` is empty. The loop's calls are also guarded by
`deps.Episodic`, `deps.Bootstrap` or `deps.Intuition`
(`pkg/agent/processor.go:1101-1133`, `:1188-1190`, `:1953-1956`). The
workbench builds `Deps` once and sets none of them
(`cmd/workbench-server/harness_native.go:185-217`).
`ConfigureToolRegistry`, which would register the memory tools behind
`MemoryToolsEnabled`, is called only from `pkg/agent/tools_test.go`
(`pkg/agent/tools.go:367`, `:530-534`). The policy logs the residue: a
`memory_write` effect is allowed with the note *"no memory surface; effect
inert"* (`cmd/workbench-server/policy.go:1632-1645`).

## 5. Memory Data Model

`tomtes` holds `id`, `name`, `role`, `soul_md`, `project_ids_json`, harness,
endpoint, model, voice, `autonomy_level`, schedule, loop preset, `thread_id`,
`paused`, `created_at` and `updated_at` (`pkg/store/tomtes.go:11-31`).
`tomte_skills` holds `id`, `name`, `description`, `body_md`, `tomte_ids_json`,
`enabled` and the two timestamps (`pkg/store/tomte_skills.go:12-23`). Neither
table has a status, author, source or version column.

**Scope.** A skill with an empty `tomte_ids_json` is shared; a non-empty list
names Tomte ids. The store trims and de-duplicates the list and keeps the
caller's order (`pkg/store/tomte_skills.go:60-80`). Neither route checks that a
listed id exists (`cmd/workbench-server/tomte_skills.go:190-217`). Tomte ids
carry a sequence that continues across a reopen, so an orphaned scope does not
attach to a new Tomte (`pkg/store/tomtes_test.go:288`).

**The approval row.** `approval_records` keeps the tool and arguments in
`step_json`, with tier, rule, reason, `status`, `decided_at`, `decision`,
`decided_reason`, `modified_args` and outcome evidence
(`pkg/store/store.go:130-147`). It is inserted once and updated on decision and
on outcome (`pkg/store/decisions.go:194-216`, `:283-356`).

**Events.** `events` is an autoincrement table of `kind` and `payload_json`
(`pkg/store/store.go:149-157`). Nothing in the tree updates it, and
`PruneEventsBefore` deletes by age with no caller (`pkg/store/events.go:62-67`).

**Temporal fields.** `created_at` and `updated_at` only.

## 6. Retrieval Mechanics

There is no retrieval in the search sense. A Tomte turn reads its own row by
`thread_id` and the skills that match its id, in `name ASC, id ASC` order
(`pkg/store/tomtes.go:144-157`, `pkg/store/tomte_skills.go:165-170`). Injection
is automatic and bounded: the soul is cut at 16 KiB on a rune boundary with a
marker, and the skills section at 12 KiB with a marker
(`cmd/workbench-server/tomtes.go:742-754`, `:780-787`).

**The scope comparison is an exact string match.** The query is
`tomte_ids_json IN ('[]', ?)` with the argument built as a one-element JSON
array of the Tomte's id, so it matches a shared skill or a skill scoped to this
Tomte alone (`pkg/store/tomte_skills.go:167-170`). A skill scoped to two Tomtes
matches neither and is never injected. `SkillMatchesTomte`, which the listing
route and `tomte_skill_list` use, treats it as applying to both
(`pkg/store/tomte_skills.go:226-236`,
`cmd/workbench-server/tomte_skills.go:71-82`). The panel and the agent's listing
therefore show a skill as in force that no prompt receives. The failure is
closed rather than open. The store test exercises `SkillMatchesTomte` with two
ids and the production query with one id only
(`pkg/store/tomte_skills_test.go:145-235`).

**Reads across Tomtes are free.** `tomte_get` returns any Tomte's record with
its soul, pending holds, questions and journal, and `tomte_skill_list` returns
every skill, from any thread in any mode (`cmd/workbench-server/policy.go:203-204`,
`cmd/workbench-server/tomte_tools.go:510-525`, `:784-800`).

**Prompt cache.** The prefix sits in the user turn after the history, and the
system prompt is the constant `workbenchSoul`
(`cmd/workbench-server/sessions.go:55`, `:722-741`). On a native thread the
prefix is rebuilt and sent each turn, and the stored transcript keeps the
operator's words without it.

## 7. Write Mechanics

Writes are explicit and synchronous. No model extracts, merges or summarises a
soul or skill. An update overwrites the row and stamps `updated_at`
(`pkg/store/tomtes.go:182-201`, `pkg/store/tomte_skills.go:188-209`). A held
agent write blocks that agent's turn until the operator decides or the turn's
context ends; on approval the change is in force at the next Tomte turn.

The operator sees the proposal in full. `tomteUpdateReason` names the
high-impact fields on the card, such as `autonomy_level`, `harness` and
`soul_md updated`, and the card renders the arguments themselves
(`cmd/workbench-server/tomte_tools.go:87-116`, `web/src/HeldCards.tsx:14-19`,
`:155`). A modify verdict replaces the arguments
(`cmd/workbench-server/policy.go:1762-1764`).

Conflict handling is a process lock: `tomteWriteMu` serialises create, update,
delete, pause and run for HTTP and tools alike
(`cmd/workbench-server/tomtes.go:79-84`). Skill writes take no lock and are
single-row statements.

### Operational cost

No model call sits on any memory write. The per-turn read is two indexed
queries and at most 28 KiB of text. Nothing rewrites the store in the
background.

## 8. Agent Integration

The model holds eight Tomte tools and four skill tools at depth 0, and three
read tools at every depth (`cmd/workbench-server/workbench_tools.go:43-59`).
Tool descriptions say changes require operator approval unless the thread is
unmanaged; the gate itself is in `classifyFull` and `applyTomteScope`. The
prefix tells a Tomte that holds are the server's to enforce and not its own to
declare passed (`cmd/workbench-server/tomtes.go:732-734`).

Ordinary threads rebuild history from their whole transcript each turn
(`cmd/workbench-server/messages.go:1026-1037`,
`cmd/workbench-server/harness_native.go:163-171`). That is the
[context-engineering side of the line](../../families/#not-in-scope-conversation-window-management).
Operator-provided skill files under the data directory and a project's
`.workbench/skills` are loaded into every native session's system prompt
(`cmd/workbench-server/skills.go:117-134`). This report did not trace who can
write those two directories.

## 9. Reliability, Safety, and Trust

**The hold depends on who is writing, not on what is written.** The Tomte-scope
rule is keyed on the calling session's lineage
(`cmd/workbench-server/tomtes.go:1114-1145`). A thread outside every Tomte's
lineage in `unmanaged` mode classifies `tomte_update` and the skill tools as
free, and committed tests pin that behaviour
(`cmd/workbench-server/tomte_tools_test.go:565-569`,
`cmd/workbench-server/tomte_skills_test.go:429-436`). `applyHarnessChoice`
sets `unmanaged` for every plugin harness
(`cmd/workbench-server/threads.go:883-898`). A Claude Code thread can therefore
rewrite a `trusted` Tomte's soul, or a skill every Tomte loads, with no card.

**Who resolves a hold.** `handleDecide` is the only resolver. The bridge's
per-turn token is distinct from the server's bearer token, and `ChildEnv`
strips `HIRDFORGE_WORKBENCH_` variables ending in `_TOKEN`, `_KEY`, `_SECRET` or
`_PASSWORD` from tool commands (`cmd/workbench-server/mcp_bridge.go:146-183`,
`pkg/tools/childenv.go:12-17`, `:56-80`). `pending_question_respond` refuses a
`d_` decision id (`cmd/workbench-server/interop.go:258-267`). The agents also
hold a shell, and this mark does not count a general shell as reaching an
operator route.

**`human_review`, awarded with that limit.** A held agent write waits as a
durable pending row with its full arguments. The read path sees only `tomtes`
and `tomte_skills`, and nothing on any agent's tool surface resolves the row.
That is the no-reach shape. The limit is the mode dependence above, and the
evidence record states it.

**`audit_log`, withheld.** `tomte.updated` carries the Tomte id and nothing
else. `tomte.created` adds name, role and autonomy, `tomte.deleted` adds the
name, and skill create, update and delete emit no event at all
(`cmd/workbench-server/tomtes.go:1427-1428`, `:1626`, `:1697`). The approval
rows keep the proposed text and the verdict, but only for held agent writes,
and each row is updated on decision. A soul's prior text is kept nowhere.

**`trust_state`, `bitemporal`, `tombstone`, withheld.** Neither table has a
status, there are two timestamps only, and a rejected proposal leaves only its
approval row, which no write consults.

**Deletion.** Deleting a Tomte leaves the skills scoped to it and every approval
row naming it.

## 10. Tests, Evals, and Benchmarks

I read the tests statically and installed, built and ran nothing. The screen put
`go.mod`, `go.sum` and the three `package.json` and lockfile pairs inside the
seven-day cooldown and found a `postinstall` in `desktop/package.json`. No test
is claimed to pass here.

There are 1,923 Go test functions in 270 files, 80 Vitest files and 26
Playwright specs. `ci.yml` runs `go test -race ./pkg/...`, `go test ./cmd/...`,
Vitest and the Playwright suite on pushes to `main` and on pull requests.

**Negative assertions on the skills read.**
`TestTomtePromptPrefixInjectsSkills` creates a skill scoped to the Tomte, a
shared one, a disabled one and one scoped to `tomte_other`. It asserts the first
two are in the prefix and fails on *"disabled skill injected"* and
*"foreign-scoped skill injected"*
(`cmd/workbench-server/tomte_skills_test.go:236-283`). Each `createSkill` fails
the test on a status other than 201 (`:65-71`), so the excluded skills exist.
`TestTomteSkillScopeFiltering` asserts exact ids and counts per Tomte on both
store queries (`pkg/store/tomte_skills_test.go:145-195`).

**The gate.** `TestTomteToolsHeldForTomteScope` asserts every mutating Tomte
tool is held in all three modes under a Tomte scope and free for a plain
unmanaged thread (`cmd/workbench-server/tomte_tools_test.go:542-570`).
`TestTomteSkillPolicyTiers` does the same for skills
(`cmd/workbench-server/tomte_skills_test.go:407-447`).
`TestTomteLaunchedThreadStaysHeld` covers the lineage
(`cmd/workbench-server/tomte_tools_test.go:718`).

**Missing.** No test injects a skill scoped to two Tomtes, and none asserts what
an event records for a soul edit. The memory client's tests in `pkg/agent` run
against fake HTTP servers and exercise code the workbench never configures. No
paper, benchmark or result is committed.

## 11. For Your Own Build

### Steal

- **Hold the proposal, show all of it, and let the reviewer edit it.** A modify
  verdict that replaces the arguments turns review into a chance to fix the
  instruction, not only to refuse it.
- **Key the self-edit rule on lineage.** A Tomte's launched threads carry its
  scope, so it cannot shed the rule by spawning a deputy
  (`cmd/workbench-server/tomtes.go:1114-1145`).
- **Expire pending holds on restart, loudly,** so a proposal never lands by
  default (`cmd/workbench-server/recovery.go:166-178`).
- **Reset a resumed harness session when its instructions change**, so a plugin
  cannot keep running on the old soul.

### Avoid

- **A scope list stored as JSON and compared as a string.** Use a join table or
  `json_each`; equality breaks as soon as a list has two members.
- **Two predicates for one scope.** Here the listing and the read disagree, and
  only one of them was tested with a list.
- **A review gate keyed on the writer's mode** for memory that other agents
  load. Gate on the target as well.
- **An event that names the record and not the change.**

### Fit

Fits one operator running several coding agents on one machine who wants
standing agents with instructions they can read, edit and approve. It is not a
recall system: nothing is learned from the work. Walk away if agents in
unmanaged threads must not be able to change what other agents are told every
turn.

## 12. Open Questions

- Whether a build outside this export wires `MemoryURL`; the `Deps` comment
  names a `cmd/agent` shell that is not in the tree
  (`pkg/agent/processor.go:742-744`).
- Whether the UI ever sends a multi-id `tomte_ids`; `web/src/TomteSkillsPanel.tsx`
  was not read.
- Who can write the data-directory and project skill folders that every native
  session loads.

## Appendix: File Index

| Path | Lines | Role |
| --- | --- | --- |
| `pkg/store/tomtes.go` | 213 | `tomtes` schema and CRUD |
| `pkg/store/tomte_skills.go` | 250 | `tomte_skills` schema, scope queries, `SkillMatchesTomte` |
| `pkg/store/decisions.go` | 357 | `approval_records` insert, compare-and-set decide, expire |
| `pkg/store/events.go` | 196 | `AppendEvent`, uncalled `PruneEventsBefore` |
| `pkg/store/store.go` | 2,025 | base schema, migrations, threads |
| `cmd/workbench-server/tomtes.go` | 1,941 | Tomte runtime, journal, prompt prefix, update, delete |
| `cmd/workbench-server/tomte_tools.go` | 984 | agent-facing Tomte and skill tools |
| `cmd/workbench-server/tomte_skills.go` | 217 | skill REST routes and validation |
| `cmd/workbench-server/policy.go` | 1,822 | classification, Tomte scope, `Decide` |
| `cmd/workbench-server/decisions.go` | 449 | hold registration and `handleDecide` |
| `cmd/workbench-server/sessions.go` | 1,402 | `applyTomteSoul`, scope binding |
| `cmd/workbench-server/harness_native.go` | 256 | the only non-test `agent.Deps` |
| `cmd/workbench-server/workbench_tools.go` | 124 | tool registration |
| `pkg/agent/memory.go`, `skills.go`, `tools.go`, `processor.go` | 439, 1,380, 564, 2,328 | unwired memory-service client and its guards |
| `cmd/workbench-server/tomte_skills_test.go`, `tomte_tools_test.go`, `tomtes_test.go` | 467, 767, 1,868 | skill, gate and Tomte tests |
| `pkg/store/tomte_skills_test.go` | 236 | scope queries |

Read in part: `cmd/workbench-server/trust_leases.go`, `interop.go`,
`mcp_bridge.go`, `auth.go`, `threads.go`, `messages.go`, `skills.go`,
`recovery.go`, `web/src/HeldCards.tsx` and `pkg/tools/childenv.go`. Not read:
the sandbox, opsd, forge, voice, loops and scheduler bodies, the web UI beyond
`HeldCards.tsx`, `web/dist`, and the Playwright specs.

### Recorded searches

Run with `git grep` at the tree root of the pinned checkout.

- `git grep -n -E 'MemoryURL:|Episodic:|Bootstrap:|Intuition:|MemoryToolsEnabled:' -- '*.go' ':!*_test.go'` — two hits, `pkg/tools/git.go:67` and `:79`, inside the git-clone tool's own constructor, whose only caller is `ConfigureToolRegistry`; control `git grep -c -E 'MemoryURL:' -- pkg/agent/policy_test.go` — 2.
- `git grep -n 'ConfigureToolRegistry(' -- '*.go'` — the definition at `pkg/agent/tools.go:367` and five calls in `pkg/agent/tools_test.go`.
- `git grep -n 'session-state' -- '*.go'` — two lines, both requests, at `pkg/agent/memory.go:35` and `:63`; no handler.
- `git grep -n -i -E 'tombstone|rejected_value|denylist|blocklist' -- pkg/store cmd/workbench-server/tomtes.go cmd/workbench-server/tomte_tools.go cmd/workbench-server/tomte_skills.go` — no match; control `git grep -c -i 'archived_at' -- pkg/store/store.go` — 30.
- `git grep -n -i -E 'valid_from|valid_to|valid_at|valid_until|invalid_at|effective_(from|at)' -- '*.go'` — no match; control `git grep -c -E 'updated_at' -- pkg/store/tomtes.go` — 5.
- `git grep -n -i -E 'status|verified|candidate|confidence' -- pkg/store/tomtes.go pkg/store/tomte_skills.go` — no match; control `git grep -c -E 'enabled' -- pkg/store/tomte_skills.go` — 12.
- `git grep -n -E 'event\("tomte_skill' -- '*.go'` — no match; control `git grep -c -E 's\.event\("tomte\.' -- cmd/workbench-server/tomtes.go` — 16.
- `git grep -n 'PruneEventsBefore(' -- '*.go' ':!*_test.go'` — the definition only, `pkg/store/events.go:66`.
- `git grep -n -E 'decideWithHook\(|decisions\.decide\(' -- '*.go' ':!*_test.go'` — `cmd/workbench-server/decisions.go:174`, `:182`, `:405` and `:412`, all inside `decide`, `decideWithHook` or `handleDecide`.
- `git grep -n 'ListEnabledTomteSkillsForTomte' -- '*_test.go'` — three calls in `pkg/store/tomte_skills_test.go`, each over skills scoped to at most one id.
- `git grep -n -i -E 'arxiv|bibtex|@article|@inproceedings|doi\.org|CITATION' -- . ':!web/dist' ':!**/package-lock.json'` — three hits, two prompts in `.workbench/packs/workbench-dev.workbench-pack.json` asking for `file:line` citations and a roadmap line about citations; control `git grep -c -i 'tomte' -- README.md` — 4.
- `git ls-files | grep -i -E '(^|/)(agents|claude|gemini)\.md$|cursorrules|copilot-instructions'` — no file; control `git ls-files | grep -c -i -E '(^|/)readme\.md$'` — 2.

## History

**2026-12-19** — [`c628697ce853b41c9e7ce0785a6b379f75815f61`](https://github.com/sovereignty-labs/hirdforge-workbench/commit/c628697ce853b41c9e7ce0785a6b379f75815f61) — first report, at the head of `main`, a changelog commit dated 19 December 2026, three commits after the `v0.1.0-alpha` initial public export. Three marks: `scope_enforced`, `human_review` with the unmanaged-writer limit, and `negative_eval`. Screened before reading: no auto-run surface, eight dependency files inside the seven-day cooldown, one `postinstall` in `desktop/package.json`, and floating ranges under committed lockfiles. Read only; nothing installed, built or run.
