---
title: "reminisce"
eyebrow: "An Elixir memory library on TypeDB that never deletes a memory and erases a person's words on request"
description: "An Elixir library and stdio MCP server on TypeDB: owner-scoped memories with provenance, lexical recall, intentions, affects, a versioned persona, and subject withdrawal."
root: ../..
page_kind: system
source_name: "NoeticEcho/reminisce-elixir"
source_url: https://github.com/NoeticEcho/reminisce-elixir
archive_name: "NoeticEcho--reminisce-elixir"
revision: 6d3ea9801cd1b34a13966e321d949c574f7bf31f
revision_url: https://github.com/NoeticEcho/reminisce-elixir/commit/6d3ea9801cd1b34a13966e321d949c574f7bf31f
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE and plugin/LICENSE, agreeing with mix.exs and plugin.json; NOTICE credits Snowball stop words (BSD-3-Clause) and gitleaks-derived secret rules (MIT); no rider"
size: "12,232 lines of Elixir in 37 files under lib; the core is write.ex (1,015 lines), read.ex (809), persona/write.ex (1,457) and mcp/server.ex (1,042), beside a 2,992-line design in docs/spec.md"
activity: "15 commits from 10 October to 14 November 2026, all by NoeticEcho, each a release or a plugin pin; version 0.6.0"
tests: "380 test declarations in 69 files, most tagged typedb and run by CI against a TypeDB 3.12.1 service, where a missing server fails the run; none run for this reading"
capabilities: "trust_state, scope_enforced, negative_eval"
capability_evidence:
  trust_state: "the memory status column, filtered on every default read | lib/reminisce/schema.ex:36, lib/reminisce/read.ex:223-225, lib/reminisce/write.ex:393-421, lib/reminisce/decay.ex:358-364, lib/reminisce/withdrawal.ex:183-187 | status is one of active, inactive, archived, superseded, forgotten or withdrawn; the walk behind recall matches status active only, so forget, supersede, fulfil, a decaying pass and withdrawal each withhold a memory from recall while the row stays; retire moves only an active memory, so two writers cannot both retire it. Limits: as_of reads retired memories back by their change time, and a recorded contradiction withholds nothing, it only cancels the affect and persona lifts | test/plugin/skills_test.exs:529-554"
  scope_enforced: "owner on every walk, subject audience on recall | lib/reminisce/read.ex:209-250, lib/reminisce/keys.ex:5-12, :43, lib/reminisce/write.ex:696-714, lib/reminisce/mcp/server.ex:8-11, :774-775 | the walk behind recall, as_of and consolidate matches owner_kind and owner_key and, unless scope: :all, keeps unscoped memories plus those concerning the given subject; stored keys carry a SHA-256 tag of owner and key, so another owner's key reads as unknown; every write matches the owner in its own clause; the MCP server fixes the owner at start and refuses any owner argument. Limits: the subject audience is an argument the MCP caller sets freely, and withdraw and purge are keyed on the subject across every owner | test/criteria/c13_focus_test.exs:287-317, test/reminisce/scope_test.exs:30-64"
  negative_eval: "recall over a populated store | test/plugin/skills_test.exs:529-554, test/criteria/c13_focus_test.exs:287-317 | two memories match the query ferries, one is retired through memory_forget, and the recall must answer exactly the other key; a subject-scoped memory recalled for its own audience must be absent from a recall for another audience over the same store. Both run in CI against TypeDB | test/plugin/skills_test.exs:529-554"
stack_storage: "graph"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A memory entity in TypeDB: content, one or more aspects (episodic, semantic, procedural, autobiographical, prospective, plus affective and persona for the library's own kinds), a basis, optional confidence, salience, valid and recorded times, facets, sources, derivations and an optional subject with a consent scope"
  storage: "One TypeDB 3.12 database per store, reached over HTTP: memory, source, subject, withdrawal, pass and persona_version entities, with sourcing, derivation, supersession, contradiction, causation, association, concerning, fulfilment, affect and persona relations. Keys are stored behind a 16-hex owner tag"
  retrieval: "Every active memory of the owner the audience may see is read, in key order a page at a time, and scored by integer idf over analysed English and Russian terms, plus a session focus capped below the query, then affect and persona multipliers; ties break by key. No index and no vector arm"
  write: "remember writes one memory and its links in one transaction after size caps, a secret guard, the host's policy and per-aspect review. MCP memory_remember stamps valid_from at the write clock, and its caller declares the basis itself"
  update_delete: "Nothing is deleted. forget moves an active memory to inactive, archived or forgotten; supersede writes the new one, marks the old superseded and closes its valid_to at the write clock; withdraw redacts a subject's words across owners in batches; purge with confirm: true deletes the subject entity"
  scoping: "Owner on every read and write, keys per owner by hash, one owner per MCP server fixed at start; memories about a subject show only when recall names that subject as audience, which the caller chooses; owners share one database and its credentials"
  integration: "An Elixir API; a stdio JSON-RPC MCP server with eight tools and no MCP library; a Claude Code plugin that installs a checksum-pinned server release and ships four skills; a JSONL importer"
  background: "None in the library. The host calls consolidate per owner and interval end: salience decay, deactivation below an optional threshold, intention expiry and affect retention, once per pass key"
  trust: "status filters recall; basis records where a memory came from and gates confidence and some holds; reviewed_by is a caller string; persona versions move proposed, adopted or declined by host calls naming an actor string; contradictions are recorded and only cancel the affect and persona lifts"
  strengths: "The owner bound inside every write's own match clause; deterministic integer ranking with test seams that remove each guard; erasure that lists what it does not reach; a why answer tracing sources, derivations, supersession and contradictions; readiness criteria tested in CI against a real TypeDB"
  risks: "as_of binds valid and record time to one instant; supersede writes the wall clock into valid_to; default recall ignores valid time; every recall reads the owner's whole store; the audience is the caller's choice; basis is self-declared over MCP; the status history keeps only the latest change"
---

## 1. Executive Summary

reminisce is an Elixir library, with a stdio MCP server and a Claude Code
plugin, that keeps the memories an agent or its host chooses to keep in a
TypeDB database, under an owner. It stores each with its basis, sources,
derivations and times, ranks recall lexically and deterministically, and never
deletes a memory: `forget` retires, `supersede` links, and `withdraw` erases a
person's words while keeping the entity. The owner is bound inside every
write's own match clause, which is the design's strongest property. The
weakest is time: the function the code calls the bitemporal read binds valid
time and record time to one instant, and `supersede` writes the wall clock
into the old memory's `valid_to`.

Three later layers sit on the same entity. An **intention** is a prospective
memory with a due time or cues, answered beside recall's results and never
among them. An **affect** is a memory recording how another was felt, which
lifts its object's rank within a bound and never its truth. The **persona
DNA** is a numbered set of strands a keeper sets through the host, and no
MCP tool writes it.

The design is written down at unusual length (`docs/spec.md`), including a
self-critique that names the lexical recall's weakness and the unindexed walk
(`docs/spec.md:585-600`). Most of what this report says about intent is
taken from there and checked against the code.

## 2. Mental Model

A memory is a record of what the agent or host decided to keep: one sentence
of content with aspects, a `basis` (`observed`, `told`, `inferred` or
`generated`), and the sources and memories it rests on. It is candidate
evidence, not a verified belief; the README states the library *"does not
judge whether a source is true"* (`README.md:101`). Nothing is extracted or
summarised by the library itself, which calls no model.

A memory leaves recall by one status change, and never leaves the store
except through a purge of its subject. The status column holds six values
(`lib/reminisce/schema.ex:36`), and every move goes through `retire`, which
matches only an active memory (`lib/reminisce/write.ex:393-421`):

```text
remember ─► active ─forget──────► inactive | archived | forgotten   words kept
              │    ─supersede───► superseded, valid_to := now, linked to successor
              │    ─fulfil──────► archived, outcome fulfilled         (intentions)
              │    ─host pass───► inactive "decayed" | archived "expired"
any status but withdrawn ─withdraw(subject)─► withdrawn, words deleted, key and times kept
```

Who moves it: the agent, through `memory_forget` and `memory_fulfil`; the
host, through `supersede`, `relate`, `consolidate` and `withdraw`. Withdrawal
is deliberately not a tool: the MCP server's docstring calls it *"a person's
right, exercised through the host"* (`lib/reminisce/mcp/server.ex:42-43`).

The persona has its own small machine. A version is `proposed`, `adopted` or
`declined` (`lib/reminisce/schema.ex:182`). `persona_set` writes and adopts a
version in one call, `persona_propose` writes a proposal that a later
`persona_adopt` or `persona_decline` resolves, and a proposal goes stale once
another version is adopted (`lib/reminisce/persona/write.ex:144-215`).

```mermaid
%% caption: Every write lands active; recall reads only active memories with no valid-time test, while as_of applies record time, valid time and retirement at one shared instant
flowchart TD
  w["remember or<br/>memory_remember"]
  w --> stamp["recorded_at = now<br/>valid_from = given,<br/>else now; never given<br/>by memory_remember"]
  stamp --> act["status active"]
  act --> recall["recall: owner,<br/>audience, status<br/>active; valid time<br/>not tested"]
  act --> retire["retire: forget,<br/>supersede, fulfil,<br/>host pass"]
  retire --> ret["inactive, archived,<br/>forgotten, superseded<br/>status_changed_at = now"]
  retire --> close["supersede only:<br/>valid_to closed at<br/>the same now"]
  ret --> asof["as_of t: recorded by t,<br/>valid at t, retired<br/>after t, one t for all"]
  ret --> wd["withdraw subject,<br/>host only, any owner"]
  wd --> gone["withdrawn: words<br/>deleted; status_changed_at<br/>and reason overwritten"]
  gone --> purge["purge confirm: true<br/>subject entity deleted"]
```

## 3. Architecture

The library is a Mix package, `reminisce` on Hex, that talks to a TypeDB
3.12 server through the `typedb` driver over HTTP with Finch
(`README.md:132-139`). A `Reminisce.Store` names the connection, the database
and the host's options: policy, analyser, aspects, review aspects, page size,
decay, withdrawal batch and the affect and persona bounds
(`README.md:587-595`). Every query passes values through TypeQL's `given`
stage (`docs/spec.md:92-93`).

The MCP server is the same library behind a JSON-RPC 2.0 reader on file
descriptor 0, with no MCP library, a 1 MiB line cap and back-pressure bounds
measured against the real OS process (`README.md:661-691`). From 0.5.2 each
GitHub release carries it as a self-contained tarball, and the Claude Code
plugin's `install-server` unpacks one only if it matches the SHA-256 pinned in
`plugin/server.sha256` (`plugin/scripts/install-server:1-30`).

### Deployment and ergonomics

A TypeDB 3.12 server has to be running. `plugin/typedb/first-run` starts one
in Docker, bound to 127.0.0.1, sets the admin password and creates the
database (`README.md:644-659`). Nothing else is needed: no model, no API key
and no embedding service, and it runs offline. The store is not a file a
person edits, but `backup/3` writes `schema.tql` and `data.jsonl`, and
backing up, restoring and backing up again is byte-identical
(`README.md:51-53`). Owners share one database and its credentials, so
tenants need a database each (`README.md:113-120`).

## 4. Essential Implementation Paths

- **Capture.** `Reminisce.Write.remember/3` (`lib/reminisce/write.ex:16-56`)
  normalises the attributes, runs `gate` (secret guard, then the host's
  policy, then per-aspect review, `:728-773`), and inserts the entity with
  its aspects, facets, cues, sources, derivations and subject in one write
  transaction (`:845-904`). `valid_from` is the caller's or the store clock,
  and `recorded_at` is always the store clock (`:854-855`).
- **MCP write.** `memory_remember` declares no `valid_from` and no
  `reviewed_by`, and `check_args` refuses any argument the
  schema does not list (`lib/reminisce/mcp/server.ex:72-100`, `:795-803`), so
  a memory written through it is valid from its write instant. `memory_intend` maps
  `not_before` and `expires_at` onto `valid_from` and `valid_to`
  (`:851-870`).
- **Retrieval.** `Read.recall/4` (`lib/reminisce/read.ex:270-365`) walks the
  owner's keys in one read transaction (`:143-161`), with the owner, status
  and audience predicates in `walk_query` (`:209-250`), then scores with
  `Reminisce.Score.rank/7` and applies the affect and persona multipliers.
- **Correction.** `forget/4` (`lib/reminisce/write.ex:277-299`) and
  `supersede/4` (`:60-106`) both end in `retire` (`:393-421`); supersede also
  runs `close_valid` (`:423-455`), links the pair and copies the old
  memory's subjects to the new one (`:246-258`).
- **Erasure.** `Withdrawal.withdraw` redacts a subject's memories in batches
  and writes a `withdrawal` record only when none is left
  (`lib/reminisce/withdrawal.ex:36-96`); `purge/3` needs `confirm: true`
  (`lib/reminisce.ex:302-314`).
- **Background.** None scheduled. `Decay.consolidate/3`
  (`lib/reminisce/decay.ex:113-150`) is one write transaction per owner and
  interval end that the host calls.
- **Explanation.** `Why` builds sources, ancestors, supersession,
  contradictions, a two-entry status history and the withdrawal state
  (`lib/reminisce/why.ex:38-72`, `:415-422`).

## 5. Memory Data Model

```text
memory      memory_key (tag:key), owner_kind, owner_key, content?, aspect+, facet*,
            basis, confidence?, salience, recall_count, last_recalled_at?,
            valid_from, valid_to?, occurred_at?, due_at?, recorded_at,
            status, status_reason?, status_changed_at?, reviewed_by?,
            cue*, intention_outcome?, valence?, arousal?, felt_by?, unslowed_salience?,
            strand_kind?, strand_name?
source      reference                         subject   subject_ref
withdrawal  withdrawal_key, reason, record_count, recorded_at
pass        pass_key, owner, interval_end, record_count, recorded_at
persona_version  number, base?, persona_status, basis, set_by?, proposed_by?,
                 reviewed_by?, reason, recorded_at, status_changed_at?
relations   sourcing, derivation, supersession, contradiction, causation,
            association, concerning(consent_scope, affect_scope?, persona_scope?),
            fulfilment, affect, persona_strand, persona_parent, persona_reading
```

The schema is data in `lib/reminisce/schema.ex:19-233`, kept by release and
only ever added to. A memory has four times: `valid_from` and `valid_to` for
validity, `occurred_at` for the event, `recorded_at` for when the store
learned it, and one `status_changed_at` for the latest retirement. The last
is single-valued, so a superseded memory that is later withdrawn loses the
time and reason of its supersession (`lib/reminisce/withdrawal.ex:183-187`);
the supersession relation itself survives.

Scope is two keys. The owner is on every memory, and the stored key is
`tag:key` with a tag of 16 hex digits from a SHA-256 over owner and key
(`lib/reminisce/keys.ex:5-12`, `:43`). The subject is a separate entity
linked by `concerning` with a consent scope, and is not per owner
(`README.md:116-118`).

## 6. Retrieval Mechanics

Recall is lexical and exhaustive. The walk reads every key of the owner that
passes the status and audience predicates, sorted, then fetches the memories
by key a page at a time, all in one read transaction
(`lib/reminisce/read.ex:122-161`). Each candidate is scored by integer idf
over the query terms the default analyser folds for English and Russian, a
focus part capped at half the smallest query-term weight, and, after that,
an affect multiplier and a persona lift (`lib/reminisce/score.ex:1-60`).
Ties break by key, and the same store and query give the same order
whatever the insertion order (`docs/spec.md:90-91`).

Nothing is indexed, so recall's cost is the owner's whole store. The README
measured 2.1–2.2 s at 10,000 memories and 27–30 s at 100,000 on one 4-core
virtual machine, with committed raw outputs in `bench/results/`
(`README.md:794-821`). The `Reminisce.Similarity` port has no
implementation outside tests.

**The default recall applies no valid-time test.** Without `as_of`, the walk
filters on `status "active"` alone (`lib/reminisce/read.ex:223-225`). An
active memory whose `valid_to` has passed is still a candidate, and only
affects and intentions check their windows at the recall's time
(`:431-437`, `lib/reminisce/due.ex:181`).

**`as_of` uses one instant for both axes.** With `as_of: t` the walk keeps a
memory recorded by `t`, valid at `t`, and not retired by `t`
(`lib/reminisce/read.ex:215-222`); `Reminisce.as_of/4`'s docstring calls this
*"The bitemporal read"* (`lib/reminisce.ex:316-318`). No read asks what the
store believed at one time about validity at another, so "what held last
March" can only be asked with what was known last March.

## 7. Write Mechanics

A write is synchronous: one TypeDB write transaction, after which the next
recall sees the memory. The agent blocks only on that transaction and the
guards before it. No model runs and nothing deduplicates content; a caller
key makes a retry idempotent (`lib/reminisce/write.ex:28-49`).

The gate runs in a fixed order. Size caps come first, then the secret guard
over every string as it will be stored, whose rules derive from gitleaks'
defaults (`lib/reminisce/secret_guard.ex`, `NOTICE`), then the host's
`Reminisce.Policy.check/2`, which may answer `:ok`, `{:hold, :review}` or
`{:refuse, rule}` (`lib/reminisce/policy.ex:13-20`). A hold is not stored:
without a `reviewed_by` the write is refused with `{:error, {:held,
:review}}` (`lib/reminisce/write.ex:759-773`). A `generated` memory with a
confidence is refused unless it names a reviewer
(`lib/reminisce/attrs.ex:322-323`).

The pass the host runs is a whole-owner rewrite. `consolidate` walks every
active memory of the owner, writes a new `salience` for each, deactivates
those below `inactive_below` when set, expires intentions past `valid_to`,
and erases affects past retention, in one transaction recorded by a `pass`
entity (`lib/reminisce/decay.ex:113-150`, `:319-364`). Its cost scales with
the store, not with the interval's activity.

## 8. Agent Integration

The MCP server exposes eight tools: `memory_remember`, `memory_intend`,
`memory_affect`, `memory_recall`, `memory_fulfil`, `memory_forget`,
`memory_why` and `memory_persona` (`lib/reminisce/mcp/server.ex:13-24`). One
server is one owner, fixed at start; a call with `owner`, `owner_kind` or
`owner_key` is refused as `owner_is_fixed` (`:8-11`, `:774-775`). No tool
withdraws, and none writes the persona (`:31-43`). `memory_affect` fixes the
basis at `generated`, so a tool result claiming to be a person cannot become
that person's report (`:26-29`).

The connection keeps a `Reminisce.Focus` as process state: earlier queries'
terms, the memories recalled and their sources, fading by turn and never
stored. The first successful recall is told of `session_start`, which can fire
intentions cued on it (`:872-890`). Tool descriptions frame due notes,
affects and persona strands as data rather than instructions.

The plugin adds four skills. `remember` tells the model that nothing it
stores is deleted and to tell the user what it kept. `owner-and-scope` tells
it to recall with a subject *"only when the user's task is about them"*
(`plugin/skills/owner-and-scope/SKILL.md:42-44`).

## 9. Reliability, Safety, and Trust

**The owner boundary is held in the query, not in a precheck.** Each write
that matches a memory by key matches its owner in the same clause, and the
code says the earlier read-side checks only produce precise errors
(`lib/reminisce/write.ex:696-714`). A test forges a memory with another
owner's stored key and drives every write step against it, asserting the
store is unchanged (`test/reminisce/owner_binding_test.exs:125-147`).

**The audience boundary is the caller's argument.** A memory about a subject
is shown only when recall names that subject (`lib/reminisce/read.ex:227-241`),
and `memory_recall` takes `subject` from the model
(`lib/reminisce/mcp/server.ex:177-205`). The plugin's instruction to use it
only when the task is about that person is prose. Contrast
[amem](../amemhq-amem/), which derives the person from the host and refuses a
tool argument naming anyone else.

**The basis is self-declared over MCP.** `memory_remember` requires `basis`
and accepts any of the four values (`lib/reminisce/mcp/server.ex:65`, `:83`).
Its description says model output is `generated`, but nothing derives it,
so a model can store its own inference as `observed` or `told`. That
sidesteps the confidence-needs-review rule and `due_bases`, which keeps
`observed` intentions from coming due by default (`README.md:259-262`).

**Withdrawal is subject-wide and admits a race.** `withdraw/4` takes a
subject and no owner, and reaches every owner's memories of it, which the
README states and a test pins (`README.md:116-118`,
`test/reminisce/scope_test.exs:89-103`). A memory written while the last
batch commits stays visible, and `why` answers `withdrawal: :missed` for it
(`README.md:760-766`). The erasure section lists keys, unlinked mentions,
backups, host copies and disk as out of reach (`README.md:730-766`).

**Bitemporal — withheld.** Valid time and record time are both stored, and
the importer sets `valid_from` from a record's `created_at`
(`lib/reminisce/import/jsonl.ex:26`, `:141`). Three things fall short of the
mark. The agent's main write tool cannot set valid time, so it is the
write clock; `supersede` closes the old `valid_to` at the same clock
(`lib/reminisce/write.ex:423-455`); and `as_of` applies both axes at one
instant. [Uteke](../uteke/) has the same single-instant read;
[ai-knot](../ai-knot/) closes a superseded value at its successor's event
time instead.

**Audit log — withheld.** `why` reports a status history of two entries
built from the row (`lib/reminisce/why.ex:415-422`), the latest
`status_changed_at` is overwritten by withdrawal, and `pass` and `withdrawal`
records count operations without naming what changed. The supersession and
derivation relations are kept forever, which is provenance, not a mutation
log.

**Human review — withheld.** `reviewed_by`, `persona_set_by` and
`persona_proposed_by` are strings the caller passes, and `persona_adopt`
records them without checking who called
(`lib/reminisce/persona/write.ex:144-174`). The MCP agent cannot reach any
persona writer, which is a real boundary, but the proposer the README names
is a host pass using the same Elixir API as the keeper. A policy hold refuses
the write rather than queueing it, so nothing waits for a person.

**Tombstone — withheld.** A forgotten memory keeps its words and status, and
nothing compares new content against it, so the same sentence can be
remembered again as a new active memory. After an affect withdrawal, a new
affect concerning that subject needs `reviewed_by` (`README.md:388-389`):
that is keyed on the subject, not on the value.

## 10. Tests, Evals, and Benchmarks

CI runs format, warnings-as-errors and the whole suite against a TypeDB
3.12.1 service, with `REMINISCE_REQUIRE_TYPEDB=1` so a missing server fails
the run rather than skipping it (`.github/workflows/ci.yml:14-59`,
`test/test_helper.exs:86-98`). A second job runs the oldest supported
Elixir and OTP. I installed, built and ran nothing.

`test/criteria/` holds one file per readiness criterion in `docs/spec.md`
§9 and its appendices: round trip, nothing deleted over 1,000 random
operations, withdrawal absent from backups and outputs, 48 secret shapes,
deterministic recall over 50 shuffled insertion orders, the MCP owner, the
persona's immunity to injected text, and more (`README.md:823-891`). Several
take a guard out through a `guards_off` seam and assert the answer changes,
so the guard is shown to be what holds (`lib/reminisce/read.ex:261-268`).

The negative cases that earn the mark are populated. Two memories match
*"ferries"*, one is retired through `memory_forget`, and recall must answer
exactly `["b"]` (`test/plugin/skills_test.exs:529-554`). A memory about
`ana` is found for audience `ana` and must be absent for audience `ben` over
the same store (`test/criteria/c13_focus_test.exs:287-317`). The MCP owner
test's final recall asserts only an absence with no positive control, so it
would pass on an empty answer (`test/criteria/c8_mcp_test.exs:569-583`).

Criterion 7 measures recall on held-out query and record pairs, and the
README says the same hand wrote both (`README.md:842-847`). No paper is
cited. No test covers an `as_of` question whose valid time and record time
differ.

## 11. For Your Own Build

### Steal

- **Bind the tenant key inside the mutating statement itself.** Precheck for
  a good error, but let the write's own match be what keeps it off another
  owner's row, and test it with a forged key.
- **Hash the owner into the stored key,** so another owner's key answers
  exactly as an unknown one and no lookup leaks existence.
- **Write the erasure's limits beside the erasure.** Keys, unlinked mentions,
  backups, host copies, disk and the concurrent-write window, each named.
- **Fix the basis of anything a model writes about a person** at the tool
  boundary, as `memory_affect` does, rather than asking the model to label it.
- **Ship a test seam per guard** and assert the answer changes with the guard
  removed.

### Avoid

- **One instant for both clocks.** Take `valid_at` and `known_at` as separate
  arguments, or the store cannot say when it learned a fact was wrong.
- **Closing validity at the correction's wall clock.** Close it at the
  successor's stated start, or leave it to the caller.
- **An audience parameter on the model's tool.** Derive the person from the
  host's session, or the boundary is a request.
- **A self-declared basis.** If provenance gates behaviour, the server should
  set it from the channel, not accept it from the caller.

### Fit

This suits a team already willing to run TypeDB, building an agent that keeps
thousands of deliberate memories per owner and has to honour erasure
requests with a defensible account of what was erased. The determinism and
the written invariants make it auditable. It does not suit an owner with
hundreds of thousands of memories, anyone who needs semantic recall now, or
a multi-tenant service on one database. Anyone who needs historical
correction ("what did we believe in March about February") should treat
`as_of` as a snapshot read, not a bitemporal one.

## 12. Open Questions

- Will `as_of` take separate valid and record instants, and will `supersede`
  accept the successor's start as the close of the old `valid_to`?
- Should default recall drop an active memory whose `valid_to` has passed?
- Will `memory_remember` derive `basis` for model output, as `memory_affect`
  does, rather than accept it?
- Is a held write meant to be queued for a person at some point, or is
  refusal the design?
- How does recall behave once the `Similarity` port has an implementation
  and the judge `docs/spec.md` §2.1 calls for?

## Appendix: File Index

- **Storage and schema:** `lib/reminisce/schema.ex`, `lib/reminisce/keys.ex`,
  `lib/reminisce/db.ex`, `lib/reminisce/store.ex`, `lib/reminisce/backup.ex`.
- **Write path:** `lib/reminisce/write.ex`, `lib/reminisce/attrs.ex`,
  `lib/reminisce/secret_guard.ex`, `lib/reminisce/policy.ex`,
  `lib/reminisce/limits.ex`, `lib/reminisce/import/jsonl.ex`.
- **Retrieval:** `lib/reminisce/read.ex`, `lib/reminisce/score.ex`,
  `lib/reminisce/focus.ex`, `lib/reminisce/due.ex`,
  `lib/reminisce/analyser/default.ex`, `lib/reminisce/why.ex`.
- **Correction and erasure:** `lib/reminisce/withdrawal.ex`,
  `lib/reminisce/decay.ex`.
- **Affects and persona:** `lib/reminisce/affect.ex`,
  `lib/reminisce/persona/write.ex`, `lib/reminisce/persona/read.ex`.
- **MCP and plugin:** `lib/reminisce/mcp/server.ex`,
  `lib/reminisce/mcp/cli.ex`, `plugin/.claude-plugin/plugin.json`,
  `plugin/scripts/install-server`, `plugin/skills/`.
- **Tests and benchmarks:** `test/criteria/`, `test/reminisce/`,
  `test/plugin/skills_test.exs`, `bench/`, `.github/workflows/ci.yml`.

### Recorded searches

Run from the tree root of the checkout at the pin. Each pattern was first
checked against a term it ought to match.

- `git grep -n -i -E 'audit|journal|event_log' -- .` — hits only in test
  fixtures and an intention test's cue words; no audit, journal or event-log
  table or writer in `lib`. Control: `git grep -c -i -E 'audit' -- test`
  matches.
- `git grep -n -i -E 'tombstone|blocklist|denylist|rejected' -- lib` — two
  hits, both the importer's `rejected_approach` record kind; no tombstone.
- `git grep -n -i -E 'embedding|vector|cosine' -- lib` — docstrings about
  omitting a host's embedding from backups, and the `Similarity` port's
  moduledoc; no vector arm.
- `git grep -n -E 'behaviour Reminisce.Similarity|@impl Reminisce.Similarity' -- .`
  — four hits, all in test files; no implementation of the similarity port in
  `lib`.
- `git grep -n -E 'send_after|:timer\.|cron|use GenServer' -- .` — `:timer.tc`
  in two bench files and `cron` in the README and spec saying there is none;
  no scheduler in `lib`.
- `git grep -n 'reviewed_by' -- lib/reminisce/mcp` — one hit, the docstring
  saying `memory_affect` takes no `reviewed_by`; no MCP tool accepts a
  reviewer.
- `git grep -n -E 'persona_(set|propose|adopt|decline|fork|read)\(' -- lib/reminisce/mcp`
  — no match; no MCP path calls a persona writer.
- `git grep -n -E 'valid_(from|to)' -- lib/reminisce/read.ex` — `:218-219`
  (the `as_of` walk), `:432-433` (affects) and `:530` (contradiction claims);
  the default walk has no valid-time predicate.
- `git ls-files | grep -i -c security` — 0; no SECURITY.md in the tree.
- `git grep -n -i -E 'arxiv|bibtex|citation' -- .` — no match; no paper is
  cited.

## History

**2026-12-15** — [`6d3ea9801cd1b34a13966e321d949c574f7bf31f`](https://github.com/NoeticEcho/reminisce-elixir/commit/6d3ea9801cd1b34a13966e321d949c574f7bf31f) — first report, at 6d3ea98 (the 0.6.0 commit that pins the plugin's server, dated 14 November 2026). Three marks: `trust_state`, `scope_enforced` and `negative_eval`; `bitemporal`, `audit_log`, `human_review` and `tombstone` withheld with the reasons in [section 9](#9-reliability-safety-and-trust). Screened before reading: the marketplace and plugin manifests are auto-run surfaces and were not run, and there is no SECURITY.md. Read with `git grep` and `sed`; nothing installed, built or run.
