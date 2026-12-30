---
title: Trust-State Machine
eyebrow: Pattern · Trust
description: Model memory as candidate, verified, rejected, or stale instead of placing every extracted fact in one truth bucket.
root: ../..
page_kind: pattern
stance: reporting
---

## Intent

Represent the epistemic status of a memory explicitly and make promotion, rejection, correction, retrieval, and pruning depend on that status.

## The problem

An LLM-generated fact, a user assertion, a document sentence, and a corroborated observation do not deserve the same authority. A single active/inactive flag hides that difference. Confidence scores alone are also ambiguous: they often mix truth, retrieval relevance, and model certainty.

## The pattern

Start with a small state machine:

```mermaid
%% caption: the states a memory moves between and what moves it — corroboration and review promote, contradiction and correction reject, and reactivation is explicit rather than automatic
stateDiagram-v2
    [*] --> Candidate
    Candidate --> Verified: trusted source or corroboration
    Candidate --> Rejected: review or contradiction
    Verified --> Stale: age or superseding evidence
    Verified --> Rejected: correction
    Stale --> Verified: revalidation
    Rejected --> Candidate: explicit reactivation
```

Keep separate dimensions for:

- **Trust state:** whether the memory may be treated as established.
- **Epistemic confidence:** how strongly the evidence supports it.
- **Retrieval strength:** how useful or reachable it has been.

Retrieval policy can then prefer verified memory, include candidates with visible uncertainty when necessary, and suppress rejected records from ordinary context.

## Why it works

The state machine gives every transition a policy boundary. It creates places to require corroboration, human review, held-out evals, or privileged actors. It also makes correction and audit language precise: a memory was rejected, not merely assigned a lower similarity score.

## Tradeoffs

More states create more transitions, UI, and operational policy. A candidate queue can grow forever. Verification can become theater if the verifier repeats the same model or source. Stale is temporal uncertainty, not proof of falsity. Promotion rules must be explainable and scoped to the consequences of being wrong.

For low-risk note retrieval, a full trust machine may be excessive. It matters most when memory changes decisions, identity, permissions, or long-lived behavior.

## Cost to adopt

**Build:** a status column, the legal transitions, and a promotion rule. The
column is trivial; the promotion rule is a policy decision that no schema makes
for you.

**Forces elsewhere:** retrieval must filter by status, or the states are
decoration. Every consumer — prompt assembly, exports, summaries, the UI — has
to decide which states it accepts, and each is a place to get it wrong.

**Ongoing:** candidates pile up unless something promotes or expires them, and
"what verifies a candidate" is a question most systems never answer, which is
how a trust model quietly becomes an unused column.

**Skip it if** you have no verification signal at all. Three states with nothing
able to move a memory between them is worse than one honest bucket.

## Seen in the atlas

### Read these first

- [OmniIntelligence](../../systems/omniintelligence/) — `candidate`, `provisional`, `validated` and `deprecated` on one column, with a lifecycle filter on all three injection queries.
- [AgentDatabase](../../systems/agentdatabase/) — a `disputed` state that takes a claim out of service without anyone deciding it is wrong, and a status that gates what the agent boots with.
- [Hats](../../systems/one-agent-many-hats/) — a `canary` state between `draft` and `active`, injected into a deterministic half of runs so the other half is a control group.
- [Magic Context](../../systems/magic-context/) — a lifecycle status the reads filter on, beside a verification status that gates nothing: the difference between a state and a label.
- [Membrane](../../systems/membrane/) — the enum without the read predicate, which is the failure this page exists to name.

### Every instance

[AgenticOS](../../systems/agenticos/#7-write-mechanics) keeps disputed claims out of the private overview and labels them in explicit recall. The transition back to current deserves a separate test. For competing undated text claims, a later observation citing a run can win at consolidation. The run identifies a source without establishing independent agreement.

[frugal-memory](../../systems/frugal-memory/) uses a literature category as a trust decision. Leads and rejected citations stay available for explicit inspection while default recall suppresses both. A different mode of the same server suppresses chronology instead. The meaning of the filter depends on which vocabulary the server loads.

[Aura](../../systems/aura/) shows why a caller must use the result of a
review. Matching the evidence count behind a trusted value reopens the
dispute and keeps the incumbent. A fresh dispute can defer a related
autonomous write. But `BeliefGraph.update_belief` discards the review
result and compares edge weights. The graph can adopt the replacement
that the durable ledger refused in the same call.

[Portable Handoff](../../systems/portable-handoff/) contributes a narrow
enforcement half without the filtering half. Its `Trust` enum is
`verified · observed · claimed · inferred · untrusted`, its `Provenance` enum
names eight channels, and `cap_trust(provenance, trust)` downgrades `verified` to `claimed` on any claim whose provenance is not `git`, `tool`, `test`,
`file` or `transcript` — **applied while parsing**, so a capsule from another
tool meets the same rule. The draft author writes the provenance as well, so the
cap binds the pairing rather than the source: a claim declared `tool` and
`verified` passes. The question this page raises — who is allowed to set the
state — gets half an answer: local code sets it for the re-hashed files and,
through a preflight file `finalize` reads back without re-checking, for the
repository snapshot; the author sets it for everything else. Nothing acts on it:
every state is rendered as a label and no read path filters, ranks or omits, so
the mark is withheld.

[Magic Context](../../systems/magic-context/) keeps **two independent axes**
rather than one column, and only one of them is a state in this page's sense.
`status` is `active | permanent | archived` — where a memory sits in its
lifecycle — and ten reads of the memories table narrow on it.
`verificationStatus` is `unverified | verified | stale | flagged` — what is known
about its truth, written by a measurement against the files a memory describes —
and it appears in no `WHERE` clause: it is surfaced to a reader and gates
nothing. A memory can be `active` and `stale` at once, which a single enum
cannot express; the axis that says so is the one no read path consults.

[Gini](../../systems/gini-agent/) declares a five-value enum —
`proposed | active | archived | rejected | conflicted` — behind a `CHECK`
constraint, and all four recall channels admit only `active`. The only native
write of a non-default value is `archived`, for observation rows; `proposed`,
`rejected` and `conflicted` are produced by no engine path and arrive only
through a migration importer, where the filter honours them. Gini also carries a
`network` of `world | experience | opinion | observation`, so *what kind of
claim* it is stays separate from *how much it is believed*.

[Verel](../../systems/verel/) remains the reference for how states participate in
recall, promotion, consolidation, and pruning, and for separating epistemic
confidence from retrieval strength. [RainBox](../../systems/rainbox/) ties the
transitions to an actor model and an operator review queue.

[Daimon](../../systems/daimon/) keeps two questions apart and gives only one of
them a filter. Its `verbatim` / `inferred` field is a provenance label fixed at
write: the item ships with the class the extractor chose, the quote is matched
against the transcript and a miss forces the item down to `inferred`, and an
outcome claim with no tool-result citation is forced down even when its quote
matched. Supersession, overturn and contradiction then act as demotions, and
the project's comments rule out the filter for them explicitly: an overturned
item is still evidence, so it *"ranks down and renders flagged rather than
disappearing."*

The state that withholds is a person's. A quarantine ledger folds to
`candidate`, `active`, `dismissed` or `released` per value, and an `active`
value is withheld by one read view that the briefing, the recall index and the
id verbs all read through — never inserted into the index, and judged again on
every hit — until a human releases it, while an unreadable ledger withholds
every item. An agent may propose one
and cannot confirm it. The source states the rule in one line — *"a
human-confirmed verdict may withhold; a machine signal only ever ranks down"* —
and the report carries `trust_state` on that ledger. The id-addressed reads and
every ledger printer go through the same view, and the project's read census
asserts that no surface shows a quarantined value to an agent.

Its refutation ledger answers a different question: *how do you know a
human approved it*. A refutation —
an approach recorded as having lost under cited evidence — folds to `candidate`,
`active` or `overturned`, and the transition to `active` requires human
authority. What makes it worth copying is that authority is not a field the
caller sets: every row stamps the **channel the write actually arrived through**
(`cli-agent`, `cli-tty`, `ui`, `signed`, `mechanical`), and a table maps channel
to authority. A `--by human` flag was deleted for being *"a flag whose only
function was to let the caller assert its own authority… an actor acting as
witness for its own claim"*; what survives is `--by agent`, which can only
narrow. The human path is the absence of that flag plus an interactive terminal,
and the two strongest channels are unreachable from the CLI entirely, *"because a
channel an agent can reach by shelling out is the deleted `--by human`
renamed."* A hand-edited `ratified: true` on an agent row changes nothing,
because the fold re-derives authority from the channel — there is a test for
exactly that. The design states its own ceiling in the same comment: nothing
local is unforgeable, and what this earns is provenance rather than proof.
A revision returns an active record to `candidate` unless the revising channel
is itself human, so approval attaches to the content and not to the row.

The same design also separates lifecycle from epistemics the way Magic Context
does, but by *location* rather than by column. Trust lives on the item and is
append-only; liveness — resolved, reopened, superseded-candidate, forgotten —
lives in an event log folded at read time. That split has a concrete payoff: the
system can add a lifecycle state without rewriting a single stored memory, and a
rejection recorded in the wrong stream would hide the item instead of demoting
it, which its own source comments call out as the reason the two logs are kept
apart.

Two systems show the states are only half the work. Gini declares
`conflicted` and no engine path ever writes it, and
[MateClaw](../../systems/mateclaw/) ships a dedicated `ContradictionDetector`
and a member-gated resolve endpoint whose recorded verdict nothing reads. A conflict state nothing enters, and
detection without a path to resolution, both leave the operator holding a list.

Counterexamples remain instructive. [Holographic](../../systems/holographic/)
collapses truth and reachability into one `trust_score` that feedback mutates
directly. [Mercury](../../systems/mercury-agent/) grades confidence, importance,
and durability separately — good — but assigns all three at extraction, and a
merge only ratchets each upward with `Math.max`, so they are estimates rather
than states that change with evidence.
[Cognee](../../systems/cognee/) has rich provenance and ontology validity with no
factual promotion state; [Claude-Mem](../../systems/claude-mem/) and
[A-MEM](../../systems/a-mem/) activate generated content with none at all.

[Graphify](../../systems/graphify/) is the label without the state. Its three
bands — `preferred`, `tentative`, `contested` — are none of them supplied by a
model; all three are *derived* on each run from a directory of outcome-tagged
Q&A files, from a signed, time-decayed score and a count threshold. A source
cited by one successful answer is `tentative`, and only a **second distinct
result** moves it to `preferred`; the threshold is a parameter with a test
asserting it is not hardcoded, and the docstring gives the reason — *"one save
can't mint a trusted lesson."* `contested` is entered by the presence of both a
positive and a negative signal, then given a verdict by the sign of a
30-day-half-life score. Every consumer then annotates and nothing withholds: the
band is appended to the node line the model reads, printed, coloured and
collected into a start-here list, and the code that loads the overlay says it is
there to annotate *"display-only"*. So a `tentative` node is shown exactly as a
`preferred` one is, with a different suffix — named bands on a confidence score,
used for ordering and advice, which is why the report withholds `trust_state`.

Two design choices carry over to a real state machine. The bands are **stored on
a derived sidecar and recomputed wholesale**, never written back into the
structural store — so the layer is disposable and rebuildable, and changing the
threshold or the half-life is an experiment rather than a migration. And the
band **reaches the model as a suffix on the thing it qualifies**
(`learning=contested:stale` beside the node), rather than as a separate block a
reader has to correlate.

[CLIO](../../systems/clio/) is a tier that costs something and withholds
nothing. Its two states — `unverified` and `trusted` — act in **three
independent channels**: a literal `[UNVERIFIED]` badge on the entry in the
per-request memory block, a `0.3x` multiplier in the score that decides which
entries survive when a type exceeds its cap, and a 30-day age-out against 90
with doubled confidence decay in the consolidation pass. None of them filters.
The selector, `score_ltm`, has no tier term, so the two states compete for
injection on equal terms although the project's docs say otherwise. That is the
ranking side of the line the rubric draws, and the report carries no
`trust_state` for it. A tier that only filters is invisible to the model, and
one that only badges is invisible to the ranker, which is where CLIO's selector
leaves it.

Promotion needs two corroborations from **distinct** `agent:session` pairs, with
the source *identities* stored as an array rather than a count so independence
is checkable, and the unconditional override is wired only to the `/memory
promote` slash command a person types. The identity is where it gives way. Both
shipped entry points assign `CLIO_AGENT_ID` and `CLIO_SESSION_ID` at startup, and
the library falls back to `'unknown'` for anything that embeds it without
them — a fallback a committed regression test pins deliberately beside a second
subtest asserting that two distinct sources promote. And `add_corroboration` is
an operation of the model's own `memory` tool whose schema exposes
`source_agent` and `source_session` as optional strings, passed straight into the
sybil key, so two calls naming two sources promote an entry to `[TRUSTED]`
without a second agent or a person. `update_ltm`, on the same tool, rewrites a
trusted entry's text and leaves its tier and source list in place.

Two lessons generalize. **A trust threshold is only as good as the identity it
counts**: if independence is the property, the identity must come from the
runtime, not from a default and not from a caller-supplied argument. And **a
silent fallback converts missing configuration into a policy change** —
`// 'unknown'` is a defect for every caller that does not set the variables.

[Memory Palace](../../systems/memory-palace/) is a *procedural* instance, and
its state reaches the read path directly.
`review_state` is `draft | human_reviewed | rejected`, validated on construction,
and `recommend_for_trigger` returns only `human_reviewed` rows — the docstring
calls this "the read-side enforcement of the draft-by-default invariant".
`approve_draft` refuses a rejected row ("create a new draft instead of approving
a rejection") and `increment_success` refuses anything not approved, "so the
success counter truly reflects approved usage". The gap is the one this pattern
always has to be checked for: nothing compares a new draft's `source_hashes`
against rejected rows, so the state is durable for a row and not for a claim.

Two systems in this atlas show the failure mode from opposite directions.
[memory-lancedb-pro](../../systems/memory-lancedb-pro/) has the enum
(`pending | confirmed | archived`) and a read-path gate on it, and then wrote the
candidate state out of existence: every writer emits `confirmed`, four of them
with the comment "write confirmed to unblock auto-recall". The gate survives over
an empty population. [YesMem](../../systems/yesmem/) has the opposite half — a
real trust *model* computed from use count, source and importance that downgrades
a supersede to `pending_confirmation` — and no state machine to receive it:
nothing reads or clears that value, so the correction is simply dropped. A trust
state needs both the field and a transition somebody can make.

[Midas](../../systems/midas/) is a deliberate non-instance.
Its `provenance` field is a discrete four-value enum consulted on the decision
path, and it is not a trust state: it records where a memory came from, not what
anyone believes about it. Separating *authority* from *credence* turns out to be
the more useful axis for gating actions, and conflating the two because the field
is an enum is the easy mistake.

[breadcrumbs](../../systems/breadcrumbs/) is the promotion half of this pattern
on its own, without the mark, and the interesting part is *where* it puts the
refusal. Its semantic tier carries two states — `asserted` and `verified` — and
`store_fact()` writes `asserted` unconditionally, on a stated rule: *"Nothing an
agent stores starts verified."* Promotion goes through one function,
`verify_fact()`, which raises before it writes on empty evidence, an unnamed
verifier, an unknown authority class, `agent` authority, and a verifier equal
to the asserting actor. The first refusal states the rule:

> "verified requires naming the oracle (a CI run, a data assertion, a human
> ruling); an agent may not mark its own claim verified with nothing behind it"

The refusals convert "the model said so" from a default into something a
caller has to lie about deliberately, and the authority class and both names
are caller-supplied strings, so the lie is a renamed argument. The context
block renders the oracle inline beside the value, so a reader of the *prompt*
can see which claims nobody checked. That label is all the state does:
`build_context` emits every fact that passes its time and scope masks whatever
its status, no read withholds an `asserted` one, and the mark is withheld.
Its correction ledger sharpens the same idea into an admission
rule — only `ci_failure`, `data_assertion`, `operator_ruling` or `reverted_pr`
count — with one exclusion worth copying verbatim: *"Model-vs-model disagreement
is never a correction."* A stronger model disagreeing with a cheaper one has no
ground truth behind it, and a self-improvement loop that admits it optimises a
proxy.

**[OmniIntelligence](../../systems/omniintelligence/) runs two state machines on
one row and wires them in one direction**, which is the arrangement this pattern
usually collapses. Lifecycle status — `candidate → provisional → validated →
deprecated` — decides whether a pattern may be injected. An evidence tier —
`unmeasured → observed → measured → verified` — decides whether it may *advance*.
Evidence gates status and status never touches evidence, so "how sure are we" and
"what is this allowed to do" cannot contaminate each other.

Two mechanisms are worth taking whole. The tier is **monotonic in SQL**: the
`UPDATE` that writes it carries a `CASE` mapping each tier to a weight and only
matches when the new weight exceeds the stored one, so a redelivered message, a
concurrent writer and a caller with a stale read all fail by touching no rows.
And the transitions are **asymmetric with a stated band** — promotion at a 60%
success rate over five injections, demotion at 40% over ten plus a five-failure
streak and a 24-hour cooldown — with the 20-point gap named in the constant's own
docstring as the thing that keeps variance from flip-flopping a pattern between
states, and the operator's override bounded so the band cannot be closed. The
sweep that applies those demotion gates has no trigger at the pinned commit: its
contract subscribes to no topic and nothing in the repository schedules it.

The failure is instructive for anyone building a ladder. `verified` is a valid
value, is gated on, and is written by nothing: the sole writer's pure function
returns only `OBSERVED` or `MEASURED`, above a docstring saying verification
"requires independent validation (not computed here)". A top state nothing can
reach makes every gate that names it unsatisfiable while reading, from the schema
and from the enum, exactly like a state that works.

**[OmniNode's knowledge base](../../systems/omninode-knowledge-base/) gives each
kind of claim its own vocabulary instead of one shared enum**, which is the
cheapest refinement on this page. A decision record moves through `proposed`,
`accepted`, `superseded`, `deprecated` or `rejected`; an architectural pivot
through `observed`, `emerging`, `accepted`, `historical` or `superseded`; a
doctrine principle only `draft`, `accepted` or `deprecated`. The vocabularies are
Pydantic `Literal`s discriminated on a `type` field, exported into the published
JSON schema by the validator that enforces them, so the contract cannot drift
from the check. A pivot also carries `confidence` — `low`, `medium`, `high` — as a
*separate* field from status, which is this pattern's central discipline written
into a schema: how sure you are and whether the claim is current are different
questions, and one column cannot answer both.

The same repository shows the limit of a schema-only state machine. Nothing reads
a status back: `supersedes` and `superseded_by` are validated as lists of strings
and never checked against each other, so the corpus's single supersession pair is
reciprocal by hand. A state machine enforced at the boundary and nowhere else is
a vocabulary, not a machine.

**[Flatbread Proof](../../systems/flatbread/) builds the machine and leaves the readers outside it.** Its Decisions move from `proposed` to `accepted`, `rejected` or `superseded` only through typed mutations: acceptance refuses a non-proposed target and a second accepted Decision on the same `question` Issue, rejects the proposed siblings in one transaction, and a revived Decision cannot be accepted while the Decision that rejected it stands (`packages/proof/src/decision-lifecycle.ts:31-116`). No read excludes a row by that state, and a Finding's `invalidates` edge leaves its target `accepted` (`packages/flatbread/src/proof/read.ts:581-602`, `packages/proof/src/planner.ts:428-440`). The only property a read filters on is a `retracted` boolean. **Enforcing transitions at the writer settles which states exist; only a read predicate decides whether an overturned record reaches the next session.**

[Ouroboros](../../systems/ouroboros-agent-os/) splits the axis one further step
than this page usually argues for, and the reason is recorded in the code. Its
ledger carries `LedgerSource` — what *kind of authority* a value rests on, from
`USER_GOAL` down through `REPO_FACT`, `CONSERVATIVE_DEFAULT` and `ASSUMPTION` —
and, orthogonally, `DecisionProvenance`: how the decision was *reached*, from
`USER_CONFIRMED`, `MODEL_INFERRED`, `TIMEOUT_DEFAULT`, `LATERAL_CONSENSUS` and
`MAINTAINER_POLICY`. The module says the second axis was added because a
timeout-defaulted decision had been indistinguishable from a user-confirmed one,
so degraded specifications executed silently — the failure this page's
confidence-versus-status split exists to prevent, found one level up. Only the
two model-derived provenances face a clarity gate before the state may execute;
the other three pass unconditionally, which is a machine rather than a
vocabulary because the gate is where the states are read. `USER_CONFIRMED`
comes from a regex over transcript section labels: where text sat, not who
wrote it.

Its pre-commit form repeats the split under different names: `CandidateContentSource` for where
content came from, `ConfirmationAuthority` for who signed off, and
`CandidateResolution` for where it stands, so "why do you believe that" and "who
approved it" have separate answers and both are stored.

**[Hats](../../systems/one-agent-many-hats/) puts a canary arm between `draft`
and `active`, with a control group no other system on this page keeps.** A lesson
distilled from a failed run enters at `draft` with confidence 0.5, becomes
`canary` on first injection, and while it is unproven `inCanarySlice` — an FNV-1a
hash of `runId:lessonId` against a 0.5 share (`src/memory/lessons.ts`) — decides
whether this run sees it at all. The runs that do not are a control group,
deterministically so: the same run and the same lesson always decide the same
way, so a rerun is comparable. Promotion then reads outcomes rather than
intentions — two acceptances at confidence ≥ 0.6 promotes; three rejections or
confidence below 0.2 disables with `retiredReason: 'contradicted by outcomes'`;
and six injections with zero tag matches disables it as *"never matched — expired
as noise"*, which separates *wrong* from *useless* as exits. An explicit human
correction skips the ladder and is stored `active` at 0.9, verbatim, because a
correction is not a hypothesis. What the machine does not do is record its own
transitions anywhere: the counters and `retiredReason` are overwritten in place
by a whole-file rewrite, and the runtime's hash-chained audit log is never told.

[AgentDatabase](../../systems/agentdatabase/) adds the state this page's
implementations mostly lack: **a claim can be taken out of service without
anyone deciding it is wrong.** `dispute` moves a record to `disputed` and sets
`conflict.state` to `unresolved`, and the eligibility filter excludes it — so a
contested memory stops being answerable while the adjudication stays open,
instead of forcing a winner at the moment of conflict, which is the moment there
is least information. [Caura](../../systems/caura/) and
[dense-mem](../../systems/dense-mem/) hold the same position with their own
values: Caura's `conflicted` and dense-mem's `disputed` both fall outside the
status set their recall reads admit.

Two details are worth copying beside it. The transition is written *before* the
mutation: `append_transition` appends `{transaction_id, operation, recorded_at,
recorded_by, from_status, to_status, valid_to_before, valid_to_after, reason}`
into `recorded_time.transitions`, then sets the new status — so the audit trail
is a property of the record rather than a side table that can drift from it, and
`project_record_at` can replay it backwards to answer what the status was at a
given record time. And the refusals are stable error codes carrying no record
content, on the reasoning stated in the exception class: a failure message about
a memory should not become a second copy of the memory.

The caution is the same one the report states. The status field is populated
across three values in the live store — 6 active, 108 candidate, 84 retired —
and `disputed` has never been used, no record carries a transition, and nothing
has ever superseded anything. A state machine whose interesting transitions have
not run is a design, and the difference between a design and a mechanism is
visible only in the data.

[Scope Recall](../../systems/scope-recall-hermes/) answers the question this page asks first — who may set the state — by giving the answer to no caller. `claim_versions.state` is a SQL `CHECK` over `proposed`, `active`, `disputed`, `superseded` and `retracted`, and `select_effective` never returns a `proposed` or a `retracted` version, so the state decides whether a memory may answer rather than where it ranks. No promote, approve or apply verb exists on either adapter's tool surface: a proposal becomes `active` because `qualify` finds an authority-bearing root among the sources it cites, and stays `proposed` otherwise. The candidate evaluator may re-propose a claim against fresh sources, and its prompt ends *"Do not choose a fact state: Core qualification owns that decision"* — enforced by the code never reading a state from the model's reply.

[Utopia](../../systems/utopia/) is the version of this pattern where the states are tables rather than an enum column, and its source argues the choice in terms that apply to either. A claim sits in `pending_facts`, `facts`, `derived_facts` or `rejected_facts`; confirm and reject move it. The source rejects the status-column version explicitly: roughly fifty queries select live facts by `invalidated_at IS NULL`, so a forgotten predicate would put an unconfirmed fact on the graph, while a forgotten `UNION` only makes the queue invisible — *"failing in the direction where the mistake is visible"*. The same judgement was made once before for derived facts, after a first attempt with a flag on `facts` let the low-confidence review queue offer deductions for confirmation and let the temporal engine close a human assertion with a machine conclusion. Beside the states sits a `confidence` float that gates automatic interval closing and fills the low-confidence queue and filters no retrieval result at all — with a comment saying a person's verdict is not expressed as a number, it goes in the ledger.

**[GrayMatter](../../systems/graymatter/) declares the vocabulary and wires nothing to it.** Its confidence field holds `verified`, `inferred` or `unverified`, validated at the write path and rejected otherwise — the shape this page asks for, including a state that should withhold a memory from being treated as true. Every reader displays it: the explain receipt copies it, the TUI prints it, the note exporter writes it into frontmatter. It appears in no ranking, no filter and no consolidation decision, and the field's own comment concedes *"it never affects ranking, decay or pruning."* Its only producer sits on the Go library interface and on no MCP tool or CLI command, so an agent cannot mark its own inference unverified even for display. The result is a store of claims wearing the vocabulary of a store of beliefs.

**[Membrane](../../systems/membrane/) has the enum and not the predicate, which is the failure this page exists to name.** Its revision status is `active · contested · retracted`, declared with per-value doc comments citing the specification, and four code paths write it: contest, retract, supersede and a semantic re-activation. A search for reads of that field at the tree root returns those writes, one erasure in the audit path and the copy into the gRPC response — no filter and no ranking term, so a retracted record comes back labelled `retracted` and only a caller who reads the label knows. What retrieval sees instead is the salience of zero that retraction and merge set at the same moment, and that only excludes anything when the caller passes a positive minimum, which both SDKs default to zero and the project's own lifecycle eval raises so its retraction scenario passes. Contest sets the state and leaves salience alone, so the one status that means *withhold this pending resolution* changes nothing about what retrieval returns. The repair is a status predicate on the root query and on graph-neighbour hydration, which applies no salience floor at all, so a superseded record can return beside its replacement even under a positive minimum.

[aios (rexleimo)](../../systems/rexleimo-aios/) earns the filtering half and seals the transition. Its `claimStatus` is decided inside the append from the writer's runtime identity, a shared write without a publish capability lands `candidate`, and every default memo read drops candidates. But `authorize` denies promote, reject and expire unconditionally, so the state has an entry and no exit. The writers that pass no identity — the MCP and Pi write tools the model holds — land `verified` as `local-user`, which is the case this page's question about who may set the state exists to catch.

[AlphaOne ai-memory](../../systems/alphaonedev-ai-memory/) puts its one trust state on a lifecycle column built for work items, and earns the mark on the filter rather than the vocabulary. `quarantined` is system-only — refused as caller input and absent from every caller transition — and is set by federation receive on a relayed write whose author signature did not verify, when `AI_MEMORY_FED_QUARANTINE_UNATTRIBUTED` is on. Reads admit only an allow-list of five other states, so the row is stored but invisible until a signed copy of the same id verifies and a raw update returns it to `open`. Local writes never enter the state, and the knob defaults off.

[Attune AI](../../systems/attune-ai/) builds the states and then forbids using them. Curated memories resolve to `settled`, `check-before-acting` or `suspect` from a human verdict log, with `wrong` forcing a `tombstoned` basis and a substantive edit voiding a verification through a content digest. Its decision D1 — *"Nothing here may filter a memory out of a result on the basis of age"* — is applied to every recall surface, so a memory a person judged wrong is returned with the label `suspect · judged WRONG`. The rule is right about age and over-applied to an explicit rejection, which is the distinction the mark turns on.

**[Graft](../../systems/graft/) writes a doubt state and spends it nowhere.** `STALE` is set by `maintain resolve --action stale` in an audited transaction, and the skill offers it for a note the agent could not confirm. Every search arm selects `state IN (0,1)`, so it filters nothing; the query and hook outputs carry no state, so it labels nothing; and every maintenance scan selects `state = 0`, so it drops the note out of the one process that would revisit it. A test pins *"stale nodes stay searchable"*. `SUPERSEDED` and `RETIRED` do filter, and both mean replaced or removed rather than disbelieved, so the report withholds `trust_state`.

**[MuscleMemory](../../systems/musclememory/) keeps the states honest and lets the client supply the evidence that moves them.** A revision is `provisional`, `validated` or `flagged` and a procedure `provisional`, `active`, `flagged` or `retired`; search, plan composition and related-skill links all require `active`, `validated` and a person's approval (`packages/musclememory/retrieval.py:228-230`, `:409-410`, `planning.py:40-41`). `flagged` is terminal for a revision: no later success clears it (`service.py:895-905`). The transitions are driven by outcomes the caller reports, and the compiler stamps every revision *"Completion evidence is caller-attested"* (`compiler.py:212`). `retired` is terminal too: a revise of a retired procedure is refused (`service.py:510-513`), and retiring stores a fingerprint that refuses the same skill on any later learn. The hooks produce `flagged` in one case only, when a session was handed a skill and that skill's own test ran last and failed (`service.py:1232-1289`).

[Sol0mon](../../systems/sol0mon/) earns the mark on a verdict that never moves. A verifier model grades each disputed claim `RESOLVED`, `UNRESOLVED` or `EQUIVALENT`, an unknown value is clamped to `UNRESOLVED`, and `decision_records`, the one reader every renderer and the build specification go through, admits only resolved claims, so only those reach the coding agent as immutable constraints (`decision_model.py:496-514`, `answer_loader.py:32-72`). Nothing changes a stored verdict. A governance ruling on a claim the verifier left open is recorded beside it and never moves it between buckets, and the follow-up path tracks belief as membership in a JSON list rather than as a status.

**[OmniMem](../../systems/omnimem/) puts belief on its own column beside a visibility lifecycle.** `state` is active, deprioritised, archived or deleted; `trust` is `candidate`, `accepted`, `disputed`, `superseded` or `rejected`, a generated column whose default makes an extracted fact a candidate (`crates/omnimem-store/src/schema.rs:18-25`). Every recall search excludes `rejected` in SQL, a superseded memory appears only inside its winner's hit, and the briefing and the skill compiler take only `accepted` (`crates/omnimem-engine/src/recall.rs:725-783`, `skills.rs:155-162`). Only a person confirms a candidate, through the settings window or the CLI, and only a model-confirmed contradiction disputes; a heuristic link disputes nothing. The weights on `candidate` and `disputed` reorder and never filter, and the graveyard behind its recall warnings and pre-tool-use hook ignores trust altogether.

**[obsidian-second-brain](../../systems/obsidian-second-brain/) has a status vocabulary and spends every value of it as a weight.** Ten values, `superseded` and `rejected` among them, multiply a note's search score by 0.6 in the cached scan and again in the post-fusion rerank, and a `supersedes:` link from another candidate does the same (`integrations/obsidian-mcp-server/vault_ops.py:127-139`, `:158-193`, `:445-452`). The update tool tells the model that setting one fades the note in all future search. No search read excludes a note on status, so the one strong match for a query is returned first whatever its status says. Crew's lesson status gates a copy into a rules file and is not filtered on read.

[Willder](../../systems/willder/) computes a five-value status and stores none
of it. `claimStatusOf` returns *verified* only for a person's own record; an
agent's claim is *proposed* until the capture of its own session, in the
claim's scope and written after it, shows a test run, and then *untested*,
*failing* or *tested*, the last only when the run passed on files the claim
names and the session did not edit the tests it passed on
(`services/memory/claim-status.ts:107-136`). The task-start block orders and
labels by it, so an untested plan is read after the cause that says where to
look. The status is a function of the change event's writer and of stored
captures, evaluated per read, and no query can select by it. It is the
evidence-derived ladder this page argues for, without the field, so no
`trust_state` mark follows from it.

[Bolt PCHIE](../../systems/bolt-pchie/) stores the state inside the hash and so cannot move it. Each row of its plan file carries `Unverified`, `SimVerified`, `HumanVerified` or `Refuted`, the reader returns nothing below a floor set by a flag, and a committed test stores all four kinds and asserts which keys miss. The state is part of the body each row's SHA-256 covers, so promotion in place would break the chain, and the lookup returns on the first row for a situation, so a `Refuted` row appended later never takes effect. The one writer outside test fixtures stamps `SimVerified` after a simulator walk reached the exit. A filter with a policy floor, and no transitions: the working correction is deleting the file.

[Rakho](../../systems/rakho/) has two states and one transition, driven by deletion. After `forget` removes rows, every remaining row whose metadata `derived_from` names a deleted id is set to `orphaned`, and the recall query excludes orphaned rows (`src/rakho/storage.py:286-290`, `:437-456`). The state answers one question, whether a note's source is gone. Its trigger is a metadata key that no example or document names, the orphaned text stays readable through `audit`, and nothing returns a row to `trusted`.

[ARTEX](../../systems/artex/) derives the state from evidence that can be withdrawn. A lesson built from a triaged finding holds one evidence row per finding or retest. When a person changes the finding's disposition, the transaction that writes the verdict runs the extraction: that finding's rows on lessons of the opposite kind are marked `withdrawn_at`, a lesson with no live row is set to `retired`, and the selection query excludes retired rows (`db/notification.go:504-521`, `db/lessons.go:339-419`, `:450`); a committed test walks confirmed, false positive, confirmed and fails if the retired lesson is selected. A restored support is a new row, so a retired lesson names what it rested on and when each support was lost; `adopted`, the third value, has no writer. The verdict on the finding itself is a second state: `prove_goal` refuses a finding marked `false_positive`, `duplicate` or `ignored`, and writing one of those statuses sets a goal the finding had proved back to `open` unless another valid proof remains (`agent/tools.go:1745-1750`, `db/notification.go:586-620`). A fact carries a third, computed by the server from the intent's recorded tool results or operator messages: `unverified` is refused as proof (`agent/tools.go:2085-2130`).

**[LUCID](../../systems/lucid/) builds the decorrelated verifier this page's Tradeoffs ask for, and spends it as a label.** Its answer-free score reads the episode's own execution — an error, a timeout, two runs that disagree, an empty or all-NULL result, or a literal absent from the question — and makes no model call, so its error cannot echo the self-grader's (`bird_agent/answer_free.py:62-78`). The `lucid` arm combines it with the self-grade by `min`, so it can only demote (`bird_agent/memory.py:44-51`). The demoted episode is still retrieved and shown to the planner as a negative example (`bird_agent/planner.py:38-54`), and both values are floats fixed at write time, so there is no state and no later transition. The paper, [arXiv:2608.00017](https://arxiv.org/abs/2608.00017), measures the theatre warning above: its parametric re-graders, a frontier model among them, recover little of what a retrieval-grounded verifier recovers on the same bank (its Table 4).

[LMC-5](../../systems/lmc-5/) has the withholding state and no transition out of it. Its consolidation and hippocampus passes write every observation with `status = 'review'`, which every SQLite recall arm excludes through one shared predicate (`src/lmc5/consolidation.py:195-207`, `src/lmc5/hippocampus.py:500-513`, `src/lmc5/store.py:263`). The patrol counts the rows waiting for review, and no command, function or SQL statement in the tree promotes, rejects or archives one. The only status change the code makes is `current` to `superseded` on a same-key write, so the field records which writer produced a row, and no `trust_state` mark follows from it.

**[Kenfold](../../systems/kenfold/) withholds `proposed` from every read and lets the writer choose whether to enter it.** Search, list, graph expansion and handoffs all filter `status = 'active'` (`internal/store/store.go:994`, `:1008`, `internal/store/graph.go:62`), and only the owner's CLI and loopback dashboard move a row out of `proposed`, so the withholding state holds. Entry is decided by `statusFor`, which proposes a memory only when its type is `preference` (`internal/mcpserver/handlers.go:714-721`), and the agent supplies the type: a statement about the user typed `semantic` is active on arrival, and a `remember` superseding an approved preference with another type retires it in the same transaction. The extractor's writes wait under the default policy whatever their type, which makes the agent's own path the open one.

**[Engram (macayu17)](../../systems/macayu17-engram/) withholds `pending` and `rejected` on every injection path and lets the agent's tools skip `pending` altogether.** `retrieve_memories`, which serves the proxy, `/memories/search`, the MCP search tool and the recall hook, filters `status = 'approved'`, and extraction writes only `pending` rows and proposals (`api/services/retrieval.py:74-78`, `api/services/extraction.py:144-171`). The seven MCP tools carry no status field. But `add_memory` writes through the route a person uses, whose default is `approved`, and `update_memory` rewrites an approved fact's content in place (`api/services/memories.py:32`, `mcp/src/client.ts:75-81`, `:121-133`). Where [Kenfold](../../systems/kenfold/)'s gate opens on a type the agent chooses, this one is closed to the extractor and open to the agent by construction.

[VeritasGraph](../../systems/veritasgraph/) puts the state machine on its vocabulary and resets it on every write. Glossary terms, types and predicates carry `proposed`, `certified` or `deprecated` under a `CHECK` constraint; term matching skips deprecated terms and governed mode needs a certified one in the question (`veritasgraph/ontology/__init__.py:197-210`, `veritasgraph/answerability.py:47`). Every upsert sets `status = 'proposed'` whatever the row held (`veritasgraph/ontology/__init__.py:253`, `:291`, `:324`), and the MCP `propose_term` tool is an upsert, so an agent can demote a certified term or return a deprecated one to matching. The facts themselves carry no status, and the only callers of the certify and deprecate writer sit in a route module that is gitignored and survives only as build output, so no `trust_state` mark follows.

[SGME](../../systems/sgme/) filters on both of its states and lets the agent move them. `status = 'rejected'` is excluded from the BM25, LIKE-fallback and vector arms, the injection query and the extraction pool, and a parse with no dimension stores the row with `needs_review = 1`, which injection and persona evidence skip (`sgme/data/memory_dao.py:797`, `:812-814`, `sgme/engine/l2_extract.py:186-196`). `review_approve`, `memory_reject`, `memory_unreject` and `review_auto_resolve` are MCP tools behind the ordinary agent key, and the DSH plugin registers them as model tools (`sgme/mcp_server.py:1065-1275`, `adapters/dsh/sgme-bridge/src/tools.ts:456-510`). Auto-resolve takes its age threshold from the caller. A pending row is also returned by search, so the gate governs what is pushed into a session and not what the model can look up.

[Attested Memory](../../systems/attested-memory/) lets only a memory's owner move it into `rejected`, on the owner's own evidence. The truth layer sums the stance and quality numbers submitted with a claim, and the market stores the result as `truth_status`; the catalogue SQL behind the REST catalogue and `memory.search@v1` appends `truth_status IN (...)` with every status but `rejected` as the default (`memory-market/src/memory_market/store.py:24-26`, `:374-376`). `truth=any` lifts it, an unknown status is a 422, and a read by id returns a rejected unit with its status (`memory-market/src/memory_market/app.py:292-312`). Only the owner may request verification (`:430-431`), so the state cannot hide another owner's unit, and nothing independent of the author moves it; the method names itself `submitted-evidence-weight-v1`.

[ContextDB (atomsai)](../../systems/contextdb-atomsai/) makes disagreement a state. A different value written into an occupied entity and attribute slot by an independent speaker, or by a lower-trust source over a first-party fact, sets `contested` on both rows and leaves both current (`contextdb/dynamics/trust.py:294-328`); `TrustPolicy.is_trusted` refuses a contested, unconfirmed row, and `recall_for_action` and the `VerifyBeforeAct` host gate keep only rows it passes (`contextdb/core/policy.py:77-102`, `contextdb/memory/factual.py:166-191`). `confirm` clears the contest and closes the rival. The withholding covers action and not recall, which returns every row with its flags, and both ends of the machine are reachable by the model: `source` and `confidence` are `remember` arguments, so a `user_stated` write at 0.7 or more is trusted on arrival, and `confirm` is an MCP tool (`contextdb/mcp.py:76-90`, `:429-433`).

[EcoDB](../../systems/ecodb/) has two layers of state and filters each in a different place. A save may mark older memories superseded with a kind of `total`, `parcial` or `nunca_valida`, which only the old memory's author or a person may set, and the server writes the mark (`api/memories.py:455-479`, `:591-607`). Search returns a superseded or expired memory with a warning and an unchanged score, by a decision its test records, and the injected context block drops the warning; only the decisions-in-force route and the consolidation prompt leave such rows out (`api/tests/test_search_vigencia.py:1-4`, `mcp/server.py:1080-1082`, `api/vigentes.py:51-114`, `api/cell_worker.py:1033-1065`). The clusters above them carry `candidate`, `active`, `rejected` and `superseded`, and every cluster read keeps `active` only; the owner retires a cluster off the MCP surface, and the worker inserts every cluster `active`, so the `candidate` state has no producer (`sql/migrate_09_metacognition.sql:29-30`, `api/clusters.py:1011-1041`, `api/cell_worker.py:1327`).

[Entroly](../../systems/entroly/) filters on its state where the reader is Python and loses it where the reader is Rust. A belief compiled from code carries a status, which a changed source file rewrites to `stale` through the workspace listener and `refresh_beliefs`, and a belief whose every source is gone becomes `ungrounded` at confidence 0.0 (`entroly/vault.py:945-1021`, `:1109-1236`). The task dream that `optimize_context` builds skips `stale` and anything under 0.5, and the opt-in coupling projection does the same at 0.6 (`entroly/task_dream.py:608-640`, `entroly/coupling.py:168-183`). The Rust bridge that attaches belief bodies to code fragments, and can return one in place of the code, strips the frontmatter without parsing it (`entroly-core/src/lib.rs:4688-4788`). `verified` is a label the model gives through `vault_write_belief`, since no shipped producer writes the `confirmed` verification that would promote one.

[Eidetic](../../systems/eidetic/) derives a status from declarations and spends it only as rank. `status` is an explicit frontmatter value or `superseded` when another card's qualifying `supersedes:` names this one, recomputed on every reindex with the author's own value kept in a separate column (`bin/index_impl.py:670-686`, `:1207-1326`). Every serving read multiplies it in, 0.35 for superseded and 0.25 for archived, and caps the hit's confidence label at medium, which is never low enough to suppress a result (`bin/search_impl.py:21-31`, `:556-564`). The comment on the dark confidence fold states the intent: *"a card is never made unretrievable by the lifecycle"* (`bin/confidence.py:15`). No `trust_state` mark follows.

[Keepfold](../../systems/keepfold/) puts the state on authorship and lets the model reach the top of it. Each claim write stamps a server-computed tier on its change event, `agent` for an unasked line, `exposed` after the chat read outside text, `confirmed` with how the yes arrived, and the latest event per claim decides (`src/keepfold/claims.py:507-576`, `src/keepfold/mcp_server.py:3471-3481`). An `agent`, `exposed` or relayed line is served `(ask)`, never pinned or said as the person, and held from every app but its writer (`src/keepfold/prime.py:180-239`). A yes in a reflect session promotes a guess to `confirmed`, and the mode is an argument of `keepfold_start`, so the writing model can start the reflect and log the yes itself (`mcp_server.py:2465-2481`, `:974-986`). A line with no event folds to `typed`, the person's own.

[OpenJarvis](../../systems/openjarvis/) makes the state a quarantine and lets the detector overrule the reviewer. An extracted fact whose text matches an injection pattern is stored `untrusted`; the loader and the prompt builder both filter on it, an unknown value is withheld, and a later clean extraction of the same text never promotes it (`src/openjarvis/memory/store.py:79-90`, `:307-337`, `src/openjarvis/tools/storage/context.py:33-61`). Promotion to `trusted` is a CLI command that checks the text the person was shown. The same `add` then treats a flagged duplicate of a `trusted` row as a new hostile derivation and sets `untrusted` again, and the detector is deterministic, so the person's ruling lasts until the subject comes up. **A downgrade rule needs a case that starts from the reviewed state.** The tier is also read on documents, where nothing in the tree writes it.

[WaveMind](../../systems/wavemind/) carries two state machines in one repository and shows which half decides the mark. Brain's claim status is derived, never written: `propose_claims` stamps `_review=none`, the owner's decision is the only input, and `_reconcile` recomputes `proposed`, `active`, `conflicted`, `superseded` or `revoked` for every record on every write (`wavemind/brain/reconcile.py:710-882`, `:463-622`). The experience runtime has the same shape, `shadow` to `canary` to `active` on validation counts, but the validation's source and verifier are request fields, and an HTTP writer can ingest a record as `active` directly (`wavemind/experience_runtime.py:137-158`, `wavemind/memory_firewall.py:206-237`). **The states are the same; the writer of the transition is what differs.**

[Infinity Context](../../systems/infinity-context/) filters on its lifecycle in two places and lets a queued candidate past both. A fact is `active`, `disputed`, `superseded` or `deleted`; `memory_fact_selection_conditions` puts the allowed set in SQL and `FactEligibilityPolicy` checks it again over every candidate Qdrant or Graphiti returns, so current context sees only `active` (`packages/infinity_context_adapters/infinity_context_adapters/postgres/fact_selection_conditions.py:34-75`, `packages/infinity_context_core/infinity_context_core/features/memory_facts/domain/selection.py:84-140`). `disputed` is produced by a dispute decision on both sides of a conflict and has no transition back to `active`. Beside the filter, up to five pending suggestions whose target is a fact already in context are added to the default context as labelled "Pending review" items (`packages/infinity_context_core/infinity_context_core/application/use_cases/build_context_source_selection.py:903-942`). **A state that withholds a fact should withhold the unreviewed replacement too, or say in the test that it does not.**

[MemForge](../../systems/memforge/) earns the state on usage and keeps it through a rewrite. A warm memory is `provisional` until the sleep cycle sees at least three corroborations and positive retrievals on two distinct days, then `established`; it drops back when stale and unread for 30 days (`src/sleep-cycle.ts:1766-1815`). The same cycle has a model rewrite flagged rows in place and does not touch the status (`:923-933`), so the evidence was for text the row no longer holds. The filter is a query option no default sets, `contested` comes only from a conflict table nothing fills, and `deprecated` has no writer. **Reset the state when the content changes.**

[xopc](../../systems/xopc/) lets one unconfirmed state into the prompt on purpose, and labels it. An assertion is `candidate`, `active`, `needs_review`, `conflicted`, `stale`, `archived` or `rejected`; the context builder reads only active and candidate, and `canUseAssertion` admits a candidate only as a working assumption — observed or inferred, confidence 0.7 or above, normal sensitivity, low or medium consequence — rendered under a heading that forbids acting on it and sorted after confirmed context (`src/user-model/usage-policy.ts:9-61`, `src/agent/context/execution-context.ts:178-291`). The weak edge is the transition, not the filter: `user_context_update` on the agent's own tool surface moves a candidate to `active` with authority `user_explicit` when its quote is a substring of the pending user message (`src/agent/tools/user-context-tool.ts:148-155`, `:207-212`).

[Curion](../../systems/curion/) shipped the readers before the writer. `state` holds `active`, `superseded` or `invalidated`, and all three active-list queries filter on it (`src/storage/storage.ts:274-291`, `:695`, `:821`, `:977`), so the consumer exists. The only writer is the insert, with `active`; the type's comment says the MVP writes nothing else. Supersession writes a `supersededBy` pointer into the relationship JSON instead, which demotes a row only when its replacement is also a candidate, and a test asserts the old row stays active (`tests/supersession-wiring.test.ts:145`). **A filter with no producer reads as a lifecycle and is a constant.**

[Mergen OS](../../systems/mergen-os/) assigns the withholding state at birth. When a write's key is held by a user-confirmed row and the writer is neither the user nor confirming, `ContextGateway.write` inserts the new row as `stale` rather than superseding or discarding it (`services/core/contextual-mind/context-gateway.js:19-23`), and `retrieve` reads `active` only (`memory-retriever.js:47-51`). The model's dissent is on record, never in a prompt. The same `stale` also means "retention expired" and "unused for 120 days", so one value carries a belief and two lifecycles, and nothing moves any of them back: confirming a stale row sets `user_confirmed` and leaves the status alone (`context-gateway.js:33-37`).

[Pseudolife-MCP](../../systems/pseudolife-mcp/) assigns it by provenance tier and lets the caller name the tier. A fact write parks as `contested` when a dream claim meets a user- or action-backed value, an assistant claim meets any other, or the writer's tier ranks below the current one; `CortexStore::search` and BM25 fusion skip every non-current row, and a served fact carries `contested: true` with the contender's value (`rust/daemon/src/stores/cortex_write.rs:866-906`, `rust/daemon/src/stores/cortex.rs:544-569`). The tier is `memory_fact_set`'s `origin` argument, and `memory_fact_resolve`, which promotes a contender with `user` support, is a core-tier agent tool (`rust/daemon/src/fact_set.rs:138-148`, `rust/daemon/src/fact_resolve.rs:18-19`). The project's threat model says so itself: the tiers *"do not establish who actually spoke"* (`SECURITY.md:159-160`).

[Knowledge Compiler](../../systems/knowledge-compiler/) derives its tier from fields the writer supplies. `derive_trust_tier` returns `human-reviewed` when any `verified` entry newer than `generated.at` has a `by` beginning `human:`, `machine-confirmed` for any other actor, and `unverified` otherwise, so rewriting a note retires its old reviews without anyone editing them (`scripts/okf.py:2774-2807`). The input is the note's own frontmatter. The server's `kc_write_note` and its Gemini compile worker store model output without removing `verified` (`deploy/cloudrun-mcp/mcp_server.py:1194-1244`, `deploy/cloudrun-mcp/compiler_worker.py:563-573`), and the CLI's `--approve-human` defaults its actor to `$USER` (`scripts/vault_lint.py:700-731`). The tier then decides nothing: search prints it, and the only status read on the path multiplies a retired note's score by 0.4 (`scripts/vault_query.py:601-603`, `:875`). **A state derived from the producer's own fields is the producer's claim.**

[tsubasa](../../systems/tsubasa/) has the states and spends them as labels. Events carry `trust` of `high`, `normal` or `low` and a `disputed` flag, set when a low-trust event tries to supersede an entity and is refused (`src/tsubasa/graph/reconcile.py:36-56`). The entity side of that comparison is a stub, `_entity_trust` returning `"normal"` for every entity (`:62-65`), so only a `low` event is ever disputed and a `normal` one supersedes an ADR ingested at `high`. Every read prints `[DISPUTED]`, `[trust=low — doc-derived, verify in code]` or `[SUPERSEDED by …]` beside a row that stays in the result (`src/tsubasa/graph/query.py:340-341`, `:385-387`), and the recall skill asks the model to repeat the label. Nothing in the tree filters on either field.

[Hermeneutic](../../systems/hermeneutic/) gives both kinds of lesson the same withholding state and one signed way out of it. `learn` stores the user's correction or a host's interpretation as `candidate`, which `recall_lessons` skips, and `confirm` sets `active` only after an OpenSSH signature over the record and the store's digest verifies against a reviewer list (`src/hermeneutic/lessons.py:379`, `:427`, `:554-573`, `:576-588`). The filter is tested against the same query before and after a signed confirmation (`tests/test_lessons.py:74-90`). The state is also recomputed at load: an `active` row whose value was revoked reads as `revoked`, and one whose source correction was clipped reads as `candidate` (`lessons.py:238-244`). Status is outside the content id and no signature is stored, so a complete record hand-set to `active` is believed. **The transition is verified and the resulting state is not.**

[Jarvis](../../systems/sunnyhuihui-jarvis/) stores one state and derives four more on every read. `status: needs-review` holds agent suggestions and hand-written files without frontmatter out of every agent tool and every answer (`jarvis/memory.py:21-26`, `jarvis/mcp_server.py:98-103`). An active note is then `muted`, `future`, `due` after a per-type interval, or `conflict` when another ready note in its scope disagrees, and only `ready` reaches `recall_context` and answers (`jarvis/memory.py:39-95`). A person's verification is keyed on a hash of the text and date, so an edit anywhere voids it (`:34-36`). The derived states do not reach `find_notes` or `read_note`, which return a conflicted note with no state attached.

[Hippocampus](../../systems/marcelinollima-hippocampus/) has four statuses and writes down why none of them filters. `resolved` and `superseded` scale a hit's fused score by 0.8 and 0.6 under the comment *"A tie-breaker, not a hard filter"*, and the injected block labels them (`src/hippocampus/search.py:10-12`, `:118-122`). The design notes give the reason, that an old fix must stay findable for "did we ever see this error?" (`docs/design.md:55-59`). `pending` is a to-do read only by the pending list and the reviewer, and any writer, the agent included, sets any status (`src/hippocampus/store.py:332-338`). **A reason to keep history findable is a reason for a history query, not for ranking a corrected fact beside the current one.**

[Junto Memory](../../systems/junto-memory/) keeps the state on its own axis and lets a name hold the pen. `verification` is `unreviewed`, `verified` or `rejected`, separate from a lifecycle `status`; a rejection needs a reason, writes a `verification_events` row, and drops the doc from `memory_query` and `/recall` (`src/shared_memory/tools/lifecycle.py:335-430`, `src/shared_memory/tools/query.py:398-406`, `src/shared_memory/__main__.py:203`). The gate admits a user, admin or owner key, or `caller != "librarian"` fails, and `caller` is the instance name the session chose at start (`src/shared_memory/tools/lifecycle.py:378`). The session-start learning titles and `memory_search_global` read neither the field nor, at session start, the status (`src/shared_memory/tools/sessions.py:813-834`, `src/shared_memory/tools/search.py:47`). **A reserved identity is a credential only when something issues it.**

[Continuity Plane](../../systems/continuity-plane/) filters on the state and leaves the transition to whoever holds the verb. A controller memory record is written `candidate`, and `records`, which the controller start packet calls, drops candidates and revoked rows (`continuity_plane/controller_memory.py:129`, `:180-216`). `decide` moves a record to `approved` with the current revision and a reason, and records the literal `operator-declared` and no actor (`:151-177`). The verb sits in the same operation table as the write, refused on MCP until one environment variable is set and open on the CLI (`continuity_plane/planning_api.py:13-28`, `:1355-1374`). Copies exported to the repository are injected with no state read at all (`continuity_plane/controller_session.py:13-50`).

[Soup.net](../../systems/soupnet/) assigns the withholding state from the credential. A recipe's `draft_state` is `NULL`, `unverified`, `verified`, `rejected` or `not_chosen`; `publishedTrace` admits only `NULL` and `verified`, and a viewer's result sets add their own live unverified drafts, labelled, while shared surfaces add none (`apps/backend/src/authz/draft-sql.ts:127-143`). A key minted with deposit level `drafts` stores every deposit as `unverified` whatever the call says, and `keyMayVerifyDrafts` refuses it before lookup (`apps/backend/src/services/trace.service.ts:715-717`, `apps/backend/src/authz/roles.ts:160-178`). The withholding is from collaborators only: the person's own agents rank an unverified draft as if published. **Decide the state from who is writing, not from what the writer asks for.**

[jevmem](../../systems/jevmem/) derives a second state from a ledger and lets the writer stamp it. A line in the committed `JEVMEM.md` is verified only when the local, gitignored `.jevmem/provenance.jsonl` holds its id with a hash of its exact text, so a merge or a hand edit is unverified and withheld from recall, MCP and the guard until a model gate clears it (`src/provenance.ts:30-44`, `:116-118`, `src/guard.ts:177-198`). The lifecycle filter is the line's kind, superseded or retired, applied by one `isLive` predicate (`src/store.ts:63`). The hook and MCP `add_memory` record their own writes as verified (`src/hook.ts:507`, `src/gate.ts:77`), so the state answers where a line came from, not whether anyone checked it.

[Previously](../../systems/previously-lab-agent/) keeps its states as sections of one Markdown document and gives the clock to the code. A guess under `# Hypotheses` carries a `[proposed {sliceId}]` marker that `add_hypothesis` stamps from the current slice, with no schema field for the model to set, and `retireExpiredHypotheses` deletes it once four newer slices exist, even on a run where the agent proposes nothing (`src/lib/evolution/direction-agent.ts:113-145`, `:395-432`, `src/app/api/evolution/run-card-evolution.ts:213-240`). The fitness analyzer scores turns against `# Portrait` alone, and a test asserts the pool stays out (`src/app/api/chat/steps.ts:826-841`); the main prompt shows the pool under an UNVERIFIED heading. Refutation and retirement delete the line, so a guess can return with a fresh clock, and `add_portrait` reaches the confirmed state with one ref and no pool stage. **A clock the model cannot set still needs a record of what ran out on it.**

[OhMyAgent](../../systems/ohmyagent/) puts the state on a new table because the old one had too many readers. Notes are `draft`, `active` or `archived`; every capture writes `draft`, and both model read paths pass `status: 'active'` as a constant, `notes_search` and the back-reference injector alike (`src/tools/builtins/notes/notes-search-tool.ts:135-142`, `src/agent/agent-factory.ts:670-691`). The memories table beside it was refused the state in writing: *"a seventh state would have to be honoured by every one of them or it would silently leak into prompts"* (`src/app/webui/memory-routes.ts:696-700`). So memories stay live at commit, and a judged contradiction sets a `judge_dispute` flag no reader consults (`src/memory/memory-merge.ts:87-95`). **When a state cannot reach every reader of a table, give it a table whose readers you can count.**

[Agora KB](../../systems/agora-kb/) honours its withholding state in one consumer. `MARK_CONTESTED` sets `status: contested`, and the gold standing-context pack admits only `active` notes (`src/agora_kb/curator/apply.py:1841-1850`, `src/agora_kb/core/gold.py:610-655`). `kb_query` scores `contested` the same as `stub` or no status, and its hits carry no status field (`src/agora_kb/core/wiki.py:1612-1624`, `:735-747`). No curator op moves a note out of `contested`, and a merge's declared status is validated and then never applied.

[nautilus-compass](../../systems/nautilus-compass/) keeps its withholding state on disk and puts the check in each reader separately. A `distill-` card is published `unreviewed_j1_only` without a review receipt and `source_reviewed_scoped` only with one bound by SHA-256 to the source, the summary, the anchors and the card it replaces (`tools/distill_pilot/publish_to_memory.py:56-96`, `:125`, `:150-170`). The local daemon and the prompt hook both drop unreviewed distill cards from the recall index while the files stay (`daemon.py:1037-1050`, `recall.py:1566-1584`). The cloud daemon that serves the one-way-synced copy has no such predicate (`daemon_v33.py:992-1016`), and the receipt comes from two models rather than a person.


[KeenDreams Security Memory](../../systems/keendreams-security/) moves a fact from `proposed` to `trusted` only on a browser page the agent's token cannot reach. Every MCP write and model suggestion starts `proposed`, `CURRENT_AT` admits only trusted rows or rows superseded after the as-of time, and recall, `find_facts` and `get_entity` apply it by default (`worker/src/policy/trust.ts:11-18`, `worker/src/memory/factView.ts:16-17`). Confirm and reject need an Access-signed session with a reviewer role, and the nine MCP tools carry neither verb (`worker/src/web/review.ts:177-199`, `worker/tests/mcp-tools.test.ts:21-33`). `rejected` is a state on the row that nothing on the write path reads, so the same triple asserted again is a new `proposed` row (`worker/src/memory/facts.ts:126-138`). An admin rollback returns later decisions to `proposed` by clearing their decision times (`worker/src/memory/review.ts:95-107`).

[Meelin](../../systems/meelin/#2-mental-model) shows why the object carrying the state matters. An open proposal can become an accepted project instruction or a dismissed suggestion. The underlying decision remains a separate input to the same system prompt. To test the effect of dismissal, inspect the recalled notes as well as the managed guide.

## Tests to require

- Prove candidates cannot enter verified-only context.
- Exercise every allowed and forbidden state transition.
- Verify rejected records do not return through normal recall.
- Test that retrieval feedback changes usefulness signals, not truth automatically.
- Verify stale records can be revalidated without losing history.
- Test actor permissions for promotion, rejection, and override.

## Related patterns

- [Rejected-value tombstone](../rejected-value-tombstone/)
- [Evidence before belief](../evidence-before-belief/)
- [Governed write gateway](../governed-write-gateway/)
- [Decay and reinforcement](../decay-and-reinforcement/)
