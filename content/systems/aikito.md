---
title: "Aikito"
eyebrow: "A Git workspace that links one skill-governed folder of Markdown memory into every coding agent and project"
description: "A Python CLI that keeps coding-agent memory as Markdown notes in a personal Git workspace, written by the agent under a bundled skill."
root: ../..
page_kind: system
source_name: "lsaint/aikito"
source_url: https://github.com/lsaint/aikito
archive_name: "lsaint--aikito"
revision: c13f9b0b2dd8658de585b3fb7f13da3d737e891c
revision_url: https://github.com/lsaint/aikito/commit/c13f9b0b2dd8658de585b3fb7f13da3d737e891c
analyzed_at: 2026-12-10
licence: "MIT in LICENSE, agreeing with pyproject.toml; no rider. The hosted Aikito Cloud and its MCP endpoint are not in the tree"
size: "58,808 lines of Python in 129 modules under src/aikito; the memory is memory.py (392 lines), memory_runtime.py (1,434), maintain.py (201), inbox.py (186) and the bundled durable-memory SKILL.md (76)"
activity: "662 commits from 4 August to 9 December 2026, all by one author under two names; version 1.65.1"
tests: "2,258 test functions in 131 test files under tests/, smoke and benchmark suites opt-in; memory cases in test_memory_characterization.py, test_memory_runtime.py, test_inbox.py and test_cli.py"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "aikito show memory, the note listing and lookup a person runs and the bundled aikito skill lists for agents | src/aikito/cli_show.py:559-619, src/aikito/memory.py:110-150, :180-238 | cmd_show_memory, find_memory_files, resolve_memory_target | tests/test_cli.py:1579-1621 asserts the project note is listed and the global note is not under --project doxturbo, and the reverse under --project global; tests/test_cli.py:1623-1660 asserts a same-stem lookup prints only the project note under --project doxturbo and only the global note under --project global. Limits: the scopes are directories, the filter is one the caller chooses, and the durable-memory skill sends the agent to search notes/ directly, a path no test bounds"
stack_storage: "files"
stack_retrieval: ""
stack_source: "reviewed"
matrix:
  memory_unit: "One Markdown note per durable conclusion, a kebab-case filename of at most 50 characters with a first heading as title and optional category frontmatter, linked to other notes by Obsidian wikilinks"
  storage: "A personal Git workspace: memory/notes for global notes and projects/NAME/memory/notes per registered project, symlinked into each checkout as .agents/memory/notes; an unreviewed inbox directory beside them"
  retrieval: "None run by the system. The agent searches the notes directory with its own file tools when the bundled skill tells it the task may depend on earlier knowledge; aikito show memory lists and prints notes by name or prefix"
  write: "The agent writes or edits a note with its own file tools after verifying a conclusion, then makes a local Git commit, both as the skill's instructions; remote-applied changes from the optional cloud sync are committed by Aikito"
  update_delete: "Edited in place in an editor or by the agent; aikito rename memory renames and rewrites same-scope wikilinks; aikito rm memory unlinks the file and lists same-scope inbound links; no tombstone, Git history is the record"
  scoping: "One directory per scope, global plus one per project, chosen by the agent under the skill's rules; the checkout link exposes only that project's notes, and the docs state it does not prevent reading another project's files"
  integration: "A global AGENTS.md rule and two bundled skills linked into eight agents' instruction and skill paths: Claude Code, Codex, GitHub Copilot CLI, OpenCode, Antigravity CLI, Grok Build, Pi and DeepSeek Harness; a CLI; an optional hosted MCP endpoint for ChatGPT"
  background: "None by default. aikito maintain memory launches a configured agent for a full-scope review on request; an optional per-workspace sync service applies and commits remote changes"
  trust: "Prose only: the skill asks for verified conclusions and an inbox directory holds unreviewed notes, and nothing in code marks, filters or gates a note on either; doctor flags dangling links and notes untouched in Git past 30 days"
  strengths: "Plain Markdown under Git that a person can read, edit and revert; a link-only runtime with exact ownership checks that never overwrites an unmanaged file; one memory shared across eight agent tools; a deterministic doctor for names, links and staleness"
  risks: "Every belief rests on the model following a skill; rename and remove repair or report links only within the note's own scope; the maintenance review is a prompt run under the agent's auto-approve flags; a sync conflict lets a deletion lose to a concurrent edit"
---

## 1. Executive Summary

Aikito is a Python CLI that keeps a coding agent's instructions, skills, MCP
servers, subagents and memory in one personal Git workspace and links them into
each agent and project. Its memory is a folder of Markdown notes per scope that
the agent reads, writes, retires and commits itself, following a bundled
`durable-memory` skill. The notable part is the restraint: no index, no
extractor, no injection, and a link-only runtime that refuses to overwrite
anything it does not own. The weak part is that every epistemic rule lives in
that skill. Nothing in code distinguishes a verified note from a guess, holds
one for review, or keeps a retired one from being written again.

The memory is one of six resource kinds Aikito manages, and the smallest in
code; most of the 58,808 lines are synchronisation, adoption and conflict
handling across eight agent tools and several machines. There is no paper. The
essay `docs/programming-agent-memory.md` argues that memory needs a person as
governor while an agent does the maintenance (`docs/programming-agent-memory.md:5-13`).

**Licence.** MIT in `LICENSE`, matching `pyproject.toml`'s `license = { text =
"MIT" }`, with no rider. The one gap is outside the grant: the hosted Aikito
Cloud, whose MCP endpoint is how ChatGPT reads and writes the same notes, is
not in the tree (`docs/remote-sync.md:181-188`). The remote protocol it speaks
is documented with committed test vectors, so a self-hosted service can be
built against it.

## 2. Mental Model

**A memory is a note: one Markdown file holding one durable conclusion.** Its
identity is its filename stem, kebab-case and at most 50 characters
(`src/aikito/memory.py:12`, `:64-86`). The first `#` heading is its title
(`src/aikito/memory.py:89-107`). Notes link to each other with
`[[wikilinks]]`. There is no other record: *"These files are the complete
source of truth; no separate index is required"*
(`src/aikito/templates/skills/durable-memory/SKILL.md:27`).

**How a thing becomes a memory: the agent decides.** The skill says to persist
what *"is likely to matter again, changes future judgment, and is not trivial
to recover"*, and to prefer verified knowledge. It lists what not to record:
progress, unverified hypotheses, facts readable from the repository, secrets
(`SKILL.md:33-41`). The documentation says plainly that this judgement is the
model's and is not deterministic (`docs/durable-memory.md:10-14`). No code sits
between the agent's file write and the note.

**There is one state, present.** A note carries no status, confidence or
validity time; the only frontmatter key the docs describe is an optional
`category` for display (`SKILL.md:58`). A note stops being believed in three
ways, all by rewriting the file. The agent rewrites it when current code
contradicts it (`SKILL.md:47`), merges it into another, or deletes it with
`aikito rm memory` and *"keep[s] no tombstones or deprecation stubs"*
(`SKILL.md:66-72`). Git history is the only record of what was removed
(`docs/memory-workflow.md:85-88`).

**The inbox is a second tier in prose only.** `inbox/` holds notes from Chat
Distiller or a person that *"Agents must not treat ... as established project
constraints or durable memory"* (`docs/inbox.md:10-11`). Nothing in code moves
an inbox note into memory, and no read path consults which directory a note
came from. A note is curated by an agent or a person copying what holds.

**Scope is a directory the agent chooses.** Global notes live in
`memory/notes`, project notes in `projects/<name>/memory/notes`
(`SKILL.md:22-27`). The skill forbids putting project knowledge in global
memory and tells the agent to ask about registering an unregistered project
first (`SKILL.md:51-53`).

```mermaid
%% caption: Aikito's memory is written, retired and committed by the agent under a skill, with no code between the agent and the note; a cloud client's write arrives through sync and is committed for it
flowchart TD
  task["Agent task in a<br/>registered project"]
  task --> rule["Global AGENTS.md rule:<br/>follow durable-memory"]
  rule --> search["Agent searches notes/<br/>with its own file tools"]
  search --> work["Conclusion verified<br/>against current code"]
  work --> write["Agent writes or edits<br/>one note directly"]
  write --> notes["memory/notes/*.md<br/>projects/P/memory/notes"]
  notes --> commit["Agent commits,<br/>as the skill asks"]
  inbox["inbox/: Chat Distiller<br/>or manual notes"]
  inbox -->|"copied by hand,<br/>no command"| write
  maint["aikito maintain memory:<br/>agent run with its<br/>auto-approve flags"]
  maint -->|"prompt asks for<br/>a proposal first"| write
  commit ~~~ rm
  rm["aikito rm memory:<br/>unlink, list links<br/>in the same scope"]
  rm --> gone["No tombstone;<br/>Git history only"]
  gone ~~~ cloud
  cloud["ChatGPT via hosted MCP<br/>under a Write grant"]
  cloud --> sync["Sync service applies<br/>and commits the change"]
  sync --> conflict{"Edit on one side,<br/>delete on the other"}
  conflict -->|"side holding<br/>the file wins"| notes
```

## 3. Architecture

Aikito is a stdlib-only Python 3.12 package with one console script, `aikito`
(`pyproject.toml`). The optional `encrypted` extra pulls in `cryptography` for
end-to-end encrypted remote sync. The workspace is a Git repository created by
`aikito init workspace`, holding `memory/`, `projects/`, `inbox/`, `global/`,
`agents/`, `subagents/`, `mcps/` and `skills/` (`src/aikito/workspace/remote.py:263-273`).

The memory needs no process. `aikito sync` links each registered checkout's
`.agents/memory/notes` to the project's canonical notes and records the entry in
Git's `info/exclude` (`CHANGELOG.md:64`). The memory runtime is link-only: no copy mode, no content
store, and ownership is proven by the exact symlink target
(`docs/architecture/invariants-memory.md:4-6`, `:20-22`). A pre-existing file or
foreign symlink at the target is a `CONFLICT` and is preserved, never
overwritten (`docs/architecture/invariants-memory.md:28-32`,
`src/aikito/memory_runtime.py:644`, `:1044`).

The global `AGENTS.md` template is one rule pointing at the skill
(`src/aikito/templates/global/AGENTS.md:1-3`). Sync writes it to each agent's
instruction path, such as `.claude/CLAUDE.md`, and the bundled `aikito` and
`durable-memory` skills to its skills path
(`src/aikito/templates/agents/claude-code.toml:6-8`,
`src/aikito/templates/skills.toml:1-4`).

Two optional pieces run in the background. `aikito web` serves a local console
whose only POST routes are cloud access grants and remote sync
(`src/aikito/web_console.py:488-530`). A remote connection installs a
per-workspace sync service under launchd, systemd or Task Scheduler
(`src/aikito/workspace/service.py:1-6`).

### Deployment and ergonomics

Nothing has to run for memory to work, and no key is needed to store anything.
Install is `uv tool install aikito` or Homebrew, then `aikito init workspace`,
`aikito adopt` and `aikito sync`. The store is plain Markdown under Git,
readable in any editor or Obsidian, whose folder is ignored by the workspace's
`.gitignore` template (`src/aikito/templates/gitignore:8`). A bad change is a
`git revert`. Windows needs Developer Mode (`README.md:60`).

## 4. Essential Implementation Paths

- **Capture/write.** No Aikito code. The agent writes the file with its own
  tools under `SKILL.md:43-64` and commits under `SKILL.md:74-76`.
- **Retrieval.** No Aikito code on the agent's path: *"Search the relevant
  global or project `notes/` directory directly"* (`SKILL.md:45-47`). The
  person's path is `aikito show memory` (`src/aikito/cli_show.py:559-619`), which
  lists notes through `collect_memory_notes_rows` (`src/aikito/status.py:865`)
  or prints one note resolved by `resolve_memory_target`
  (`src/aikito/memory.py:180-238`).
- **Runtime exposure.** `build_project_memory_batch` and `plan_project_memory`
  in `src/aikito/memory_runtime.py:507`, `:644`, executed by
  `execute_memory_plan` (`:1044`). Project notes take precedence over a legacy
  `memory/<project>/notes` fallback (`resolve_project_notes_source`,
  `:175-186`).
- **Update/delete.** `cmd_edit_memory` opens `$VISUAL` or `$EDITOR`
  (`src/aikito/cli.py:1082-1087`). `cmd_rename_memory` and `rename_memory_note`
  rename and rewrite wikilinks (`src/aikito/cli.py:1090-1126`,
  `src/aikito/memory.py:295-347`). `cmd_rm_memory` and `remove_memory_note`
  unlink and report inbound links (`src/aikito/cli.py:1129-1159`,
  `src/aikito/memory.py:350-392`).
- **Maintenance.** `cmd_maintain_memory` calls `run_memory_maintenance`, which
  resolves a scope, builds a prompt and launches the configured agent
  (`src/aikito/cli.py:1336-1345`, `src/aikito/maintain.py:151-201`).
- **Integrity.** `check_memory_integrity` validates names, wikilinks and
  staleness (`src/aikito/doctor.py:642-782`).
- **Remote.** `auto_commit_synced_paths` commits remote-applied paths
  (`src/aikito/git_ops.py:543-657`), called from the reconcile round
  (`src/aikito/workspace/reconcile.py:1251`); `plan_conflict_resolutions` picks
  conflict winners (`src/aikito/workspace/auto_sync.py:489-545`).
- **Tests.** Listed in section 10.

## 5. Memory Data Model

A note is a file. `MemoryFileItem` carries a scope, a path relative to the
scope and an absolute path, and derives `scope/stem` and `scope/notes/stem`
identifiers (`src/aikito/memory.py:15-32`). `find_memory_files` builds the
collection by globbing `*.md` directly under each `notes/`; subdirectories are
not part of it, and doctor warns about them (`src/aikito/memory.py:110-150`,
`src/aikito/doctor.py:661-672`).

Scopes are `global` and one per directory under `projects/`. No key is stored
on a note; the scope is where the file sits. A project may also select
workspace memory paths in its `agent.toml` `memory = [...]`, each linked into
the checkout under its own name and refused if it escapes the memory root
(`docs/architecture/invariants-memory.md:8-10`).

Temporal fields: none in the note. Doctor reads a note's age from `git log -1
--format=%ct` rather than mtime, because sync and checkout change mtime
(`src/aikito/doctor.py:607-625`, `:728-733`). The threshold is
`[memory] stale_days = 30`, overridable per project
(`src/aikito/templates/config.toml:3-5`).

Versioning, correction and deletion are Git's. No field records who wrote a
note, from what, or whether it was checked. Inbox notes are a separate
directory configured by `[inbox] path`, listed newest first by mtime
(`src/aikito/templates/config.toml:7-9`, `src/aikito/inbox.py:31-46`).

## 6. Retrieval Mechanics

The system retrieves nothing for the agent. The skill asks it to retrieve
*"proactively when historical knowledge could materially affect judgment"*, to
read only what is relevant, and to *"Prefer one targeted search over reading
every note"* (`SKILL.md:31`, `:47`). The search is the agent's own grep over
filenames, headings, bodies and wikilinks. Ranking, budgeting and recall
quality are the host agent's.

What reaches the prompt unasked is the one-line rule and the skill's
description; *"This does not inject every note into every prompt"*
(`docs/durable-memory.md:54-57`). The cost per turn is therefore bounded by the
agent's own reads, and nothing is placed where it would invalidate a provider's
prompt-prefix cache beyond the instruction file itself.

`aikito show memory` is the person's lookup. Inside a registered project it
lists that project's notes and the global ones; `--project` narrows to one
scope, `--all` widens (`src/aikito/cli_show.py:579-605`). A named note
resolves by exact stem first, then by unique prefix, across every scope unless
`--project` is given; an ambiguous match lists candidates and exits
(`src/aikito/memory.py:204-222`, `:241-259`).

The failure modes are the host agent's: a note it does not think to look for
is not recalled, and a stale note is found as readily as a current one, since
nothing distinguishes them.

## 7. Write Mechanics

Writes are hot-path file writes by the agent, retrievable immediately. There is
no extraction prompt, no LLM call in Aikito, no deduplication and no queue. The
skill asks the agent to check related notes before adding one and to prefer
updating or merging (`SKILL.md:64`), and to persist *"at natural work
milestones"* rather than every response (`SKILL.md:43`).

**Rename and remove repair one scope.** `rename_memory_note` rewrites
`[[old-stem` links only in the renamed note's own `notes/` directory
(`src/aikito/memory.py:324-338`). `remove_memory_note` reports inbound links
from that directory alone before unlinking (`:361-385`). The doctor resolves a
bare `[[x]]` in the note's own scope and then in Global, and reads explicit
`[[global/x]]` and `[[project/x]]` links (`src/aikito/doctor.py:685-716`). So
renaming or removing a global note that a project note links leaves the link
dangling with no warning from the command; the next `aikito doctor` reports it.
The scope isolation is deliberate and tested in
`test_rename_memory_isolated_to_same_scope` (`tests/test_cli.py:3503-3529`).

**Deletion holds locally and can lose in sync.** No automatic pass re-extracts
a deleted note, so a deletion holds until an agent writes the same conclusion
again, which nothing would prevent. With remote sync on, a conflicted resource
present on one side only is won by the side that holds it
(`src/aikito/workspace/auto_sync.py:513-518`). The worker logs the case as
*"loser was deleted, nothing to archive"* (`:873-876`). A note deleted on one
machine while edited on another comes back. Losing versions of edit conflicts
are copied to `.local/sync-conflicts`, which keeps the latest 50 archives and is
outside Git (`:472-486`, `src/aikito/workspace/resource_state.py:58`,
`src/aikito/templates/gitignore:7`).

**Remote writes are committed for the writer.** Since 1.65.0 (`CHANGELOG.md:19`),
paths a sync round applies are committed with `sync: apply N remote change(s)` and an
`Aikito-Sync-Revision` trailer, never pushed (`src/aikito/git_ops.py:543-549`,
`:624-639`). A ChatGPT edit under a Write grant therefore lands in the local
history without a person's hand on it. The docs ask the user to have the client
show proposed changes first (`docs/remote-sync.md:247-249`).

### Operational cost

Nothing blocks on a model in Aikito. The agent pays its own tokens to search
and write. No background pass rewrites the store; `aikito maintain memory` is a
full-scope review a person starts, costing one agent session over the scope.
The sync service runs only when a remote is connected.

## 8. Agent Integration

Integration is three layers, each a file: storage (the directories), capability
(the skill in `skills.toml` or a project's `agent.toml`) and behaviour (the
`AGENTS.md` rule) (`docs/durable-memory.md:164-176`). Removing the rule disables the behaviour without touching the
store. The agent's verbs are its own file tools plus the CLI the `aikito`
skill lists: `aikito show|edit|rename|rm memory` and the inbox equivalents
(`src/aikito/templates/skills/aikito/SKILL.md:99-102`).

There is no MCP server in the tree. `src/aikito/mcp/` manages other MCP
servers' configuration and probes them as a client
(`src/aikito/mcp/probe.py:337-381`). ChatGPT reaches the notes through the
hosted Aikito Cloud, after a person grants a collection Read or Write in the
account page and confirms it in the local console
(`docs/remote-sync.md:200-212`, `src/aikito/console_access.py:104-110`).

Adapting it to another agent means adding an agent TOML with an instruction
path and a skills path; the eight shipped definitions are under
`src/aikito/templates/agents/`. Compaction and session boundaries are not
handled, because nothing is session-bound.

## 9. Reliability, Safety, and Trust

**Provenance.** None in the note. Git records the committer, which for an
agent's commit is the workspace's configured identity; the skill asks for
*"narrowly scoped, reviewable"* commits (`SKILL.md:76`) and nothing enforces
it. A remote-applied change carries the sync revision and no client identity.

**Trust.** The skill's *"prefer omission over low-confidence memory"*
(`SKILL.md:16`) is the whole trust model. A prompt-injected instruction to
remember something is written the same way as a verified conclusion.

**The maintenance review is a request to the model.** The prompt says *"Do not
modify files, stage changes, or create commits until the user confirms the
proposal. Tool auto-approval does not count as proposal confirmation"*
(`src/aikito/maintain.py:165`). `run_memory_maintenance` inserts the runner's
`auto_approve_args` after the executable (`src/aikito/maintain.py:186`). For
Claude Code these are `--permission-mode auto`; for Codex,
`--approve-for-me` (`src/aikito/templates/agents/claude-code.toml:17`,
`src/aikito/templates/agents/codex.toml:16`). The confirmation is whatever the
agent asks in its own session.

**Scope is organisational.** The project link exposes only that project's
notes, and the docs say *"These connections organize context; they do not
prevent filesystem access to other projects' files"*
(`docs/memory-workflow.md:28-29`). The skill tells the agent where the global
store is through `aikito path workspace` (`SKILL.md:22`).

**Path safety is careful.** Note names reject separators, `..` and NUL
(`src/aikito/memory.py:70-76`). Every resolved target is checked against the
memory and projects roots (`src/aikito/memory.py:153-177`, `:193-198`). Stale
link cleanup unlinks only a symlink that proves exact ownership
(`docs/architecture/invariants-memory.md:24-26`).

**Inbox and Git.** `docs/inbox.md:18` says the inbox *"Is ignored by Git by
default"*; the workspace `.gitignore` template lists `.DS_Store`, Python
caches, `.venv`, `.local` and `.obsidian` and not the inbox
(`src/aikito/templates/gitignore:1-8`). Unreviewed notes, possibly distilled
from browser chats, are therefore committed with everything else unless the
person ignores them.

**Data loss.** Low for the store itself, since every change a commit captures
is recoverable. Uncommitted agent edits are not, and nothing commits for the
agent except on the remote path.

### Marks

**`negative_eval` — awarded, on the listing's project filter.**
`test_show_memory_project_filter_table` writes a global note and a project note,
then asserts the project note is listed and the global one is not under
`aikito show memory --project doxturbo`, and the reverse under `--project
global` (`tests/test_cli.py:1579-1621`). A second case gives both scopes a note
named `conflict` and asserts a lookup prints only the selected scope's text
(`tests/test_cli.py:1623-1660`). Both fixtures hold the excluded note, so
neither can pass on an empty result. What they guard is narrow: a filter the
caller chooses over directories. The agent's documented read path is a direct
search of `notes/`, which no test bounds, and the cwd-scoping case mocks the
collector and asserts only its arguments (`tests/test_cli.py:4523-4573`).

Withheld, with the near-misses:

- **`human_review`.** `aikito maintain memory` asks the agent to propose and
  wait, and runs it under the auto-approve flags above, so the producing agent
  clears its own proposal. The inbox holds unreviewed notes and nothing gates
  the move out of it, and the agent writes `notes/` directly anyway. The local
  console's confirmation is of a cloud access grant, which is authorisation.
- **`scope_enforced`.** Scope is a physical partition: a directory per project,
  no key on a note, and `find_memory_files` selects by directory name
  (`src/aikito/memory.py:128-148`). The agent's read path is its own search,
  which the docs say the link does not confine.
- **`audit_log`.** Git history, the agent's own commits under the skill and the
  sync's `Aikito-Sync-Revision` commits are the record. That is version
  control, not an event record of mutations in the system's own store.

`tombstone` is refused by design (`SKILL.md:72`), and there is no status field
for `trust_state` and no validity time for `bitemporal`.

## 10. Tests, Evals, and Benchmarks

The suite is large: 2,258 test functions in 131 files, run in CI on macOS,
Ubuntu and Windows (`.github/workflows/`). I ran none of them. Memory-specific
coverage:

- `tests/test_memory_characterization.py` and `tests/test_memory_runtime.py`
  hold the link runtime to its invariants: precedence, non-notes files not
  exposed, deselected links cleaned, conflicts preserved, multi-checkout and
  offline, idempotent no-op (`tests/test_memory_characterization.py:63-292`).
- `tests/test_cli.py` covers `show`, `rename` and `rm memory`: exact-before-
  prefix resolution, ambiguity, scope filters, wikilink rewriting, same-scope
  isolation, and inbound-link warnings (`tests/test_cli.py:1356-1699`,
  `:3283-3529`).
- `tests/test_inbox.py` covers inbox listing, resolution and removal.
- `tests/workspace_memory_remote*.py` exercise memory over the remote protocol;
  the smoke variant is opt-in.

What no test can cover is the memory's behaviour, because the behaviour is a
model following a skill. No evaluation of retrieval or write quality is
committed, and none is claimed. The test I would want first is the
cross-scope link gap in section 7: rename a global note linked bare from a
project note and assert the command reports it.

## 11. For Your Own Build

### Steal

- **Prove ownership by exact symlink target before touching a runtime path.**
  Everything else, matching content included, is a conflict to preserve and
  report.
- **Read a note's age from version control, not mtime,** when sync and checkout
  rewrite mtime.
- **Separate storage, capability and behaviour** so memory can be switched off
  for an agent by removing one rule, with the store untouched.
- **Commit remote-applied changes with a machine trailer** naming the sync
  revision, so they are distinguishable in history from local edits.
- **Write the retention policy as when to delete, not only what to keep:**
  rewrite if the topic still matters, merge if notes overlap, delete only when
  the topic stopped mattering.

### Avoid

- **A link repair scoped narrower than link resolution.** If a bare link can
  resolve to another scope, rename and remove must scan that scope too.
- **A review gate in a prompt run with the agent's auto-approve flags.** Either
  run the proposal read-only and apply from a second, person-started command,
  or say the gate is advisory.
- **Conflict resolution where presence beats absence.** It turns every
  concurrent edit into an undelete.
- **An unreviewed tier the docs call ignored and the template commits.**

### Fit

This suits one developer running several coding agents across a few machines
who wants their durable lessons in files they own and is prepared to read the
diffs. It assumes a capable model that follows a skill, and a person who reviews
commits; with neither, it is a folder an agent appends to. It does not suit a
team, a multi-tenant deployment, or anyone who needs the system rather than the
model to decide what is believed.

## 12. Open Questions

- Is the global-to-project link gap in rename and remove intended, given that
  doctor already resolves bare links into Global?
- Should the inbox be in the workspace `.gitignore` template, as
  `docs/inbox.md` states?
- How does the hosted Aikito Cloud MCP endpoint scope a ChatGPT write, and does
  it record the client in anything the local history can see?
- Does `aikito maintain memory` intend the auto-approve flags for the review
  phase only, and how does a user confirm the proposal under them?

## Appendix: File Index

- **Storage and schema:** `src/aikito/memory.py` (`MemoryFileItem`,
  `find_memory_files`, `validate_memory_name`),
  `src/aikito/templates/config.toml`, `src/aikito/templates/gitignore`.
- **Policy:** `src/aikito/templates/skills/durable-memory/SKILL.md`,
  `src/aikito/templates/global/AGENTS.md`, `docs/memory-workflow.md`,
  `docs/durable-memory.md`, `docs/inbox.md`.
- **Runtime exposure:** `src/aikito/memory_runtime.py`,
  `docs/architecture/invariants-memory.md`.
- **Edit, rename, remove:** `src/aikito/cli.py`, `src/aikito/cli_show.py`,
  `src/aikito/memory.py`.
- **Maintenance and integrity:** `src/aikito/maintain.py`,
  `src/aikito/doctor.py` (`check_memory_integrity`),
  `src/aikito/templates/agents/*.toml`.
- **Remote:** `src/aikito/git_ops.py` (`auto_commit_synced_paths`),
  `src/aikito/workspace/auto_sync.py`, `src/aikito/workspace/reconcile.py`,
  `src/aikito/workspace/remote.py`, `src/aikito/console_access.py`,
  `src/aikito/web_console.py`, `docs/remote-sync.md`.
- **Tests:** `tests/test_memory_characterization.py`,
  `tests/test_memory_runtime.py`, `tests/test_inbox.py`, `tests/test_cli.py`,
  `tests/test_workspace_memory_remote.py`.

### Recorded searches

Run from the tree root at the pinned revision with `git grep`. Each pattern was
first run against a term it ought to match.

- `git grep -n -i 'tombstone' -- src` — one line, `SKILL.md:72`, *"keep no
  tombstones"*; control `git grep -c -i 'tombstone' -- docs` matches
  `docs/memory-workflow.md`.
- `git grep -n -i -E 'embedding|vector|sqlite|bm25|fts5' -- src` — one comment
  in `render.py` using "embedding" in another sense; no index or store.
  Control `git grep -c -i 'tomllib' -- src` matches.
- `git grep -n -i -E 'audit' -- src` — no match. Control
  `git grep -n -E '"commit"' -- src` matches `git_ops.py:633`.
- `git grep -n -E 'protocolVersion|serverInfo' -- src` — only the MCP client
  probe in `src/aikito/mcp/probe.py`; no MCP server.
- `git grep -n -i -E 'inbox' -- src/aikito/memory.py src/aikito/memory_runtime.py src/aikito/maintain.py`
  — no match; `git grep -n -E 'memory' -- src/aikito/inbox.py` matches only
  the `ensure_safe_path` import. No code moves an inbox note into memory.
- `git grep -n -E 'inbox' -- src/aikito/templates/gitignore` — no match;
  control `git grep -n -E '^/\.local/' -- src/aikito/templates/gitignore`
  matches line 7.
- `git grep -n 'plan_conflict_resolutions' -- src` — the definition and one
  caller, `src/aikito/workspace/auto_sync.py:866`.
- `git grep -n 'auto_approve_args' -- src` — parsed in `agents.py:333-465` and
  used once, in `maintain.py:186`.

## History

**2026-12-10** — [`c13f9b0b2dd8658de585b3fb7f13da3d737e891c`](https://github.com/lsaint/aikito/commit/c13f9b0b2dd8658de585b3fb7f13da3d737e891c) — first report, at the v1.65.1 release commit dated 9 December 2026. One mark, `negative_eval`, on the `show memory` project filter; the evidence and the withheld near-misses are in [section 9](#marks). Screened before reading: no auto-run surface, one build-time execution surface and one unpinned dependency surface. Read with `git grep` and `sed`; nothing installed, built or run.
