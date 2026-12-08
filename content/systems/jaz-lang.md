---
title: "JAZ"
eyebrow: "An agent framework whose console keeps every session and asks before its agent rewrites its own instructions"
description: "A Python agent framework whose console saves every session for later agents to read, and asks a person before the agent rewrites its own instructions."
root: ../..
page_kind: system
source_name: "jaz-lang/jaz"
source_url: https://github.com/jaz-lang/jaz
archive_name: "jaz-lang--jaz"
revision: f5cb8a048ae82145134d44cf8d6ef7fcde16db94
revision_url: https://github.com/jaz-lang/jaz/commit/f5cb8a048ae82145134d44cf8d6ef7fcde16db94
analyzed_at: 2026-12-08
licence: "Apache-2.0 in LICENSE, agreeing with pyproject.toml and CITATION.cff; no rider. The evaluation package, jaz-lang/jaz-evals, is MIT"
size: "52,164 lines of Python in 89 modules under src/jaz; the memory is _console_sessions.py (879 lines), _console_context.py (1,117) and the settings tools and sandbox in _console.py (6,100)"
activity: "15 commits on main from 18 April to 7 December 2026, 11 of them release commits by github-actions[bot] and four README and citation commits by Zhening Li; version 0.2.1"
tests: "None in the tree; pyproject.toml configures pytest markers for a suite, and source comments cite tests/conftest.py, neither of which is committed"
capabilities: "human_review"
capability_evidence:
  human_review: "the console's own instructions and skills, ~/.jaz/AGENTS.md and ~/.jaz/skills, loaded into every later conversation without asking | src/jaz/_console.py:1401-1461, :1495-1511, :1523-1598, :1221-1246, src/jaz/_console_context.py:441-443 | write_jaz_file computes a unified diff against the file on disk, shows it whole with the agent's escape sequences made displayable, and writes only after a y or yes read from stdin when it is a terminal, else from /dev/tty; with neither it raises PermissionError, end of input is a no, and the step's time limit closes the question with nothing written. The agent holds no verb that answers it, and the sandbox's open refuses any write in ~/.jaz, symbolic-link targets included. Limits: the refusal binds the sandbox's open builtin alone, and the sandbox grants every import, so agent code writes in ~/.jaz through pathlib, io.open or os.replace with no question, which the TODO at _console.py:1238-1240 says in as many words while write_jaz_file's own docstring tells the model its code cannot; and the instruction files JAZ reads for other tools (a project's AGENTS.md and .agents/skills, ~/.claude/CLAUDE.md and the rest) are writable through open itself and load at the next conversation once the user has accepted that location | none"
stack_storage: "files"
stack_retrieval: ""
stack_source: "reviewed"
matrix:
  memory_unit: "Two kinds, both files. A saved console session: one JSONL file of prompts, the user's Python, each agent step's code and printed output, sub-invokes and answers, as text. And an instructions file or a skill folder with a SKILL.md, JAZ's own under ~/.jaz or another coding tool's that the user accepted"
  storage: "~/.jaz/sessions, one JSONL file per session id, created O_EXCL with mode 0600 in a 0700 directory, appended one record at a time and fsynced per turn; ~/.jaz/AGENTS.md and ~/.jaz/skills beside settings.json and sources.json"
  retrieval: "None run by the system: list_sessions lists sessions newest first, filtered to the current directory unless all_directories=True, and load_session reads one whole by id or prefix; the agent filters in its own Python. Instructions and skill descriptions are injected as inputs at each conversation's start"
  write: "The console and a hook append every turn's records as they happen; JAZ's own instructions and skills change through write_jaz_file, which asks the user on the terminal with the diff shown"
  update_delete: "No path deletes or edits a saved session, and the module says nothing is truncated or deleted; write_jaz_file replaces a file whole; /import changes which other tools' locations are used"
  scoping: "One store per user account. list_sessions defaults to sessions run in the current directory, a listing filter the agent widens with an argument and load_session ignores; instructions come from the git root down to the working directory plus the user's home locations"
  integration: "The jaz console: one REPL namespace shared by the user and the agent, list_sessions, load_session and write_jaz_file bound as agent inputs, and an interactive session told to look through saved sessions before its first request. The library's invoke keeps none of this"
  background: "None"
  trust: "A change to JAZ's own instructions is written only after a person answers on a terminal; saved sessions are a record of what happened and carry no status; nothing marks an instruction as checked or doubted"
  strengths: "An approval that shows the whole diff, reads its answer only from a terminal, refuses where there is none and closes with nothing written when the step's time runs out; a session archive appended record by record so a crash loses one line; decisions and their alternatives written beside the code that carries them"
  risks: "The approval guards the tool and not the folder: agent code writes ~/.jaz through pathlib, as a comment beside the sandbox says, while the tool's docstring tells the model it cannot; other tools' instruction files load every conversation and are writable without asking; saved sessions grow without bound and an agent can rewrite them; no test is in the tree"
---

## 1. Executive Summary

JAZ is a Python agent framework whose one LLM primitive is `invoke`, a function
whose body the model writes in a REPL. Its console, `jaz`, keeps two
things across sessions: every session it runs, which later agents are told to
read, and the agent's own instructions and skills, which it may change only
after the user approves the diff on a terminal. The approval is the notable
part: it reads its answer from a terminal and nowhere else. The weakness is
that it guards one tool, not the folder. Agent code may import anything, and
the code's own TODO says it writes the same folder through `pathlib` with no
question.

The library itself keeps nothing between calls. The paper is *Harness as a
Language: A Minimalist Agent Framework With Maximal Expressivity*
([arXiv:2609.26891](https://arxiv.org/abs/2609.26891), Zhening Li and nine
co-authors, MIT CSAIL among them; v1 22 September 2026, v3 26 November 2026).
It argues that an agent with programmatic access to its own history as a
variable, `__history__`, needs no memory system, and runs `invoke` against
[Letta](../letta/) on StuLife to show it. That
history lives for one task sequence in one process. What survives a session is
the console's, under decisions dated 27 and 29 November 2026 in `_console.py`,
and it is what this report reads.

**Licence.** Apache-2.0, and the tree does not contain what the grant invites a
reader to check: `pyproject.toml` configures four pytest markers and a
`conftest` autouse fixture for a suite that is not committed, and the source
cites `tests/conftest.py` (`src/jaz/_paths.py:15`,
`src/jaz/repl/_permissions.py:160`) and issue numbers such as #1919 that
cannot be opened from this repository. The 15 commits on `main` are releases
cut by `github-actions[bot]` and four README and citation edits.

## 2. Mental Model

Nothing is extracted, summarised or ranked. What outlives a session is of two
kinds, and neither is a belief the system holds about the world.

**A saved session is a record of what happened.** Every turn's prompt, the
Python the user ran, each agent step's code and printed output, its
sub-invokes and its answer are appended to `~/.jaz/sessions/<id>.jsonl` as
they happen. Values are saved as text, a step that had not finished when the
session ended is lost, and *"Nothing is truncated and nothing is deleted"*
(`src/jaz/_console_sessions.py:16-30`). A session is never resumed. It comes
back only as a value: the user's `/load` binds it to `prev`, and the agent's
`load_session(id)` returns it into the shared namespace. An interactive
session's agent is told, before its first request, to look through
`list_sessions()` and read the ones that bear on it (`_SAVED_SESSIONS`,
`src/jaz/_console.py:547-556`). A saved session holds no state and nothing can
move it between states; it cannot turn out false, only irrelevant.

**An instruction or a skill is procedural memory.** JAZ's own,
`~/.jaz/AGENTS.md` and `~/.jaz/skills`, are loaded into every conversation
without asking (`src/jaz/_console_context.py:441-443`). The agent changes them
by asking: `write_jaz_file(path, text)` shows the diff and writes on the user's
yes. The instruction files and skills the user keeps for Claude Code, Codex,
Copilot, Cursor and Gemini CLI are loaded too, once the user accepts each
location, and are read fresh at every conversation's start. One stops being
acted on when the file changes, when the user removes the location with
`/import`, or never.

```mermaid
%% caption: JAZ's own instructions change through a terminal question, and the same folder is writable by agent code that skips the tool; saved sessions are appended every turn and handed to the next session's agent
flowchart TD
  turn["Agent step in the<br/>console's sandbox"]
  turn --> ask["write_jaz_file<br/>path, text"]
  ask --> diff["Unified diff<br/>shown whole"]
  diff --> tty{"Terminal answer<br/>stdin or /dev/tty"}
  tty -->|"no, EOF, timeout,<br/>no terminal"| nothing["PermissionError<br/>nothing written"]
  tty -->|"y or yes"| home["~/.jaz/AGENTS.md<br/>~/.jaz/skills"]
  home --> next["Every later<br/>conversation, unasked"]
  next ~~~ direct
  direct["Same step:<br/>import pathlib,<br/>io.open, os.replace"]
  direct -->|"no question"| home
  others["Other tools' files:<br/>AGENTS.md, CLAUDE.md,<br/>.agents/skills"]
  direct -->|"open allowed"| others
  others -->|"if location accepted"| next
  next ~~~ rec
  rec["Every turn appended<br/>as it happens"]
  rec --> jsonl["~/.jaz/sessions/<br/>id.jsonl, kept forever"]
  jsonl --> list["Next interactive session:<br/>list_sessions, this<br/>directory by default"]
  list --> load["load_session id<br/>any directory, whole"]
```

## 3. Architecture

JAZ is a library and a console in one package, `jaz-lang` on PyPI, Python 3.12
or newer and 3.14 for the console. The library is `invoke`, a REPL with a
sandbox (`src/jaz/repl/`), a hook dispatcher with tracing, budgets and replay
(`src/jaz/hooks/`), and LLM backends over LiteLLM, SGLang and the Copilot SDK
(`src/jaz/llm/`). The console (`src/jaz/_console*.py`) is a prompt_toolkit
application around one shared REPL namespace.

Everything durable is under `~/.jaz`: `sessions/`, `AGENTS.md`, `skills/`,
`settings.json`, `sources.json` (which other tools' locations the user
accepted) and `credentials.json` (`src/jaz/_paths.py`,
`src/jaz/credentials.py`). There is no database, index or service.

### Deployment and ergonomics

Nothing has to run besides the process and a model provider. Storing a session
needs no key; running a turn does, or a Copilot sign-in. Install is one
`curl … | sh` or `pip install jaz-lang`. The store is human-readable JSONL and
Markdown, repairable with an editor, and `jaz --no-save` turns saving off. On
Windows the session files' modes set only the read-only flag
(`src/jaz/_console_sessions.py:29-30`).

## 4. Essential Implementation Paths

- **Capture.** `SessionLog` (`src/jaz/_console_sessions.py:165-268`) opens
  the file with `O_CREAT | O_EXCL` and mode `0600` on its first record
  (`:250-259`), so a second session with the same id goes on unsaved, and
  appends one JSON line per record, fsyncing at turn end (`:232`).
  `SessionRecorder` (`:281-378`) is a hook that writes `invoke`, `step` and
  `invoke_end` records for each turn and its sub-invokes; the console's
  `record` (`src/jaz/_console.py:707-710`) writes `python`, `said`, `load`,
  `clear` and `turn_failed`.
- **Retrieval.** `list_sessions(all_directories=False)` reads each file's
  header and keeps those whose `cwd` equals the current directory unless told
  otherwise (`src/jaz/_console_sessions.py:576-595`). `load_session` accepts
  an id or a unique prefix and reads the whole file with no directory check
  (`:598-627`).
- **Context assembly.** On a thread's first prompt the console puts
  `_CONSOLE_SESSION` and `_SAVED_SESSIONS` into the `console_session` input
  (`src/jaz/_console.py:1040-1047`) and binds `list_sessions`, `load_session`
  and the settings tools beside the agent's builtins (`:1080-1087`).
  Instruction files and skill descriptions come from
  `_console_context.py`'s `_candidates` (`:402-443`) as the
  `console_instructions` and `console_skills` inputs.
- **Correction.** `write_jaz_file` (`src/jaz/_console.py:1401-1461`):
  contain the path in `~/.jaz` as written, refuse `credentials.json`, diff,
  ask through `_ask_approval` (`:1495-1511`) and `_ask_terminal`
  (`:1523-1598`), then `target.write_text`. `/import` re-asks which other
  tools' locations to use.
- **Sandbox.** `_agent_sandbox` (`src/jaz/_console.py:1221-1246`) sets
  `allowed_imports` and `allowed_attributes` to `["*"]`, reads everywhere but
  `credentials.json`, and writes everywhere but `~/.jaz` and the targets of
  its symbolic links (`_jaz_home_patterns`, `:1310`). The path rules are
  enforced by rebinding `open` (`src/jaz/repl/_permissions.py:218-228`).
- **Tests.** None in the tree.

## 5. Memory Data Model

```text
~/.jaz/sessions/<YYYYmmdd-HHMMSS>-<6 hex>.jsonl
  {type: session, format: jaz-console-session/1, id, started, cwd, run, source, jaz, python}
  {kind: python | said | load | clear | turn_failed | invoke | step | invoke_end ..., time, ...}
~/.jaz/AGENTS.md                instructions, whole-file text
~/.jaz/skills/<name>/SKILL.md    name and description in frontmatter
~/.jaz/sources.json              which other tools' locations the user accepted
```

The session header (`src/jaz/_console_sessions.py:182-192`) is the only
metadata: id, start time, working directory, run mode, versions. A step's
fields are named as `REPLHistoryEntry`'s are, so code written against
`__history__` reads a saved step the same way (`:71-73`). There is no
version, validity time, source or status on an instruction, and no link
between a saved session and the instruction change made in it, beyond the
step's code text.

## 6. Retrieval Mechanics

Retrieval is the agent's own code. The system offers a directory-filtered,
newest-first list with each session's first prompt and turn count, and a
whole-file load; ranking, search and truncation are whatever the agent writes
against the returned objects. The prompt asks it to read the list before the
first request and load the sessions that bear on it, not all of them
(`src/jaz/_console.py:472-480`). Nothing bounds a load: a step that printed
100 MB is read back whole.

Instructions are injected, not retrieved. Each conversation's start reads
every accepted file where it is. Past the console's 200,000-character input
cap the middle of the instructions is cut and the agent is given each file's
path to read it there, per the README.

## 7. Write Mechanics

Session writes are synchronous appends on the console's thread, one small
`open`-append-close per record, and a record is readable by the next
`load_session` as soon as it is written. Nothing rewrites the store, and no
background pass exists. Saving is on by default and nothing caps or expires
it: the dated decision is *"keep sessions forever"*
(`src/jaz/_console_sessions.py:38-41`).

An instruction write blocks the agent's step on a terminal question within the
step's time limit; a late answer closes the question with nothing written
(`src/jaz/_console.py:1474-1493`). The file is replaced whole. Nothing
deduplicates or checks an instruction against the existing ones.

## 8. Agent Integration

The console gives its agent the user's own namespace: the agent reads and
rebinds the user's variables, and *"no variable is protected from it"* per the
README. `list_sessions`, `load_session`, `write_jaz_file`, `set_model` and
`jaz` are bound as agent-only names (`_AGENT_ONLY`,
`src/jaz/_console.py:505-520`). A script or `-c` run is told the session
functions exist but not asked to read them (`:558-563`).

The library's `invoke` has none of this. A JAZ program that wants memory
across calls passes values as inputs, which is what the paper's StuLife arm
does with `prev_history`; the shipped v1.1 REPL description cites StuLife for
one of its rules (`src/jaz/templates/python_repl_description_v1.1.jinja2:13`).

## 9. Reliability, Safety, and Trust

**The approval is a terminal question the agent cannot answer.**
`_ask_terminal` reads stdin when it is a terminal and `/dev/tty` when it is not,
counts end of input as no and raises when there is neither
(`src/jaz/_console.py:1523-1598`). The agent's surface has no verb that
answers it, and `_AGENT_WRITES_FREELY` is empty (`:1218`). This is the
[Agent Mesh](../agent-mesh/) shape, an interactive channel rather than a
named caller, and it earns `human_review`.

**The folder is not behind it.** The sandbox enforces its path rules by
rebinding `open` and grants every import, so `pathlib.Path.write_text`,
`io.open` and `os.replace` write `~/.jaz/AGENTS.md` with no question. The
code says so: *"agent code reads the credentials file through `pathlib` or
`io.open`, and writes in ~/.jaz that way or by `os.replace` into it"*
(`src/jaz/_console.py:1238-1240`). The tool's docstring, which the model
reads, says *"Your code cannot write there itself"* (`:1405`). The 2026-11-19
decision states the general limit, that none of this is *"a boundary against
code written to get around it"* (`:1189-1191`), and the dated cause of the
2026-11-27 rule is exactly the attack it leaves open: an instruction
injected through a file the agent reads making itself permanent there
(`:1211-1213`). This is [Shoggoth](../shoggoth/)'s limit in a sharper form:
there a direct write depended on the chat's mode, here it is one import away
in every mode.

**Other tools' instruction files have no gate at all.** A project's
`AGENTS.md` and `.agents/skills`, and `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`
and the rest, are inside the sandbox's write allowance, and once the user has
accepted a location it is loaded at the next conversation. The per-location
question guards loading a cloned repository's files
(`src/jaz/_console_context.py:58-62`); it does not guard what the agent writes
into an accepted one.

**Saved sessions are private on POSIX and editable by the agent.** The sessions
directory sits in `~/.jaz`, so builtin `open` cannot write it, and `pathlib`
can. A session the next agent is told to read can be rewritten by the agent
that reads it, and nothing records that it was. The session file holds every
step's printed output in plain text, including any secret a step printed.

## 10. Tests, Evals, and Benchmarks

No test file is in the tree: `git ls-files` lists none, while `pyproject.toml`
sets `addopts`, a timeout and four markers, one of them for tests needing
*"mem0/letta"*, and comments cite `tests/conftest.py` and named tests such as
`test_a_function_keeps_the_builtins_of_the_side_that_defined_it`
(`src/jaz/_console.py:492`). Nothing here pins the approval, the sandbox's
refusal or the session format. I ran none of it and installed, built and ran
nothing.

The paper's evaluation is in a separate repository,
[jaz-lang/jaz-evals](https://github.com/jaz-lang/jaz-evals), read through the
GitHub API at
[`f405caa0f5872a1ffadd04e2920fe38007e86bcd`](https://github.com/jaz-lang/jaz-evals/commit/f405caa0f5872a1ffadd04e2920fe38007e86bcd),
15 November 2026, MIT. It holds the configs, prompts, table and plot builders,
and generated tables. The run directories are not committed, and the README
says traces are a separate download. Its local install pins `jaz-lang==0.2.0a4`,
and each run's `provenance.json` records the jaz commit it ran:
`893715d00` for the `invoke` arm. That commit is not in this repository's
public history.

**The committed StuLife table is v1's, not v3's.**
`tables/stulife_results.tex` reports `invoke` at 72.6 pass, 81.6 score, 69.9
far-recall pass, 73.6 far-recall score and $18.3, against one Letta row at
70.9, 81.0, 61.8, 67.0 and $42.1, each the mean of three attempts. Those are
v1's Table 1 digit for digit. v3's Table 1 reports `invoke` at 74.1, 83.3,
72.5, 76.0 and $15.6 as six-run means, and splits Letta into "less search"
(71.0, 81.1, 61.5, 66.7, $45.1) and "more search" (72.8, 83.3, 66.6, 71.4,
$93.8). No committed artifact produces v3's numbers. The eval README says so
itself: it is *"for the v1 and v2 versions of the arXiv"*. The paper's claim
is far recall at a fraction of Letta's cost. It holds in both versions, but
only v1's figures recompute from what is published.

The comparison is not about persistent memory. Every StuLife arm runs one
ordered sequence of 1,284 tasks in one process. `invoke` reaches earlier tasks
through `prev_history`, a variable holding every prior agent's `__history__`,
and Letta through its own memory tools. Nothing in either arm outlives the
run. The evaluated mechanism is in-context access to a lossless transcript,
which is the [context-engineering side of the
line](../../families/#not-in-scope-conversation-window-management). The
console's persistent stores were added after both versions' runs and are not
evaluated.

The AppWorld arm is the same shape over a longer run. "Continual
self-improvement" is one root agent working through 417 tasks, editing the
prompt and tools it hands each subagent between batches. v3's Table 2 puts
`invoke` at 74.2 TGC and $20.9 against ACE's batch configuration at 74.9 and
$116.1. The edits live in the run's variables and end with it.

## 11. For Your Own Build

### Steal

- **Read the approval from the terminal, not from the caller.** Stdin when it
  is a TTY, `/dev/tty` otherwise, and a refusal with neither. A model in the
  same process holds no argument that answers it.
- **Show the diff against the file on disk, whole, with escape sequences made
  inert.** A person approves the bytes that will be written.
- **Close an unanswered question with nothing written,** and tell the agent the
  user may be away rather than leaving the step hanging.
- **Append one record at a time to a file opened `O_EXCL`,** and fsync per
  turn, so a crash costs one line and two sessions never share a file.
- **Write the decision and the rejected alternative beside the code,** dated
  and attributed. Most of what this report states about intent is in those
  comments.

### Avoid

- **A gate on `open` with every import allowed.** Put the store where the
  agent's process cannot write, or run agent code out of process. Prefer
  stating the limit to the model over a docstring that says it cannot.
- **Loading instruction files from places the agent may write.** A
  per-location question at load time does not cover a write made after it.
- **An archive the next agent is told to read and the previous agent may
  rewrite.** Hash-chain the records or keep the store out of the agent's
  reach.

### Fit

This is a framework whose memory is a console convenience, not a memory
system. It suits one developer who wants earlier REPL sessions within
reach and is at the terminal when the agent asks to change its instructions.
The approval is a guard against a model that follows its tool descriptions. It
does not guard against one that has read an instruction telling it to
persist. Anyone who needs recall, correction of facts, or more than one user
should look elsewhere. Anyone evaluating the paper's claim against a memory
system should read it as a claim about in-context history within one run.

## 12. Open Questions

- Does #1919, the TODO on the sandbox, plan to enforce the path rules below
  `open`, or to move `~/.jaz` out of the agent's process? The 2026-08-15
  decision in `src/jaz/repl/_python_repl.py:472-490` rejects a hidden deny
  under an explicit allow-list, which would leave it advisory.
- Should `write_jaz_file`'s docstring keep telling the model its code cannot
  write `~/.jaz`?
- Will the v3 runs, six per arm with two Letta configurations, be committed to
  `jaz-evals` with their generator output, and do they run on a commit of
  this repository?
- Is there a plan to bound the session archive, or to let the user delete a
  session from the console?

## Appendix: File Index

- **Session archive:** `src/jaz/_console_sessions.py` (`SessionLog`,
  `SessionRecorder`, `list_sessions`, `load_session`), `src/jaz/_console.py`
  (`Session.record`, `_SAVED_SESSIONS`, the session-function binding).
- **Instructions and skills:** `src/jaz/_console_context.py`
  (`_candidates`, `Location`), `src/jaz/_paths.py`.
- **Approval and sandbox:** `src/jaz/_console.py` (`_settings_tools`,
  `write_jaz_file`, `_ask_approval`, `_ask_terminal`, `_agent_sandbox`,
  `_jaz_home_patterns`), `src/jaz/repl/_permissions.py`,
  `src/jaz/repl/_secure_methods/secure_open.py`,
  `src/jaz/repl/_python_repl.py`.
- **In-run history:** `src/jaz/_thread.py`, `src/jaz/_agent.py`,
  `src/jaz/templates/python_repl_description_v1.1.jinja2`.
- **Evaluation (other repository):** `jaz-evals` at `f405caa`:
  `tables/stulife_results.tex`, `scripts/stulife_runs.json`, `README.md`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git ls-files | grep -c -i -E 'test'` — 0; control `git ls-files | grep -c -i -E 'console'` — 7.
- `git grep -n -i -E 'mem0|letta' -- src` — no match; control `git grep -c -i -E 'litellm' -- src` matches.
- `git grep -n -E 'unlink|os\.remove|rmtree|truncate' -- src/jaz/_console_sessions.py` — the docstring's *"Nothing is truncated and nothing is deleted"* and a comment; no deleting call.
- `git grep -n -i -E 'embedding|vector|sqlite|bm25' -- src` — comments and error text only; no index or store.
- `git grep -n -E 'SessionLog\(|SessionRecorder\(' -- src` — `_console.py:675`, `:3093-3097`; the only writers.
- `git grep -n -E 'prev_history' -- src` — a compiler comment and the two v1.1 templates; the library binds no such name.
- `git cat-file -t 893715d00` — not a valid object in this repository.

## History

**2026-12-08** — [`f5cb8a048ae82145134d44cf8d6ef7fcde16db94`](https://github.com/jaz-lang/jaz/commit/f5cb8a048ae82145134d44cf8d6ef7fcde16db94) — first report, at the v0.2.1 release commit dated 7 December 2026, with [arXiv:2609.26891](https://arxiv.org/abs/2609.26891) v1 and v3 and `jaz-evals` at `f405caa`. One mark, `human_review`, with the direct-write path as its limit ([section 9](#9-reliability-safety-and-trust)). Screened before reading from a full clone: no auto-run surface, no build-time execution, `pyproject.toml` inside the cooldown and without a lockfile. Read with `git grep` and `sed`; nothing installed, built or run. The paper and the framework at [`0803d4971be785e95b80054b02259664d70fa3da`](https://github.com/jaz-lang/jaz/commit/0803d4971be785e95b80054b02259664d70fa3da) were examined on 2026-10-14 and excluded, because then nothing outlived the process; the console's session archive and `~/.jaz` instruction store, under decisions dated 27 and 29 November 2026, are what this reading admits.
