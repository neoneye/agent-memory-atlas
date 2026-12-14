---
title: "tsubasa"
eyebrow: "A Claude Code plugin whose committed event log replays into a cited knowledge graph"
description: "A Claude Code plugin that keeps a repository's decisions, incidents and history as a committed event log, replayed into a graph its agent queries."
root: ../..
page_kind: system
source_name: "ramarahmanda/tsubasa"
source_url: https://github.com/ramarahmanda/tsubasa
archive_name: "ramarahmanda--tsubasa"
revision: e1197729f934d34c65f6f1dc986eef867f98503b
revision_url: https://github.com/ramarahmanda/tsubasa/commit/e1197729f934d34c65f6f1dc986eef867f98503b
analyzed_at: 2026-12-14
licence: "MIT in LICENSE, agreeing with pyproject.toml; no rider. SECURITY.md asks for private vulnerability reports"
size: "8,400 lines of Python in 34 modules under src/tsubasa, a 3,791-line benchmark harness, and 729 lines of plugin hooks and skills"
activity: "19 commits from 22 July to 10 December 2026, 16 by Rama Rahmanda and 3 by two other contributors; version 0.2.3, plugin 0.1.21"
tests: "416 pytest functions in 34 files under tests/; no CI workflow is committed, only dependabot.yml"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "the query read paths — entity matching and the timeline | tests/test_query_timeline.py:108-130, tests/test_query_match.py:19-26 | `test_a_revert_of_something_else_is_not_pulled_in` stores an unrelated revert beside the topic's add and revert and asserts its sha is absent while the two topic rows are present; `test_as_of_before_the_revert_stops_at_the_add` asserts the revert is absent as of a date before it while the add row is present; `test_short_alias_does_not_match_inside_a_word` asserts the result is exactly the dockershim ADR, with a doc entity aliased `doc` in the fixture. All three are populated result sets, and the functions are the ones `tsubasa query` and `tsubasa query --timeline` call (src/tsubasa/cli.py:697-702, :801) | tests/test_query_timeline.py, tests/test_query_match.py"
stack_storage: "files"
stack_retrieval: "lexical, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "An Event (incident, adr, decision, plan, note, pr_merged, release, deploy, config_change) carrying the entities and typed relations it derives; entities and relations are rebuilt from the events, plus a code snapshot replaced on every ingest"
  storage: "TOON text files under .tsubasa/ committed with the repository: monthly event packs, entities.toon, relations.toon, aliases, profiles, anchors, questions, code.toon, and generated hot.md, index.md and domains/*.md"
  retrieval: "tsubasa query: token-boundary entity matching weighted by inverse frequency, event-title stem matching, a two-hop relation walk that does not expand through hub nodes, an optional one-call model expansion that may only pick tokens from the graph vocabulary, and a timeline mode that replays transitions; hot.md is imported into every session through CLAUDE.md"
  write: "Adapters for git history, ADRs, postmortems, docs and deploy config at ingest; tsubasa event add from the agent's skills after a one-line confirmation in chat; study, resolve and profile passes through headless claude -p"
  update_delete: "Correction by a superseding event or a status carried in a derived entity; superseded, achieved and dropped entities stay and are labelled; no delete or forget verb"
  scoping: "One store per workspace directory; domains weight the temperature score and split warm files; no scope key filters a read"
  integration: "Claude Code plugin: SessionStart, SubagentStart, UserPromptSubmit and PreToolUse hooks and five skills (onboard, recall, capture, inject, delegate) that shell out to the tsubasa CLI"
  background: "None scheduled; tiers regenerate after every write, and study, resolve, link and profile run when invoked"
  trust: "Events carry trust high, normal or low and a disputed flag; a low-trust event naming an entity in supersedes is refused and queued as a question; query output labels SUPERSEDED, DISPUTED and trust=low rows rather than withholding them"
  strengths: "A replayable event log in the repository; ADR status split into an event dated by the commit that wrote the status line; a timeline verdict that states a revert first and marks a missing reason as not recorded; an --unanchored mode that prints NO RECORDED CONSTRAINT rather than near-misses; a committed paired benchmark whose headline recomputes from its verdict files"
  risks: "One clock: --as-of filters on the event's stated date, so a backdated or model-dated fact appears as already known; trust and dispute are labels the reader may ignore; entity trust is a stub returning normal; resolve and profile rewrite what queries return outside the log; the confirmation gate is skill prose and recall's learn-on-miss write skips it"
---

## 1. Executive Summary

tsubasa is a Python CLI and Claude Code plugin that turns a repository or
multi-repo workspace into an engineering "captain" persona. Its memory is an
event log committed under `.tsubasa/`, replayed into entities and typed
relations that the agent queries for cited answers. The notable part is the
read side's honesty about time and absence: a revert is stated as the verdict,
an ADR's current status is dated by the commit that wrote it, and a weak match
says the record is silent. The weak part is that every epistemic marker is a
label for the model to honour rather than a filter, and `--as-of` reads a
single date that writers may set to anything.

The design splits truth into two graphs. The native graph holds history and
decisions as immutable events. A code snapshot, and optionally a graphify AST
index, holds current structure and is re-derived on every ingest rather than
appended (`src/tsubasa/storage.py:140-145`). A query merges both, with the
event entity winning on an id collision (`src/tsubasa/cli.py:718-733`).

No paper accompanies it. The README's headline numbers come from a committed
paired benchmark, and its turn-one verdicts recompute from the per-question
judge files: over 72 questions, 55 correct without the captain and 63 with it.

## 2. Mental Model

**A memory is an event.** Each Event has a type, a stated `ts`, a title,
summary and body, impact, domains, actors, `trust` (`high`, `normal`, `low`),
refs, a `supersedes` list, a `disputed` flag, and the entities and relations
it derives (`src/tsubasa/models.py:70-117`). Entities and relations are not
written directly. `assemble.replay` rebuilds them from the event log in
timestamp order, and the module docstring calls events *"the only source of
truth"* (`src/tsubasa/graph/assemble.py:1-6`, `:132-147`).

**An entity has a lifecycle, not a truth value.** Its status is `active`,
`superseded`, `achieved` or `dropped` (`src/tsubasa/models.py:21`, `:127`). It
becomes `superseded` when an event lists it in `supersedes` and the event's
trust is not below the entity's (`src/tsubasa/graph/reconcile.py:36-56`). It
changes status when a later event derives it with a non-active status, which is
how `goal set`, ADR status observations and retractions work
(`src/tsubasa/graph/assemble.py:46-50`). Only a `plan` event reopens an
achieved or dropped goal; nothing reopens a superseded entity.

**Disagreement is recorded, not resolved.** A low-trust event that tries to
supersede is kept and marked `disputed`, and the old entity stays active. The
note is queued in `questions.toon` for the captain to raise
(`src/tsubasa/graph/reconcile.py:42-48`, `:114-131`). Two live entities
sharing a name on the same side of the document line also become a question
(`:68-91`). The entity side of the trust comparison is a stub: `_entity_trust`
returns `"normal"` for every entity, with a comment deferring aggregation
(`:62-65`). Only a `low` event is ever disputed, and a `normal` event can
supersede an ADR ingested at `high`.

**Nothing dies.** There is no delete or forget verb; superseded knowledge
*"cools and stays traversable"* (`src/tsubasa/memory/temperature.py:47-48`).
A status sticks to an entity id: re-ingesting the same id with the default
`active` status undoes neither a supersession nor a retraction
(`src/tsubasa/graph/assemble.py:46-50`, tested at
`tests/test_upgrade_steps.py:141-147`). That is keyed on the record, so a
re-extraction that mints a different id walks past it; it is not a
value-level tombstone.

**Time is one axis.** `--as-of DATE` replays the events whose `ts` falls on or
before the date, and the docstring calls the result *"the graph as the Captain
would have known it then"* (`src/tsubasa/graph/assemble.py:133-143`). `ts` is
when the event says the thing happened. No field records when the store
learned it.

```mermaid
%% caption: every write is an event; reconciliation gates only the supersedes list on trust; superseded, disputed and low-trust rows reach the reader as labels, and --as-of trusts the event's own date
flowchart TD
  w["Writers: adapters,<br/>event add, study,<br/>goal set, retract"]
  w --> log["Event appended to<br/>events/YYYY-MM.toon"]
  log --> up["apply_event: upsert<br/>derived entities<br/>and relations"]
  up --> st{"Derived entity<br/>carries a status?"}
  st -->|"yes, no trust check"| set["Entity status<br/>set from event"]
  st -->|"no"| sup{"supersedes<br/>names an entity?"}
  sup -->|"event trust low,<br/>entity always normal"| disp["disputed = true<br/>old entity kept"]
  sup -->|"otherwise"| ss["Old entity<br/>superseded"]
  disp --> q["questions.toon<br/>open until closed"]
  ov["resolve: alias map<br/>profile: LLM summaries<br/>no event written"]
  ov --> read
  ss --> read
  set --> read
  disp --> read
  read["query and timeline:<br/>SUPERSEDED, DISPUTED,<br/>trust=low as labels"]
  read ~~~ hot
  hot["hot.md via CLAUDE.md:<br/>goals filtered to active,<br/>map rows unfiltered"]
  hot ~~~ asof
  asof["--as-of: keep events<br/>whose own ts is on<br/>or before the date"]
```

## 3. Architecture

A pip-installable package, `tsubasa` (Python 3.11 or newer, one runtime
dependency, PyYAML), exposes one CLI (`src/tsubasa/cli.py`). A Claude Code
plugin under `plugin/` carries five skills and the hook scripts. There is no
server, daemon or database.

Everything durable sits in `.tsubasa/` at the workspace root
(`src/tsubasa/storage.py:1-10`):

- `graph/events/YYYY-MM.toon`: the event log in monthly packs, each file
  rewritten atomically on append (`:75-99`).
- `graph/entities.toon`, `graph/relations.toon`: the replayed graph, saved
  after every write.
- `graph/aliases.toon`, `graph/profiles.toon`, `graph/anchors.toon`: outputs
  of `resolve`, `profile` and `link`.
- `graph/code.toon`: the code snapshot, replaced whole on ingest.
- `questions.toon`, `state.toon` (adapter cursors), `captain.toml`,
  `persona.md`, and the generated `memory/hot.md`, `index.md` and
  `domains/*.md`.

TOON is an in-tree codec for a token-light, indentation-based text format
(`src/tsubasa/toon.py:1-15`). Writes go through `write_text_atomic`, a temp
file and `os.replace`, which the module says gives crash safety and not write
serialization: *"concurrent writers still last-rename-wins"*
(`src/tsubasa/atomicio.py:1-17`).

Model calls go through the `claude` CLI as a subprocess, never an SDK
(`src/tsubasa/llm.py:24-57`). They run in `study`, `resolve`, `profile`,
`link --llm`, `init`'s topology pass and the query's semantic expansion.
`tsubasa index` installs a pinned `graphifyy==0.9.31` into a `uv tool`
environment to build per-repo code graphs (`src/tsubasa/distill.py:581-602`).

### Deployment and ergonomics

Nothing has to run. `uv tool install tsubasa` plus the plugin install is the
whole setup, and `tsubasa init` scaffolds, detects sources and ingests in one
command. Storing an event needs no key and no model. The deterministic
adapters (git, ADR, incident, doc, code) work offline. `study`, `resolve`,
`profile` and the query expansion need the Claude CLI, and degrade to a failed
stage or a lexical-only query without it (`src/tsubasa/cli.py:919-920`,
`src/tsubasa/semantic.py:72-77`). The store is plain text in git, readable and
repairable by hand, and `tsubasa rebuild` regenerates the derived files from
the log. A team shares it by committing `.tsubasa/`.

## 4. Essential Implementation Paths

**Capture from sources.** `cmd_ingest` runs each configured adapter's
`collect()`, appends events not already in the log, saves the code snapshot,
then calls `_apply_and_regen` (`src/tsubasa/cli.py:365-400`). Adapters live in
`src/tsubasa/adapters/`. `gitlog.py` emits tag releases, ADR-threaded merge
commits, and one event per revert carrying git's own reason
(`src/tsubasa/adapters/gitlog.py:22-52`, `:167-214`). `adr.py` parses MADR and
KEP-style records; `docs.py` and `incident.py` take prose directories;
`code.py` reads compose, Kubernetes and build manifests into the snapshot.

**Capture from the conversation.** `tsubasa event add` builds an Event from
flags, refuses an existing id, appends it and runs `_apply_and_regen`
(`src/tsubasa/cli.py:480-505`). The inject and capture skills tell the model to
restate the write in one line and run the command on confirmation
(`plugin/skills/inject/SKILL.md:20-31`, `plugin/skills/capture/SKILL.md:20-30`).

**Apply and regenerate.** `_apply_and_regen` applies each new event to the
saved graph and writes the event again so a `disputed` verdict persists. It
then saves entities and relations, queues questions and regenerates the tiers
(`src/tsubasa/cli.py:457-475`).

**Consolidation.** `study` sends 250-commit chunks of the last three years,
and capped doc prose, to `claude -p` on Haiku, six at a time, and turns each
theme into an event (`src/tsubasa/distill.py:28-56`, `:116-240`, `:499-528`).
`resolve` asks a model to cluster duplicate entities per type and writes the
alias map, which replay applies (`:750-787`). `profile` writes LLM summaries
for hub entities into `profiles.toon`, overlaid on every replay (`:792-834`,
`src/tsubasa/graph/assemble.py:120-129`).

**Retrieval.** `cmd_query` merges code and event entities, runs
`_semantic_match`, prints `serialize`, then anchors and graphify anatomy
(`src/tsubasa/cli.py:690-752`). `--timeline` calls `query_mod.timeline`
(`:697-702`); `--unanchored` calls `_print_constraints` (`:755-783`).

**Context injection.** `CLAUDE.md` carries two includes,
`@.tsubasa/persona.md` and `@.tsubasa/memory/hot.md`
(`src/tsubasa/scaffold.py:26-28`). The SessionStart hook prints a
graph-first instruction and, outside clear and compact, prints `hot.md`
(`plugin/hooks/session_start.sh:22-45`).

**Correction.** Supersession and dispute in `reconcile_event`
(`src/tsubasa/graph/reconcile.py:28-59`); goal resolution in `cmd_goal_set`
(`src/tsubasa/cli.py:669-685`); retraction through an `upgrade` step
(`src/tsubasa/upgrade_steps.py:168-202`).

**Tests.** `tests/` holds 416 pytest functions;
`tests/test_benchmark_harness.py` covers the harness with a stub model.

## 5. Memory Data Model

Three published JSON Schemas define the contract (`schema/event.schema.json`,
`schema/entity.schema.json`, `schema/relation.schema.json`). In code:

- **Event** (`src/tsubasa/models.py:70-117`): `id`, `type`, `ts`, `title`,
  `summary`, `impact`, `domains`, `actors`, `trust`, `refs` (kind and id:
  pr, adr, file, url, commit, event, entity, doc), `supersedes`, `body`,
  `source` (adapter name), `disputed`, `derived_entities`,
  `derived_relations`.
- **Entity** (`:120-161`): id, type, name, description, aliases, domains,
  `status`, `superseded_by`, profile summary and key facts, `source_events`,
  `last_touched`, `impact`.
- **Relation** (`:164-181`): source, predicate, target, `ts`, `provenance`
  (the event id).

Entity ids follow prefix conventions (`svc-`, `adr-`, `goal-`, `inc-` and
others). A relation endpoint that is neither a known entity, a conventional id
nor a path becomes a key fact on the known side rather than an edge
(`src/tsubasa/graph/assemble.py:18-30`, `:93-105`).

Provenance is strong for events and relations and absent for overlays. Every
relation names the event that produced it; every entity lists its source
events. Aliases and profiles carry no event id.

**Temporal fields.** One per event, `ts`. The ADR adapter treats it carefully.
A sibling tracker's `status` is today's value, so it is split into a second
event dated by `last-updated`, else by the commit that last changed the status
line, else by the ingest date, and never earlier than the decision
(`src/tsubasa/adapters/adr.py:13-20`, `:138-141`, `:206-242`). Elsewhere `ts`
is whatever the writer supplies. `event add` defaults to now and takes `--ts`
(`src/tsubasa/cli.py:482`); the doc adapter uses the doc's `date` or the
ingest date (`src/tsubasa/adapters/docs.py:63`); `study` uses the date the
model returns (`src/tsubasa/distill.py:502`).

**Scope.** One store per workspace. `domains` weight the temperature score and
split the warm files; no query takes a scope argument.

## 6. Retrieval Mechanics

`match_entities` compares query tokens to entity ids, names and aliases
token-for-token, so the alias `doc` cannot match inside `dockershim`. A whole
name matched as a phrase scores highest; otherwise each hit is weighted by
inverse document frequency (`src/tsubasa/graph/query.py:28-85`).

`title_events` matches query stems into event titles, needs two hits when the
query has two meaningful tokens, and ranks by rarity. A hit counts as
discriminating only when its title token appears in at most three titles
(`:133-226`). This exists because a deterministic adapter attaches a revert
only to its repository entity, so entity walking cannot reach it (`:467-481`).

`subgraph` walks two hops from the matched entities and stops expanding
through hub nodes whose degree exceeds twenty times the median, with a floor
of 25 (`:243-301`). The comment gives the measured reason: on the reference
corpus two hops through two repository nodes returned 638 relations, 91% of a
91 KB answer.

`serialize` prints matched entities with status labels, title-matched events
(a revert first, as `NOT PRESENT`), relations capped at 12 and source events
capped at 5, each cap with an explicit elision line (`:304-401`). Source
events print `[DISPUTED]` and `[trust=low — doc-derived, verify in code]`
(`:385-387`). None of these markers removes a row.

The escalation ladder spends one model call when the title match is not
discriminating. The model receives the full vocabulary and may only return
tokens from it; anything else is dropped, and the cost is appended to
`.tsubasa/semantic-cost.jsonl` (`src/tsubasa/cli.py:786-808`,
`src/tsubasa/semantic.py:64-117`).

`--timeline` replays the matched topic's events in ascending order, grows the
set along `reverts`, `supersedes` and `caused_by` edges, and leads with a
verdict line: `SUPERSEDED`, `NOT PRESENT (reverted ...)`, or the current
status (`src/tsubasa/graph/query.py:433-506`, `:702-739`). A revert or
supersession whose event carries under 20 characters of reason beyond its own
title gets *"— reason: not recorded"* after the citation (`:625-648`).

`--unanchored` inverts the default. Only discriminating title hits print. With
none, the output is `NO RECORDED CONSTRAINT` and an instruction to mark every
claim uncited, with no vocabulary hint, relation walk or code anatomy
(`src/tsubasa/cli.py:755-783`).

**hot.md** is a map rather than a cache: open goals first, then services,
externals, incidents and document corpora, then the topology between them.
Its budget is 25% of a 200,000-token window
(`src/tsubasa/memory/tiers.py:87-145`, `src/tsubasa/config.py:27-30`). Goals
are filtered to `active` (`src/tsubasa/memory/tiers.py:98`). Map rows are not
filtered by status, and `_map_block` prints none (`:70-84`, `:187-215`). An
incident retracted as `dropped` therefore stays in the hot map with no marker,
while `query` labels it `[DROPPED]` (`tests/test_upgrade_steps.py:119-120`).

## 7. Write Mechanics

Writes are explicit commands. The agent's path is `tsubasa event add` from a
skill; sources come in through `ingest`, `pull` and `study`. Deduplication is
by event id: content-hashed for ADRs and docs, date and title for manual and
studied events. The id is checked before append on every path except
`_apply_and_regen`'s own write-back (`src/tsubasa/cli.py:391`, `:484-485`,
`src/tsubasa/distill.py:233`, `:472`).

Every event passes `redact_event` before disk. It replaces JWTs, AWS keys,
private keys and `password=`-style values in the title, summary, body and
derived descriptions (`src/tsubasa/redact.py:12-45`). `tsubasa doctor` scans
the graph again for secrets (`src/tsubasa/cli.py:1044-1049`).

The trust arbitration covers the `supersedes` list only. A derived entity that
carries a non-active status sets it with no trust comparison
(`src/tsubasa/graph/assemble.py:46-48`). Its producers are `goal set` (trust
`high`), retraction (default `normal`), and ADR status events, whose trust
follows the document's (`src/tsubasa/cli.py:676-682`,
`src/tsubasa/upgrade_steps.py:183-188`, `src/tsubasa/adapters/adr.py:229-241`).

Trust is the writer's choice. `event add --trust` accepts all three levels
(`src/tsubasa/cli.py:1256`), and the inject skill tells the model to use
`high` for firsthand statements and `low` for hearsay
(`plugin/skills/inject/SKILL.md:61-65`). DESIGN.md says docs outside
`adr/` and `decisions/` ingest at `trust: low` (`DESIGN.md:152`). That holds
for non-ADR files under the ADR adapter and for studied docs
(`src/tsubasa/adapters/adr.py:148-152`, `:186`, `src/tsubasa/distill.py:490`).
The `doc` adapter sets no trust, so its events take the `normal` default
(`src/tsubasa/adapters/docs.py:61-74`, `src/tsubasa/models.py:80`).

### Operational cost

- **`event add` blocks on no model.** It appends, replays the new event
  against the saved graph and regenerates every tier file, so each write reads
  every entity and event (`src/tsubasa/memory/tiers.py:41-67`). A new memory
  is queryable at once, and reaches `hot.md` at the next session start only if
  it is a goal or a map entity.
- **`study` is the expensive pass:** one `claude -p` call per 250 commits and
  per doc file, run by hand or by `pull --study`. Nothing schedules it.
  DESIGN.md §5.6 describes a periodic pass that rolls old events into period
  summaries (`DESIGN.md:414-417`); no code implements the roll-up.
- **Reads:** a plain query can spend one Haiku call on expansion. `hot.md` is
  injected through `CLAUDE.md`, so it sits in the system prompt and changes
  whenever a write regenerates it.
- **Temperature:** recency with a 90-day half-life, impact and domain weight.
  The configured `access` weight of 0.1 multiplies a constant `0.0`
  (`src/tsubasa/memory/temperature.py:39-52`, `src/tsubasa/config.py:27`).

## 8. Agent Integration

The plugin registers four hooks (`plugin/hooks/hooks.json:1-56`).
SessionStart names the persona, demands `tsubasa query` as the first tool call
and loads `hot.md`. SubagentStart injects house rules into every subagent.
UserPromptSubmit pipes the payload to `tsubasa context-check`, which asks
which context a deictic prompt means when the session has touched two
(`plugin/hooks/context_check.sh:1-37`). PreToolUse on Edit, Write and
NotebookEdit enforces `delegate_only`, which blocks the main session from
writing source code (`plugin/hooks/delegate_only.sh:41-59`).

That hook leaves `.tsubasa/**`, `docs/**`, `**/adr/**` and every `*.md`
writable (`:47-52`). The main session can therefore edit the event log and the
generated tiers directly, skipping redaction and reconciliation. The hook
calls itself *"a discipline guard, not a security boundary"* (`:44`).

Five skills route the model: `captain-recall`, `captain-capture`,
`captain-inject`, `captain-onboard` and `captain-delegate`. The recall skill
opens with *"This skill is READ-ONLY"* and *"never write events from here"*
(`plugin/skills/recall/SKILL.md:11-14`). Its "Learn on miss" section then
instructs one `tsubasa event add` after answering, with no confirmation step
(`:95-108`).

Adapting it to another agent is straightforward: the CLI prints text, and the
TOON files have published schemas. The hooks and skills are Claude Code
specific.

## 9. Reliability, Safety, and Trust

**Provenance** is the strongest property. Every relation names its event,
every event its refs, and the timeline cites a sha where one exists
(`src/tsubasa/graph/query.py:693-699`). The recall skill forbids emitting an
id not seen in the session's query output
(`plugin/skills/recall/SKILL.md:119-122`).

**Uncertainty is representable and unenforced.** `disputed`, `trust=low` and
`superseded` all reach the model as labels. Whether an answer honours them
rests on skill prose (`plugin/skills/recall/SKILL.md:127-132`).

**The confirmation gate is a request to the model.** Inject and capture ask
it to restate and wait for "Correct?". The CLI accepts any `event add` the
agent runs, and recall's learn-on-miss write omits the step.

**`--as-of` answers the wrong question for backdated writes.** Replay keeps
events by their own `ts` (`src/tsubasa/graph/assemble.py:143`,
`src/tsubasa/cli.py:707`). A fact recorded on 1 December 2026 with
`--ts 2025-01-01` appears in an as-of-2025 answer, and a studied theme lands
on whatever date the model returned. An undated doc is dated to its ingest, so
it is absent from as-of answers before then however old it is.

**The event log is not an audit log.** `append_event` rewrites the month's pack and drops any record with the same id, so the log is not append-only (`src/tsubasa/storage.py:90-99`). The `resolve` alias map, `profile` summaries and question closes change answers without writing an event, so it does not cover every mutation (`src/tsubasa/distill.py:785-786`, `:832-833`, `src/tsubasa/graph/reconcile.py:138-149`).

**Overlays escape the log.** `resolve` folds one entity into another through
`aliases.toon`, and `profile` writes summaries that print first under a
matched entity (`src/tsubasa/graph/query.py:343-344`). Neither leaves an
event, so the log cannot say why an entity reads the way it does after either.

**Concurrency.** Appending reads, rewrites and renames the whole month's pack
(`src/tsubasa/storage.py:90-99`), so two concurrent writers to one month lose
an event. Sharing through git meets a second edge. Each pack opens with an
item count, `events[N]:` (`src/tsubasa/toon.py:7-8`), so two branches
appending to one month both edit that line. The storage comment promises
*"clean append-only merges"* (`src/tsubasa/storage.py:68-73`).

**Prompt injection.** Commit subjects, revert bodies and document prose are
ingested and reach the model through `hot.md` and query output, and studied
themes are model-written. Redaction covers secrets, not instructions.

**Deletion.** The CLI has none. Removing a fact means editing the TOON files
and rewriting git history.

## 10. Tests, Evals, and Benchmarks

The suite covers matching, timeline verdicts, reconciliation and the question
queue, ADR temporal splitting, atomic writes, redaction, hooks, upgrades and
the benchmark harness. I did not run it.

**Negative cases on the read path.** The timeline tests assert that an
unrelated revert stays out of a topic's sequence while its two rows are
present, and that a revert dated after `--as-of` stays out while the add is
present (`tests/test_query_timeline.py:108-130`). The matcher test asserts a
short alias does not match inside a longer word, against a fixture holding
that alias (`tests/test_query_match.py:19-26`). The `--unanchored` tests
assert near-misses are not printed (`tests/test_query_unanchored.py:38-58`).

**What is not tested.** No test reads `hot.md` after a retraction, so the
unfiltered map row is not covered. No test exercises a backdated `--ts` under
`--as-of`. The low-trust dispute test checks that the old entity stays active
and a question exists (`tests/test_core.py:77-86`); none checks what a query
shows for the disputed event.

**The benchmark.** `benchmark/` holds a paired harness: 72 questions in ten
categories over four pinned public repositories. Each is answered by Claude
Code with and without the captain and graded by a blind judge against a
rubric of required facts and forbidden claims, with citations resolved
mechanically (`BENCHMARK.md:69-83`, `benchmark/harness/`). The captain arm
runs behind a query-only shim and a graph fingerprint taken before and after
(`benchmark/harness/guard.py:18`, `:99`, `benchmark/harness/runner.py:263`,
`:360-393`). The 144 turn-one judge files recompute to 55 and 63 correct. The
document states its limits: one draw per question, four categories tied at
ceiling, completeness not measured (`BENCHMARK.md:120-130`). The fixture
graph lives in a separate repository, `ramarahmanda/tsubasa-workspace`, which
I did not read.

No paper exists for this project: README.md, DESIGN.md and BENCHMARK.md carry
no arXiv id, DOI or citation block.

## 11. For Your Own Build

### Steal

- **Split a mutable status off its dated record.** Date the status by when it
  was observed, from the commit that wrote it, and refuse a date before the
  decision. A replay to a past date then says "not recorded" instead of
  back-dating today's value.
- **Lead every answer with the resulting state.** Put a revert or a
  supersession on the first line, so a reader who stops there is right.
- **Mark a missing reason as data.** "Reason: not recorded" on the row stops a
  downstream model from inventing one.
- **Give the agent a query that can say nothing.** A constraint check that
  prints only discriminating hits, or an explicit "no recorded constraint", is
  a different tool from a recall query that escalates on a weak match.
- **Do not expand a graph walk through hub nodes,** with the threshold
  relative to the median degree rather than a constant.
- **Let a model expansion select only from your vocabulary,** and drop
  anything it returns that is not in it.

### Avoid

- **One timestamp read as both clocks.** If an as-of query promises "what we
  knew then", store the write time and filter on it too.
- **Trust as a label.** If a low-trust or disputed record must not be acted
  on, filter it out of the default read and give the reader an opt-in.
- **Model-written overlays outside the log.** An alias merge or a summary
  that changes answers should be an event like any other write.
- **A count header in a file two branches append to.**

### Fit

This suits an engineering team that wants decisions, incidents and reverts to
travel with the code and runs Claude Code as its agent. It costs nothing to
operate, and the store outlives the tool. It is not a correctable memory in
the strict sense: it keeps everything, labels what it doubts, and leaves the
model to honour the labels. Teams that need deletion, per-user scope, or a
review queue that blocks a write should look elsewhere.

## 12. Open Questions

- Will `_entity_trust` aggregate trust from source events, and will a disputed
  or low-trust event be filtered from any default read?
- Should a retracted or superseded map entity leave `hot.md`, or carry its
  status there?
- How do teams resolve a git conflict on a pack's `events[N]:` line, and what
  does the decoder do with items past the count, since its loop stops at `n`
  (`src/tsubasa/toon.py:246`)?
- Is the README's *"anchored_to → … ← verified live"* a planned check? No code
  uses the predicate, and the anchor module performs no existence check on an
  anchored file.
- Is the DESIGN.md §5.6 roll-up of old events into period summaries planned?

## Appendix: File Index

- **Storage and schema:** `src/tsubasa/models.py`, `src/tsubasa/storage.py`,
  `src/tsubasa/toon.py`, `src/tsubasa/atomicio.py`, `schema/*.schema.json`.
- **Write path:** `src/tsubasa/cli.py` (`cmd_ingest`, `_apply_and_regen`,
  `cmd_event_add`, `cmd_goal_set`), `src/tsubasa/adapters/`,
  `src/tsubasa/redact.py`, `src/tsubasa/upgrade_steps.py`.
- **Assembly and reconciliation:** `src/tsubasa/graph/assemble.py`,
  `src/tsubasa/graph/reconcile.py`.
- **Retrieval:** `src/tsubasa/graph/query.py`, `src/tsubasa/semantic.py`,
  `src/tsubasa/graph/anchors.py`, `src/tsubasa/graph/graphify_bridge.py`.
- **Context assembly:** `src/tsubasa/memory/tiers.py`,
  `src/tsubasa/memory/temperature.py`, `src/tsubasa/scaffold.py`.
- **Background passes:** `src/tsubasa/distill.py`, `src/tsubasa/llm.py`.
- **Plugin:** `plugin/hooks/*.sh`, `plugin/hooks/hooks.json`,
  `plugin/skills/*/SKILL.md`.
- **Tests and evals:** `tests/`, `benchmark/harness/`,
  `benchmark/results/latest/`, `BENCHMARK.md`.

### Recorded searches

Run from the clone root at the pinned revision. Each pattern was first checked
against a term it ought to match.

- `git grep -n -E 'if .*\.disputed|not .*\.disputed|disputed\]' -- src` — `src/tsubasa/cli.py:779` and `src/tsubasa/graph/query.py:385`, both building a `[DISPUTED]` label; no read filters on it. Control: `git grep -n -E 'disputed' -- src | wc -l` — 12.
- `git grep -n -E 'recorded_at|valid_from|ingested_at|known_at'` — no match; control `git grep -c -E 'ts' -- src/tsubasa/models.py` — 22.
- `git grep -n -i -E 'tombstone|rejected_value|forget' -- src plugin` — no match; control `git grep -c -i 'supersed' -- src/tsubasa/adapters/adr.py` — 19.
- `git grep -n -E 'unlink\(|rmtree|\.remove\(' -- src` — a temp file in `atomicio.py`, graphify scratch files in `distill.py`, legacy event files migrated into packs at `storage.py:129`, and a list removal at `upgrade_steps.py:85`; no path deletes an event or an entity.
- `git grep -n -i -E 'user_id|tenant|project_id|agent_id|namespace' -- src` — Kubernetes namespaces in the code adapter and `argparse.Namespace`; no scope key on a read.
- `git grep -n 'ENTITY_STATUSES'` — the declaration at `src/tsubasa/models.py:21` only; nothing validates a status against it.
- `git grep -n -E '"access"|access\]' -- src` — the default weight at `src/tsubasa/config.py:27` and the `* 0.0` at `src/tsubasa/memory/temperature.py:45`.
- `git grep -n -E 'period summar|roll old'` — `DESIGN.md:417` only.
- `git grep -n -E 'trust=' -- src/tsubasa/adapters/docs.py src/tsubasa/adapters/incident.py src/tsubasa/adapters/gitlog.py` — no match; control on `src/tsubasa/adapters/adr.py` — 2.
- `git grep -n -i 'anchored_to'` and `git grep -n -i 'verified live'` — `README.md:97` only.
- `git grep -n -i -E 'verif(y|ied)[[:space:]]+live|is_file\(\)|exists\(\)' -- src/tsubasa/graph` — a graph.json presence check in `graphify_bridge.py:54` and the questions file in `reconcile.py:98`; no anchor existence check.
- `git grep -n -E 'questions close' -- plugin src` — the inject skill and the CLI usage text; the agent is the documented caller.
- `git grep -n -i -E 'arxiv|bibtex|doi|citation' -- README.md DESIGN.md BENCHMARK.md` — no paper reference.
- `git ls-files | grep -i workflow` — no match; `.github/` holds only `dependabot.yml`.

## History

**2026-12-14** — [`e1197729f934d34c65f6f1dc986eef867f98503b`](https://github.com/ramarahmanda/tsubasa/commit/e1197729f934d34c65f6f1dc986eef867f98503b) — first report, at the release commit for 0.2.3 and plugin 0.1.21, dated 10 December 2026. One mark, `negative_eval` on the timeline and matcher tests; `audit_log`, `trust_state`, `bitemporal` and `human_review` are withheld for the reasons in [section 2](#2-mental-model) and [section 9](#9-reliability-safety-and-trust). Screened before reading: a Claude Code plugin with hooks a harness would run, read as data; `tests/conftest.py`; two dependency files inside the cooldown. Read with `git grep` and `sed`; nothing installed, built or run. The benchmark's turn-one verdict counts were recomputed from the committed judge files.
