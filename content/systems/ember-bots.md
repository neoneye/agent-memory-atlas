---
title: "Ember Bots"
eyebrow: "Desktop agent workspace"
description: "Kiln injects keyword rules across projects on chat submission, while scheduled prompts and new worker briefs follow separate paths."
root: ../..
page_kind: system
source_name: "noemit/ember-bots"
source_url: https://github.com/noemit/ember-bots
archive_name: "noemit--ember-bots"
revision: c905afbe01ad7c8817472cb49f20ae70291e427d
revision_url: https://github.com/noemit/ember-bots/commit/c905afbe01ad7c8817472cb49f20ae70291e427d
analyzed_at: 2026-12-31
licence: "MIT for the software. Ember reserves its branding and visual assets."
size: "1,088 tracked files. The 75 TypeScript files under packages/kiln/src total 21,197 lines."
activity: "429 commits under 5 author names from 5 November to 30 December 2026."
tests: "78 .test.ts files under packages/kiln/test. I read the tests without running them."
capabilities: "scope_enforced, audit_log, negative_eval"
capability_evidence:
  scope_enforced: "Worker reports | packages/kiln/src/sessions.ts:352-370,882-885,914-936,1330-1335,1360-1398 | Spawn stores creator and lead. Before results, crewState checks the owner, worker and local lead on supervisor references | packages/kiln/test/flatWorkers.test.ts:89-125,175-182"
  audit_log: "Worker reports | packages/kiln/src/sessions.ts:835-867 | The same commit that sets the report appends hearth.task-completion with the worker claim and hearth.thread-result with its identity. Covers explicit outcomes | packages/kiln/test/taskLifecycle.test.ts:78-106,285-298"
  negative_eval: "Worker reports | packages/kiln/src/sessions.ts:659-672,683-699,914-936 | crewEntryText must return a failure and omit a stale success from the same entry in a constructed on-failure case | packages/kiln/test/crewDelivery.test.ts:133-141"
stack_storage: "sqlite, files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "Keyword rule, project guide and versioned worker report"
  storage: "Kiln SQLite documents and entries, plus Markdown guides"
  retrieval: "All enabled substring hits on HTTP input. Workers return reports by name or unread first"
  write: "HTTP rule edits and explicit worker outcomes committed inline"
  update_delete: "Patch or remove the rule. Reopen clears the live report and advances the assignment"
  scoping: "Rules span the store. Supervisor reads check worker membership"
  integration: "Electron sends prompts to Kiln. The session tool retrieves worker claims"
  background: "Scheduler admits prompts directly. Supervisor sends result notices"
  trust: "First read labels a claim unverified. A receipt records retrieval"
  strengths: "A stale receipt cannot mark the replacement result read"
  risks: "A rule can follow a keyword across projects yet miss a scheduled run in its own project"
---

## 1. Executive Summary

Ember Bots is a desktop workspace for directing several agents. Its bundled harness, Kiln, can remember a launch date and supply it when someone mentions the launch in a fresh chat. The rule reaches chats in other projects on the same Kiln, yet a scheduled job in the original project can miss it entirely.

Workers have a different memory. A coordinator can retrieve a worker's claim, inspect its evidence and reopen the assignment. The scope check, mutation history and negative retrieval test in this report all concern worker reports. They give no assurance about the keyword rules.

**Licence.** The scope notice in `LICENSE` excludes Ember branding and visual assets, including generated character artwork. `README.md` under *Brand and visual assets* reserves the bot designs while keeping the renderer source under MIT. Kiln has its own MIT grant in `packages/kiln/LICENSE`.

## 2. Mental Model

Suppose an operator saves “Launch is on 3 May” under `launch`. A chat about a *launcher* also qualifies. Kiln copies the date into the conversation before the input. The desktop transcript omits that copy, so someone reviewing the chat can see the question and answer without the date that informed it.

Changing the rule to 8 May changes what the next match supplies. A previous injection holds its own text. The same rule id can therefore explain 2 different dates in one conversation (`context.ts:92-118,139-143,186-201` under `packages/kiln/src/`).

```mermaid
%% caption: Editing the rule changes the next match. A previous conversation entry keeps the date it received.
flowchart TD
    A["Save launch rule<br/>3 May"] --> B["Chat mentions launcher"]
    B --> C["Match launch"]
    C --> D["Write 3 May into<br/>conversation context"]
    D --> E["Admit chat input"]
    E --> F["Edit same rule<br/>to 8 May"]
    F --> G{"Where is the date read?"}
    G -->|Past entry| H["Stored copy<br/>3 May"]
    G -->|Next match| I["Live rule<br/>8 May"]
```

## 3. Architecture

The desktop ships a local Kiln. An operator can also connect to a standalone host. Kiln opens `hearth.sqlite` under its configured home through `@earendil-works/pi-durable` 1.7.0. Its HTTP server checks a bearer token before routing rule and conversation requests (`packages/kiln/package.json`, `config.ts:77-90`, `index.ts:119-177`, `server.ts:169-191`, `server/http.ts:182-188`).

Saving and matching rules needs neither an embedding service nor a provider key. Answering needs a model, which can run locally through Ollama. A project guide is editable on disk. For rules the operator can inspect and repair the live list through `/context-rules` (`README.md`, `server/routes/tasks.ts:61-92`).

Kiln runs `backupDatabase` at startup and every 24 hours. It checks SQLite integrity and table presence, then prunes dated snapshots to 30. A snapshot taken before a deletion can contain the removed text (`index.ts:48,279-288`, `backup.ts:6-35,64-117`).

## 4. Essential Implementation Paths

Paths below start at `packages/kiln/src/` unless otherwise indicated.

| Operation | Follow the state change |
| --- | --- |
| Save a rule | `server/routes/tasks.ts` → `parseContextRuleInput` → `createContextRule` in `context.ts`. The commit increments `sequence` and appends the rule. |
| Match a chat | Repository root `src/piApi.ts:708-745` → `server/routes/conversations.ts:273` → `handleConversationAction` → `inputTextOf` → `injectContextForInput`. |
| Edit or remove | `updateContextRule` patches the object by id. `deleteContextRule` filters the array. Both operate on `ContextRulesDoc`. |
| Delegate | `registry.ts:75-83` installs `Sessions`. The spawn branch of `sessions.ts` records the requester, supervisor and assignment before submitting the brief. |
| Save a finding | `SessionTool` checks `workerAssignment`, the task version and pending input before writing `entry.completion` and `entry.report` in one commit (`sessions.ts:826-870`). |
| Recall and correct | `crewState` resolves membership. `results` formats the claim, then `recordRetrieved` records its version. `reopen` calls `submitCrewMessage` and `rearmWorker`. |

## 5. Memory Data Model

The harness stores one `hearth.context-rules` document at session scope. Its snapshot takes no conversation id. Each `ContextRule` holds `id`, `keywords`, `text`, `enabled` and `createdAt`. A new conversation in the same store can read an existing rule (`context.ts:18-49`).

Despite its name, `hearth.sessions` belongs to a conversation. Its `items` map holds the crew. A nested request gives the supervisor a reference to the requester's record through `taskOwner`. A fork starts with an empty crew (`sessions.ts:322-330,1360-1398`).

A worker's assignment version combines its conversation id with `taskAt` or `spawnedAt`. A completion carries a summary, evidence, remaining work, outcome, task version, timestamp and request id. These clocks date assignments and writes. Neither record models when the asserted fact was true (`threadResults.ts:3-6`, `sessions.ts:855-864`).

## 6. Retrieval Mechanics

**A keyword selects every matching rule.** Kiln joins text parts with no separator and lowercases both sides of a substring comparison. One hit selects the whole rule once. Array order determines injection order. Each body can occupy 20,000 UTF-16 code units and the loop submits every match without a combined token budget (`images.ts:128-138`, `context.ts:44-75,186-201`).

**Project guidance has its own lookup.** `createAgentsMdSection` tries `AGENTS.md`, `AGENTS.MD`, `CLAUDE.md` and `CLAUDE.MD` in the working directory, then in Kiln's home. The first nonempty read wins. Choosing a project guide leaves the store-wide keyword list intact (`agents.ts:32-61`, `registry.ts:80-83`).

**A stored reference alone cannot grant access.** For a `taskOwner` reference, `crewState` resolves the owner's key, checks the worker id and both creator fields, then requires a local lead matching the reader. Direct entries come from the reader's own crew document. This is the scope check on report retrieval (`sessions.ts:352-370,882-885`).

Without a name, `session results` sorts unread claims first, then by time, and takes 5. Naming a worker selects that entry directly, even with `unread: true`. `crewEntryText` limits report text to 8,000 code units and includes a thread link for a regular report (`sessions.ts:169-170,659-675,914-951`).

## 7. Write Mechanics

An authenticated client supplies the text. Kiln trims keywords, keeps up to 50 of at most 80 code units each and defaults `enabled` to true. A successful commit makes the rule available to the next snapshot. I found no extraction job or periodic rewrite of the rule list (`context.ts:53-90`).

An empty keyword array or blank replacement body on PATCH leaves that field unchanged. Disable the rule to pause it. DELETE removes the id from the live list. A client can submit the same text under a fresh id. The deletion records no rejected value (`context.ts:68-118`).

**Each hit adds an awaited write before input admission.** Kiln checks for an admitted retry and an explicit busy refusal first. It submits each context entry separately, then opens the transaction that admits the input. A failure between those operations could leave context without the matching question (`server/routes/conversationActions.ts:96-139,188-234`).

**Worker corrections advance the version.** Reopening clears the live completion and reports, and advances `taskAt` by at least 1 even if the clock has not advanced. A delayed completion naming the old task fails the version check (`sessions.ts:514-550,577-594,841-853,1061-1076`).

## 8. Agent Integration

The path into Kiln determines whether the rule runs.

| Input | Where it enters | Keyword lookup |
| --- | --- | --- |
| Desktop chat | `piSendPrompt` posts `type: input` to `/conversations/:id/submit` | Yes, for nonblank text |
| Scheduled run | `scheduler.ts:367-386` calls `conversation.admit` inside the run transaction | Bypasses the HTTP handler |
| Initial worker brief | `sessions.ts:1410-1416` calls `handle.submit` on the new conversation | Bypasses the HTTP handler |

`contextEntry` puts the rule id and raw text in `data`. Its `model` field carries a user-role message with a preamble identifying the injection. The desktop maps `pi.user` and `ember.guest-input` to human messages and skips `hearth.context` (`context.ts:125-143`, repository root `src/lib/piMapping.ts:821-884`).

A worker notification can carry identifiers while the claim stays available on demand (`threadSupervisor.ts:138-155`). `session read` returns up to 12 transcript entries with up to 2,000 code units of evidence each. A coordinator can inspect that page without consuming the report's unread flag (`threadResults.ts:8-30`, `sessions.ts:1035-1058`).

## 9. Reliability, Safety, and Trust

**A read receipt belongs to a result version.** Kiln formats the answer before marking it read. If another report replaces it between those steps, `recordRetrieved` compares request ids and leaves the replacement unread. The supervisor and requester share that receipt (`sessions.ts:935-946`, `threadResults.ts:24-30`).

**The mutation history covers explicit worker claims.** In the same commit as the live write, Kiln appends `hearth.task-completion` with the full claim to the worker and `hearth.thread-result` with identifying metadata to the owner. Reopening clears the live answer while the completion entry survives. A `hearth.context` entry instead records use of a rule. It cannot reconstruct edits between matches (`sessions.ts:855-867`, `context.ts:92-118,139-143`).

**Retrieval changes the warning.** The first result calls the worker claim unverified. The next says *previously retrieved*. Both reads return the text. The report's outcome describes task progress and a rule's `enabled` flag controls delivery. I found neither a truth verdict that withholds a claim nor a pending memory that requires independent human approval (`sessions.ts:659-672,826-870`, `context.ts:44-49`).

## 10. Tests, Evals, and Benchmarks

I read the committed tests under `packages/kiln/test/`. I did not run Ember, Kiln or their tests. I found a transcript benchmark in `scripts/benchmark-transcript.ts` and no linked project paper or memory benchmark result.

- **What reached the model.** `context.test.ts:65-97` checks the rule body and preamble in `conversation.context()` and separately checks the stored entry. A data-only write would fail the first check.
- **What the matcher test misses.** The disabled rule uses `seo`. The input contains `VEDIC`. Removing the enabled check would leave the expected result unchanged (`context.test.ts:56-63`).
- **What must stay out.** `crewDelivery.test.ts:133-141` gives `crewEntryText` both a failure and a stale silent success. It requires the failure and excludes the success. This tests the selector used by `results`. The fixture constructs both fields together, while the supervisor normally clears the silent copy on a shown report (`crew.ts:455-489`).
- **What survives replay.** `taskLifecycle.test.ts:285-298` expects 66 completion events beside 64 retained call receipts. Replaying the evicted first call must leave the count at 66. `threadCoordination.test.ts:250-260` checks a stale read against a replacement result.
- **What survives a restart.** `flatWorkers.test.ts:250-274` closes SQLite after a subscription and completes the assignment after reopening. It requires the supervisor to resolve the summary and the requester to receive exactly 1 result event and 1 notice across 2 ticks.
- **Which reads and writes are refused.** `flatWorkers.test.ts:89-125,175-182` exercises supervisor access and a stale lead. `wire.test.ts:950-993` expects a busy refusal to leave no context entry. That check covers refusal before injection.

## 11. For Your Own Build

### Steal

Give each assignment a version. Record the version the reader actually received and compare it with the live version before marking anything read. Keep completion history separate from the bounded set of retry receipts.

### Avoid

Putting recall in one transport handler makes prompt origin part of memory policy. Send the same keyword through chat, scheduling and delegation. Assert the intended text in each resulting model context. Include a second project and a disabled rule with the same keyword as a live one.

### Fit

A single operator can maintain a short shared glossary for several bots on one machine. A team with different release calendars per repository needs a project key on the rules. A workflow with frequent reassignment has more to borrow from the worker result protocol.

## 12. Open Questions

- After compaction, which injected dates survive in a resumed conversation when the live rule has changed?
- If Kiln stops after a context write and before input admission, how many copies reach the model when the desktop retries the same request id?

## Appendix: File Index

- **Storage and recovery** — `packages/kiln/src/config.ts`, `index.ts`, `backup.ts`.
- **Rules and prompt assembly** — `packages/kiln/src/context.ts`, `agents.ts`, `server/routes/tasks.ts`, `server/routes/conversationActions.ts`.
- **Background work and reports** — `packages/kiln/src/scheduler.ts`, `sessions.ts`, `crew.ts`, `threadResults.ts`, `threadSupervisor.ts`.
- **Client** — `src/api.ts`, `src/piApi.ts`, `src/lib/piMapping.ts`.
- **Tests** — `packages/kiln/test/context.test.ts`, `wire.test.ts`, `crewDelivery.test.ts`, `flatWorkers.test.ts`, `taskLifecycle.test.ts`, `threadCoordination.test.ts`.

### Recorded searches

I ran these from the root of the pinned checkout.

```sh
git grep -nE 'context-rules|ContextRule|matchingRules|injectContext|contextRules|hearth.context'
git grep -nE 'crewReportText\(|crewEntryText\(|injectContextForInput\(|contextEntry\(|ContextRulesDoc|hearth.task-completion'
git grep -n -i -E 'context.rules|ContextRule|injectContext|matchingRules|hearth.context|ruleId|taskOwner|hearth.task-completion|hearth.thread-result|silentReport|threadTask|recordRetrieved'
git grep -inE 'tombstone|rejected.value|supersed|bitemporal|valid_from|valid_until|trust.state|audit.log|verified.at|retract|reject.*rule|rule.*reject|context.rule'
git grep -n -i -E 'arxiv|bibtex|@article|@misc|citation|doi[.:/]|locomo|longmemeval|leaderboard|benchmark'
git ls-files | grep -i -E 'citation|paper|bench|eval'
```

## History

**2026-12-31** — [`c905afbe01ad7c8817472cb49f20ae70291e427d`](https://github.com/noemit/ember-bots/commit/c905afbe01ad7c8817472cb49f20ae70291e427d) — First reading. Scope and mutation history cover [worker reports](#6-retrieval-mechanics). The [negative case](#10-tests-evals-and-benchmarks) selects between 2 outcomes in a test fixture. I screened the checkout before reading. The 1 auto-run finding was a README plugin manifest containing metadata. The screen also flagged 4 dependency surfaces inside the cooldown and 1 manifest with floating ranges. I installed and ran nothing from the checkout.
