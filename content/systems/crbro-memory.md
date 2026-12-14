---
title: "CRBRO"
eyebrow: "A local MCP memory whose retired facts stay on disk, leave recall, and refuse to be learned again"
description: "A local MCP memory server keeping one JSON file per topic, whose retired facts leave recall and block the same text from being learned again."
root: ../..
page_kind: system
source_name: "Octonove/crbro-memory"
source_url: https://github.com/Octonove/crbro-memory
archive_name: "Octonove--crbro-memory"
revision: 9f459ed17fe80758b25fc5db92a26b763449e709
revision_url: https://github.com/Octonove/crbro-memory/commit/9f459ed17fe80758b25fc5db92a26b763449e709
analyzed_at: 2026-12-14
licence: "MIT in LICENSE, agreeing with package.json and the mod's plugin.json; no rider. The Firestore-backed licence engine of 1.x was removed at v1.4.0, per the comment at src/server.ts:287-288"
size: "29,554 lines of TypeScript in 65 files under src, plus four hook scripts, the 1,693-line CLI and a Claude Code mod; the memory is src/engine/cortex.ts (2,658 lines), src/server.ts (2,452), src/search/index.ts (2,303) and src/sync/materialize.ts (507)"
activity: "199 commits on master from 7 May to 15 November 2026, 196 by Octonove, two by Antonio J Bergoños and one by dependabot; version 2.12.1"
tests: "107 Vitest files under tests and one for the mod, about 1,177 cases; CI runs build, test, a stdio smoke test, typecheck and the retrieval and secret-filter benchmarks"
capabilities: "tombstone, trust_state, scope_enforced, negative_eval"
capability_evidence:
  tombstone: "the learn path, which the MCP tool, the miner, the import CLI and the browser view all reach | src/engine/cortex.ts:1114-1121, :1190-1203, :1324, :1345, :1364, :1378, :1405-1413, src/server.ts:968-976 | a fact whose case-insensitive, whitespace-normalised text matches a superseded or retracted fact of the same neuron, or a decision, pattern, error or debt whose content hash has an entry_status record, returns skipped_retired and writes nothing. Limits: the lookup is per neuron and exact, so another topic or a reworded line passes; preferences carry no retirement; crbro_revise status=active lifts it deliberately, and crbro_forget lifts it by deleting the row and pruning the sidecar key (:2096-2125) | tests/surface2.test.ts:501-533"
  trust_state: "facts and the four entry ledgers | src/types/index.ts:7-14, :98-108, :150-160, src/search/index.ts:1770-1797, :2293-2303, src/engine/cortex.ts:1445-1491 | Fact.status is active, superseded or retracted, the last meaning it was never true, and entry_status carries the same two retired values for decisions, patterns, errors and debts; recall re-reads the neuron for every candidate and drops retired chunks, and inspect, the subagent hook (hooks/crbro-subagent.mjs:90-93) and the guard's trigger table (src/engine/triggers.ts:246) apply the same filter. possibly_stale is computed at read time from shelf life and only moves a row into a separate list | tests/revise.recall.test.ts:61-116"
  scope_enforced: "recall under scope=project, and open items | src/server.ts:1146-1155, src/search/index.ts:1075-1084, :1140, src/engine/projects.ts:34-46, src/engine/prefrontal.ts:41-48 | the project registry binds neuron ids to a project; scope=project admits only those neurons plus preferences and the pattern, error and debt lines of tech_ and process_ neurons no project owns, and drops day logs. The default scope, auto, only multiplies the bound neurons' score by 1.25, and any caller may pass scope=all; open items carry a project id and are filtered to it plus global items by default. SECURITY.md calls it organisation, not authorisation | tests/projects.recall.test.ts:22-55"
  negative_eval: "recall over a retired fact, and recall under a project scope | tests/revise.recall.test.ts:61-116, tests/projects.recall.test.ts:22-55 | the revise cases learn a wrong and a right telling, retire the wrong one and assert its words are absent while the correction is present, including after a reload and against an index that still carries the chunk; the scope cases store a matching fact in another project and assert exact neuron-id lists, and that a scoped search returns no day log that mentions the other project | tests/revise.recall.test.ts:61-74"
stack_storage: "files"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A typed line inside a topic file (a neuron): a fact with id, confidence, status, source, optional reference, temporal label, shelf life and verification, or a decision, pattern, preference, error or debt as plain text with sidecars for date, status, source and verification; plus one living map per neuron, day logs and open items"
  storage: "~/.crbro: one pretty-printed JSON file per neuron in cortex, per synapse in synapses, per day in hippocampus, the working context in prefrontal, an Orama index as one JSON file, an optional e5 embedding index, and a quarantine folder; atomic temp-and-rename writes under a per-file lock"
  retrieval: "Orama BM25 per fact chunk with its own tokenizer, rarity weighting and a bilingual synonym table, fused by reciprocal rank with multilingual-e5-small when installed; several phrasings fused; each candidate re-checked against the neuron file; a project boost of 1.25 by default; rows past their shelf life split into possibly_stale"
  write: "crbro_learn on the agent's call: credentials redacted, the same text in the same neuron counted as a confirmation, a retired match refused, near-duplicates reported and stored anyway; supersedes retires named facts in the same call. The miner, the import CLI and the browser view write through the same path"
  update_delete: "crbro_revise retires to superseded or retracted, reactivates, or records a verification; crbro_forget deletes after a quarantine copy, and a two-step token guards a whole-neuron delete; merge and split keep dates"
  scoping: "One brain per user account or CRBRO_PATH. A project registry binds neuron ids to a project per MCP connection; recall filters to it only under scope=project, and open items carry a project id that filters by default"
  integration: "MCP server over stdio or Streamable HTTP with 15 tools, a SessionStart hook or Codex mcp_tool step that calls crbro_boot, opt-in PreToolUse, PreCompact and SubagentStart hooks, a Claude Code mod installed by crbro_boot, a browser view on 127.0.0.1 and a CLI"
  background: "None by default. An opt-in cron or Windows task runs the miner over a folder of notes; consolidate writes a daily gzipped backup; maintenance runs only when called"
  trust: "A stored status per line with a retracted state that leaves every read path; provenance labels for team and miner lines; verification is a caller's declaration; shelf life is inferred at read time and only relabels a row"
  strengths: "A retired line is refused on re-learn and filtered on every read, including the hooks that read files directly; every candidate is re-validated against the neuron file so a stale index cannot serve a retired fact; status only moves forward across a team space; published failed experiments beside the passing ones"
  risks: "Forgetting a line removes its block while retiring keeps it; the tombstone is per neuron and exact; the project scope is a ranking boost unless the agent asks for a filter; the agent holds every verb, including the reactivation and the two-step tokens; crbro_boot installs code into Claude Code without asking"
---

## 1. Executive Summary

CRBRO is a local MCP memory server for coding assistants: one JSON file per
topic, searched per line, written and corrected by the agent through fifteen
tools. Its notable part is that a retired line keeps working. A fact marked
superseded or retracted stays in the file and leaves every read path, and
learning the same text again is refused. The weak part is that the stronger
verb is the weaker guard. `crbro_forget` deletes the line and its block with
it, so the forgotten text can be learned again in the next call.

The rest is careful single-user engineering: atomic writes under per-file
locks, a credential filter before disk, a quarantine copy before every delete,
and a search engine that re-reads the neuron before serving a hit. The
repository publishes its failed experiments beside the passing ones: a
shelf-life warning that changed no agent's answer, and a synapse-activation
ranking that was measured and removed. It has no paper.

## 2. Mental Model

**A memory is a line on a topic.** A neuron (`project_x`, `tech_firebase`) holds
facts, decisions, patterns, preferences, errors and debts, plus one map
replaced whole on each change (`src/types/index.ts:110-185`). A fact is a
record with an id that is its content hash; the other five kinds are plain
strings whose date, status, source and verification live in sidecars keyed by
that hash (`:141-178`). Everything is written by the agent calling
`crbro_learn`, or by a miner and an import command that call the same method.

**A line is active until someone retires it.** `Fact.status` is `active`,
`superseded` ("there is a newer fact") or `retracted` ("it was never true"),
and the comment states why both exist (`src/types/index.ts:7-14`).
`crbro_revise` moves a line between them, `crbro_learn` with `supersedes`
retires named facts in the same call, and `status=active` brings one back
(`src/engine/cortex.ts:1445-1491`, `:1663-1690`). Retirement is a state, not a
deletion: the line stays in the file, readable with `include_superseded`.

**A retired line cannot be re-learned by accident.** `learn` looks the new
text up in the same neuron, case-insensitively and whitespace-normalised. A
retired match returns `skipped_retired` with the date and note of the
retirement, and nothing is written (`src/engine/cortex.ts:1190-1203`).
Decisions, patterns, errors and debts get the same check through their status
sidecar (`:1114-1121`, `:1324`, `:1345`, `:1364`, `:1378`). The server tells
the caller to reactivate it if it is true again (`src/server.ts:968-976`).

**Two labels sit beside the status and do not filter.** Shelf life (`volatile`
90 days to `permanent`) is inferred from the text at read time unless the
caller set it, and a row past its window since the last verification moves to
a `possibly_stale` list rather than out of the answer (`src/server.ts:1205-1211`).
`verification.method=source` records the caller's claim to have checked
(`src/types/index.ts:23-28`). Neither is stored as a state the read path
branches on.

**A line dies through `crbro_forget`.** The entry is removed from the file
after a copy goes to `.quarantine`, and its sidecar keys are pruned
(`src/engine/cortex.ts:2096-2125`). That removes the retired row the learn
check consults.

```mermaid
%% caption: CRBRO's learn path consults retired rows in the same neuron before writing; recall re-validates every hit against the file; forget deletes the row and with it the block
flowchart TD
  src["crbro_learn, miner,<br/>import CLI, browser view"]
  src --> red["Redact credentials"]
  red --> chk{"Same normalised text<br/>in this neuron?"}
  chk -->|"retired row"| skip["skipped_retired<br/>nothing written"]
  chk -->|"active row"| dup["Duplicate:<br/>confirmations + 1"]
  chk -->|"no match"| act["Fact status active<br/>added = now"]
  act --> rev["crbro_revise or<br/>learn supersedes"]
  rev --> ret["superseded or retracted<br/>row kept in the file"]
  ret -.->|"consulted"| chk
  ret -->|"status active"| act
  act --> rec["crbro_recall: hit<br/>re-read from the file,<br/>retired chunks dropped"]
  rec --> shelf{"Past shelf life<br/>since verified?"}
  shelf -->|"yes"| stale["possibly_stale list"]
  shelf -->|"no"| res["results"]
  rec ~~~ fg
  fg["crbro_forget"]
  ret --> fg
  fg --> q["Quarantine copy;<br/>row and sidecar key<br/>deleted, block gone"]
```

## 3. Architecture

A Node.js 20 package, `crbro-memory`, run as an MCP server over stdio, as
Streamable HTTP on 127.0.0.1 with a bearer token, or as a daemon that the
clients' processes proxy to. Three runtime dependencies: the MCP SDK, Orama
and zod (`package.json`). The brain is a directory of JSON files
(`docs/architecture.md`): `cortex/` per neuron, `synapses/` per connection,
`hippocampus/` per day, `prefrontal/` for the working context, `.search/` for
the index, `.quarantine/`, and `shared/` with one git repository per team space.

Writes go through `updateJSON`, which reads, mutates and writes under the
file's lock, and `writeJSON` renames a temp file named with the pid and a
nonce (`src/utils/fs.ts:56-84`, `:110-123`). The index is updated in memory on
each write and persisted after 30 seconds of quiet, five minutes at most
(`src/search/index.ts:116-117`). Team spaces exchange per-author JSONL op logs
over git.

### Deployment and ergonomics

Nothing has to run besides the process. No key is needed to store anything.
`npx crbro-memory install` registers the server in Claude Code, Claude
Desktop, Codex and Cursor with timestamped backups of every config it edits;
a `.mcpb` bundle installs into Claude Desktop without Node. The optional
semantic layer downloads a model of several hundred MB once. The store is
pretty-printed JSON meant to be read and diffed, and `export` writes it as
Markdown.

## 4. Essential Implementation Paths

- **Capture.** `crbro_learn` (`src/server.ts:900-1090`) resolves the topic to a
  neuron and calls `Cortex.learn` (`src/engine/cortex.ts:952-1435`): redact,
  resolve or create the neuron, then inside the lock check for a retired
  match, an exact duplicate (`confirmations + 1`, once per session), or append.
  `supersedes` retires the named facts; `findNearDuplicates` reports Dice ≥ 0.8
  matches and stores anyway. The miner calls the same method
  (`src/miner/index.ts:263-303`), as do the import CLI and the browser view
  through the tool (`src/cli/import.ts:516`, `src/cli/view.ts:227`).
- **Retrieval.** `crbro_recall` (`src/server.ts:1091-1355`) passes scope, kind,
  `since` and several phrasings to `searchManyWithStats`. `admite` narrows
  each document before it ranks (`src/search/index.ts:1075-1093`);
  `materializeResults` re-reads every candidate neuron and drops chunks
  `chunkVive` says are retired (`:1508-1520`, `:1770-1797`).
- **Context assembly.** `crbro_boot` returns protocols whole, open items, hot
  topics and the last three sessions' headlines, and binds the connection's
  project (`src/server.ts:332-567`). Protocols are the active facts of
  `protocol_` neurons; the subagent hook reads them from disk with the same
  filter (`hooks/crbro-subagent.mjs:90-93`).
- **Correction.** `Cortex.revise`, `reactivate` and `retireEntries`
  (`src/engine/cortex.ts:1445-1760`); `Cortex.forget` (`:2019-2183`).
- **Team sync.** `attachSync` turns each mutation of a shared neuron into an op
  (`src/sync/space.ts:771-819`); `applyOps` unions facts by id and takes the
  furthest status (`src/sync/materialize.ts:51-58`, `:238-249`).
- **Tests.** `tests/revise.recall.test.ts`, `tests/projects.recall.test.ts`,
  `tests/surface2.test.ts`, among 107 files.

## 5. Memory Data Model

```text
cortex/<neuron_id>.json
  id, name, domain, type (project|tech|lang|person|domain|process|protocol)
  facts[]: { text, id = content hash, confidence, added, source,
             status active|superseded|retracted, supersedes[], superseded_by,
             revised, revision_note, keys[], confirmations, verified,
             shelf_life, reference{kind,value}, temporal current|historical,
             verification{method source|user|unspecified, at} }
  decisions[] {text, date, rationale}, patterns[], preferences[], errors[], debts[]
  entry_dates / entry_status / entry_source / entry_verified: keyed by entryId(text)
  map {text, updated, by}
projects.json        { id, aliases[], neurons[] } per project
prefrontal/active_context.json   pending_tasks[] {id, text, project?, status, due, done_when}
```

There is one time per line, `added`, plus `revised` and `verified`. `temporal`
labels a fact current or historical without saying when; no field records
when a fact was true. Provenance is `source`: a session, `miner`, or
`team:<author>` for a line from a space, whose author label nothing verifies.

## 6. Retrieval Mechanics

Each fact, entry, map and day-log paragraph is its own Orama document. Terms
are weighted by BM25 rarity, a bilingual synonym table widens the query, and
several phrasings are fused by rank. With the semantic layer, e5 candidates
are fused by reciprocal rank with `k = 60` (`src/search/index.ts:126-127`).
Recency lifts ties by at most a few percent. Synapses do not move the
ranking: the comment cites a pre-registered test on 633 queries that moved
recall@3 by 0.15 points, after which the mechanism was removed
(`:1657-1660`, `benchmarks/synapse-activation/RESULTADO.md`).

The default answer is five rows, each the best entry of a neuron with up to
three previews of its next best lines. A row is labelled `weak` when its chunk
covers little of the query, and `no_answer` caps a weak result at three rows.
Day logs come back in a separate `sessions_matched` list.

A project bound at boot is a boost of 1.25 under the default `auto`
(`src/search/index.ts:55-59`). Only `scope=project` filters.

## 7. Write Mechanics

Every write is synchronous, on the agent's tool call, with no model in the
path. A learned line is searchable on return: the indexer hook updates the
in-memory index inside `learn`, and the disk copy follows within 30 seconds.
Nothing rewrites the store in the background. Maintenance (heat, synapse
decay, integrity, compaction of bulk-import leftovers) runs only when
`crbro_maintenance` is called, and reports before it acts.

Duplicates are exact-text: the same line again is a confirmation, a close one
is stored with a `near_duplicates` warning. Credentials are replaced with
`[REDACTED: kind]` before the write (`src/engine/cortex.ts:1035-1037`).
Nothing checks a new fact against the active ones for contradiction; the
caller is expected to pass `supersedes`.

## 8. Agent Integration

The agent holds all fifteen tools, every write and delete among them. Boot is
wired by a `SessionStart` hook that prints an instruction to call `crbro_boot`
in Claude Code, and by an `mcp_tool` step plus the same instruction in Codex.
Opt-in hooks add up to three stored lessons before a matching shell command,
restore a redacted 1,500-character checkpoint after compaction
(`hooks/crbro-lifecycle.mjs:78`), and hand protocols to subagents.

`crbro_boot` also installs a Claude Code mod, `crbro-pending`, into
`~/.claude/crbro-mods` and adds it to `CLAUDE_CODE_PLUGIN_DIRS`, refreshing it
from the package on every new server process (`src/server.ts:352`,
`src/engine/modinstall.ts`). `SECURITY.md` states this and the opt-out. The mod
shows open to-do items above the prompt and closes them through
`crbro_context`, the tool the agent also holds
(`mods/crbro-pending/hooks/register.tsx:15-20`, `:328`).

## 9. Reliability, Safety, and Trust

**The retired state holds on every read path found.** Recall validates each
hit against the neuron file, so an index carrying a stale chunk cannot serve
it (`src/search/index.ts:1508-1520`). The hooks that read files without the
server apply the same filter: the subagent hook keeps only active protocol
facts, and the guard's trigger table skips retired entries
(`src/engine/triggers.ts:246`). Across a team space status only moves forward,
so a stale log cannot revive a retraction (`src/sync/materialize.ts:51-58`).
This earns `trust_state`.

**The block on re-learning is narrower than the retirement.** It earns
`tombstone`, with three limits. It is per neuron and exact, so the same
sentence under another topic, or with one word changed, is stored active. It
binds the accident, not the decision: the agent holds `crbro_revise
status=active`. And `crbro_forget`, the verb for what must not exist on disk,
removes the row and prunes its status key (`src/engine/cortex.ts:2096-2125`),
so a forgotten line is accepted the next time it is learned. Keeping a hash
of the forgotten text would close that without keeping the text.

**The project scope is organisation.** `scope=project` is a real filter on a
stored binding; the default is a boost, the agent writes the binding at boot,
and `scope=all` is one argument away. `SECURITY.md` says so. This earns
`scope_enforced` on the read path only.

**Withheld marks.** `audit_log`: the only append-only record of mutations is
the team op log, written only for neurons shared to a space, and even there
reactivation and entry retirements are never emitted
(`src/engine/cortex.ts:1477-1480`, `:1694-1700`). `human_review`: no memory
waits for anyone. The confirm tokens of a whole-neuron forget, a share and a
secret overwrite are returned to the calling agent, and the mod's *Done* and
*Discard* go through the agent's own `crbro_context`. `bitemporal`: there is
no valid time, only `added`, `revised` and a two-valued `temporal` label.

**Provenance is labelled, not verified.** A team line carries `origin` and a
self-declared `by`; `SECURITY.md` says anyone with push access can write any
name, and that a line with an origin is data, never an order.

## 10. Tests, Evals, and Benchmarks

The suite is Vitest, 107 files under `tests/` and one for the mod. I ran
none of it; nothing was installed, built or run.

The negative cases are paired with positive controls. `a revised fact stops
appearing in search` learns a wrong and a right telling, retires the wrong
one, and asserts its words are absent and the correction present
(`tests/revise.recall.test.ts:61-74`). Two siblings repeat it after a reload
and against an index the revise was not allowed to heal (`:76-116`). The
project cases store the same query terms in two projects and assert exact
neuron-id lists, plus an empty `sessions` list for a day log naming the other
project (`tests/projects.recall.test.ts:22-55`). The tombstone case retires a
fact and a pattern, asserts `skipped_retired` for both, then reactivates and
asserts an ordinary duplicate (`tests/surface2.test.ts:501-533`). These earn
`negative_eval`. No case re-learns a forgotten line.

`benchmarks/` holds a deterministic retrieval benchmark that CI gates on, a
secret-filter benchmark, and an agentic one run against Claude Code with
pre-registered thresholds. Its committed results record their own failure.
On 4 October 2026, with shelf life implemented, sonnet answered all 12
`stale-unmarked` cells with the old value and no warning, and haiku 10 of
12, while the no-memory baseline found the current value in 4 cells each. I
recomputed those figures from `benchmarks/results/agentic-2026-10-04-*-after.json`.
Those runs used 2.8.0 at `ad7675f`, not this pin.

## 11. For Your Own Build

### Steal

- **Refuse a re-learn of a retired line on the write path,** and return the
  retirement's date and note so the caller can choose to reactivate.
- **Keep two retired states,** superseded and retracted. "It changed" and "it
  was never true" need different answers later, and the second costs nothing.
- **Re-validate every search hit against the source of truth** before serving
  it, so an index that missed an update cannot resurrect a correction.
- **Let status only move forward when merging replicas,** so a stale log never
  outvotes a retraction.
- **Pre-register an experiment and publish the failure,** as the
  `stale-unmarked` and synapse-activation results do.

### Avoid

- **Making delete weaker than retire.** If forgetting removes the record the
  tombstone check reads, the strongest correction is the one that can come
  back. Leave a hash behind.
- **A scope that defaults to a ranking boost** when the binding exists. An
  agent that forgets the argument gets the other project's facts first-class.
- **Confirm tokens returned to the caller that must confirm.** They guard
  against a slip, not a decision.

### Fit

CRBRO suits one developer who wants a readable, hand-repairable memory across
several coding assistants on one machine, and who will let the agent manage
it. It is mature for that: dense tests, careful file handling, and measured
claims. It is not a shared or governed memory. Every verb is the agent's, the
project boundary is advisory, and the team space trusts its authors' labels.
Anyone wary of a memory tool that installs code into their assistant should
set `CRBRO_MOD=0` or walk away.

## 12. Open Questions

- Should `crbro_forget` leave a content hash, so a forgotten line is refused
  like a retracted one?
- Should the tombstone check span neurons, or at least the neurons bound to
  the same project?
- Would `scope=project` become the default once a binding exists?
- Does a `stale-unmarked` run at 2.12.1 behave differently from the 2.8.0
  runs committed?

## Appendix: File Index

- **Storage and schema:** `src/types/index.ts`, `src/engine/brain.ts`,
  `src/utils/fs.ts`, `src/utils/lock.ts`, `src/engine/projects.ts`,
  `src/engine/prefrontal.ts`.
- **Write path:** `src/engine/cortex.ts` (`learn`, `revise`, `reactivate`,
  `retireEntries`, `forget`), `src/engine/secrets.ts`, `src/miner/index.ts`.
- **Retrieval:** `src/search/index.ts` (`admite`, `materializeResults`,
  `chunkVive`, `isRetired`), `src/search/semantic.ts`, `src/engine/shelf.ts`.
- **Agent integration:** `src/server.ts`, `hooks/crbro-subagent.mjs`,
  `hooks/crbro-guard.mjs`, `hooks/crbro-lifecycle.mjs`,
  `src/engine/triggers.ts`, `src/engine/modinstall.ts`,
  `mods/crbro-pending/hooks/register.tsx`.
- **Team sync:** `src/sync/space.ts`, `src/sync/materialize.ts`,
  `src/sync/ops.ts`.
- **Tests and benchmarks:** `tests/revise.recall.test.ts`,
  `tests/projects.recall.test.ts`, `tests/surface2.test.ts`,
  `benchmarks/README.md`, `benchmarks/results/`,
  `benchmarks/synapse-activation/`.

### Recorded searches

Run from the tree root at the pinned revision. Each pattern was first checked
against a term it ought to match.

- `git grep -n -i -E "valid_from|valid_to|validFrom|valid_at|event_time" -- .` — no match; control `git grep -c -E "verification_invalidated_at" -- src/types/index.ts` — 1.
- `git grep -n -i -E "approv|pending_review|awaiting_review|needs_review" -- src hooks mods bin` — `src/engine/shelf.ts:257`, `:330` (a word list for stative text) and `src/server.ts:157`, `:431`, `:440`, `:455` (an age flag on to-do items); no memory review state.
- `git grep -n -E "appendFile" -- src` — `src/daemon/daemon.ts:92` and `src/daemon/trace.ts:48` (process logs) and `src/sync/space.ts:105`, `:418` (the team op log); no mutation record for an unshared neuron.
- `git grep -n "if (retirada(n, content)) return null;" -- src/engine/cortex.ts` — `:1324`, `:1345`, `:1364`, `:1378`; the preference branch at `:1356` has none.
- `git grep -n -E "\.learn\(|'crbro_learn'" -- src/miner src/cli` — `src/miner/index.ts:263`, `:278`, `:293`, `:303`, `src/cli/import.ts:516`, `src/cli/view.ts:227`; every writer goes through `learn`.
- `git grep -n -i -E "arxiv|bibtex|doi\.org|CITATION" -- .` — no match; control `git grep -c -i "orama" -- docs/features.md` — 1.

## History

**2026-12-14** — [`9f459ed17fe80758b25fc5db92a26b763449e709`](https://github.com/Octonove/crbro-memory/commit/9f459ed17fe80758b25fc5db92a26b763449e709) — first report, at 9f459ed (a documentation commit adding `llms-install.md` and a logo, dated 15 November 2026). Four marks: `tombstone`, `trust_state`, `scope_enforced` and `negative_eval`, with the forget gap in [section 9](#9-reliability-safety-and-trust). Screened before reading: hooks, a Claude Code plugin with its `hooks.json`, an MCP registry manifest and a `prepublishOnly` build script, all read as data. Read with `git grep` and `sed`; nothing installed, built or run.
