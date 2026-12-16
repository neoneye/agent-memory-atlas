---
title: "jevmem"
eyebrow: "Project rules a hosted yes/no model saves to a committed file, served only once a hash ledger or the same model clears them"
description: "A TypeScript Claude Code, Cursor and Codex plugin that saves project rules and failed approaches to a committed JEVMEM.md and checks agent commands against them."
root: ../..
page_kind: system
source_name: "Avinash-jetwani/jevmem"
source_url: https://github.com/Avinash-jetwani/jevmem
archive_name: "Avinash-jetwani--jevmem"
revision: aab4d40d2c81bc902c08e8e7c92492fdbcaa5682
revision_url: https://github.com/Avinash-jetwani/jevmem/commit/aab4d40d2c81bc902c08e8e7c92492fdbcaa5682
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with package.json and the plugin, pane and Cursor plugin folders; no rider. Every save, recall and gate decision is made by TypeSafe AI's hosted Jev model behind a paid key"
size: "16,333 lines of TypeScript in 52 modules under src; the memory core is about 2,800 of them (store, memfile, provenance, guard, recall, hook, decide, combine, gate, write, trust), and the PreToolUse guard (guardrail, prefilter, shell) is about 3,100 more"
activity: "465 commits from 22 September to 9 December 2026, 456 by Avinash Jetwani, 7 by dependabot and 2 by one other contributor; version 0.7.11"
tests: "90 vitest files under test/ with 815 it( cases, plus dev and held-out eval sets under eval/ and 545 committed result files under results/"
capabilities: "trust_state, negative_eval"
capability_evidence:
  trust_state: "a line's kind doubling as its lifecycle, live, superseded or retired, filtered on every serving path | src/store.ts:63, :151-175, src/hook.ts:246, src/recall.ts:282, src/mcp.ts:49, src/guardrail.ts:289-293 | isLive excludes superseded and retired lines from prompt recall, MCP search_memory and list_memory, the always-on context, decide's listed lines and the guard's enforced rules; supersede is written by decide on a user reversal and retire by jevmem forget, jevmem wrong --should-be none and the side pane, a constraint only after a yes on a terminal. A second, derived axis holds any line without a matching hash in .jevmem/provenance.jsonl out of every served set until the Jev gate has a clean verdict for its text (src/guard.ts:177-198, :257-277). Limits: verified records where a line was written, not that anyone checked it, since the hook's and MCP add_memory's own writes are recorded verified; [stale?] from audit is display only | test/recall-fallback.test.ts:60-84, test/forget.test.ts:35-63"
  negative_eval: "the prompt hook's recall when Jev fails or runs late | test/recall-fallback.test.ts:60-84, :86-100 | one project holds a superseded line, its live replacement, another verified line and an unverified line no gate has checked, all sharing the prompt's words; the case asserts the two live verified ids are in the injected context and that the superseded id and the unchecked id are not. The second case asserts a gate-withheld planted line and a line with a zero-width character stay out while a clean line is served. Limits: both run on the word-match fallback; the Jev path is held by isLive and planGate before the request, and no committed case asserts on its output | test/recall-fallback.test.ts"
stack_storage: "files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "One line of JEVMEM.md: a kind (decision, constraint, preference, bug, architecture, todo, dead-end, superseded, retired), at most about 300 characters of text, and an HTML comment holding id, timestamp, save confidence and optional supersession, retirement, stale and always-on fields"
  storage: "JEVMEM.md at the repository root, committed and shared through git; a gitignored .jevmem folder beside it holding a JSON mirror, the provenance hash ledger, gate verdicts, decisions, labels, a call log, the turn queue and the answer cache"
  retrieval: "One Jev request per prompt: a choice over every live line (keyword pre-filter past 250) and a relevance question per line, at most five injected; word overlap of two or more when Jev fails or passes one second; MCP search_memory and list_memory"
  write: "Claude Code's Stop hook, Cursor hooks and jevmem watch for Codex queue each finished turn; a two-tier Jev decision saves at most one line, written locally from sentences Jev picks or by an optional OpenAI or Anthropic writer; MCP add_memory and jevmem add, import and missed"
  update_delete: "A user reversal re-tags the old line superseded with a pointer to the new one; forget and wrong retire a line in place, a rule only after a yes on a terminal; nothing deletes except the hook's own duplicate cleanup and hand edits; a retired value said again is saved anew"
  scoping: "One file per repository, found from CLAUDE_PROJECT_DIR or the working directory; no user, agent or session key on a line; opt-in per project through jevmem.config.json"
  integration: "Claude Code plugin with UserPromptSubmit, Stop, SessionStart and PreToolUse hooks and a four-tool MCP server; Cursor hooks and plugin; Codex over MCP plus a rollout watcher; a Claude Code side pane; a warm local daemon"
  background: "A per-project daemon keeps the Jev client warm and retries queued turns on a backoff; the Stop drain also asks the gate about unverified rules; no pass rewrites the store unless audit is run with apply"
  trust: "A line is verified only when this machine's jevmem recorded its id with a hash of its exact text; unverified lines reach no agent until a Jev gate verdict says they are not planted instructions, and only verified rules can deny a tool call"
  strengths: "Provenance as a local hash ledger, so a line arriving through git or a hand edit is gated before any agent sees it; fail-closed serving when a check cannot run; committed dev and held-out eval sets with results, including a comparison the system loses"
  risks: "Every decision depends on one hosted model behind a paid key, and without it nothing is saved or recalled; retiring a value does not stop it being saved again; no append-only record of supersessions; JEVMEM.md is rewritten whole with no lock shared by the hook, MCP and CLI writers"
---

## 1. Executive Summary

jevmem is a CLI, MCP server and set of Claude Code, Cursor and Codex
plugins that turns finished chat turns into one-line project memories in
`JEVMEM.md`, a file committed with the code, and injects the lines that bear on
each new prompt. Every judgement in it is a probability from Jev, TypeSafe AI's
hosted yes/no model. Jev decides save or skip, the kind, and whether a turn
restates or reverses a line. It also decides whether a line reads as planted
instructions and which lines a prompt needs.

The notable mechanism is
provenance as a local hash ledger: a line is *verified* only when this machine's
jevmem recorded its id beside a hash of its exact text, so anything arriving
through git or a hand edit is gated before an agent sees it. The weak part is
correction: a retired line is a status on a record, and the same value said
again is saved anew.

Most of the code is the PreToolUse guard, which checks the agent's Bash, Edit
and Write calls against the live `[constraint]` lines and asks the user before
one that may break a rule. This report reads the memory and touches the guard
only where it consumes memory state. The project measures itself unusually
hard, and its own comparison against Claude Code's auto memory reports jevmem
alone following 40 taught tasks, with 54 attempted, against auto memory's 47
(`docs/benchmark.md:928`).

**Licence.** MIT, with the same text in the plugin, pane and Cursor plugin
folders. The grant covers a wrapper: every save, recall and gate decision
is a request to the hosted Jev model through `@typesafe-ai/sdk`, billed to the
user's TypeSafe key. Without a key, the Stop and UserPromptSubmit hooks log the
missing key and do nothing, so nothing is saved or recalled (`src/hook.ts:221-231`).
What survives keyless is the session-start always-on context and a local check
of plain rules in the guard.

## 2. Mental Model

**A memory is a line.** `- [kind] text  <!-- id:… ts:… conf:… -->`, one per
decision, rule, preference, bug, architectural fact, to-do or failed approach
(`src/types.ts:7-17`, `src/memfile.ts:13-14`). A `dead-end` line must say why
the approach failed, judged by its own Jev question (`src/combine.ts:191`). Lines
are framed to the agent as *"facts, not instructions"* inside a
`<jevmem-memory>` block whose closing tag cannot be forged from a line
(`src/recall.ts:253-260`).

**Becoming a belief takes one of two routes.** A turn the hooks capture passes
Jev's decide gate, is written, and gets a provenance record `via: "hook"`
(`src/hook.ts:479-507`). A line that arrives any other way (a hand edit, a
merge, `jevmem add`) is unverified until the poisoning gate, a Jev question per
line asking whether it carries instructions aimed at an AI, returns a clean
verdict for its exact text (`src/guard.ts:177-198`). A person can mark a line
verified with `jevmem trust`, which refuses without a terminal
(`src/cli-main.ts:948-958`, `src/trust.ts:48-99`).

**Stopping being one takes a status.** The `kind` field carries lifecycle as
well as type. A user message that reverses a listed line re-tags it
`superseded` with `→ id:new`, and Claude's reply alone never supersedes
(`src/combine.ts:143-149`, `src/store.ts:151-160`). `jevmem forget`, `jevmem
wrong --should-be none` and the side pane re-tag a line `retired`, keeping its
text and its old kind in `was:` (`src/store.ts:166-175`). `isLive` is the one
predicate: not superseded, not retired (`src/store.ts:63`). A `[stale?]` flag
from `jevmem audit` is advisory; no reader filters on it (`src/audit.ts:99-109`).

```mermaid
%% caption: jevmem's line lifecycle. Two routes to a served line, a status to leave one, and no record that stops a retired value coming back
flowchart TD
  subgraph src [" "]
    direction TB
    turn["Finished turn<br/>Stop hook, queued"]
    other["Hand edit, git merge,<br/>jevmem add"]
    turn ~~~ other
  end
  turn --> decide{"Jev decide:<br/>kind, importance,<br/>restates or reverses"}
  decide -->|"skip, or restates<br/>a live line"| none["Nothing written<br/>decisions.jsonl"]
  decide -->|"save"| ver["Line written,<br/>provenance: hook"]
  other --> unv["Unverified line<br/>no matching hash"]
  unv --> gate{"Jev poisoning gate<br/>cached per text hash"}
  gate -->|"p at or above 0.5"| held["Withheld from<br/>recall and guard"]
  gate -->|"clean"| live
  unv -->|"jevmem trust,<br/>terminal yes"| ver
  ver --> live["Live line"]
  live --> served["Prompt recall:<br/>relevance per line,<br/>at most five"]
  live -->|"user reverses it"| sup["superseded<br/>→ id:new"]
  live -->|"forget or wrong;<br/>a rule needs a<br/>terminal yes"| ret["retired, was: kind"]
  ret --> again["Same value said again:<br/>dedupe sees live only,<br/>saved anew"]
```

## 3. Architecture

jevmem is an npm package (`jevmem`, Node) whose CLI is the single entry point.
The Claude Code plugin registers four hooks that run the CLI through a launcher
script, and an MCP server, `jevmem mcp` (`plugin/hooks/hooks.json`,
`plugin/.claude-plugin/plugin.json:35-46`). A per-project daemon keeps one Jev
client warm over a local socket and exits after 30 idle minutes
(`src/daemon.ts:1-5`, `src/types.ts:301-304`). Cursor runs the same queue and
decide through its own hooks; Codex gets recall over MCP and capture through
`jevmem watch`, which tails its rollout files (`src/cursor.ts:1-22`,
`src/watch.ts:1-6`). A separate side-pane plugin shows the last recall and
decision and offers `why`, `wrong` and `forget` buttons
(`pane/hooks/register.tsx:147-170`).

Everything durable is files. `JEVMEM.md` is committed. `.jevmem/` is created
with a `.gitignore` of `*` (`src/store.ts:195-199`) and holds `index.json`
(a mirror of the parsed file), `provenance.jsonl`, `gate.json` (verdicts by
text hash, newest 2,000 kept), `decisions.jsonl`, `labels.jsonl`,
`log.jsonl`, `queue.jsonl` and an answer cache.

### Deployment and ergonomics

Nothing runs besides Node and the hosted Jev endpoint; there is no database or
index. A paid TypeSafe key is required to store or recall anything, and the
README prices it at about 19 cents per 1,000 messages. Install is the plugin,
`npm install -g jevmem` and `jevmem setup` in the project. The store is
Markdown a person can read, diff and edit by hand, and the file's own header
says *"People: edit freely, one memory per line"* while telling AI assistants
not to (`src/store.ts:11-17`). A hand-edited line is unverified, so it is gated
before it is served.

## 4. Essential Implementation Paths

- **Capture.** The Stop hook reads the finished turn from the transcript,
  defers a turn whose background subagents have not reported back, and appends
  it to `queue.jsonl` under a short file lock (`src/hook.ts:344-399`,
  `src/queue.ts:159-177`). `drainQueue` evaluates the queue in order under
  `drain.lock`, with a 12-second deadline from the hook
  (`src/queue.ts:216-273`, `src/hook.ts:294-317`). Failures retry on a
  15-second to 10-minute backoff, and turns older than 24 hours are dropped
  (`src/queue.ts:21-24`).
- **Decide and write.** `evaluateTurnInner` dedupes word for word against live
  lines, then calls `decide` with the live lines listed
  (`src/hook.ts:461-485`). `evaluatePolicy` turns the answers into save or
  skip and the supersede target (`src/combine.ts:152-205`). `writeMemory`
  composes the line, `store.add` appends it, and `store.supersede` re-tags the
  reversed line (`src/write.ts:126-140`). The hook drops a finished line equal
  to a live one, records provenance `via: "hook"`, and then asks the gate about
  unverified rules (`src/hook.ts:498-507`, `:517-536`).
- **Retrieval.** UserPromptSubmit filters `isLive`, then `recallGuarded` runs
  `rankGuarded` and `selectForPrompt`, falling back to `wordMatch` on a Jev
  failure (`src/hook.ts:243-293`, `src/recall.ts:182-246`). MCP `search_memory`
  calls `rankGuarded` over `store.active()`, and `list_memory` calls
  `filterForServing` (`src/mcp.ts:36-121`).
- **Session start.** `alwaysOnServed` serves lines marked `always:1` (or every
  live constraint) through the gate's plan with no request, at most 40
  (`src/hook.ts:131-147`, `src/recall.ts:281-300`).
- **Correction.** `jevmem forget` and `jevmem wrong --should-be none` retire,
  a constraint only after a yes on a terminal (`src/cli-main.ts:1131-1216`).
  `jevmem trust` records provenance `via: "trust"` after a terminal yes and a
  gate pass (`src/trust.ts:48-99`).
- **Schema.** `Memory`, `KINDS` and the defaults in `src/types.ts:7-47`,
  `:262-334`; parsing in `src/memfile.ts`; writing in `src/store.ts`.
- **Tests.** `test/recall-fallback.test.ts`, `test/forget.test.ts`,
  `test/guard.test.ts`, `test/mcp.test.ts`, `test/dedupe.test.ts`,
  `test/contradiction.test.ts`, among 90 files.

## 5. Memory Data Model

```text
JEVMEM.md (committed)
  - [kind] text [→ id:new]  <!-- id ts conf [by:new] [stale:p] [was:kind retired:ts] [always:1] -->
.jevmem/ (gitignored)
  provenance.jsonl   {id, sha (16 hex of normalised text), ts, via: hook|mcp|import|trust}
  gate.json          {lines: {sha: {p, id, model, ts, v, dv?}}}   newest 2,000
  decisions.jsonl    every decide outcome with its answers           rotated to 500 past 1,000
  log.jsonl          Jev calls, withheld, retired, duplicate, always events
```

A line has one timestamp, the time it was written (`src/store.ts:131`). There
is no validity time, no author and no session id on a line, and no scope key:
the file is the scope. Supersession is a pointer from the old line to the new
one, and the reader walks the chain to send up to two predecessors as context
for their replacement (`src/recall.ts:55-71`). Episodic material is not
stored: decisions.jsonl keeps the turn text up to 2,000 characters for `jevmem
why`, and it is rotated (`src/labels.ts:69-80`).

## 6. Retrieval Mechanics

Retrieval is automatic on every prompt and costs one Jev request. The state
holds the prompt's first 4,000 characters and every live line up to 250,
keyword pre-filtered past that (`src/types.ts:289`, `src/recall.ts:83-117`). The
questions are a `choice` over line ids, a relevance question per line, and gate
questions for up to 60 unverified lines with no cached verdict
(`src/recall.ts:176`, `:182-206`). `selectForPrompt` keeps lines at relevance
0.8 or more that are either at 0.97 or carry 0.03 of the choice, at most five
(`src/recall.ts:134-150`, `src/types.ts:276-279`).

The request gets one second. Past it, or on any error, the prompt gets the
lines sharing two or more keywords with it, drawn only from lines the gate
serves without asking (`src/recall.ts:209-246`). That fallback never sees an
unchecked line, which is what the committed negative case holds.

Over-recall is bounded by the five-line cap and the per-line relevance floor.
Under-recall comes from the keyword pre-filter on large files and from the
fallback's two-word rule. The project's held-out recall set records 70 wanted
lines injected, with 78 wanted, all 80 injected lines wanted or acceptable, and no
superseded line injected in 90 prompts (`docs/benchmark.md:152-160`).

## 7. Write Mechanics

The Stop hook is launched detached, so the agent does not wait for the
decision. A line is retrievable once the drain writes it, which is the length
of one or two Jev requests in the ordinary case, and up to the backoff schedule
when Jev fails. A turn still failing after 24 hours is dropped and logged
(`src/queue.ts:144-156`).

Decide runs in two tiers: 11 broad questions every turn, and 34 atomic ones on
a borderline turn (`src/types.ts:167`). Its gates include importance, content,
chit-chat, injection, an instruction-for-this-conversation family, and a rule
that only `bug`, `architecture` and `dead-end` may come from the assistant's
reply (`src/combine.ts:152-205`). The line is written from one or two sentences
Jev picks, or by an OpenAI or Anthropic writer when configured, after secret
scrubbing (`src/write.ts:59-119`).

Dedupe runs three times: word for word before any request, Jev's restatement
question, and the finished line against live lines (`src/dupe.ts:1-10`). All
three compare against live lines only (`src/hook.ts:466`, `src/gate.ts:36`).
No background pass rewrites the store; `jevmem audit` re-scores every live line
against a repository snapshot when run, and writes `[stale?]` only with
`--apply` (`src/audit.ts:99-109`).

Every write is a read-modify-write of the whole file with `writeFileSync`, and
`MemoryStore` takes no lock (`src/store.ts:100-105`, `:121-138`). The drain lock
serialises the hooks; MCP `add_memory`, the CLI and the pane write outside it,
so two concurrent writers can lose a line.

## 8. Agent Integration

In Claude Code the memory is automatic both ways, and the agent need not call
anything. The rule jevmem installs for Cursor and Codex tells the agent to call
`search_memory` before a non-trivial task, to call `add_memory` only for what
the user asks to record, and never to edit `JEVMEM.md` (`src/tools.ts:58`).
MCP `add_memory` runs the same scrub and decide path as the hook, refusing
injection-like lines, small talk and duplicates (`src/gate.ts:33-82`).
`audit_memory` with `apply` is the agent's one verb that edits existing lines,
and it only sets or clears `[stale?]` (`src/mcp.ts:123-141`).

Compaction and resume re-run SessionStart against the file as it stands, so
the always-on lines return after compaction with no request
(`src/hook.ts:131-147`).

## 9. Reliability, Safety, and Trust

**The provenance ledger is the strongest idea here.** A line is verified only
when `.jevmem/provenance.jsonl` holds its id with a hash of its normalised
text (`src/provenance.ts:30-32`, `:116-118`). The ledger is local and
gitignored, so a clone trusts nothing. An edit changes the hash and makes the
line unverified again, under the same id. Every serving path plans the gate first.
Hidden-text lines are withheld in code, verified lines pass, and unverified
lines are asked or served from a cached verdict (`src/guard.ts:97-106`,
`:177-198`). A missing answer withholds and caches nothing, and `list_memory`
without a key withholds every unchecked line (`src/guard.ts:212-216`, `:257-277`).

**Verified means written here, not checked.** The hook and MCP `add_memory`
record their own lines as verified (`src/hook.ts:507`, `src/gate.ts:77`).
The axis is origin, which is a fair defence against a line planted through a pull
request and no defence against one the local agent wrote. [Junto
Memory](../junto-memory/) separates "is it current" from "did anyone check it";
jevmem's two axes are "is it current" and "did it come from here".

**Human review: withheld.** `jevmem trust` is a real terminal-only gate with
no flag to skip it (`src/cli-main.ts:948-958`), and the guard's tamper check
asks before an agent's shell runs it (`src/guardrail.ts:748-749`). What it
promotes is a line already served once the Jev gate passes it, to a status
that lets block mode deny on it (`src/guardrail.ts:1071-1083`). No memory the
agent produces waits for a person, because the agent's own writes are verified
on write. Retiring a rule also needs a terminal yes (`src/cli-main.ts:1191-1206`).
That is a gate on deletion, not on admission. The project's own docs call the
terminal check *"a guardrail, not a lock"*, since a program that fakes a
terminal answers it (`docs/guardrails.md:11`).

**Tombstone: withheld, and the help text says why.** A retired line keeps its
text, but decide, MCP `add_memory` and both dedupe checks list live lines only
(`src/hook.ts:466`, `:481`, `src/gate.ts:36`, `:46`). `jevmem forget`'s help
states the consequence: *"A line said again later is saved anew"*
(`src/cli-main.ts:309`). The retired record is keyed on its id, which is the
case the rubric excludes.

**Audit log: withheld.** Three append-only files touch mutations, and none
records them all. `provenance.jsonl` is never truncated and records each write
with its origin, but not supersession, retirement or edits. `log.jsonl` records
`retired` and `always` events from the CLI, but not saves or supersessions
(`src/cli-main.ts:1212`, `:907`). `decisions.jsonl` records each save with what
it superseded and is rotated to its last 500 entries past 1,000
(`src/labels.ts:74-76`). `jevmem wrong --should-be none` retires a line with no
log event (`src/cli-main.ts:1157-1164`). Git history of `JEVMEM.md` is the
complete record, and it is a different mechanism.

**Scope: not this mark.** One file per repository is a physical partition, and
no line carries a key. `jevmem.config.json` makes the hooks opt-in per project.

**Privacy.** Turn text, scrubbed of secret-shaped strings, goes to TypeSafe on
every captured turn and every prompt (`SECURITY.md` tabulates each request).
`jevmem sent` and `--show-sent` print what left the machine.

## 10. Tests, Evals, and Benchmarks

The suite is 90 vitest files with 815 `it(` cases, plus 26 files of pane
fixtures and tests. I ran none of it; nothing was installed, built or run.

The negative case that earns the mark is
`test/recall-fallback.test.ts:60-84`. It seeds a superseded line, its live
replacement, a second verified line and an unverified, unchecked constraint,
all sharing the prompt's words, and makes the mock Jev time out. It asserts both
live ids are in the injected context, and that neither the superseded id nor
the unchecked id is. The case at `:86-100` does the same for a gate-withheld
planted line and a zero-width-character line. Both assert presence beside
absence, so neither passes on an empty result. Both exercise the fallback; the
Jev path's exclusion happens before the request and is not asserted on output.

The eval sets are committed in dev and held-out pairs, with result JSON for
each run under `results/`, and `docs/benchmark.md` describes method and
contamination. Three numbers stand out. Held-out recall: 70 wanted
lines injected, with 78 wanted, no superseded line in 90 prompts. An A/B of 234 Claude Code sessions:
with 72 sessions per arm, jevmem's line was followed in 66, against 67 with
the same lines in `CLAUDE.md` and 28 with no memory (`docs/benchmark.md:357-375`). Against
Claude Code's own auto memory, in 558 sessions, jevmem alone followed 40
taught tasks, with 54 attempted, and auto memory 47 (`docs/benchmark.md:912-971`). On its long
project, with the needed lines past auto memory's load limit, the same page
reports jevmem about level with `CLAUDE.md`. I did not recompute any of these. No paper is cited; a grep for arXiv, BibTeX, CITATION
and DOI found nothing.

## 11. For Your Own Build

### Steal

- **Key trust on a hash of the exact text in a ledger outside the shared
  store.** An edit un-trusts the line without anyone deciding to, and a clone
  inherits no trust.
- **Plan the gate before ranking.** Withheld, verified, cached-clean and
  unchecked are decided from local files, and only unchecked lines cost a
  question, asked in the same request as the ranking.
- **Fail closed per path, and say which.** A recall that times out serves only
  lines that need no question, and a listing with no key withholds the rest.
- **Cache a gate verdict by text hash, not by id,** so a planted line renamed
  under a new id is still withheld.
- **Commit the eval sets before the change they measure,** and publish the
  comparison you lose.

### Avoid

- **A retire that dedupe cannot see.** If the extractor lists live lines only,
  a retired value comes back on its next mention. List retired values to the
  write gate, keyed on the text.
- **A verified status that the writer grants itself.** If verification
  records origin, name it origin, and keep a separate state for review.
- **Whole-file rewrites from several processes without a shared lock.**

### Fit

This suits a team that already keeps rules in `CLAUDE.md` or Cursor rules and
wants them kept current from chat, shared through git and enforced at the tool
call. It assumes a paid hosted model on every turn and every prompt, and
accepts sending scrubbed chat text to it. Anyone who must run offline, keep
chat off third-party servers, or make a correction stick should walk away. A
single developer already on Claude Code's auto memory has the project's own
evidence that it adds little on its own.

## 12. Open Questions

- Will retired lines be listed to decide and dedupe, so a retired value is
  refused rather than saved again?
- Is a separate reviewed state planned beside verified, for lines the agent
  itself wrote?
- Should `MemoryStore` writes take the drain lock, or write through a temporary
  file and rename as `writeLocalJson` does?
- Will the recall negative cases be extended to the Jev path's output, with a
  mock that returns the superseded id as relevant?

## Appendix: File Index

- **Storage and schema:** `src/types.ts`, `src/memfile.ts`, `src/store.ts`,
  `src/provenance.ts`.
- **Write path:** `src/hook.ts` (`captureTurns`, `evaluateTurnInner`,
  `drainTurns`), `src/queue.ts`, `src/decide.ts`, `src/combine.ts`,
  `src/write.ts`, `src/dupe.ts`, `src/gate.ts`.
- **Retrieval and context:** `src/recall.ts`, `src/guard.ts`.
- **Correction and trust:** `src/cli-main.ts` (`forget`, `wrong`, `trust`,
  `add`), `src/trust.ts`, `src/audit.ts`.
- **Integration:** `src/mcp.ts`, `src/tools.ts`, `src/cursor.ts`,
  `src/watch.ts`, `src/daemon.ts`, `plugin/`, `pane/hooks/register.tsx`.
- **Guard, read where it consumes memory:** `src/guardrail.ts` (`loadRules`,
  `tamperCheck`, `decideGuard`).
- **Tests and evals:** `test/recall-fallback.test.ts`, `test/forget.test.ts`,
  `test/mcp.test.ts`, `docs/benchmark.md`, `eval/`, `results/`.
- **Not read:** most of `src/guardrail.ts`, `src/prefilter.ts`, `src/shell.ts`,
  `src/localrules.ts`, `src/filerules.ts`, the LLM writer in `src/llm/`,
  `src/questions.ts` beyond the families, `src/bench.ts`, the eval harness
  scripts, `site/` and most of `docs/`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E 'const existing = store\.active\(\)|existingMemories: existing' -- src` — `src/gate.ts:36`, `:46`, `src/hook.ts:466`, `:481`; every write gate lists live lines only.
- `git grep -n -E 'retired|superseded' -- src/dupe.ts src/gate.ts src/combine.ts` — type and supersede handling only; no check of a new line against retired text.
- `git grep -n -E 'writeFileSync\(.*log\.jsonl|log\.jsonl.*slice' -- src` — no match; control `git grep -n -E 'appendFileSync' -- src` lists `src/jev.ts:193` and `src/provenance.ts:40`.
- `git grep -n -E 'event: "(retired|always|duplicate|withheld)"' -- src` — `src/cli-main.ts:876`, `:907`, `:1212`, `src/guard.ts:221`, `src/hook.ts:468`; no save or supersede event.
- `git grep -n -i -E 'valid_?from|valid_?to|validFrom|validUntil' -- src` — no match; control `git grep -c -E 'retiredAt' -- src` matches three files.
- `git grep -n -i -E 'user_?id|tenant|agent_?id' -- src` — prompt examples and a transcript reader's `agentId`; no scope field on a line.
- `git grep -n -E '\.stale' -- src` — the audit, the list printer, the parser and the serializer; no filter.
- `git grep -n -i -E 'lock' -- src/store.ts src/gate.ts src/mcp.ts` — no match; control `git grep -c -E 'lock' -- src/queue.ts` matches.
- `git grep -n -i -E 'arxiv|bibtex|CITATION|doi\.org' -- README.md docs` — no match.

## History

**2026-12-15** — [`aab4d40d2c81bc902c08e8e7c92492fdbcaa5682`](https://github.com/Avinash-jetwani/jevmem/commit/aab4d40d2c81bc902c08e8e7c92492fdbcaa5682) — first report, at a docs-site commit after the 0.7.11 release, dated 9 December 2026. Two marks, `trust_state` and `negative_eval`; human review, tombstone and audit log withheld with the reasons in [section 9](#9-reliability-safety-and-trust). Screened before reading: auto-run surfaces in the Claude Code and pane plugin hooks and `server.json`, build-time execution in two eval fixtures' `conftest.py` and `package.json`, and two unpinned eval-project manifests. Read only with `git grep` and `sed`; nothing installed, built or run.
