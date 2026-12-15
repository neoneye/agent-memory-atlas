---
title: "kgai"
eyebrow: "A coding-agent decision log, event-sourced into a Kuzu element graph and synced through write-once S3 segments"
description: "A Claude Code, Codex and Gemini CLI plugin that records coding decisions as hash-chained events and projects them into an element graph the agent queries."
root: ../..
page_kind: system
source_name: "kgaidev/kgai"
source_url: https://github.com/kgaidev/kgai
archive_name: "kgaidev--kgai"
revision: 189a0637e4ffad72839a1afee113b77860799800
revision_url: https://github.com/kgaidev/kgai/commit/189a0637e4ffad72839a1afee113b77860799800
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, copyright 2026 kgai maintainers; no rider. The README states the bundled Kuzu Go binding and libkuzu are MIT"
size: "10,719 lines of non-test Go under src (the largest files are reads.go at 1,193 lines, store.go at 987 and engine.go at 864), five shell hooks, a TypeScript Claude Code mod and a read-only VS Code extension"
activity: "203 commits from 28 June 2026 to 13 December 2026, 202 of them authored as kgai maintainers; plugin version 1.8.6"
tests: "140 Go test functions in 17 files, run by CI with go test ./...; shell suites for the installer and hooks; TypeScript tests for the mod and the editor extension"
capabilities: "audit_log, negative_eval"
capability_evidence:
  audit_log: "the decision log, one NDJSON shard per install, the only source the element graph is built from | src/internal/store/store.go:910-947, src/internal/engine/engine.go:105-203, src/internal/event/event.go:31-43 | every graph mutation is one decision event appended by Store.Append with the shard's previous hash as parent, a content hash, an actor from the install's config and a Lamport stamp; the Kuzu projection is rebuilt from the log, and replay skips any event whose hash or decision id does not verify. Limit: sync's retired-shard reconciliation rewrites a copied store's old shard to the remote's version and re-records the unpushed tail under the current identity with fresh hashes and Lamports, and writes no record of the replacement (src/internal/remote/objectsync.go:190-231) | TestEventHashVerify, TestObjectSyncRejectsTamperedSegment"
  negative_eval: "kg context, the recall path the skill tells the agent to read before changing code | src/internal/engine/context_test.go:16-75 | TestContextReturnsOnlyHeadDecisions records a decision, supersedes it on the same element, asserts the element is returned, that its why list holds exactly one entry and that it is the new title, then asserts history still holds both; the superseded decision must not appear in a populated result. kg search is not covered and returns superseded decisions unmarked | TestContextReturnsOnlyHeadDecisions"
stack_storage: "files, graph"
stack_retrieval: "lexical, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A decision: title, rationale, author, refs and a list of mutations (upsert_element, add_link, retire_link, set_prop) over a graph of domain elements keyed by a hash of kind and name"
  storage: "Per-install append-only NDJSON shards under the store's log directory, hash-chained per shard; graph.kuzu, an embedded Kuzu property graph rebuilt from the log; one store per project by default, or one store shared by repositories that opt in"
  retrieval: "Lexical scoring with IDF, camelCase splitting and one-edit fuzzy tokens over element names, props and decision texts; kg context adds each element's links and its current head decisions; kg history walks one element's decisions; kg as-of replays the log up to a date"
  write: "The agent runs kg ingest through its shell, told by a skill and a Stop hook to record structural decisions without asking; the engine resolves names, supersedes every target element's head decisions and appends one event per decision under a store-wide flock"
  update_delete: "No edit or delete verb: a correction is a new decision that takes authority over the element and supersedes its heads; retire_link removes a live edge and the log keeps the decision; elements are never removed; a byte-identical re-decision is a no-op"
  scoping: "Physical: one store directory per project, or one shared store for every repository whose approved .kgairc names it; no project, repository or user key on any record or query"
  integration: "Claude Code and Codex plugin from one hooks.json, a Gemini CLI extension, a skill and eight slash commands over the kg CLI; an optional Claude Code mod that asks a forked side question at turn end; a read-only VS Code reader"
  background: "kg sync --auto after every turn and at session start, throttled to one attempt a minute; a full projection rebuild when pulled events interleave or a retired shard was rewritten"
  trust: "Head versus superseded is derived from SUPERSEDES edges, and context serves heads only; two heads on one element is a listed conflict; no status field, no human gate, author is caller-supplied text"
  strengths: "An event-sourced, hash-chained decision log with deterministic replay and write-once S3 segments; supersession computed by the engine from graph state; a committed test that a superseded decision stays out of context; a vendor benchmark whose summary recomputes from the committed run files"
  risks: "kg search returns superseded decisions with no status; one clock, so a back-dated import answers as-of reads as if known then; no erasure path for a secret in a rationale; the agent can run kg trust and approve a cloned config, which only skill prose forbids"
---

## 1. Executive Summary

kgai is a team decision memory for coding agents. The agent records each
structural choice as a decision: a title, a rationale and mutations over a
small graph of domain elements such as `feature:Invoice`. Each decision is one
hash-chained event in an append-only per-install NDJSON shard, projected into
an embedded Kuzu graph, and synced between teammates as write-once S3 objects.
The notable part is that the engine computes supersession itself: a decision
that changes an element supersedes that element's current head decisions,
and the recall path serves heads only, under a committed test. The weak part
is the second read path. `kg search` returns superseded decisions with no
status, the log keeps one clock, and nothing can erase a recorded rationale.

It ships as a plugin for Claude Code and Codex from one manifest, plus a
Gemini CLI extension. A skill and a Stop hook make the agent record without
asking. Reading is tool-mediated: the skill tells the agent to run
`kg search` or `kg context` before a non-trivial change, and no hook injects
decisions at session start. The repository ships a vendor run on SDE-bench
whose committed per-task files reproduce its summary.

## 2. Mental Model

**A decision is the memory unit, and it is a command, not a fact.** It
carries mutations over the element graph, and the live graph is whatever the
log's decisions leave behind (`src/internal/event/event.go:45-63`). An element
is identified by a hash of normalised kind and name, so two writers naming
`feature:Invoice` converge on one node (`event.go:131-135`). A decision's id
hashes its title, rationale, author and mutations, so an identical
re-recording is a no-op (`event.go:137-146`).

**Authority decides what a decision governs.** `set_prop`, an
`upsert_element` that creates the element or sets props, and the `from` side
of a link make a decision the new authority on that element. A bare upsert of
an existing element is provenance only: a note or recorded dead end that
supersedes nothing (`src/internal/engine/engine.go:337-345`). At ingest the
engine supersedes every head decision of every target element, computed
against the writer's local graph (`engine.go:390-405`).

**A decision has three derived states and none is stored.** It is a head on
an element while no later authority decision on that element supersedes it
(`engine.go:502-518`). It is superseded once one does. An element with two
heads is a conflict, which arises when teammates decide concurrently and sync
(`src/internal/engine/reads.go:55-84`). One decision taking authority again
supersedes both heads and resolves it, and the branch stays in history.
Nothing in the system ever rejects, expires or deletes a decision.

**Truth is the head.** `kg context` shows an element's head decisions with
their rationale as the reason the code looks as it does
(`reads.go:575-611`). `kg history` shows all of them, current and superseded,
and `kg as-of` replays the log to a date (`reads.go:662-735`).

```mermaid
%% caption: a decision supersedes the heads of the elements it takes authority over; context serves heads only, while search returns every decision with no status
flowchart TD
  agent["Agent shell:<br/>kg ingest"]
  agent --> resolve["Resolve names,<br/>refuse a kind clash"]
  resolve --> auth{"Takes authority<br/>on an element?"}
  auth -->|"set_prop, props,<br/>new element, link from"| sup["Supersede that<br/>element's heads"]
  auth -->|"bare upsert<br/>of existing"| prov["Provenance only:<br/>note or dead end"]
  sup --> append["Append event:<br/>parent hash, Lamport,<br/>recorded_at now or date"]
  prov --> append
  append --> shard["log/installId.ndjson<br/>one writer per shard"]
  shard --> proj["Replay into graph.kuzu,<br/>unverified events skipped"]
  proj --> ctx["kg context:<br/>head decisions only"]
  proj --> srch["kg search:<br/>every decision,<br/>no status shown"]
  proj --> hist["kg history:<br/>all, head marked"]
  s3["kg sync: write-once<br/>S3 segments per install"]
  shard --> s3
  s3 -->|"retired shard diverged"| rew["Rewrite retired shard,<br/>re-emit unpushed tail"]
  rew --> shard
```

## 3. Architecture

One Go binary, `kg`, does everything, with every command printing JSON
(`src/main.go:51-101`). The store is a directory: `log/<installId>.ndjson`
shards, `kg.config.json` with the install id, actor and remote, and
`graph.kuzu`, the derived Kuzu database (`src/internal/store/store.go:1-11`).
Writes take a store-wide `flock`; reads open the graph read-only
(`src/internal/engine/engine.go:80-101`). By default the store is
`<project>/.kgai/store`, added to the project's `.gitignore`
(`store.go:155-170`, `:270-272`).

Sync transports are chosen by URL scheme. S3 is the supported one: each push
uploads `segments/<install>/<seq>-<count>.ndjson` with `If-None-Match: *`, so
a segment is written once (`src/internal/remote/s3.go:126-135`). A git
transport commits the store and union-merges, documented as experimental
(`src/internal/remote/git.go:11-16`). A hosted broker is in closed beta.

The plugin layer is shell: a SessionStart hook installs the engine from a
release, a PostToolUse hook marks edits, the Stop hook continues a turn that
edited code without recording, and a sync hook runs `kg sync --auto`
(`hooks/hooks.json:3-54`). `editors/vscode` and `src/cmd/kgread` are a
read-only viewer over an in-memory replay (`src/internal/replay/`).

### Deployment and ergonomics

Nothing runs besides the process: no server, no database service, no model
call inside the engine. Storing needs no key. The first session downloads a
prebuilt engine and `libkuzu` for Linux or macOS into `~/.kgai`; Windows runs
it only under WSL, per the README. The log is human-readable NDJSON and the
graph can be deleted and rebuilt with `kg rebuild` (`engine.go:530-542`).
Hand-editing a line breaks its hash, and replay then drops that event.

## 4. Essential Implementation Paths

- **Capture.** `cmdIngest` reads a JSON payload from stdin or a file
  (`src/main.go:212-250`). `Engine.Ingest` locks the store, opens the graph,
  resolves references, builds one event per decision, skips any decision whose
  id is already in the graph, applies a `date` if given, and appends then
  projects each (`src/internal/engine/engine.go:105-203`).
- **Reference resolution.** `refResolver.resolve` binds a bare name to the
  existing element carrying it and refuses a kind that contradicts an existing
  same-named element unless the upsert says `new_element`
  (`engine.go:257-288`).
- **Supersession.** `buildDecisionEvent` sorts mutations into touched and
  target elements and supersedes the targets' heads (`engine.go:290-415`);
  `headDecisions` is the anti-join (`:502-518`).
- **Append.** `Store.Append` sets the parent to the shard's tail hash, the
  actor from config, `recorded_at` to now when empty, and the content hash
  (`src/internal/store/store.go:910-947`).
- **Projection.** `Graph.ApplyEvent` MERGEs the decision node, applies the
  mutations, writes `SHAPES` with an authority flag and `SUPERSEDES` edges,
  and marks the hash applied (`src/internal/graph/graph.go:181-238`).
  `retire_link` deletes the live edge (`:277-281`).
- **Retrieval.** `Engine.Context` (`src/internal/engine/reads.go:403-568`)
  with `attachWhy` (`:575-611`); `Engine.Search` (`:751-788`) with
  `scoreDocs` (`src/internal/engine/search.go:137-198`); `Engine.History`
  (`reads.go:135-241`); `Engine.AsOf` (`:662-735`); `Engine.Query`, read-only
  Cypher with file and database statements refused (`:798-823`).
- **Sync.** `objectRemote.Sync` checks the local shard against the remote,
  reconciles retired shards, pushes the tail and pulls others' tails through
  `AppendForeign`, which enforces each foreign shard's hash chain
  (`src/internal/remote/objectsync.go:29-156`,
  `src/internal/store/store.go:732-776`).
- **Hooks.** `hooks/auto-capture-stop.sh` (turn continuation),
  `hooks/inject-prompt.sh` (capture rules), `hooks/auto-sync.sh`.
- **Tests.** `src/internal/event/event_test.go` (`TestEventHashVerify`),
  `src/internal/remote/remote_test.go` (`TestObjectSyncRejectsTamperedSegment`),
  `src/internal/engine/*_test.go`, `src/internal/remote/fork_test.go`,
  `src/internal/replay/replay_test.go`, `src/internal/store/*_test.go`.

## 5. Memory Data Model

```text
Event     {hash, op: assert, actor, install_id, lamport, recorded_at, parents[1], decision}
Decision  {id, title, rationale, author, refs, summary, supersedes[], shapes[], targets[],
           mutations[], provenance_only}
Mutation  {op: upsert_element | add_link | retire_link | set_prop, element_id, kind, name,
           props, from_id, to_id, link_kind, key, value}
graph.kuzu: Element(id, kind, name, props)  Decision(... recorded_at, lamport, install_id, event_hash)
            LINK(kind, created_by)  SHAPES(authority)  SUPERSEDES  _Applied(hash)
```

The event and decision types are `src/internal/event/event.go:31-90`; the
graph schema is `src/internal/graph/graph.go:142-152`. Every value is a
string; props are one sorted blob per element.

There is **one clock**. `recorded_at` is stamped now by `Append`
(`store.go:929-931`) or replaced by the decision's `date`, which exists for
importing past decisions (`engine.go:174-183`). The Lamport number keeps
ingest order and carries no time. `kg as-of` filters on `recorded_at`
(`reads.go:695-699`).

**Scope is the directory.** No event, decision or element carries a project,
repository or user key. Several repositories reach one graph by naming the
same `store` in a committed `.kgairc`, which takes effect only after the
person on that machine runs `kg trust` (`src/internal/store/trust.go:14-36`).

## 6. Retrieval Mechanics

Retrieval is lexical and deterministic. `tokenize` splits camelCase and drops
stopwords; `matchStrength` grants prefix and one-edit matches; `scoreDocs`
weights tokens by IDF and favours documents matching more distinct query
words (`src/internal/engine/search.go:30-198`). There are no embeddings and
no model. The skill tells the agent it is the semantic layer and should
rephrase before concluding there is no record
(`skills/knowledge-graph/SKILL.md:71-77`).

**`kg context` filters; `kg search` does not.** Context ranks elements by
path globs against a `paths` prop and by `--about` text, then attaches only
head decisions, at most four per element, each rationale clipped at 1,000
bytes (`reads.go:575-611`, `:1135`). Search ranks every decision node,
superseded ones included, and its hit carries kind, id, title, rationale and
elements with no head flag (`reads.go:739-746`, `:766-781`). Context's
`--about` relevance also scores superseded decision texts, so a dead end can
rank an element without appearing in it (`reads.go:436-464`).

Output is bounded: 15 elements by default, ten links per element with a
command for the rest (`reads.go:380`, `:404-406`). The skill asks the agent
to run `kg search` and `kg context` before a change; nothing injects them.

## 7. Write Mechanics

Writes are synchronous and hot-path. The agent runs `kg ingest` at the end of
a task, told by the skill to record *"automatically"* and that it does *"NOT
need to ask permission"* (`skills/knowledge-graph/SKILL.md:85-90`). When a
turn edited code and recorded nothing, the Stop hook continues the turn with
an instruction to record now or stop (`hooks/auto-capture-stop.sh:118-143`).
That costs one more model turn after every editing turn. The optional
`kgai-mod` asks the same question as a forked, tool-less side query instead,
and records its answer after a `--dry-run` check
(`mods/kgai-mod/hooks/register.tsx:126-135`).

A decision is in the graph when `kg ingest` returns. The extraction is the
agent's own judgment against the skill's DO/DON'T list; the engine adds
reference resolution, supersession and idempotency. Two writes are refused or
ignored by design: a kind that contradicts an existing same-named element,
and a decision whose content hash already exists, which returns a warning
and records nothing (`engine.go:167-173`).

No background pass rewrites decisions. Auto-sync runs after every turn with
a 60-second cooldown and skips when the store is locked
(`engine.go:641-673`, `src/main.go:489-505`). A sync replays the whole log
when pulled events sort before projected ones, when a large tail arrives, or
when a retired shard was rewritten (`engine.go:700-811`).

## 8. Agent Integration

One `hooks.json` serves Claude Code and Codex, and `hosts/gemini/` packages a
Gemini CLI extension. The agent's surface is the shell: the skill documents
`kg search`, `context`, `history`, `as-of`, `conflicts`, `ingest` and
`query`, and eight slash commands wrap them (`commands/`). The tree holds no
MCP server; the README lists one under the hosted roadmap.

The agent holds every verb. Recording is unprompted, resolving a conflict is
one more ingest, and `kg trust`, which approves a cloned repository's config,
is a CLI command it can run. The SessionStart hook passes the approved
`prompt` setting inside a per-session random delimiter, labelled as
configuration data, and truncates it at 8,000 bytes
(`hooks/inject-prompt.sh:89-118`). Adapting the engine to another agent means
teaching it the CLI; the engine has no host-specific code.

## 9. Reliability, Safety, and Trust

**Integrity is strong and provenance is unauthenticated.** Each event's hash
covers its content, each shard is a hash chain, replay drops an event whose
hash or decision id does not verify (`engine.go:608-616`), and a pulled
segment is rejected whole if an event fails or names another install
(`objectsync.go:255-278`). But `author` is whatever the payload says, falling
back to the git user name (`engine.go:297`, `store.go:960-973`). Anyone who
can write the bucket prefix can publish a valid shard under a new install id.
Decision signing is on the README's roadmap.

**`kg search` serves superseded decisions as if current.** The README's own
example is the case: after *"Search hides sold-out products"* is superseded,
a search phrased in its words returns it with its rationale and no marker
(`reads.go:739-781`). Among the agent's commands, `kg history` labels each
decision current or superseded (`src/pretty.go:141-147`); a search hit has no
field that could.

**The config gate has no actor check.** `kg trust` writes the approval of a
cloned `.kgairc`, which can set the store path the engine writes into and
the rules injected each session. The skill says *"never on your own
initiative"* (`SKILL.md:40-43`); the command makes no terminal check (see
Recorded searches), so an agent persuaded by repository text can approve it.

**Correction has two gaps.** A decision byte-identical to a superseded one
is a no-op, so reverting to an earlier wording cannot reinstate it
(`engine.go:167-173`). Elements are never removed; a misnamed twin is
repaired by an `ALIAS_OF` link that `kg history` folds
(`reads.go:286-323`).

**Nothing can be erased.** There is no delete verb, S3 segments are
write-once, and a hand-edited line fails verification and silently leaves
replay. A credential pasted into a rationale is permanent on every synced
machine.

**Copied stores are handled loudly.** An install id is bound to a machine
fingerprint; a copy rotates identity, and a same-length fork is caught by
comparing the remote's last event hash with the local one
(`objectsync.go:158-188`, `src/internal/store/machine.go:83-90`). The git
transport merges foreign shards with git and checks no chain; `kg doctor`
checks only the local shard's (`reads.go:1022-1029`).

## 10. Tests, Evals, and Benchmarks

The Go suite has 140 test functions, run in CI with `go test ./...`
(`.github/workflows/test.yml:115-120`). The memory case is
`TestContextReturnsOnlyHeadDecisions`: it supersedes a decision and asserts
the element is returned with exactly the new head and that history keeps both
(`src/internal/engine/context_test.go:16-75`). Beside it are
`TestReplayMatchesKuzuProjection`, the in-memory replay against Kuzu
(`replay_equivalence_test.go:21`), the identity tests for kind clashes and
twins (`identity_test.go:42-253`), and three fork tests, one of which follows
a copied store's unpushed tail to a teammate
(`src/internal/remote/fork_test.go:61-210`). I ran none of them.

**What is missing.** No test covers `kg search` with a superseded decision,
`kg as-of` with a back-dated import, or a conflict's appearance in context.
No paper is cited.

**SDE-bench.** `bench/sde-bench/` holds a vendor run on 61 tasks: kgai's
`kg context` output appended to each bug report, three runs at 47, 48 and 51
first-try fixes, against published baselines from the harness authors. I
recomputed `results/summary.json` from the three committed `run-*.jsonl.gz`
files with `jq`: first-try counts, solved counts, mean interventions and cost
all match. The runs used engine commit `2216ac6`, dated 22 October 2026; the
only `src/` change from there to the pin is one line of `go.mod`. The README
states SDE-bench is not on AMB's public leaderboard and the numbers are
self-reported.

## 11. For Your Own Build

### Steal

- **Let the engine compute supersession from authority.** Separate the
  elements a decision changes from the ones it merely mentions, and supersede
  the heads of the first set at write time. A note can then attach without
  unseating anything.
- **Make the projection disposable.** One append-only log, a projection that
  any machine rebuilds in canonical `(lamport, hash)` order, and a digest to
  compare two machines' results.
- **One writer per shard, write-once objects.** Per-install files and
  `If-None-Match` remove sync conflicts instead of resolving them.
- **Refuse the silent fork at write time.** Bind a bare name to the existing
  element and refuse a contradicting kind with the candidates listed.
- **Test the filter against a correction.** Supersede, then assert the old
  decision is absent and history still holds it.

### Avoid

- **A second read path without the status filter.** If one path hides
  superseded rows, every path the agent is taught to use must hide or label
  them.
- **Back-dating by overwriting the only timestamp.** Keep the import date and
  the record time as two fields, or as-of answers what was decided, not what
  was known.
- **An approval verb on the agent's own shell.** Gate a config approval on a
  terminal or an out-of-band channel, not on skill text.

### Fit

This suits a team of developers running coding agents who want the reasons
behind structural choices to survive sessions and people, and who can live
with lexical recall over a deliberately small graph. It needs no service and
syncs through a bucket the team already owns. It is a poor fit where a
decision must be retracted for legal or security reasons, where recorded
authorship must be trusted, or where unrelated projects share one store and
must not see each other's decisions.

## 12. Open Questions

- Should `kg search` hits carry `is_head`, or exclude superseded decisions
  unless asked, as `kg context` does?
- Is a back-dated decision meant to change what `kg as-of` reports for dates
  before it was recorded?
- Is there a planned path to remove a decision's text, given write-once
  segments, for a leaked secret?
- Will `kg trust` require a terminal, as the skill's wording implies?
- How often do real conflicts arise on teams using the S3 transport, and how
  are they resolved in practice?

## Appendix: File Index

- **Storage/schema:** `src/internal/event/event.go`,
  `src/internal/store/store.go`, `src/internal/graph/graph.go`.
- **Write path:** `src/internal/engine/engine.go` (`Ingest`,
  `buildDecisionEvent`, `refResolver`), `src/internal/engine/model.go`.
- **Retrieval path:** `src/internal/engine/reads.go`,
  `src/internal/engine/search.go`, `src/internal/replay/`.
- **Context assembly:** `skills/knowledge-graph/SKILL.md`,
  `hooks/inject-prompt.sh`, `hooks/session-start.sh`.
- **Background workers:** `hooks/auto-sync.sh`, `hooks/auto-capture-stop.sh`,
  `src/internal/remote/objectsync.go`, `src/internal/remote/git.go`,
  `src/internal/remote/s3.go`.
- **Config and trust:** `src/internal/store/settings.go`,
  `src/internal/store/trust.go`, `docs/CONFIGURATION.md`,
  `docs/SHARED-STORE.md`.
- **Integration:** `hooks/hooks.json`, `commands/`, `hosts/gemini/`,
  `mods/kgai-mod/hooks/register.tsx`, `editors/vscode/src/`.
- **Tests/evals:** `src/internal/engine/context_test.go`,
  `src/internal/remote/fork_test.go`, `src/internal/replay/replay_test.go`,
  `bench/sde-bench/`.

### Recorded searches

Run from the tree root at the pinned revision. Each was paired with a control
search that matches.

- `git grep -n -E 'os\.Remove|RemoveAll|Truncate|RewriteShard' -- src` — the projection directory, temporary as-of graphs, turn-mark files and the retired-shard rewrite; no verb removes a decision or an element.
- `git grep -n -i -E 'valid_from|valid_to|validfrom|valid_at|valid_until' -- src` — no match; control `git grep -c -E 'recorded_at' -- src/internal/event/event.go` — 1.
- `git grep -n -i -E 'repo|project|tenant|user_id|scope' -- src/internal/event/event.go src/internal/graph/graph.go` — comments using the word projection only; no key on an event, decision or graph node.
- `git grep -n -i -E 'isatty|/dev/tty|IsTerminal' -- src` — no match; control `git grep -c -E 'os\.Stdin' -- src/main.go` — 3.
- `grep -n -i -E 'head|supersed|status' src/internal/engine/search.go` — no match; control `grep -c tokenize src/internal/engine/search.go` — 10.
- `git grep -n -i -E 'tombstone|rejected|dead[ -]end' -- src ':!*_test.go'` — comments describing provenance-only notes and a rejected segment; no write-path check against a recorded dead end.
- `git ls-files | grep -i -E 'security'` — no match; no SECURITY.md at the root or in `.github/`.
- `git grep -n -i -E 'arxiv|bibtex|@article|@misc|citation|doi\.org'` — no match; control `git grep -c -i 'kuzu' -- README.md` matches.
- `git grep -n -E 'Ingest\(|Append\(|AppendForeign\(|ReEmit\(|RewriteShard\(' -- src` — outside tests and fixtures, the only log writers are `Ingest`, `AppendForeign`, `ReEmit` and `RewriteShard`.

## History

**2026-12-15** — [`189a0637e4ffad72839a1afee113b77860799800`](https://github.com/kgaidev/kgai/commit/189a0637e4ffad72839a1afee113b77860799800) — first report, at the 1.8.6 release commit dated 13 December 2026. Two marks, `audit_log` and `negative_eval` ([section 10](#10-tests-evals-and-benchmarks)). Screened before reading: two Claude Code plugins with hooks, three dependency files inside the cooldown and one unpinned surface; no SECURITY.md. Read with `git grep` and `sed`, and the committed benchmark files with `jq`; nothing installed, built or run.
