---
title: "SelMem"
eyebrow: "Memory built to drift"
description: "A dependency-free Rust memory organ for LLM entities that degrades what it stores on purpose, so two instances on one corpus stop sharing a past."
root: ../..
page_kind: system
source_name: "jbsalles/Selmem"
source_url: https://github.com/jbsalles/Selmem
archive_name: "jbsalles--Selmem"
revision: 1436df7c9cc8034cbcb1a97ac27bd84c44462db8
revision_url: https://github.com/jbsalles/Selmem/commit/1436df7c9cc8034cbcb1a97ac27bd84c44462db8
analyzed_at: 2026-12-16
licence: "MIT"
size: "89,373 lines of Rust: 62,026 in src/ (25,744 outside src/bin/), 12,013 in tests/, 15,203 in experiments/, 131 in examples/; the core crate declares no Cargo dependencies"
activity: "130 commits on main by two author names, 6 September – 10 December 2026; package version 0.5.0"
tests: "706 #[test] functions: 373 in 50 files under tests/, 305 under src/, 28 under experiments/; not run"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "normative focus — caller-registered rule records carry a scope map (workspace, project, recipient) that composition applies as a predicate | src/normative.rs:225-245; src/engine.rs:135-183 | `NormativeMemory::compose` keeps only records whose every scope key agrees with the query scope and withholds the bundle on a key the query lacks; `open_mouth_normative` delivers only that composition. Ordinary `remember` and `open_mouth` apply no scope predicate and rank every normative carrier at access 1.0 (src/recall/retrieve/ranking.rs:100) | tests/normative_grounding.rs:194-219 registers a Birch-workspace twin and asserts it is absent from the Cedar composition while the three Cedar records are present"
  negative_eval: "the spoken recall — archived verbatim must never reach the narrator; a suppressed hour must not be recalled | tests/engine.rs:558-619 | `grounding_never_exposes_the_archive` plants the sentinel `VERBATIM-SEALED-991` in a trace's `ArchiveRecord.verbatim`, replaces the gist so grounding must fire, then runs up to six recalls asserting the sentinel appears in neither `narrative` nor `disclaimer` and has not entered `gist`; the archive is asserted to hold the sentinel before (581-584) and after (615-618), and every recall is asserted non-empty (589-592) | tests/suppress.rs:20-53 recalls an hour, suppresses it, asserts it is absent from Observed recall and reachable under ForceMarked; tests/horizon.rs:341-353 asserts after 360 days that clone B neither holds nor retrieves the 3 January date clone A retrieves; tests/normative_grounding.rs:194-219 asserts a foreign-workspace rule is absent from a populated composition"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A `MemoryTrace` of forty fields — a reconstructable `gist`, a `core` set at encode that only merge extends, a reality anchor, an interpretation stamp, affect, `fidelity`, `access`, `confidence`, a `suppressed` flag, a self-model role with a belief status, a `drifts` log, an `operations` genealogy, and a pointer into a verbatim archive record"
  storage: "An in-RAM `MemoryStore` dumped whole to a vault on save: SQLite through hand-written FFI against the system `libsqlite3` (full sync, `user_version` migrations), or a flat `SELMEM1` file written to a temporary file and renamed"
  retrieval: "Episodes only, ranked over cues, a 96-dimension embedding, mood congruence and a living-axiom bonus, then reconstructed rather than replayed; suppressed and Latent hours are skipped. Self-beliefs and normative rules reach the reply through separate filtered paths"
  write: "A scored encode gate drops Selfhood events below threshold; Log lines and high-permanence events are kept. What passes is stored as a gist, a core and a verbatim archive record; optional observation support accumulates on caller-supplied observation ids"
  update_delete: "A nightly pass consolidates beliefs, weathers, rewrites, merges and releases; a spent Latent hour is removed with its drift log and operations, leaving its archive record stamped `released_from` and `released_at` when no other trace shares it. `suppress` withholds an hour without removing it"
  scoping: "One vault per entity, one in-RAM organ per visitor in the public demo; normative rules carry a workspace or project scope map applied at composition, and self-beliefs carry caller-attested facets matched on delivery. Ordinary recall applies no scope key"
  integration: "A library plus `selmemd` (24 dispatch routes and a single-file UI, with a public-demo session mode), `selmem-chat`, and seventeen experiment and benchmark binaries; with an endpoint set, the LLM reconstructs, rewrites, distils beliefs, scores propositions and replies"
  background: "`sleep` — belief consolidation, then weather and release on a shallow night, with confabulation fill, ladder, schema centres, rewrite and merge in between on a deep one"
  trust: "Episodes carry `fidelity`, `confidence` and a disclaimer on every recall; self-beliefs carry a General, Candidate, Conditional, Conflicted or Superseded status and a `retired` flag that the delivery view filters; normative rules need a runtime-allowlisted source"
  strengths: "Forgetting and distortion are the mechanism, model output enters the core only as words the event contains, contextual beliefs are withheld until new observations qualify them, and the tests assert what must not be reachable"
  risks: "Release discards the drift log and operations genealogy and stamps an archive only when unshared; the workspace predicate covers normative composition and not ordinary recall; `/book` returns every verbatim record to any caller the daemon admits"
---

## 1. Executive Summary

SelMem is a memory organ for LLM entities, written in Rust with no Cargo dependencies in its core crate and a hand-written binding to the system `libsqlite3`. It is built to remember like a person — selectively, reconstructively, and wrongly on purpose. Around that organ sit a self-belief layer that withholds a hypothesis until new observations qualify it, and a typed rule registry scoped by workspace. Its weak point is what forgetting leaves behind: a released episode takes its drift log and transformation history with it, and the scope boundary holds on one delivery path out of three.

The README states the goal as *"not more memory, but path-dependent memory"*: two copies of one model that retained one hour on one side only stop remembering and forgetting the same things. It lists creativity, personality and superiority over semantic RAG as outside what its experiments demonstrate.

The unit is a `MemoryTrace` with two texts. A `gist` the narrator rebuilds and that drifts; a `core` set at encode that grounding compares against. Beside it sits an `ArchiveRecord` holding the verbatim event, read by `SelectiveMemory::audit`, two operator routes and the sitting de-duplicator, and never handed to the narrator. A nightly `sleep` consolidates self-beliefs, weathers, promotes recurring material up a motif–belief–trait ladder, rewrites, merges, and releases what is spent.

**Release leaves a stamp and loses the history.** `release_trace` removes the trace, its `drifts` and its `operations`, and stamps its archive record with `released_from`, `released_at` and the binding core — provided no other trace points at that record. The stamped record survives orphan pruning, and `GET /audit` answers for the released id (`src/core/store.rs:261-295`, `src/persist/mod.rs:28-37`).

**Two marks, on two different subsystems.** `scope_enforced` sits on normative composition, where a Birch-workspace rule never reaches a Cedar request; the library API and one pilot binary reach it, and `selmemd` does not. `negative_eval` sits on the episodic recall path. The self-belief status that decides whether a proposition reaches the actor is withheld as `trust_state`, because its producers run only behind experiment settings ([section 9](#withheld-marks-and-how-close-each-came)).

**Licence.** The MIT text in `LICENSE` grants every use, and its copyright line, *"Copyright (c) 2026"*, names no holder. `Cargo.toml` declares `license = "MIT"` and agrees with it. The six experiment crates under `experiments/` pull `serde`, `tiktoken-rs`, `roxmltree` and others under their own terms; the library crate links none of them.

## 2. Mental Model

Two texts per episode, and only one of them is rebuilt on every telling.

```text
event ──gate──▶ dropped, no archive
          │
          └──▶ MemoryTrace                    ArchiveRecord
                 gist   "can drift"    ────▶    verbatim
                 core   set at encode           never handed to the narrator
                 reality anchor, interpretation released_from / released_at
                 fidelity, access, confidence   once the trace has left
                 drifts + operations
```

Recall does not replay: it *rebuilds* a sentence from the current trace, and the rebuild can write back. Grounding is the counterweight. A rule judge classifies each spoken sentence against `core`; enough misses pull the trace back, record a `DriftKind::Ground` event, and change the recall's disclaimer to *"pulled back toward the core"*. A reframe is spoken and logged as `Color` without touching the gist.

The `core` is not strictly frozen. Merge appends up to four distinctive words from the absorbed core to the survivor's (`fuse_core`, `src/dream/merge.rs:278-300`), and a narrator may replace it at encode with a subset of the event's own words.

**`confidence` is not `access`.** Access is how findable an hour is; confidence is how far its gist can be trusted, recomputed from fidelity minus penalties for confabulation, embellishment, rewrite and detach strikes (`src/core/model.rs:607-629`). The rule narrator tells a low-confidence hour as its core.

**Self-beliefs are a second state machine on the same traces.** A trace whose `personal.role` is `Belief` carries a prospective expectation, a certainty, supporting and counter-observation ids, and a `ScopeStatus`. Default consolidation moves certainty by at most 0.15 a night on caller-attested observations and retires a General belief that falls to 0.05 under counter-evidence (`src/core/self_model/consolidation.rs:88-97`). With the runtime-only contextual policy on, a General belief whose supports and counters split on one attested facet becomes Conflicted and spawns two Candidate children, one per facet value. A Candidate pair becomes Conditional once each child holds three supports, or is Superseded and retired on a counter-observation (`src/core/self_model/scope.rs:3-248`).

```mermaid
%% caption: an episode cools to Latent and is released, leaving at most a stamped archive record; a self-belief reaches the actor only while unretired and General or Conditional
flowchart TD
  ev["Event"] --> gate{"Encode gate<br/>score vs threshold"}
  gate -->|"below, Selfhood"| drop["Dropped<br/>no trace, no archive"]
  gate -->|"kept"| act["Active episode<br/>gist + core +<br/>archive record"]
  act -->|"suppress"| sup["suppressed<br/>out of default recall,<br/>stays on the book"]
  act --> cool["Cold, then Myth<br/>as access falls"]
  cool --> lat["Latent<br/>scene out of recall,<br/>charge paints next event"]
  lat -->|"related event<br/>admitted"| react["Back to Cold<br/>gist reset to core"]
  lat -->|"next night: spent,<br/>no axiom, no norm"| rel["release_trace<br/>trace, drifts and<br/>operations removed"]
  rel --> tomb["Archive stamped<br/>released_from and<br/>released_at, if unshared"]
  tomb ~~~ gen
  gen["General belief<br/>delivered"] -->|"certainty 0.05<br/>under counters"| ret["Retired<br/>withheld"]
  gen -->|"facet splits evidence,<br/>contextual policy on"| conf["Parent Conflicted<br/>two Candidate children<br/>withheld"]
  conf -->|"three supports each"| cond["Conditional<br/>delivered under facet"]
  conf -->|"counter-observation"| sup2["Superseded + retired<br/>parent back to General"]
```

**`Latent` is the idea to take.** When an episode's access falls below half the profile's myth threshold, capped at 0.10, its scene stops being tellable (`src/dream/weather.rs:123-140`). Recall excludes it (`src/recall/retrieve.rs:145-153`), the night's rewrite skips it, and it cannot bootstrap a belief. What survives is the charge: `paint_latent` bends a related new event's valence and disgust toward the forgotten episode, and `reactivate_latent` restores the closest related latent hour to `Cold`, its gist reset to its core, when a related experience is admitted (`src/encode/identity.rs:86-184`).

## 3. Architecture

Seven module groups, no dependencies in the library, and a rule that the model never touches the vault.

- `core/` — `model`, `store`, `profile`, `talk`, `evidence` (observation support), `association` (co-recall graph), `source_passages`, and `self_model` with `scope`, `consolidation` and `action_effect`
- `encode/` — `gate`, `core`, `split`, `calendar`, `semantic`, `identity`, `scoring`, `embed`, `affect`, `intake`
- `recall/` — `retrieve` (`ranking`, `selection`, `pipeline`), `judge`, `pull`, `narrator`, `http`, `score`, `memory_context`, `choice`, `interpretation`, `reading`
- `dream/` — `night`, `weather`, `confab`, `centers`, `ladder`, `rewrite`, `merge`, `release`, `drift`, `singularite`
- `persist/` — `snapshot`, `sqlite` (1,206 lines of FFI and migrations), `file` (1,064 lines, the `SELMEM1` format)
- `normative.rs` — typed rule records bound to living traces
- `net/` — `api`, `api/routes`, `httpx`, a single-file UI; `util/` holds a dependency-free JSON parser and SHA-256

The organ lives in RAM as a `MemoryStore`; `save` dumps it and `open` reloads it. Both backends assemble traces through `persist/snapshot.rs`. The SQLite save deletes every table's rows and re-inserts the store inside `BEGIN IMMEDIATE` with `synchronous=FULL` (`src/persist/sqlite.rs:312-343`). The file save writes an exclusively created temporary file, syncs it, renames it over the vault and syncs the directory (`src/persist/file.rs:49-152`).

### Deployment and ergonomics

The core dependency surface is empty: `cargo` with no crates, Rust 1.75, and a dynamic link against the OS's `libsqlite3`. `run.sh` handles that link. A vault with a non-database extension needs no SQLite at all. A `Dockerfile` and `render.yaml` deploy a public demo.

`selmemd` binds `127.0.0.1:7420` by default and takes an optional bearer token; without one, every route, including `POST /reset` and `GET /book`, is open to any caller that can reach the port. With `public_demo` set it ignores the token and gives each visitor an in-RAM organ with no path and no configured model. It keeps at most 64 sessions for 24 hours and never hands visitors the daemon's model credentials (`src/bin/selmemd.rs:19-29`, `src/bin/selmemd/sessions.rs:1-60`). Model calls go out through `curl` with the API key written to its stdin as a config line, not its argv (`src/net/httpx.rs:20-50`).

## 4. Essential Implementation Paths

### The encode gate

`encode/gate.rs` scores arousal, novelty, self-relevance, utility and goal alignment into one 0–1 number and compares it with the profile's threshold: `tender` 0.28, `austere` 0.40, default 0.32. World events take 0.6 of the threshold, Log events zero, and an event with `permanence >= 0.8` is never dropped. A Selfhood event below threshold leaves no trace and no archive record (`src/encode/gate.rs:387-411`). Self-model appraisal can admit an event the score would drop, when it continues or contradicts a delivered belief.

Long events are split first. A narrator may propose the cut, and `lossless_parts` accepts it only if each unit is a contiguous excerpt of the source, in order (`src/encode/split.rs:59`). After a keep, `accept_core` rejects any proposed core containing a content word the event did not, a dated claim not quoted verbatim, or a changed reported speaker (`src/encode/core.rs:46-70`). An external assertion offered as a self-belief is refused at the gate.

### Sleep

`dream_kind` runs self-belief consolidation first, then weather. A deep night adds confabulation fill, the ladder, schema-centre refresh and gravitation, rewrite and merge; release closes every night (`src/dream/night.rs:117-177`). `weather` skips normative carriers and protected traces, cools World and Log traces by access without rewriting their wording, and skips status transitions for `permanence >= 0.8` (`src/dream/weather.rs:28-49`, `123-140`).

### Release, and what it takes with it

`release::run` collects traces that were `Latent` before this night and after the other passes, with `access < 0.10`, `anchor < 0.50` and `permanence < 0.80`. Each must be outside its protection window, carry no normative record, and be cited by no non-superseded axiom (`src/dream/release.rs:9-37`). It applies no channel predicate, so a World or Log trace that cools to Latent can leave. `release_trace` removes the trace, its edges, its association links and its normative record, and stamps the archive when no other trace points at it (`src/core/store.rs:261-295`).

A second caller applies different guards. `fade_sitting`, run after every `POST /sleep`, lowers the fidelity and access of each `talk` hour under permanence 0.80, marks it `Latent` at the floor and releases it on the next pass. It checks neither `anchor`, living-axiom support nor the protection window (`src/engine.rs:900-930`).

What survives a release is the archive stamp. The trace's `drifts` and `operations` leave with it and the next save deletes their rows; a `Merge` drift on a survivor can name an id that resolves only through the archive. `DreamReport.released` is a count. `POST /reset` empties the whole store, archives included, and saves (`src/engine.rs:933-937`).

### Grounding, and the archive it must not touch

`recall/judge.rs` is a deterministic classifier over cause connectives, negation and frame words; embeddings rank recall and do not decide this. `recall/pull.rs` turns its verdict into action: a miss raises `detach_strikes`, and past a budget scaled by the trace's grip the gist is rewritten toward the core and a `Ground` drift is recorded (`apply_grounding`, `src/recall/pull.rs:84-211`). The pull-back target is `core`, never `verbatim`.

### Directed forgetting, `pin` and reinterpretation

`suppress` sets `suppressed`, writes a `Suppress` drift and leaves the trace and its archive in place. Default recall, the belief view, axioms with suppressed support and schema centres all skip a suppressed hour (`src/engine.rs:1222-1241`, `src/core/store.rs:200-239`). `unsuppress` clears the flag and records nothing. `pin` raises permanence and anchor and sets `Active`; `POST /pin` pins only a freshly encoded event. `reinterpret` revises the interpretation stamp and records a `reinterpret` operation, leaving gist, core, reality claim and archive intact (`src/engine.rs:1243-1270`).

### Normative composition

`register_normative` binds a typed `NormRecord` — source, scope map, action, permit, forbid or verify clauses, and a root, exception or revision relation — to an active, external, source-matched trace. The source must be on a runtime allowlist that is never restored from a vault. `compose` keeps records whose scope agrees with the query scope and walks each to its root. On a missing scope key, cycle, missing parent or inactive carrier it withholds the whole bundle behind a *"Normative review required"* line (`src/normative.rs:192-245`).

## 5. Memory Data Model

`MemoryTrace` carries forty fields; the pair of texts, the drift log, the operations genealogy, the self-model and five scalars govern it:

| Field | Role |
| --- | --- |
| `gist` | the reconstructable story; drifts |
| `core` | the reference set at encode; grounding's target; merge may extend it |
| `fidelity` | how sharp the gist is, 0 blur to 1 sharp |
| `access` | how findable it is; recomputed from time and use |
| `confidence` | how far the current gist can be trusted |
| `permanence` | how long it is meant to last; 0.8 exempts it from the gate drop and status change |
| `anchor` | 0–1 resistance to decay and rewrite |
| `drifts` | `DriftEvent { kind, at, note, fidelity_delta, valence_delta, disgust_delta }` per change |
| `operations` | `MemoryOperation { kind, at, sources, before, after, confidence, origin }` per transformation |
| `personal` | the self-model: role, evidence kind, certainty, support and counter ids, `retired`, `scope_status`, facets |
| `archive_id` | pointer into the verbatim record |

Fourteen library sites append a `DriftEvent` and eleven record a `MemoryOperation`. `note_delivered` replaces a trace's previous `spaced-rehearsal` operation rather than appending a second (`src/engine.rs:1161`), and `release_trace` discards both vectors with the trace.

`Channel` has three values: `Selfhood`, sculpted; `World`, operational facts; `Log`, tool and journal lines kept near-verbatim with the gate threshold at zero. The last two answer `true` to `Channel::verbatim()`, which exempts their wording from weather and rewrite and leaves their access free to cool.

`ArchiveRecord` holds `verbatim`, `source`, `created_at`, and — once its trace has left — `released_from`, `released_at` and the core at release (`src/core/model.rs:632-643`). `IdentityAxiom` carries `superseded_by`, a layer with a strength cap, and `support_trace_ids`. Supersession is a chain, not a rejection keyed on a value.

Every clock is record time: `created_at`, `last_recalled_at`, `last_consolidated_at` and `DriftEvent.at`, read from a per-organ virtual clock that scales wall time by up to 200 and persists its origin, jump and scale. An explicit calendar date in an event is kept as a bounded source passage inside the core, as text. No field holds when a memory was true, so `bitemporal` is withheld.

## 6. Retrieval Mechanics

Three read paths reach the reply, and they filter differently.

**Episodic recall** ranks only `Episode` traces and skips suppressed ones unless an experiment forces a marked id. It drops `talk` hours with access under 0.10 and scores the rest over cues, a 96-dimension embedding and mood congruence, adding `0.12 × strength × relevance × anchor` for an hour a living axiom cites (`src/recall/retrieve/ranking.rs:75-205`). `Latent` is ineligible and `Cold` needs a score of 0.12 (`src/recall/retrieve.rs:145-153`). A query opening with "when" takes a factual route over source passages. Each survivor is *reconstructed*, and the result carries a `disclaimer` naming how it was produced. A normative carrier is ranked at access 1.0 here, and no scope key applies.

**The belief view** returns at most eight self-beliefs that are available, unretired, not Candidate or Superseded, whose context matches and whose every facet matches a caller-attested facet. When a Conditional child applies, its Conflicted parent is withheld (`src/core/self_model.rs:498-546`).

**Normative focus** delivers only the composed rule bundle for one scope and action. It renders the typed record rather than the drifted gist, and clears ordinary episodes, axioms and the live thread from that draft (`src/engine.rs:135-183`).

`HashEmbedder` is the default; the store records an embedding-space id and reindexes on a backend change. `RecallWrite::ReadOnly` gives experiments probes that do not rehearse, ground or reconsolidate, and `RecallBias` adds force, drop and drop-lineage ablations.

## 7. Write Mechanics

Writes are synchronous and gated; everything expensive happens in `sleep`. There is no queue and no worker: `selmemd` serialises writers on one lock, and `save` rewrites the vault from RAM. An encoded event is retrievable immediately, and an HTTP mutation that fails to persist returns an error.

With `set_observation_evidence(true)`, an exact repeated proposition under a new caller-supplied observation id updates the existing trace's support count instead of creating a trace; a replayed id is rejected. The count reaches the reply as labelled metadata and never enters gist or core write-back.

Five paths remove material: `release` each night, `fade_sitting` after a chat sleep, `prune_orphaned_archives` before every sleep (which keeps stamped records), `POST /reset`, and the experiment binaries that call `release_trace` directly. `Myth`, `Cold`, pinned, protected, normative-bearing and axiom-cited traces are kept.

A deep night runs consolidation over every belief, rewrites at most six gists and touches every episode's access and status, so it is a pass over the whole store rather than over what changed.

## 8. Agent Integration

Three surfaces: the library, `selmemd` with 24 dispatch routes and a single-file UI, and `selmem-chat`, a French-language REPL whose `/sleep`, `/who`, `/mood`, `/talk` and `/forget` commands drive the organ; `/forget` clears the live thread, not memory. Seventeen further binaries in `src/bin/` run the GENESIS, contextual, normative, LoCoMo, creative-replay and retention experiments against the same library.

With an endpoint configured, `HttpNarrator` reconstructs recalls, rewrites gists at night, distils self-beliefs, reads affect, proposes cores and segmentations, and replies; `selmemd` also attaches an `HttpScorer` for entail, contradict and unknown labels. `open_mouth` returns a structured `MemoryContext` of episodes, beliefs, axioms and reading for the caller's own model.

Two routes read the verbatim record. `GET /audit` returns one trace's verbatim, and `selmemd` refuses it unless the request carries `X-Selmem-Audit: 1`, a header the caller sets (`src/bin/selmemd.rs:206-211`, `268-271`). `GET /book` returns every trace, axiom and archive record, verbatim included, under no such check (`src/net/api.rs:112-177`). `GET /events` renders a timeline from the current store, so a released trace's drifts are absent from it.

`POST /suppress` and `POST /unsuppress` act on a trace id. No route approves, rejects or corrects a waiting memory, and neither belief status nor normative registration is reachable over HTTP. `human_review` is withheld on that basis.

## 9. Reliability, Safety, and Trust

Strengths:

- **The archive is sealed on the narrator path**, and a test with three vacuity guards defends it.
- **Model output enters the store only as the event's own words.** `accept_core` and `lossless_parts` refuse additions, and reconsolidation writes back only when the retelling passes the same check.
- **A hypothesis is withheld until it earns delivery.** A contextual belief is minted Candidate and needs observation roots other than the ones that spawned it; a counter-observation retires the pair.
- **Normative authority is configuration, not text.** A rule's source must be on a runtime allowlist and match an external carrier; an anchor cannot be overwritten, only revised or excepted under the same scope.
- **Recalls are self-labelling**, carrying fidelity, a disclaimer and, when enabled, support counts.
- **Committed evidence is checksummed**, and CI verifies `experiments/evidence/SHA256SUMS`.

Gaps:

- **Release erases history.** A released trace takes its drift log and operations; when its archive is shared, nothing records that it left.
- **`fade_sitting` releases on weaker guards than the night does**, ignoring anchor, axiom support and the protection window.
- **The workspace predicate covers one path.** `remember` and `open_mouth` rank a foreign-workspace rule's carrier at access 1.0, so its prose can surface in an ordinary reply.
- **The belief machinery is opt-in and library-side.** Candidate minting needs a runtime-only flag that no vault restores, and retirement needs a scorer that returns contradictions.
- **`/audit`'s guard is a caller-set header**, and `/book` returns every verbatim record without it.
- **`fidelity`, `access` and `confidence` run on hand-chosen coefficients** that `PARAMETERS.md` calls exploratory and not fitted.

### Withheld marks, and how close each came

`trust_state` comes closest on structure. A self-belief carries a `ScopeStatus` — General, Candidate, Conditional, Conflicted or Superseded — and a `retired` flag, both persisted, and `scoped_beliefs` withholds retired, Candidate and Superseded beliefs from the actor (`src/core/self_model.rs:498-546`). Two producers write them. `propose_scope` and `update_scope` mint and qualify Candidate pairs only when `store.contextual_scope.enabled` is set; that policy is runtime-only, defaults to off, is never restored from a vault, and is set only by four experiment binaries and tests (`src/core/self_model/scope.rs:3-248`, `src/core/store.rs:6-14`). Default consolidation retires a General belief at certainty 0.05 under counter-evidence, which needs an attached scorer returning contradictions and a belief supplied by a library caller or distilled from attested observations (`src/core/self_model/consolidation.rs:88-97`). Neither `selmemd` nor `selmem-chat` exercises either producer.

`audit_log` comes close as well. `drifts` records each reconstruction with its deltas and `operations` each transformation with before and after text, from twenty-five library sites between them; both are discarded with the trace. The archive stamp says that an hour left and when, and not what happened to it.

`tombstone`: a retired belief's consumed observation keys block re-minting a belief in that context from the same evidence (`src/core/self_model/consolidation.rs:118-127`), keyed on evidence roots and not on the statement. `keep_sitting` skips a sitting line whose text matches any `talk` archive, released ones included (`src/engine.rs:862-868`). That check is keyed on the value, and it is a de-duplicator rather than a rejection.

`bitemporal` fails as section 5 states. `human_review` fails as section 8 states: `suppress` is a flag any caller sets, and normative issues are text for the actor.

## 10. Tests, Evals, and Benchmarks

**Nothing was built or run for this reading.** I read the tree with `git grep` and `sed`, recomputed two published result tables from committed evidence, and verified all 54 entries of `experiments/evidence/SHA256SUMS` with `shasum -a 256 -c`. The suite holds 706 `#[test]` functions: 373 in 50 files under `tests/`, 305 under `src/` (most in experiment binaries), and 28 in the experiment crates.

`grounding_never_exposes_the_archive` is the strongest case for `negative_eval`:

```rust
#[test]
fn grounding_never_exposes_the_archive() {
    // … secret planted in ArchiveRecord.verbatim, gist replaced so grounding must fire
    assert!(mem.audit(&id).unwrap().contains(secret), /* before */);
    for _ in 0..6 {
        let rec = mem.remember("the rain");
        assert!(!rec.is_empty(), /* an empty list would make the leak check vacuous */);
        for r in &rec {
            assert!(!r.narrative.contains(secret), "narrative leaked the journal: {}", r.narrative);
            assert!(!r.disclaimer.contains(secret));
        }
        // … break once a Ground drift is recorded
    }
    assert!(!t.gist.contains(secret), "gist must not become the journal");
    assert!(mem.audit(&id).unwrap().contains(secret), /* after */);
}
```

It closes the three ways a must-not assertion passes vacuously — never stored, empty recall, empty store — in one test (`tests/engine.rs:558-619`).

Three more committed cases assert that particular material must not be retrieved, each with a populated counterpart. `suppress_leaves_the_hour_but_drops_it_from_remember` recalls the hour first, suppresses it, and asserts it is gone from Observed recall (`tests/suppress.rs:20-53`). `horizon_year_one_stream` asserts after 360 days that clone B neither holds nor retrieves the 3 January date clone A retrieves (`tests/horizon.rs:341-353`). `foreign_scope_excluded_and_sibling_conflicts_retained` asserts a Birch-workspace rule is absent from a Cedar composition that holds three records (`tests/normative_grounding.rs:194-219`).

`release_keeps_sealed_archive_for_audit` asserts the stamp, its survival of pruning, and that `remember("cost centre 4412")` is empty after release (`tests/engine.rs:1153-1183`). The recall half is vacuous: nothing asserts the hour was recallable before release. No test asserts the workspace boundary on ordinary recall: the one test file that registers rules never calls `remember` or `open_mouth`.

The README's results recompute from committed evidence where I checked. The contextual breaking pilot's `curve.csv` gives SelMem 28/32, lexical retrieval 18/32, frequency summary 14/32 and scope-disabled memory 12/32 at the 32- and 64-word caps. Those rows are identical across the 240 and 960 distractor loads, as the README states. The normative pilot's `answers.jsonl` gives 46/48, 41/48, 40/48 and 46/48 for composition, native recall, all anchors and the scope-filtered registry.

Every result is a pilot on synthetic or single-history data with one actor model, and the README and result documents say so. No paper, arXiv reference, DOI or citation file exists in this repository; `WHITEPAPER.md` is a design manifest.

## 11. For Your Own Build

### Steal

- **Two texts per memory: one that may drift and one that anchors it.** `gist` and `core`, with a judge comparing the spoken sentence against the reference, answers "how do I let a summary evolve without letting it become fiction".
- **Admit model output only as a subset of the source.** `accept_core` lets a model shorten a core and never add to it; `lossless_parts` lets it cut a document and never paraphrase it.
- **Mint a generalisation as a candidate and qualify it on evidence it did not come from.** Recording consumed observation roots is what stops repeated sleep from manufacturing proof.
- **Keep authority out of the text.** A runtime allowlist and typed rule records mean a sentence claiming to be an operator carries nothing.
- **Pair every must-not assertion with a proof the material exists**, before and after, and a proof the read returned something.
- **Let a forgotten thing keep acting without being tellable.** `Latent` separates *can this be narrated* from *does this shape me*.

### Avoid

- **Deleting a record's history while keeping its tomb.** A release stamp without the last drift and the reason answers "did this exist" and not "why did it change".
- **Two eviction paths with two guard sets.** `release.rs` and `fade_sitting` decide the same question differently.
- **A scope predicate on one read path of three.** If a rule's carrier is also an ordinary memory, the ordinary path needs the same key.
- **An audit route guarded by a header the caller writes**, beside an unguarded dump of the same records.

### Fit

Take this if you are building a *character* rather than an assistant — an entity whose value is that its past is particular — and you will work in Rust against a library whose most careful parts are opt-in. The mechanisms are legible, the dependency cost is zero, and the pieces come apart: the gist/core pair, the admission checks, the latent state, the candidate-belief ladder and the normative registry are each adoptable alone.

Do not take it as a factual store, or as one you must explain after the fact. Recall reproducing the input is the design's explicit non-goal, a released episode's history is gone, and the daemon exposes the operator's view of the archive to anyone it admits. The crate also carries a research lab: seventeen experiment binaries and their protocols, a maintenance surface an adopter inherits with it.

## 12. Open Questions

- Should a release keep the trace's last drift and operation, and stamp a shared archive once per released trace?
- Should `fade_sitting` apply the anchor, axiom-support and protection guards `release.rs` applies?
- Should ordinary recall exclude normative carriers, or apply the rule scope, when a request names a workspace?
- Is the contextual policy meant to persist with the vault, or to stay a per-run experiment switch?
- Does the book-level divergence survive a second seed and a second actor model?

## Appendix: File Index

- **The model:** `src/core/model.rs` (`MemoryTrace`, `ArchiveRecord`, `MemoryOperation`, `IdentityAxiom`, `Channel`, `TraceStatus`, `DriftKind`, the clock), `src/core/store.rs` (`release_trace`, `axiom_available`, `archive_verbatim`).
- **Self-model:** `src/core/self_model.rs` (`SelfMemory`, `ScopeStatus`, `scoped_beliefs`), `self_model/scope.rs`, `self_model/consolidation.rs`, `self_model/action_effect.rs`, `src/core/evidence.rs`.
- **Encode:** `src/encode/gate.rs`, `core.rs` (`accept_core`), `split.rs` (`lossless_parts`), `calendar.rs`, `identity.rs` (`paint_latent`, `reactivate_latent`), `scoring.rs`, `embed.rs`.
- **Recall:** `src/recall/retrieve.rs`, `retrieve/ranking.rs`, `retrieve/pipeline.rs`, `judge.rs`, `pull.rs`, `narrator.rs`, `http.rs`, `score.rs`, `memory_context.rs`.
- **Sleep:** `src/dream/night.rs`, `weather.rs`, `ladder.rs`, `rewrite.rs`, `merge.rs`, `release.rs`, `confab.rs`, `centers.rs`.
- **Normative:** `src/normative.rs`, `src/engine.rs` (`register_normative`, `open_mouth_normative`).
- **Persistence:** `src/persist/snapshot.rs`, `sqlite.rs`, `file.rs`, `mod.rs` (`prune_orphaned_archives`).
- **Surfaces:** `src/engine.rs` (`sleep`, `fade_sitting`, `suppress`, `pin`, `reinterpret`, `audit`, `reset`), `src/net/api.rs`, `src/net/api/routes.rs`, `src/net/httpx.rs`, `src/bin/selmemd.rs`, `src/bin/selmemd/sessions.rs`, `src/bin/selmem-chat.rs`.
- **Evidence:** `tests/engine.rs`, `tests/suppress.rs`, `tests/horizon.rs`, `tests/normative_grounding.rs`, `tests/contextual_beliefs.rs`, `tests/self_model.rs`, `experiments/evidence/`, `PARAMETERS.md`.

### Searches behind the absence claims

Run from the repository root at the pinned commit; each returned only what is described beside it.

```sh
# Sealed survives only as a legacy string mapped to Active (five hits, comments and loaders)
git grep -n -E 'Sealed|"sealed"' HEAD -- src tests examples

# release paths, and the only release record: the archive stamp in store.rs and the two loaders
git grep -n -E 'release_trace|released_from = ' HEAD -- src ':!src/bin'

# the dispatch table: no route approves, rejects or pins an existing trace (23 lines, 24 routes)
git grep -n -E '\("(GET|POST)", "/' HEAD -- src/net/api/routes.rs

# the audit header gates /audit only
git grep -n -E 'audit_role|x-selmem-audit' HEAD -- src/bin/selmemd.rs

# ordinary ranking reads the normative registry once, for access; positive control: compose
git grep -n 'normative' HEAD -- src/recall/retrieve src/recall/retrieve.rs
git grep -n 'pub fn compose' HEAD -- src/normative.rs

# the contextual policy is set only by experiment binaries and tests (first command empty)
git grep -n -E 'contextual_scope\.enabled = ' HEAD -- src ':!src/bin'
git grep -l -E 'contextual_scope\.enabled = ' HEAD -- src/bin tests

# normative registration is called by the engine facade and one pilot binary
git grep -l -E 'register_normative|open_mouth_normative' HEAD -- src

# the normative test file never calls ordinary recall (empty); positive control: the pilot binary
git show HEAD:tests/normative_grounding.rs | grep -n -E '\.remember\(|open_mouth\('
git show HEAD:src/bin/selmem-normative-pilot.rs | grep -n -E '\.remember\(|open_mouth\('

# no validity-time field (empty); positive control: created_at in the model
git grep -n -i -E 'valid_from|valid_to|valid_at|valid_until|occurred_at|event_time|true_at|event_date' HEAD -- src
git grep -n 'created_at' HEAD -- src/core/model.rs

# no paper, citation file or DOI (both empty); positive control: the manifest link
git grep -n -i -E 'arxiv|bibtex|@article|@misc|doi\.org' HEAD
git ls-files | grep -i citation
git grep -n -i 'whitepaper' HEAD -- README.md

# the core crate has no dependency table (empty); positive control: an experiment crate
git show HEAD:Cargo.toml | grep -n dependencies
git show HEAD:experiments/atelier-recall/Cargo.toml | grep -n dependencies
```

## History

**2026-12-16** — [`1436df7c9cc8034cbcb1a97ac27bd84c44462db8`](https://github.com/jbsalles/Selmem/commit/1436df7c9cc8034cbcb1a97ac27bd84c44462db8) — 80 commits on. [`5bb45e6ac23afae6642166b63a49ed918460ed8d`](https://github.com/jbsalles/Selmem/commit/5bb45e6ac23afae6642166b63a49ed918460ed8d), hours after the last pin, made release stamp the archive record instead of deleting it; drift logs still go with the trace, so `audit_log` stays withheld ([section 4](#release-and-what-it-takes-with-it)). `scope_enforced` is awarded on normative composition added 7 November ([section 6](#6-retrieval-mechanics)); the self-belief status added 21–27 October is withheld as `trust_state`, its producers running only behind an experiment flag or an attached scorer. `negative_eval` holds; two cited test files were deleted and a suppression case replaces them. The API key moved from argv to stdin, the latent revival clamp went, and `PARAMETERS.md` no longer grades constants by warrant. Screened: no auto-run, build-time execution or unpinned surface; seven lockfiles noted, none inside the cooldown. Nothing installed, built or run.

**2026-09-28** — [`8da0e8d1e90b1937861d1f76af2ec543c93db03c`](https://github.com/jbsalles/Selmem/commit/8da0e8d1e90b1937861d1f76af2ec543c93db03c) — 37 commits on. [`fbdeb2e64d42472c07d58bf3847677c37785234d`](https://github.com/jbsalles/Selmem/commit/fbdeb2e64d42472c07d58bf3847677c37785234d) deleted `TraceStatus::Sealed` and added `release`, which removes spent latent traces with their drift logs and unshared archive records and records nothing; `audit_log` is withdrawn on that ([section 4](#release-and-what-it-takes-with-it)). `negative_eval` holds, with three more cases. Four published claims were wrong at the first pin: `encode/identity.rs:71` was cited as a latent skip and is the loop that walks latent traces; merge extended `core`, which was called frozen; both binaries used a full LLM narrator, not a speak-only one; `MemoryTrace` has twenty-four fields, not twenty-two. Screened: no auto-run, build-time execution or cooldown finding. Nothing installed, built or run.

**2026-09-14** — [`a4ace34a8cc4f03d681de9f7d1b43f841e6f5a4d`](https://github.com/jbsalles/Selmem/commit/a4ace34a8cc4f03d681de9f7d1b43f841e6f5a4d) — first reading, on the `main` default branch, thirteen commits from a repository created 6 September 2026. Screened before reading: no auto-executing surface, no build-time execution point, and both `Cargo.toml` and `Cargo.lock` changed within two days, so the tree was inside the seven-day cooldown — nothing was installed, nothing was built and no test was run. Every finding is static. Two marks are earned and the five withheld ones were each tested at the producer: `tombstone` fails because `IdentityAxiom.superseded_by` is a supersession chain rather than a value-keyed rejection, `trust_state` because `TraceStatus` is a threshold projection of `access` and `fidelity` recomputed every sleep, `bitemporal` because every clock is record time, `scope_enforced` because entity isolation is one vault per entity, and `human_review` because `GET /audit` displays the archive without offering any action on it.
