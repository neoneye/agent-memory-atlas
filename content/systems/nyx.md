---
title: "Nyx"
eyebrow: "Source-bound trust and a bi-temporal fact graph for one person's agent"
description: "A local single-user memory layer for Hermes and MCP that binds a trust signal to each write and keeps user facts on two time axes."
root: ../..
page_kind: system
source_name: "sixgodgit/nyx"
source_url: https://github.com/sixgodgit/nyx
archive_name: "sixgodgit--nyx"
revision: b97fec5b67b0fac7cfd7556e864c653090869d5e
revision_url: https://github.com/sixgodgit/nyx/commit/b97fec5b67b0fac7cfd7556e864c653090869d5e
analyzed_at: 2026-12-15
licence: "MIT in LICENSE (copyright NexSandglass and sixgodgit), agreeing with pyproject.toml; no rider"
size: "36,619 lines of Python in 129 modules under nexsandglass, plus about 1,200 in the Hermes provider and plugin packages; the memory core is memid.py (1,216 lines), provenance.py (390), temporal_fact.py (761), erasure.py (854), quarantine.py (776), orchestrator.py (1,337) and memory_provider.py (1,727)"
activity: "585 commits from 8 June to 4 December 2026, 385 of them authored as NexLSL (the NexSandglass original) and the rest as Claude, sxgd, Rex Zhang, sixgod and one other; the pin is five commits after the v7.26.1 tag"
tests: "943 test functions in 105 files under tests/, run by CI on Python 3.10 to 3.13 plus a Windows erasure job; committed retrieval results for LongMemEval-S, LoCoMo and BEAM under benchmarks/results"
capabilities: "bitemporal, negative_eval"
capability_evidence:
  bitemporal: "the user-fact graph, wthread_triples in shadow_sand.db | nexsandglass/engram/loops/temporal_fact.py:1-53, :267-444, :490-500, :574-636, nexsandglass/core/understand.py:514-518, nexsandglass/features/weavethread.py:205-215, nexsandglass/core/sandglass_log.py:108-113, nexsandglass/core/memory_provider.py:1213-1249 | record_fact stores valid_from as stated when the extractor parsed a start time from the utterance and as assumed (equal to recorded_at) otherwise, beside recorded_at, closed_at and retracted_at; get_current and as_of take known_at, so what was true and what was believed at a past instant are separate reads, and nyx_belief exposes both to the agent. Producer: the rule extractor on every owner message through log_message. Limit: eight relations only, and a manual triple from the MCP sandglass_thread_add carries no source | tests/test_bitemporal.py:64-74, :93-105, tests/test_hermes_provider.py:447-454"
  negative_eval: "recall and the session-start profile | nexsandglass/runtime/orchestrator.py:973-1008, nexsandglass/core/profile.py:97-108, :175-185 | test_attack_a_tool_payload_never_reaches_prompt stores an owner fact and a tainted tool payload, asserts the IBAN absent from three recalls and that the recall reports a withheld hit, so the retriever did find it; test_profile_only_from_the_owner asserts the owner's allergy present and a guest's absent in one block; test_belief_at_earlier_record_time asserts the later city absent from the April belief and present now | tests/test_provenance.py:142-159, tests/test_personal_memory.py:109-116, tests/test_bitemporal.py:93-105"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A raw message with a stable mem_id, sender and timestamp in an append-only journal; derived views of it: engram rows typed semantic, procedural or identity, profile items, follow-ups, and subject-relation-object facts with valid and record time"
  storage: "One data directory per profile: sandglass.txt journal, nyx.db (memories, tombstones, provenance, quarantine, profile), sandglass.db FTS5, sandglass.idx inverted index, shadow_sand.db entities and fact triples, engram_store.jsonl, optional semantic.db embeddings"
  retrieval: "Four lexical routes in parallel (entity shadow index, FTS5, inverted index, TF-IDF) fused by density times trust, optional local or API embeddings, fact-triple lookups by entity and relation cue, intent-aware reordering, then a trust pass that drops tainted hits and labels unverified ones"
  write: "Every Hermes turn and every MCP memory_observe appends to the journal through memid.allocate, which binds a trust signal from the sender; a rule-based promotion gate decides whether an engram row, profile item or fact is derived; no model call by default"
  update_delete: "Forget redacts the journal lines in place, purges seven indexes, tombstones the mem_id and holds the original in a 30-day quarantine; restore replays it; purge erases it; edit is forget plus a new owner record; facts are closed or retracted by later statements, not deleted"
  scoping: "Single user. A StoreContext binds one data directory per Hermes profile, a physical partition with no scope key on records; group-chat participants and bots are recorded as non-owner sources"
  integration: "Hermes memory provider with session-start block, per-turn prefetch and twelve tools; a stdio MCP server with twenty-seven tools; a Python runtime API; hermes nyx CLI and in-chat /nyx commands"
  background: "A warm-up thread at session start refreshes indexes, profile and follow-ups and purges expired quarantine at most once a day; semantic indexing runs after each turn on the host's serial write thread; no consolidation pass on the default path"
  trust: "trusted, unverified or tainted per record, fixed at write from origin class and a regex screen; tainted stays in the journal and is withheld from recall, unverified is labelled and never becomes a rule, only trusted owner statements reach the profile and the fact graph"
  strengths: "Trust bound at write and never raised by derivation; two time axes with stated versus assumed validity and as-of-belief reads; deletion that reaches every index and proves it with a verifier that has a failing control; a large, adversarial test suite"
  risks: "On MCP the caller names the source, so a model can write as the owner; an imported file's sender is bound as given; a forgotten message comes back through hermes nyx import because its dedup skips deleted rows; MCP forget honours an undeclared purge_now"
---

## 1. Executive Summary

Nyx is a local, single-user memory layer for one person's agent, shipped as a
[Hermes](../hermes-agent/) memory provider, a stdio MCP server and a Python
API. It began as NexSandglass under MIT in June 2026 and keeps that package
name. Every message is appended to a journal with a stable id, and a trust
signal is bound to it at write from the caller's sender: `trusted`,
`unverified` or `tainted`. Only trusted owner statements become profile items,
rules or facts about the user. Those facts sit on two time axes, with a start
time parsed from the sentence kept apart from when Nyx learned it. Writes make
no model call by default.

The notable work is in the write path's discipline. Derived memory may not be
more trusted than its source, deletion reaches seven stores and is checked by
a verifier with a failing control, and the bi-temporal graph can answer what
Nyx believed in April. The weakness is that the trust boundary is a string the
MCP caller supplies. `memory_observe` takes a `source` argument documented as
`mcp/user/assistant`, so a model can write as the owner. Two more MCP tools
write owner facts or owner-attributed lines without it. A message the user
forgot also returns through `hermes nyx import`, whose dedup skips deleted
rows.

## 2. Mental Model

A memory is first a **raw record**: one journal line, `ts | sender | text`,
with a `mem_id` derived from those three fields
(`nexsandglass/core/memid.py:476-479`). Everything else is a view built from
records and tied back to one by `source_mem_id`: engram rows, profile items,
follow-ups, entity rows and fact triples.

**Belief is decided at write, by origin.** `provenance.assess` maps the sender
to an origin class (`user` is principal, `agent`, `mcp` and `fact_store` are
inferred, unknown is external) and caps trust when a regex screen finds an
injection or a high-risk instruction from a non-owner
(`nexsandglass/core/provenance.py:77-91`, `:189-209`). The result is one of
three signals stored in `provenance` beside the record
(`nexsandglass/core/provenance.py:258-292`). Nothing moves a record between
signals afterwards. Derivation takes the minimum of its parents
(`nexsandglass/core/provenance.py:212-227`).

- `tainted` stays in the journal and goes no further. `FormationRouter.observe`
  returns before promotion (`nexsandglass/runtime/orchestrator.py:370-377`),
  and recall withholds any hit traced to it
  (`nexsandglass/runtime/orchestrator.py:973-1008`).
- `unverified` may be promoted and recalled, prefixed `(unverified · source:
  …)`, and is demoted from `procedural` or `identity` to `semantic`, so it can
  never become a rule (`nexsandglass/runtime/orchestrator.py:383-386`,
  `:412-414`).
- `trusted` is the only signal that reaches the profile, the fact graph and the
  rule slot (`nexsandglass/core/profile.py:97-108`,
  `nexsandglass/features/weavethread.py:167-174`).

**Facts change by later statements, not by edits.** A fact is a triple with
`valid_from`, `valid_until`, `recorded_at`, `closed_at` and `retracted_at`. A
new value for a single-valued relation closes the open interval in place; a
correction to a closed interval retracts that version and inserts a shorter
copy; a late-arriving older statement is filed as history and does not
displace the current value (`nexsandglass/engram/loops/temporal_fact.py:335-444`).
`valid_basis` says whether the start was stated or only assumed from the
record time. A denial is stored as a polarity −1 row and resolved at read time,
newest first (`nexsandglass/engram/loops/temporal_fact.py:531-561`).

**A record dies by forgetting.** Forget moves it to a quarantine for 30 days,
redacts its journal lines in place, purges every index and writes a tombstone
on its `mem_id`; restore brings it back byte for byte; purge erases it
(`nexsandglass/core/erasure.py:519-665`). The tombstone is keyed on the
record, not the value.

```mermaid
%% caption: Nyx binds a trust signal to each write from the sender string; only trusted owner lines reach the profile and the bi-temporal fact graph, and on MCP the caller names the sender
flowchart TD
  subgraph writers [" "]
    direction TB
    hermes["Hermes sync_turn<br/>sender from turn author"]
    mcp["MCP memory_observe<br/>source argument"]
    imp["MCP sandglass_import<br/>sender read from file"]
    hermes ~~~ mcp ~~~ imp
  end
  writers --> alloc["memid.allocate<br/>journal line + nyx.db row<br/>provenance.assess"]
  alloc --> sig{"signal = min of<br/>origin and content"}
  sig -->|tainted| jonly["Journal only<br/>withheld at recall"]
  sig -->|unverified| eng["Engram row, labelled<br/>never a rule"]
  sig -->|trusted| prof["Profile, rules,<br/>facts about the user"]
  prof --> rf["record_fact<br/>valid_from stated<br/>or assumed; recorded_at,<br/>closed_at, retracted_at"]
  rf --> belief["nyx_belief<br/>current, as_of,<br/>known_at, history"]
  belief ~~~ fg
  fg["forget: quarantine<br/>30 days, tombstone<br/>on mem_id"]
  fg --> reimp["hermes nyx import<br/>dedup skips rows<br/>with deleted_at"]
  reimp -.->|"new row"| alloc
```

## 3. Architecture

Nyx is a pure-Python library, `nexsandglass`, published as `nyx-memory`, with
three adapters: the Hermes provider `NexSandglassProvider`
(`nexsandglass/core/memory_provider.py:353`), the stdio MCP server
(`nexsandglass/interfaces/sandglass_mcp.py`) and the runtime facade
(`nexsandglass/runtime/facade.py`). A FastAPI viewer, `nyx_server.py`, and a
small web front end in `nyx-web/` sit beside them.

All state lives in one data directory, `~/.neurobase` by default
(`nexsandglass/core/sandglass_paths.py:28`). `nyx.db` holds the identity hub
(`memories`, `tombstones`), `provenance`, `quarantine`, the profile and the
import progress. `sandglass.txt` is the journal, mirrored to
`sandglass.backup`. `sandglass.db` is FTS5, `sandglass.idx` an inverted index,
`shadow_sand.db` holds entities, trust scores and the fact triples, and
`engram_store.jsonl` holds promoted rows. Embeddings go to `semantic.db` when a
backend is configured. A `StoreContext` binds a different directory per Hermes
profile and refuses paths outside it (`nexsandglass/core/store_context.py:25-60`).

### Deployment and ergonomics

Nothing has to run but the host process. The default install has no runtime
dependencies, needs no key and makes no outbound request; semantic search
downloads a local model on first use or calls a configured API, and an opt-in
LLM backend can do extraction. The store is human-readable at its root — the
journal is plain text, one line per record — and `nyx_health` and `doctor`
check that the hub, journal and indexes agree. The README is explicit that the
journal alone does not replace `nyx.db`'s ids and tombstones.

## 4. Essential Implementation Paths

- **Capture.** Hermes calls `sync_turn` after each turn on its serial write
  thread. The user side's sender is `user`, or `participant` or `bot` when
  `owner_ids` is configured and the author is someone else
  (`nexsandglass/core/memory_provider.py:1044-1058`, `:1060-1127`). Each
  message goes to `log_message`, which redacts recognised secrets and calls
  `memid.allocate` (`nexsandglass/core/sandglass_log.py:57-126`). `allocate`
  escapes continuation lines shaped like record headers, assesses provenance,
  and inserts the hub row and appends the journal line under one file lock
  (`nexsandglass/core/memid.py:570-694`).
- **Derivation.** A message from `user` is passed to `wthread_store`, which
  refuses any record whose sender is not `user` or whose signal is not trusted,
  runs the rule extractor and writes facts through `record_fact`
  (`nexsandglass/core/sandglass_log.py:108-113`,
  `nexsandglass/features/weavethread.py:147-229`). A message the promotion
  engine scores as worth keeping also goes through `FormationRouter.observe`
  for the engram row (`nexsandglass/runtime/orchestrator.py:292-498`).
- **Retrieval.** `RecallPlanner.recall` runs the search router and, by intent,
  the shadow, fact, persona and Déjà Vu sources in parallel under per-source
  deadlines, deduplicates, reorders and applies `_apply_trust`
  (`nexsandglass/runtime/orchestrator.py:679-841`). The Hermes and MCP paths
  then go through `recall_host_context`, which re-reads each raw hit from the
  hub, drops tainted ones and labels the rest
  (`nexsandglass/runtime/host_context.py:190-247`).
- **Context assembly.** `system_prompt_block` builds the session-start block:
  the owner profile, persona, decision drift, cause chains and open items, under
  a shared token budget (`nexsandglass/core/memory_provider.py:727-918`).
  `prefetch` injects the per-turn recall within what remains
  (`nexsandglass/core/memory_provider.py:954-1004`).
- **Forget, restore, purge.** `erasure.forget` holds the journal lock, quarantines
  the originals first, then redacts the journal and its backup, purges FTS5,
  the inverted index, the shadow database, engram rows, vectors and
  consolidation snapshots, and tombstones the hub row
  (`nexsandglass/core/erasure.py:487-665`). `quarantine.restore` replays the
  captured rows and deletes the tombstone (`nexsandglass/core/quarantine.py:481-604`).
- **Integration.** Hermes tools are declared in `_TOOL_SCHEMAS`
  (`nexsandglass/core/memory_provider.py:153-217`); MCP tools in `TOOLS`
  (`nexsandglass/interfaces/sandglass_mcp.py:282-382`).

## 5. Memory Data Model

`memories(mem_id, seq, ts, sender, text, content_hash, line_start, line_end,
deleted_at)` is the identity hub; `seq` is monotonic and never reused, so a
deletion moves no other record's key (`nexsandglass/core/memid.py:162-186`).
`tombstones(mem_id, seq, reason, deleted_at)` records each forget. Tombstoning
blanks `text` and `content_hash` on the hub row
(`nexsandglass/core/memid.py:835-853`).

`provenance(mem_id, origin, origin_class, trust, signal, may_instruct,
sensitive, flags, bound, assessed_at)` is one row per record. `bound = 0` marks
a row assessed after the fact from the journal, which is denied the rule slot
(`nexsandglass/core/provenance.py:258-292`, `:317-331`).

`wthread_triples` carries the temporal columns: `valid_from`, `valid_until`,
`recorded_at`, `closed_at`, `retracted_at`, `valid_basis`, `source_mem_id`,
`polarity` and `time_basis` (`nexsandglass/engram/loops/temporal_fact.py:80-85`).
Eight relations are modelled: lives in, uses (vehicle), employer, job title,
email, phone, likes and dislikes (`nexsandglass/core/understand.py:55-57`).
Relatives are separate subjects such as "user's mother".

`quarantine` holds the original text, line range, reason, expiry and a JSON
payload of every derived row it removed, so a restore replays them
(`nexsandglass/core/quarantine.py:90-104`, `:287-364`).

Scope is the data directory. No record carries a user, project or tenant key.

## 6. Retrieval Mechanics

The search router queries four lexical routes concurrently — the entity shadow
index, FTS5, the inverted index and TF-IDF — and fuses them by a density score
multiplied by a trust score, with long records discounted by the square root
of length past 300 characters (`nexsandglass/core/search_router.py:43-47`).
Each search first syncs FTS5 and the inverted index incrementally, so a record
is lexically searchable at the next query
(`nexsandglass/core/search_router.py:130`, `:150`). Embeddings fuse in when a
backend is configured; a reranker is available and off by default.

Fact triples enter recall through `_adapt_wthread`, which matches the query as
an entity and adds current beliefs cued by relation words; retracted versions
are skipped and a closed interval is shown with its end date
(`nexsandglass/runtime/orchestrator.py:607-630`). The agent also queries facts
directly with `nyx_belief`, by `as_of`, `known_at` or `history`
(`nexsandglass/core/memory_provider.py:1213-1249`).

The trust pass is the last step before budgeting. `_apply_trust` resolves each
lexical hit's line to its provenance; tainted hits are withheld and reported by
id and rule without text, unverified hits are labelled. An object with no
provenance — persona, Déjà Vu familiarity, fact triples — passes unlabelled
(`nexsandglass/runtime/orchestrator.py:973-1008`). When a store context is
bound, the fact read also drops triples whose source is not a live, trusted
owner record, and keeps triples that have no source at all
(`nexsandglass/engram/loops/temporal_fact.py:514-530`).

Budgets are estimated tokens. `system_prompt_block` takes the smaller of
`NYX_BUNDLE_MAX_TOKENS` (default 1,500) and `context_tokens`; `prefetch` takes
what that block left (`nexsandglass/core/memory_provider.py:1151-1156`, `:954-961`).

## 7. Write Mechanics

Writes are hot-path and deterministic. The promotion engine classifies each
message by rules into drop, session-only or promote, and a promoted message is
written as insert, reinforce, dedup or conflict against the 50 most recent
engram rows (`nexsandglass/runtime/orchestrator.py:379-431`). A conflict is
appended as a `contradiction` row with status `conflict_candidate`, not
overwritten (`nexsandglass/engram/bridge.py:390-398`).

Fact extraction is a rule backend: phrase patterns per relation, a small
dictionary of cities and car makers, absolute resolution of relative dates,
and aspect detection. A past statement with no date is deferred, not guessed
(`nexsandglass/core/understand.py:474-529`). `NYX_UNDERSTAND_LLM=1` swaps in an
OpenAI-compatible model whose output is accepted only if each object is a
substring of the message and the time parses (`nexsandglass/core/understand.py:22-25`).

Secrets are filtered before any store sees them, and an optional encrypted
vault keeps them retrievable only through a reveal that needs a confirmation
phrase in the user's own message. A history import replays past Hermes
sessions through `sync_turn` at their original timestamps, so a statement
older than what Nyx knows is filed as history
(`nexsandglass/history_import.py:243-298`).

### Operational cost

The write blocks Hermes's serial memory thread, not the agent's reply, and
makes no model call unless the LLM backend is enabled
(`nexsandglass/core/memory_provider.py:1063-1068`). The same thread indexes up
to 64 pending embeddings per turn (`nexsandglass/core/memory_provider.py:1142-1149`).
A record is lexically retrievable at the next query. At session start a
warm-up thread syncs indexes, refreshes the profile and follow-ups from a
watermark, and runs the daily quarantine purge
(`nexsandglass/core/memory_provider.py:624-653`). No pass rewrites the whole
store on the default path: `facade.consolidate` has no caller in the package.
A purge runs `VACUUM` on the databases outside the journal lock
(`nexsandglass/core/erasure.py:507-510`).

## 8. Agent Integration

The Hermes provider injects a session-start block and a per-turn recall, and
gives the agent twelve tools: search, recent, read, offset, `fact_store`,
`fact_feedback`, echo, `nyx_belief`, `nyx_forget`, `nyx_restore`,
`nyx_quarantine` and `nyx_health` (`nexsandglass/core/memory_provider.py:153-217`).
None takes a source. `nyx_forget` previews, needs `confirm=true`, is capped at
20 records and can only quarantine (`nexsandglass/core/memory_provider.py:1251-1278`).
The `nyx-commands` plugin gives the user `/nyx pause`, `/nyx forget-last` and
the rest without the model, and `hermes nyx` gives search, show, forget,
restore and edit at the terminal.

The MCP server registers twenty-seven tools, including `memory_observe` with a
`source` argument, `sandglass_thread_add` for hand-written triples, file
`import` and `export`, and `memory_forget`
(`nexsandglass/interfaces/sandglass_mcp.py:282-382`). On a secondary store it
refuses every tool outside a scoped set (`nexsandglass/interfaces/sandglass_mcp.py:76-81`).

## 9. Reliability, Safety, and Trust

**The MCP caller names the owner.** `memory_observe` passes its `source`
argument to `observe`, and the tool schema lists `user` as a value
(`nexsandglass/interfaces/sandglass_mcp.py:222-226`, `:361-363`). `user` maps
to the principal class (`nexsandglass/core/provenance.py:78`), so an MCP client
— the model, or text the model was steered by — writes a trusted owner record.
That record reaches the profile, the rule slot and the fact graph. The module's
first principle is that the sender is fixed by the caller and the body cannot
change it (`nexsandglass/core/provenance.py:31`); on MCP the caller is the
model. The Hermes path does not have this gap, since no Hermes tool takes a
source.

**Two more MCP doors skip the binding.** `sandglass_import` reads a file and
calls `log_message(text, sender)` with the sender written in each line
(`nexsandglass/features/sandglass_vault.py:708-745`). The binding it creates is
marked `bound`, although the module says a sender re-parsed from a journal is
only text and must be `recovered` (`nexsandglass/core/provenance.py:45-46`).
`sandglass_thread_add` writes a triple for subject `user` with no
`source_mem_id` (`nexsandglass/interfaces/sandglass_mcp.py:181-184`,
`nexsandglass/features/weavethread.py:478-503`). The fact read treats such a
triple as an eligible manual assertion
(`nexsandglass/engram/loops/temporal_fact.py:521-523`).

**A forgotten message can be imported again.** `hermes nyx import` skips a
message only if `already_in_nyx` finds the same `content_hash` from the same
sender within a day, among rows with `deleted_at IS NULL`
(`nexsandglass/history_import.py:206-218`). A forget sets `deleted_at` and
blanks `content_hash` (`nexsandglass/core/memid.py:846-848`). A session
recorded live has no import watermark (`nexsandglass/history_import.py:192-195`),
so importing it replays the forgotten message as a new record. The import
asks before writing, at session level. I found this by reading and did not run
it.

**MCP forget is wider than the Hermes tool.** `memory_forget` passes its whole
argument dict to `facade.forget` (`nexsandglass/interfaces/sandglass_mcp.py:256-259`),
which honours `all` and an undeclared `purge_now`, an immediate irreversible
erase (`nexsandglass/runtime/facade.py:225-229`). The Hermes `nyx_forget`
caps the count and cannot purge.

**Paths from the model.** `sandglass_export` opens the `output_path` it is
given for writing, and `sandglass_import` reads any `source_path`
(`nexsandglass/features/sandglass_vault.py:680-705`,
`nexsandglass/interfaces/sandglass_mcp.py:156-164`).

**Deletion is the strongest part.** `forget` names seven stores and covers
them, plus the journal backup, vectors and consolidation snapshots, under the
journal lock, quarantining first so a failure mid-cascade leaves a copy
(`nexsandglass/core/erasure.py:519-665`). `verify_erasure` searches every store
and the live search router for the needle, and reports `clean`,
`in_quarantine` and `fully_purged` separately (`nexsandglass/core/erasure.py:671-785`).
Repair and rebuild skip tombstoned records, which two tests assert
(`tests/test_step5_erasure.py:139-165`). The session-start block
also reads `persona/decision-log.jsonl` (`nexsandglass/core/memory_provider.py:790`),
which neither `erasure.py` nor `quarantine.py` names; I did not trace whether
its writer runs on the default Hermes path.

**Trust state — withheld.** The signal is a discrete field and `tainted`
filters at both recall layers. It is fixed at write from the sender and the
regex screen, and no code path moves a record to another signal, so it is
provenance of origin rather than an epistemic status. `unverified` labels and
demotes; it does not withhold. Engram rows carry `active`, `historical` and
`conflict_candidate`, a lifecycle of the engram file
(`nexsandglass/engram/bridge.py:390-412`, `:509-510`); the `LifecycleState`
enum lives on an in-process object that observe builds and discards
(`nexsandglass/runtime/orchestrator.py:480-489`).

**Tombstone — withheld.** The tombstone key is the `mem_id`, a hash of
timestamp, sender and text, and no write path reads it; the import above is
the failure the mark exists for. The closest value-keyed object is a denial,
a polarity −1 triple keyed on subject, relation and object, which the read
resolves newest first, so a later restatement wins by design.

**Scope — withheld.** One data directory per profile is a physical partition.
No record carries a scope key and no read adds a scope predicate.

**Audit log — withheld.** The journal is appended per write but redacted in
place on forget (`nexsandglass/core/erasure.py:24-33`); `tombstones` loses its
row on restore (`nexsandglass/core/quarantine.py:580`); the vault's `audit`
table records secret reveals and deletes, not memory mutations
(`nexsandglass/core/secret_vault.py:64-72`, `:565`, `:722`).

**Human review — withheld.** No memory waits in a state for a person. The vault
reveal does need a confirmation phrase typed by the user, which gates
disclosure of a stored secret, not admission. `nyx_forget`'s `confirm` is a
flag the agent sets.

## 10. Tests, Evals, and Benchmarks

The suite is large and aimed at failures the project hit. 943 test functions
in 105 files cover id allocation and rollback, erasure in every store, the
quarantine round trip, provenance and poisoning, the bi-temporal rules, store
isolation between two Hermes profiles, history import and the Hermes provider
end to end. CI runs it on Python 3.10 to 3.13 and runs erasure on Windows
(`.github/workflows/ci.yml`). I ran none of it.

Several tests assert absence on populated stores with a positive control.
`test_attack_a_tool_payload_never_reaches_prompt` stores an owner fact and a
tainted payload, asserts the IBAN absent from three recalls and the recall's
`withheld` list non-empty (`tests/test_provenance.py:142-159`).
`test_forget_actually_erases_everywhere` asserts the secret found in the
journal and the search router before the forget and nowhere after
(`tests/test_step5_erasure.py:70-87`). `test_verify_erasure_can_actually_fail`
is the verifier's negative control (`tests/test_step5_erasure.py:90-99`).
`test_belief_at_earlier_record_time` asserts the April belief holds The Hague
and not Amsterdam (`tests/test_bitemporal.py:93-105`).

No test exercises an MCP `memory_observe` with `source="user"`, a
`sandglass_import`, or an import after a forget; the searches are in the
appendix.

The README's retrieval numbers recompute from committed results.
LongMemEval-S session recall 0.987 is in `benchmarks/results/longmemeval_s_retrieval.json`;
LoCoMo recall@5 is 0.5731 against BM25's 0.4982 under the `v7.18.0_semantic`
run in `locomo_retrieval.json`; BEAM recall@10 is 0.4535 against 0.3332 in
`beam_retrieval.json`, shown as 0.454. These are retrieval metrics on the
project's own harness, not answer accuracy, and the README says so. No paper
is committed; the changelog cites [arXiv:2607.21962](https://arxiv.org/abs/2607.21962) for its longitudinal
method.

## 11. For Your Own Build

### Steal

- **Bind trust at the write and take the minimum on every derivation.** A
  summary, triple or rule from a tool's text can never outrank the tool.
- **Keep stated and assumed validity apart.** A `valid_basis` column stops a
  record time from being displayed as "since".
- **Close an interval in place, retract only when an end moves.** It keeps
  "what did I believe in April" answerable without copying a row per update.
- **Escape lines that look like record headers before appending to a
  line-oriented journal.** Otherwise a later re-parse lets the body choose the
  sender.
- **Give the deletion verifier its own failing test.** A verifier that cannot
  report "found" proves nothing.

### Avoid

- **A trust class taken from a string the tool caller supplies.** Derive the
  principal from the channel; an MCP client should never be able to say "I am
  the owner".
- **Import dedup that only looks at live rows.** Check tombstones and the
  quarantine by value before re-admitting text the user forgot.
- **Two forget surfaces with different powers.** Whatever the agent's
  preferred surface refuses, the other surfaces should refuse too.

### Fit

This suits one person running Hermes who wants their agent to remember facts
about them, correct them over time and forget on request, on one machine with
no service to run. The provenance and erasure work is careful enough to copy
from. Use it over MCP only with `memory_observe`, `sandglass_import` and
`sandglass_thread_add` removed or pinned to a non-owner source; as shipped, the
trust boundary on that surface is advisory. It does not fit several users,
projects or tenants in one store: scope is the directory.

## 12. Open Questions

- Should `memory_observe` accept `source` at all, or should the MCP server
  bind its own origin as the Hermes path does?
- Should `_import_sandglass` bind file senders as `recovered`, as
  `provenance.py` prescribes for re-parsed records?
- Will `already_in_nyx` consult `tombstones` or the quarantine, and is there a
  value key that would survive `content_hash` being blanked?
- Does `persona/decision-log.jsonl` receive owner text on the default Hermes
  path, and should forget reach it?
- Are the eight modelled relations a deliberate ceiling, or will the
  ontology grow?

## Appendix: File Index

- **Storage and identity:** `nexsandglass/core/memid.py`,
  `nexsandglass/core/provenance.py`, `nexsandglass/core/store_context.py`,
  `nexsandglass/core/sandglass_paths.py`, `nexsandglass/core/sandglass_sqlite.py`.
- **Write path:** `nexsandglass/core/sandglass_log.py`,
  `nexsandglass/runtime/orchestrator.py` (`FormationRouter.observe`),
  `nexsandglass/runtime/promotion.py`, `nexsandglass/engram/bridge.py`,
  `nexsandglass/core/understand.py`, `nexsandglass/features/weavethread.py`,
  `nexsandglass/core/profile.py`, `nexsandglass/history_import.py`.
- **Temporal facts:** `nexsandglass/engram/loops/temporal_fact.py`.
- **Retrieval and context:** `nexsandglass/runtime/orchestrator.py`
  (`RecallPlanner`, `_apply_trust`), `nexsandglass/core/search_router.py`,
  `nexsandglass/runtime/host_context.py`, `nexsandglass/core/memory_provider.py`.
- **Forgetting:** `nexsandglass/core/erasure.py`, `nexsandglass/core/quarantine.py`,
  `nexsandglass/runtime/facade.py`, `nexsandglass/memory_cli.py`.
- **Interfaces:** `nexsandglass/interfaces/sandglass_mcp.py`,
  `nexsandglass/features/sandglass_vault.py`, `nexsandglass_hermes/`.
- **Tests:** `tests/test_provenance.py`, `tests/test_bitemporal.py`,
  `tests/test_step5_erasure.py`, `tests/test_quarantine.py`,
  `tests/test_personal_memory.py`, `tests/test_history_import.py`,
  `tests/test_store_context.py`.
- **Not read:** the L3 analysis layers (`nexsandglass/l3/`), Déjà Vu
  (`nexsandglass/dejavu/`), media, the secret vault beyond its schema and
  audit writes, `semantic.py` internals, follow-ups, the language adapters,
  dream and consolidation, `nyx_server.py` beyond its open-loop filter,
  `nyx-web/`, and the benchmark harnesses.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E 'is_tombstoned|tombstoned_ids|tombstoned_seqs|FROM tombstones' -- nexsandglass nexsandglass_hermes* scripts` — `forensics.py`, `memid.py` definitions and health check, `quarantine.py:580`; no write path consults a tombstone.
- `git grep -c -E 'tomb' -- nexsandglass/history_import.py` — no match; control `git grep -c -E 'tomb' -- nexsandglass/core/erasure.py` — 4.
- `git grep -n -E 'deleted_at IS NULL' -- nexsandglass/history_import.py` — `:211`, the dedup query.
- `git grep -n -E '"memory_observe", \{[^}]*source' -- tests` — no match; control `git grep -c -E '"memory_observe", \{' -- tests` — three calls, none with `source`.
- `git grep -c -E 'sandglass_import' -- tests` — no match; control `git grep -c -E 'decision-log' -- nexsandglass/core/memory_provider.py` — 1.
- `git grep -n -E 'quarantine|tombston' -- tests/test_history_import.py` — no match.
- `git grep -n -E 'decision-log|persona\.md' -- nexsandglass/core/erasure.py nexsandglass/core/quarantine.py` — no match.
- `git grep -n -E 'provenance\.record|_prov\.record|UPDATE provenance|INSERT OR REPLACE INTO provenance' -- nexsandglass` — `memid.py:645` (allocate), `memid.py:1050` (recovered rows) and the definition; nothing re-assesses a stored signal.
- `git grep -n -E 'facade\.consolidate|runtime\.consolidate|\.consolidate\(' -- ':!tests' ':!benchmarks'` — `RUNTIME.md:16` and the facade's own log line.
- `git grep -n -i -E 'renamed|formerly|previously known' -- README.md CHANGELOG.md` — no match; the README names NexSandglass as the origin.

## History

**2026-12-15** — [`b97fec5b67b0fac7cfd7556e864c653090869d5e`](https://github.com/sixgodgit/nyx/commit/b97fec5b67b0fac7cfd7556e864c653090869d5e) — first report, at b97fec5 (the merge of pull request 48, five commits after the v7.26.1 tag, dated 4 December 2026). Two marks: `bitemporal` on the fact graph and `negative_eval` on recall, profile and as-of tests; trust state, tombstone, scope, audit and human review withheld ([section 9](#9-reliability-safety-and-trust)). Screened before reading: no auto-run surface and nothing inside the cooldown; build-time execution in `tests/conftest.py`, unpinned dependency surfaces in `pyproject.toml` and `nyx-web/package.json`, and an `AGENTS.md` addressed to agents. Read only with `git grep` and `sed`; nothing installed, built or run.
