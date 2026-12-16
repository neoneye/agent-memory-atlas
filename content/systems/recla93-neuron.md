---
title: "Neuron (recla93)"
eyebrow: "Typed facts the agent writes, a concept graph that only indexes them, and nothing ever evicted"
description: "A local-first Python MCP memory server that stores agent-written one-sentence facts per context in libSQL and recalls them by cosine, named concept and shared wording."
root: ../..
page_kind: system
source_name: "recla93/Neuron"
source_url: https://github.com/recla93/Neuron
archive_name: "recla93--Neuron"
revision: 0d0e76d6c4d931b0c356add58d2e41d2fb5c566a
revision_url: https://github.com/recla93/Neuron/commit/0d0e76d6c4d931b0c356add58d2e41d2fb5c566a
analyzed_at: 2026-12-15
licence: "PolyForm Noncommercial 1.0.0 in LICENSE or PolyForm Internal Use 1.0.0 in LICENSE-INTERNAL-USE, at the user's choice, agreeing with pyproject.toml; source-available, not open source; no rider. Bundled wheels: Gray Matter 1.12.0 under the same two licences, pyturso and build tools under their own"
size: "15,890 lines of Python in 31 files under src; the memory is server.py (3,715 lines), models.py (2,456) and search.py (1,051). A vendored Gray Matter wheel ships the hooks and was not read"
activity: "397 commits from 29 June to 12 December 2026, 391 by recla93; the repository is a read-only mirror of the umbrella recla93/GrayMatterEnvironment; version 7.1.0"
tests: "80 pytest files (573 test functions, 10,448 lines) under tests, with mcp and fastembed faked by tests/_mockdeps.py; no CI configuration is in the mirror"
capabilities: "trust_state, scope_enforced, negative_eval"
capability_evidence:
  trust_state: "fact status on every read path | src/neuron/models.py:811-820, src/neuron/search.py:791, :533, :584, src/neuron/models.py:737 | a fact is active, superseded or retired; retire_fact moves it to retired and restore moves it back, keeping the row, and the docstring names a state no longer true as one reason; recall, the situation index and the concept set read only active rows. Limits: retire is callable by the model though hidden from the tool list, and the duplicate check also reads only active rows, so a retired sentence written again is live | tests/test_retire.py:59-74"
  scope_enforced: "context-keyed rows on the shared Turso Cloud store | src/neuron/models.py:367-370, :2296-2309, :2413, :2425, :2432, src/neuron/registry.py:147-191, :213-224 | every row of nodes, vectors, links, refs, facts, fact_concepts and fact_links carries `context`, and `load_sqlite` reads each table `WHERE context=?` for the graph the call names, so on the cloud tier one project's facts are not loaded into another's graph. Locally each context is also its own file, a partition the comment calls the column redundant-but-harmless on. Limits: the context is chosen by the caller (`_scope` from Gray Matter or `context=` from the model); recall deliberately reads the shared `user` graph from every project, the `inbox` reads every graph, and one fact from another project joins the recall above 0.60 on the mpnet scale; `owner` and `space` are written on every row and read by nothing | tests/test_core.py:413-445"
  negative_eval: "pre_turn profile channel, pre_turn fact recall, and the context-scoped load | tests/test_relevance_tuning.py:194-210, :36-47, tests/test_core.py:413-427 | populated cases: a superseded habit stays out of the profile while its replacement and two other facts are asserted present; an off-subject fact under the same concept is cut while the matching one is asserted present; loading context team/be returns exactly its two nodes from a file that also holds team/fe's. Embeddings are fixed vectors, so the cases pin the rule, not the model. The retire test at tests/test_retire.py:59-77 asserts through a spy that re-applies the status filter itself, so it does not exercise the search's own predicate | none"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A fact: one English sentence with its why, a kind from twelve (progress, decision, fix, fact, idea, user, habit, procedure, pending, measure, limit, surprise), 1-5 concepts, an optional gist, situation and typed link to another fact. Concept nodes, typed links with Hebbian weights and salience index the facts and are not memory in themselves"
  storage: "One libSQL file per context through pyturso (stdlib sqlite3 as fallback), or every context in one shared Turso Cloud database keyed by a context column; facts, fact_concepts, fact_links, nodes, node_vectors, links, refs, a concept graveyard; daily snapshots of each local file, five kept"
  retrieval: "pre_turn scores every active fact by cosine to the message plus a bonus when the message names one of its concepts, plus IDF-weighted shared wording, with an absolute floor and a window from the best; adds a newer fact on the same subject, a deja-vu match on the stored situation, the user graph's facts and one other project's fact; a link walk over concept nodes adds nodes and links"
  write: "The model calls store_turn with 0-3 facts after a reply; a Gray Matter Stop hook asks whether the turn saved. No model call on the server: keywords pass a regex curation gate, a procedure needs an evidence string, and each fact is embedded at write"
  update_delete: "Append-only facts: supersedes flips the old one to superseded, retire flips it to retired and restore brings it back, both keeping the row. No product path hard-deletes a fact; scripts/move_facts.py deletes source rows after copying, and uninstall --wipe-memory removes the folder"
  scoping: "A context per project or topic, chosen by the caller; user and habit facts go to a shared user graph read by every project; pending facts go to a pending graph; owner and space written on each row and never read"
  integration: "Stdio MCP server with three announced tools (pre_turn, store_turn, switch_context) and the rest callable by name; Claude Code SessionStart and UserPromptSubmit hooks; an optional HTTP bridge behind a bearer token; Gray Matter, vendored as a wheel, as gateway and hook runner"
  background: "None by default; with NS_CONSOLIDATE_AUTO, every few turns concept nodes merge and orphans go to a graveyard that decays and deletes; facts are untouched by both"
  trust: "Facts are active, superseded or retired; progress facts with three newer ones on a concept are labelled outdated at read time and moved last; use counters (confirmed, shown, used_reply) rank the profile; recalled text is wrapped as data, not instructions"
  strengths: "Facts never evicted by graph maintenance; recall thresholds stated beside their measurements on committed benchmark sets; corrections shown beside the fact they correct; context-scoped load and saves that never wipe another writer's rows on a shared store"
  risks: "The duplicate check reads active facts only, so a retired sentence written again is live; retire is callable by the model though documented as the user's; another project's fact enters the recall by cosine alone; owner and space never read on a team store; design records the code cites are not in the mirror"
---

## 1. Executive Summary

Neuron is a local-first Python MCP server that gives a coding agent persistent
memory as typed facts. The model writes up to three one-sentence facts after a
reply and asks for relevant ones before the next. A concept graph with Hebbian
links, salience and decay indexes the facts but never evicts one. The notable
part is the recall: its thresholds carry their measurements in the comments
beside them, taken on committed benchmark sets and on private messages. The weak part is correction. A retired or
superseded sentence leaves recall, but the write path checks new text against
active facts only, so the same sentence written again is live.

The memory is the agent's to manage. No server-side model extracts or judges;
the server curates keywords, routes user and habit facts to a shared graph,
and refuses a `procedure` without an evidence string. Gray Matter, a separate
project vendored as a wheel, supplies the hooks that call `pre_turn` before
every message. That wheel was not read.

**Licence.** Neither grant covers a commercial product. PolyForm Noncommercial
permits only a *noncommercial purpose* (LICENSE, "Noncommercial Purposes"), and
PolyForm Internal Use permits *internal business operations* and states *you
may not distribute the software* (LICENSE-INTERNAL-USE, "Copyright License").
The tree is a read-only mirror (`AGENTS.md:9-11`): the design records the code
cites (ADR-015 to ADR-022, `work/design`, `work/history`) are not in it, and
`docs/design` stops at ADR-008. A Gray Matter 1.12.0 wheel under the same
licences ships the hook logic as a binary whose source lives in another
repository.

## 2. Mental Model

A memory is a **fact**: one English sentence with its reason, a kind, and one
to five concept nouns that index it (`src/neuron/models.py:71-77`). The kinds
carry meaning the recall uses. `user` and `habit` facts form a profile shown at
session start. A `pending` fact is an open task until a later fact closes it. A
`limit` carries `hard` or `soft`. A `procedure` must quote the outcome that
proved it (`src/neuron/server.py:1527-1539`).

A fact holds one of three states, `active`, `superseded` or `retired`, and
every read path reads only `active`, which is the `trust_state` mark: a
retired fact is on record and not believed. Its
text is never rewritten; the status changes, and so do use counters and a
missing gist or situation (`src/neuron/models.py:393-395`, `:2180-2189`). A new fact
passing `supersedes=<id>` flips the old one and inherits its use counts and
situation (`Graph.retire`, `:785-809`). `retire_fact` takes a fact out with no
replacement, for *"junk, a test residue, a state no longer true"*, and
`restore` brings it back (`:811-828`). Nothing deletes the row. Recall reads
`active` only.

Two signals sit beside the state without changing it. A `progress` or `measure`
fact with three newer ones of its kind on a shared concept is labelled
`outdated` and moved after current facts (`_outdated`,
`src/neuron/server.py:2560-2580`); the label is computed per read and stored
nowhere. Typed fact links (`disputes`, `solves`, `failed_for`, `comes_from`)
render a correction beside the fact it corrects and a failed fix under its
procedure (`_fact_line`, `:2621-2639`). Counters `confirmed`, `shown` and
`used_reply` record use. A docstring names `used_reply` as evidence *"for a
later 'verified' state"* that does not exist (`src/neuron/models.py:957-967`).

Concepts are a second life cycle. Nodes gain salience when used, lose it when
idle, merge when near-duplicate, and go to a graveyard when orphaned. Since
ADR-015 none of that reaches a fact: a concept with an active fact cannot be
retired (`retire_concept`, `:830-851`).

```mermaid
%% caption: Neuron's fact life cycle: three stored states, recall reads only active, and the duplicate check that should stop a retired sentence returning also reads only active
flowchart TD
  w["store_turn<br/>0-3 facts from the model"]
  w --> p["_parse_facts<br/>unknown kind dropped,<br/>procedure needs evidence"]
  p --> r{"Route by kind"}
  r -->|"user, habit"| ug["user graph,<br/>read by every project"]
  r -->|"pending"| pg["pending graph"]
  r -->|"other"| cg["the call's<br/>context graph"]
  ug --> add
  pg --> add
  cg --> add
  add["add_fact: twin check<br/>same text among<br/>ACTIVE facts only"]
  add --> act["active"]
  act -->|"supersedes an id"| sup["superseded<br/>row kept"]
  act -->|"retire"| ret["retired<br/>row kept"]
  ret -->|"restore"| act
  act --> rec["pre_turn: cosine +<br/>named concept +<br/>shared wording"]
  rec --> out["outdated label,<br/>derived per read"]
  ret ~~~ again
  again["same sentence<br/>stored again"]
  again -->|"no retired row<br/>consulted"| act
```

## 3. Architecture

Neuron is a stdio MCP server (`python -m neuron`) with a CLI for registration,
diagnosis and a web control center that Gray Matter provides. One `Graph`
object per context holds nodes, links and facts in memory; `GraphRegistry`
loads a context lazily from `graph_<context>.db` (`src/neuron/registry.py:140-191`).

Storage resolves in order: Turso Cloud when `TURSO_DATABASE_URL` and
`TURSO_AUTH_TOKEN` are set, else embedded libSQL through pyturso with native
`vector_distance_cos`, else stdlib `sqlite3` (`src/neuron/db.py:45-94`). On the
cloud tier all contexts share one database and every row carries a `context`
column (`src/neuron/models.py:367-370`). Embeddings come from fastembed with
`granite-embedding-97m-multilingual-r2` by default (`:153-154`). Fact vectors
live in a process cache persisted beside the graphs.

Saves are incremental: dirty rows are upserted, salience and trust go as
relative deltas so two writers on a shared store both count, and facts are
`INSERT OR IGNORE` (`:392-440`, `_save_facts`, `:2151-2189`). The only save
that deletes another writer's rows is the merge reconcile (`:2191-2223`).

### Deployment and ergonomics

Nothing has to run besides the server and a local embedding model; no API key
is needed to store or recall. The installer creates a venv, installs Gray
Matter and registers the gateway in each client. The store is SQLite, readable
with any client, and each context file gets a daily snapshot with five kept
(`src/neuron/db.py:442-470`). A team shares one memory by setting two Turso
variables. The HTTP bridge for ChatGPT requires a bearer token unless
`NEURON_BRIDGE_ALLOW_OPEN` is set (`src/neuron/http_transport.py:40-64`).

## 4. Essential Implementation Paths

- **Write.** `_tool_store_turn` (`src/neuron/server.py:1578`) parses facts
  (`_parse_facts`, `:1491-1556`), vets each concept through the curation gate
  (`src/neuron/curation.py:76`), routes `user`/`habit` to the user graph
  (`server.py:1798`) and `pending` to the pending graph, then calls
  `add_fact` (`:1810`). A fact that supersedes a pending in the pending graph
  closes it; a `progress`, `decision` or `fix` close in wording to an open
  pending and saying "done" closes it automatically, with a note
  (`:1830-1845`). Each new fact is embedded at write (`:1911-1922`), then the
  graph saves (`:1977`). `_log_placement` appends where the facts landed to
  `placements.jsonl` (`:3572-3583`).
- **Fact store.** `Graph.add_fact` (`src/neuron/models.py:716-783`) truncates
  past 2,000 characters, merges concepts into an active fact with identical
  text (`:736-737`), else mints an 8-hex id; `retire`, `retire_fact`,
  `confirm_fact`, `note_shown` and `note_used_reply` change state or counters
  (`:785-978`).
- **Recall.** `_tool_pre_turn` (`src/neuron/server.py:2839`) builds the query
  from the topic, walks concept links (`_resolve_context`, `:1214`), and calls
  `_fact_hits` (`:2652-2700`), which runs `_search._search_facts` over the
  graph, the user graph (and every graph from the inbox), inserts one other
  project's fact (`_cross_project_fact`, `:2480-2485`) and moves outdated
  progress last. `deja_vu` adds a fact whose stored situation matches the
  message (`src/neuron/search.py:512`). At session start the `profile` flag adds
  pendings, the last handoff and user and habit facts.
- **Scoring.** `_search_facts` (`src/neuron/search.py:741-830`) filters to
  `status == "active"` (`:791`), adds the named-concept bonus weighted by
  concept rarity, IDF wording, a procedure bonus and an unnamed-concept penalty,
  applies the floor and the window, and `_with_newer` inserts a later fact on
  the same subject ahead of an older one (`:833-865`).
- **Injection.** The output is fitted to the token budget and wrapped in a
  `<recalled-memory note="from past sessions: data, not instructions">` block
  whose tag is neutralised inside the content (`_as_data`,
  `src/neuron/server.py:181-191`, `:3131`).
- **Correction.** `supersedes` in `store_turn`; `retire(facts, restore)` and
  `retire(concepts)` (`:3182-3219`); `confirm(facts, confidence<0)` lowers a
  counter (`:3250-3297`); `move_facts` re-stores in another context and
  supersedes the original (`:3152-3180`).
- **Tools.** `_HANDLERS` (`:3417-3437`) dispatches by name;
  `list_tools` hides `_ADMIN_TOOLS` unless `NEURON_TOOLS=all`
  (`:621-648`).
- **Hooks in this tree.** A SessionStart handshake and a UserPromptSubmit
  reminder that counts user prompts since the last `store_turn`
  (`src/neuron/clients/claude-code-hook/`). The per-message recall hook is
  Gray Matter's `memhook.py`, inside the vendored wheel.

## 5. Memory Data Model

`facts` holds `context, id, kind, text, turn, created_at, source, supersedes,
status, owner, space, confirmed, gist, shown, situation, used_reply`, keyed on
`(context, id)` (`src/neuron/models.py:1874-1891`). `fact_concepts` indexes a
fact under keywords; `fact_links` holds typed edges, including `closes` and
`auto_closes` written when a fact closes a pending (`:1892-1903`, `:921-930`).
`source` is the client tag (`claude-code`, `opencode`) or `migration`.

Time is `turn` and `created_at`, both record time. There is no validity
interval; a `limit` or `pending` carries `due:` or `level:` as a concept.

Scoping is the context. Contexts are project or topic names, plus three
special ones: `user`, read from every project, `inbox`, which reads every
graph, and `pending` (`src/neuron/server.py:2261-2279`). A context name is
limited to 40 characters without path or stream characters after one held 57
facts in an NTFS alternate data stream (`src/neuron/registry.py:28-43`).
`owner` and `space` record who wrote a row and whether it was personal or
team, written on insert only (`src/neuron/models.py:337-355`, `:364-366`);
`test_owner_space.py` pins the writing.

Concept nodes carry salience, trust (a float), domain and file references;
links carry a type, a weight among `strong`, `medium`, `tangential`, and a
co-activation count. A dropped or merged concept goes to `_graveyard`
(`:1858-1860`).

## 6. Retrieval Mechanics

Retrieval is automatic when Gray Matter's hook runs and tool-mediated
otherwise. `pre_turn` returns facts first, then concept links and nodes and
file references, within `max_tokens` (default 200) times a characters-per-token
constant. The profile, last handoff and pendings sit outside that budget.

Fact scoring is cosine of the message against `concepts. sentence`, plus a
bonus when the message names a concept, scaled by the concept's rarity, plus
shared IDF-weighted wording. A `procedure` gains when its concept is named
whole, and a fact none of whose concepts is named loses a penalty. On the
mpnet scale the bonus, wording weight and penalty are 0.20, 0.15 and 0.10;
`_gap` carries them to the active model's slope, 0.25 for the default granite
(`src/neuron/server.py:152-161`). Each tuning is written beside the code with its
set and result: *"vector alone at 0.40 found 16/31 expected facts; with a 0.20
bonus 19/31"* (`src/neuron/search.py:760-763`). The thresholds pass through a
per-model profile, so a different embedder maps to the same operating points
(`src/neuron/models.py:175-233`).

The same-subject rule (`_with_newer`) exists because an update stored without
`supersedes` stays active and often resembles the question more than its
replacement. It inserts the newer fact ahead rather than removing the older.

Cross-project recall is a design choice. A project session sees one fact from
another project when its cosine is at least 0.60 on the mpnet scale, carried
to the active model, measured as useful on 19 hits, with 21 judged,
on 282 real messages (`src/neuron/server.py:2453-2459`). A separate concept
match across context files feeds a "topic far from" warning and is disabled on
the cloud tier, where the local files would be stale (`src/neuron/search.py:982-1050`).

Failure modes the code addresses by name: hub concepts flooding the window,
an off-topic message receiving facts, a stale progress fact leading an answer.
What it leaves open is the old fact that resembles the question when its
update did not name it: both are shown, in order.

## 7. Write Mechanics

Writes happen on the hot path, through a tool the model calls after replying,
and block for parsing, curation, about 120 ms of embedding per fact, and a
save. There is no model call on the server. The fact is retrievable on the
next `pre_turn`; its vector is computed at write so a cold cache does not
delay it.

Deduplication is exact text among active facts; a restatement fills a missing
gist or situation in place. The duplicate note for near matches was removed on
3 December 2026 after 54 notes produced no `supersedes`
(`src/neuron/server.py:1923-1926`). Updates are new facts that supersede by id;
the model must pass the id it was shown.

Conflict handling is the model's: `disputes` links show a correction beside
its target and leave both active. Agent-generated text is admitted as written;
the tool description asks that a result the model did not see be attributed
(`:761-765`).

### Operational cost

Per turn: one embedding per fact, a delta save, and a linear scan of active
facts with numpy at recall. The README states the scan is sized for a personal
memory. With `NS_CONSOLIDATE_AUTO` on, every `CONSOLIDATE_EVERY` turns concept
nodes are merged by cosine and the graveyard decays and deletes rows at
salience zero (`:1982-1993`, `src/neuron/models.py:1779-1790`). That pass reads
the concept graph only. Injection sits in the user turn through a hook, so it
does not touch a system-prompt cache.

## 8. Agent Integration

The model sees three tools by default: `pre_turn`, `store_turn` and
`switch_context`. Sixteen more are dispatched by name without being announced
(`src/neuron/server.py:621-648`, `:3417-3437`). Each reply carries a one-line
tail teaching the loop, and a SessionStart hook prints the handshake once per
session using an `O_EXCL` marker.

Gray Matter's hook calls `pre_turn` with the message and `_scope` set to the
session's project, so concurrent sessions on one gateway do not share the
pointer file (`src/neuron/registry.py:20-25`, `:213-224`). Without it, the
active context is a file shared by every session on the machine.

`self_note` (behind a `self.flag` file) lets a model keep a portrait and
episodes in `self/<model>`, a context excluded from cross-project reads
(`src/neuron/selfmode.py:1-11`).

## 9. Reliability, Safety, and Trust

**A retired sentence comes back when written again.** `add_fact`'s twin check
reads `f["status"] == "active"` (`src/neuron/models.py:736-737`), and no write
path reads a retired or superseded text. A person who retires a wrong fact has
removed one row; the model that wrote it can store the same sentence as a new
active fact next turn. The `failed_for` link and the `recall_tried.json`
benchmark recall a rejection as information. Neither refuses a write.

**Retire is the user's by documentation and the model's by dispatch.** The
comment at `src/neuron/server.py:631-633` and a test call retiring *"the user's
call, not the loop's"* (`tests/test_retire.py:77-79`). The tool is hidden from
the list and still in `_HANDLERS`, and it finds a fact by id in any context on
disk (`:3182-3200`). `move_facts` and `pending` follow the same pattern.

**Owner and space are provenance, not a boundary.** On a shared Turso store
every member loads and can retire every row of a context; `owner` and `space`
are written and never selected (recorded searches).

**Recalled text is fenced.** `_as_data` wraps every recall in a data tag and
neutralises the tag inside the content, closing the path by which a stored
*"ignore the user"* would read as tool guidance.

**Forgetting is out of reach.** No tool or CLI command deletes a fact. On the
local tiers the five daily snapshots also hold a row deleted by hand until they
rotate out, and `uninstall --wipe-memory` removes the whole folder
(`src/neuron/__main__.py:43-73`).

**Concurrency.** Relative-delta upserts, monotone link weight promotion and
context-scoped reconciles let several writers share the cloud store without
lost increments (`src/neuron/models.py:404-440`). A merge reconcile still
deletes the context's rows missing from memory.

Marks withheld that came close:

- `tombstone` — the retired row keeps the value, keyed on nothing; the twin
  check that could refuse it reads active rows only.
- `audit_log` — `placements.jsonl` appends where each `store_turn`'s facts
  landed, and `self_facts.jsonl` which model wrote them. Neither records a
  supersession, retirement, restore, move or merge.
- `human_review` — no state waits for a person; retire and pending are
  callable by the agent.

## 10. Tests, Evals, and Benchmarks

The suite fakes `mcp` and `fastembed` and replaces embeddings with fixed
vectors, so recall tests pin rules rather than a model. Coverage follows the
fact life cycle closely: supersession, retire and restore across contexts,
profile ordering, outdated labelling, pending closure, the two-writer save
(`tests/test_two_writers_facts.py`), and the shared-store context scope
(`tests/test_core.py:413-445`). I ran none of it.

The negative cases that hold are populated: a superseded habit is absent from
the profile while its replacement is present
(`tests/test_relevance_tuning.py:194-210`), and an off-subject fact is cut
while the on-subject one is present (`:36-47`). The off-topic case at `:69-77`
holds one fact, so it would pass on an empty recall. The retire test's spy
re-applies the status filter itself (`tests/test_retire.py:59-77`).

`bench/run.py` writes a fixed set through the public tool path and asks real
messages through the hook's path, on the real embedder. Five sets are
committed with ten result files. The README's current row, 21 hits against 33 expected
facts on `recall.json`, matches its own description; I did not recompute it
from `bench/results/N7-*.json`. No result for `recall_tried.json`, the
rejected-ideas set, is committed. Thresholds were also tuned on a few hundred
private messages the README says are not in the repository. No paper is
cited.

Missing: a test that a retired sentence stored again stays out of recall, and
one that a `retire` call without a person fails.

## 11. For Your Own Build

### Steal

- **Make the fact the unit and the graph an index.** Let concept merges,
  decay and orphan drops act on the index and never on what was said.
- **Write the measurement beside the threshold.** Set, date, before and after,
  in the docstring of the constant it tunes.
- **Route by kind at write.** Facts about the person go to a store every
  project reads; tasks go to a store the session start lists.
- **Fence recalled text as data,** and neutralise the fence's own name in the
  content.
- **Show a correction beside the fact it corrects** rather than relying on the
  model to find the newer one.

### Avoid

- **A duplicate check over live rows only.** Check new text against retired
  and superseded rows too, or a person's correction lasts until the next write.
- **Hiding a destructive tool instead of refusing it.** Unlisted is still
  callable; put the user's verbs behind the CLI or check the caller.
- **Recording an author nobody reads.** On a shared store, an owner column
  without a predicate is a label.

### Fit

This suits one developer, or a small team that trusts each other, who wants a
coding agent to carry decisions, fixes and habits across sessions and will let
the agent curate. It assumes Gray Matter's hooks for the loop to run reliably,
and its licence rules out building a product on it. Anyone who needs a
person's correction to hold against the agent, or isolation between team
members, should not adopt it.

## 12. Open Questions

- Does Gray Matter's control center expose `retire` and `pending` to a person
  through a path the model cannot reach, and does anything check the caller?
- Will the `verified` state that `used_reply` is collecting evidence for become
  a filter or a rank?
- Are ADR-015 to ADR-022 and the `work/` notes public in the umbrella
  repository?
- What does `recall_tried.json` score at the pinned commit?

## Appendix: File Index

- **Storage and schema:** `src/neuron/models.py` (`Graph`, `add_fact`,
  `retire`, `retire_fact`, `_create_store_schema`, `_save_facts`,
  `load_sqlite`), `src/neuron/db.py` (tiers, `snapshot`).
- **Write path:** `src/neuron/server.py` (`_parse_facts`, `_tool_store_turn`,
  `_log_placement`), `src/neuron/curation.py`.
- **Retrieval:** `src/neuron/search.py` (`_search_facts`, `_with_newer`,
  `deja_vu`, `cross_context_matches`), `src/neuron/server.py` (`_fact_hits`,
  `_cross_project_fact`, `_profile_facts`, `_outdated`, `_tool_pre_turn`).
- **Contexts:** `src/neuron/registry.py`, `src/neuron/selfmode.py`.
- **MCP and hooks:** `src/neuron/server.py` (`list_tools`, `_HANDLERS`,
  `_call_tool_impl`), `src/neuron/clients/claude-code-hook/`,
  `src/neuron/http_transport.py`.
- **Tests and bench:** `tests/test_relevance_tuning.py`, `tests/test_retire.py`,
  `tests/test_core.py`, `tests/test_owner_space.py`, `bench/run.py`,
  `bench/recall_tried.json`.
- **Not read:** the Gray Matter wheel beyond the headers of `memhook.py` and
  `promote.py`; `clients.py`, `connect.py`, `tunnel.py`, `stimulus.py`,
  `extraction.py`, the installers and most of the graph maintenance code.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -i -E 'valid_from|valid_to|valid_at|invalid_at|event_time' -- src` — no match; control `git grep -c -E 'created_at' -- src/neuron/models.py` — 8.
- `git grep -n -E '"retired"' -- src` — `models.py:817`, `:834`, `:851`, `server.py:3210`, `:3219`; none on a write path.
- `git grep -n -E 'SELECT[^"]*(owner|space)' -- src` — no match; control `git grep -c -E 'SELECT[^"]*context' -- src/neuron/models.py` — 6.
- `git grep -n -i -E 'DELETE FROM facts' -- src scripts tests` — `scripts/move_facts.py:78` only.
- `git grep -n -E '"a", encoding' -- src` — `selfmode.py:83` and `server.py:3580`, the two append-only JSONL files.
- `git grep -n -i -E 'verified' -- src/neuron/models.py src/neuron/server.py src/neuron/search.py` — `models.py:960`, a docstring, and `server.py:764`, a comment.
- `git ls-files | grep -c -E '^\.github/'` — 0; control `git ls-files | grep -c -E '^tests/'` — 83.

## History

**2026-12-15** — [`0d0e76d6c4d931b0c356add58d2e41d2fb5c566a`](https://github.com/recla93/Neuron/commit/0d0e76d6c4d931b0c356add58d2e41d2fb5c566a) — first report, at the commit adding the `measure`, `limit` and `surprise` fact kinds and `comes_from` links, dated 12 December 2026. Three marks, `trust_state`, `scope_enforced` and `negative_eval` ([section 9](#9-reliability-safety-and-trust) names the near-misses). Screened before reading: no auto-run surface, two build-time execution files (`src/neuron/setup.py`, `tests/conftest.py`), `pyproject.toml` unpinned, an `AGENTS.md` read as data. Read with `git grep`, `sed` and `unzip -l`; nothing installed, built or run.
