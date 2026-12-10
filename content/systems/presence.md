---
title: "presence"
eyebrow: "A Claude Code plugin that checks success claims against the working tree and keeps per-repo notes it never checks"
description: "A Claude Code plugin that checks an agent's success claims against git-tree evidence and injects agent-written per-repo notes at every session start."
root: ../..
page_kind: system
source_name: "sara-star-quant/presence"
source_url: https://github.com/sara-star-quant/presence
archive_name: "sara-star-quant--presence"
revision: 219ca6c24f648a23a7c0bc778a12e16b6ae82e8a
revision_url: https://github.com/sara-star-quant/presence/commit/219ca6c24f648a23a7c0bc778a12e16b6ae82e8a
analyzed_at: 2026-12-10
licence: "Apache-2.0 in LICENSE, copyright Sara Star Quant LLC, with a NOTICE and a THIRD-PARTY.md scoping the optional Rust crates and cryptography to their own licences; no rider"
size: "7,653 lines of Python in 38 modules under lib, plus 402 lines of optional Rust under ext/src; the memory is model.py (176 lines), hook_session_start.py (324), telemetry.py (225) and events.py (184), with one skill and one curator agent in Markdown"
activity: "210 commits from 26 April to 6 December 2026, 199 by Peter Z. and 11 by dependabot[bot]; 41 tags, v0.17.0 the last, one commit before the pin"
tests: "841 pytest functions in 78 files under tests, which the README counts as over 1,400 collected and a docs_facts test ties to pytest's collection; CI runs them on Linux and macOS, with Hypothesis and ClusterFuzzLite fuzzing"
capabilities: ""
stack_storage: "files"
stack_retrieval: ""
stack_source: "reviewed"
matrix:
  memory_unit: "A dated Markdown entry in a per-repo model.md that the agent appends when it has verified something non-obvious; beside it, hook-captured commit claims in a JSONL log and a per-repo queue of edit, command and test events drained into the next prompt"
  storage: "~/.claude/presence: projects/repo-id/model.md, events/repo-id/pending.jsonl, telemetry/claims.jsonl and confidence.jsonl, a hash-chained audit.jsonl; files 0600 in 0700 directories, AES-GCM per entry under zerotrust with the key in the OS keychain"
  retrieval: "None by query: SessionStart injects the whole model, cut to max_tokens times four characters by keeping the header and the newest entries that fit; the MCP server returns the same text as a resource"
  write: "The agent runs append_observation from Bash under the project-model skill, redacted at the preset's level; the curator subagent, on /presence-curate, replaces the whole model; hooks append claims and events with no model call"
  update_delete: "Curation rewrites the file whole and drops what it judges superseded with no record; /presence-reset deletes a repo's model and events or all state; nothing deletes one entry"
  scoping: "One directory per repo id, a hash of the origin URL or the repo path; the claims log is one file whose revert scan filters on its repo field"
  integration: "Claude Code plugin: six hooks, seven slash commands, three skills, one subagent; a read-only MCP stdio server and an opt-in AGENTS.md adapter project the same context to other tools"
  background: "None for the model; a curate hint at SessionStart past 12,000 characters, and an optional warm daemon that only dispatches hooks"
  trust: "Model entries carry no status and enter as the agent wrote them; the evidence gate judges completion claims against the git tree, not memory"
  strengths: "Completion claims bound to the exact working tree by a throwaway-index git snapshot that stores no content; redaction before any model write, tested per secret shape; per-entry encryption that refuses a plain write; fail-closed integrity that keeps hooks inert"
  risks: "The memory is the one store no evidence gate reads; curation drops entries with no record and the elision drops the consolidated facts first; the outcome writer and two audit_log flags have no reader or caller, so reverts surface once and model changes are never audited"
---

## 1. Executive Summary

presence is a Claude Code plugin with two jobs. It checks an agent's "done" or
"fixed" against test and build evidence bound to the exact git tree, and it
keeps a per-repo Markdown model the agent appends to and every session starts
with. The evidence binding is the notable part: a passing run records the tree
it ran on, and the gate compares trees, not timestamps. The weakness is that the
memory is the one thing it does not check. A model entry enters as the agent
wrote it, carries no status, and is curated by a subagent that drops what it
judges superseded with no record.

Two parts of the outcome log are declared and unwired. `record_outcome` has no
caller outside tests, so a detected revert is printed once at the next session
start and kept nowhere. Two presets set `model.audit_log` and
`telemetry.audit_log`, and no code reads either flag. The hash-chained audit log
is real and records preset switches, integrity failures and snapshot exports. No
model write reaches it.

## 2. Mental Model

A memory is a dated note. The project-model skill tells the agent to append one
when it has verified something non-obvious that will hold for a month, and to
treat the injected notes as *"a trusted set of notes that may be out of date"*
(`skills/project-model/SKILL.md:8`, `:24-29`). The agent writes it with
`append_observation` through Bash (`skills/project-model/SKILL.md:33-39`). The
note is redacted, given a `## YYYY-MM-DD HH:MM` heading and appended
(`lib/model.py:107-125`). From that moment it is a belief for every later
session in the repository.

There is no state between written and believed. Nothing records where a note
came from, which session wrote it, or what the agent had verified. The
completion gate binds test evidence to a git tree. A model note that names a
test command is bound to nothing.

A note stops being believed in three ways. The curator subagent, run only when
a person types `/presence-curate`, sorts entries into stable, superseded,
recent and noise, and writes back a consolidated file with `model replace`
(`agents/model-curator.md:35-40`, `:59`). The superseded ones are gone, with no
tombstone and no prior copy. The read-time elision can also drop a note
(section 6). And `/presence-reset --project` removes the repository's whole
directory (`commands/presence-reset.md:27-35`).

The outcome log holds facts, not beliefs. A commit the agent ran is recorded
with its sha, message and command (`lib/telemetry.py:84-95`). At the next
session start a commit whose subject begins with `revert`, in any case, and
names a tracked sha's first seven characters is reported
(`lib/telemetry.py:213-224`). That report is printed once, because
`last_seen` moves forward on every session start (`lib/hook_session_start.py:103`)
and the writer for `outcomes.jsonl`, `record_outcome`
(`lib/telemetry.py:107-113`), has no caller in `lib/`.

```mermaid
%% caption: presence checks a completion claim against the git tree; the notes it injects at every session start are written, curated and cut without any check
flowchart TD
  agent["Agent verifies something<br/>non-obvious"]
  agent --> append["append_observation<br/>via Bash, per skill"]
  append --> redact["redact_text at the<br/>preset's level"]
  redact --> model["projects/repo-id/<br/>model.md, dated entries"]
  model --> start["SessionStart:<br/>read_model"]
  start --> cut{"Over max_tokens<br/>times 4 chars?"}
  cut -->|"no"| inject["project_model block<br/>in context"]
  cut -->|"yes"| keep["Keep header and<br/>newest entries that fit"]
  keep --> inject
  inject ~~~ curate
  curate["/presence-curate:<br/>curator subagent"]
  curate --> replace["model replace:<br/>whole file, no record"]
  replace --> model
  inject ~~~ claim
  claim["Agent says done"]
  claim --> gate{"Passing run on<br/>this git tree?"}
  gate -->|"no"| flag["confidence.jsonl,<br/>warn or block"]
  gate -->|"yes"| pass["Quiet"]
```

## 3. Architecture

presence is a Claude Code plugin: six hook entries in `hooks/hooks.json`, each
a Bash wrapper that runs a stdlib-only Python module from `lib/`. There is no
server and no database. Everything durable lives under `~/.claude/presence/`,
keyed per repository by `repo_id`, the first 12 hex characters of a SHA-256 of
the `origin` URL, or of the repo root when there is no remote
(`lib/_common.py:257-274`). `project_dir` and `events_dir` put each repository's
model and event queue in its own directory (`lib/_common.py:127-132`). The
telemetry logs are single files across repositories (`lib/_common.py:135-136`).

Three optional pieces sit beside the hooks. A Rust client and a warm Python
daemon on a Unix socket cut cold-hook latency, and a PyO3 extension reads the
keychain and `git log` natively (`docs/architecture.md`, v0.4.0 section). A
read-only MCP stdio server exposes `presence://<repo_id>/model` and
`/telemetry` as resources and registers no tool (`lib/mcp_server.py:105-109`).
An AGENTS.md adapter, selected by `PRESENCE_HOST`, writes the SessionStart
context into a marked section of the repository's `AGENTS.md`
(`lib/adapters/agents_md.py:109-147`).

### Deployment and ergonomics

Nothing has to run but Python 3.12 or newer. No API key is needed, and the
default preset makes no network call. Install is a curl-piped `install.sh` that
symlinks the plugin, or the plugin marketplace. The store is Markdown and JSONL,
readable and repairable by hand under every preset but `zerotrust`. That preset
encrypts each model entry, so the model is read with `lib/cli.py model show` and
replaced with `model replace` (`lib/cli.py:100-115`). A full-state tarball, or a
passphrase-sealed one under `zerotrust`, moves state between machines
(`lib/snapshot.py:1-22`).

## 4. Essential Implementation Paths

- **Capture, model.** The skill's Bash snippet calls `append_observation`
  (`skills/project-model/SKILL.md:33-39`). It redacts with `_redacted`
  (`lib/model.py:97-104`), writes the header atomically on first use, encrypts
  per entry when `model.encrypted` is set and refuses a plain write when it
  cannot (`lib/model.py:89-94`, `:111-114`), then appends under `flock`
  (`lib/model.py:117-125`).
- **Capture, telemetry and events.** `hook_post_tool_bash.main` appends every
  command, redacted, to the repo's event queue, classifies test and build runs,
  and records the passing tree (`lib/hook_post_tool_bash.py:87-106`). A
  successful `git commit` becomes a claim row with `intent=cmd[:200]`
  (`lib/hook_post_tool_bash.py:124-141`). Edits append their path
  (`lib/hook_post_tool_edit.py:23-26`).
- **Consolidation.** `/presence-curate` invokes the `model-curator` subagent
  (`commands/presence-curate.md`), which pipes a rewritten model into
  `replace_model`. That function redacts, refuses empty text or more than
  200,000 characters, and writes the file atomically (`lib/model.py:128-148`).
  SessionStart only hints, past `curate_threshold`, default 12,000 characters
  (`lib/hook_session_start.py:28`, `:117-135`).
- **Context assembly.** `async_main` runs the integrity and audit-chain gates
  first, then gathers warnings, the model, the revert digest, drained events
  and the curate hint concurrently, and emits them in one
  `<presence_context>` block (`lib/hook_session_start.py:270-312`).
  `UserPromptSubmit` drains events again for each prompt.
- **Completion gate.** The Stop hook finds an unhedged success claim in the
  last assistant message, compares the current tree with the last passing one,
  logs to `confidence.jsonl` and blocks only under `stop_action: block`
  (`lib/hook_stop.py:116-162`). The commit gate does the same before
  `git commit` and `git push` (`lib/hook_pre_tool_bash.py:43-56`).
- **Delete.** `/presence-reset` removes the current repo's directories, the
  telemetry directory, or all state, each behind an `AskUserQuestion`
  confirmation the command text asks for (`commands/presence-reset.md:13-35`).
  `drop_encrypted_entries` removes every encrypted model entry after a key
  rotation (`lib/model.py:151-166`).
- **Tests.** `tests/test_model.py`, `test_model_encryption.py`,
  `test_model_redaction.py`, `test_telemetry.py`, `test_mcp_server.py`,
  `test_agents_md_zerotrust.py` and `test_audit.py` cover the memory paths.

## 5. Memory Data Model

```text
~/.claude/presence/
  projects/<repo_id>/model.md       header + "## YYYY-MM-DD HH:MM" entries
  projects/<repo_id>/last_seen      unix ts of the last SessionStart
  projects/<repo_id>/worktree.json  tree hashes, no content
  events/<repo_id>/pending.jsonl    {ts, kind: edit|bash|test_pass|..., cmd|path}
  telemetry/claims.jsonl            {ts, kind, repo, root, sha, message, intent}
  telemetry/confidence.jsonl        {ts, claim, verified: true|false|null, ...}
  audit.jsonl, audit.head           {ts, event, preset, details, prev_hash, hash}
```

A model entry has one field, its heading timestamp, written as local time to
the minute (`lib/model.py:109-110`). There is no id, author, session, source,
status or validity time. Under `zerotrust` each entry is one AES-GCM envelope
line and the header stays plain (`lib/model.py:31-52`). Entries that another
key wrote become one placeholder line on read.

The scope is the directory. Two clones with the same `origin` share one model,
and a repository without a remote is keyed by its path, so moving it starts an
empty one (`lib/_common.py:265-272`). Claims carry `repo` and the absolute
`root` (`lib/telemetry.py:87-95`); confidence rows carry neither
(`lib/telemetry.py:116-122`).

## 6. Retrieval Mechanics

There is no search. `gather_model` reads the whole model and passes
`max_chars=max_tokens * 4`, 16,000 characters under the default preset
(`lib/hook_session_start.py:61-69`). Over the cap, `read_model` splits on
`\n## `, keeps the header, and walks backward from the newest entry, keeping
each that fits and stopping at the first that does not (`lib/model.py:71-85`).

Two consequences follow from that loop. The curator writes its consolidated
`## Stable facts` section first, directly after the header
(`agents/model-curator.md:41-57`). Once later entries fill the budget, the
consolidated facts are the first thing elided. And one entry larger than the
budget stops the walk, so everything older is dropped with it. The elision
marker tells the model to run `/presence-doctor` to compress
(`lib/model.py:85`); compression is `/presence-curate`, and `lib/doctor.py`
contains no curate or compress path.

The agent can re-read the model mid-session through the skill's snippet
(`skills/project-model/SKILL.md:14-20`). The MCP server returns the model of
the repository at the server's working directory, as its documentation
states (`lib/mcp_server.py:88-92`, `docs/mcp.md:145-150`).

## 7. Write Mechanics

The agent decides when to write, and the only filter is the skill's four
conditions plus redaction. Redaction runs on every model write, at `standard`
by default and `aggressive` under `zerotrust` and `enterprise-strict`, with
optional PII and PCI profiles (`lib/model.py:97-104`, `lib/redact.py:1-12`).
Nothing deduplicates, merges or checks a new note against an older one.

A write is synchronous and costs a file append, with no model call. It is not
visible to the current session's injected context. The next SessionStart
injects it, and the skill's read snippet or the MCP resource shows it at once.
No background pass rewrites the store. Curation rewrites it whole when a person
runs the command, with whatever model the session uses.

Per turn, the SessionStart block is bounded by `max_tokens` (4,000 to 8,000
tokens by preset) and sits at the session's start. The per-prompt event digest
is capped at 20 lines (`lib/events.py:132-155`) and arrives with each prompt.

## 8. Agent Integration

The agent's memory surface is prose and Bash. The project-model skill gives it
read and append snippets that import `lib/model.py` directly. The curator uses
`lib/cli.py model show` and `model replace`, which any session can run, since
neither checks who calls it (`lib/cli.py:100-115`). The outcome-check skill
tells the agent to read the claims log filtered to its repo id and mark
reverted shas from `outcomes.jsonl` (`skills/outcome-check/SKILL.md:20-31`).

Injection is automatic at SessionStart and on each prompt. The context is
wrapped in named XML-style tags that `docs/architecture.md` calls part of the
public contract. Another tool reads the same state through the MCP resources
or, with `PRESENCE_HOST=agents_md`, through a section of `AGENTS.md`, which
`zerotrust` refuses to write into the repository
(`lib/adapters/agents_md.py:113-122`).

## 9. Reliability, Safety, and Trust

**The evidence gate stops at the memory.** The tree snapshot uses a throwaway
`GIT_INDEX_FILE` and `GIT_OBJECT_DIRECTORY`, so the repository gains no objects
and no content is stored (`lib/worktree.py:70-96`). Completion claims are judged
against it. A model note saying "test command: `make test-auth`" is written
without any of that and injected into every later session.

**The outcome log forgets its findings.** A revert is reported in the first
session after it and in no other. `outcomes.jsonl` has no writer outside
`tests/` and `tests/fixtures/make_state_fixture.py`. So the outcome-check
skill's `REVERTED` mark cannot appear, and the README's "your last 3 changes
here were reverted within 24h" is a once-only line. The `gh_pr_check` flag, on in
`team-oss` and `enterprise-strict`, has no reader in `lib/` or `ext/src`
either, so no PR close is detected.

**The audit chain does not cover memory.** `audit.append` writes a SHA-256
chained line with a sidecar head that detects tail truncation
(`lib/audit.py:89-127`). Its producers are an integrity failure
(`lib/hook_session_start.py:226-233`), a preset switch (`lib/presets.py:104-109`),
a sealed snapshot's export or restore (`lib/snapshot.py:208-213`, `:282`,
`:488`) and a
rotation (`lib/audit.py:228`). The preset-switch record assigns the new name
before reading `previous`, so `previous` always equals the new preset
(`lib/presets.py:101`, `:107`). `zerotrust.json` and `enterprise-strict.json` set
`model.audit_log` and `telemetry.audit_log` to true (`presets/zerotrust.json:8`,
`:13`), and no code reads them. `tests/test_readme_presets.py:40` and `:51`
assert the README table says "audit" exactly where the flags are set.

**Fail-closed integrity covers the plugin, not the notes.** Under a preset with
`integrity.fail_closed`, a changed, missing or extra plugin file, or a broken
audit chain, makes every hook inert for the session
(`lib/hook_session_start.py:181-267`, `:283-288`). The state directory is
re-tightened to `0700`/`0600` first (`lib/hook_session_start.py:277`). The
manifest covers files under the plugin root (`lib/integrity.py:21-26`), not
`model.md`, and a plain model is editable by any process running as the user.

**Prompt-injected notes.** A note is whatever the agent appends. Text the agent
read in the repository can reach the model and then every later session, past
everything but secret redaction. Under `zerotrust`, the settings-immutability
unlock gates `settings.json` and preset writes only (`lib/unlock.py:1-12`).

**Marks.** None is awarded.

- `audit_log` is withheld: the chain is append-only and real, but no model or
  telemetry mutation is one of its events, and the flags that name it are
  unread.
- `scope_enforced` is withheld: the model and events are separated by
  directory, a physical partition. The one shared file with a scope key,
  `claims.jsonl`, is filtered on `repo` in the revert scan
  (`lib/telemetry.py:186`). It holds a record of commits that happened, which
  cannot turn out false, so it fails the mechanism test.
- `trust_state` is withheld: `confidence.jsonl` carries
  `verified: true|false|null`, but it is a verdict on a turn's completion
  claim, and no model entry has a status.
- `human_review` is withheld: curation is started by a person's slash command
  and run by a subagent with no pending state. `model replace` and the append
  are open to any session.
- `negative_eval` is withheld: `test_model_redaction.py` asserts a secret never
  reaches the file or `read_model` (`tests/test_model_redaction.py:39-43`,
  `:95-98`). That is a write-time redaction decision, not retrieval excluding a
  stored record, and the assertion at `:95-98` would pass on an empty read.

## 10. Tests, Evals, and Benchmarks

The suite is large and aimed at the gate, the hooks, encryption and redaction.
For the memory: `tests/test_model.py` checks appending, accumulation, elision
under a cap and Unicode; `test_model_encryption.py` checks per-entry envelopes,
refusal without a key and mixed files; `test_model_redaction.py` checks five
secret shapes, the levels and profiles. `test_mcp_server.py` covers the
resources' shape. The elision test asserts the length and that `"elided"` or
the header appears (`tests/test_model.py:20-25`). It does not assert which
entries survive.

Nothing tests curation: there is no fixture of a model before and after the
curator, and no check that a consolidated section survives elision. Nothing
tests a revert surfacing in a second session. `bench/` measures hook latency
with a seeded 10 KB model (`bench/session_start_populated.py`), not memory
quality. There is no paper; `docs/architecture.md` cites four 2026 arXiv papers
as related work on checking claims against evidence.

Tests I would want first: a model with a consolidated section and 16,000
characters of later entries, asserting what the session receives; a second
SessionStart after a revert; and a write from one repository's session read
from another repository's working directory.

## 11. For Your Own Build

### Steal

- Bind evidence to a git tree, not a timestamp. Snapshot the working copy into
  a throwaway index and object directory, store only the tree id, and compare
  ids at the moment a claim is judged.
- Redact at the one write path where the model chooses the text, and test each
  secret shape against the file and the read, not only the function.
- Encrypt per entry and refuse the write when encryption is required and
  unavailable, rather than falling back to plain text.

### Avoid

- A consolidation pass that drops "superseded" entries without keeping what it
  dropped or why. The next reader cannot tell a pruned fact from one never
  written.
- A newest-first truncation over a file whose consolidated summary sits at the
  top. Order the elision by what the summary is for, or pin it.
- Preset flags whose only consumer is a test that keeps the README in step with
  them. A table can then promise an audit log the code never writes.

### Fit

Use presence for what it checks: whether an agent ran the tests on the code it
is calling done. That gate is careful and offline. The memory beside it suits a
single developer who reads `model.md` now and then and runs the curator by
hand. Someone who needs to know where a remembered fact came from, or to undo a
curation, should keep these notes in the repository under git instead.

## 12. Open Questions

- How large do real models grow before curation, and does the consolidated
  section survive elision in practice? Running the system would show it.
- Is `record_outcome` meant to be called from the revert scan, and was the
  `gh` PR check implemented in an earlier version and removed? The changelog
  and issue history would say.
- Does any user run `/presence-curate` routinely, given that SessionStart only
  hints?

## Appendix: File Index

- **Storage and schema:** `lib/_common.py` (`repo_id`, `project_dir`,
  `events_dir`, `telemetry_dir`, `atomic_write`, `append_jsonl`),
  `presets/*.json`, `presets/_schema.json`.
- **Model write and read:** `lib/model.py`, `lib/cli.py` (`run_model`),
  `lib/redact.py`, `skills/project-model/SKILL.md`.
- **Curation:** `agents/model-curator.md`, `commands/presence-curate.md`.
- **Context assembly:** `lib/hook_session_start.py`,
  `lib/hook_user_prompt_submit.py`, `lib/events.py`.
- **Telemetry and gate:** `lib/telemetry.py`, `lib/hook_post_tool_bash.py`,
  `lib/hook_stop.py`, `lib/hook_pre_tool_bash.py`, `lib/worktree.py`,
  `skills/outcome-check/SKILL.md`.
- **Audit and integrity:** `lib/audit.py`, `lib/integrity.py`,
  `lib/presets.py`, `lib/unlock.py`, `lib/snapshot.py`.
- **Projections:** `lib/mcp_server.py`, `lib/adapters/agents_md.py`.
- **Tests:** `tests/test_model.py`, `tests/test_model_encryption.py`,
  `tests/test_model_redaction.py`, `tests/test_readme_presets.py`,
  `tests/test_mcp_server.py`, `tests/test_agents_md_zerotrust.py`.

### Recorded searches

Run from the tree root of the clone at the pinned revision. Each pattern was
first run against a term it ought to match.

- `git grep -n -I -E "record_outcome|outcomes_path|outcomes.jsonl"` — `lib/telemetry.py:26-27`, `:107-108`, `lib/doctor.py:18`, `:285` (a file size), `skills/outcome-check/SKILL.md`, `docs/architecture.md:28`, and tests and fixtures; no call to `record_outcome` in `lib/` or `ext/`.
- `git grep -n -I 'audit_log' -- lib ext hooks commands install.sh` — no match. Control: `git grep -c -I 'audit_log' -- presets` matches three files.
- `git grep -n -I "gh_pr_check"` — docs, presets, `tests/contract_snapshot.json` and `tests/test_readme_presets.py`; no reader in `lib/` or `ext/src`. Control: `git grep -n -I -E '"gh"' -- lib` matches `lib/ci_evidence.py:49`.
- `git grep -n -I -E "audit_append|audit\.append|from audit import" -- lib hooks commands skills agents install.sh` — `lib/hook_session_start.py`, `lib/presets.py`, `lib/snapshot.py`, `lib/doctor.py`, `lib/integrity.py`; plus `append(` inside `lib/audit.py:228`. None in `lib/model.py` or `lib/telemetry.py`.
- `git grep -n -I -i -E "curate|compress" -- lib/doctor.py commands/presence-doctor.md` — no match. Control: `git grep -c -I -i -E "curate|compress" -- commands/presence-curate.md` returns 3.
- `git grep -n -I "append_observation"` — `lib/model.py:107`, a docstring in `lib/snapshot.py`, `skills/project-model/SKILL.md:36-37`, and tests and fixtures; the skill's snippet is the only product writer.
- `git grep -n -I -E "is_unlocked|require_unlock|from unlock import" -- lib` — `lib/doctor.py`, `lib/presets.py` and `lib/unlock.py`; `lib/model.py` does not consult it.

## History

**2026-12-10** — [`219ca6c24f648a23a7c0bc778a12e16b6ae82e8a`](https://github.com/sara-star-quant/presence/commit/219ca6c24f648a23a7c0bc778a12e16b6ae82e8a) — first report, at the commit adding the v0.17.0 state fixture, one after the v0.17.0 release, dated 6 December 2026. No mark; the near-misses are in [section 9](#9-reliability-safety-and-trust). Screened before reading: three auto-run surfaces, a Claude Code plugin manifest and `hooks/hooks.json`, read as data and never installed. Read with `git grep` and `sed`; nothing installed, built or run.
