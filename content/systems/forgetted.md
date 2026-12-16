---
title: "forgetted"
eyebrow: "Forgetting as a window, not a value"
description: "A Python library that suspends an agent's memory writes for a window, patching open, mem0 and native read-only flags, then sweeps what leaked."
root: ../..
page_kind: system
source_name: "roli-lpci/forgetted"
source_url: https://github.com/roli-lpci/forgetted
archive_name: "roli-lpci--forgetted"
revision: 77a4430de6ba5feebb9fb2c58d1996d4969b34d1
revision_url: https://github.com/roli-lpci/forgetted/commit/77a4430de6ba5feebb9fb2c58d1996d4969b34d1
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE, agreeing with pyproject.toml and CITATION.cff; no rider"
size: "1,041 lines of Python in 11 modules under forgetted/; the write guard is guard.py (202 lines) and the orchestrator session.py (171)"
activity: "68 commits from 22 March to 16 November 2026: 52 by Rolando Bosch under two names, 14 by dependabot[bot], one by Claude and one by a Hermes Labs automation identity; version 0.3.0, last non-dependency commit 29 September 2026"
tests: "116 test functions in four files, not run for this report; the README reports 114 pass, 1 skipped and 1 xfail"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "the single-use resumption checkpoint, the one record forgetted writes for a later session and reads back | forgetted/checkpoint.py:21-82 | create_checkpoint overwrites memory/forgetted-checkpoint.md whole and load_checkpoint returns its text and unlinks it; the case writes 'first', then 'second', loads, and asserts 'second' is in the result and 'first' is not, so the result is populated. Limits: this is the only read path the package owns, the mechanism under test is a whole-file overwrite, and none of the window's own tests asserts on a read: they assert a file is absent or that mem0's delete was called with particular ids | tests/test_adversarial.py:197-202 test_double_checkpoint_overwrites"
stack_storage: "files"
stack_retrieval: ""
stack_source: "reviewed"
matrix:
  memory_unit: "None of its own beyond one Markdown resumption checkpoint; it governs the host's memory files, session log, a mem0 instance and CrewAI or Hindsight memory for the length of a window"
  storage: "workspace/memory/forgetted-checkpoint.md, overwritten whole by each checkpoint and deleted when read; everything else stays in the host's stores"
  retrieval: "None. Reads pass through untouched; load_checkpoint returns the checkpoint text once"
  write: "Inside a window, builtins.open and Path.write_text and write_bytes return discarding buffers for write modes on memory/, DELIVERABLES.md and any .jsonl in the workspace; mem0 add and update become no-ops; CrewAI read_only is set and Hindsight retains are suspended"
  update_delete: "At window end every adapter is re-enabled, then mem0 rows of the configured user_id created since the window opened are deleted, and the session's .jsonl log goes to the OS trash or is renamed .jsonl.deleted. Deletions and renames made inside the window are not intercepted"
  scoping: "The workspace path bounds the file guard, applied process-wide to every thread; mem0 cleanup filters get_all by one user_id; no scope key of its own"
  integration: "Python library: a ForgetSession context manager or start and stop, a PersistenceAdapter base class, and is_forget_trigger for the host to call on user messages"
  background: "None"
  trust: "None. Writes are suppressed by time window and path, not judged"
  strengths: "Native read-only switches preferred over patching where a framework has one, with a reference-counted lease that restores the prior value; re-enable before cleanup so the sweep can write; adapter failures isolated; known bypasses pinned as passing tests"
  risks: "Forgetting is keyed on a time window, so a value said off the record and repeated later persists; the guard covers open and two pathlib helpers in one process; the mem0 sweep deletes every row of the user created during the window, whoever wrote it; the trigger list is a substring match; the session log is moved, not erased"
---

## 1. Executive Summary

forgetted is a small Python library that opens a "forgetted window" over an
agent's existing memory. Inside it the agent reads everything and its writes
are suppressed: file writes to protected workspace paths are swallowed, mem0
writes become no-ops, and CrewAI and Hindsight are switched to their own
read-only modes. At the end it sweeps mem0 for rows that leaked and moves the
session log aside. The adapter layer is the notable part: it prefers a
framework's native switch to a patch and restores the prior value under a
reference-counted lease. The weakness is the key. Forgetting is bounded by a
time window and a path list, not by content, so nothing stops the same
material being written once the window closes.

The package keeps almost nothing of its own. One Markdown checkpoint, written
before a window opens and consumed by the next session, is the only record it
writes and reads back. The project says plainly that it is *"not a security or
containment boundary"* (`README.md:250`), and the tests pin three bypasses as
passing cases rather than hiding them. No paper accompanies it; `CITATION.cff`
describes software only.

## 2. Mental Model

forgetted does not hold beliefs. It holds a rule about **when** the host's
memory may change: never while a window is open, and normally otherwise. A
memory the host would have formed during the window is never formed, if the
write went through a covered path. If it was formed anyway, the end-of-window
sweep removes it from mem0 by creation time.

The window has three states and the host moves it between them.

- **Closed.** Every adapter is enabled and nothing is intercepted.
- **Open.** `ForgetSession.start` optionally writes a checkpoint, then calls
  `disable()` on each adapter, logging and skipping any that raise
  (`forgetted/session.py:93-118`).
- **Closing.** `stop` re-enables every adapter first, then runs each
  adapter's `cleanup()`, then moves the session log aside
  (`forgetted/session.py:120-160`). The ordering lets the mem0 sweep call the
  real `delete`.

Who opens a window is the host's decision. `is_forget_trigger` returns true
when a lowercased message contains any of eight phrases
(`forgetted/trigger.py:9-18`, `:34-35`). Nothing in the package calls it.

The checkpoint is the one memory with an identity: a fixed path,
`memory/forgetted-checkpoint.md`, holding the caller's summary and an
instruction that the window's conversation *"has been erased — do not attempt to
recover it"* (`forgetted/checkpoint.py:37-52`). A second checkpoint overwrites
the first, and `load_checkpoint` returns it once and unlinks it
(`:74-81`). It stops being memory when it is read.

```mermaid
%% caption: A forgetted window suppresses covered writes by path and time, sweeps mem0 by creation time at the end, and leaves uncovered writes and every later repetition in place
flowchart TD
  trig["Host calls<br/>is_forget_trigger:<br/>substring of 8 phrases"]
  trig --> start["ForgetSession.start<br/>summary optional"]
  start --> ck["memory/forgetted-<br/>checkpoint.md<br/>written first"]
  ck --> dis["disable each adapter<br/>failures logged, skipped"]
  dis --> win["Window open:<br/>every read passes"]
  win --> fw["open, write_text,<br/>write_bytes on memory/,<br/>DELIVERABLES.md, .jsonl"]
  win --> ad["mem0 add, update<br/>replaced by no-ops;<br/>CrewAI read_only;<br/>Hindsight suspended"]
  win --> by["os.open, rename,<br/>subprocess, deletes"]
  fw --> sink["StringIO or BytesIO<br/>bytes discarded"]
  by --> kept["Persist as written"]
  sink ~~~ stop
  win -->|"with block exits"| stop
  stop["stop: enable all,<br/>then cleanup"]
  stop --> sweep["mem0: delete user_id's<br/>rows created since start"]
  sweep --> log["Session .jsonl to<br/>OS trash or .deleted"]
  log --> after["Window closed:<br/>same text can be<br/>written again"]
  after --> next["Next session:<br/>load_checkpoint<br/>reads, then unlinks"]
```

## 3. Architecture

A pure-Python package with no required dependency (`pyproject.toml`
`dependencies = []`) and an optional `send2trash` extra. It runs in the agent's
process and patches that process.

- `guard.py`: `ForgetGuard`, which swaps `builtins.open` and the
  `Path.write_text` and `Path.write_bytes` class attributes for guarded
  versions (`forgetted/guard.py:106-121`).
- `adapters/`: the `PersistenceAdapter` base class with `disable`, `enable`,
  `cleanup`, `name` and `is_active` (`forgetted/adapters/base.py:30-72`);
  `FileWriteAdapter` around the guard; `Mem0Adapter`; and `HindsightAdapter`
  and `CrewAIAdapter` in `native.py`.
- `session.py`: `ForgetSession`, which always installs a `FileWriteAdapter`
  first and appends any others (`forgetted/session.py:67-70`).
- `checkpoint.py`, `cleaner.py`, `trigger.py`: the checkpoint, session-log
  cleanup and trigger helpers.

### Deployment and ergonomics

Nothing has to run. `pip install forgetted` and one `with` block is the whole
adoption path. No API key is needed, and the only file it creates is the
checkpoint, which is human-readable Markdown. The mem0, CrewAI and Hindsight
adapters take an instance the host already holds; the package imports none of
those libraries, and `Mem0Adapter` is exported only if its module imports
(`forgetted/adapters/__init__.py:24-30`).

The guard is process-wide. While a window is open, every thread's writes to
the protected paths of that workspace are swallowed, not only the agent's.
`INTENT.md:30` says concurrent sessions from several threads on one workspace
are unsupported.

## 4. Essential Implementation Paths

- **Opening.** `ForgetSession.start` writes the checkpoint only when a
  `checkpoint_summary` is passed (`forgetted/session.py:104-106`).
  `__enter__` calls `start()` with no argument (`:164-166`), so the
  context-manager form the README leads with never writes one.
- **File interception.** `_patched_open` tests the mode against `[wax+]` and
  the path against `_is_protected`; a hit returns an empty `io.BytesIO` or
  `io.StringIO` and increments `_blocked_count`
  (`forgetted/guard.py:35`, `:190-202`). `_is_protected` resolves symlinks,
  requires the path inside the workspace, and matches any `.jsonl`, any
  component named `memory`, or a final component `DELIVERABLES.md`
  (`:157-184`). The pathlib helpers go through one module-level dispatcher
  over a stack of active guards, so nested guards restore correctly
  (`:49-69`, `:113-119`, `:130-136`).
- **mem0.** `disable` records `time.time()` as the window start and replaces
  the instance's `add` and `update` with functions returning
  `{"results": [], "blocked_by": "forgetted"}` (`forgetted/adapters/mem0.py:78-98`).
  `cleanup` calls `get_all(user_id=...)` and deletes each row whose
  `created_at` parses to a time at or after the start; naive timestamps parse
  to `None` and are kept (`:21-37`, `:111-144`).
- **Native switches.** `CrewAIAdapter` sets `read_only` to `True` under a
  module-level lease keyed on the target's id and flag, counting owners and
  restoring the recorded prior value when the last one exits
  (`forgetted/adapters/native.py:8-9`, `:36-60`, `:119-123`).
  `HindsightAdapter` enters the client's `suspend_retains()` context manager
  in `disable` and exits that same instance in `enable`
  (`:93-113`). Neither sweeps (`:62-63`, `:115-116`).
- **Closing.** `stop` enables, then cleans, then, when both `session_id` and
  `agents_dir` were given, locates the session's `.jsonl` by its id and passes
  it to `delete_session_log` (`forgetted/session.py:137-157`). That function
  tries `send2trash` and otherwise renames the file with a `.deleted` suffix
  (`forgetted/cleaner.py:69-85`).
- **Resuming.** `load_checkpoint` reads and unlinks
  (`forgetted/checkpoint.py:59-82`). Nothing in the package calls it; the host
  does.
- **Tests.** `tests/test_forgetted.py`, `tests/test_session.py`,
  `tests/test_adapters.py` and `tests/test_adversarial.py`.

## 5. Memory Data Model

There is no schema. The checkpoint is a Markdown document with a heading, a
`Created:` UTC timestamp, the caller's summary and a fixed instruction block
(`forgetted/checkpoint.py:41-52`). The adapters hold only process state: saved
method references, the window start as an epoch float, the lease table.

Scope is a filesystem path for the guard and one `user_id` string for the mem0
sweep, defaulting to `"default"` (`forgetted/adapters/mem0.py:62-64`). A row
written under another user id, or with an agent or run id alone, is outside
what `cleanup` lists. Nothing carries a validity time, a status or a
provenance field.

## 6. Retrieval Mechanics

None. forgetted never filters, ranks or rewrites what the agent reads, and the
README presents that as the design: the agent keeps full context and loses
only the ability to add to it. The package performs two reads of its own:
`load_checkpoint`, and the mem0 `get_all` inside the sweep.

## 7. Write Mechanics

Suppression happens on the hot path and costs a path resolution per `open`
call in write mode. Writes return success-shaped values: a buffer that accepts
bytes, a pathlib return of `len(data)`, a mem0 result with empty `results`
(`forgetted/guard.py:54-69`, `:198-200`). An agent is not told its write was
dropped beyond the `blocked_by` key on mem0 results.

What the window covers is narrower than "writes". The guard intercepts opens
in write modes and two pathlib helpers. It does not touch `os.remove`,
`Path.unlink` or `os.rename`, and the mem0 adapter replaces `add` and `update`
only (`forgetted/guard.py:112-118`, `forgetted/adapters/mem0.py:93-95`). A
deletion made inside a window therefore persists after it, and so does a
rename into `memory/`, which the suite pins as a known bypass
(`tests/test_adversarial.py:108-117`). Since that bypass and the `os.open` one
(`:67-75`) are both outside the guard, a host whose memory writes go to a
temporary file and are then renamed into place is not covered.

The sweep is coarse in both directions. It deletes every row of the configured
user created since the window opened, including rows another process wrote
for that user in the same interval (`forgetted/adapters/mem0.py:130-134`).
`delete_session_log` moves the whole session file, so a window opened
mid-conversation also takes the turns before it.

### Operational cost

No model is called and nothing runs in the background. The sweep is one
`get_all` and one `delete` per matching row, at window close. Nothing is
injected into the prompt; the checkpoint text reaches the model only if the
host passes on what `load_checkpoint` returns.

## 8. Agent Integration

forgetted is host-side plumbing. The agent holds no tool from it. The host
detects a trigger, wraps the conversation in `ForgetSession`, and calls
`load_checkpoint` at the start of the next session. `cleaner.py`'s docstring
names `~/.openclaw/agents/` as the example log directory
(`forgetted/cleaner.py:30`), and the README's mem0, CrewAI and Hindsight
examples are the integrations it ships.

The trigger list is a substring test, so it fires on text that contains a
phrase without meaning it: *"don't forget this"* contains `forget this`
(`forgetted/trigger.py:12`, `:34-35`). The false-positive tests cover
"don't forget to", "forget about it" and five others, not that phrasing
(`tests/test_adversarial.py:145-173`). A false positive here discards what the
user asked to keep.

## 9. Reliability, Safety, and Trust

The project's own scope statement is the right lens: a convenience layer for
agent-controlled persistence, with provider logs, network telemetry and
forensics out of scope (`README.md:246-252`). Within that scope:

- **Restoration is careful.** Pathlib helpers restore only when the last guard
  stops, native flags restore the value seen when the first owner entered,
  and adapter failures are isolated in all three phases
  (`forgetted/guard.py:123-138`, `forgetted/adapters/native.py:50-60`,
  `forgetted/session.py:110-114`, `:139-151`). An out-of-order stop of two
  overlapping sessions still restores the real `open` under the inner window,
  and the suite records it as an `xfail` (`tests/test_adversarial.py:296-316`).
- **The checkpoint can vanish silently.** It is written with
  `Path.write_text` into `memory/` (`forgetted/checkpoint.py:54`). If another
  window on the same workspace is already open, the guarded helper swallows
  it, and `create_checkpoint` logs that it was saved.
- **"Deleted" means moved.** The session log's content stays on disk in the OS
  trash or beside the original as `.jsonl.deleted`, which the module docstring
  states (`forgetted/cleaner.py:7-9`).
- **Documentation disagrees with the code in three places.** `SECURITY.md:10`
  and `CLAUDE.md:49` list `Path.write_text` and `Path.write_bytes` as
  unblocked, and the package docstring says the Hindsight adapter flips
  `retain_suspended` (`forgetted/adapters/__init__.py:7`). The guard has
  covered the pathlib helpers since `dfdb388`, and the adapter uses
  `suspend_retains()`.
- **No content memory.** Nothing records what was said off the record, so a
  later session that hears the same fact stores it normally. That is the
  rejected-value case the [tombstone pattern](../../patterns/rejected-value-tombstone/)
  exists for, and it is deliberately absent here: recording the value would
  defeat the purpose.

## 10. Tests, Evals, and Benchmarks

116 test functions across four files, read and not run. The file tests use a
real scratch directory at `/tmp/incognito-test/scratch`, deleted and recreated
around each case. The mem0 tests use `MagicMock`, the CrewAI tests a namespace
with a `read_only` attribute, and one Hindsight case skips unless
`hindsight_client` is installed (`tests/test_adapters.py:320-329`). No real
mem0 is exercised. No benchmark is claimed.

The adversarial suite is the useful part. It asserts three bypasses as
passing cases, `os.open`, a subprocess and a rename into `memory/`, and
asserts that `shutil.copy` is blocked and then raises on its `chmod`
(`tests/test_adversarial.py:67-128`). A regression that closed one would fail
the suite, which makes the limits checkable rather than prose.

**`negative_eval` is carried on the checkpoint.** `test_double_checkpoint_overwrites`
writes "first", then "second", loads, and asserts the result contains
"second" and not "first" (`tests/test_adversarial.py:197-202`). That is a
must-not case on a populated read, and the read is the one cross-session path
the package owns. The window's own tests do not qualify: they assert a file is
absent (`tests/test_session.py:87-93`) or that mem0's `delete` was called with
exactly the new ids (`tests/test_adapters.py:143-162`). Those are a file on
disk and a delete call, not a retrieval result.

**Withheld, with the near-misses.** `tombstone`: the mem0 sweep is keyed on
creation time, not on the value, so the same text written after the window is
admitted. `scope_enforced`: `user_id` filters the sweep's `get_all`, a delete
path, and the guard's workspace is a path boundary, not a key on a read.
`audit_log`: `blocked_count` is a counter and the logger is the only record.
`human_review`: a person's trigger phrase opens the window, but no memory waits
in a state for anyone. `trust_state` and `bitemporal`: no status or validity
field exists.

Tests a reader would want: a window over a host that writes through a
temporary file and a rename; a mem0 sweep with a concurrent writer for the
same user; a checkpoint written while another window is open; and the
trigger against "don't forget this".

## 11. For Your Own Build

### Steal

- **Use the framework's own read-only switch before patching it,** and refuse
  at construction when the switch is missing, so an unsupported version fails
  loudly instead of silently writing.
- **Restore the prior value, not the default,** and count owners so nested
  windows on one target restore once.
- **Re-enable before you sweep,** so cleanup can call the real delete.
- **Pin your bypasses as passing tests.** A known gap asserted in the suite
  cannot be quietly forgotten or quietly fixed.

### Avoid

- **Suppression keyed only on time.** If "forget this" must survive the next
  extraction, record a fingerprint of what was refused; a window cannot.
- **A sweep by creation time over a shared key.** It deletes other writers'
  rows from the same interval. Mark the window's own writes instead.
- **Substring triggers for an action that discards data.** Match whole
  commands, or confirm before opening the window.
- **Success-shaped returns for dropped writes** where the caller may rely on
  the result; the agent believes a memory exists that does not.

### Fit

This suits one developer running one agent process over a file-based memory
workspace, perhaps with mem0 or CrewAI, who wants an off-the-record switch
for a conversation and accepts a best-effort guarantee. It does not suit
anyone who needs the window to hold against a determined writer, multi-tenant
deployments, hosts that write memory through temporary files or
subprocesses, or anyone who needs a refused fact to stay refused after the
window closes.

## 12. Open Questions

- Is the canonical repository `roli-lpci/forgetted` or
  `hermes-labs-ai/forgetted`? `pyproject.toml`, `CITATION.cff` and the README
  name the second, and commits dated 23 April 2026 describe a transfer.
- Against a hosted mem0 `MemoryClient`, is `created_at` stamped by the
  server's clock? The sweep compares it with the local `time.time()`.
- Does any shipped host integration call `load_checkpoint`, or is resumption
  left to each adopter?
- Should the trigger list move to whole-message matching?

## Appendix: File Index

- **Guard:** `forgetted/guard.py` (`ForgetGuard`, `_patched_open`,
  `_is_protected`, `_guarded_path_write_text`, `_guarded_path_write_bytes`).
- **Orchestrator:** `forgetted/session.py` (`ForgetSession`).
- **Adapters:** `forgetted/adapters/base.py`, `file_write.py`, `mem0.py`,
  `native.py`.
- **Checkpoint and cleanup:** `forgetted/checkpoint.py`,
  `forgetted/cleaner.py`.
- **Trigger:** `forgetted/trigger.py`.
- **Tests:** `tests/test_forgetted.py`, `tests/test_session.py`,
  `tests/test_adapters.py`, `tests/test_adversarial.py`.
- **Contracts in prose:** `README.md`, `INTENT.md`, `SECURITY.md`,
  `CHANGELOG.md`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E 'load_checkpoint|is_forget_trigger|find_session_log' -- . ':!tests'` — definitions, exports, `INTENT.md`, and one call of `find_session_log` at `forgetted/session.py:155`; no call of the other two.
- `git grep -n -E '(builtins|Path|os|io|shutil)\.[a-z_]+ = ' -- forgetted` — `guard.py:112`, `:117-118`, `:128`, `:133-134` only; nothing patches deletion or rename.
- `git grep -n -E 'self\._memory\.[a-z_]+ = ' -- forgetted` — `add` and `update` at `mem0.py:93-95` and their restores; no `delete` patch.
- `git grep -n -i -E 'audit|ledger|journal' -- forgetted` — no match; control `git grep -c -E 'write_text' -- forgetted` matches 6.
- `git grep -n -i -E 'sha256|hashlib|fingerprint' -- forgetted` — no match.
- `git grep -n -i -E 'status|verified|pending|candidate' -- forgetted` — two comments (`checkpoint.py:28`, `guard.py:197`); no state field.
- `git grep -n -i -E 'search|embedding|vector|rank' -- forgetted` — docstrings and the mode regex only; no retrieval code.

## History

**2026-12-15** — [`77a4430de6ba5feebb9fb2c58d1996d4969b34d1`](https://github.com/roli-lpci/forgetted/commit/77a4430de6ba5feebb9fb2c58d1996d4969b34d1) — first report, at a dependabot `setuptools` bump dated 16 November 2026, version 0.3.0 with the Hindsight fix unreleased. One mark, `negative_eval`, on the checkpoint's read path ([section 10](#10-tests-evals-and-benchmarks)). Screened before reading: no auto-run surface, no build-time execution, nothing inside the cooldown, and `pyproject.toml` as the one unpinned surface. Read with `git grep` and `sed`; nothing installed, built or run.
