---
title: "LocalMaxxer"
eyebrow: "Scheduled desktop agents"
description: "Each MaxxBot carries one report into a fresh chat, even after its owner changes the job or switches folders."
root: ../..
page_kind: system
source_name: "LocalMaxxer/LocalMaxxer"
source_url: https://github.com/LocalMaxxer/LocalMaxxer
archive_name: "LocalMaxxer--LocalMaxxer"
revision: e8f3840cabc71c52185e817070ef6dfb2c8b302d
revision_url: https://github.com/LocalMaxxer/LocalMaxxer/commit/e8f3840cabc71c52185e817070ef6dfb2c8b302d
analyzed_at: 2026-12-31
licence: "MIT"
size: "457 tracked files. The 89 TypeScript files under app/src total 42,309 lines."
activity: "18 commits under 1 author name from 15 to 30 December 2026."
tests: "I found no committed test of report recall. I read the code without running LocalMaxxer."
capabilities: "scope_enforced"
capability_evidence:
  scope_enforced: "MaxxBot reports | app/src/renderer/chat.ts:293,3198-3207,3945-3954,3998-4011, app/src/renderer/bots.ts:77-89 | runJob stamps the bot id on the fresh chat. Both jobFinished and run select the stored job by chat.jobId. botNote reads that bot's last report | none"
stack_storage: "files"
stack_retrieval: ""
stack_source: "reviewed"
matrix:
  memory_unit: "One report per bot, plus handoffs within a cycle"
  storage: "Shared chats.json snapshot with backup or PIN-protected vault.bin"
  retrieval: "Match bot id to chat.jobId and inject last into the system message"
  write: "Keep the first 4,000 UTF-16 code units of a completed answer"
  update_delete: "Overwrite on success with a nonempty answer. Removing the bot drops the live entry"
  scoping: "Bot id persists across changes to the task and folder"
  integration: "Electron renderer builds the prompt for a local Rust engine"
  background: "Desktop scheduler checks every second. Snapshot writes wait for 400 ms of quiet"
  trust: "Prompt labels the prior report old and asks for a fresh check"
  strengths: "A question or failed run preserves the last usable answer"
  risks: "A reassigned bot takes its previous job’s report into the new task"
---

## 1. Executive Summary

LocalMaxxer runs scheduled agents called MaxxBots on a desktop. Each bot starts its next job in a fresh chat with one report from a previous run. A failed attempt leaves that report available. So does changing the assignment, which means a bot moved to a different project can start with the old project's findings.

## 2. Mental Model

Suppose a bot reports 3 overdue invoices on Monday. On Tuesday it asks which account to check. On Wednesday the run ends in error. Thursday's run can open with Monday's figure even though the bot has a Wednesday end time and an error status.

The report belongs to the bot. The status describes the attempt. Only a completed run with a nonempty answer that passes the question check replaces the report. The prompt calls the report old and asks the model to check again (`app/src/renderer/chat.ts:3984-4029`, `app/src/renderer/bots.ts:86`).

```mermaid
%% caption: A later attempt can change the bot's status while leaving Monday's report in the next prompt.
flowchart TD
    A["Monday report<br/>3 overdue invoices"] --> B["Save report on bot"]
    B --> C["Tuesday asks<br/>which account"]
    C --> D["Wednesday ends<br/>in error"]
    D --> E["Thursday starts<br/>a fresh chat"]
    E --> F["Look up bot by id"]
    F --> G["Read Monday's report"]
    G --> H{"Nonempty answer<br/>without a question<br/>on a successful run?"}
    H -->|Yes| I["Replace report"]
    H -->|No| J["Keep Monday's figure"]
```

## 3. Architecture

The Electron renderer owns the schedule and the collection of bots. The main process saves the collection alongside chats and cycles. A Rust engine runs the model. The release installers target Windows, Linux and Apple Silicon Macs. After model download, a local task can reuse a report offline. Web tools need connectivity (`README.md`, `app/package.json`, `engine/Cargo.toml`, `app/src/renderer/app.ts:149-150`).

Without an app PIN the main process writes readable JSON under Electron's `userData` directory. With a PIN it writes an encrypted `vault.bin`. The renderer exposes the same `store.load` and `store.save` calls for both. If the initial book migration fails its round trip, the store can fall back to local storage (`app/src/main/main.ts:182-209,1134-1166`, `app/src/main/vault.ts:47-49,147-151`, `app/src/renderer/store.ts:28-79`).

## 4. Essential Implementation Paths

Paths in this table start at `app/src/renderer/`.

| Operation | Follow the code |
| --- | --- |
| Restore | `chat.ts:293` loads `jobs`. The object spread in `bots.ts` → `upgrade` preserves `last`. |
| Start | The Run button calls `startBot`. The 1-second `tickJobs` timer checks `jobs.ts` → `nextRun`. Both reach `chat.ts` → `runJob`. |
| Recall | `chat.ts:3945-3963` calls `wipeBot` and creates a chat with `jobId`. `run` resolves that id and passes the bot to `bots.ts` → `botNote`. |
| Deliver | `chat.ts:3175-3187,3264` puts the note before chat history in the generation request. |
| Save | `chat.ts:4866-4869` routes a completed response to `jobFinished`. It selects the job, updates its fields and calls `saveJobs` → `store.ts` → `flush`. |
| Reassign | `maxxbot.ts` → `keepBot` calls `chat.ts:929-950` → `putBot`, which updates selected fields in place. |
| Remove | `chat.ts:3674-3710` → `removeBot` drops matching chats, removes the job and prunes references from cycle steps. |

## 5. Memory Data Model

`Bot extends Job` adds `last?: string`. The inherited `id` identifies the owner. The inherited `lastRun`, `lastEnd`, `lastStatus` and `count` describe work. The string carries neither a source run id nor a timestamp. A reader cannot date Monday's figure from Thursday's job record (`app/src/renderer/bots.ts:4-14`, `app/src/renderer/jobs.ts:25-44`).

A `Cycle` stores ordered steps with a bot id and a message to pass on. During execution a `Baton` carries a sender name, result, paths, message and optional prior reports. The renderer holds it on `cycleRun`, separately from the saved cycle definition (`bots.ts:16-32,64-75`, `chat.ts:295-307,4031-4037`).

## 6. Retrieval Mechanics

**The read boundary is the bot id.** The renderer searches the shared jobs array for `b.id === chat.jobId`. It supplies that bot's nonempty `last` inside `<last>` on a normal agent run. Matching does not depend on the wording of the request or the selected folder (`chat.ts:3198-3207`, `bots.ts:77-89`).

The editor lets a person change both prompt and folder. Saving those edits leaves `last` intact. The next run can therefore pair a new folder instruction with an old invoice count. A second bot with the same display name gets its own lookup (`maxxbot.ts:492-497,524-536`, `chat.ts:929-950`).

**A cycle has a separate sharing rule.** If bot A hands work to B, B gets A's result in `<report>`, prior steps in `<earlier>` and B's own saved text in `<last>`. The handoff takes the full selected answer even when the stored copy is shorter. A qualification near the end can reach B and be missing when A runs again (`chat.ts:4010,4031-4037`, `bots.ts:82-87`).

## 7. Write Mechanics

`jobFinished` takes the last nonblank text step after the final tool step, falling back to the message text. It trims the result. For a `done` run, `questionIn` looks for a line beginning with `QUESTION:` allowing leading punctuation and ignoring case. It returns a question only if text follows the marker (`chat.ts:4004-4011`, `bots.ts:58-62`).

A qualifying answer overwrites `last` with `said.slice(0, 4000)`. That is a prefix measured in UTF-16 code units. The request for at most 5 sentences is a prompt instruction. The bot can reuse the new value immediately without a separate extraction call.

Disk persistence lags behind. Each save to the shared snapshot resets a 400 ms timer. When it fires, `write` serializes the whole shared snapshot. Further saves can extend the wait. The timer rewrites even unchanged jobs, so the cost includes the rest of the user's chat history (`store.ts:1-23,65-76`).

## 8. Agent Integration

The bot receives its instructions and previous output automatically. The main engine dispatch parses system messages and calls `generate_agent`, which inserts tool instructions ahead of the bot's note. On the Qwen 4 path, `chat_prompt_full` encodes that system message before the user turn (`engine/src/main.rs:825-869`, `engine/src/runtime.rs:3677-3682,3805,4825-4841`, `engine/src/tokenizer.rs:1461-1499`).

A selected skill follows a different rule. The editor saves a procedure by id. Each run reads the corresponding `SKILL.md` and places its body in `<skill>`. Editing that file changes what the bot will be told to do while the previous report describes what happened under the old instructions (`app/src/renderer/maxxbot.ts:430-457`, `app/src/main/main.ts:1092-1093`, `app/src/main/skills.ts:146-175`).

## 9. Reliability, Safety, and Trust

**A question pauses work.** The renderer keeps the interrupted cycle in `asking` and can resume it when a reply completes in that chat. It saves the `ask` status. I found no restoration of the pending baton from that status on startup (`chat.ts:293-297,3984-3995,4012-4029`).

**Completion admits the report automatically.** The question asks for missing input. The tool approval check governs actions. Neither asks a person to accept a report before it enters memory. The next read checks for text even when the last attempt ended in error. I found no trust state or separate fact-validity interval on that path (`engine/src/runtime.rs:3143`, `bots.ts:86`).

**Deletion changes the live collection.** Files the bot made in its working folder remain. In the plain store, `saveBook` rotates the preceding snapshot to `chats.json.bak`. If the primary file becomes unreadable, `loadBook` can recover a snapshot containing a removed bot. Rotation provides recovery, with neither an append-only mutation history nor a durable record of rejected text (`chat.ts:3700-3710`, `app/src/main/main.ts:184-209`).

## 10. Tests, Evals, and Benchmarks

The README reports inference speed. The app manifest defines build and typecheck scripts. I found no paper about LocalMaxxer or committed case checking which prior report appears in a populated prompt at this pin. I did not run the app, its engine or benchmarks.

Three tests would distinguish the behaviors a user can easily confuse.

- Give 2 bots the same name and different reports. Reload, start one and assert its own text is present and the other text absent.
- Save a report, ask a question, then cancel a run. Check the original report alongside the new status. Complete a fresh run and check that its answer replaces the original.
- Put a unique word after 4,000 ASCII characters. Check that the next bot receives it in the handoff and that the writer's next run receives the prefix without that word.

## 11. For Your Own Build

### Steal

Keep a successful result separate from the outcome of the latest attempt. Save the producing run id and completion time with the result so the next run can say how old it is.

### Avoid

When an operator changes the job or folder, offer to clear the report. Show the previous task alongside the saved text before carrying it forward. If a final caveat can reverse the conclusion, reserve space for it when shortening the report.

### Fit

This suits one person running recurring desktop checks where the bot can inspect the original files again. A team that must explain a sequence of decisions will need retained evidence and a way to trace each report to the assignment that produced it.

## 12. Open Questions

- How often does the model repeat a stale figure when the source has changed and the prompt asks for a fresh check?
- At what cycle length do accumulated handoffs crowd out the working context on a small local model?

## Appendix: File Index

| Concern | Files |
| --- | --- |
| Bot and cycle state | `app/src/renderer/bots.ts`, `app/src/renderer/jobs.ts`, `app/src/renderer/crew.ts` |
| Editor, schedule, capture and injection | `app/src/renderer/maxxbot.ts`, `app/src/renderer/chat.ts` |
| Persistence | `app/src/renderer/app.ts`, `app/src/renderer/store.ts`, `app/src/main/main.ts`, `app/src/main/vault.ts` |
| Procedure and prompt | `app/src/main/skills.ts`, `engine/src/main.rs`, `engine/src/runtime.rs`, `engine/src/tokenizer.rs` |
| Build and evaluation surfaces | `app/package.json`, `.github/workflows/release.yml`, `README.md` |

### Recorded Searches

```sh
git grep -inE 'botNote|[bj][.]last([^[:alnum:]_]|$)|jobFinished|asking|cycleRun|baton|wipeBot|saveJobs|lastStatus'
git grep -niE 'tombstone|rejected.value|supersed|valid_?from|valid_?to|recorded_?at|verified|approval|approve|trust.state|audit|mutation.log|adjudicat|corroborat|review|retract|expire|forget|consolidat'
git grep -niE '#\[test\]|#\[cfg\(test\)\]|node:test|describe\(|assert[.(]|assert_eq!|benchmark|expect\(|(^|[^[:alnum:]_])it\('
git ls-files | grep -iE 'test|spec|bench|eval|citati|paper|[.]md$'
git grep -niE 'arxiv|bibtex|@article|@misc|citation|doi[.:]|leaderboard|scorecard|longmemeval|locomo|tok/s'
```

## History

**2026-12-31** — [`e8f3840cabc71c52185e817070ef6dfb2c8b302d`](https://github.com/LocalMaxxer/LocalMaxxer/commit/e8f3840cabc71c52185e817070ef6dfb2c8b302d) — Initial reading. The [bot id lookup](#6-retrieval-mechanics) earns scope enforcement. I screened the checkout before reading it. The screen found 0 auto-run surfaces, 1 build-time script, 4 dependency files inside the cooldown and 0 floating surfaces. I installed and ran nothing from LocalMaxxer.
