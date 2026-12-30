---
title: "Meelin"
eyebrow: "Coding agent with checkout-aware recall"
description: "Meelin checks files and symbols before injecting project notes, but repeating an old statement can reverse a correction."
root: ../..
page_kind: system
source_name: "arkapravasinha/meelin"
source_url: https://github.com/arkapravasinha/meelin
archive_name: "arkapravasinha--meelin"
revision: 98aba6172c249b7b7d793de325f74adb3dbfea1d
revision_url: https://github.com/arkapravasinha/meelin/commit/98aba6172c249b7b7d793de325f74adb3dbfea1d
analyzed_at: 2026-12-30
licence: "MIT"
size: "181 tracked files. The 77 TypeScript files under src/ total 14,818 lines."
activity: "39 commits under 1 author name from 28 to 30 December 2026."
tests: "33 Bun test files. I read the relevant tests and recounted the published memory trials without running Meelin."
capabilities: "tombstone, trust_state, audit_log, human_review, negative_eval"
capability_evidence:
  tombstone: "AGENTS.md rule proposals | src/agentsmd.ts:236-263,279-294, src/study.ts:227 | decideProposal saves dismissed entries. proposeRule checks all prior rule texts after cleanLine even when collectProposals supplies a different source key. Ordinary note recall remains independent | tests/agentsmd.test.ts:183-188"
  trust_state: "AGENTS.md rule proposals | src/agentsmd.ts:236-251,279-294,336-345, src/agent.ts:146 | An open proposal can become accepted or dismissed. decideProposal admits only open records and writes the instruction on acceptance. rootInstructions reads the resulting file | tests/agentsmd.test.ts:166-188"
  audit_log: "workspace notes | src/brain.ts:46,154,196,290,373, src/db.ts:135-138,285-286 | emit appends memory.created, memory.updated, memory.promoted and memory.shared events to SQLite. Direct forget and reinforcement lack matching events | none"
  human_review: "AGENTS.md rule proposals | src/agentsmd.ts:364-379, src/tools.ts:85-93,574-575, src/approvals.ts:49-61, src/cli.ts:540,779, src/server.ts:110-123,413 | The agent can propose. Its shell is marked MEELIN_AGENT and personOnly guards accept and dismiss. CLI and dashboard decisions feed decideProposal | tests/agentsmd.test.ts:166-188 exercises disposition directly"
  negative_eval: "workspace notes | tests/learning.test.ts:189-195, tests/rules.test.ts:36-41 | An exact recall array contains the replacement alone, then the original alone after deletion. A separate rules query requires just the new decision | tests/learning.test.ts:189-195, tests/rules.test.ts:36-41"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "Typed note, titled wiki page, proposed project rule or skill"
  storage: "SQLite with FTS5 and typed links, Markdown instructions and playbooks"
  retrieval: "BM25, checkout checks and graph expansion for notes. Optional vectors for documents and skills"
  write: "Immediate remember tool, CLI and MCP writes, deferred reflection and study"
  update_delete: "Reinforce matching words, order similar notes, replace or mute by edge. Deleting a successor can restore its predecessor"
  scoping: "Separate workspace databases plus global, shared and connected stores"
  integration: "Coding harness system prompt, CLI, dashboard and stdio MCP"
  background: "Session claims and retries, folder study, decay and global promotion"
  trust: "Review and dismissal govern proposed AGENTS.md rules. Source notes stay independently eligible"
  strengths: "A merge can make advice relevant again without another model call"
  risks: "A repeated note can reverse a replacement. Promoted copies age independently"
---

## 1. Executive Summary

Meelin is a local coding agent that saves project notes and checks their file and symbol references against the checkout where the agent will work. A merge can restore a note's rank without a model call. A person can dismiss a proposed project rule and still have the agent receive the same advice on every run.

The distinction matters when deciding what to edit. The proposal controls publication in `AGENTS.md`. The original decision has its own id, its own recall path and a separate off switch.

## 2. Mental Model

Suppose an agent records “Use tabs” as a project decision without attached files. It can reach the next prompt even on an unrelated task. In a project with a managed guide, Meelin can also ask to put that decision in the project's instructions.

Accepting publishes a line that a person may reword. Dismissing prevents another proposal with the same cleaned text. Either way the note retains its own wording. For a change to spaces, check both the instructions and the underlying note.

```mermaid
%% caption: Dismissing a rule keeps it out of the managed guide. The source decision can reach the same prompt through recall.
flowchart TD
    A["Agent saves a decision<br/>Use tabs"] --> B["Live project note"]
    B --> C["Study proposes<br/>a guide rule"]
    C --> D{"Human decision"}
    D -->|Dismiss| E["Keep text to block<br/>another proposal"]
    D -->|Accept| F["Write the rule<br/>to AGENTS.md"]
    F --> G["Load project instructions"]
    B --> H["Recall as one of<br/>4 project rules"]
    H --> I["Next system prompt"]
    G --> I
```

## 3. Architecture

The TypeScript CLI runs on Bun. The npm package includes Bun as a dependency. `meelin setup` selects the models. SQLite and the checkout suffice for explicit storage and lexical recall. Chat and reflection need a model, which can run locally through Ollama. The dashboard and its timers run under `meelin serve` (`package.json`, `src/cli.ts`, `src/server.ts`).

Each workspace defaults to `.meelin/brain.db`. Setting `brain.home` to `global` puts that workspace database under a hash of the resolved root in the user's Meelin home. The cross-project database is a separate file. SQLite uses WAL, foreign keys and a 5-second busy timeout (`src/db.ts:7-12,235-256`).

`exportMemoryMd` rewrites `MEMORY.md` with up to 500 live notes grouped by kind. Use the CLI or dashboard to repair the underlying rows. A snapshot can retain old text until the next export (`src/brain.ts:582-595`).

Moving a workspace store uses `VACUUM INTO` and keeps the original under a dated suffix. Include that copy in any erasure plan (`src/workspaces.ts:60-75`).

## 4. Essential Implementation Paths

| Operation | Follow the call |
| --- | --- |
| Save during a task | `src/tools.ts:393-401` passes the session id, task directory and optional replacement id to `remember` in `src/brain.ts:237-293` |
| Learn after a task | `src/learnlater.ts` starts a detached CLI. `reflectPending` and `reflectSession` claim work and turn transcript JSON into notes in `src/brain.ts:495-562,598-609` |
| Assemble context | `runAgent` in `src/agent.ts:192-220` records the starting Git head, calls `recall` with the task directory and passes results to `buildSystem` |
| Check a reference | `placeOf` records names found in files. `checkout` compares those names at read time in `src/place.ts` |
| Publish a rule | `src/study.ts:227` calls `collectProposals`. `decideProposal` writes through `planGuides` and `writeGuides` in `src/agentsmd.ts` |
| Change or remove | `src/cli.ts:670-694` routes edits, switches and deletion. `src/evolve.ts:46-60` prunes weak notes and calls `autoPromote` |

## 5. Memory Data Model

A `memories` row holds a fact, lesson, pitfall, preference or decision. It carries JSON files and tags, an origin, creation and last-seen times, strength, hits and an optional `place`. Triggers keep title, text and tags searchable through external-content FTS5 (`src/db.ts:49-82,256`).

`memory_links` keys an edge by source, destination and kind. Wiki, file, session and semantic links supply neighbours. The semantic links use term-set Jaccard similarity, with up to 4 matches at or above 0.18. Two directed kinds control correction (`src/brain.ts:186-229,298-343`).

- `newer` asks recall to present a similar statement first. Both statements can appear.
- `replaces` excludes its destination through the `LIVE` predicate. Switching a note off makes it replace itself. Switching it on removes that self-link.

## 6. Retrieval Mechanics

**A missing name can trigger a warning before it costs rank.** Meelin records up to 12 paths and checks up to 12 candidate names against their contents. At recall, each file counts once and each saved name in a present file counts once. A missing file counts as one loss. The checker caches file reads for that query (`src/place.ts:20-60`).

If `refund` disappears from a file with no other tracked names, 1 of 2 checks fails. Meelin multiplies the score by 0.1. Losing 1 of 4 names in a present file fails 1 of 5 checks. Both cases get a warning. Only the first goes to the back of the local results and loses hit credit.

**The limit applies before expansion.** Local recall takes up to 60 live prefix matches by BM25 and adds up to 3 strong preferences. It ranks by `(1 + relevance) × strength × exp(−ageDays / 120)`, then applies the checkout penalty. Age runs from `last_seen`. The default initial cut is 8 (`src/brain.ts:389-413`, `src/config.ts:101`).

The first 4 seeds can add up to 2 neighbours apiece, capped in total at half the requested count rounded up. Automatic context can add 4 live, file-free preferences or decisions from user, session or null origins. `withNewer` can expand the result again before the final stable sort by staleness (`src/brain.ts:414-434`).

**Scope comes from choosing databases.** Global memory participates even with `brain.searchAlways` off. Explicit `searchBrains` also includes connected stores. Other workspaces open read-only. Same-repository connections get checkout checks. Meelin takes turns pulling results from each external store and skips notes whose first 80 characters match a previous result. The scope mark requires a stored key that filters records. Here `scope` labels the returned rows (`src/brain.ts:98-144,435-451`).

The optional vector arm operates on `docs`, including indexed skills. `search` fuses ranks with a constant of 60 and also uses symbol, path and learned file signals. Note recall uses its own lexical index and links (`src/indexer.ts:158-171`, `src/search.ts:30-105`, `src/toolindex.ts:24-58`).

## 7. Write Mechanics

**A direct save blocks until the database work finishes.** The next recall can see it immediately. `remember` updates an existing wiki page by case-insensitive title. For ordinary notes with searchable terms, it compares normalized wording within the first 12 FTS candidates. A match adds 0.5 to strength up to a ceiling of 10. The row keeps its original source and creation date. For a new statement, term overlap of at least 0.5 can produce a `newer` link (`src/brain.ts:237-292`).

**A correction can reverse without an explicit undo.** Suppose B replaces A. If A is repeated, matches the old row and dates at least as late as B, `remember` reverses the incoming `replaces` link. B becomes the hidden note. Reversing a self-link leaves the same note off. A paraphrase can get a different id (`src/brain.ts:264-271`).

Deleting B instead cascades away its link to A. With no other replacement, A returns. The strength inherited by a new replacement and the link that retires its predecessor are separate SQL statements. The transaction in `linkMemory` covers building neighbour edges, leaving the full correction exposed to interruption (`src/brain.ts:264-289,302-335,462-464`, `src/db.ts:76-82`).

**Reflection can trail the next request.** Interactive chat starts a detached process. The run command can wait with `--learn-now`. The server checks every 120 seconds. Up to 20 due sessions enter a batch. A 35-minute claim in `kv` prevents competing workers from taking the same session while the claim holds (`src/cli.ts:373,569`, `src/learnlater.ts`, `src/server.ts:148`).

The reflector receives message excerpts, including tool results, trimmed from the middle to fit a 24,000-character budget. With a remote reflector, those excerpts leave the machine. Model failures back off to a maximum of 6 hours. Failure 12 marks the session reflected. Successful notes land individually before that completion flag, so a crash can turn a retry into reinforcement (`src/brain.ts:495-580`).

`saidAt` uses session start time for delayed reflection and zero for imports such as meetings. This keeps late processing from automatically winning an age comparison. The timestamps order statements. They do not record a fact's independent period of validity, so the bi-temporal mark is withheld (`src/brain.ts:170-184`).

Study also turns folder summaries into titled pages and can import selected chat histories. Meeting ingestion extracts decisions. These paths converge on `remember` with different origins (`src/study.ts:60-61,154`, `src/connectors/meetings.ts:54`).

## 8. Agent Integration

`buildSystem` puts root instructions before formatted notes. Each note contributes up to 600 text characters plus metadata. The prompt directs the agent to check missing references and gives the user's request, instructions and live code precedence. The `retrieve` span records a shorter explanation through `usedMemory`. The CLI reads that span for `/memory used` (`src/agent.ts:143-154,216-220`, `src/brain.ts:210-214,466-468`, `src/cli.ts:675-681`).

Compaction replaces a slice starting at message 1. The system prompt at index 0 keeps the notes selected at the start of the run. The native `recall` tool lets the agent search again after an edit (`src/context.ts:83-98`, `src/agent.ts:256-262`, `src/tools.ts:255-261`).

The native `remember` tool accepts `replaces`. The stdio MCP writer `meelin_remember` advertises kind, text, title and files and sets origin to `mcp`. Its companion `meelin_recall` requests 10 results without the automatic project-rule option (`src/mcp.ts:13-17,41-42`, `src/tools.ts:393-401`).

A reflection can also produce a Markdown playbook. `proposeSkill` checks the body against a deny list and defaults to active under `forge.autoApproveSkills`. Tool selection offers up to 3 matching descriptions. `use_skill` loads an active body on demand (`src/config.ts:104`, `src/forge.ts:550-586`, `src/toolindex.ts:81-97`).

## 9. Reliability, Safety, and Trust

**Review governs publication in the guide.** A direct `agents_md` proposal or a study pass can create an `open` entry in `kv` under `agentsmd.proposals`. Acceptance writes the approved wording into the managed guide. Dismissal closes the entry without publishing. Only open entries can be decided. The prompt reads the guide, so the status controls admission to project instructions (`src/agentsmd.ts:236-294,336-345`).

- **Trust state** covers `open`, `accepted` and `dismissed` in that queue. A source decision can qualify independently for automatic recall throughout review.
- **Human review** applies to publishing the proposed rule. The agent tool offers `propose_rule`. The CLI refuses accept and dismiss in the agent's marked shell. The dashboard routes decisions through its authenticated server. This separation covers the shipped proposal controls. It assumes a trusted local operator with an editable checkout (`src/agentsmd.ts:364-379`, `src/tools.ts:85-93`, `src/approvals.ts:49-61`, `src/cli.ts:540,779`, `src/server.ts:92-123,413`).
- **Rejected-value tombstone** covers the rule text. `proposeRule` checks all retained entries for a matching key or an equal cleaned rule, including dismissed entries. The text check survives a change of source id. `cleanLine` collapses whitespace and truncates at 400 characters. A paraphrase can pass (`src/agentsmd.ts:121-126,243-262`).

**Mutation audit covers part of the note lifecycle.** `emit` appends dated events for creation, editing, switching, promotion and sharing. Creation retains up to 200 characters. Editing can log just the id. Reinforcement, link reversal and direct deletion lack corresponding events, so the log cannot replay a correction. Deleting a note can leave its text in the creation event (`src/db.ts:135-138,285-286`, `src/brain.ts:46,154,196,265-271,290,373,462-464`).

**Retrieval can make a note available in other projects.** On an evolution pass, a lesson, pitfall or preference with strength at least 1 and 3 hits can qualify for global copying. The query skips prior promotions and targets of `newer` or `replaces`. Further checks exclude explicit file attachments and selected external origins. It checks `files`, although `placeOf` can also discover paths in prose.

A strong preference can earn hits by surviving the initial cut without matching the query. The hit exemption applies to extras added by the rule pass. `promoteMemory` copies the text into the user's global store without the checkout evidence. Later workspace edits and deletion operate on the local id (`src/brain.ts:38-65,246,398-434`).

The server checks every 15 minutes whether more than 20 hours have passed since the last evolution pass (`src/server.ts:151-159`). The sweep multiplies strength by 0.8 for non-preferences with zero hits and a `last_seen` older than 60 days. It deletes rows below 0.2. It then regenerates the Markdown export (`src/evolve.ts:46-60`).

## 10. Tests, Evals, and Benchmarks

**The negative retrieval test catches an empty result.** A metrics note names port 4817. Its replacement points to a shared gateway. The test queries the old terms and requires exactly the gateway note. After deleting that note it requires exactly the port note. A separate test checks replacement through automatic rule recall (`tests/learning.test.ts:189-195`, `tests/rules.test.ts:36-41`).

`tests/memorytrust.test.ts` switches branches, checks which references disappeared, verifies that stale hits do not increase and merges the branch to clear the warning. `tests/agentsmd.test.ts:166-188` checks deferred publication, rewording and refusal to re-propose a dismissed rule. `tests/learning.test.ts:34-51` checks retries and counts model calls during concurrent attempts.

A useful combined test would dismiss one proposal and inspect **both** sections of the next system prompt.

**The published comparison measures task completion.** I recounted the [per-task rows](https://github.com/arkapravasinha/meelin/blob/98aba6172c249b7b7d793de325f74adb3dbfea1d/docs/BENCHMARK.md#L125-L239) for the local Muse Glimmer 1.5 run. Meelin solved 28 of 30 overall. On memory tasks it solved 6 of 6 with continuity and 2 of 6 with resets. Both conditions solved override and unknown.

The table retains 1 run per case and condition. The authors report repeating the reset decision trials after concurrent model use. The report identifies the build as 0.3.2 plus changes, while this pin's manifest says 0.4.0.

The update grader requires Tuesday and forbids Thursday in the answer. Recall itself can return both days even at `k=1`. The grader and the retrieval assertion test different claims (`src/benchfull.ts:227-234`, `tests/benchfull.test.ts:66-83`, `tests/learning.test.ts:145-155`).

**The reset has a limit.** `runTask` creates a fresh workspace and profile on subsequent reset turns and skips reflection for Meelin. The Meelin branch calls `loadCtx(repo)` with the global home inherited from the process. The temporary profile goes to the other harnesses. A clean `MEELIN_HOME` for each condition would isolate global recall too. The published rows leave the contents of that home unknown (`src/benchfullrun.ts:70-90,242-255`, `src/config.ts:145-148,207-214`).

I found no Meelin paper in the pinned tree. I read the tests and benchmark code without running them.

## 11. For Your Own Build

### Steal

Record which names actually existed when a note was written. Test a branch switch and a merge against the same note id. Check the warning, rank and hit counter separately.

### Avoid

Give the reviewer distinct actions for declining publication and withdrawing the advice. Show every destination that can supply the next prompt. Test a repeated original statement after replacement, then repeat the test after deleting the replacement.

### Fit

This fits a developer moving between worktrees who wants to inspect notes and maintain a shared guide. A team needing binding corrections across several projects would have to track every promoted copy and reconcile edits across databases.

## 12. Open Questions

- How often does the 12-candidate duplicate search miss a muted note in a project full of similar decisions?
- How often does a symbol keep its name while changing the behavior that made the advice useful?
- Would the 4 task differences persist with independent empty global homes and immediate follow-up requests before reflection completes?

## Appendix: File Index

| Concern | Files |
| --- | --- |
| Store, links and checkout | `src/db.ts`, `src/brain.ts`, `src/place.ts`, `src/config.ts` |
| Prompt, tools and document search | `src/agent.ts`, `src/tools.ts`, `src/mcp.ts`, `src/toolindex.ts`, `src/indexer.ts`, `src/search.ts` |
| Publication and review | `src/agentsmd.ts`, `src/approvals.ts`, `src/cli.ts`, `src/server.ts`, `src/forge.ts` |
| Learning and maintenance | `src/learnlater.ts`, `src/study.ts`, `src/evolve.ts`, `src/connectors/meetings.ts` |
| Cases and results | `tests/learning.test.ts`, `tests/rules.test.ts`, `tests/memorytrust.test.ts`, `tests/agentsmd.test.ts`, `src/benchfull.ts`, `src/benchfullrun.ts`, `docs/BENCHMARK.md` |

### Recorded Searches

```sh
git grep -inE 'tombstone|quarantin|supersed|replaces|validity|as_of|bitemporal|trust.?state|rejected|approv.*memor|memor.*approv|memor.*(tenant|user_id|workspace_id|project_id)|DELETE FROM memories|UPDATE memories|INSERT INTO memories|where .*scope|audit log'
git grep -inE 'delete from events|update events|insert into events|tombstone|valid_from|valid_to|valid_until|rejected_value|memory_audit|memory_events|trust_state|memory_status|approveMemory'
git grep -inE 'memory[.](created|updated|promoted|shared)|from events|into events|update events|agentsmd.proposals|proposeRule|decideProposal|collectProposals|personOnly|MEELIN_HOME'
git grep -nE 'MEELIN_AGENT|MEELIN_HOME|collectProposals[(]|runFull|fullBench|benchFull'
git grep -liE 'paper|arxiv|bibtex|@article|@misc|citation|doi[.:/]|leaderboard|scorecard'
```

## History

**2026-12-30** — [`98aba6172c249b7b7d793de325f74adb3dbfea1d`](https://github.com/arkapravasinha/meelin/commit/98aba6172c249b7b7d793de325f74adb3dbfea1d) — Initial reading. [Guide proposals](#9-reliability-safety-and-trust) earn tombstone, trust state and human review. Workspace notes earn mutation audit and a [negative retrieval assertion](#10-tests-evals-and-benchmarks). I screened the checkout before reading it. The screen found 0 auto-run surfaces, 1 build-time command, 1 floating dependency surface and 2 files inside the cooldown. I installed and ran nothing from Meelin.
