---
title: "Claude Memory Kit"
eyebrow: "Dated Markdown the agent writes and a session-start hook injects"
description: "A Claude Code plugin keeping memory as dated Markdown in the user's repository, injected at session start, with rule promotion asked in conversation."
root: ../..
page_kind: system
source_name: "awrshift/agent-memory-kit"
source_url: https://github.com/awrshift/agent-memory-kit
archive_name: "awrshift--agent-memory-kit"
revision: 4484a85aa755ae6f3fd4bb228e7e308712cb8c0f
revision_url: https://github.com/awrshift/agent-memory-kit/commit/4484a85aa755ae6f3fd4bb228e7e308712cb8c0f
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with plugin.json; no rider"
size: "2,045 lines of Python and 226 lines of shell in the hooks, their library and one CI tool; the memory itself is prose: four skills, three templates and the injected working agreement. The repository is about 220 MB on disk, 209 MB of it git history of banner and diagram PNGs"
activity: "234 commits from 26 March to 4 December 2026, all but 3 dependabot commits by one author under two names; version 8.6.0, 43 tags"
tests: "70 unittest cases in 8 files under plugins/memory-kit/hooks/tests, run in CI through the exact hooks.json command strings; they cover the hooks, and no case exercises a memory write, which the agent performs"
capabilities: ""
stack_storage: "files"
stack_retrieval: ""
stack_source: "reviewed"
matrix:
  memory_unit: "A dated one-line entry in a hot-cache Markdown file; a per-session handoff note; a knowledge article with frontmatter; a Claude Code rule file. All four are plain Markdown in the user's repository"
  storage: ".claude/memory/MEMORY.md, context/handoffs/topic-date.md, knowledge/index.md and knowledge/concepts, .claude/rules; hook bookkeeping in .claude/state. MEMORY.md and handoffs are gitignored by default"
  retrieval: "None run by the kit: a SessionStart hook injects the working agreement, MEMORY.md whole up to 40,000 characters, the newest handoff by file mtime up to 6,000 and the knowledge index, in six parts under the host's per-hook cap. Articles and project folders are read by the agent on demand"
  write: "The agent writes with its own Edit tool during the session and in a close-session skill, under prose rules: dated lines freely, articles and rules after a yes in the chat. No kit code writes memory"
  update_delete: "The agent edits and deletes lines in place, merges repeated lines into a date range and prunes promoted lines; old handoffs are deleted by instruction. Nothing records a change, and the default gitignore keeps git from recording the hot cache and handoffs"
  scoping: "One store per repository folder. MEMORY.md, handoffs, articles and rules are shared across every client folder in it and injected in every session; projects/name holds per-client documents the agent is told to read when the client is named"
  integration: "Claude Code plugin only: four hooks in hooks.json (SessionStart in six parts, PreCompact, a PreToolUse secrets guard, SessionEnd) and four skills, two of them user-invoked only"
  background: "None. A manual /compact is blocked until MEMORY.md was written in the last two minutes and sits inside three caps; an automatic compaction is never blocked and leaves a marker the next session start turns into a save-now nudge"
  trust: "A prose rule that a stored external fact older than about seven days is a hypothesis; a status field on articles that no code reads; staleness shown from file mtime and paths in memory that no longer resolve"
  strengths: "Size caps on line count, bytes and longest line with the production failure that motivated each; injection split into parts so the hot cache actually reaches the model, with a CI canary; the handoff's opening section injected first when the note is over its cap; state writes refused through symlinks"
  risks: "Every approval is a request to the model; the record of the past is git while the default gitignore excludes the hot cache and handoffs; one client's preferences are injected into every other client's sessions; the newest handoff is chosen by mtime, not by its dated name; the session-start hook still imports two modules 8.6.0 deleted"
---

## 1. Executive Summary

Claude Memory Kit is a Claude Code plugin for one operator who works on
several clients from one folder. Memory is four kinds of Markdown file in the
user's repository, written by the agent with its ordinary file tools and
injected by a SessionStart hook. The notable engineering is in the transport:
three size caps on the hot cache, each motivated by a recorded failure, and an
injection split into six parts so the cache actually reaches the model past the
host's 10,000-character cap. The weakness is that everything the kit promises
about memory content, including *"nothing becomes a rule without your yes"*, is
an instruction to the model, which holds the same Edit tool either way.

The plugin is memory-only from version 8.6.0, released 4 December 2026, which
removed *"every other skill, hook, template and reference file"*
(`docs/CHANGELOG.md:9-17`). The 8.5.0 commits of 13 November 2026 had
positioned it as a multi-agent development kit. The repository's size is git history of banner and diagram
images, not code or data.

**Licence.** MIT in `LICENSE`, matching `plugin.json`, with no rider. Nothing
in the grant is withheld from the tree: the hooks are standard-library Python
and shell, and the tests that pin them are committed.

## 2. Mental Model

A memory is a line of text the agent decided to keep. Nothing extracts,
scores or classifies it. There are four layers, each with a different
promise about how a line becomes a belief (`plugins/memory-kit/context/identity.md:14-24`).

- **Hot cache.** `.claude/memory/MEMORY.md`: a current-state header of at most
  three lines, replaced at every close, then `[YYYY-MM-DD]`-prefixed one-liners.
  The agent writes these *"freely"* and says so (`identity.md:51-56`).
- **Handoff.** One note per closed session, `context/handoffs/<topic>-<date>.md`,
  from a five-section template whose last section is the opening note for the
  next session (`templates/HANDOFF-TEMPLATE.md:9-23`).
- **Knowledge article.** `knowledge/concepts/<topic>.md`, distilled from cache
  lines that recur on three or more distinct dates.
- **Rule.** `.claude/rules/<name>.md`, a mechanical always/never that Claude
  Code itself loads, optionally scoped by `paths:`.

The state machine is a promotion ladder with a person's verbal yes at its one
gate. At the close, the agent reads the dated lines, looks for the same
pattern on three dates, asks in the chat, and on a yes writes an article or a
rule and deletes the promoted lines (`skills/close-session/SKILL.md:33-47`).
Repetition makes a candidate, not a rule (`:78`). A line stops being a belief
when the agent edits or deletes it: in a merge (`[d1→d2]`, `:26-27`), in a
prune at a cap (`skills/memory-audit/SKILL.md:59-73`), or in a promotion. An
article's fact is replaced in place with a `[since YYYY-MM-DD]` tag and the old
line deleted, with *"no `## History` section"*
(`templates/workspace/knowledge-index.md:37`).

The kit treats a memory as current until its date makes it look old. The
working agreement tells the model that an external fact older than about seven
days *"is a hypothesis — re-check before acting on it"* (`identity.md:11-12`).
No code reads an entry's date. The hook flags the whole file as stale when its
mtime is five days old (`hooks/session-start.py:530-536`) and lists paths in
memory that no longer exist (`:312-341`).

```mermaid
%% caption: Claude Memory Kit's memory moves by the agent's own Edit tool; the one gate is a yes in the chat that nothing checks, and a prune leaves no record the default gitignore lets git keep
flowchart TD
  say["User talks; agent<br/>judges a fact<br/>worth keeping"]
  say --> line["Agent's own Edit:<br/>dated line in<br/>.claude/memory/MEMORY.md"]
  line --> close["close-session skill:<br/>same pattern on<br/>3+ dates?"]
  close --> ask{"Agent asks<br/>in the chat"}
  ask -->|"no"| keep["Line stays<br/>in the cache"]
  ask -->|"yes: prose,<br/>nothing checks it"| promo["Agent writes<br/>knowledge/concepts<br/>or .claude/rules"]
  promo --> prune["Promoted lines<br/>deleted, no receipt;<br/>cache gitignored"]
  close --> hand["Handoff:<br/>context/handoffs/<br/>topic-date.md"]
  prune ~~~ start
  hand --> start["Next SessionStart:<br/>session-start.py<br/>parts 1 to 6"]
  start --> inject["Identity, nudges,<br/>stats, MEMORY.md,<br/>newest handoff by mtime,<br/>knowledge index"]
  inject --> rules["Claude Code loads<br/>.claude/rules itself"]
```

## 3. Architecture

The kit is a Claude Code plugin marketplace with one plugin,
`plugins/memory-kit`. The plugin ships behaviour and the user's repository
holds state (`docs/ARCHITECTURE.md:14-17`). There is no server, database,
index or model call in the kit.

- **Hooks** (`hooks/hooks.json`): `session-start.py` six times in parallel
  with `--part 1` to `--part 6` (`:3-39`); `guard-secrets.py` on every Read,
  Edit, Write and Bash call, with `"onFailure": "block"` (`:40-51`);
  `pre-compact.sh` (`:53-62`); `session-end.sh` (`:64-74`).
- **Skills**: `close-session` and `memory-audit` are model-invocable;
  `setup` and `tour` carry `disable-model-invocation: true`.
- **Templates and reference**: the memory, handoff, rule and knowledge-index
  templates, a project README and backlog, and three reference documents.
- **State** under `.claude/state/`: a session counter, logs and the
  compaction marker, written only through `hooks/lib/statefs.py` and
  `hooks/lib/state.sh`, which refuse a symlinked `.claude`, state directory or
  entry and a state directory outside the project (`statefs.py:1-16`).

### Deployment and ergonomics

Nothing runs besides Claude Code and `python3`. No key is needed to store
anything. Install is three slash commands; `/memory-kit:setup` proposes the
scaffold and writes after the user agrees (`skills/setup/SKILL.md:18-41`). In
a folder that never ran setup, every hook writes nothing and the session-start
hook injects one pointer line (`hooks/session-start.py:191-204`,
`:680-682`). The store is Markdown a person can read and repair with an
editor, which is the product's premise.

The kit is Claude Code only. Manifests for other hosts were removed in 8.0,
because each enforced a different subset of the guarantees
(`docs/ARCHITECTURE.md:231-236`, `:251-252`).

## 4. Essential Implementation Paths

- **Capture.** No code. The agent appends a dated line with its Edit tool
  during the session (`context/identity.md:58-61`) and at the close
  (`skills/close-session/SKILL.md:17-31`). The close skill pre-approves Edit on
  `.claude/memory/**`, `context/handoffs/**` and `knowledge/**` and names no
  rules path (`:4`).
- **Consolidation.** The close skill's step 2 and the `memory-audit` skill,
  both prose run by the model. The audit prints a move plan as a table and
  says *"No writes before that"* (`skills/memory-audit/SKILL.md:55-57`); its
  declined candidates go to `context/audits/memory-audit-deferred-<date>.md`
  (`:75-82`).
- **Context assembly.** `build_context` (`hooks/session-start.py:678-779`)
  builds identity, nudges, stats, the cache, the handoff and the index, with a
  profile per `source`: everything on `startup`, `clear` and `fork`, identity
  plus cache on `compact`, nudges and stats on `resume` (`:147-149`,
  `:720-777`). `split_parts` packs it into parts of at most 9,500 UTF-16 units
  at section boundaries (`:811-837`), and each run prints its own part
  (`:866-888`). Only part 1 writes state (`:877-878`).
- **Handoff selection.** `newest_handoff` takes the file with the latest
  mtime, skipping the template and the old deferred-list name (`:585-596`).
  `handoff_body` injects at most 6,000 characters and, over that, puts the
  section whose heading starts with "Opening" first (`:649-675`).
- **Compaction.** `pre-compact.sh` treats memory as saved when `MEMORY.md`'s
  mtime is under 120 seconds old and no cap is tripped (`:64-90`). A manual
  compaction is blocked otherwise; an automatic one is allowed and leaves
  `compact-unsaved` for the next session start (`:103-110`, `hooks/session-start.py:408-448`).
- **Session end.** `session-end.sh` appends one timestamp line to
  `.claude/state/session-end.log` (`:52`).
- **Tests.** `hooks/tests/`, run by `.github/workflows/checks.yml:107-113`.

## 5. Memory Data Model

```text
.claude/memory/MEMORY.md
  **Current state:** <= 3 lines, replaced every close
  ---
  ## <Topic>
  - [YYYY-MM-DD] one line          (merged repeats: [d1→d2])
context/handoffs/<topic>-<YYYY-MM-DD>.md   five sections, the last "Opening note"
knowledge/concepts/<topic>.md
  frontmatter: title, status (current | frozen), created, updated,
               compiled-from: [dates of the cache lines], tags
.claude/rules/<name>.md
  frontmatter: paths, created, last-reviewed
projects/<name>/README.md, BACKLOG.md     the work's documents, not memory
```

The dates are the whole of the metadata. A cache line's date is *"the date it
was seen"* (`docs/ARCHITECTURE.md:76-77`), so it is record time written by
the agent. An article's `[since YYYY-MM-DD]` is the nearest thing to a
valid-from, and the line it replaces is deleted
(`templates/workspace/knowledge-index.md:37`), so no interval survives. The
`status` field on an article (`:29`) has one vocabulary, `current` and
`frozen` (`reference/doc-governance.md:21`), and no code reads it. There is no
source, author, session id or confidence on any entry.

## 6. Retrieval Mechanics

There is no retrieval. Every full session start injects the cache whole, up to
40,000 characters before a loud truncation (`hooks/session-start.py:119`,
`:741-749`), the newest handoff and the knowledge index. Everything else is
the agent's own Read and Grep, guided by the index and each project's README
map. The architecture document measures 26,183 to 34,263 characters reaching the model on
three working repositories, dated 26 September 2026
(`docs/ARCHITECTURE.md:218-221`).

The parts transport is the strongest code in the kit. Claude Code caps one hook's
`additionalContext` at 10,000 characters and replaces anything longer with a
path and a preview, so before 7.2 the cache never reached the model
(`hooks/session-start.py:20-25`). A test runs the six exact `hooks.json`
commands in parallel and asserts the joined parts equal the unsplit output
(`hooks/tests/test_session_start_parts.py:149-171`). The hook's own docstring
records an earlier defect of the same kind: v5 measured `MEMORY.md` and never
injected it (`:6-10`).

The newest handoff is chosen by mtime rather than by the date in its name
(`:596`). Editing an older handoff, for instance to fix a typo, makes it the
one the next session opens with.

## 7. Write Mechanics

Every memory write is the agent's tool call on its own turn, so it is
synchronous and visible at the next session start. Nothing deduplicates in
code; the close skill tells the model to grep the topic first and merge
(`skills/close-session/SKILL.md:26-28`). No background pass exists: the
architecture records that a staging layer and a detection script were
replaced by the close ritual because they *"found nothing in practice"*
(`docs/ARCHITECTURE.md:156-158`, `:245-246`).

The caps are the write discipline. `MEMORY.md` is held to 180 lines, 32 KB and
3,000 characters on its longest line (`hooks/session-start.py:99-101`); the
byte and line-length caps exist because one cache packed 51.5 KB into 152
lines (`docs/ARCHITECTURE.md:133-134`). A tripped cap prints an instruction to
run `memory-audit` before other work (`hooks/session-start.py:253-266`), and
the audit aims at 60% of the byte cap so the cache does not refill within days
(`skills/memory-audit/SKILL.md:49-53`).

Deletion is by instruction and leaves nothing. Promoted lines are pruned,
handoffs nothing live cites are deleted, and the stated reason is that *"git
keeps the past"* (`docs/ARCHITECTURE.md:84`, `templates/HANDOFF-TEMPLATE.md:6-7`).
The setup skill's default `.gitignore` excludes `.claude/memory/MEMORY.md` and
`context/handoffs/*.md` (`skills/setup/SKILL.md:119-129`), and the README calls
that private by default (`README.md:196-198`). On default settings, the two
layers the kit prunes most are the two git never sees.

## 8. Agent Integration

The working agreement in `context/identity.md` is the kit's only always-on
instruction, injected on every full start and after compaction
(`hooks/session-start.py:718-722`). It tells the model which layers it writes
freely and which need a yes (`identity.md:51-56`). The model-invocable skills
trigger from plain phrases such as "wrap up"
(`skills/close-session/SKILL.md:3`).

`setup` settles coexistence with Claude Code's own auto memory. The default
writes `"autoMemoryEnabled": false` to `.claude/settings.json`, and the skill
warns against pointing `autoMemoryDirectory` at the kit's cache because the
host would rewrite it in its own format (`skills/setup/SKILL.md:80-99`).

## 9. Reliability, Safety, and Trust

**The gate is a sentence to the model.** *"Ask first: `.claude/rules/*.md` …
`knowledge/concepts/*.md`, and any promotion"* (`identity.md:54-56`) is the
whole mechanism. The agent that proposes a rule writes it with the tool it
uses for everything else, and no hook inspects a write to these paths. The
close skill's `allowed-tools` pre-approves edits to `knowledge/**`, so an
article needs no host prompt either (`skills/close-session/SKILL.md:4`). A rule
write falls to whatever the host's permission mode decides. This is the shape
the rubric names as *"Prose"*, and `human_review` is withheld.

**The record of the past is git, and the default keeps the hot cache out of
it.** The kit appends hook events to `session-end.log` and `hook.log`, and
none of them records a memory change (`hooks/session-end.sh:52`,
`hooks/pre-compact.sh:56`, `:86`). An edit, a merge, a prune or a deleted
handoff leaves no receipt in the kit's own store, so `audit_log` is withheld.
Git would record committed layers, but on the default gitignore it does not
see `MEMORY.md` or the handoffs.

**Dates make age visible; nothing acts on them.** Every line carries a date,
and no code parses one: the only `strptime` in the hooks reads a spec's
`Created:` header for the stats block (`hooks/session-start.py:493`). The date
is when the line was written, so it is not a valid time, and an article's
`[since …]` replaces the line it supersedes. `bitemporal` is withheld. The
`current`/`frozen` status on articles has no reader, so `trust_state` is
withheld too.

**One client's lessons reach every client's sessions.** The split is
*"memory vs paperwork"*: `MEMORY.md`, handoffs, articles and rules are shared
and loaded every session, and `projects/<name>/` is read when the client is
named (`docs/ARCHITECTURE.md:178-182`). The README's own example, *"the client
hates em-dashes"*, is a cache line (`README.md:7-9`, `:26-28`). The physical
boundary is the repository folder, and the README offers one repository per
client as the alternative (`:88`). No read path filters by client, so
`scope_enforced` is withheld.

**Two nudges are dead at the pin.** `maybe_rails_hint` and
`maybe_legacy_hooks_hint` import `rails` and `legacy_hooks` from `hooks/lib`
(`hooks/session-start.py:344-370`). Neither module is in the tree; 8.6.0
removed them, and the bare `except Exception` returns an empty string, so both
nudges are silently off.

The secrets guard is not memory. It blocks file-tool and shell access to key
files, and to env files when `CMK_SECRETS_GUARD=all`, through a shell-aware
parser (`hooks/guard-secrets.py`, `hooks/lib/cmdparse.py`). It keeps material
out of the transcript, which is where memory comes from, but it guards a
different surface.

## 10. Tests, Evals, and Benchmarks

The committed suite is 70 unittest cases in 8 files under
`plugins/memory-kit/hooks/tests/`. CI runs every one through the exact
command string in `hooks.json`, after a canary step that fails if `startup`,
`clear`, `fork` or `compact` does not inject a probe line
(`.github/workflows/checks.yml:24-42`, `:107-113`). The suites cover the parts
transport, the handoff cut, the compaction marker protocol, the session-end
budget, symlinked state and the secrets guard. I ran none of them; I
installed, built and ran nothing.

The closest case to a negative retrieval assertion pins a profile, not a
correction. `test_30kb_memory_every_source` asserts that a canary line from the
cache is present on `startup` and `compact` and absent on `resume`
(`hooks/tests/test_session_start_parts.py:180-190`). It has its positive
control in the same fixture, and the material it keeps out is not wrong, only
already in the resumed transcript. No case asserts that a pruned, merged or
superseded line stays out of the injection, and no case exercises a skill,
since the skills are prose for the model. `negative_eval` is withheld.

No benchmark or evaluation is committed, and the repository cites no paper of
its own. One docstring cites a benchmark paper as motivation for the stale-path
check (`hooks/lib/stale-refs.py:4-6`). The injection cost is a measurement in
the README, dated, on the author's own repositories.

## 11. For Your Own Build

### Steal

- **Three caps, each named for the failure it catches.** Line count, bytes and
  longest line, because content densifies into long lines while `wc -l` stays
  flat.
- **Split an injection to fit the host's per-hook cap, and test the join.**
  Six parallel runs that each build the whole text and print one part, with
  only part 1 writing state.
- **Put the next session's first move in a section that survives truncation.**
  The handoff cut injects the opening section first, whole.
- **Refuse state writes through a symlink.** A cloned repository can ship
  `.claude/state` pointing at a dotfile.
- **Never scaffold into a folder that did not ask,** and test that the hook
  leaves an unadopted directory empty.

### Avoid

- **A review gate that is an instruction to the producer.** If promotion to an
  always-loaded rule matters, put the write behind something the agent's own
  turn cannot satisfy.
- **"Git keeps the past" beside a gitignore that excludes the layer being
  pruned.** Either commit the cache, or append a receipt when a line leaves.
- **Choosing "newest" by mtime when the name carries the date.**
- **Imports a release deleted, behind an `except` that hides it.**

### Fit

This suits one person at the terminal who reads what the agent says it saved
and wants memory as files they can diff. The yes is real when that person is
present and attentive. It is not a control against a model that writes a rule
unasked, or against an instruction in a file the agent reads. Anyone serving
several clients whose material must not cross should use one repository per
client, as the README allows, rather than `projects/` folders under one cache.
Anyone needing a correction history should commit the cache.

## 12. Open Questions

- Should the default gitignore keep excluding `MEMORY.md` and handoffs while
  the docs say git keeps the past, or should a prune append a dated line to a
  committed log?
- Is the `rails` and `legacy_hooks` import meant to be removed with the
  modules 8.6.0 deleted?
- Should `newest_handoff` order by the date in the file name?
- Would a PreToolUse check on writes to `.claude/rules/` that asks the user,
  as the secrets guard asks on its own errors, make the promotion yes a gate?

## Appendix: File Index

- **Hooks:** `plugins/memory-kit/hooks/hooks.json`, `session-start.py`
  (`build_context`, `split_parts`, `newest_handoff`, `handoff_body`,
  `memory_cap_breaches`), `pre-compact.sh`, `session-end.sh`,
  `guard-secrets.py`.
- **Hook library:** `hooks/lib/statefs.py`, `state.sh`, `stale-refs.py`,
  `cmdparse.py`.
- **Instructions to the model:** `context/identity.md`,
  `skills/close-session/SKILL.md`, `skills/memory-audit/SKILL.md`,
  `skills/setup/SKILL.md`, `reference/doc-governance.md`.
- **Templates:** `templates/MEMORY-TEMPLATE.md`, `HANDOFF-TEMPLATE.md`,
  `rule-template.md`, `workspace/knowledge-index.md`.
- **Tests and CI:** `hooks/tests/test_*.py`, `.github/workflows/checks.yml`,
  `tools/check-repo.py`.
- **Design record:** `docs/ARCHITECTURE.md`, `docs/CHANGELOG.md`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E 'unlink|os\.remove|rmtree|rm -' -- 'plugins/*.py' 'plugins/*.sh' ':!*tests*'` — `state.sh:42-52`, `statefs.py:90`, `:119` and `prune_state` at `session-start.py:231`, all under `.claude/state`; no kit code deletes a memory file.
- `git grep -n -E 'strptime|fromisoformat' -- 'plugins/*.py' ':!*tests*'` — `session-start.py:493` only, a spec's `Created:` header; no code parses a memory entry's date.
- `git grep -n -E "frozen|'current'|\"current\"" -- '*.py' '*.sh'` — no match; control `git grep -c -E 'frozen' -- '*.md'` matches `doc-governance.md` and `knowledge-index.md`.
- `git ls-files | grep -E 'rails|legacy'` — no match (exit 1), while `session-start.py:350` and `:366` import `rails` and `legacy_hooks`; `git log --oneline --all -- plugins/memory-kit/hooks/lib/rails.py plugins/memory-kit/hooks/lib/legacy_hooks.py` shows them last touched by the 8.6.0 commit.
- `git ls-files | grep -i -E 'bench|eval'` — no match (exit 1); control `git ls-files | grep -c -i -E 'hook'` — 19.
- `git ls-files | grep -c -i -E 'test'` — 10: eight `test_*.py`, `regex_bounds.py` and one fixture.
- `git grep -n -i -E 'arxiv|bibtex|citation|doi\.org'` — one hit, the docstring at `hooks/lib/stale-refs.py:6`.

## History

**2026-12-15** — [`4484a85aa755ae6f3fd4bb228e7e308712cb8c0f`](https://github.com/awrshift/agent-memory-kit/commit/4484a85aa755ae6f3fd4bb228e7e308712cb8c0f) — first report, at 4484a85 (the 8.6.0 diagram and changelog follow-up to the memory-only release, dated 4 December 2026). No mark. Screened before reading: a Claude Code plugin with hooks, a `CLAUDE.md` and plugin manifests, read as data and never installed; the repository's size is image history. Read with `git grep` and `sed`; nothing installed, built or run.
