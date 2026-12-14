---
title: "symbion"
eyebrow: "A ticket queue a coding agent keeps beside the repository, whose checks know which commit they ran on"
description: "A Python CLI and agent plugin keeping a project's bugs, tasks and checks as JSONL in a sibling git repository, handed to each new session."
root: ../..
page_kind: system
source_name: "phreakocious/symbion"
source_url: https://github.com/phreakocious/symbion
archive_name: "phreakocious--symbion"
revision: 031e25daf20f79f65b92205535a238da5f8346ab
revision_url: https://github.com/phreakocious/symbion/commit/031e25daf20f79f65b92205535a238da5f8346ab
analyzed_at: 2026-12-14
licence: "MIT in LICENSE, agreeing with pyproject.toml; no rider. The bundled Geist fonts carry their own OFL.txt"
size: "24,076 lines of Python in 25 modules under src/symbion; the memory is store.py (3,437 lines), summary.py (1,609), gitref.py (1,649) and api.py (1,403), with cli.py at 5,692 and a NiceGUI interface under gui/; POSIX sh hooks, a 150-line Pi extension and a 268-line Hermes plugin under plugin/"
activity: "46 commits on main from 25 September to 8 December 2026, all by phreakocious; version 0.18.2. Dated design records under docs/superpowers/specs begin 4 September 2026"
tests: "2,118 pytest functions in 41 test files, 38,655 lines with helpers; 11 cases for the Pi extension. CI runs the suite from the unpacked sdist on Ubuntu, macOS and Windows under Python 3.11 and the latest 3.x"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "the agent-facing reads of a plain entry tagged retired: the bare context view and the gotcha hook | tests/test_summary.py:734-744, tests/test_hook.py:435-467, tests/test_gui_pages.py:1141-1174 | test_context_default_view_drops_a_plain_head_tagged_retired adds an untagged note, a note tagged retired and an open task tagged retired, and asserts summary.context returns the first and third and not the second; the hook test puts a live gotcha and a retired one on the same file and asserts the touch prints the live one and not old trap; the GUI test asserts retired rows leave the boards and All entries while a kept check stays. Limits: no case covers the session-start summary, whose priority block does not read the tag (src/symbion/summary.py:416-430, :633), and none asserts a superseded version is absent from a read | tests/test_summary.py::test_context_default_view_drops_a_plain_head_tagged_retired"
stack_storage: "files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A typed, dated, attributed row on a target: a commit, a file or other catalog name, an item, an arc or the project. Nine default kinds on three bits: status (bug, task, question, idea), verdict (check, measurement) and both (prediction); note and decision carry neither"
  storage: "notes.jsonl and arcs.jsonl in a git repository beside the project, ../NAME-notes by default, one store per main worktree; undo level and session records under .symbion-state; no database or index"
  retrieval: "No ranking. Reads load the whole file and filter heads in Python by target, kind, status, tag, author, arc, date or a regex over body, target, refs, tags and measurements; a target read also returns rows that name it as a ref"
  write: "The agent or the person runs the CLI, or clicks in the GUI; each write appends under a store-wide flock, and an edit rewrites the file whole and atomically. No model anywhere"
  update_delete: "supersede appends the new version under the row's id and moves the old line to a new id; resolve is a supersede to resolved; a plain row leaves the default views by a retired tag; undo and discard reach only uncommitted writes; no verb deletes a committed row"
  scoping: "Physical: one sibling store per project, shared by every worktree. A shared store stamps each row with the clone's git user.name as its side, and session start shows the reader's side while every other read shows both"
  integration: "Claude Code plugin with SessionStart and PostToolUse hooks; Codex hooks.json, Pi extension, Hermes and Antigravity plugins over the same scripts; a SKILL.md and a wrap skill; no MCP server"
  background: "None in the store. The plugin's tool hook launches a detached worker that upgrades the CLI with uv or pipx; a shared store pulls at session start and pushes on commit"
  trust: "Every check is stamped with HEAD and a dirty flag and read as current, behind N, ahead, diverged, rewritten or unverifiable; a writer stamp names the agent beside the author; a pulled symbion.toml blocks writes until trusted at a terminal. No stored belief state"
  strengths: "Checks that say which commit they ran on and how far the code has moved since; an id that survives every edit; a store branch-independent by design; a hard character budget on the session-start text; dated design records stating why each rule changed"
  risks: "The only stored way to say a plain record no longer holds is a tag, which the session-start priority block and list do not read; every edit rewrites the committed file; the agent can resolve the questions it files for the user and can write under the user's name"
---

## 1. Executive Summary

symbion is a Python CLI that keeps one project's bugs, tasks, questions,
decisions, file gotchas and verification results as dated JSONL rows in a git
repository beside the project's own, and hands the open ones to every new
coding-agent session through a hook. The notable part is the verdict row: a
`check` records what ran, what it said and the commit it ran at, and every read
reports how far the code has moved since. The weak part is retraction of a
plain record. It is a `retired` tag, honoured by some reads and not by others,
and nothing stops the agent from resolving the questions it files for the user.

It runs no model. Writes are explicit CLI calls by the agent, which a
`SKILL.md` teaches, or clicks in a local web page. Recall is a bounded
session-start summary plus a per-file line the first time the agent touches a
file carrying a `gotcha`. The design records under `docs/superpowers/specs/`
state each decision with the dated measurement that changed it, and the code's
comments do the same.

## 2. Mental Model

**A row is a claim on a target, and its kind decides what states it can hold.**
`kinds.py` defines nine default labels on three bits
(`src/symbion/kinds.py:29-39`). A `status` kind (bug, task, question, idea)
holds `open` or `resolved`, the only two values `STATUSES` admits
(`src/symbion/store.py:41`). A `verdict` kind (check, measurement) holds
`--checked` and `--result` and a provenance stamp. A kind with both bits is a
pre-registration, `prediction`, whose registered text and `--checked` refuse to
change once committed (`src/symbion/store.py:1484-1503`). `note` and `decision`
hold no state at all.

**A verdict's belief is computed, not stored.** At write, a check is stamped
with HEAD's sha and whether the tree was dirty. At read, `check_state` walks
`rev-list --left-right` between the stamp and HEAD and returns `current`,
`behind N`, `ahead`, `diverged`, `rewritten`, `dangling` or `unverifiable`, with
`dirty` taking precedence so a dirty run never reads `current`
(`src/symbion/gitref.py:725-797`). An open prediction with no result reads
`pending` (`src/symbion/api.py:760-771`). A check about something outside the
tree is written `--external` and reads its age instead. The CLI and `context`
print these states beside a row; only a GUI board selects rows by them
(`src/symbion/gui/pages.py:317-336`).

**A row stops being acted on in three ways.** A status row is resolved. A
superseded version stops being a head, since `heads` keeps only rows no other
row supersedes (`src/symbion/store.py:1928-1931`). A plain row is tagged
`retired`, which `help.md` describes as *"a record or a check that no longer
holds"* (`src/symbion/data/help.md:142-148`). Nothing deletes a committed row.

```mermaid
%% caption: symbion's row lifecycle: the kind's bits decide whether a row can be resolved, is read against HEAD, or can only be retired by a tag; every edit keeps the id on the head
flowchart TD
  write["add from an agent's<br/>shell, the CLI or GUI"]
  write --> row["Row in notes.jsonl:<br/>kind, target, author,<br/>writer stamp"]
  row --> bits{"The kind's bits"}
  bits -->|"status"| open["open: bug, task,<br/>question, idea"]
  bits -->|"verdict"| check["check: HEAD sha<br/>and dirty stamped"]
  bits -->|"neither"| plain["note, decision:<br/>no state"]
  open -->|"resolve"| closed["resolved"]
  check --> derived["Each read derives:<br/>current, behind N,<br/>diverged, unverifiable"]
  plain -->|"tag retired"| retired["Off bare context,<br/>gotcha hook, GUI lists;<br/>still in list and<br/>the priority block"]
  closed ~~~ edit
  edit["supersede: head keeps<br/>the id, old line moves<br/>to a new id"]
  edit --> start["Session start:<br/>summary --hook,<br/>9,800 characters"]
  start --> touch["First touch of a file:<br/>its gotchas,<br/>200 characters each"]
  touch --> wrap["wrap: a store commit<br/>whose message is the<br/>next session's handoff"]
```

## 3. Architecture

symbion is one package, `symbion` on PyPI, Python 3.11 or newer, with four
runtime dependencies (`pyproject.toml`). `store.py` owns rows, invariants and
the lock; `api.py` is the write path both the CLI and the GUI call; `summary.py`
builds the session-start text and `context`; `gitref.py` resolves commits,
stamps and states; `gui/` is a NiceGUI app behind `symbion serve`.

The store is a separate git repository, by default `../NAME-notes`, located
from the first record of `git worktree list --porcelain` so every worktree of a
project reads one store. The design record's reason: with the notes in the
project, *"checking out an old branch time-travels your ticket system"*
(`docs/superpowers/specs/2026-09-04-symbion-design.md:32-36`). It holds
`notes.jsonl`, `arcs.jsonl`, `symbion.toml` and an optional `docs/`. Local
state, the undo copy and the per-session write record live under
`.symbion-state`, which commits never take (`src/symbion/store.py:1710-1720`).

A store may be shared between two people through its git remote. Each row then
carries `side`, the clone's git `user.name`, a merge driver in `merge.py` joins
both sides' lines, and session start pulls with a four-second fetch budget
(`src/symbion/cli.py:3613-3619`).

### Deployment and ergonomics

Nothing runs besides the CLI; `symbion serve` is optional and binds loopback,
refusing any other address unless `--allow` names who may connect, since
*"the GUI writes with no login"* (`src/symbion/gui/serve.py:183-187`). No key
is needed for anything. Install is `pipx install 'symbion[gui]'` or the Claude
Code plugin, then `symbion init`, which lists every change and makes none
without `--yes`. The store is JSONL under git and repairable with an editor;
`git log -p notes.jsonl` is its timeline.

## 4. Essential Implementation Paths

- **Capture.** `add_many` validates every row against its kind's bits, then
  under one store-wide `flock` mints ids, stamps `writer` and `side`, refuses, on
  the API path, a row identical to an uncommitted head (`Twin`,
  `src/symbion/api.py:951`), and appends
  (`src/symbion/store.py:1195-1257`). The lock copies the files first as the
  one undo level, and refuses while a pulled `symbion.toml` waits on `trust`
  (`src/symbion/store.py:735-787`).
- **Correction.** `_supersede_unlocked` walks to the chain tip inside the lock,
  so two racing edits chain instead of forking, merges the new fields over the
  tip's, and enforces the kind invariants. The head keeps the row's id and the
  replaced version is renamed to a fresh one (`src/symbion/store.py:1527-1541`).
  `_rewrite_notes_unlocked` then rewrites the whole file through temp, fsync and
  rename (`src/symbion/store.py:1893-1925`). `resolve` is a supersede to
  `resolved`.
- **Verdict stamping and reading.** `provenance_stamp` records HEAD and dirty
  at write (`src/symbion/gitref.py:590`); `api.verdict_state` and
  `gitref.check_state` derive the state per read
  (`src/symbion/api.py:760-771`, `src/symbion/gitref.py:725-797`). A row on a
  file also stores `target_blob`, and reads count the commits that touched the
  file since.
- **Retrieval.** `query` filters a row list by target, kind, status, arc, tag,
  author, a regex, overdue, since and due (`src/symbion/store.py:1955-2011`).
  `heads_for` returns heads on a target plus heads that name it as a ref
  (`src/symbion/store.py:1934-1946`). `summary.context` is the agent's pull
  view (`src/symbion/summary.py:1507-1537`).
- **Injection.** The packaged `session_start.sh` locates the store and runs
  `symbion summary --hook` (`src/symbion/data/skill/session_start.sh:82`).
  `summary` assembles capped blocks (`src/symbion/summary.py:603-700`) and
  `fit` trims them to `HOOK_CHARS = 9_800` UTF-16 units, below Claude Code's
  10,000-character hook limit (`src/symbion/summary.py:1450-1470`). The same
  run writes the session's gotcha list (`_list_gotchas`,
  `src/symbion/cli.py:897`), which `gotchas.sh` matches against each tool
  call's paths.
- **Session end.** The `wrap` skill files what the session learned, then
  `commit` writes a store commit with a `Wrap:` trailer that the next summary
  prints as the handoff (`src/symbion/store.py:2300-2320`,
  `src/symbion/data/skill/wrap.md:1-7`).
- **Undo and discard.** `undo` restores the one copied level if the last write
  was the caller's and nothing changed since (`src/symbion/store.py:962-1020`);
  `discard` drops a writer's uncommitted rows and restores committed lines an
  edit moved (`src/symbion/store.py:2427-2470`). Neither reaches past the last
  `symbion commit`.

## 5. Memory Data Model

`Note` is a frozen dataclass: `id`, `kind`, `target {type, name}`,
`created_at`, `author`, `body`, `status`, `checked`, `result`, `arc_id`,
`supersedes`, `due`, `tags`, `refs`, `provenance`, `measurements`, `options`,
`target_blob`, `side` and `writer {name, at}` (`src/symbion/store.py:55-86`).
`spec`, `first_written` and `via` are computed at read and never serialised.
Fields a newer version wrote are carried through an edit in `extra`.

Ids are UTC timestamps with a random tail. Since 2026-10-11 the id names the
row for good: a supersede gives the new version the old id and renames the
replaced line, because cites in commits and chat named versions that had since
been replaced (`src/symbion/store.py:1520-1528`). `author` is never inherited
by an edit; a caller that passes none gets `"unknown"`
(`src/symbion/store.py:1530-1533`). `writer` is set from the environment, `gui`
in the serve process, else the agent's marker (`CODEX_THREAD_ID`,
`HERMES_AGENT`, `CLAUDECODE` and others), else `cli`
(`src/symbion/store.py:1755-1791`). A version an agent writes under another
author's name reads `via` that agent (`src/symbion/store.py:475-480`).

There is one store per project and no user, tenant or agent key on a row, except
`side` in a shared store. Time is `created_at` and, for verdicts, the stamped
commit; `due` is a deadline, not a validity interval.

## 6. Retrieval Mechanics

There is no index, embedding or ranking. Every read loads `notes.jsonl`,
collapses chains to heads and filters. The design record argues this is free at
*"hundreds-to-low-thousands of notes"*
(`docs/superpowers/specs/2026-09-04-symbion-design.md:59-61`), and a comment
records a large-store `list` spending half its time rebuilding the chain map
until `chain_tips` cached it (`src/symbion/store.py:1331-1335`).

Session start is the automatic read. It leads with rows that wait on the
reader and holds due rows, starred `priority` rows, open rows untouched for five
active days, open heads dealt by kind, the reader's own rows closed by someone
else, active arcs and the last wrap, each under its own cap
(`src/symbion/summary.py:17-36`, `:603-700`). In a shared store it filters to
the reader's side with `on_side` and summarises each other side as one line
(`src/symbion/summary.py:587-611`). Every other read shows both sides, as the
shared-store design requires.

The second automatic read is the gotcha hook. A row tagged `gotcha` on a path
reaches the agent the first time a tool call in the session names that file,
cut to 200 characters with its age and the commits to the file since. Retired
and resolved gotchas are excluded at `_hook_targets`
(`src/symbion/cli.py:1014-1023`).

`retired` is read unevenly. `context`'s bare view drops a plain head carrying
it (`src/symbion/summary.py:1534-1537`), and so do the GUI's boards and lists
(`src/symbion/gui/pages.py:463`, `:610-617`). `list` does not, and
`context --target` keeps it on its object by design. The session-start priority
block uses `is_starred`, which tests only `priority` and not-resolved, so a
starred note later retired still opens every session
(`src/symbion/summary.py:416-430`, `:633`). The GUI's edit dialog sets the two
switches independently (`src/symbion/gui/notes.py:1685-1692`).

## 7. Write Mechanics

The agent writes by running the CLI, as `SKILL.md` instructs, and a person by
the CLI or the GUI. There is no extraction. `/symbion:setup` brings in a
project's TODO files, handoff notes and agent memory, asking first
(`README.md:113-116`). For Claude Code's auto-memory, the adoption skill moves
the topic files into entries, archives the originals under
`archive/claude-memory/` in the store and removes their `MEMORY.md` lines
(`src/symbion/data/skill/adoption.md:200-205`). The wrap skill tells the agent to
re-read its own messages, file each unanswered ask as a `question`, record what
it learned on the object it concerns after a `list --grep` for it, and retire
each printed gotcha that no longer holds (`src/symbion/data/skill/wrap.md:9-32`).

Duplicates are checked only against uncommitted heads (`Twin`), to catch a
retried command; a committed twin is treated as a new run. A body edit that
would drop sections appended below the tip refuses unless `--drop-added`
(`src/symbion/store.py:1548-1559`). Conflict handling is the chain-tip walk.

### Operational cost

Writes are synchronous and cheap: a file append under a lock, plus git calls
for a verdict's stamp or a file's blob. An edit rewrites the whole file
atomically, so its cost grows with the store. A row is readable at once; the
agent sees it at the next session start or on its next query. No pass rewrites
the store on a schedule. The session-start text is bounded at 9,800 characters
and each gotcha at 200; both land as hook output, not in the system prompt.

## 8. Agent Integration

The Claude Code plugin registers `SessionStart` on startup, resume, clear and
compact, and `PostToolUse` and `PostToolUseFailure` on Read, Edit, Write,
NotebookEdit and Bash (`plugin/hooks/hooks.json`). The plugin carries no copy
of the skill: its shims find the installed CLI's own scripts through
`symbion skill --path` (`plugin/hooks/session_start.sh:1-20`). Codex registers
the same script in `$CODEX_HOME/hooks.json`; Pi, Hermes Agent and Antigravity
run it through `plugin/pi/symbion.ts`, `plugin/__init__.py` and
`plugin/.antigravity-plugin/plugin.json`.

The model has full agency over the store through the CLI: add, supersede,
resolve, retire, rename targets, seed arcs, undo its own last write and commit.
There is no MCP server; `pyproject.toml` says so in its description. Adapting it
to another harness means calling `symbion summary --hook` at session start and
the gotcha script per tool call.

## 9. Reliability, Safety, and Trust

**Concurrency is handled with care.** One `flock` per mutation, never nested,
with the chain-tip walk inside it, temp-fsync-rename for every rewrite, and a
retry on Windows' refused rename (`src/symbion/store.py:735-819`). Session
records tell one session's pending rows from another's so `commit` takes only
the caller's (`src/symbion/store.py:1704-1720`).

**Attribution is a default, not a guard.** `author` comes from
`SYMBION_AUTHOR`, then the agent's marker, then git `user.name`
(`src/symbion/api.py:163-178`). An agent can pass `--author @user`, set
`SYMBION_AUTHOR`, or post to the loopback GUI, whose writes are stamped `gui`
and authored as the person (`src/symbion/api.py:193-208`). The writer stamp
keeps the agent's marker, so the first two read `via` that agent; it cannot see
an agent that unsets its own marker or drives the GUI.

**A question for the user is not gated.** `question` is a status kind like
`task`, and the CLI's `resolve` checks the row's state and not its kind or the
caller (`src/symbion/cli.py:4501-4527`), so the agent that filed a question can
close it with its own answer. `summary.asks` puts an open question on the
person's page (`src/symbion/summary.py:404-413`); nothing checks who resolves
it.

**The one terminal gate covers configuration, not memory.** A pull that
changes `symbion.toml`, which names shell commands symbion runs, leaves a
marker that blocks writes and configured commands until `symbion trust` reads
`y` from a TTY. Piped stdin refuses, and the docstring is plain about the limit:
*"Not a wall, as an agent runs as the user does"*
(`src/symbion/cli.py:3584-3609`, `src/symbion/catalog.py:66-74`). Rows pulled
from the other side of a shared store pass no such gate. Session start shows
their count, and their edits to this side's rows in full; every query returns
them.

**History survives, with one rewrite per edit.** Every version stays in the
file, and `symbion commit` records each change in the store's git history with
trailers naming rows and the wrap. Each supersede still rewrites one committed
line to rename its id, and `discard` and `undo` remove uncommitted lines
outright.

**The plugin upgrades its CLI.** When the plugin's version passes the CLI's,
the tool hook launches a detached worker that runs `uv tool upgrade symbion`
or `pipx upgrade symbion` from PyPI and logs the attempt
(`plugin/hooks/upgrade.sh:103`).

No `SECURITY.md` is in the tree.

## 10. Tests, Evals, and Benchmarks

The suite is large and behavioural: 2,118 pytest functions over the store
invariants, concurrency, the CLI, hooks run as subprocesses, the GUI through
NiceGUI's user fixture, shared-store merges and each harness's plugin.
`CLAUDE.md` asks contributors to break the code a new test guards and watch it
fail. CI builds the sdist and runs the suite from it on three operating
systems.

Negative cases on reads exist and are populated. The retired-tag `context`
test keeps an untagged note and an open task tagged `retired` in the result
while the retired note is absent (`tests/test_summary.py:734-744`). The hook
test prints a live gotcha and not the retired one on the same file
(`tests/test_hook.py:435-467`). The GUI test checks both the hiding and the
count link to the hidden rows (`tests/test_gui_pages.py:1141-1174`). No test
puts a retired starred note through the session-start summary.

There is no paper, benchmark or retrieval-quality evaluation in the tree, and
the README makes no accuracy claim.

## 11. For Your Own Build

### Steal

- **Stamp every verification with the commit and dirty flag it ran on, and
  derive its state per read.** `behind 37` and `unverifiable (dirty tree)` say
  what a stored "tests pass" cannot.
- **Let `dirty` outrank every sha relation.** A run against an uncommitted tree
  is never `current`, even when its sha is HEAD.
- **Keep the id on the head.** Citations in commits and chat then name the
  thing, not one version of it.
- **Put the store beside the repository, keyed to the main worktree.** A
  checkout never rewinds the ticket list, and every worktree shares it.
- **Budget the session-start text in the units the harness counts**, and trim
  whole rows from the least needed block first with a `+N more` line.

### Avoid

- **A retraction marker spread across readers by convention.** Put the
  predicate in one function every read calls, or it leaks into the one block
  that injects at every session start.
- **A question for a person on the same verb as the agent's own work.** If the
  answer should be a person's, make resolving it something the agent's shell
  cannot do.
- **Rewriting committed lines to keep ids stable,** if an append-only file is
  what an auditor will rely on. Keep the id map in a second file instead.

### Fit

This suits one developer, or two through a shared remote, who works with
coding agents in one repository and wants open work, decisions and the state
of each verification to survive the session. It assumes the agent follows a
skill and the person reads the session start. It is not a memory of facts
about a person and has no recall beyond filters. Its own design record sizes
it at hundreds to low thousands of rows, since every read parses the whole
file.

## 12. Open Questions

- Should `is_starred` exclude a retired plain row, as `context` and the gotcha
  hook do?
- Is a person-only `resolve` for `question` planned, given the TTY check that
  `trust` already uses?
- Would rows pulled into a shared store's session start ever warrant the same
  gate a pulled `symbion.toml` gets?
- At what store size does the whole-file rewrite per edit start to cost, and is
  an index planned?

## Appendix: File Index

- **Storage and schema:** `src/symbion/store.py` (`Note`, `add_many`,
  `_supersede_unlocked`, `_rewrite_notes_unlocked`, `heads`, `query`, `_lock`,
  `undo`, `discard`, `commit`), `src/symbion/kinds.py`, `src/symbion/merge.py`.
- **Verdicts:** `src/symbion/gitref.py` (`provenance_stamp`, `check_state`),
  `src/symbion/api.py` (`verdict_state`, `author_default`, `gui_author`).
- **Retrieval and injection:** `src/symbion/summary.py` (`summary`, `context`,
  `retired`, `is_starred`, `fit`), `src/symbion/cli.py` (`_list_gotchas`,
  `_hook_targets`, `_trust`), `src/symbion/data/skill/session_start.sh`,
  `src/symbion/data/skill/gotchas.sh`.
- **Agent surface:** `src/symbion/data/skill/SKILL.md`, `wrap.md`,
  `adoption.md`; `plugin/hooks/`, `plugin/pi/symbion.ts`, `plugin/__init__.py`.
- **Design records:** `docs/superpowers/specs/2026-09-04-symbion-design.md`,
  `2026-10-26-symbion-shared-stores-design.md`.
- **Tests:** `tests/test_summary.py`, `tests/test_hook.py`,
  `tests/test_gui_pages.py`, `tests/test_shared.py`, `tests/test_store.py`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E 'retired' -- src/symbion/summary.py` — the `retired` definition (`:432-437`), `context`'s filter (`:1513`, `:1537`) and a comment; `summary` and `is_starred` do not call it. Control: `git grep -n 'is_starred' -- src/symbion/summary.py` matches.
- `git grep -n -E 'retired' -- src/symbion/cli.py` — the gotcha hook (`:1020`, `:1051`) and help text only; the `list` path reads no such tag.
- `git grep -n -i -E 'purge|forget|delete_note|def _delete|remove_row' -- src` — undo and session bookkeeping, and a GUI draft-cache helper; no verb deletes a committed row. The CLI's `add_parser` list names no delete verb.
- `git grep -n -E 'check_state\(' -- src` — `api.verdict_state` and two `gitref` callers. `git grep -n 'verdict_state' -- src` then finds the CLI and `summary` printing the state, and the GUI's `_recent` selecting `current` checks for a board.
- `git grep -n -E 'kind == .question.|"question"' -- src/symbion/*.py src/symbion/gui/*.py` — display and routing only; no check on who resolves.
- `git grep -n -i -E 'arxiv|bibtex|@article|citation|doi\.org'` — no match; control `git grep -c -i 'symbion' -- README.md` matches.
- `git grep -n -E 'retired' -- tests` — 38 lines across the CLI, GUI, hook, schema and summary tests; the one naming `priority` is a docstring in the GUI edit-dialog test (`tests/test_gui_notes.py:1463`), and in `tests/test_summary.py` only the retired-kind hint (`:382`) and the `context` case (`:734-744`) match. No case runs `summary` over a row tagged both.
- `find . -iname 'security*' -not -path './.git/*'` — no file.

## History

**2026-12-14** — [`031e25daf20f79f65b92205535a238da5f8346ab`](https://github.com/phreakocious/symbion/commit/031e25daf20f79f65b92205535a238da5f8346ab) — first report, at the 0.18.2 release commit, dated 8 December 2026. One mark, `negative_eval`, on the retired-tag reads; `trust_state` withheld because retraction is a tag the session-start priority block does not read ([section 6](#6-retrieval-mechanics)). Screened before reading: a Claude Code plugin with SessionStart and PostToolUse hooks and an upgrade worker, `tests/conftest.py` and `CLAUDE.md`, all read as data, with one dependency file inside the cooldown. Read with `git grep` and `sed`; nothing installed, built or run.
