---
title: "Cross-Agent Memory Kit"
eyebrow: "A post-session distiller that turns coding-agent transcripts into facts in MCP Memory Service"
description: "A Python kit that distils Claude Code, Codex and Cursor sessions into facts in MCP Memory Service, with provenance tags and a run ledger."
root: ../..
page_kind: system
source_name: "internetyev/cross-agent-memory-kit"
source_url: https://github.com/internetyev/cross-agent-memory-kit
archive_name: "internetyev--cross-agent-memory-kit"
revision: dd0838568a797f3dcbeb6db760840c31e5410385
revision_url: https://github.com/internetyev/cross-agent-memory-kit/commit/dd0838568a797f3dcbeb6db760840c31e5410385
analyzed_at: 2026-12-14
licence: "MIT in LICENSE, copyright 2026 internetyev; no rider. MCP Memory Service, which holds every memory, is a separate Apache-2.0 project installed unpinned"
size: "3,837 lines of Python in 23 files outside tests, plus 424 lines of shell; the memory path is distill/engine.py (159 lines), distill/storage.py (315), distill/providers.py (581), distill/prompt.md (132) and the two scanners (392 and 162)"
activity: "12 commits by one author from 3 June to 6 November 2026, ten of them on 3 and 4 June; VERSION reads 0.2.0-dev and no tag is pushed"
tests: "27 unittest cases in four files with six JSONL fixtures, covering the adapters, the Codex provider call, the Codex scanner's failure state, identity tagging and the skill text; none exercises store_results or run_distillation; none run for this reading"
capabilities: ""
stack_storage: "sqlite, delegated"
stack_retrieval: ""
stack_source: "reviewed"
matrix:
  memory_unit: "Two kinds, both rows in MCP Memory Service written by the kit. An artifact: a one-to-three-sentence summary of a deliverable, headed with its type and project slug, memory_type artifact. A fact: one self-contained sentence with model-chosen tags and a memory_type of preference, decision, reference, project, feedback, completed-project or lesson"
  storage: "The MCP Memory Service SQLite-vec file at the OS default path or MCP_MEMORY_SQLITE_VEC_PATH, opened in the hook's process through SqliteVecMemoryStorage and MemoryService; a distill_runs table the kit creates in the same file; per-scanner JSON state under ~/.local/state/cross-agent-memory-kit"
  retrieval: "None in the kit's code. A skill tells the agent to call MCP Memory Service's memory_search, memory_list and mistake_note_search when the user asks or before a risky task; nothing is injected at session start. The multi-user skill tells it to search the private and the shared server and merge"
  write: "One LLM call per finished session: a SessionEnd hook for Claude Code, daily launchd scanners for Codex and Cursor. The model's JSON is stored item by item with provenance metadata and tags, unreviewed. Agents can also store directly through the server's memory_store tool"
  update_delete: "None in the kit. A correction is a new fact, typically memory_type feedback, beside the old one. Deletion is whatever MCP Memory Service's own tools offer. A provenance backfill helper rewrites metadata and tags on legacy rows with --apply"
  scoping: "Physical partition only. Multi-user mode runs two servers on separate databases and Cloudflare D1s, and the hook writes to the private one by MCP_MEMORY_SQLITE_VEC_PATH. owner and scope tags are written and, by the project's own account, descriptive; artifacts carry a client tag no read path applies"
  integration: "A Claude Code SessionEnd hook, Codex and Cursor scanners under launchd on macOS, two retrieval skills, MCP server blocks printed for Claude Code, Codex, Cursor, Windsurf, Gemini CLI, Kiro and Hermes, and two install wizards"
  background: "Codex and Cursor scanners at 04:00 daily, five sessions a run over a 14-day lookback, after 30 quiet minutes; the Codex one has a lock, backoff, quarantine and a circuit breaker"
  trust: "None. The distiller's output is written as returned; nothing carries a status or confidence, and the prompt's exclusions for duplicates and secrets are instructions to the model with no check in code"
  strengths: "One shared engine behind three per-agent adapters and wrappers; normalised provenance on every row naming source agent, session, ingestion path and distiller model; a run ledger that records skipped, empty and failed runs as well as stored ones; a Codex scanner with per-session state written atomically, exponential backoff, quarantine, a circuit breaker and a single-instance lock; a baseline pass at install so history is not distilled"
  risks: "A scanned session is marked processed by id and never read again, so turns added after the first distillation are lost; five sessions a day against a 14-day window lets a backlog age out unrecorded; no review, validation or dedup against the store, so a correction appends beside what it corrects; the README's hook command runs the script under system Python, where the storage import fails after the model call is paid; the hook writes the SQLite cache directly while the docs say the hybrid server syncs it"
---

## 1. Executive Summary

Cross-Agent Memory Kit is a distillation pipeline in front of
[MCP Memory Service](../mcp-memory-service/). When a Claude Code, Codex or
Cursor session ends, it sends the user and assistant text to one LLM call,
asks for artifacts and facts as JSON, and writes each one into the service's
SQLite file with normalised provenance. Retrieval is the service's own MCP
tools, driven by a skill. The notable part is the plumbing around one shared
engine: a run ledger that keeps failures and skips, and a Codex scanner with a
real failure ladder. The weak part is everything after the write. The kit
stores the model's output unreviewed, never compares it with what is stored,
and has no path that corrects or retires a memory.

The trigger side is uneven in a way that loses memories. The scanners mark a
session processed by its id and never look at it again, so turns added to a
resumed session are not distilled. They drain five sessions a day from a
14-day window, so a heavier user's excess ages out with no record. The Claude
hook keeps no state at all.

**Licence.** MIT, no rider. The licence covers the wrapper only: every memory
lives in MCP Memory Service, which `scripts/install.sh:140-148` installs with
no version, so what `SqliteVecMemoryStorage` and `MemoryService.store_memory`
do at a given install is set by whatever release was current that day.

## 2. Mental Model

A memory here is whatever one model call says a session was worth keeping.
There are two kinds. An **artifact** is a deliverable: a feature, script,
migration or analysis, summarised in one to three sentences with its project
slug, optional per-domain slug, type and path. A **fact** is one self-contained
sentence with free tags and a `memory_type` from seven values: `preference`,
`decision`, `reference`, `project`, `feedback`, `completed-project` and
`lesson` (`distill/prompt.md:34-104`). The prompt asks for zero to two of each
and says *"Be strict"* (`:50`, `:79`).

The model's answer is treated as true. Nothing in the kit gives a stored item a
state, a confidence or a way to be doubted. Identity is MCP Memory Service's
content hash, so only a verbatim repeat collides with an existing row.

A memory stops being acted on in only two ways, neither of them the kit's. A
person or agent deletes it through the server's tools, or it ranks too low to
be retrieved. A correction does not replace anything: the prompt routes *"a
correction the user gave the agent"* to `feedback` (`distill/prompt.md:94`),
which is stored as a new row beside the decision it corrects. The retrieval
skill asks the agent to *"mention"* stale or contradictory results so the user
can decide (`skills/mcp-memory-query/SKILL.md:177-178`).

```mermaid
%% caption: three triggers feed one distiller whose JSON is stored unreviewed; the scanners mark a session done by id, so later turns of the same session never reach the model
flowchart TD
  subgraph triggers [" "]
    direction TB
    claude["Claude Code SessionEnd<br/>async hook, no state"]
    codex["Codex scanner<br/>04:00 daily, five a run,<br/>14-day lookback"]
    cursor["Cursor scanner<br/>same schedule,<br/>no backoff"]
    claude ~~~ codex ~~~ cursor
  end
  triggers --> adapt["Adapter keeps user and<br/>assistant text only"]
  adapt --> gate{"500 chars<br/>or more?"}
  gate -->|"no"| skip["distill_runs row,<br/>skipped"]
  gate -->|"yes"| trunc["Keep the last<br/>80,000 chars"]
  trunc --> llm["One LLM call:<br/>prompt.md, registry,<br/>transcript, no store read"]
  llm --> json{"JSON with<br/>items?"}
  json -->|"no"| failed["distill_runs row,<br/>failed or empty"]
  json -->|"yes"| store["store_memory per item:<br/>provenance, owner and<br/>scope tags, model tags"]
  store --> db["MCP Memory Service<br/>SQLite file"]
  db --> runs["distill_runs row,<br/>stored, counts only"]
  runs --> mark["Scanner marks the<br/>session id processed;<br/>later turns never read"]
  mark ~~~ recall
  recall["Next session: agent calls<br/>memory_search when<br/>the skill says to"]
  db -.-> recall
```

## 3. Architecture

The repository is a Python package, `distill/`, plus entry points around it.
`hooks/distill_session.py` is the Claude Code `SessionEnd` wrapper. The two
scanners in `wrappers/` are pull-based CLIs for Codex and Cursor, installed as
launchd jobs from `launchd/memory-distill.plist.template`. Two wizards,
`onboard.py` and `onboard_multiuser.py`, write `.env` and
`config/providers.yaml` and print MCP server blocks for the user to paste.
`scripts/setup_multiuser_cloudflare.sh` creates Cloudflare D1 databases and
Vectorize indexes.

The engine is three layers (`README.md:403-413`). An adapter turns a raw
transcript into a `NormalizedTranscript` (`distill/transcript_schema.py:18-35`).
The engine renders the prompt, calls the provider and orchestrates storage
(`distill/engine.py:31-130`). Storage opens MCP Memory Service in-process
(`distill/storage.py:32-40`). Eight providers sit behind one dispatcher: four
vendor CLIs as subprocesses and four APIs through LangChain
(`distill/providers.py:111-131`).

Everything durable is in two places. Memories and the `distill_runs` table are
in the MCP Memory Service SQLite file, at the OS default path or
`MCP_MEMORY_SQLITE_VEC_PATH` (`distill/storage.py:16-21`, `:35`). Scanner state
is JSON under `~/.local/state/cross-agent-memory-kit/`
(`wrappers/codex_session_scan.py:27-30`).

### Deployment and ergonomics

An operator needs MCP Memory Service in a venv at
`~/.local/share/mcp-memory-service-venv/`, Python 3.10 or newer, and one LLM
provider. The default is the `claude` CLI on a subscription with
`claude-haiku-4-5-20251001` (`distill/providers.py:27-36`, `:71-90`). The kit
stores nothing without a model call; an agent's own `memory_store` through the
server needs none. Multi-device and multi-user modes add a Cloudflare account
with D1, Vectorize and Workers AI. The scanner installers call `launchctl`
(`scripts/install_codex_watcher.sh:41-43`), so on Linux the Codex and Cursor
paths run only by hand. Install is `python3 onboard.py`, which delegates to
`scripts/install.sh`; nothing edits an agent's configuration. The store is
SQLite, readable with `sqlite3`, and the README tells agents never to delete or
recreate it (`README.md:131-151`).

## 4. Essential Implementation Paths

- **Trigger, Claude Code.** `main` reads the hook's JSON from stdin, falls back
  to `~/.claude/projects/<cwd slug>/<session>.jsonl` when no transcript path is
  given, and calls `run_distillation` (`hooks/distill_session.py:32-55`). It
  keeps no processed-session state and does not consult `distill_runs`.
- **Trigger, Codex.** `run_scan` takes quiet files from `~/.codex/sessions`
  and `archived_sessions`, oldest first, skips any session id already in
  `processed`, and writes state after each session through a temp file and
  `replace` (`wrappers/codex_session_scan.py:107-257`, `:289-305`, `:323-327`).
  `ScannerLock` takes a non-blocking `flock` (`:45-64`).
- **Trigger, Cursor.** The same shape without the failure state: a failed
  session is logged and retried at every run (`wrappers/cursor_session_scan.py:30-99`,
  `:78-80`).
- **Adapters.** Each keeps only `user` and `assistant` text blocks and builds
  provenance with `build_source_provenance` (`distill/adapters/claude.py:25-73`,
  `distill/adapters/codex.py:27-96`, `distill/provenance.py:9-39`).
- **Extraction.** `run_distillation` skips under 500 characters, keeps the last
  80,000, loads the optional client registry and renders the prompt
  (`distill/engine.py:17-18`, `:40-62`, `:133-135`). The prompt contains the
  registry and the transcript; it holds nothing read from the store.
- **Provider call.** Codex gets the prompt on stdin with `--ephemeral`,
  `--sandbox read-only`, `--ignore-user-config` and a JSON schema
  (`distill/providers.py:195-260`, `:263-299`). The Claude, Gemini and Cursor
  CLIs get it as an argument, and their answers go through
  `_extract_json_object`, which returns the first balanced object
  (`:134-158`, `:161-191`, `:308-348`).
- **Write.** `store_results` opens `SqliteVecMemoryStorage`, wraps it in
  `MemoryService`, and calls `store_memory` once per artifact and once per fact
  (`distill/storage.py:24-132`).
- **Run ledger.** `record_distill_run` creates `distill_runs` if absent and
  inserts one row per run for `stored`, `empty`, `skipped` and `failed`
  (`distill/storage.py:135-232`, `:280-315`; callers at
  `distill/engine.py:45-53`, `:72-81`, `:88-98`, `:111-123`).
- **Retrieval.** None in code. `skills/mcp-memory-query/SKILL.md:96-179` and
  `skills/mcp-memory-multiuser/SKILL.md:37-77` tell the agent which server
  tools to call.
- **Correction.** None. `wrappers/provenance_backfill.py:35-74` is the one
  writer that changes an existing row, and it changes metadata and tags only.
- **Tests.** `tests/test_transcript_adapters.py`, `tests/test_codex_provider.py`,
  `tests/test_codex_scanner.py`, `tests/test_memory_query_skill.py`.

## 5. Memory Data Model

```text
artifact  content  "ARTIFACT: <type> for <slug> (domain: <d>)\npath: <p>\n<summary>"
          memory_type artifact
          tags  artifact, agent:, surface:, provider:, ingestion:, distiller:,
                owner:, scope:, client:<slug>, type:<type>, session-<8 hex>, domain:<d>
fact      content  one sentence from the model
          memory_type  model's choice, default "note"
          tags  model's tags + the provenance, identity and session tags above
metadata  provenance_version, source_agent, source_surface, source_provider,
          source_model, source_transcript_path, source_session_id, source_cwd,
          source_started_at, source_ended_at, ingestion_method,
          distiller_provider, distiller_model, owner, memory_scope,
          plus aliases agent, session_id, source_path, source = "session-distill"
distill_runs  one row per run: times, source, provider, model, token counts,
          status, reason, character counts, returned and stored counts
```

The provenance fields come from `distill/provenance.py:24-39` and `:52-69`, the
tags from `:72-80` and `distill/storage.py:84-93`, `:119`. A fact's `memory_type`
is passed through as the model wrote it, defaulting to `note`
(`distill/storage.py:123`); only the Codex schema constrains its type to a
string (`distill/providers.py:290`). Facts carry no project tag, by design:
the prompt calls them *"durable cross-project insights"* (`distill/prompt.md:4`).

There is no validity time, version, status or supersession link. The source
session's start and end times are the only temporal fields the kit adds.
`distill_runs` stores counts, not content hashes, so a memory joins back to its
run only through `source_session_id`, and ambiguously when a session was
distilled twice.

## 6. Retrieval Mechanics

The kit retrieves nothing itself. The single-user skill tells the agent to call
`memory_search` in semantic mode with a limit of 10, `quality_boost: 0.3` when
precision matters, and `max_response_chars: 30000`
(`skills/mcp-memory-query/SKILL.md:148-155`). It sends tag and type questions to
`memory_list`, and *"before starting a task"* questions to
`mistake_note_search` (`:98-109`). Retrieval is on demand, and the skill says
stored memories *"are not injected automatically when a session starts"*
(`:59-60`).

Nothing narrows a search to the current project. Artifacts carry
`client:<slug>`, but neither skill mentions it, and facts carry no project tag
at all. A fact about one repository's test setup is a candidate answer in every
other repository. The multi-user skill tells the agent to query both servers,
merge, de-duplicate and label hits private or shared
(`skills/mcp-memory-multiuser/SKILL.md:37-47`). The merge and the
de-duplication are the model's.

The skill tells the agent how to read an empty result: *"no matching memories
were returned"*, never a global absence, because a hybrid backend may still be
syncing (`skills/mcp-memory-query/SKILL.md:67-69`).

## 7. Write Mechanics

**Writes never block the agent.** The Claude hook runs with `async: true` and a
300-second timeout, and `LESSONS_LEARNED.md:35-37` records that without it the
session-close UI waits 30 to 60 seconds on the model. A Claude session's
memories are retrievable once that call returns. A Codex or Cursor session's
are retrievable after its file has been quiet for 30 minutes and the next 04:00
run reaches it, so typically within a day (`launchd/memory-distill.plist.template:21-26`,
`:39-45`).

**The daily drain is capped by count against a sliding window.** Both
installers render the same template with `--limit 5` and `--lookback-days 14`.
Candidates are sorted oldest first and already-processed ids do not use a slot
(`wrappers/codex_session_scan.py:174-177`, `:305`). A user who averages more
than five quiet sessions a day accumulates a backlog. Its oldest entries pass
the 14-day edge and leave the candidate set with no `processed` or `failures`
entry. The README says the Cursor job uses `--limit 0` to drain everything
(`README.md:274`); the installer renders the template's `5`
(`scripts/install_cursor_watcher.sh:32-38`).

**A scanned session is done by id.** Both scanners write the transcript's
`mtime` into the processed record and never compare it
(`wrappers/codex_session_scan.py:344`, `wrappers/cursor_session_scan.py:88`). A
session resumed after its first distillation keeps its id, so the turns added
later are never distilled unless someone passes `--reprocess`. That flag
re-distils the whole transcript and stores a second paraphrase of everything
the first pass kept.

**No deduplication against the store.** The prompt tells the model to exclude
*"Duplicates of facts you would expect to already exist"* and anything already
in `CLAUDE.md` or `AGENTS.md` (`distill/prompt.md:75-76`). The model is shown
neither. A decision restated in three sessions becomes three facts unless the
model's wording repeats exactly.

**Per-item failures are counted, not retried.** A failed `store_memory` is
logged and skipped (`distill/storage.py:107-111`, `:126-130`), the run is still
`stored` with the lower count, and the scanner marks the session processed
(`wrappers/codex_session_scan.py:239-248`).

**Operational cost.** One model call per eligible session, on at most 80,000
characters of its tail plus a 132-line prompt. Nothing re-reads or rewrites the
store. The read side injects nothing by default; a skill-driven search returns
up to 30,000 characters into the conversation where the agent asked, after any
cached prefix.

## 8. Agent Integration

Each agent gets the same MCP server and a copy of a skill; only Claude Code gets
an automatic writer. The README carries config blocks for Claude Code, Codex,
Cursor, Windsurf, Gemini CLI, Kiro and Hermes, and explains that Lovable needs
the server reachable over HTTPS (`README.md:153-373`). The skill is the agent's
whole contract with memory: when to search, which tool, how to present
provenance (`skills/mcp-memory-query/SKILL.md:174-175`), and to store on *"remember
this"* (`:183-198`).

The agent keeps full write and delete reach on the server. The skill's
`memory_harvest` step is a request to preview with `dry_run: true` and ask the
user (`skills/mcp-memory-query/SKILL.md:207-208`); the tool itself takes the
flag from the agent. In multi-user mode the choice between private and shared
store is the agent's, guided by prose that says to ask one question when a note
*"might be sensitive"* (`skills/mcp-memory-multiuser/SKILL.md:81-105`).

Adapting to another agent is the advertised path: a new adapter emitting
`NormalizedTranscript` and a wrapper that owns triggering and state
(`LESSONS_LEARNED.md:63-67`).

## 9. Reliability, Safety, and Trust

**Provenance is the kit's strongest property.** Every row names the source
agent, surface, session, transcript path, ingestion method and the distiller's
provider and model (`distill/provenance.py:52-69`). The skill asks the agent to
print it with each hit. What provenance cannot say is whether the model read the
session correctly, and nothing else in the kit can either.

**The distiller's output is the memory.** Tags and `memory_type` pass through
from the model (`distill/storage.py:117-125`). Only the Codex call constrains
the shape with a schema; the others accept the first balanced JSON object in
the reply. Text in the transcript, including web content an assistant quoted,
reaches a model whose answer is stored without review. Only the Codex call
names a sandbox for the distiller (`distill/providers.py:212-214`). The
Cursor call passes `--trust` and `--mode ask` (`:326-332`), and the Claude and
Gemini calls run with the CLI's default tool policy.

**Secret exclusion is an instruction.** The prompt excludes *"Secrets of any
kind"* (`distill/prompt.md:77`); no code redacts. The transcript goes to the
chosen provider and, when `LANGSMITH_TRACING` is on, to LangSmith
(`README.md:428-432`). The scanners force tracing off unless set
(`wrappers/codex_session_scan.py:16-17`); the Claude hook follows `.env`.

**The README's hook command loses runs.** The manual block runs the script
directly (`README.md:184`) and says its shebang points at the venv
(`README.md:195`). The shebang is `#!/usr/bin/env python3`
(`hooks/distill_session.py:1`), and `LESSONS_LEARNED.md:9` says that shebang
makes the storage import fail. With the default `claude-cli` provider nothing
before storage imports a third-party package, so the model call runs and is
paid. Then `from mcp_memory_service...` raises inside
`store_results` (`distill/storage.py:32-33`), before any `distill_runs` row is
written. The wizard prints `<venv python> <hook>` (`onboard.py:218-230`) and
avoids this.

**The hook writes the cache, whatever the backend.** `store_results` always
constructs `SqliteVecMemoryStorage` on the local file (`distill/storage.py:35-39`),
also when the server runs the hybrid backend. `MULTI-USER.md:274-276` says the
`memory-private` server *"syncs up"* what the hook wrote. Whether the hybrid
backend picks up rows another process inserted is decided in MCP Memory Service
at an unpinned version, and this reading could not confirm it.

**The backfill bypasses the service.** `provenance_backfill.py --apply` issues
`UPDATE memories SET metadata, tags` directly and leaves `updated_at` unchanged
whenever it is set (`wrappers/provenance_backfill.py:62-66`). Nothing records
the change.

**Multi-user isolation is a database boundary, and the project says so.**
*"Tags organize; they do not isolate"* (`MULTI-USER.md:37`). The private and
shared stores are separate files and separate D1 databases, and the hook's
target is `MCP_MEMORY_SQLITE_VEC_PATH` from one `.env` per checkout
(`distill/providers.py:20-25`). The threat model names the two ways it fails: one
Cloudflare token with D1-edit across every database, and several people on one
OS login (`MULTI-USER.md:58-74`). The `owner:` and `scope:` tags are
descriptive, and a model-supplied `scope:shared` on a fact sits beside the
hook's `scope:private` with nothing to reconcile them (`distill/storage.py:119`).

**Failure handling is good on one scanner of three triggers.** The Codex
scanner records each failure with an attempt count, backs off from an hour
doubling to a seven-day cap, quarantines after three attempts, trips after
three consecutive failures and holds a lock (`wrappers/codex_session_scan.py:351-388`,
`:164-167`, `:233-236`). The Cursor scanner retries a failing session at every run with no
cap. The Claude hook gets one attempt; a provider error leaves a `failed` row
and the session is not revisited.

No SECURITY.md is in the tree, at the root or under `.github/`.

## 10. Tests, Evals, and Benchmarks

27 `unittest` cases in four files, 504 lines, with six JSONL fixtures. I ran
none of them and installed, built and ran nothing.

- `tests/test_transcript_adapters.py` (13): the three adapters and the fake one
  against fixtures, empty and malformed transcripts, usage parsing, a
  `distill_runs` insert with missing metadata, the usage report, and identity
  tagging from environment variables.
- `tests/test_codex_provider.py` (7): the Codex call with `subprocess.run`
  mocked: stdin transport, the flags, empty, malformed, failing and timed-out
  output, and tracing off by default.
- `tests/test_codex_scanner.py` (6): backoff and quarantine timing, state
  migration, the circuit breaker, the scan limit, a persisted parse failure and
  the lock.
- `tests/test_memory_query_skill.py` (1): the skill text says retrieval is
  read-only and no longer tells the agent to scan before every query.

Nothing tests `store_results` or `run_distillation`, so the write into MCP
Memory Service, the tag merge and the partial-failure path are untested. No
test stores a memory and reads it back. The `assertNotIn` cases assert about a
tag list and a skill file, not a retrieval result. No benchmark, eval harness
or paper is in the repository.

Before trusting it I would want a test that a resumed session's new turns are
distilled, one that a backlog over the daily cap is not dropped, and one that a
correction makes the corrected fact unretrievable.

## 11. For Your Own Build

### Steal

- **Put the distiller's model and provider on every row it writes.** When a
  cheaper model is swapped in, the memories it wrote stay identifiable.
- **Log skipped, empty and failed runs as rows, not only successes.** Token
  cost and silent loss are then the same query.
- **Mark existing history as baseline when a watcher is installed,** so turning
  capture on does not distil years of sessions in one night.
- **Run a CLI distiller ephemeral, schema-bound and isolated from the user's
  configuration,** so it cannot create input for its own scanner.
- **Separate the per-agent trigger from the shared policy.** An adapter, a
  wrapper that owns state, and one engine that never branches on the agent.

### Avoid

- **Marking a session done by its id.** Store a watermark, a message count or
  an offset, and distil the increment.
- **A count cap per run against a sliding lookback window.** Either drain to
  empty or record what ages out.
- **Asking a model to skip duplicates of a store it cannot see.** Retrieve the
  nearest existing memories into the prompt, or deduplicate after.
- **Storing a correction as a new fact.** Without a link to what it corrects,
  both are retrieved and the agent arbitrates.

### Fit

This suits one developer, or a small team or family that trusts one another,
who already runs MCP Memory Service and wants it filled without anyone
remembering to save. It assumes macOS for the scanners and a CLI subscription
for the model. It does not suit anyone who needs to review what is kept, correct
it, or keep one project's lessons out of another's answers. The kit has no
surface for any of those, and the underlying service's own mechanisms are not
wired in. Read [MCP Memory Service](../mcp-memory-service/) for what the store
does; this repository decides only what goes into it.

## 12. Open Questions

- Does MCP Memory Service's hybrid backend sync rows that another process wrote
  into its SQLite cache, and at which release? The multi-device and multi-user
  modes depend on it.
- Are `completed-project`, `lesson`, `feedback` and `artifact` accepted by the
  service's memory-type ontology at the installed version, or rewritten to a
  default? The prompt says the type *"controls how it is later retrieved"*
  (`distill/prompt.md:85`).
- Does a resumed Claude Code session fire `SessionEnd` again with the same
  transcript, and so distil its first part twice?
- Is the Cursor job meant to run with `--limit 0`, as the README says, or `5`,
  as the template renders?

## Appendix: File Index

- **Engine and policy:** `distill/engine.py`, `distill/prompt.md`,
  `distill/providers.py`, `distill/registry.py`.
- **Storage and provenance:** `distill/storage.py` (`store_results`,
  `record_distill_run`, `_identity_tags_and_metadata`, `_DISTILL_RUNS_SCHEMA`),
  `distill/provenance.py`, `distill/transcript_schema.py`.
- **Adapters:** `distill/adapters/claude.py`, `codex.py`, `cursor.py`, `fake.py`.
- **Triggers:** `hooks/distill_session.py`, `wrappers/codex_session_scan.py`,
  `wrappers/cursor_session_scan.py`, `launchd/memory-distill.plist.template`,
  `scripts/install_codex_watcher.sh`, `scripts/install_cursor_watcher.sh`.
- **Retrieval contract:** `skills/mcp-memory-query/SKILL.md`,
  `skills/mcp-memory-multiuser/SKILL.md`.
- **Maintenance and accounting:** `wrappers/provenance_backfill.py`,
  `wrappers/usage_report.py`, `distill/usage_ingest.py`.
- **Install and multi-user:** `onboard.py`, `onboard_multiuser.py`,
  `scripts/install.sh`, `scripts/setup_multiuser_cloudflare.sh`,
  `MULTI-USER.md`, `MULTI-DEVICE-SYNC.md`, `LESSONS_LEARNED.md`.
- **Tests:** `tests/*.py`, `tests/fixtures/transcripts/*.jsonl`.

### Recorded searches

Run with `git grep` at the tree root of the pinned checkout. Each pattern was
first run against a term it ought to match.

- `git grep -n -i -E 'delete|forget|tombstone|supersed|unlink|rmtree' -- '*.py' '*.sh'` — statements in `onboard.py`, `onboard_multiuser.py` and `scripts/install.sh` that the tools never delete the database, and a `deleted_at IS NULL` read in `wrappers/provenance_backfill.py:42`; no deleting call. Control: `git grep -c -i -E 'store_memory' -- '*.py'` — 2 in `distill/storage.py`.
- `git grep -n -E 'retrieve|search_memories|memory_search|recall' -- '*.py'` — no match; the kit's code has no read path. Control: `git grep -n -E 'store_memory' -- '*.py'` matches `distill/storage.py:101`, `:120`.
- `git grep -n -i -E 'redact|secret|mask' -- '*.py'` — no match. Control: `git grep -n -i 'secrets' -- distill/prompt.md` matches `:71`, `:77`.
- `git grep -n 'mtime' -- wrappers/` — the candidate filters and the two processed records; no comparison against a stored `mtime`.
- `git grep -n -i -E 'valid_from|valid_to|valid_at|expires|ttl'` — no match. Control: `git grep -n -i -E 'started_at'` matches `distill/provenance.py`.
- `git grep -n -i -E 'verified|candidate|confidence|status' -- distill/storage.py distill/prompt.md` — only the `distill_runs.status` column and its index; no memory status.
- `grep -n -E 'client:|project|cwd' skills/*/SKILL.md` — no match; neither skill filters by project.
- `git grep -n -i -E 'arxiv|bibtex|citation|doi\.org'` — no match; no paper.
- `git ls-files | grep -i security` — no match; no SECURITY.md.

## History

**2026-12-14** — [`dd0838568a797f3dcbeb6db760840c31e5410385`](https://github.com/internetyev/cross-agent-memory-kit/commit/dd0838568a797f3dcbeb6db760840c31e5410385) — first report, at `dd08385` (a README author section, dated 6 November 2026; the last code change is `9dc737b` of 29 June). No mark: the scope tags are descriptive by the project's own account, `distill_runs` counts runs rather than recording mutations, and nothing reviews or retrieves in the kit's code ([section 9](#9-reliability-safety-and-trust)). Screened before reading: one auto-run surface, the `SessionEnd` hook in `hooks/`, wired by hand and read as data; seven unversioned packages in `scripts/install.sh`. Read only; nothing installed, built or run.
