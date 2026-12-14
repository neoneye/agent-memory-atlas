---
title: "Hermeneutic"
eyebrow: "Correction memory for coding agents: a verbatim lesson waits as a candidate, and a revoked one is refused only when it returns byte for byte"
description: "A Python CLI that keeps a user's correction as a scoped, attributed lesson, withheld until confirmed, and returns it for a later similar instruction."
root: ../..
page_kind: system
source_name: "hermes-labs-ai/hermeneutic"
source_url: https://github.com/hermes-labs-ai/hermeneutic
archive_name: "hermes-labs-ai--hermeneutic"
revision: 661d728064ac65349b282169ef4deaa951d17bdd
revision_url: https://github.com/hermes-labs-ai/hermeneutic/commit/661d728064ac65349b282169ef4deaa951d17bdd
analyzed_at: 2026-12-14
licence: "Apache-2.0 in LICENSE, agreeing with pyproject.toml, CITATION.cff and codemeta.json; no rider"
size: "5,006 lines of Python in 27 modules under src/hermeneutic; the lesson memory is lessons.py (481 lines), the older corpus path compile.py (394) and memory.py (141), the rest is the outgoing draft gate, its language adapters and the CLI"
activity: "114 commits from 9 July to 13 December 2026, 99 by Rolando Bosch under two author names and 12 by dependabot; package version 0.1.16a2, the lesson memory's preview"
tests: "385 test functions in 39 files (5,833 lines); tests/test_lessons.py holds 25 for the lesson memory"
capabilities: "trust_state, scope_enforced, negative_eval"
capability_evidence:
  trust_state: "lesson memory, one JSON file per explicit --memory path | src/hermeneutic/lessons.py:165, :347-350, :396, :446-481 | status is candidate, active or revoked; learn without --lesson writes candidate, confirm moves candidate to active and refuses a revoked record, revoke sets revoked and keeps the record; recall_lessons skips every record whose status is not active, so a candidate and a revoked lesson never reach render_context's context. Limit: learn with --lesson writes active directly, so the withholding state covers the source-verbatim path only | tests/test_lessons.py::test_source_candidate_requires_confirmation_and_no_duplicate_rule_authoring"
  scope_enforced: "lesson memory | src/hermeneutic/lessons.py:86-90, :396 | every record carries an exact opaque scope label validated at write, and recall_lessons compares it by string equality with the scope the caller passes, case included. Limits: inspect_lessons lists every scope; the triples corpus behind recall and the compile hook carries no scope at all | tests/test_lessons.py::test_only_when_examples_drive_matching_and_scope_is_exact"
  negative_eval: "lesson memory read path | tests/test_lessons.py:67-82, :31-52 | an unconfirmed candidate must not be returned for an instruction that returns it once confirmed, in the same test and the same store; a revoked lesson must not be returned for an instruction its active form matched; scripts/check-lesson-demo.py repeats both against the installed CLI. Limit: each fixture store holds one lesson, so the negative result is empty and the control is the same call before or after the status change | tests/test_lessons.py::test_source_candidate_requires_confirmation_and_no_duplicate_rule_authoring"
stack_storage: "files"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "Two kinds. A lesson: a user's correction kept verbatim or as host-written text, with an exact scope, up to eight task examples that drive matching, a status and a provenance block holding the source episode and its SHA-256s. And a triple: one mined correction episode, prompt, assistant turn, correction and next turn, in a JSONL corpus"
  storage: "Lessons in one JSON file at an explicit path, capped at 100 records and 1 MiB, replaced atomically under an O_EXCL lock file with mode 0600; triples in ~/.hermeneutic/triples.jsonl beside an embeddings.json index of Ollama nomic-embed-text vectors"
  retrieval: "Lessons: same-scope active records whose task examples share at least two terms and half of both term sets with the instruction, at most five. Triples: token overlap with IDF by default, cosine over the index or reciprocal rank fusion of both; the compile hook maps semantic hits to eight fixed advice strings by regex bucket"
  write: "Explicit CLI or Python calls: mine rewrites the triples corpus from session logs by correction regexes; learn copies one episode into a candidate or stores a host interpretation as active; confirm and revoke change status. Nothing writes from a hook"
  update_delete: "Lessons are never deleted or edited; revoke keeps the record as a tombstone and confirm refuses it; an identical re-learn returns the revoked record, any byte of difference makes a new one. Triples change only when the corpus is re-mined or edited by hand"
  scoping: "Lessons: an exact opaque scope string per record, compared by equality on the read path. Triples: none; one corpus per HERMENEUTIC_HOME, mined across every project directory the user points at"
  integration: "A CLI the host agent runs through its shell, told to by project instructions; an optional Claude Code UserPromptSubmit hook that injects bucket advice from the triples corpus; Stop and after-agent hooks run only the draft gate"
  background: "None"
  trust: "Lessons carry candidate, active or revoked, filtered at read; a host-supplied interpretation enters active; context is wrapped in a usage note saying current instructions win and matches are not applicability"
  strengths: "A source-verbatim candidate withheld until confirmed; provenance with corpus and record SHA-256 and a bounded episode snapshot; an id over the lesson's content so confirm and revoke cannot change what was confirmed; careful file handling with symlink, size, identity and concurrent-writer checks; tests that pair each exclusion with the same call returning the record"
  risks: "The revocation refuses only a byte-identical record, and mine rewrites the corpus whose hash is in the id; the agent that runs learn can supply --lesson and write active, and is told to run confirm; revoked lessons count toward the 100-record cap with no way to remove one; the compile hook injects across all projects with no scope or status"
---

## 1. Executive Summary

Hermeneutic is a Python CLI and library, from Hermes Labs, that turns a user's
correction in a coding-agent log into a lesson a later agent can be handed. A
lesson keeps the correction text verbatim with its source episode and
fingerprints, waits as a `candidate` until confirmed, and is returned only for
an exact scope and an instruction that shares words with its task examples.
The notable part is how little it claims: no model writes a lesson, and the
context it returns says current instructions win. The weak part is the
revocation. It refuses a lesson only when the same bytes come back, and the
agent the lesson is for can write an `active` one directly.

Two memories share the package. The lesson memory (`lessons.py`) is the
0.1.16a2 preview and the subject of this report. The older corpus path mines
corrections into `~/.hermeneutic/triples.jsonl`, searches them on request, and
can inject one of eight fixed advice strings into every Claude Code prompt
through an optional hook. Its corpus has no scope, no status and no delete
verb. The rest of the package is a deterministic regex gate on outgoing
drafts, which reads neither memory.

No paper is attached. `CITATION.cff` and `.zenodo.json` cite the software
itself (DOI `10.5281/zenodo.21652316`), and the evaluations are committed
JSON receipts under `evals/`, read in [section 10](#10-tests-evals-and-benchmarks).

## 2. Mental Model

**A lesson is a correction someone has vouched for, in one scope.** It is
not extracted. The host names an episode by position, `triple-id-N`, in a
mined corpus, and `learn` copies that episode's correction, capped at 800
characters, into the record with the corpus's SHA-256, the line's SHA-256
and per-field truncation flags (`src/hermeneutic/lessons.py:291-323`). The
original instruction becomes the lesson's one task example unless the host
supplies `--when` (`:339-346`).

**Three states, and two ways in.** Without `--lesson`, the record is
`source_verbatim` and enters as `candidate`; with it, `host_supplied` and
enters as `active` (`:347-350`). `confirm` moves a candidate to `active`.
It refuses a revoked record, and refuses a candidate whose correction was
truncated, because the omitted text *"could contain a scope exception"*
(`:463-481`, `docs/lesson-memory.md:172-174`). The guard does not see what
`mine` cut: the miner stores a correction's first 800 characters, the same
number as the lesson's cap, so a mined correction never carries the flag
(`src/hermeneutic/triples.py:266`). `revoke` sets `revoked` and
keeps every field (`:446-460`). Nothing deletes a lesson, and nothing moves
one back from `revoked`.

**Identity is content.** The id is a SHA-256 over version, interpretation,
scope, lesson text, task examples and provenance, and excludes status
(`:154-156`). Every load recomputes it and refuses a record whose content no
longer matches (`:201-202`), so an edit to a confirmed lesson's text
invalidates the store rather than passing as the confirmed thing. The same
property makes the revocation narrow. `learn` refuses to add a record whose id
already exists and returns the existing one, revoked or not (`:355-358`).
Its docstring calls that *"Repeating a revoked lesson does not reactivate
it"* (`:332`). Because the id hashes the whole corpus file, re-mining after
one more session produces a new id for the same correction.

**A triple is evidence, never a belief.** The corpus path keeps every mined
episode until the corpus is rewritten. Its review queue (`harvest`) has a
`pending`, `accepted` or `rejected` field that a person edits by hand in the
JSONL file; `promote` appends the accepted ones to the corpus
(`src/hermeneutic/harvest.py:67`, `:203-229`). Nothing reads `rejected`.

```mermaid
%% caption: A lesson becomes context only as active in an exact scope; revocation is checked by content-addressed id, which includes the hash of the whole corpus the episode came from
flowchart TD
  logs["Agent session logs<br/>Codex, Claude Code,<br/>OpenAI messages"]
  logs --> mine["mine: correction regexes<br/>rewrites triples.jsonl"]
  mine --> pick["Host names one episode<br/>triple-id-N"]
  pick --> learn{"learn<br/>--lesson given?"}
  learn -->|"no"| cand["candidate<br/>source_verbatim"]
  learn -->|"yes"| act["active<br/>host_supplied"]
  cand -->|"confirm"| act
  act -->|"revoke"| rev["revoked<br/>record kept"]
  cand -->|"revoke"| rev
  rev -->|"confirm"| refuse["refused"]
  pick ~~~ same
  same{"Re-learn: same id?<br/>hash of text, scope,<br/>examples, corpus SHA"}
  same -->|"yes"| rev
  same -->|"no: corpus re-mined<br/>or text differs"| learn
  act --> read{"context: status active<br/>and scope equal?"}
  read -->|"yes and two shared<br/>terms with an example"| ctx["Up to five lessons<br/>with usage note"]
  read -->|"no"| none["Not returned"]
  mine ~~~ hook
  hook["Optional prompt hook:<br/>whole corpus, no scope,<br/>eight advice strings"]
```

## 3. Architecture

One Python package, `hermeneutic`, with no required runtime dependency
(`pyproject.toml:46`). It is a CLI (`src/hermeneutic/cli.py`) and the same
functions exported from `src/hermeneutic/__init__.py`. There is no server,
database or daemon, and no MCP server.

The lesson memory is one JSON file at a path the caller must name on every
call; its parent directory must exist and no component may be a symlink
(`src/hermeneutic/lessons.py:97-113`). The corpus path keeps
`triples.jsonl` and `embeddings.json` under `~/.hermeneutic`, or
`HERMENEUTIC_HOME` (`src/hermeneutic/compile.py:27`, `:391-394`).

Beside the memory sit the outgoing draft gate (`gates/regex.py`, eight
language adapters under `lang/`) and an optional caller-composed Router
(`router.py`, `gates/rubric.py`, `gates/twin.py`). Telemetry of gate fires
and compile injections is opt-in local JSONL (`telemetry.py`). The host
adapters are Stop hooks for Claude Code and Codex, an after-agent hook for Gemini
CLI, a Stop hook for Qwen Code, a Hermes Agent output transform and an
OpenClaw reply hook. Every one of
those hooks runs the draft gate; none reads or writes lesson memory.

### Deployment and ergonomics

Nothing has to run for lessons: `pip install hermeneutic==0.1.16a2` and a
writable directory. No API key, model or network is used, and a test asserts
that no socket opens (`tests/test_lessons.py:289-296`). Semantic and hybrid
recall and the compile hook need a local Ollama with `nomic-embed-text`; the
hook fails soft to no injection when it is absent. The store is
human-readable JSON, but it is not hand-repairable: editing a lesson's text
breaks its id and every later call on the file fails until the edit is undone
(`tests/test_lessons.py:214-220`). A crash mid-update leaves a lock file that
must be removed by hand, as the error message says (`lessons.py:246-250`).

## 4. Essential Implementation Paths

**Capture.** `hermeneutic mine DIR --format codex|claude-code|openai` reads
session files, and for each user turn matching one of 19 correction regexes
(`^\s*no[\s,.!]`, `^\s*actually[,\s]`, `\bi said\b` and others) emits a
triple of the preceding prompt, the assistant turn, the correction and the
next assistant turn (`src/hermeneutic/triples.py:19-39`, `:202-207`,
`:216-269`). The CLI opens `--out` for writing, so a re-mine rewrites the
corpus (`src/hermeneutic/cli.py:21`, `:41-60`).

**Teach.** `learn --triples --evidence triple-id-N --scope S --memory F
[--lesson T] [--when E ...]` → `_cmd_lesson_memory` → `learn_lesson`
(`cli.py:183-214`, `:749-756`; `lessons.py:326-364`). `_provenance` re-reads
the whole corpus under the size cap, validates every line strictly and
selects the Nth nonblank one (`lessons.py:291-323`).

**State change.** `confirm_lesson` and `revoke_lesson` each run a closure
inside `_update`, which takes an `O_EXCL` lock beside the file, loads and
validates every record, writes a temporary file, fsyncs it, checks that the
parent and the target are unchanged, `os.replace`s, and fsyncs the
directory (`lessons.py:243-288`, `:446-481`).

**Retrieve.** `context INSTRUCTION --scope S --memory F` → `render_context`
→ `recall_lessons` (`lessons.py:377-436`). It filters on status and scope
(`:396`), scores each task example by shared terms, and wraps the selection
in the `USAGE` text (`:37-43`). `--disabled` returns empty context without
opening the file (`:387-390`).

**Corpus search and injection.** `recall` → `memory.recall` with
`keyword`, `semantic` or `hybrid` (`src/hermeneutic/memory.py:75-141`).
`install-compile-hook` writes `~/.claude/hooks/hermeneutic-compile.py` and
registers it on `UserPromptSubmit`; it pipes each prompt to `hermeneutic
compile` and returns the output as `additionalContext`
(`src/hermeneutic/install_hook.py:27-66`, `:247-310`). `compile_prompt`
embeds the prompt, keeps vectors above the threshold, buckets each hit by
regex over its correction text, drops unbucketed hits, and emits one line per
bucket (`src/hermeneutic/compile.py:283-386`).

**Review queue.** `harvest` replays the draft gate over logs and classifies
turns; `promote` appends `accepted` records to a corpus
(`src/hermeneutic/harvest.py:180-229`, `cli.py:472-532`).

## 5. Memory Data Model

A lesson record has exactly eight keys and a load rejects any other shape:
`id`, `version` (1), `status`, `interpretation`, `scope` (up to 128
characters, no control characters or edge whitespace), `lesson` (up to 1,200
characters), `when` (one to eight unique examples of up to 240), and
`provenance` (`lessons.py:159-202`). Provenance is `evidence`,
`corpus_sha256`, `record_sha256`, an `episode` snapshot of six fields with
per-field caps, and a `truncated` flag per field (`:26-29`, `:178-197`).
The store wraps the list with `schema_version` and a `revision` counter
incremented on each change (`:205-224`, `:257`).

No field records when a lesson was learned, confirmed or revoked. The episode
snapshot keeps the source log's `timestamp` as text, which is the only time
in the record. There is no actor field: who confirmed a lesson is not stored.

Scope is the only partition. It is an opaque label the host chooses; the
package assigns none and does not derive one from the working directory.
The corpus triple has six string fields and no scope, status or id beyond its
line position (`src/hermeneutic/compile.py:187-226`).

## 6. Retrieval Mechanics

**Lessons are matched on task examples, never on the lesson text.** Terms are
casefolded letter runs of three or more, minus a stopword list
(`lessons.py:30-36`, `:367-368`). An example qualifies when the instruction
and the example share at least `min(2, |query|, |example|)` terms and the
shared set covers at least half of each (`:399-409`). A single shared term
qualifies only when one side has one term, and is flagged `weak_match`
(`:412`). Ranking is the smaller coverage, then the shared count, then the id
(`:416-421`). At most five lessons return.

The consequence is deliberate abstention. *"Wash up after supper"* does not
retrieve a lesson taught on *"Wash the dishes"*, while *"Buy dishes."*
retrieves one taught on *"Do the dishes."*, and a test pins both
(`tests/test_lessons.py:94-109`). Conflicting lessons are all returned and
the usage note says not to choose silently (`:142-147`).

**The corpus path ranks differently.** `recall` defaults to token overlap
with IDF over prompt plus correction, and returns previews of up to 800
characters of correction text (`memory.py:13-72`, `:125-140`). The compile
hook uses only the embedding arm, threshold 0.4 and `k` 5 at the CLI
(`cli.py:846-847`). It never emits correction text: each bucket line is a
fixed advice string, such as *"do only what was asked; no volunteered
orchestration or extra refactors"*, with evidence ids appended
(`compile.py:40-57`, `:367-386`). A correction that matches none of the
eight bucket regexes cannot reach the prompt. If the corpus changes after
indexing, compile returns nothing until `compile-index` is re-run
(`compile.py:323-327`).

## 7. Write Mechanics

Every write is an explicit call. No hook, background pass or model writes a
lesson; `tests/test_lessons.py:289-296` asserts the learn path needs no
network. Writes block the caller for a file read, validate and replace, and a
lesson is retrievable as soon as `learn` (host-supplied) or `confirm`
(candidate) returns.

Deduplication is by id only (`lessons.py:355-358`). Two interpretations of
one episode are two lessons. The same correction text learned under a new
`--when`, a new scope, or from a re-mined corpus is a new lesson.

**The 100-record cap counts tombstones.** `learn` refuses at
`len(store["lessons"]) >= MAX_LESSONS`, and revoked records stay in the
list (`:20`, `:359-360`). With no delete verb, the 101st lesson ever taught
to a file cannot be stored. Making room means editing the JSON by hand,
which is possible because removing a whole record leaves the others' ids
valid.

The corpus is rewritten by `mine` and appended by `promote`. Neither
consults a lesson, and a lesson's `triple-id-N` names a position in the
corpus as it was. After a re-mine the same number may name another episode;
the stored snapshot and `record_sha256` keep the lesson's own evidence
intact.

### Operational cost

The lesson path is pure Python over one file of at most 1 MiB, with no model
call. The compile hook adds one Ollama embedding and a scan of every indexed
vector per prompt, under a four-second subprocess timeout
(`install_hook.py:49-53`). Its injection is a few lines and sits in Claude
Code's per-prompt `additionalContext`, not the system prompt. Nothing rewrites
the store in the background.

## 8. Agent Integration

**The agent is the operator.** The integration recipe is a standing project
instruction telling the agent to run `hermeneutic context '<current
instruction>' --scope ... --memory ...` through its shell before acting
(`integrations/lesson-context.md:24-38`). The same agent holds `learn`,
`confirm` and `revoke`, since they are subcommands of the same binary
(`cli.py:749-779`). `AGENTS.md`, addressed to *"AI coding agents and host
applications"*, describes the flow as *"inspect it with `lessons` and
activate it with `confirm`"* (`AGENTS.md:3-4`, `:19-21`).

**What reaches a prompt automatically is the corpus path, not lessons.** The
README says *"No automatic global host hook is installed"* for lessons
(`README.md:125`). The optional `install-compile-hook` is the one automatic
injection, and it reads the scope-free corpus.

Adapting it to another host costs a shell tool and an instruction. The
Python API takes the same arguments, and `render_context` returns the
`context` string and the full matches for a host to insert or not.

## 9. Reliability, Safety, and Trust

**Provenance is strong; authority is not recorded.** Every lesson carries
the bytes it came from, fingerprinted, and a host can check
`record_sha256` against the corpus. What the record does not say is who
confirmed it or when. `interpretation` records whether the text is the
user's correction or someone's reading of it, which is the distinction that
matters most here.

**The candidate state is a withholding state, and the producer has a way
around it.** A source-verbatim lesson is invisible to `context` until
confirmed (`lessons.py:396`). A host-supplied one is not: `learn --lesson`
writes `active` (`:348`), and the agent that calls `learn` chooses whether to
pass `--lesson`. That is why `human_review` is withheld below: the agent
told to run `context` can write a lesson that `context` returns, with no
second party.

**`human_review`: withheld.** The queue exists and its read path honours it,
but the rubric's question has two yes answers. The producer can set the
approved state by supplying an interpretation, and the approve verb,
`confirm`, sits on the same CLI the agent is instructed to run. Nothing checks
a terminal, a principal or a token. The harvest queue fails for the same
reason and one more: its `rejected` value has no reader.

**`tombstone`: withheld, and the near-miss is close.** Revocation keeps the
record, and `learn` returns the revoked record when the same id comes back,
which a test pins (`tests/test_lessons.py:55-64`). The id is keyed on the
value, but on the value plus `corpus_sha256`, the hash of the whole mined
file (`lessons.py:154-156`, `:316`). `mine` rewrites that file, so the same
correction learned after the next session is a new id and a new candidate.
The docs say so: *"changing the source corpus fingerprint or interpreted
content creates a different identity"* (`docs/lesson-memory.md:170-172`).
`learn_lesson` never compares lesson text against revoked records. Keying the
refusal on `(scope, lesson)` or on `record_sha256` alone would close it.

**Prompt-injected memories.** A mined correction is whatever a user turn
said after a regex matched. The usage note frames returned lessons as
*"historical context"* and says current instructions take precedence
(`lessons.py:37-43`), which is a request to the model. The compile hook is
the more robust design here: it injects only fixed advice strings, so
nothing from the logs reaches the prompt as text.

**Scope.** Lesson reads compare scope exactly, case included
(`tests/test_lessons.py:134-139`). `inspect_lessons` returns every scope, and
the corpus path has none: the documented Claude Code setup mines
`~/.claude/projects/*/` into one corpus, so the compile hook draws on every
project's corrections for every prompt (`integrations/claude-code.md:86-93`).
Because the hook injects only bucket advice and evidence ids, what crosses
projects is the advice choice, not the text. `recall` returns correction
text from the whole corpus.

**The truncation guard sits after the truncation.** `confirm` refuses a
source-verbatim candidate whose correction exceeded 800 characters
(`lessons.py:474-475`). `mine_file` has already cut every correction to 800
(`triples.py:266`), and `harvest` cuts the reaction `promote` turns into one
to 800 as well (`harvest.py:172`). A long correction mined from logs reaches
`confirm` as a complete-looking 800 characters, and the scope exception the
guard exists for can be in the part that is gone. Only a corpus written by
some other tool trips it.

**File safety is thorough.** Reads refuse symlinks in any path component,
hard-linked files, oversize input and a file that changed during the read;
writes are atomic, mode `0600`, and detect a concurrent writer before
replacing (`lessons.py:97-151`, `:234-288`). Tests cover each case
(`tests/test_lessons.py:165-287`).

**Bitemporal and audit: no.** No lesson field holds a time, and the store
keeps only current status plus a revision counter; no event record of
`learn`, `confirm` or `revoke` exists. Telemetry, when enabled, records gate
fires and compile injections, not lesson mutations
(`src/hermeneutic/telemetry.py:19-40`, `:225-247`).

## 10. Tests, Evals, and Benchmarks

Read only; I ran nothing. The suite is 385 test functions in 39 files.
`tests/test_lessons.py` covers the lesson state machine, matching
thresholds, scope, provenance, malformed stores, symlinks, concurrent
writers, atomic failure and CLI error output.

**Negative retrieval cases, each with a control in the same test.**
`test_source_candidate_requires_confirmation_and_no_duplicate_rule_authoring`
asserts that an instruction sharing three terms with the lesson's example
returns nothing while the lesson is a candidate, and returns it once confirmed
(`tests/test_lessons.py:67-82`).
`test_learn_context_inspect_revoke_preserves_provenance` returns the active
lesson, revokes it, and asserts the next recall is empty (`:31-52`).
`scripts/check-lesson-demo.py` repeats both against the installed CLI
(`:209-216`, `:290-295`). Each fixture store holds one lesson, so the
excluded result is empty, not a populated set minus one record. The scope
case at `:134-139` has no positive control in its own test; the same fixture
and query match in `test_no_network_and_no_implicit_corpus_learning`
(`:289-296`).

**Committed evaluation receipts, read as data.** The frozen Codex
comparison completed its three positive tasks 3/3 with memory and 3/3
without (`evals/lesson-transfer/fresh-agent-results.json`, summarised at
`README.md:132-135`). A counterfactual case went from 0/1 to 1/1 exact
completion with a confirmed lesson (`README.md:137-143`). The public
retrieval regression, at package 0.1.15 over 12 synthetic episodes, records
keyword recall finding the target in 15 of 18 positive trials and returning
nothing in 4 of 8 negative ones
(`evals/correction-memory/public/results.json`). The leave-one-out run of the
compile hook reports 88 same-bucket hits in 104 trials on a 346-triple private corpus
that is not committed (`evals/leave-one-out/RESULTS.md:7-18`). The internal
corpus results say the same about their source: *"Source logs, corpus and
query cases remain private"* (`evals/correction-memory/RESULTS.md:5-7`).

The READMEs label every result synthetic or private and say none
establishes general effectiveness. Missing: a test that a revoked lesson
stays refused after a re-mine, a test of the 100-record cap with
tombstones, and a truncation test whose corpus comes from `mine` rather than
a hand-written triple (`tests/test_lessons.py:112-123` writes 801 characters
directly).

## 11. For Your Own Build

### Steal

- **Keep the user's correction verbatim as the default lesson,** and make a
  rewritten interpretation a separate, attributed kind. The difference
  between what was said and what someone took it to mean is the provenance
  that matters.
- **Hash the content into the id and leave status out of the hash.** A
  confirmed lesson cannot be edited into something else and stay confirmed.
- **Match on task examples, not on the lesson,** with a floor on shared
  terms and coverage. Abstaining on a paraphrase is cheaper than injecting
  the wrong lesson.
- **Inject a fixed vocabulary, not retrieved text,** where the read is
  automatic. The compile hook's eight advice strings cannot carry an
  injected instruction from a log.
- **Refuse to confirm a truncated source.** The cut-off text may hold the
  exception. Record the length at ingest, not at the copy, or an ingester
  that truncates first will hide it.

### Avoid

- **A revocation keyed on the file the evidence came from.** Key the refusal
  on the value in its scope, or it lasts until the next ingest.
- **A cap that counts tombstones, with no way to retire one.** The store
  fills with refusals.
- **An approve verb on the same command line the agent is told to run,** and
  a flag that skips the queue. Put confirmation where the agent cannot
  reach, or record who confirmed.
- **Two memories with different scope models in one package.** The scoped
  one is the preview; the unscoped one is the one with a hook.

### Fit

This suits one developer who wants a small, auditable set of corrections
handed to an agent, and who will run `confirm` and `revoke` themselves. It
assumes a host that follows a standing instruction to call `context`, and a
person who reads the candidates. It is not a recall system: lexical matching
on a few examples misses most paraphrases by design. A team, or anyone who
needs "forget that" to survive the next mining run, needs a value-keyed
refusal and a confirmation the agent cannot issue.

## 12. Open Questions

- Should the revocation key drop `corpus_sha256`, or should `learn` refuse a
  candidate whose `(scope, lesson)` matches a revoked record?
- Is confirmation meant to be a person's act? If so, would an actor field or
  a terminal check on `confirm` follow?
- Will the compile hook gain a scope, or be retired in favour of lessons?
- How is a full store meant to be cleared once revoked records reach the cap?
- Should `mine` record each correction's full length, so the truncation
  guard on `confirm` can fire for mined corpora?
- Do the frozen Codex runs extend beyond the three positive and three control
  pairs committed?

## Appendix: File Index

- **Lesson memory:** `src/hermeneutic/lessons.py` (`learn_lesson`,
  `confirm_lesson`, `revoke_lesson`, `recall_lessons`, `render_context`,
  `inspect_lessons`, `_update`, `_provenance`, `_lesson_id`),
  `docs/lesson-memory.md`, `integrations/lesson-context.md`.
- **Corpus, search and injection:** `src/hermeneutic/triples.py`,
  `src/hermeneutic/memory.py`, `src/hermeneutic/compile.py`,
  `src/hermeneutic/install_hook.py`.
- **Review queue:** `src/hermeneutic/harvest.py`.
- **CLI:** `src/hermeneutic/cli.py`.
- **Host adapters (draft gate only):** `claude-plugin/`, `codex-plugin/`,
  `hooks/hooks.json`, `integrations/gemini-cli/`, `integrations/openclaw/`,
  `src/hermeneutic/hermes_agent_plugin.py`.
- **Tests and evals:** `tests/test_lessons.py`, `tests/test_memory.py`,
  `scripts/check-lesson-demo.py`, `evals/lesson-transfer/`,
  `evals/correction-memory/`, `evals/leave-one-out/`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E 'learn_lesson|confirm_lesson|revoke_lesson|render_context|recall_lessons' -- ':!tests' ':!docs' ':!*.md'` — `__init__.py` exports, `cli.py:186-206` and the definitions in `lessons.py`; no hook or background caller.
- `git grep -n -E 'lessons|"context"|learn' -- claude-plugin codex-plugin hooks 'integrations/*.py' 'integrations/*/*.py' 'integrations/openclaw/*.ts' 'integrations/openclaw/*.mjs' src/hermeneutic/hermes_agent_plugin.py src/hermeneutic/install_hook.py` — no match; control `git grep -c -E 'gate' -- claude-plugin/scripts/hermeneutic-gate.py` returns 7.
- `git grep -n -i -E 'created_at|updated_at|valid_from|valid_to|datetime|time\.time' -- src/hermeneutic/lessons.py` — no match; control `git grep -c -E 'revision' -- src/hermeneutic/lessons.py` returns 7.
- `git grep -n -i -E 'audit|history|event' -- src/hermeneutic/lessons.py` — no match.
- `git grep -n -i -E 'scope' -- src/hermeneutic/memory.py src/hermeneutic/compile.py src/hermeneutic/triples.py` — one hit, the `scope_creep` bucket regex at `compile.py:49`; control `git grep -c -i scope -- src/hermeneutic/lessons.py` returns 18.
- `git grep -n -E '\["status"\]|\.get\("status"\)' -- src` — `harvest.py:218` (accepted only) and `lessons.py:165`, `:198`, `:396`, `:455-478`; nothing reads a harvest `rejected` value.
- `git grep -n -E 'unlink|os\.remove|rmtree|\.pop\(|del ' -- src/hermeneutic/lessons.py` — the temporary file and the lock at `:282`, `:288`; no record is removed.
- `git grep -n -i -E 'mcp|fastmcp' -- src` — no match; control `git grep -c -i 'argparse' -- src/hermeneutic/cli.py` returns 20.
- `git grep -n -i -E 'arxiv|doi|zenodo' -- ':!evals'` — `.zenodo.json:26`, the software DOI; no paper.

## History

**2026-12-14** — [`661d728064ac65349b282169ef4deaa951d17bdd`](https://github.com/hermes-labs-ai/hermeneutic/commit/661d728064ac65349b282169ef4deaa951d17bdd) — first report, at the merge of pull request #91 dated 13 December 2026, package version 0.1.16a2. Three marks: `trust_state`, `scope_enforced` and `negative_eval`, on the lesson memory; `tombstone` and `human_review` withheld as near-misses ([section 9](#9-reliability-safety-and-trust)). Screened before reading: Claude Code and Codex plugin hooks and a Gemini hook run only the draft gate, `AGENTS.md` and `CLAUDE.md` were read as data, and one dependency file is inside the cooldown. Read with `git grep` and `sed`; nothing installed, built or run.
