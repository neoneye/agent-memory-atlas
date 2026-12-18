---
title: "Hermeneutic"
eyebrow: "Correction memory for coding agents: a lesson waits as a candidate until a reviewer's SSH signature activates it, and a revoked value stays refused when the logs are mined again"
description: "A Python CLI that keeps a user's correction as a scoped lesson, withheld until a reviewer signs it, and returns it for later similar instructions."
root: ../..
page_kind: system
source_name: "hermes-labs-ai/hermeneutic"
source_url: https://github.com/hermes-labs-ai/hermeneutic
archive_name: "hermes-labs-ai--hermeneutic"
revision: f891bfe254cfa857a2d6c4eccffb5136f6503537
revision_url: https://github.com/hermes-labs-ai/hermeneutic/commit/f891bfe254cfa857a2d6c4eccffb5136f6503537
analyzed_at: 2026-12-18
licence: "Apache-2.0 in LICENSE, agreeing with pyproject.toml, CITATION.cff, codemeta.json and .zenodo.json; no rider"
size: "5,232 lines of Python in 27 modules under src/hermeneutic; the lesson memory is lessons.py (588 lines), the corpus path triples.py (348), compile.py (405) and memory.py (142), the rest is the outgoing draft gate, its language adapters and the CLI"
activity: "120 commits from 9 July to 15 December 2026, 105 by Rolando Bosch under two author names and 12 by dependabot; package version 0.1.18a1, the lesson memory's preview"
tests: "408 test functions in 40 files (6,334 lines); tests/test_lessons.py holds 33 for the lesson memory"
capabilities: "tombstone, trust_state, scope_enforced, human_review, negative_eval"
capability_evidence:
  tombstone: "lesson memory, one JSON file per explicit --memory path | src/hermeneutic/lessons.py:477-489, :492-494, :515-528, :537-540, :236-245 | revoke keeps the record and marks every row with the same value; the value is the exact scope plus the lesson text after NFKC, case folding and removal of whitespace and most punctuation, and it ignores the corpus hash, the evidence id and the task examples. A review request for a record whose value is refused is rejected unless it is a reinstatement, which is a separately signed action for one id, and every load treats an active row with a refused value as revoked. Limits: learn stores the restated value as a candidate and the refusal acts at review and at load; a paraphrase is a new value; the mined corpus and the compile hook never consult it; refused rows count toward the 100-record cap | tests/test_lessons.py::test_reinstatement_is_one_exception_and_preserves_refusal"
  trust_state: "lesson memory, one JSON file per explicit --memory path | src/hermeneutic/lessons.py:170, :379, :427, :576-588, :236-245 | status is candidate, active or revoked; every learn writes candidate, whether the text is the source correction or a host interpretation; a signed confirm moves it to active; revoke sets revoked and keeps the record; recall_lessons skips every record whose status is not active. A load reads an active record whose source correction is clipped or of unknown length as candidate. Limit: a complete record stored as active by a release that predates signed review is returned with no signature | tests/test_lessons.py::test_source_candidate_requires_confirmation_and_no_duplicate_rule_authoring"
  scope_enforced: "lesson memory, one JSON file per explicit --memory path | src/hermeneutic/lessons.py:91-95, :427, :489 | every record carries an exact opaque scope label validated at write, recall_lessons compares it by string equality with the scope the caller passes, case included, and a revocation covers its own scope only. Limits: inspect_lessons lists every scope; the triples corpus behind recall and the compile hook carries no scope at all | tests/test_lessons.py::test_only_when_examples_drive_matching_and_scope_is_exact"
  human_review: "lesson memory, one JSON file per explicit --memory path | src/hermeneutic/lessons.py:379, :427, :531-545, :554-573, :576-588, src/hermeneutic/cli.py:784-791 | every learn writes candidate and context returns active only; confirm activates one record only with a detached OpenSSH signature over a request that binds the action, the record, the absolute store path, the store revision and the store SHA-256, verified by /usr/bin/ssh-keygen against the allowed-signers file at the store path plus .reviewers, for the literal principal reviewer. The package holds no key and no signing step, and no argument selects the verifier, the policy or the identity. Limits: the policy file and the unsigned status field sit in the directory learn and revoke write, with no ownership check, so a process that can write there can list its own key or set status by hand, and the separation is the host's file permissions; nothing records who signed | tests/test_lessons.py::test_approval_bound_to_store_revision_and_path"
  negative_eval: "lesson memory, one JSON file per explicit --memory path | tests/test_lessons.py:74-90, :481-498, :38-59 | an unconfirmed candidate must not be returned for an instruction that returns it once confirmed; with four lessons stored, a record whose value was revoked must not be returned even with its stored status hand-set to active, while a different lesson in the same scope is returned; a revoked lesson must not be returned for an instruction its active form matched. scripts/replay-atlas.py and scripts/check-lesson-demo.py repeat the candidate and revoked cases through the CLI in CI | tests/test_lessons.py::test_revocation_covers_preexisting_variants_preserves_scope_and_correction"
stack_storage: "files"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "Two kinds. A lesson: a user's correction kept verbatim or as host-written text, with an exact scope, up to eight task examples that drive matching, a status and a provenance block holding the source episode, its SHA-256s and the correction's recorded length. And a triple: one mined correction episode, prompt, assistant turn, correction and next turn, in a JSONL corpus"
  storage: "Lessons in one JSON file at an explicit path, capped at 100 records and 1 MiB, replaced atomically under an O_EXCL lock file with mode 0600, beside a host-written allowed-signers file at the same path plus .reviewers; triples in ~/.hermeneutic/triples.jsonl beside an embeddings.json index of Ollama nomic-embed-text vectors"
  retrieval: "Lessons: same-scope active records whose task examples share at least two terms and half of both term sets with the instruction, at most five. Triples: token overlap with IDF by default, cosine over the index or reciprocal rank fusion of both; the compile hook maps semantic hits to eight fixed advice strings by regex bucket"
  write: "Explicit CLI or Python calls: mine rewrites the triples corpus from session logs by correction regexes; learn copies one episode into a candidate, verbatim or with a host interpretation; confirm activates it with a reviewer's signature; revoke needs none. Nothing writes from a hook"
  update_delete: "Lessons are never deleted or edited; revoke keeps the record and refuses its normalised value in that scope for every later record, until a separately signed reinstatement of one id. Triples change only when the corpus is re-mined or edited by hand"
  scoping: "Lessons: an exact opaque scope string per record, compared by equality on the read path. Triples: none; one corpus per HERMENEUTIC_HOME, mined across every project directory the user points at"
  integration: "A CLI run through a shell, told to by project instructions; the docs give learn and confirm to a trusted host and context to the agent; an optional Claude Code UserPromptSubmit hook injects bucket advice from the triples corpus; Stop and after-agent hooks run only the draft gate"
  background: "None"
  trust: "Lessons carry candidate, active or revoked, filtered at read; both interpretations enter as candidate and activate only on a verified reviewer signature; context is wrapped in a usage note saying current instructions win and matches are not applicability"
  strengths: "Activation bound by signature to the exact record and the store's bytes; a revocation keyed on the scoped, normalised value that survives re-mining; a clipped or unknown-length correction cannot activate and is demoted at load; provenance with corpus and record SHA-256; file handling with symlink, size, identity and concurrent-writer checks; tests that pair each exclusion with a returned record"
  risks: "The reviewer policy and the unsigned status field live in the directory learn writes, so the gate is as strong as the host's file permissions; no record of who approved or when; a correction over 800 characters cannot become a lesson; revoked records fill the 100-record cap with no way to remove one; the compile hook injects across all projects with no scope, status or revocation check"
---

## 1. Executive Summary

Hermeneutic is a Python CLI and library, from Hermes Labs, that turns a user's
correction in a coding-agent log into a lesson a later agent can be handed. A
lesson keeps the correction text verbatim with its source episode and
fingerprints, waits as a `candidate`, and is returned only for an exact scope
and an instruction that shares words with its task examples. The notable part
is the approval: activation needs a reviewer's OpenSSH signature over the exact
record and the store's bytes, and a revoked value stays refused when the logs
are mined again. The weak part is where the trust sits. The reviewer list and
the unsigned status field are files in the directory the proposing process
writes, so the gate is as strong as the host's file permissions.

Two memories share the package. The lesson memory (`lessons.py`) is the
0.1.18a1 preview and the subject of this report. The corpus path mines
corrections into `~/.hermeneutic/triples.jsonl`, searches them on request, and
can inject lines from a set of eight fixed advice strings into every Claude Code prompt
through an optional hook. Its corpus has no scope, no status and no delete
verb, and it does not consult lesson revocations. The rest of the package is a
deterministic regex gate on outgoing drafts, which imports neither memory.

No paper is attached. `CITATION.cff` cites the software, `.zenodo.json` lists
DOI `10.5281/zenodo.21652316` as a related identifier, and the evaluations are
committed JSON receipts under `evals/`, read in
[section 10](#10-tests-evals-and-benchmarks).

## 2. Mental Model

**A lesson is a correction someone has vouched for, in one scope.** It is
not extracted. The host names an episode by position, `triple-id-N`, in a
mined corpus, and `learn` copies that episode's correction into a record with
the corpus's SHA-256, the line's SHA-256 and per-field truncation flags
(`src/hermeneutic/lessons.py:312-359`). The original instruction becomes the
lesson's one task example unless the host supplies `--when` (`:370-374`).

**Three states, and one way in.** Every `learn` writes `candidate`, whether
the text is the source correction (`source_verbatim`) or a host's
interpretation (`host_supplied`) (`:378-382`). `confirm` moves a candidate to
`active` only after a detached signature verifies (`:576-588`). `revoke` sets
`revoked` on the record and on every other record with the same value, and
keeps every field (`:515-528`). Nothing deletes a lesson. A revoked record
returns to `active` only through a reinstatement, which is a second kind of
signed request (`:539-542`, `:584-585`).

**Approval is a signature over bytes.** `review` prints a JSON request
holding the action, the whole record, the store's absolute path, its
revision, the SHA-256 of the whole store and the ids of refused records with
the same value (`:531-545`). A reviewer signs those bytes with
`ssh-keygen -Y sign`. `confirm` rebuilds the request under the update lock and
runs `/usr/bin/ssh-keygen -Y verify` against the allowed-signers file at
`<memory>.reviewers`, for the literal principal `reviewer` and namespace
`hermeneutic` (`:554-573`, `:579-582`). Any change to the store between review
and confirm changes the bytes, so the signature fails
(`tests/test_lessons.py:462-478`).

**A revocation is keyed on the value.** The value is the pair of exact scope
and lesson text after NFKC normalisation, case folding and removal of
whitespace and most punctuation; mathematical symbols and signed or decimal
digits are kept (`lessons.py:477-489`). It ignores the corpus hash, the evidence id and
the task examples. A review request is refused for any record whose value
matches a revoked or reinstated record, unless the request is a reinstatement
(`:537-540`), and every load treats an `active` row with a refused value as
`revoked` (`:238-242`). The same correction learned after a re-mine is a new
id and a new candidate that ordinary review cannot activate. A paraphrase is a
different value.

**Identity is content.** The id is a SHA-256 over version, interpretation,
scope, lesson text, task examples and provenance, and excludes status
(`:159-161`). Every load recomputes it and refuses a record whose content does
not match (`:213-214`), so an edit to a confirmed lesson's text invalidates
the store. Status is outside the hash and the signature is not kept, so the
file does not show that an `active` record was ever signed.

**Incomplete evidence cannot activate.** `mine` and `harvest` keep 800
characters of a correction and record its full length when it reaches 800
(`src/hermeneutic/triples.py:332-333`, `src/hermeneutic/harvest.py:185-186`).
A record whose correction was clipped, or is exactly 800 characters with no
recorded length, is refused at review under either interpretation
(`lessons.py:497-503`, `:532-534`). An `active` record of that kind is read as
`candidate` (`:243-244`). The one exception is a verbatim `active` record
flagged truncated, which fails validation for the whole store (`:210-212`).

**A triple is evidence, never a belief.** The corpus path keeps every mined
episode until the corpus is rewritten. Its review queue (`harvest`) has a
`pending`, `accepted` or `rejected` field that a person edits by hand in the
JSONL file, and `promote` appends the accepted rows to the corpus
(`src/hermeneutic/harvest.py:70`, `:218-250`). `promote` skips every row that
is not `accepted`, so `rejected` has the same effect as `pending` and leaves
no record (`:235-236`).

```mermaid
%% caption: A lesson reaches context only as active in an exact scope; activation needs a reviewer's signature over the record and the store's bytes, and a revoked value is refused for every later record that normalises to it
flowchart TD
  logs["Agent session logs<br/>Codex, Claude Code,<br/>OpenAI messages"]
  logs --> mine["mine, or harvest and<br/>promote: keep 800 chars,<br/>record the full length"]
  mine --> learn["learn: one episode,<br/>verbatim or host text"]
  learn --> cand["candidate"]
  cand --> req{"review: source complete<br/>and value not revoked<br/>in this scope?"}
  req -->|"clipped or<br/>length unknown"| stay["refused:<br/>stays candidate"]
  req -->|"value revoked"| rein["refused unless the<br/>request is a signed<br/>reinstatement"]
  req -->|"yes"| sig{"confirm: signature<br/>verifies against<br/>memory.reviewers?"}
  rein --> sig
  sig -->|"no"| stay
  sig -->|"yes"| act["active"]
  act -->|"revoke"| rev["revoked: record kept,<br/>value refused in scope"]
  cand -->|"revoke"| rev
  rev -.->|"same normalised text<br/>under any new id"| req
  act --> read{"context: status active,<br/>scope equal, terms<br/>shared with an example?"}
  read -->|"yes"| ctx["Up to five lessons<br/>with usage note"]
  read -->|"no"| none["Not returned"]
  mine --> hook["Optional prompt hook:<br/>whole corpus, no scope,<br/>no revocation check"]
```

## 3. Architecture

One Python package, `hermeneutic`, with no required runtime dependency
(`pyproject.toml:46`). It is a CLI (`src/hermeneutic/cli.py`) and the same
functions exported from `src/hermeneutic/__init__.py`. There is no server,
database or daemon, and no MCP server.

The lesson memory is one JSON file at a path the caller must name on every
call; its parent directory must exist and no component may be a symlink
(`src/hermeneutic/lessons.py:102-118`). The reviewer policy is a second file
beside it, `<memory>.reviewers`, in OpenSSH allowed-signers format. The
package reads it and the host writes it (`:560`,
`docs/lesson-memory.md:31-38`). The corpus path keeps `triples.jsonl` and
`embeddings.json` under `~/.hermeneutic`, or `HERMENEUTIC_HOME`
(`src/hermeneutic/compile.py:27`, `:402-405`).

Beside the memory sit the outgoing draft gate (`gates/regex.py`, eight
language adapters under `lang/`) and an optional caller-composed Router
(`router.py`, `gates/rubric.py`, `gates/twin.py`). Telemetry of gate fires
and compile injections is opt-in local JSONL (`telemetry.py`). The host
adapters are Stop hooks for Claude Code and Codex, an after-agent hook for
Gemini CLI, a Stop hook for Qwen Code, a Hermes Agent output transform and an
OpenClaw reply hook. Every one of those hooks runs the draft gate; none reads
or writes lesson memory.

### Deployment and ergonomics

Reading lessons needs nothing running: `pip install hermeneutic==0.1.18a1`
and a readable file. No API key, model or network is used, and a test asserts
that no socket opens (`tests/test_lessons.py:300-307`). Approving needs
OpenSSH: a signer with `ssh-keygen -Y sign`, and a verifier at the fixed path
`/usr/bin/ssh-keygen`, run with a ten-second timeout. Where that binary is
missing every confirmation fails closed (`lessons.py:566-573`).

The documented deployment is two accounts. A trusted host owns the store, its
directory, the policy and the installed code, runs `learn` and `confirm`, and
hands the agent `render_context` output; the reviewer's key stays on another
device or account (`docs/lesson-memory.md:20-25`, `:31-38`). The package
checks none of that.

Semantic and hybrid recall and the compile hook need a local Ollama with
`nomic-embed-text`; the hook returns no injection when it is absent
(`compile.py:337-340`). The store is human-readable JSON, but it is not
hand-repairable: editing a lesson's text breaks its id and every later call on
the file fails until the edit is undone (`tests/test_lessons.py:225-231`). A
crash mid-update leaves a lock file that must be removed by hand, as the error
message says (`lessons.py:267-271`). The docs warn that readers from older
releases reject a store or corpus carrying `correction_source_length` or
`reinstated` (`docs/lesson-memory.md:289-291`).

## 4. Essential Implementation Paths

**Capture.** `hermeneutic mine DIR --format codex|claude-code|openai` reads
session files, and for each user turn matching one of 19 correction regexes
(`^\s*no[\s,.!]`, `^\s*actually[,\s]`, `\bi said\b` and others) emits a
triple of the preceding prompt, the assistant turn, the correction and the
next assistant turn (`src/hermeneutic/triples.py:19-39`, `:262-266`,
`:276-336`). A user turn carrying a non-text block is treated as a gap, not
mined from its text part, and pairing stops at a gap (`:235-257`, `:301-303`).
The CLI opens `--out` for writing, so a re-mine rewrites the corpus
(`src/hermeneutic/cli.py:21`, `:41-64`).

**Teach.** `learn --triples --evidence triple-id-N --scope S --memory F
[--lesson T] [--when E ...]` → `_cmd_lesson_memory` → `learn_lesson`
(`cli.py:183-221`, `:762-769`; `src/hermeneutic/lessons.py:362-395`). `_provenance` reads
the whole corpus under the size cap on every call, validates each line strictly, including
each row's `correction_source_length`, and selects the Nth nonblank one
(`lessons.py:312-359`).

**Review and state change.** `review ID --memory F [--reinstate]` prints the
request bytes (`cli.py:204-207`; `lessons.py:548-551`). `confirm ID --memory F
--signature SIG [--reinstate]` and `revoke ID --memory F` each run a closure
inside `_update`, which takes an `O_EXCL` lock beside the file, loads and
validates every record, writes a temporary file, fsyncs it, checks that the
parent and the target are unchanged, `os.replace`s, and fsyncs the directory
(`lessons.py:264-309`, `:515-528`, `:576-588`). `revoke` takes no signature
(`cli.py:793-796`).

**Retrieve.** `context INSTRUCTION --scope S --memory F` → `render_context`
→ `recall_lessons` (`lessons.py:408-467`). It filters on status and scope
(`:427`), scores each task example by shared terms, and wraps the selection
in the `USAGE` text (`:42-48`). `--disabled` returns empty context without
opening the file (`:420-421`).

**Corpus search and injection.** `recall` → `memory.recall` with
`keyword`, `semantic` or `hybrid` (`src/hermeneutic/memory.py:76-142`).
`install-compile-hook` writes `~/.claude/hooks/hermeneutic-compile.py` and
registers it on `UserPromptSubmit`; it pipes each prompt to `hermeneutic
compile` and returns the output as `additionalContext`
(`src/hermeneutic/install_hook.py:27-66`, `:247-309`). `compile_prompt`
embeds the prompt, keeps vectors above the threshold, skips rows whose
correction is clipped or of unknown length, buckets each remaining hit by
regex over its correction text, drops unbucketed hits, and emits one line per
bucket (`src/hermeneutic/compile.py:289-375`, `:378-397`).

**Review queue.** `harvest` replays the draft gate over logs and classifies
turns; `promote` appends `accepted` records to a corpus and carries the
recorded length into the triple (`src/hermeneutic/harvest.py:124-191`,
`:218-250`; `cli.py:482-545`).

## 5. Memory Data Model

A lesson record has eight required keys and one optional key, and a load
rejects any other shape (`src/hermeneutic/lessons.py:164-184`, `:91-95`). The
required keys are `id`, `version` (1), `status`, `interpretation`, `scope` (up
to 128 characters, no control characters or edge whitespace), `lesson` (up to
1,200 characters), `when` (one to eight unique examples of up to 240) and
`provenance`. The optional one is `reinstated`, allowed only as `true` on an
`active` record. Provenance is `evidence`,
`corpus_sha256`, `record_sha256`, an `episode` snapshot of six fields with
per-field caps, a `truncated` flag per field, and an optional
`correction_source_length` that must agree with the snapshot and the flag
(`:31-34`, `:185-209`). The store wraps the list with `schema_version` and a
`revision` counter incremented on each change (`:217-229`, `:278`).

No field records when a lesson was learned, confirmed or revoked. The episode
snapshot keeps the source log's `timestamp` as text, which is the only time
in the record. There is no actor field, and the signature is not stored:
`confirm` writes `status` and, for a reinstatement, `reinstated`
(`:583-585`).

Scope is the only partition. It is an opaque label the host chooses; the
package assigns none and does not derive one from the working directory.
The corpus triple has six string fields, an optional integer
`correction_source_length`, and no scope, status or id beyond its line
position (`src/hermeneutic/triples.py:74-89`,
`src/hermeneutic/compile.py:187-232`).

## 6. Retrieval Mechanics

**Lessons are matched on task examples, never on the lesson text.** Terms are
casefolded letter runs of three or more, minus a stopword list
(`src/hermeneutic/lessons.py:35-41`, `:398-399`). An example qualifies when the instruction
and the example share at least `min(2, |query|, |example|)` terms and the
shared set covers at least half of each (`:434-440`). A single shared term
qualifies only when one side has one term, and is flagged `weak_match`
(`:443`). Ranking is the smaller coverage, then the shared count, then the id
(`:447-452`). Three lessons return by default and at most five (`:30`,
`:409`, `:417`).

The consequence is deliberate abstention. *"Wash up."* retrieves nothing for
a lesson taught on *"Do the dishes."*, while *"Buy dishes."* retrieves it as a
weak match, and a test pins both (`tests/test_lessons.py:103-118`).
Conflicting lessons are all returned and the usage note says not to choose
silently (`:153-158`).

**The corpus path ranks differently.** `recall` defaults to token overlap
with IDF over prompt plus correction, and returns previews of up to 800
characters of correction text, each labelled `correction_truncated` true,
false, or null for an 800-character row with no recorded length
(`src/hermeneutic/memory.py:14-73`, `:98`, `:127-141`). The compile hook uses only the
embedding arm, threshold 0.4 and `k` 5 at the CLI (`src/hermeneutic/cli.py:863-864`). It
never emits correction text: each bucket line is a fixed advice string, such
as *"do only what was asked; no volunteered orchestration or extra
refactors"*, with evidence ids appended (`src/hermeneutic/compile.py:40-57`, `:378-397`).

A correction that matches none of the eight bucket regexes cannot reach the
prompt, and neither can a clipped or unknown-length one (`compile.py:354-358`).
If the corpus changes after indexing, compile returns nothing until
`compile-index` is re-run (`:330-333`).

## 7. Write Mechanics

Every write is an explicit call. No hook, background pass or model writes a
lesson; `tests/test_lessons.py:300-307` asserts the lesson path opens no
socket. Writes block the caller for a file read, validate and replace, plus
one `ssh-keygen` subprocess on `confirm`. A lesson is retrievable when a
signed `confirm` returns.

Deduplication is by id only (`src/hermeneutic/lessons.py:387-389`). Two interpretations of
one episode are two lessons. The same correction text learned under a new
`--when`, or from a re-mined corpus, is a new candidate with a new id; its
value decides at review whether it can activate.

**The 100-record cap counts revoked records and unreviewed candidates.**
`learn` refuses at `len(store["lessons"]) >= MAX_LESSONS`, and revoked
records stay in the list (`:25`, `:390-391`). With no delete verb, the 101st
lesson ever taught to a file cannot be stored, and
`scripts/replay-atlas.py:41-59` fills a store with 100 revoked records and
checks the refusal. Making room means editing the JSON by hand. Removing a
whole record leaves the others' ids valid and removes that record's refusal
with it, since the refused set is computed from the rows present (`lessons.py:238`).

**A correction over 800 characters cannot become a lesson.** The miner
discards the text past 800 characters and keeps its length, and review
refuses a record with a clipped source under either interpretation
(`src/hermeneutic/triples.py:332-333`, `lessons.py:497-503`). The docs tell the user to obtain
a new, complete correction that fits (`docs/lesson-memory.md:283-285`). A
correction over 2,000 characters is not detected as one (`triples.py:263-264`).

The corpus is rewritten by `mine` and appended by `promote`. Neither
consults a lesson, and a lesson's `triple-id-N` names a position in the
corpus as it was. After a re-mine the same number may name another episode;
the stored snapshot and `record_sha256` keep the lesson's own evidence
intact.

### Operational cost

The lesson path is pure Python over one file of at most 1 MiB, with no model
call. The compile hook adds one Ollama embedding and a scan of every indexed
vector per prompt, under a four-second subprocess timeout
(`src/hermeneutic/install_hook.py:49-53`). Its injection is a few lines and sits in Claude
Code's per-prompt `additionalContext`, not the system prompt. Nothing rewrites
the store in the background.

## 8. Agent Integration

**The docs separate a trusted host from the agent, and the package cannot.**
The recipe needs a host with shell-tool access and gives the agent one
standing instruction, to run `hermeneutic context '<current instruction>'
--scope ... --memory ...` before acting
(`integrations/lesson-context.md:5-7`, `:28-42`). `learn`, `review`, `confirm`
and `revoke` are subcommands of the same binary (`src/hermeneutic/cli.py:762-796`).
`AGENTS.md`, addressed to *"AI coding agents and host applications"*, tells an
agent to leave approval to a human reviewer and never to replace the policy,
reach the signing key or edit the memory file (`AGENTS.md:3-4`, `:21-24`).
That is a request to the model. What holds without it is that `confirm` fails
for a caller with no listed key; what needs the operating system is in
[section 9](#9-reliability-safety-and-trust).

**What reaches a prompt automatically is the corpus path, not lessons.** The
README says *"No automatic global host hook is installed"* for lessons
(`README.md:140`). The optional `install-compile-hook` is the one automatic
injection, and it reads the scope-free corpus.

Adapting it to another host costs a shell tool and an instruction. The
Python API takes the same arguments, and `render_context` returns the
`context` string and the full matches for a host to insert or not.

## 9. Reliability, Safety, and Trust

**Provenance is strong; approval leaves no record.** Every lesson carries
the bytes it came from, fingerprinted, and a host can check
`record_sha256` against the corpus. `interpretation` records whether the text
is the user's correction or someone's reading of it. What the record does not
say is who approved it or when: the signature is verified and discarded
(`src/hermeneutic/lessons.py:582-585`).

**`human_review`: present, on a boundary the host must supply.** A lesson
waits as `candidate`, the read path returns `active` only, and the one
transition to `active` runs after a signature check the caller cannot
redirect: the verifier path, the principal and the namespace are literals,
and the policy path is derived from the store path (`:427`, `:554-573`,
`:582-583`). `--lesson` does not skip the queue; it writes `candidate` too
(`:379`). The package ships no key and no signing step. The only code in the
tree that signs is a pytest fixture and two CI scripts, each generating a
disposable key beside a temporary store (`tests/conftest.py:10-24`,
`scripts/check-lesson-demo.py:110-134`, `scripts/replay-atlas.py:70-88`). An
agent that reaches the CLI through its shell holds the verb and not what the
verb demands.

**Where that stops.** The policy and the status field are plain files in the
directory `learn` and `revoke` must write, with no owner or mode check and no
stored signature (`lessons.py:560`, `:266-293`). A process with write access there can
list its own key as `reviewer`, or set `"status": "active"` by hand on a
complete, unrevoked candidate, which the load accepts (`:170`, `:236-245`).
The docs say so, add rollback of the store to the list, and say the signature
*"cannot prove that a person read them"* (`docs/lesson-memory.md:40-47`). An
agent that runs `learn` itself has that write access, so the mark rests on the
two-account deployment the docs prescribe.

**`tombstone`: present.** The record of the rejection is the revoked row, the
key is the scoped value and not the row's id, and the check sits between a
re-learned candidate and activation (`lessons.py:477-489`, `:537-540`). A test revokes
a lesson, reinstates that one id, restates the text under a new id with a
full-width first letter, upper case, an ellipsis and a zero-width space, and
asserts that an ordinary review request for the new record is refused
(`tests/test_lessons.py:442-453`). A reinstatement is a separately signed
action for one id and does not clear the value (`lessons.py:492-494`). The
re-mined case, where the corpus hash and the row position change, runs in CI
through `scripts/replay-atlas.py:115-143` and not in pytest.

The key has limits. The refusal acts at review and at load, not at `learn`,
so each restatement is stored as a candidate and takes one of the 100 slots.
Stripping punctuation merges distinct terms, and the docs give `C#` and `C`
(`docs/lesson-memory.md:123-124`). A paraphrase is a new value. A host
interpretation and the verbatim correction of one episode are different
values, so revoking one leaves the other reviewable. The refusal covers
lessons only: the revoked correction stays in the mined corpus, where `recall`
returns it and the compile hook can count it toward a bucket
(`docs/atlas-reassessment.md:71-75`).

**Declining to sign leaves no record.** A candidate a reviewer does not
approve stays `candidate`. Only `revoke` writes a refusal, and `revoke` needs
no signature (`lessons.py:515-528`, `src/hermeneutic/cli.py:793-796`). Any process with write
access can refuse a value, and undoing that takes a signed reinstatement.

**Prompt-injected memories.** A mined correction is whatever a user turn
said after a regex matched. A reviewer sees it in the request before signing.
The usage note frames returned lessons as *"historical context"* and says
current instructions take precedence (`lessons.py:42-48`), which is a request
to the model. The compile hook injects only fixed advice strings, so nothing
from the logs reaches the prompt as text.

**Scope.** Lesson reads compare scope exactly, case included
(`tests/test_lessons.py:145-150`), and a revocation in one scope leaves the
same text active in another (`:486-490`). `inspect_lessons` returns every
scope, and the corpus path has none: the documented Claude Code setup mines
`~/.claude/projects/*/` into one corpus, so the compile hook draws on every
project's corrections for every prompt (`integrations/claude-code.md:88-94`).
Because the hook injects only bucket advice and evidence ids, what crosses
projects is the advice choice, not the text. `recall` returns correction
text from the whole corpus.

**Truncation is recorded where it happens.** `mine_file` and `harvest_file`
cut a correction to 800 characters and write `correction_source_length` when
the source reached 800, `promote` carries it into the triple, and
`_provenance` derives the `truncated` flag from it (`src/hermeneutic/triples.py:332-333`,
`src/hermeneutic/harvest.py:185-186`, `:248`, `lessons.py:345-347`). An intact 800-character
correction is recorded as length 800 and can be confirmed. A row of exactly
800 characters with no length is what a clipped correction looks like in a
corpus mined before the count existed. A verbatim `learn` refuses it, and a
stored record of that shape cannot be confirmed (`:343-344`, `:501-502`).

The count is a field in the corpus file, so it describes what a cooperating
miner saw. A corpus written by another tool, or a correction shortened below
800 characters before ingest, carries no signal, as the docs say
(`docs/lesson-memory.md:286-287`). The package has two producers of triples,
`mine_file` and `promote`, and both write the count (`triples.py:327-335`,
`harvest.py:242-250`).

**File safety is thorough.** Reads refuse symlinks in any path component,
hard-linked files, oversize input and a file that changed during the read;
writes are atomic, mode `0600`, and detect a concurrent writer before
replacing (`lessons.py:98-156`, `:255-309`). Tests cover each case
(`tests/test_lessons.py:176-297`). The policy and the signature are read
through the same checks (`lessons.py:560-561`).

**Bitemporal and audit: no.** No lesson field holds a time, and the store
keeps only current status plus a revision counter. No event record of
`learn`, `confirm` or `revoke` exists, and the docs call the signature check
*"not a signed history"* (`docs/lesson-memory.md:44-45`). Telemetry, when
enabled, records gate fires and compile injections, not lesson mutations
(`src/hermeneutic/telemetry.py:191`, `:225-247`).

## 10. Tests, Evals, and Benchmarks

Read only. I installed, built and ran nothing from the repository; two of its
dependency files were inside the screening cooldown. The suite is 408 test
functions in 40 files. `tests/test_lessons.py` covers the lesson state
machine, signed approval, value-keyed revocation, the correction-length
boundary, matching thresholds, scope, provenance, malformed stores, symlinks,
concurrent writers, atomic failure and CLI error output. Its signing fixture
generates an ed25519 key and calls `ssh-keygen` (`tests/conftest.py:10-24`),
so those cases need OpenSSH on the runner.

**Negative retrieval cases, each with a control.**
`test_source_candidate_requires_confirmation_and_no_duplicate_rule_authoring`
asserts that an instruction sharing three terms with the lesson's example
returns nothing while the lesson is a candidate, and returns it once a signed
confirm lands (`tests/test_lessons.py:74-90`).
`test_revocation_covers_preexisting_variants_preserves_scope_and_correction`
stores four lessons, revokes one, sets its case-swapped twin to `active` by
hand in the file, and asserts that recall returns exactly the one different
lesson in that scope (`:481-498`). The excluded record is missing from a
populated result. `test_learn_context_inspect_revoke_preserves_provenance`
returns the active lesson, revokes it, and asserts the next recall is empty
(`:38-59`).

`test_incomplete_legacy_activations_remain_inspectable_but_inert` hand-writes
an `active` record with a clipped or unknown-length source and asserts that
context is empty and inspection shows `candidate` (`:501-521`). The scope
case at `:145-150` has no positive control in its own test; the same fixture
and query match in `test_no_network_and_no_implicit_corpus_learning`
(`:300-307`).

**Approval.** `test_approval_bound_to_store_revision_and_path` asserts that
an unsigned `confirm_lesson` raises, that a signature made for one store
fails on a byte-identical copy at another path with the same policy, and that
it fails after another `learn` changes the store (`:462-478`). The pytest
suite generates one key and lists it in the policy
(`tests/conftest.py:13-18`), so none of its refusals is for an unlisted
signer; `scripts/replay-atlas.py:104` signs with a second key and expects a
refusal. Both scripts' unsigned probe calls `confirm` without `--signature`,
which the argument parser rejects before `confirm_lesson` runs
(`src/hermeneutic/cli.py:791`, `scripts/check-lesson-demo.py:291-292`,
`scripts/replay-atlas.py:103`).

**The correction-length boundary.**
`test_extracted_correction_confirmation_boundary` is two routes by three
lengths, six cases (`tests/test_lessons.py:346-393`). Each writes a synthetic
Claude Code session whose correction is 799, 800 or 801 characters, mostly
non-ASCII, and takes it through `mine_file`, or through `harvest_file`, an
`accepted` queue row and `promote`. Each case asserts five things:

- the triple holds the first 800 characters and survives a JSON round trip;
- the length field is absent at 799 and equals the source length at 800 and
  801;
- corpus `recall` labels the row truncated only at 801;
- at 799 and 800 a signed confirm activates the verbatim candidate;
- at 801 `confirm` raises on the truncated source with the store bytes
  unchanged, and a host interpretation of the same evidence is a candidate
  whose `confirm` raises too.

The 801 `confirm` calls carry no signature. They test the truncation refusal
because the completeness check precedes verification (`src/hermeneutic/lessons.py:532-534`,
`:581-582`). The cases use the default `claude-code` reader and call the
library. `scripts/replay-atlas.py` takes an over-length correction through
the `mine` command with the `openai` reader, and through `harvest_file` and
`promote` in process (`scripts/replay-atlas.py:96`, `:121-122`, `:148-170`).
`test_unmarked_boundary_requires_interpretation_and_previous_candidate_is_revocable`
covers the 800-character row with no count (`tests/test_lessons.py:396-422`),
and `tests/test_compile.py:733-747` asserts that compile advice excludes
clipped and unknown-length rows while semantic `recall` returns them
labelled.

**The project's replay of this atlas.** `docs/atlas-reassessment.md` cites the
atlas report on this repository and tabulates seven probes across three
revisions (`docs/atlas-reassessment.md:3-7`, `:36-44`). `scripts/replay-atlas.py` is the script behind
the table, with one expectation profile per revision (`scripts/replay-atlas.py:62-63`, `:180`). CI
installs the built wheel and runs it and
`scripts/check-lesson-demo.py --current-regression`
(`.github/workflows/ci.yml:88-96`).

**Committed evaluation receipts, read as data.** The frozen Codex
comparison completed its three positive tasks 3/3 with memory and 3/3
without (`evals/lesson-transfer/fresh-agent-results.json`, summarised at
`README.md:150-153`). A counterfactual case went from 0/1 to 1/1 exact
completion with a confirmed lesson (`README.md:155-160`). Those receipts
predate signed review: `protocol.json` pins SHA-256s of `lessons.py` and
`cli.py`, and a test asserts that the files at this commit do not match them
(`evals/lesson-transfer/protocol.json:50-55`,
`tests/test_lesson_demo.py:118-122`,
`evals/lesson-transfer/README.md:49-52`).

The public retrieval regression, at package 0.1.15 over 12 synthetic
episodes, records keyword recall finding the target in 15 of 18 positive
trials and returning nothing in 4 of 8 negative ones
(`evals/correction-memory/public/results.json`). The leave-one-out run of the
compile hook reports 88 same-bucket hits in 104 trials on a 346-triple private
corpus that is not committed (`evals/leave-one-out/RESULTS.md:7-18`). The
internal corpus results say the same about their source: *"Source logs,
corpus and query cases remain private"* (`evals/correction-memory/RESULTS.md:5-7`).

The READMEs label every result synthetic or private and say none
establishes general effectiveness. Three things are exercised only by
`scripts/replay-atlas.py`, which CI runs and pytest does not: a revoked value
after the corpus is re-mined, a signature from an unlisted key, and the
100-record cap.

## 11. For Your Own Build

### Steal

- **Keep the user's correction verbatim as the default lesson,** and make a
  rewritten interpretation a separate, attributed kind that passes the same
  review.
- **Sign the store, not the record.** The review request carries the store's
  revision and digest, so an approval cannot be replayed after anything
  changes, and a reinstatement is a different signed action from an approval.
- **Key the refusal on the scoped, normalised value,** and check it at
  activation and at load, so a restated or hand-activated copy is refused
  whatever id it carries.
- **Record the source length at ingest,** and refuse to activate from a
  clipped or unknown-length source, including through an interpretation.
- **Hash the content into the id and leave status out of the hash.** A
  confirmed lesson cannot be edited into something else and stay confirmed.
- **Match on task examples, not on the lesson,** with a floor on shared
  terms and coverage. Abstaining on a paraphrase is cheaper than injecting
  the wrong lesson.
- **Inject a fixed vocabulary, not retrieved text,** where the read is
  automatic. The compile hook's eight advice strings cannot carry an
  injected instruction from a log.

### Avoid

- **A trust root in the directory the producer writes.** The reviewer list
  and the status field are files beside the store, and nothing in the package
  checks who owns them.
- **An approval that leaves no trace.** Status is outside the id and the
  signature is discarded, so a hand-set `active` and a signed one are the
  same bytes.
- **A cap that counts revoked records and refused candidates, with no way to
  retire one.** The store fills with refusals.
- **Two memories with different rules in one package.** The lesson store is
  scoped, reviewed and revocable; the corpus behind the prompt hook is none of
  the three.

### Fit

This suits a developer or team willing to run the store under a second
account, or on a host the agent cannot write, and to sign each lesson by
hand. In that deployment it gives a small, inspectable set of corrections
with a refusal that survives re-mining. In one account, with the agent
holding a shell, the boundary is absent, as the project's docs say of any
process that can replace the trusted files
(`docs/atlas-reassessment.md:63-64`). It is not a recall system: lexical
matching on a few examples misses most paraphrases by design, the store holds
a hundred records including retired ones, and a correction longer than 800
characters has to be restated shorter before it can be taught. Anyone who
must show afterwards who approved a lesson needs an event record this store
does not keep.

## 12. Open Questions

- Will the store record who approved a lesson, by keeping the signature or a
  signer fingerprint beside the status?
- Should `learn` refuse a restated revoked value outright, so refused
  candidates do not use capacity?
- Will the policy and the store get an ownership or mode check, or does the
  two-account deployment stay a documented requirement?
- Will the compile hook gain a scope and consult revocations, or be retired
  in favour of lessons?
- How is a full store meant to be cleared once revoked records reach the cap?
- Is 800 characters the ceiling for a lesson's source, or will a longer
  correction be kept whole?
- Will the frozen Codex runs be repeated against the signed-review code?

## Appendix: File Index

- **Lesson memory:** `src/hermeneutic/lessons.py` (`learn_lesson`,
  `review_request`, `confirm_lesson`, `revoke_lesson`, `recall_lessons`,
  `render_context`, `inspect_lessons`, `_update`, `_provenance`,
  `_lesson_id`, `_value`, `_request`, `_verify_review`, `_incomplete`,
  `_load_at`), `docs/lesson-memory.md`, `integrations/lesson-context.md`.
- **Corpus, search and injection:** `src/hermeneutic/triples.py`,
  `src/hermeneutic/memory.py`, `src/hermeneutic/compile.py`,
  `src/hermeneutic/install_hook.py`.
- **Review queue:** `src/hermeneutic/harvest.py`.
- **CLI:** `src/hermeneutic/cli.py`.
- **Host adapters (draft gate only):** `claude-plugin/`, `codex-plugin/`,
  `hooks/hooks.json`, `integrations/gemini-cli/`, `integrations/openclaw/`,
  `src/hermeneutic/hermes_agent_plugin.py`.
- **Tests and evals:** `tests/test_lessons.py`, `tests/conftest.py`,
  `tests/test_compile.py`, `tests/test_triples.py`, `tests/test_harvest.py`,
  `tests/test_lesson_demo.py`, `scripts/check-lesson-demo.py`,
  `scripts/replay-atlas.py`, `docs/atlas-reassessment.md`,
  `evals/lesson-transfer/`, `evals/correction-memory/`,
  `evals/leave-one-out/`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E 'learn_lesson|confirm_lesson|revoke_lesson|render_context|recall_lessons|review_request' -- ':!tests' ':!docs' ':!*.md'` — `__init__.py` exports, `cli.py:186-213`, the definitions in `lessons.py` and `scripts/replay-atlas.py`; no hook or background caller.
- `git grep -n -E 'lessons|"context"|learn' -- claude-plugin codex-plugin hooks 'integrations/*.py' 'integrations/*/*.py' 'integrations/openclaw/*.ts' 'integrations/openclaw/*.mjs' src/hermeneutic/hermes_agent_plugin.py src/hermeneutic/install_hook.py` — no match; control `git grep -c -E 'gate' -- claude-plugin/scripts/hermeneutic-gate.py` returns 7.
- `git grep -n -i -E 'lessons|revok' -- src/hermeneutic/compile.py src/hermeneutic/memory.py src/hermeneutic/triples.py src/hermeneutic/harvest.py src/hermeneutic/install_hook.py` — no match; control `git grep -c -i -E 'triple' -- src/hermeneutic/compile.py` returns 62.
- `git grep -n -E 'from hermeneutic\.(lessons|triples|compile|memory|harvest)' -- src/hermeneutic/gates src/hermeneutic/report.py src/hermeneutic/response_gate.py src/hermeneutic/router.py` — no match; control, the same pattern over `src/hermeneutic/cli.py`, returns 3.
- `git grep -n -E 'reviewers' -- src` — `lessons.py:560`, the read, and `:573`, an error message; nothing under `src` writes the policy.
- `git grep -n -E 'ssh-keygen' -- src tests scripts` — under `src`, only `lessons.py:567` with `-Y verify`; key generation and `-Y sign` at `tests/conftest.py:13`, `:20`, `scripts/check-lesson-demo.py:118`, `:129` and `scripts/replay-atlas.py:72`, `:83`; `tests/test_first_success_recipe.py:226` asserts a docs string.
- `git grep -n -E 'Triple\(' -- src` — `triples.py:327` (`mine_file`), `harvest.py:242` (`promote`) and `compile.py:231` (the loader); no third producer.
- `git grep -n -i -E 'created_at|updated_at|valid_from|valid_to|datetime|time\.time' -- src/hermeneutic/lessons.py` — no match; control `git grep -c -E 'revision' -- src/hermeneutic/lessons.py` returns 8.
- `git grep -n -i -E 'audit|history|event' -- src/hermeneutic/lessons.py` — one hit, a comment at `lessons.py:493`; no event record.
- `git grep -n -i -E 'lesson' -- src/hermeneutic/telemetry.py` — no match; control `git grep -c -i -E 'compile' -- src/hermeneutic/telemetry.py` returns 7.
- `git grep -n -i -E 'scope' -- src/hermeneutic/memory.py src/hermeneutic/compile.py src/hermeneutic/triples.py` — one hit, the `scope_creep` bucket regex at `compile.py:49`; control `git grep -c -i scope -- src/hermeneutic/lessons.py` returns 20.
- `git grep -n -E '\["status"\]|\.get\("status"\)' -- src` — `harvest.py:235` (accepted only) and twelve lines of `lessons.py` between `lessons.py:170` and `:583`; nothing distinguishes a harvest `rejected` value from `pending`.
- `git grep -n -E 'unlink|os\.remove|rmtree|\.pop\(|del ' -- src/hermeneutic/lessons.py` — the temporary file and the lock at `lessons.py:303`, `:309`, and three `.pop(` calls on the `reinstated` and `correction_source_length` keys at `:244`, `:331`, `:524`; no record is removed.
- `git grep -n -E 'st_uid|getuid|geteuid|st_mode|chown|chmod|S_IMODE|st_nlink|0o[0-7]+' -- src/hermeneutic/lessons.py` — `lessons.py:138`, the regular-file and single-link test, and the `0o600` create modes at `:269` and `:286`; no owner or permission check on the store or the policy.
- `git grep -n -E 'capacity|MAX_LESSONS|range\(100\)' -- tests` — no match; control `git grep -c -E 'MAX_LESSONS' -- src/hermeneutic/lessons.py` returns 4.
- `git grep -n -E 'replay-atlas' -- tests` — one hit, `tests/test_installed_smoke_contract.py:24`, which asserts that the workflows name the script; no test runs it.
- `git grep -n -E 'mine_file|mine_dir|corpus_sha256' -- tests/test_lessons.py` — `tests/test_lessons.py:43`, `:351`, `:361`; the miner is called only in the boundary test, so no pytest case changes the corpus under a revoked lesson.
- `git grep -n -i -E 'mcp|fastmcp' -- src` — no match; control `git grep -c -i 'argparse' -- src/hermeneutic/cli.py` returns 20.
- `git grep -n -i -E 'arxiv|bibtex|@article|@misc' -- .` — no match. `git grep -n -i -E 'arxiv|doi|zenodo' -- ':!evals'` — `.zenodo.json:26`, `:28`, the related DOI, and three mentions of the Zenodo metadata file in `CHANGELOG.md`, `pyproject.toml` and `scripts/check-release.py`; no paper.

## History

**2026-12-18** — [`f891bfe254cfa857a2d6c4eccffb5136f6503537`](https://github.com/hermes-labs-ai/hermeneutic/commit/f891bfe254cfa857a2d6c4eccffb5136f6503537) — six commits on, package version 0.1.18a1, read at the maintainer's request in [neoneye/agent-memory-atlas#43](https://github.com/neoneye/agent-memory-atlas/issues/43). Five marks, up from three: `tombstone` and `human_review` are awarded ([section 9](#9-reliability-safety-and-trust)). Four published criticisms stopped being true: `learn --lesson` writes `candidate`, `confirm` needs a reviewer's signature, a revocation is keyed on the scoped value and not on the record's bytes, and `mine` and `harvest` record a clipped correction's length. Two statements in the issue describe commit `8457c11` and differ at this pin: an interpretation of a clipped source cannot activate, and clipped lessons stored as `active` read as `candidate`. Two errors in the first report are corrected: the DOI is in `.zenodo.json` and not in `CITATION.cff`, and the abstention the test pins is *"Wash up."*. Two dependency files inside the cooldown; nothing installed, built or run.

**2026-12-14** — [`661d728064ac65349b282169ef4deaa951d17bdd`](https://github.com/hermes-labs-ai/hermeneutic/commit/661d728064ac65349b282169ef4deaa951d17bdd) — first report, at the merge of pull request #91 dated 13 December 2026, package version 0.1.16a2. Three marks: `trust_state`, `scope_enforced` and `negative_eval`, on the lesson memory; `tombstone` and `human_review` withheld as near-misses ([section 9](#9-reliability-safety-and-trust)). Screened before reading: Claude Code and Codex plugin hooks and a Gemini hook run only the draft gate, `AGENTS.md` and `CLAUDE.md` were read as data, and one dependency file is inside the cooldown. Read with `git grep` and `sed`; nothing installed, built or run.
