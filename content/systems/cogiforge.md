---
title: "Cogiforge"
eyebrow: "A vault template whose commit hook asks each memory line for its source"
description: "An Obsidian vault template whose three memory files load into every coding-agent session, and whose pre-commit hook checks each line's quote against its source."
root: ../..
page_kind: system
source_name: "Arthuro0103/cogiforge"
source_url: https://github.com/Arthuro0103/cogiforge
archive_name: "Arthuro0103--cogiforge"
revision: 0ebfd76d5cbc9594ad3034a2ee1937449e5540b7
revision_url: https://github.com/Arthuro0103/cogiforge/commit/0ebfd76d5cbc9594ad3034a2ee1937449e5540b7
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with plugin/.claude-plugin/plugin.json; no rider"
size: "11,116 lines of stdlib Python outside the tests: core/ (3,730, of which core/memory.py is 967) and tools/ (7,386), plus 18 Markdown skills under .claude/skills and a vault template"
activity: "287 commits on main from 3 October to 13 December 2026, all by one author; tags up to v0.1.4, plugin version 0.1.5"
tests: "1,397 pytest functions in 55 files under tests/ and tools/, and tests/mutate.py, a mutation harness over 32 pieces that the CI workflow runs in 8 shards"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "vault search, tools/ask.py, which cf-ask reads from; not the three memory files every session loads | tools/test_ask.py:165-170, tools/ask.py:128-142, :63-69 | load skips any path with a dot-prefixed part and strip_frontmatter drops YAML; the case seeds two real notes, .trash/old.md and a note whose only match is a frontmatter value, asserts both searches return nothing and that the same note's visible heading is returned, and tests/mutate.py:354-355 carries the two mutants that remove each exclusion | tools/test_ask.py::test_hidden_folders_and_frontmatter_are_not_indexed"
stack_storage: "files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "One dated line per fact about the user, in the user's quoted words, with the vault file it was said in: profile, patterns and decisions; plus agent-written diary entries, session briefings and proposals in observations.md"
  storage: "Markdown files in a git repository: vault/memory/profile.md, patterns.md and decisions.md, memory/archive/ for cooled lines, memory/diary, memory/briefings and observations.md; per person under vault/people/handle/memory in team mode"
  retrieval: "The three files are imported whole into every session by @ lines in CLAUDE.md; cf-open-session reads the three newest diary files and a briefing; tools/ask.py ranks heading chunks of every vault Markdown file by in-process BM25"
  write: "The agent proposes in observations.md and appends a line to a loaded file after the user's yes in the chat; a pre-commit hook judges shape, date, quoted source and hidden characters"
  update_delete: "No delete path in code; a person edits the file. superseded_by and stale_after fields are written by hand, reported by tools/stale.py, and cool.py --apply moves superseded and older lines word for word to an archive with one pointer line"
  scoping: "One vault per git repository. Team mode gives each person a folder whose memory their own CLAUDE.local.md imports; the hook blocks a member's commit into another person's folder; search reads every folder"
  integration: "Claude Code CLAUDE.md imports and 18 skills; AGENTS.md for Codex, Cursor and others; a two-skill Claude Code plugin that clones the template at a pinned commit"
  background: "None; cool.py, stale.py and recall.py run by hand or from a skill"
  trust: "Provenance is a quoted phrase checked against a committed vault file at commit time; a chat source is a warning by default; proposals sit in a file no import loads; no state field on a memory line"
  strengths: "A source check that reads HEAD and the index rather than the disk and refuses a source born in the same commit; an allow-list of characters in memory files; superseded lines leave the loaded file first; NOT_VERIFIED as a verdict; a mutation harness behind the checks"
  risks: "The session loads the working tree and the hook judges commits, so an uncommitted line is obeyed ungated; chat-sourced lines pass by default; agent-written diary and briefings get no source check; the vault search reads the private folders the deny rule protects"
---

## 1. Executive Summary

Cogiforge is an Obsidian vault template for Claude Code, Codex and Cursor.
Its memory is three Markdown files, profile, patterns and decisions, that
`CLAUDE.md` imports into every session, and a pre-commit hook that checks each
line. The notable part is the hook: a line must be a dated verbatim quote,
and when it names a vault file, the whole phrase must be in that file as
committed in `HEAD`. The weakness is where the check sits. A session loads
the files from disk, so a line the agent has written and not committed is
obeyed without passing the gate.

The rest of the template is skills and stdlib scripts around the vault: a
proposal file the agent writes, a staleness report, a tool that moves older
or superseded lines to an archive, a BM25 search over every note, and a
recall check that asks a model questions the memory should and should not
answer. Nothing runs in the background and nothing needs an API key. The
design rests on one rule, stated in `CLAUDE.md:12`: nothing about the user
is written that the user did not say.

## 2. Mental Model

A memory is a sentence the user said, with the day and the place. Each line
has the form `YYYY-MM-DD | "verbatim phrase" | where`, with two optional
fields, `stale_after:` and `superseded_by:`, both dates
(`core/memory.py:30-34`, `:191`). Nothing is extracted, summarised or
scored. The agent never paraphrases into these files by design; its own
reading goes into `vault/memory/observations.md`, whose header says nothing
in it *"is obeyed as a fact"* (`vault/memory/observations.md:8-10`).

**How a line becomes a belief.** The agent notices a habit, a repeated
correction or a missing skill and appends a proposal to `observations.md`
(`.claude/skills/cf-task-observer/SKILL.md:16-17`). The user answers in the
chat. On a yes, the agent itself appends the line to `profile.md`,
`patterns.md` or `decisions.md` (`.claude/skills/cf-onboard/SKILL.md:75`).
From then on every session imports it (`CLAUDE.md:25-27`). The yes is a
conversational turn, not a state anything records.

**How a line stops being one.** By hand. A person or the agent adds
`superseded_by:` or `stale_after:` to the line; `tools/stale.py` reports it
together with three derived signals, a cited path that is gone, moved, or has
changed in at least three commits since the entry date
(`tools/stale.py:156-160`). Only `tools/cool.py --apply` takes a line out of
what loads: superseded lines move first, then all but the newest `--keep`,
word for word, to `memory/archive/<file>.md`, leaving one pointer line
(`tools/cool.py:46-57`, `:107-117`). Until it runs, a superseded line is
still imported and still obeyed, which the stale report says in its own
words.

A declined proposal has a field and no reader. The observer skill writes
`**State:** open` on each proposal, says only the user changes it to
`adopted` or `declined`, and asks the model not to propose a declined thing
again without a new count (`.claude/skills/cf-task-observer/SKILL.md:64`,
`:77-78`). No script reads that field.

```mermaid
%% caption: A belief line is appended by the agent after a yes in chat, imported by every later session from disk, and checked against the committed source only when a commit runs the memory hook
flowchart TD
    A["Agent sees a habit or<br/>a repeated correction"] --> B["observations.md<br/>proposal, never imported"]
    B --> C{"User answers<br/>in the chat"}
    C -->|"no"| D["State: declined<br/>prose only, no reader"]
    C -->|"yes"| E["Agent appends date,<br/>quote and where to<br/>profile, patterns<br/>or decisions"]
    E --> F["File on disk<br/>imported by CLAUDE.md"]
    F --> G["Every later session<br/>obeys the line,<br/>committed or not"]
    E --> H["git commit runs<br/>core/memory.py<br/>on the index"]
    H --> I{"where names a<br/>vault file in HEAD?"}
    I -->|"yes"| J["Whole phrase must be<br/>in the HEAD blob,<br/>else commit blocked"]
    I -->|"chat, or born<br/>in this commit"| K["NOT_VERIFIED<br/>warning only<br/>by default"]
    J --> L["Committed line"]
    K --> L
    L --> M["cool.py --apply moves<br/>superseded and older<br/>lines to the archive"]
    M --> N["Pointer line stays;<br/>archive loads only<br/>when followed"]
```

## 3. Architecture

The repository is the product. A user clones it, or the Claude Code plugin
clones it at a pinned commit, and works inside `vault/` with Obsidian open on
the same folder (`README.md`, section *Install as a Claude Code plugin*).
`core/` holds seven checkers the pre-commit hook calls in sequence: links,
personal data, team roles, sync conflicts, note targets, context budget and
memory (`.githooks/pre-commit:24`, `:80`). `tools/` holds the scripts the
skills call. `install.sh` sets `core.hooksPath` to `.githooks`, which is
local git configuration, so a fresh clone has no gate until it runs.

There is no server, database, index file or daemon. `tools/ask.py` rebuilds
its BM25 index in memory on every query from the Markdown on disk
(`tools/ask.py:128-163`). Logs are two JSONL files the scripts append to:
`vault/memory/ask-log.jsonl`, the notes an answer cited
(`tools/ask.py:213-219`), and `vault/memory/recall-history.jsonl`, one line
per recall run (`tools/recall.py:353`).

### Deployment and ergonomics

Python 3.10 or later, git and a coding agent; Obsidian is the viewer, and
the TaskNotes plugin is needed for tasks. No API key, no network for
anything but the optional citation checker. The store is plain Markdown and
repairable by hand, which is the intended way to correct it. The hook is
the operator's one moving part, and it is bypassed by `--no-verify`, which
rule 6 forbids and `core/memory.py:11-13` says the hook cannot stop.
`core/budget.py:28` sets a 32,000-byte ceiling on what a session loads
before any work, enforced only when a commit grows a loaded file.

## 4. Essential Implementation Paths

- **Capture.** No code captures. `cf-task-observer` appends proposals as
  `## YYYY-MM-DD` blocks to `observations.md`
  (`.claude/skills/cf-task-observer/SKILL.md:58-65`); `cf-onboard` shows
  candidate profile lines and appends the approved ones
  (`.claude/skills/cf-onboard/SKILL.md:69-76`); `cf-close-session` writes a
  diary file, a briefing and pain quotes under `vault/memory/`
  (`.claude/skills/cf-close-session/SKILL.md`, steps 2 to 4).
- **Admission.** `.githooks/pre-commit:80` runs
  `core/memory.py --staged`, and any exit other than 0 blocks.
  `judge_memory` checks every line after the `Format of each line:` marker
  (`core/memory.py:580-621`); `judge_source` reads the cited file from
  `HEAD`, refuses a source inside a memory folder or outside the vault, and
  returns NOT_VERIFIED for a source that is not a file or is new in this
  commit (`core/memory.py:488-562`).
- **Which files are judged.** `entries_rel` takes `.md` files directly under
  `memory/` or `people/<handle>/memory/`, except `observations.md`
  (`core/memory.py:262-266`). Everything else under a memory folder, diary
  and briefings included, gets only the hidden-character and reach checks
  (`core/memory.py:269-271`).
- **Retrieval.** The `@` import lines in `CLAUDE.md:25-27`; the
  `ls -t` reads in `.claude/skills/cf-open-session/SKILL.md:51-55`;
  `tools/ask.py` `load`, `chunk_note` and `rank`
  (`tools/ask.py:96-163`).
- **Correction and forgetting.** `tools/stale.py` `scan`
  (`tools/stale.py:117-175`) and `tools/cool.py` `choose` and the apply
  branch (`tools/cool.py:52-57`, `:107-117`). No code deletes a memory line.
- **Measurement.** `tools/recall.py` `static` and `grade`
  (`tools/recall.py:176`, `:211`); `tools/repeat.py`, which matches each
  dated line of `observations.md` against older memory lines to find a
  correction the user had to give twice (`tools/repeat.py:7-17`).
- **Tests.** `tests/test_memory.py` (1,420 lines), `tools/test_cool.py`,
  `tools/test_stale.py`, `tools/test_recall.py`, `tools/test_ask.py`, and
  `tests/mutate.py`.

## 5. Memory Data Model

```text
vault/memory/profile.md | patterns.md | decisions.md     imported every session
  header ... "Format of each line:" marker
  YYYY-MM-DD | "verbatim phrase" | where [| stale_after: D] [| superseded_by: D]
  - [[memory/archive/<stem>|N older entries, moved word for word on D]]   (cool.py pointer)
vault/memory/archive/<stem>.md                          cooled lines, on demand
vault/memory/observations.md                            agent proposals, never imported
vault/memory/diary/, briefings/, ideas/_pains.md        agent-written session records
vault/people/<handle>/memory/                           team mode, same grammar
```

The entry date is the day the phrase was said, typed by the writer and
refused only if it is not a real date or is after tomorrow
(`core/memory.py:608-612`). The record time is the git commit. `stale_after`
is a hand-set expiry and `superseded_by` the day a replacement was decided;
neither names when the fact became true, and no other code reads them than
`stale.py` and `cool.py`. `parse_entry` reads a line in linear time and
accepts a final field only when it is one of the two keys
(`core/memory.py:141-167`, `:597-602`).

Scope is a folder. Team mode puts each person's memory under
`vault/people/<handle>/memory/`, and each person imports their own files
from an unversioned `CLAUDE.local.md` (`CLAUDE.md:29-30`). `core/people.py`
blocks a member's commit into another person's folder, a write rule
enforced by a local hook (`core/people.py:15-22`, `:98-106`). Nothing on a
memory line names its owner.

## 6. Retrieval Mechanics

**The loaded memory is the whole file.** Claude Code follows the three `@`
lines and puts every line of the three files into context at session start.
There is no ranking, filter or recency cut; what loads is decided earlier,
by what `cool.py` has moved out. `core/budget.py` counts those bytes plus
every skill description against the 32,000-byte ceiling, and
`tools/recall.py --static` reports a fact as `loaded`, `archived` with the
pointer, or `MISSING` (`tools/recall.py:21-31`).

**The session-start reading is a directory listing.** `cf-open-session`
opens the three newest diary files and the newest briefing that mentions the
project, by `ls -t` (`.claude/skills/cf-open-session/SKILL.md:51-55`).
Those files are agent-written records, not user quotes, and they reach the
next session's opening summary.

**Search reads the whole vault.** `tools/ask.py search` splits every `.md`
under the vault by H1 to H3 headings into chunks of at most about 1,200
characters, weights the heading path double, and ranks by BM25 with
`k1=1.5, b=0.75` (`tools/ask.py:42`, `:96-163`). Its one exclusion is any
path with a dot-prefixed component, and YAML frontmatter is stripped
(`tools/ask.py:134`, `:63-69`). `observations.md`, the archive, the diary,
every person's folder and `people/*/private/` are all indexed. `cite`
checks that each `[[path#Heading]]` an answer cites exists, not that it
supports the claim (`tools/ask.py:222-260`).

## 7. Write Mechanics

Writes happen in the conversation, by the agent's file tools, synchronously.
The skills say the agent proposes and the user decides; the code checks the
result at commit. The lag before a line is retrievable is the next session,
committed or not, since the import reads the file on disk. No background pass
rewrites anything. `cool.py` rewrites one memory file and appends to its
archive when someone runs it with `--apply`, and it moves lines without
editing them (`tools/cool.py:107-117`, `tools/test_cool.py:88`).

**What the hook refuses.** It blocks a line that is not an entry after the
marker, and a date that is not real or is in the future. It blocks a named
vault source whose committed text lacks the whole phrase, or that sits
inside a memory folder (*"a memory cannot vouch for a memory"*,
`core/memory.py:522`, `:560`), crosses a symlink or is deleted in the same
commit. In a memory file it blocks any character outside an allow-list
(`core/memory.py:19-24`). With
`--staged`, the memory file is read from the index and the source from
`HEAD`, so editing the source on disk after committing it does not help
(`tests/test_memory.py:415-431`).

**What it lets through.** A `where` that is not a file, such as `chat`,
is NOT_VERIFIED and exits 0 under the shipped `memory-source: warn`
(`vault/gate.txt:26`, `tests/test_memory.py:140-143`). A URL or shell
command in a memory line is a warning under `memory-reach: warn`
(`vault/gate.txt:27`). The docstring states the larger limit: the check
proves the words are in a file, not who said them, and a source committed
earlier in the same session counts (`core/memory.py:13-16`).

### Operational cost

Nothing on the write path calls a model. The per-session cost is the three
files plus `CLAUDE.md`, `vault/CLAUDE.md` and the skill descriptions;
`core/budget.py:28` comments that the empty skeleton loads 17.9 KB, 7.2 KB
of it skill descriptions. Because the memory sits in the imported prefix,
every new line changes the prompt prefix of the next session, not of the
current one. `recall.py --run` is the only model call, with a 600-second
limit, and only when a person runs it.

## 8. Agent Integration

Claude Code gets everything through `CLAUDE.md` and `.claude/skills`; other
agents are told by `AGENTS.md` to read the same files. The plugin installs
two skills that clone the template at a pinned commit and check the hash,
or put the hook on an existing vault (`README.md`, *Why the plugin installs
only two skills*). The model's agency over memory is total at the file
level: the skills tell it when to propose and when to append, and nothing
but the commit hook checks what it did.

`tools/compactions.py` prints the compaction summaries of the current
Claude Code transcript, read-only, and `cf-close-session` reads them before
writing the day's briefing, as data and not as quotes
(`.claude/skills/cf-close-session/SKILL.md`, step 1). `AGENTS.md:74` gives
the consultation log command as `cite <answer.md> --log "<question>"`,
while `--log` is a flag that takes no value
(`tools/ask.py:275`), so an agent that follows the table gets an argparse
usage error and no log line.

## 9. Reliability, Safety, and Trust

**The gate guards the commit and the session reads the disk.** The hook runs
on `git commit` (`.githooks/pre-commit:80`); the import in `CLAUDE.md:25-27`
reads whatever the file holds. A line the agent appends and the user never
commits loads into every later session with no shape, source or
hidden-character check. A recorded search finds no session-start hook in
the tree. `python3 core/memory.py` without `--staged` checks the disk, and
no skill runs it at session start.

**The default write path is the unverified one.** Most yeses are said in
the chat, and a line sourced `chat` is a NOT_VERIFIED warning that commits.
`cf-onboard` shows its candidate lines with the block name in the `where`
position (`.claude/skills/cf-onboard/SKILL.md:72`), which is not a file
either. The strong check, the whole phrase in a committed vault file,
applies when the user's words already live in a vault note, an imported
chat export for example.

**The search reads what the deny rule protects.** `vault/private.txt`
becomes `Read(/vault/people/*/private/**)` in `.claude/settings.json:4`,
and `.gitignore:22` keeps the folder out of git. `tools/ask.py` indexes it
anyway, skipping only dot-prefixed paths (`tools/ask.py:134`), and
`cf-ask` runs that search through Bash and quotes the chunks.
`docs/PRIVATE.md:39` says the rule does not stop *"a script that opens
files itself"*; the script here is the template's own.

**Proposals and agent records are answerable as notes.** `observations.md`
is excluded from the entry check by name and from the import, but `ask.py`
indexes it, so a proposal the user declined can come back as a cited
passage. Diary and briefings, which `cf-open-session` reads first, are
agent prose with only the hidden-character and reach checks
(`core/memory.py:269-271`).

**Two formats for one file.** The header of `observations.md` declares
pipe-separated dated lines (`vault/memory/observations.md:12`), the
observer skill writes `## YYYY-MM-DD` blocks of bullets, and
`tools/repeat.py` reads only lines that begin with a date
(`tools/repeat.py:37`). Proposals in the skill's format are invisible to
the repeated-correction report, which then prints NOT_VERIFIED rather than
a clean result.

**What holds.** Hidden text is refused in every file an agent loads, with an
allow-list inside memory folders, so a pasted zero-width instruction does
not commit. The source check cannot be satisfied by a file born in the same
commit, and NOT_VERIFIED is never printed as OK. A memory line that is
wrong stays in git history after a correction, which is the audit trail
this design has. No SECURITY.md is in the tree.

## 10. Tests, Evals, and Benchmarks

The suite is large and aimed at the checkers: 1,397 pytest functions, of
which `tests/test_memory.py` exercises the admission rules from both sides,
including a forged source committed with the line and a source edited on
disk after commit (`tests/test_memory.py:415-431`). `tests/mutate.py`
injects one fault per guarded line, across 32 pieces, and demands a red
suite; the CI workflow runs it in 8 shards, on the pieces a push changes and
on every piece each Monday (`.github/workflows/prova.yml:163`,
`tests/mutate.py:23-25`). I did not run either.

**The negative retrieval case is on the vault search.**
`test_hidden_folders_and_frontmatter_are_not_indexed` seeds two notes, a
trashed note under `.trash/` and a note whose only match is a frontmatter
value, asserts both searches return nothing, and asserts the same note's
visible heading is returned, so an empty retriever fails it
(`tools/test_ask.py:165-170`). Two mutants remove each exclusion
(`tests/mutate.py:354-355`). It covers the search path, not the three
imported files.

**The recall check is a tool, not a result.** `tools/recall.py` grades a
model's answers against a user-written bank with recall items, a
positive control that proves the memory loaded, and a negative control whose
only right answer is "I don't know" (`tools/recall.py:12-20`). Only
`vault/memory/recall.example.json` is committed. No run, no benchmark result
and no paper are in the tree; `tools/bench.py` times the tools on a
synthetic vault.

Missing tests: none loads a session from an uncommitted memory file, none
asserts that `ask.py` omits `people/*/private/`, and none feeds
`repeat.py` the observer skill's block format.

## 11. For Your Own Build

### Steal

- **Make every user-model line a quote with a place.** Date, verbatim
  phrase, file; the paraphrase goes in a separate file nothing imports.
- **Check the quote against the committed source, not the disk,** and
  refuse a source born in the same commit as the line that cites it.
- **Refuse a memory as the source of a memory,** so a summary cannot vouch
  for itself.
- **Use an allow-list of characters in files every session obeys.** A deny
  list of invisible characters always misses one.
- **Move a superseded line out of what loads, first,** whatever its age; a
  line marked obsolete that still loads is still obeyed.
- **Pair a recall check with a positive and a negative control,** so a run
  that never read the memory cannot score.

### Avoid

- **A gate on commit for a file the agent loads from disk.** Run the same
  check where the file is read, or load only committed content.
- **A strict check that the common case skips.** If most sources are the
  chat, a warning-by-default on `chat` is the system's real policy.
- **A search with its own idea of what is private.** Derive the exclusions
  from the same list the permission rules come from.

### Fit

This suits one person, or a small team that trusts each other, who already
keeps a vault and wants the agent to remember what they said in their words
and nothing it inferred. The memory is small by construction, capped by a
byte budget, and corrected by hand. It does not suit anyone who needs the
agent to learn from observation, because the design refuses that, or
anyone who needs the provenance check to hold against the agent itself:
the threat model says it guards against careless copying, not against a
writer with a shell.

## 12. Open Questions

- Should a session-start hook run `core/memory.py` on the disk, so the
  gate covers what is loaded and not only what is committed?
- Does `cf-onboard` mean to drop the fourth field, *"my reading"*, before it
  appends a line? The hook refuses any final field other than the two keys,
  so a line saved as shown blocks the next commit.
- Is `ask.py` meant to index `people/*/private/` and `observations.md`?
- Which format is `observations.md`: the header's pipe lines or the
  observer skill's blocks?

## Appendix: File Index

- **Storage and grammar:** `vault/memory/*.md`,
  `vault/people/_template/memory/`, `vault/gate.txt`, `core/memory.py`
  (`parse_entry`, `FIELD_KEYS`, `POINTER`, `entries_rel`,
  `memory_tree_rel`).
- **Admission:** `.githooks/pre-commit`, `core/memory.py`
  (`judge_memory`, `judge_source`, `judge_hidden`), `core/quote.py`,
  `core/budget.py`, `core/people.py`.
- **Retrieval and context:** `CLAUDE.md`, `AGENTS.md`, `tools/ask.py`,
  `.claude/skills/cf-open-session/SKILL.md`,
  `.claude/skills/cf-ask/SKILL.md`.
- **Correction:** `tools/stale.py`, `tools/cool.py`, `tools/repeat.py`.
- **Write prompts:** `.claude/skills/cf-onboard/SKILL.md`,
  `.claude/skills/cf-task-observer/SKILL.md`,
  `.claude/skills/cf-close-session/SKILL.md`.
- **Privacy:** `vault/private.txt`, `core/private.py`, `docs/PRIVATE.md`,
  `.claude/settings.json`.
- **Tests and evals:** `tests/test_memory.py`, `tools/test_ask.py`,
  `tools/test_cool.py`, `tools/test_stale.py`, `tools/recall.py`,
  `tests/mutate.py`, `.github/workflows/prova.yml`.

### Recorded searches

Run with `git grep` from the root of the checkout at the pinned revision.
Each pattern was paired with a search it ought to match.

- `git grep -n -E 'SessionStart|PreToolUse|UserPromptSubmit|"hooks"'` — only `.git/hooks` paths in `tests/test_adopt.py`, `tests/mutate.py` and `tools/adopt.py`; no agent hook configuration. Control: `git grep -c 'core/memory.py' -- .githooks/pre-commit` — 2.
- `git grep -n -i -E 'tombstone|rejected_value'` — no match. Control: `git grep -c -i 'superseded_by' -- tools/cool.py` — 3.
- `git grep -n -i -E 'valid_from|valid_to|valid_at|valid_time'` — no match.
- `git grep -n -i -E 'declined|adopted' -- '*.py'` — only the `adopted` helper in `tests/test_baseline.py`; no reader of the observation State field.
- `git grep -n -i 'private' -- tools/ask.py` — the docstring at line 27 only; no exclusion of `people/*/private/`.
- `git grep -n -F 'open("a"' -- '*.py'` — `tools/ask.py:218` (ask-log), `tools/recall.py:353` (recall history), `tools/bench.py:120` and a test; no append-only record of memory mutations.
- `git grep -n -E 'unlink|rmtree|os\.remove' -- core/memory.py tools/cool.py tools/stale.py` — no match. Control: `git grep -c -E 'write_text' -- tools/cool.py` — 2.
- `git grep -n -i -E 'longmemeval|locomo|benchmark'` — no match; `git ls-files | grep -i -E 'bench'` — `tools/bench.py`, `tools/test_bench.py`, a skill and an SVG, timing only.
- `git ls-files | grep -i -E 'security'` — no match. Control: `git ls-files | grep -c -i -E 'test'` — 63.

## History

**2026-12-15** — [`0ebfd76d5cbc9594ad3034a2ee1937449e5540b7`](https://github.com/Arthuro0103/cogiforge/commit/0ebfd76d5cbc9594ad3034a2ee1937449e5540b7) — first report, at 0ebfd76 (a fix to the compaction-summary reader, dated 13 December 2026). One mark, `negative_eval`, on the vault search ([section 10](#10-tests-evals-and-benchmarks)). Screened before reading: a Claude Code plugin manifest, `.claude/settings.json` with a read-deny rule only, a versioned pre-commit hook and a pytest `conftest.py`, none of it executed. Read with `git grep` and `sed`; nothing installed, built or run. The project was named scarbrain until 3 October 2026; neither name was in the atlas.
