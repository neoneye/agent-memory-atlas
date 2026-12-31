---
title: Rejected-Value Tombstone
eyebrow: Pattern · Correction
description: Preserve rejected values as negative memory so automatic extraction cannot silently reintroduce a known-wrong belief.
root: ../..
page_kind: pattern
stance: mixed
---

> **Reported:** a durable record keyed on the rejected *value* rather than on the
> row, and consulted on the write path, recurs across the corpus.
> PLACEHOLDER_PATTERN_TOMBSTONE_COUNT systems of PLACEHOLDER_TOTAL_COUNT carry the
> mark, and [the table below](#sorted-by-what-actually-stops-the-value) sorts the
> holders this page discusses by what actually stops the value. The idea's
> history runs from invention to independent arrival: Verel built it under
> adversarial pressure, RainBox adopted it from Verel, and the systems after them
> reached it by other routes — content-addressed ids, a regulation, ordinary
> plumbing in a write gate, a report that named its absence, a lookup that forgot
> to exclude the rejected row, a hardening against key rotation.
>
> **Argued:** the form that survives the red-team walk — a normalised value,
> scoped where the rejection is scoped, consulted on *every* automated write path
> including background ones. Holders stop short of it on normalisation, on scope
> or on reach, and the rest of this page is the argument for closing all three.
> There is a **vocabulary** for it:
> [arXiv:2605.26252](https://arxiv.org/abs/2605.26252) states it as a correctness
> condition — *no superseded value becomes current* — and proves that
> append-only storage cannot satisfy it, which is this page's argument in one line
> and from the database side. One vision paper with a prototype is not adoption,
> and no library provides the mechanism. The provenance is traced under *Seen in
> the atlas*.

## Intent

Remember not only what the system currently believes, but also which values were deliberately rejected. Use that negative knowledge during future writes.

### The name collides with two others, and the difference is the whole pattern

A reader arriving from distributed systems or from ordinary CRUD will recognise
the word and read the wrong thing, so it is worth separating three mechanisms
that share it:

| | Keyed on | Lifetime | Purpose |
| --- | --- | --- | --- |
| **Cassandra-style tombstone** | a row or cell | until compaction garbage-collects it | propagate a delete across replicas |
| **Soft delete** | a row, via `deleted_at` | usually forever, but invisible to queries | hide a row while keeping it recoverable |
| **Rejected-value tombstone** | the **value**, normalised | outlives the row it came from | refuse the value when something tries to write it *again* |

The first two are keyed on a **record** and exist to make a deletion take effect.
This one is keyed on the **content** and exists to make a deletion *stay* in
effect against a writer that has never seen the old row — a re-extraction from a
retained transcript, a sync from an unchanged upstream file, a model rediscovering
the claim in a later conversation. Deleting the row does not help there, because
the new write creates a different row saying the same wrong thing.

[Symphony](../../systems/symphony/) combines the first two mechanisms. Its
`workspace_memory_sync_merge_tombstones_and_resurrection` test requires two
replicas to miss the deleted `ports` key, then accepts a later write of `9090`.
The local upsert clears `deleted_at` without comparing the incoming value to
the deleted one (`crates/symphony-core/src/store/skills.rs:165-171`, `:956-1011`).

If a better name exists, this atlas has not found it, and the term is used here
with that collision acknowledged rather than hidden. What matters is the key, not
the word.

**A third collision is inside the corpus rather than outside it.**
[PLUR1BUS](../../systems/plur1bus/) uses the word for both kinds in one system.
`tombstoned` is one of nine record statuses, reachable by an authorized human
command, and a record in that state scores `-Infinity` and never reaches recall —
a soft delete keyed on the record. Beside it, `/forget` writes a SHA-256
fingerprint of the NFKC-normalised text, never the plaintext, to an append-only
registry, and the store's own `store`, `storeBatch` and `update` methods check
it before writing, so the forgotten sentence is refused on whichever path
captures it again. Only the second is this pattern. The word alone does not say which one a
system has, which is the reason this table exists.

## The problem

Deleting or superseding a wrong memory removes it from normal recall, but it does not stop the same value from returning. A later conversation, stale document, model extraction, or synchronization pass can rediscover the old claim and create it as if it were new.

This is memory laundering: history that the system already judged wrong re-enters through a different write path.

## The pattern

Store a durable tombstone keyed by the semantic identity of the rejected value:

```text
scope + subject + predicate + normalized value
```

The tombstone records why, when, and by whom the value was rejected, plus the claim or evidence that triggered the decision. Normal retrieval suppresses it. Every automated write checks it before activation.

```mermaid
%% caption: the tombstone is keyed on the normalized value and consulted before dedupe, so a rejected value is blocked at the next extraction rather than re-asserted
flowchart TD
    A["Candidate value"] --> B["Normalize key and value"]
    B --> C{"Rejected tombstone exists?"}
    C -- "No" --> D["Run dedupe and conflict policy"]
    C -- "Yes" --> E["Block, quarantine, or require review"]
    F["Human rejection or correction"] --> G["Write tombstone"]
    G --> H["Reject or supersede active claim"]
    H --> C
```

## Why it works

A tombstone changes correction from a point-in-time mutation into a durable constraint. It prevents repeat failures across extraction runs and preserves enough history to explain why a write was refused.

It is stronger than a soft-delete flag on the old claim because the check is value-oriented. The new proposal may have a different record ID or arrive from a different source.

## Tradeoffs

- Normalization mistakes can block a legitimately different value.
- Truth can change; some tombstones need expiry or explicit reactivation.
- Scope matters. A rejection in one project or user context may not apply globally.
- The tombstone itself can contain sensitive data and must follow deletion policy.
- Model writes should normally be blocked, while a trusted human correction may be allowed to override with an auditable action.

Do not use tombstones as the sole conflict model. A new competing value may deserve a candidate state rather than immediate rejection.

## Cost to adopt

**Build:** a normalized form for values so "Berlin" and "berlin" hash the same;
a tombstone table keyed on (subject, predicate, normalized value, scope); a check
on the write path of every ingestion route, including background ones.

**Forces elsewhere:** every extractor and background job must consult the check,
so a system with several write paths pays this per path. Normalization is where
the real work is — too strict and the tombstone never fires, too loose and it
blocks legitimate updates.

**Ongoing:** tombstones accumulate and need their own retention policy, and a
user who changes their mind needs a way to lift one.

**Skip it if** nothing re-derives memory automatically. A store written only by
explicit user action cannot resurrect a value on its own, and supersession is
enough.

## Seen in the atlas

### Read these first

- [Memory Compiler](../../systems/memory-compiler/) — the cheapest complete instance, and the one that shows where the cost actually lands.
- [Noosphere](../../systems/noosphere/) — the form this page argues for, keyed by an HMAC and checked under every retained key version, so rotating the secret cannot readmit a refused value.
- [Argos](../../systems/argos/) — two value-keyed records, both checked on both write paths.
- [MemoryOps AI](../../systems/memoryops-ai/) — a near-miss, and the argument that the expensive half of the pattern is not the hard half.

### Every instance

[Hippo](../../systems/hippo-memory/) makes the order of writes explicit. `hippo reject --value` commits the tenant's digest before scanning for live and dormant copies. If the scan stops, the next matching write is blocked but an old copy may remain. Retrying the rejection runs cleanup again. `hippo quarantine reject` decides one queued item and leaves the digest list alone.

[Mirabase](../../systems/mirabase/) checks two kinds of fingerprints at the commit of a distillation. A rejected statement can block the same statement elsewhere in the Space. A quote blocks another reading of that quote within its entry. Its concurrency fixture pauses extraction, rejects the candidate, then requires an unrelated statement to survive the resumed write.

**PLACEHOLDER_PATTERN_TOMBSTONE_COUNT systems of PLACEHOLDER_TOTAL_COUNT in the atlas carry the mark.** The entries
below are the ones whose mechanism this page discusses.

[Verel](../../systems/verel/) uses rejected memory records as a correctness
mechanism and protects rejected states from ordinary pruning.
[RainBox](../../systems/rainbox/) stores `MemoryRejectedValue` rows when claims
are rejected or superseded, and model writes check them before asserting.
[Daimon](../../systems/daimon/) arrived at it independently and refuses at the
checkpoint write, discussed below.
[Provem](../../systems/provem/) arrives at it from regulation rather than from a
failure, discussed below.
[memsem](../../systems/memsem/) refuses the write like Verel, RainBox and Daimon,
where Provem stores it quarantined, and arms the mechanism only on a
candidate review — discussed below.
[Perseus Vault](../../systems/perseus-vault/) refuses a value by its digest
without storing it — discussed below.
[Kibisis](../../systems/kibisis/) stores an exact and an NFKC-folded digest,
both keyed by an HMAC when the vault has a passphrase, checks them inside the
write transaction under any key in the scope, and deletes every existing copy
when it tombstones; its agent can also tombstone a value a person verified,
because the forget tool consults no review.
[PLUR1BUS](../../systems/plur1bus/) does the same with a SHA-256 fingerprint of
the normalised text, checked inside the store's write methods.
[Universal Memory Engine](../../systems/universal-memory-engine/) keeps a
suppression table the write gate consults at four points, discussed below.
[Noosphere](../../systems/noosphere/) keys its tombstone on an HMAC subject hash
and checks it across every retained key version, so rotating the key cannot
resurrect a revocation, at the price of a ninety-day expiry discussed below.
[Wenlan](../../systems/wenlan/) puts one on the *suggestion* layer rather than
the fact layer: a dismissed mind-map node keeps its row so its fingerprint stays
occupied, and every insert is `ON CONFLICT … DO NOTHING`.
[breadcrumbs](../../systems/breadcrumbs/) keeps a JSON file of rejected values
that the fact setter raises on and a TSV of retired desk answers that its CI
check fails on, in a repository that also argues, correctly, against applying
the same mechanism to its conclusions ledger. Its commit describes the
mechanism as closing *"the two remaining code-shaped gaps from the Agent Memory
Atlas round-2 evaluation"*. Discussed at length below.
[Memora](../../systems/memora/), [memoir](../../systems/memoir-cli/) and
[Scope Recall](../../systems/scope-recall-hermes/) are discussed below with the
systems they are most easily confused with.

**Where it came from: an adversary, not a designer.** Verel's git history dates
the mechanism to 28 June 2026, inside a numbered red-team sequence, and the
commit that introduces it describes the attack it closes:

> "rejection wasn't durable across supersede-then-restate: reject *paris* →
> supersede with *london* (rebuilds CANDIDATE, erasing the verdict) → restate
> *paris* + attest → VERIFIED. `write()` now carries a durable `rejected_values`
> set forward across supersessions, and the gate refuses to promote any value
> that was ever rejected for that key."

Nobody set out to build negative memory. A red team walked a rejected value back
to verified in three steps, and the tombstone is what the fix turned into.

The next three rounds are the more useful part, because each one defeated the
previous fix — and they map onto the tradeoffs listed above:

| Round | What got past the tombstone | The fix |
| --- | --- | --- |
| 8 | TTL pruning deleted the tombstone, "reopened the supersede-then-restate launder after ~90 idle days" | `REJECTED` made prune-exempt, like `VERIFIED` |
| 9 | NFKC divergence — the gate compared `fact.text.strip().lower()`, so unicode look-alikes slipped through | NFKC-canonical rejection |
| 12 | key collisions and an unbounded ledger | injective `make_key`, bounded rejection ledger |

One detail about how it reached this atlas is worth keeping, because it is the
clearest argument for reading code rather than documentation. When the survey
that became this atlas read Verel, the mechanism was about half a day old and
**the README did not mention it once** — that file advertised "trust +
provenance, consolidation, and a held-out, attested promotion gate". The survey
found the tombstone in the source, along with `make_key()`, and
`canonical_text()` "shared by recall rendering and rejection comparison" — the
normalization seam round 9 had hardened hours earlier. A README-based survey
would have missed the atlas's most-quoted finding entirely.

Round 9 is empirical confirmation of the first tradeoff on this page.
Normalization really is where the work is, and it was found by attacking the
mechanism rather than by reasoning about it.

[Memori](../../systems/memori/) is the same seam reached from the opposite
direction, and it is worth reading as a warning about the *positive* case.
It builds a careful content-addressable key — implemented twice, in Rust and
Python, with a comment requiring the two to agree, and unit-tested for case and
punctuation insensitivity — and uses it to deduplicate facts rather than to
reject them. The normalization keeps ASCII alphanumerics only, so any fact
written in a non-Latin script reduces to the empty string and every such fact
hashes identically. Nobody attacked it; the tests simply never passed it a
non-ASCII string. Whatever a content key is *for* — deduplication here, refusal
in Verel — normalization is the part that decides whether it works, and it is the
part that looks finished long before it is. Round 8 is the same for the fourth:
a tombstone that expires is not a tombstone.

**Verel and RainBox are not independent inventions.** RainBox's git history
dates its tombstone to 29 June 2026, the same day as the comparative survey that
later became this atlas — a survey whose RainBox report stated plainly that "it
does not implement Verel-style rejected-value tombstones", and whose
recommendations listed "keep rejected tombstones". So the idea's first two
appearances are one invention and one adoption, by the person who ran the
survey, and the way it first spread was somebody reading another project's
source. The arrivals that followed came by other routes, and they are what makes
this a recurring mechanism rather than one project's idea: Daimon through
a canonical content key, Provem through a regulation, Universal Memory Engine as
ordinary plumbing in its write gate.

**Daimon is an independent arrival, and it lands on the strong form.**
[Daimon](../../systems/daimon/)'s `daimon forget` deletes the item from the live
checkpoint and appends a `forgotten:<content-hash>` event to an append-only
log, keyed on the canonical *value* and not on a row. There is no evidence the
author had read Verel or RainBox; the mechanism came out of the project's own
deletion-durability issue rather than from a red-team finding.

*It refuses at the write.* `store.write_checkpoint` runs every checkpoint
through `policy.admit_checkpoint`, whose `drop_forgotten` removes any item whose
canonical text hashes into the forgotten set before the item is stamped, signed
or indexed. The docstring names the alternative it replaced: *"not
merely a render-time withhold, which leaves the value sitting on disk"*. A
committed test asserts the re-extracted sentence is absent from the checkpoint
file itself, beside a never-forgotten twin that must be present. The read side
repeats the check — withheld from the briefing, not carried, never written to
the index on rebuild — and the supersede-candidate emitter skips values already in
the ledger. An events ledger the write cannot read refuses the admission instead of
admitting through an empty set. And a reopen on the item cannot lift a forget,
because the forget also stands on a random key ref of its own; only `daimon
unforget`, at a terminal and with no agent channel, writes the lift.

**Daimon's key is canonical, not literal.** `normalize.canonical_text` folds NFKC,
strips invisible characters, collapses whitespace, casefolds and **translates
confusables**, and `content_key` truncates a digest under a docstring naming the
direction it fails in: *"a prefix collision over-blocks, the fail-safe direction
for a deletion guarantee"*. That is the round-9 lesson implemented, not missed.
What separates Daimon from Verel and RainBox is reach: its gate guards the
checkpoint write, and a reworded restatement produces a different key.

*And the same system runs a second negative store beside it, which is the
sharpest illustration on this page of what the tombstone property actually
buys.* Daimon's `refutations.jsonl` records an approach that **lost** — subject,
verdict, scope, cited evidence — keyed on `sha1(subject, scope)`, folded through
candidate, active and overturned, and activated only through a write channel the
process observed to be human. By every measure of care it is the more elaborate
of the two: adversarial tests, an authority model that cannot be spoofed by a
flag, a revision rule that demotes its own record. And it is **not** a tombstone
by this page's definition, because nothing consults it on any path a value
travels: `refute guard` is a command an agent chooses to run, and the skill text
shipped to hosts says a hit is *"advisory, not a command veto"*. The `forget`
ledger, which is far simpler, is the one wired into the fold that every read
crosses. Elaboration is not the property. Being on the path is.

**Provem arrived from a regulation, and its key is a token subset.**
[Provem](../../systems/provem/)'s `forget(term, scope)` deletes the matching
records, appends the term's **token set** to a per-tenant `erased_terms`
registry, and writes an erasure certificate into the audit log. A later write
whose tokens contain a registered set is stored quarantined with the reason
`erased_term_reingest`, and every recall computes a record's tokens and excludes
it with reason `"erased"` if any registered set is a subset.

Two things separate it from Verel, RainBox and Daimon. Its key is a *normalized token
subset* rather than an exact string or a canonicalised value, so a later record
that restates the erased term inside different surrounding text is still caught —
the round-9 lesson on this page, that normalization is where the work is, taken
further than Daimon's canonical key takes it, at the cost of a false-positive
surface nobody has measured. And it is **tenant-scoped**, so an erasure for one
customer cannot silently censor another — scope is part of the rejection's
identity, as it is in memsem's project key and Argos's user scope.

Its limitation is one Daimon does not share: it holds the write instead of
refusing it. A re-ingested erased value is stored as a quarantined record that
no recall serves, and the registry and the erasure certificate keep the erased
term itself in clear. For a system whose stated purpose is GDPR Article 17 that
is the sharper version of the same criticism — the regulation is about what you
hold, and this mechanism governs what you serve.

**memsem's tombstone is armed by a candidate review, and the review verb is an MCP tool the agent holds too.**
[memsem](../../systems/memsem/) parks an uncertain fact in a `memory_candidates`
table that no read path joins; rejecting it writes a row into
`memory_suppressions` keyed on the normalised subject, predicate, object and
project, and `blockedBySuppression()` is the first effective statement in
`add()`. A suppressed value is refused outright — no row written, no rival faded —
and `memory_add_many`, the tool the extraction sub-agent is instructed to call,
inherits the same check. Lifting it takes an explicit `memory_unsuppress`, which
is audited. The key is `trim().toLowerCase()`, which is the case-and-space class
rather than Verel's NFKC canonicalisation, and `expires_at` exists in the schema
with nothing writing it, so round 8's lesson — a tombstone that expires is not a
tombstone — is passed by omission rather than by decision.

**What it shows is that the check and the trigger are separable, and that
building the check is the easier half.** memsem's other correction path is
supersession by attenuation: a contradicting write multiplies its rival's
confidence by 0.6 and archives it below 0.25. That path writes no suppression.
Archiving a value because it lost an argument and rejecting a candidate on review
are two judgements about the same sentence, and only the second is
recorded as a rejection — so the write path a background extractor uses reaches
the store through the door with no lock on it. Measured against the project's own
milk/lactose example: an ordinary correction is archived at the third
re-assertion of the value it corrected, and a pinned correction, whose confidence
`fade()` never touches, stops being the top search result at the sixth.

That is this page's argument in one system. A discount on re-entry is paid off by
repetition; a check that refuses is not. memsem carries both mechanisms in the
same file, which makes the comparison unusually clean — and leaves the open
question of whether an automatic judgement should be allowed to write a tombstone
at all, or whether a rejection is by definition something a person does.
**Perseus Vault stores the digest and not the value, which answers a tradeoff on
this page rather than inheriting it.** [Perseus Vault](../../systems/perseus-vault/)'s
`rejected_value_tombstones` is keyed on `(workspace_hash, subject, predicate,
value_sha256)` and carries a reason, an evidence reference, an author id and an
optional expiry. The value is never written — only its SHA-256, over a form that
is JSON-canonicalised when it parses, whitespace-collapsed and lower-cased, so a
re-indented body, a re-ordered object and a case variant all land on the same
tombstone.

That directly addresses the *Tradeoffs* entry above — *"the tombstone itself can
contain sensitive data and must follow deletion policy"* — which is a real problem
for any holder that stores the value: a rejection record for a leaked secret is a
copy of the secret. A digest refuses the value without retaining it, and the project states
the property in those terms.

**And it closes the hole a digest leaves, which is the one this page has not had
an answer for.** A digest refuses the value it was written for. A consolidation
pass that summarises the rejected source writes a body with a different digest
and the check never fires — so a digest-keyed tombstone was defeatable by the
system's own maintenance loop. The fix shares one suppression
check between ordinary reads and maintenance scans, on the ground stated in the
code: *"a derived body is not safe merely because its own digest differs from a
rejected source body's digest."* Derived bodies carry source references in three
JSON fields, described as *"intentionally hash-free provenance references, not a
new authority mechanism"* — so suppression propagates without the tombstone ever
holding the rejected value. The walk is recursive with a cycle set and a depth
cap of eight, and it fails closed at both edges: hitting the cap suppresses, and
so does a source whose encrypted bytes cannot be authenticated, because *"serving
a derived record whose evidence cannot be checked would recreate the same
bypass."*

**This is a further property the strong form needs**, and unlike the others it
is not optional for any system that derives. If summaries, consolidations or
promotions write back into the same store, a value-keyed tombstone protects the
original and nothing downstream of it. The limit is honest and worth stating with
the mechanism: propagation reaches exactly as far as the provenance is declared,
so a derived writer that omits its source ids escapes.

Three further details. It **refuses at the write path** rather than filtering at
read, like Verel, RainBox and Daimon, where Provem quarantines the write, enforced in
`remember_impl` with a comment claiming the reach — agent remember, capture,
ingest, connectors, derived writers. Its **override is an audited act**, not a
bypass: a deliberate write passes `allow_rejected=true` and is journaled into the
same hash-chained ledger, which is the shape the tradeoff list above asks for when
a trusted human correction has to win. And the lookup matches on **predicate and
digest without the subject**, so a rejected value is refused under any key in
scope — deliberate, named in a test, and an aggressive reading of the normalization
tradeoff, with a correspondingly larger false-positive surface.

The open edge is reach rather than existence: the comment names connectors and
derived writers, and no committed test walks the background consolidation passes,
which is the condition under which record-keyed removal stops holding and the one
this page cares most about.

**[Mnemosyne](../../systems/mnemosyne/) has one nobody appears to have built.** It
gives every extracted fact a primary key of `compute_fact_id` — a SHA-256 over
the NFC-normalized, length-prefixed subject, predicate and object. A fact that
loses a conflict gets `superseded_by` set, and every read filters
`superseded_by IS NULL`. The part that makes it a tombstone rather than a
supersession is one clause that is *not* there: the lookup at the top of
`consolidate_fact` matches on subject, predicate and object without excluding
superseded rows, so a later extraction of the same value finds the dead row and
updates it — raising its `mention_count` and its confidence, and leaving
`superseded_by` exactly where it was. Nothing in the tree ever clears that
column. The rejection outlives every re-assertion, at the write path, keyed on
the value.

It is the same route Daimon took — a content-addressed id makes the key the
value — reached with none of the intent. No comment claims the behaviour, no
test pins it, and the docstrings around `consolidate_fact` are entirely about
concurrency. Add the obvious-looking `AND superseded_by IS NULL` to that lookup
during a tidy-up and the guarantee is gone, silently, in the direction this page
says failure always looks like success. Which is the argument for the test
bullet below rather than against the mechanism: **a tombstone you got for free
is one you can lose for free.**

Two limits on the reach. The property covers the extracted-fact layer, not the
memory rows — there, `_find_duplicate` matches exact content within a session
and the dedup update preserves an existing `valid_until`, so re-asserting a
memory you invalidated does not revive it, but the same text written from a
different session is a new row with no expiry. And the confidence on the
tombstoned row keeps climbing with each re-mention, so anything that ever did
clear the flag would resurrect the value stronger than it was rejected.

**Nova AI began as Mnemosyne's mechanism in a different language, and it is the
better instance.** [Nova AI](../../systems/nova-ai/) is a symbolic concept graph
with no model on any running path. `weerleg` — refute — sets `status = "rejected"`
on a sense, with the old status and a timestamp in the concept's audit log; the
reasoning query and the disambiguation candidate list both filter it out, while
`get_senses()` deliberately keeps showing it, so a person inspecting the graph
sees exactly what the reasoner refuses to use. That split — invisible to
inference, visible to audit — is a clean expression of this pattern's intent.

**And in Nova the accident became a design, which is good evidence for this
page's advice.** Until August 2026
Nova held the property the way [Mnemosyne](../../systems/mnemosyne/) still does:
the deduplication loop in `add_sense` matched an incoming definition by
definition text and did not exclude rejected rows, and the status branch below it
promoted only when `source == "user"`. Automatic re-derivation landed on the
refusal and left it standing — but a person re-teaching the same sentence set
`confirmed` and lifted it with nothing recorded and nothing asked.

`core/semantic.py:207` tests the rejected status *first* and returns
`{"blocked": "rejected", …}` without touching the stored sense. The signal is
carried up to the layer holding the chat bus, where an automatic source is
reported and never applied, and a person's re-assertion becomes a typed
*"I had already rejected this — do you really want to confirm it again?"* whose
`ja` writes a `sense_reactivated` audit entry. Seven cases in
`tests/test_tombstone.py` hold each link, and the one covering re-assertion says
in its docstring that it replaced a test pinning the previous behaviour. The
same check sits in `upgrade_unknown_sense`, which `TeachEngine.teach` calls
before `add_sense`. Until 24 October 2026 it did not, and a refuted definition
typed again could fill an `unknown` placeholder as `confirmed` without the
question (Nova's bug 47); `test_47_upgrade_unknown_sense_blokkeert_weerlegde_definitie`
covers that order.

That is the whole argument of this page, run once by somebody who had the shape
already: **the property falls out of writing dedup against content and rejection
against the same record, and it is destroyed by the tidy-up that adds
`AND status != 'rejected'` to the lookup.** Nova's author reached the opposite
tidy-up. Mnemosyne still claims the behaviour nowhere and pins it with no test.
If you have this shape, write the test before someone helpfully filters it.

**Universal Memory Engine puts it in the write gate itself, as plain
plumbing.** [Universal Memory Engine](../../systems/universal-memory-engine/)
extracts candidates and resolves them through a gate before anything becomes a
node. Rejecting a candidate with `suppress_similar` calls `addSuppression` with
its `canonical_key`; `memory_suppressions` is a real table indexed on
`(user_id, kind, canonical_key)` with an optional `suppressed_until`; and the
gate consults it at **four** points, a hit producing
`reject(obj, "suppressed_blocked")`. Nothing about it is subtle or accidental,
which is the interesting part — it is what this page asks for, built as
ordinary plumbing by a project that does not appear to have read the argument.

The cleanup pass writes suppressions too, so a deletion binds the future rather
than waiting to be re-derived — the answer to the failure the
[MemoryOps AI](../../systems/memoryops-ai/) entry below describes, in the same
paragraph of the same kind of system.

**[OpenMake LLM](../../systems/openmake-llm/) is a small instance, and
it arrived by removing a filter.** Its memory is one table of sentences with an
`is_active` flag; a delete flips the flag and leaves the row. The regex
extractor, the per-message LLM extractor and the CLI backfill all run one
duplicate check before writing, and it reads the user's newest 500 rows
through a query with no `is_active` or expiry clause. A sentence the person
deleted, or a model-detected one that expired after 90 days, matches its own
tombstone and the write is refused — by normalised text, by containment, or
by a token-overlap threshold of 0.75 whose measured scores are in the config
comments.

The settings tab does no check, and neither does the agent-task
`memory_save` tool, which dedups against active rows only; both re-add a
sentence only through a person's explicit act — typing it, or approving the
card the tool raises — which is the right boundary: the tombstone binds the
machines and not the author. The test that pins it mocks the old active-only
query to an empty list on purpose, with a comment that the previous code path
must stay runnable so the case cannot pass vacuously. The
reach is 500 rows and the match is the dedup's, so a paraphrase below the
threshold is a new sentence.

**[Argos](../../systems/argos/) keeps two of them and checks both on both
write paths.** A hard delete writes `deletion_tombstones`, keyed on a
case- and whitespace-insensitive hash of the content with the category and
user scope; a review decision of *rejected*, and every conflict resolution
that keeps the old value, writes `rejection_ledger`, keyed on the claim slot
`(subject, predicate, user_scope)` so a paraphrase of a rejected claim is
caught where a content hash would miss it. `remember`, the direct
`memory_save` path, and `save_candidate`, the proposal path, each call
`tombstone_check` and `rejection_check` before writing and return nothing on
a hit, so a re-fed fact neither lands as memory nor reaches the reviewer;
a purge is explicit and scoped. The schema comment records where the
mechanism came from — the resurrection its own observational test found
when it ran this atlas's deletion sequence — and the suite that pins it
asserts the re-feed is blocked, the block is case-insensitive, other
content and other categories pass, a purge lets the value back, and one
user's tombstone does not bind another. The one softness is
`INSERT OR REPLACE`: a second deletion of the same value overwrites the
first row's reason and time.

[PMB](../../systems/pmb/) shows why a closure reason has to be read by every path that can promote. A user negation archives the current keyed value and writes `closed_reason`, which nothing in the tree reads. The plain fact that first stated the value stays active, and `pmb repair-keyed --apply` promotes it back into a keyed value and archives the negation as obsolete. The record exists; it is keyed on the row rather than the value, and the repair pass walks past it.

[MeMesh](../../systems/memesh/) keeps a value-keyed record whose subject has no producer. Removing one observation from a `session-insight` entity named `session-<id>-files`, `-fixes` or `-summary` writes the SHA-256 of its exact text into `metadata.forgotten_observation_hashes`, and an untrusted write or a hook restatement of that entity drops any listed line. The Stop hook stores conversation turns and skips an archived turn by its name, keyed on the record. Nothing at the pinned commit creates the snapshot entities, so the hash guards only those an older version wrote, and the mark is withheld.

[Recollect](../../systems/recollect/) consults its rule at every write and suppresses on the read, and the read half reaches past the claim store. A reject, correct or withdraw review writes an `assertion_rules` row keyed on the normalised subject, predicate and value; a later proposal of that value from any writer is stored as `blocked_by_rule` and cleared from every eligibility gate, and recall withholds any raw source chunk whose text contains all three keys, so a copied note repeating the corrected value stays out outside history mode. Its committed case asserts exactly that after a positive lexical control, a `REINDEX` and a rebuilt router. The two limits are the text key, which a paraphrase walks past, and erasure, which blanks the rule's keys with the claim it came from.

**[TideMind](../../systems/tidemind/) has the value-keyed form on tag assignments and nothing on content.** A person rejecting a tag on the desktop flips the node-to-tag link to `rejected_by_user` rather than deleting it, and the background annotator drops any model-proposed tag whose case-folded name matches a rejected one for that node; the existence check keeps tag-promote from re-linking it, and decay and pending-link GC never touch the row. The re-extraction the tombstone guards against is live, because a recall-time rewrite resets the node to unannotated. Content has no equivalent: a corrected value re-digested later dedup-merges into the corrected node under a prompt that says the newer text wins, and a link the evaluator rejects is soft-deleted and can be proposed again.

[FERNme](../../systems/fernme/) puts its tombstone on the suggestion layer, as Wenlan does, and derives the key from the content: `suggestion_id` is the SHA-256 of site, user, kind and the canonical-JSON payload, and `upsert_suggestion` leaves a rejected row untouched, so the refresh generator and the agent's `propose_*` tools collide with it. The key is only as stable as the payload. An alias merge names its pair as `canonical_attr` and `alias_attr`, ordered by current weight, so a reinforcement that flips the order mints a new id and the rejected merge returns as pending; the committed test holds weights fixed. And `remember` writes the rejected tag straight to the graph, which the tombstone never consults.

[OpenEmpiric](../../systems/openempiric/) puts its tombstone on skill proposals and keys it twice. A rejection appends to `skill_promotions.jsonl` and leaves the candidate file in place, and `oem skills suggest` reads both before it proposes: rejected slugs from the log, which retire the concept the slug is named after, and a normalised trigger-plus-behaviour fingerprint from each rejected file, which catches the same text under another slug (`services/skill_promotion.py:100-121`, `:214-222`, `:339-341`). Two limits sit beside it. The rejected candidate stays in the search index, because the indexer reads the candidate folder and nothing reads the status in a chunk. And the fact ledger under the same generator has no equivalent: a deprecation deletes the concept, and the next mention allocates it again as a fresh candidate. The committed test re-runs the generator after a rejection, and the duplicate check would pass it with the tombstone removed.

[Particles](../../systems/particles/) keeps no separate rejection table: the retired particle is the tombstone. A row retired with `EXPLICIT_RETRACTION`, `EXPLICIT_SUPERSESSION` or a review's `CONFLICT_RESOLVED` stays in the store, and its identity — normalised text, resolved subject set, stance holder — is looked up on both the extraction and the agent-assert path before the conflict ladder runs. A match is stored quarantined behind an `INCONSISTENCY` record that only a review lifts, so the source's restatement is on record and not believed. Two edges are deliberate: a review `DISCARD` retracts with a reason outside the judgment set, so a discarded value re-mints, and the match is exact, so a paraphrase or a different subject resolution walks past.

**[vir](../../systems/vir/) keys its tombstone on meaning, and only on its mined rules.** The connect pass proposes rules that recur across sessions, and a person rejecting one keeps the row and its rule embedding. Every later run compares each candidate's embedded rule with the rejected vectors for the active model and skips any at a cosine of 0.85 or above, so a rewording drawn from other sessions is not written; a model change re-embeds the rejected rules first. The comparison runs after the paid model call, because the candidate's wording exists only then, and a failed embedding skips it. A rejected session note has no equivalent: its rejection is keyed on the session, and the same lesson from another session returns as a new note.

[Stella](../../systems/stella/) puts the tombstone on its proposal loop and keys it on the wording. A rule or skill proposal mined from the agent's reflections carries the lineage `prp_<kind>_<slug>-<hash8>` over the cluster's representative text, `stella proposals ignore` appends a `Rejected` promotion event to a ledger whose update and delete are refused by SQLite triggers, and both halves of the next induction skip a lineage that folds to Rejected before the eligibility gate and before any file is written. A later Keep on the same lineage lifts it, and a test pins each direction. The key is exact wording, so a lesson that re-clusters under a different representative mints a new lineage; and what the codebase itself calls a tombstone, its node-suppression marker, is keyed on the row and lifted by the next upsert of the same node.

**[NEOTH](../../systems/neoth/) keys its tombstone on an erased topic, and reach is the open half.** `forget_by_topic` writes `_tombstone.<topic>`, lowercased, into the profile redaction registry with `never_recreate`, in the same transaction that deletes the topic's rows, and profile extraction rejects any claim naming the topic in its field or nested value — at its Stage 5 guard and again inside the apply transaction. Peer gossip and vault promotion check it too. The module's own comment says every ingest that can lift text into recall must consult it; the ground-truth insert, document claims and episodic ingest do not, so `neoth groundtruth add` of a sentence naming the topic lands verified.

**[MGI-Mind](../../systems/mgi-mind/) needs no rejection table, because a fact's id is its value.** The id is a UUIDv5 of subject, predicate and object, so a re-assertion lands on the row an invalidate marked `valid = false`, and `add_fact_core` reads that field under the duel's locks and returns verdict `invalidated` without writing. It then scans every `valid = false` row and refuses a triple equal to one after lowercasing and collapsing whitespace, returning that row's id. Every fact writer reaches that function — MCP, HTTP, CLI, ingest and the extractor — and only `restore` clears it, a verb the agent also holds. The loose key serves the refusal alone: the duel compares exact strings, no Unicode normalisation runs, and a value that merely lost a duel is not covered. A triple a person rejected in review is refused the same way, on the exact string only.

**[Pseudolife-MCP](../../systems/pseudolife-mcp/) gets MGI-Mind's shape on its graph by choosing the revive flag per caller.** An edge's unique key is `(src_id, relation, dst_id)`, `memory_graph_unrelate` sets `superseded_at` and keeps the row, and the dream's link writer upserts with `revive: false`, whose conflict clause leaves `superseded_at` in place (`rust/daemon/src/storage/graph.rs:227-275`, `rust/daemon/src/dream/relations.rs:450-461`). The compaction design names the rows *"load-bearing tombstones"* and leaves them out (`docs/superpowers/specs/2026-07-14-superseded-row-compaction-design.md:83-90`). Reach stops at three places: an explicit relate and a review accept revive, the automatic link judge revives on an accept when `link_judge_mode` is `auto` (shipped as `shadow`, which records and writes nothing), and deleting an entity cascades the row away. Its fact store, beside it, has no such record: a contender rejected at resolve becomes `retired`, and the next write compares only with the current value (`rust/daemon/src/stores/cortex_write.rs:720-805`).

[KYB](../../systems/kyb/) flags a revival and accepts it. Deleting a knowledge entry is an admin-only retraction that the snapshot search dates, and a later create of the same key, checked against every key that ever existed, answers `revived: true` with a hint to read the history first (`src/main.rs:488-536`). The marker is keyed on the entry's key, so the revived write lands, and the same statement under another key is a new entry with nothing to compare it against.

**[Noosphere Lite MCP](../../systems/noosphere-lite-mcp/) checks its tombstone on both paths, and its general write tool can forge one.** `memory_evidence_reject` writes a node holding the scope, the fact key and the SHA-256 of the claim's canonical JSON value before it invalidates the claim, so an interrupted rejection still excludes the value. `propose` refuses a matching claim and the evidence query drops one at read (`noosphere_lite/evidence.py:96-105`, `:118-138`, `:201-203`). Revise and archive refuse the node and neither check reads its status, so nothing lifts it. Two edges are open. The general `memory_add` accepts `kind="evidence_tombstone"`, so a hand-written body suppresses a value no claim proposed, for good. The read-side check has no test, because every committed rejection also stales the claim, which the gate drops first. It is a separate project from [Noosphere](../../systems/noosphere/), by another author and in another language.

**[POK-Agent](../../systems/pok-agent/) keeps two strengths of tombstone and lets the user's authority lift them, which its model can claim.** Rejecting a draft, deleting a fact and forgetting it each record the SHA-256 of the fact's canonical text; forgetting also stores the text itself as a semantic suppression. `save_with_provenance` refuses a tombstoned fingerprint unless the write is approved and explicit-user, and refuses an inferred write similar to a suppressed text, before reinforcement or merging run (`crates/pok-ai-core/src/memory.rs:279-306`, `:1857-1908`). The tests pin both strengths: an ordinary deletion lets a reworded fact back, a forget does not (`:2352-2385`). The lift is deliberate, so a user who restates a fact gets it back. But the agent's `remember_fact` tool writes with explicit-user provenance on every call, so the tombstone stops the curation pass and not the model naming the value.

**[Luna](../../systems/luna-local-agent/) fingerprints a forgotten fact's meaning words, sweeps every store built from the conversation, and hands the lift to its model.** `forget_fact` and the memory page's delete bury the set of hashes of the fact's stemmed words, with stopwords and names removed. `add`, `replace`, `update` and the one-time import refuse a fact whose set equals it, contains it with at most two more words, or overlaps a long one by 0.8 (`mind/factstore.py:646-661`, `mind/forgetting.py:104-114`). The same sets drive a sweep of the summary, history, transcript, episodes, lessons, pages, profiles, conclusions, thought log and vector cache, an erasure of the words in the fact's change log, and a guard on everything Luna writes afterwards; the user's own words stay as said (`mind/forgetting.py:260-443`). The extractor lifts a fingerprint only on a turn whose user words ask to remember. `remember_fact` takes an `again` flag that lifts it with no such check, and the refusal text names the flag (`tools/memory.py:45-55`, `mind/longterm.py:461-463`); the lift is logged as `unforgotten` by her tools. A housemate's forget writes no fingerprint. Its per-person conclusions carry a second suppression a person sets: one marked wrong stays as a set-aside row, and every later read-back line and merge similar to it is dropped (`mind/conclusions.py:457-475`, `:611`).

**[Loom](../../systems/clickhouse-loom/) keeps its tombstone as a pattern list every intake and restore path reads and no forget writes.** `loom.blacklist` holds substring or RE2 patterns scoped to a namespace, an org or the server, matched against the stored value text, and `memory.set`, `update`, `bulk_set` (so model extraction and import), observe and evidence import refuse a match with 422 before the write (`server/memory/app/blacklist_guard.py:379-391`, `server/memory/app/bulk_rows.py:252-276`). The agent can add a pattern from its core toolset; only an admin can lift one. `memory.restore`, rollback, snapshot restore and consolidation run the same match over every row they are about to write, before the first write, and bind the commit to the policy generation they checked (`server/memory/app/blacklist_guard.py:479-506`). Delete, forget and erasure write no pattern, so a deleted value can be extracted again. The session digest that extraction drafts from the same turns is written with no pattern check, so a session whose fact was refused with 422 can carry the value into search in its digest (`server/memory/app/session_summary.py:133-244`).

**[AtMem](../../systems/atmem/) keys its exclusion on an occurrence, not a value, and that is why it misses the mark.** Excluding a typed record on the dashboard stores a SHA-256 in `typed_exclusion_identities`, and `submit_extraction_proposal` rejects a later unit with the same hash as `typed_occurrence_previously_excluded` before review or commit (`atmem/memory.py:917-928`). The hash is what its docstring calls a *"claim occurrence identity"*: it keeps `observed_at`, `event_at` and the validity fields (`atmem/extract/models.py:317-330`), and the MCP server and the service pass `observed_at` from the caller's row (`atmem/mcp/server.py:381`, `atmem/service/application.py:164`). A host that timestamps its messages therefore makes every restatement a new identity; the committed test passes because its episode helper sets no time (`tests/test_memory_formation.py:859-873`). Forget and reject write nothing, and the older `remember` path reads nothing, so the same words through `memory_remember` land active. A refusal of a forgotten media artifact's byte-stream digest (`atmem/memory.py:3489-3497`) is a deletion guarantee for bytes rather than a rejected value, and is untested. Dropping the time fields from the hash would close the first gap.

**[CarryMem](../../systems/carrymem/) has a value-keyed block nobody chose, and it stops the user instead of the extractor.** Supersession stamps the row, and deduplication looks up the content hash in the namespace without reading that stamp, so an exact restatement of a superseded value returns the superseded row, inserts nothing and skips the auto-supersede that would have retired the newer value (`src/carrymem/adapters/sqlite/crud.py:61-66`, `:164-185`). The person's latest word is reported as stored and stays outdated; a paraphrase walks past the block, and `forget` lifts it by deleting the row. Its rule-promotion queue records rejected candidates and never reads them when it queues the next batch (`src/carrymem/rules/promotion_pipeline.py:182-221`). The mark is withheld: a block keyed on exact text that nobody wrote as a rejection is the failure the pattern's decision rule exists to make deliberate.

**[RoMem](../../systems/romem/) ships the tombstone its paper argues against, and nothing constructs it.** `MemoryOpsManager` asks the model to choose ADD, UPDATE, FORGET, MERGE or KEEP_BOTH for each new triple against facts sharing an entity; FORGET of the new fact writes `inactive` under the triple's own hash, and every decision is appended to a JSONL registry (`romem/ingestion/ops.py:160-196`, `:443-466`, `:74-83`). The read half is a method, `filter_inactive_timed_triples`, that would drop a later extraction of that triple, and nothing calls it, not even the resolver, which puts a re-extracted triple to the model again and on ADD rewrites it `active` (`:141-158`, `:429-441`). The class is exported and instantiated nowhere. The shipped design keeps every contradiction and lets a time-rotated embedding rank them, so a rejected value has no way to stay rejected.

[Keepfold](../../systems/keepfold/) keeps its tombstone in the page the person reads. Rejecting a proposed about-me line, from the agent's reject verb or the app's Dismiss, appends it under `## Not me` with the day, and every inferred write to a claim page and every proposal is refused when its text, with ids and stamps dropped, whitespace collapsed and case folded, equals a Not me line (`src/keepfold/claims.py:251-254`, `:447-456`, `src/keepfold/mcp_server.py:3030-3036`, `:3068-3072`). The local-model fact harvester writes through that path, and the committed case requires a re-proposal in other case and spacing to be refused. A paraphrase passes, and so does a write the user's own logged words confirm. Its forget is the opposite verb: it erases the line from every store, deletes the dismiss hashes too and writes no Not me line, so a forgotten fact can be harvested again.

**[Taku OS](../../systems/taku-os/) keeps the deleted value for the layers the model rewrites nightly, and stops there.** Deleting a board item, a habit, a person or a person's note appends the value to a list in the store's key-value table, and every later board and card version is filtered through it before it is saved and again before it is shown or handed to the assistant; `Privacy.same` treats equal text after dates and filler are removed, containment, or a bigram Jaccard of 0.5 as the same entry, and the organizer's prompt carries the list under *do not restore* (`system/memory/src/org/agentos/memory/MemoryStore.java:612-620`, `:650-672`, `Privacy.java:124-155`). The list keeps the newest 60 per kind. Graph nodes have no such list, and a forgotten page is refused only by an exact digest for 30 days, so a new capture of the same fact can rebuild the node the card draws on.

**[Milyonus Agent](../../systems/milyonus-agent/) remembers what its verifier refused, and forgets whose refusal it was.** When the rule or model verifier rejects a memory candidate, `process_one` stores its text in `negative_memory`, and every later candidate on every pipeline path is compared with each stored text by token Jaccard over words longer than two characters, minus a short English and Turkish stop list, and rejected at 0.86 before the verifier runs (`src/milyonus/memory/pipeline.py:107-125`, `src/milyonus/memory/negative.py:44-70`). The list is keyed on the text alone, so a third party's statement refused for lack of competence also refuses the user's own later statement in the same words. Revoke and erase write nothing to it, and erase blanks any matching row (`src/milyonus/memory/store.py:548-561`). A user's "forget that" is not a rejection here, so the same fact can be proposed again.

**[Cruxible](../../systems/cruxible/) refuses a value beside its recorded none, and its own rejection path never writes one.** A ClaimType may declare an inverse, and `add SUBJECT FIELD VALUE --none` records, on evidence the inverse admits, that a many-valued field does not hold VALUE. The `claim_units` index keys each live Claim on its unit and polarity, and candidate evaluation refuses any change set, a Line's settle included, that would leave a live value beside a live none, unless the same change retires the none (`src/cruxible_core/indexes/claim_units.py:686-785`). Two limits shape it. On a one-valued field `set` revises the none into a value. And retiring a Claim `was-wrong` or rejecting a proposal writes no none: it lands in a refusal index keyed on the statement and its evidence digests, which a reviewer and `next` see and which, by its docstring, does not refuse.

**[GCTRL](../../systems/gctrl-platform/)** consults its corrections on every extraction. `knowledge_corrections` holds owner, head, relation type and tail with `element_kind` edge and `action` delete; the KEX relation writer loads them before every extraction and skips a relation whose head, sanitised type and tail match (`services/kex/src/kg_builder.py:381-409`, `:591-597`). Rows come from a manual relation delete, an agent `correct_relationship`, a downvote naming a triple, and fact-conflict resolution, including automatic resolution after five identical human decisions. Head and tail compare case-sensitively while node identity folds case; a PostgreSQL error loads no corrections; node deletions are recorded as `element_kind` node and nothing reads them; no test exercises the skip.

**[HiveDock](../../systems/hivedock/) keys its tombstone on a position, so it guards the slot and not the value.** Deleting an extracted memory records its id in `l1_deletion_tombstones` and syncs that id to every device. The id is the hash of the session's event key and the record's ordinal in the extraction output, and a native transcript keeps one event key across revisions, each of which re-extracts the session (`src-tauri/src/telemetry_store/memory_store.rs:70-83`, `src-tauri/src/telemetry_store.rs:327-333`, `:566-572`). The check skips whatever the model now puts at the deleted ordinal. If the model reorders its output, the deleted value comes back at another position and an unrelated record is dropped in its place. It is [AtMem](../../systems/atmem/)'s occurrence key with the occurrence reduced to a list index.

**[SwarmVault](../../systems/swarmvault/) has two refusals and its test suite asserts that neither survives a compile.** Archiving a candidate concept deletes its file and its `candidateHistory` entry, and the next compile rebuilds every concept from the stored analyses, so the archived one returns as a fresh candidate (`packages/engine/src/vault.ts:4950-4994`, `:4256`). Rejecting an approval entry sets `rejected` in that bundle's manifest, which no compile reads. `lists review bundles and applies accept or reject decisions per entry` rejects a promotion, stages a new bundle, accepts it and asserts the concept is active (`packages/engine/test/compounding.test.ts:498-568`). The decision is keyed on a bundle entry, so it binds one diff and not the value.

**[DeepLaw](../../systems/deeplaw/) computes the key a tombstone would need and consults it only for active rows.** Every revision stores a `semantic_digest` of kind, title, body, semantic key and assertion, and the duplicate check matches it against `lifecycle = 'active'` revisions only (`src/deeplaw/knowledge_autonomy.py:5779-5789`, `:5837-5856`). `forget` writes a terminal revision on one object id and refuses later writes to that id, so the same words sent with a new idempotency key become a new active object; the test of resurrection uses the old id (`tests/test_autonomous_knowledge.py:968-980`). Its `content_tombstones_v4` is keyed on the bytes of a purged revision and read by purge recovery and display, never by a write (`src/deeplaw/knowledge_autonomy.py:1291-1296`, `:9528-9530`).

**[DevMemory](../../systems/devmemory/) consults a value hash before admission, for the state that does not mean "wrong".** Its duplicate check matches a whitespace-insensitive SHA-256 of type, title and content against `active` and `archived` rows, so an archived note's exact text is refused as a duplicate (`src/core/engine.ts:563-576`). Superseded rows, where corrections put the old value, are skipped, so the corrected text saved again lands active beside its replacement. A changed character passes either way, which `test/unit/duplicates.test.ts:26-32` asserts. The repair is one word in the status list, and it would still be archival keyed on exact text.

**[CRBRO](../../systems/crbro-memory/) makes that repair, and loses the block on the verb meant for what must not come back.** `learn` looks the new text up in the same neuron, case-insensitive and whitespace-normalised, and a superseded or retracted fact returns `skipped_retired` with nothing written; decisions, patterns, errors and debts are checked against their `entry_status` hash the same way (`src/engine/cortex.ts:1190-1203`, `:1114-1121`). The miner, the import CLI and the browser view all write through that method, and `tests/surface2.test.ts:501-533` asserts the refusal for a fact and a pattern and its lifting by reactivation. The block is per neuron and exact. `crbro_forget` deletes the row and prunes its status key (`:2096-2125`), so a forgotten line, unlike a retracted one, is stored again the next time it is learned.

**[culi](../../systems/culi/) keeps the rejected card and hides it from the check that would need it.** Rejecting a mined candidate sets `retired` on its file, which stays on disk (`internal/learn/mine/cards.go:219-235`). Mining compares a new card against existing cards of its type with retired ones excluded, so the same lesson mined again is written as a fresh candidate file, suffixed when the title repeats, and a second matching session confirms it (`internal/carddedup/carddedup.go:116-124`, `internal/learn/mine/cards.go:101-107`). Its style synthesiser goes one step further and refuses to reinforce a retired style card under the same slug (`internal/learn/style/synth.go:199-204`), which is still a key on the model's chosen name rather than on the value.

**[PCS](../../systems/pcs/) names its deletion record a tombstone and keys it on the gap.** Deleting a turn writes its id, deletion time and conversation position, no text, and the commit refuses a turn deletion without one (`source/pcs/source_omissions.py:30-37`, `:90-92`). Its job is to stop episode reconstruction from joining passages across the hole. Formation never consults it, and the deletion preview tells the owner that *"future conversations are outside this deletion"* (`source/pcs/memory_corrections.py:52`). The only value-adjacent defence is that the owner may also delete the rest of the conversation, which a test pins (`source/tests/test_deleted_context_0163.py:74-99`).

**[nautilus-compass](../../systems/nautilus-compass/) keys a revoke on the value and consults it only among the hits.** `revoke_learning` posts an observation carrying an `obs_id` or a substring of the bad learning, and `compass_recall_pits` drops any learning that matches a tombstone found in the same response (`compass_fleet_memory.py:98-117`, `:126-149`). A tombstone that does not rank inside the same `top_k` blocks nothing, nothing in the tree calls `revoke_learning` besides its test, and `memory_bridge.should_bridge` skips the tombstone row but not the learning it revokes, so the bridged capsule survives in the file store (`memory_bridge.py:37-41`). Withheld.

**[Soup.net](../../systems/soupnet/) refuses a rejected value only to the key that offered it.** Deposits are idempotent on `(api_key_id, group_id, claim_text_hash)`, so a headless key repeating a draft its person rejected gets the rejected row back with a notice that it was rejected, and a test asserts it (`apps/backend/src/services/trace.service.ts:772-777`, `:859-893`, `apps/backend/src/routes/drafts-headless.test.ts:329-346`). The index guards a record, not the value: another key, a daily key after midnight UTC, another book or one changed character deposits the same judgment fresh.

**[Gemdex](../../systems/gemdex/) blocks a re-digest on one ingest path and upserts it on the other.** Locally, `~/.gemdex/ingest.json` is keyed on the transcript path and only never-seen files are digested, so a digest a person deleted stays deleted (`packages/core/src/ingest/ingest-manager.ts:365-371`). The self-hosted upload has no ledger: it digests and imports under the deterministic `chat:<source>:<sessionId>` id without reading what is stored, so uploading the same session again restores a deleted digest and overwrites a corrected one (`packages/core/src/ingest/uploaded-session.ts:16-19`, `:160-176`). Neither record is keyed on a value, and a rejected fact that appears in another session is digested again on both.

**[Graphiti Local](../../systems/graphiti-local/) keys its refusal on the words of a rejected proposal and makes the override cost a person.** Rejecting a queued fact moves it, with its reason, to an `archive.jsonl` nothing rewrites, and every later `kg propose` in the same group is compared with each rejected text by word-set Jaccard and refused at 0.75 with exit 5, printing the rejection and its reason (`src/kg_mcp/workspace.py:149-171`, `src/kg_mcp/gates.py:78-102`). `--supersedes-rejection` must name a matching rejection, and a fact filed that way never matches an auto-approve rule (`workspace.py:309-314`). A test accepts the acknowledged rewording, a different value and a different subject beside the refusal (`tests/test_v07_release.py:179-195`). The gate guards the proposal path only: `kg-ingest --apply` and the extraction a drain runs never consult it, as [Milyonus Agent](../../systems/milyonus-agent/)'s comparison does on every pipeline path.

**[memhole](../../systems/memhole/) consults its tomb on every ingest, and the key includes the message id.** `rm` writes the row's hash to `sync_tomb`, and the sweep's `isNew` refuses a tombed hash, so a Claude Code chat still open on disk cannot re-index a turn deleted from it (`core/ingest.ts:458`, `tests/no-comeback.test.mts:42-47`). The hash is `sha("t:" + uuid + text)` for Claude Code and a chain over every earlier turn for Codex, so the same words in a new message are a new row (`core/readers/claude.ts:31`, `core/readers/codex.ts:52`). The deletion cascade does match by value, on shared runs of words, but only once, at the moment of deletion (`core/cascade.ts:48-60`). The tomb holds no text, only the hash.

**[Hermeneutic](../../systems/hermeneutic/) keys the refusal on scope and normalised text, and checks it at review and at load.** `revoke` keeps the record and marks every row whose lesson text matches after NFKC, case folding and removal of whitespace and most punctuation (`src/hermeneutic/lessons.py:477-489`, `:515-528`). The key leaves out the corpus hash and the evidence id, so the same correction learned after a re-mine is a candidate whose review request is refused, and an `active` row with a refused value reads as `revoked` on every load (`:537-540`, `:238-242`). The way back is a separately signed reinstatement of one id, which leaves the value refused for every other record; a test pins it with a restated variant (`tests/test_lessons.py:442-453`). `learn` stores each restated candidate before anything refuses it, under a 100-record cap that counts revoked rows. A paraphrase is a new value, and the mined corpus and its prompt hook never consult the refusal.


**[afair](../../systems/afair/) keys a suppression on normalised text and enforces it with a sentence.** An operator marking a synthesis key point wrong writes a review keyed on the SHA-256 of the whitespace-collapsed, case-folded point, and later syntheses of the same cluster inherit it (`afair/substrate/content_corrections.py:133-147`, `:502-598`). The next synthesis receives the suppressed claims under *"Do not restate any of them"*, and the key-point resolver does not compare its output with the digests (`afair/agents/living_syntheses.py:822-849`, `:941-976`). Recall reads none of it. Every other rejection is keyed on one record: an invalidation on an event hash that covers context and actor, an edge rejection on an edge id, and the belief module says *"Re-asserting a retracted belief is a fresh edge"* (`afair/substrate/belief.py:259-260`).

### Sorted by what actually stops the value

The mark covers four different mechanisms. The table sorts the holders this page
discusses — a selection, not every system carrying the mark — by the one question
that separates them: *does anything read the rejection before the write
completes?* The method is set out in
[this note](https://github.com/neoneye/agent-memory-atlas/blob/main/notes/2026-08-07-the-strong-form-tombstone-subset.md).

| Kind | Systems | What happens on re-assertion |
| --- | --- | --- |
| **Consulted** — the form this page argues for | [memsem](../../systems/memsem/), [Perseus Vault](../../systems/perseus-vault/), [Universal Memory Engine](../../systems/universal-memory-engine/), [RainBox](../../systems/rainbox/), [Verel](../../systems/verel/), [Noosphere](../../systems/noosphere/), [Noosphere Lite MCP](../../systems/noosphere-lite-mcp/), [POK-Agent](../../systems/pok-agent/), [Luna](../../systems/luna-local-agent/), [Loom](../../systems/clickhouse-loom/), [breadcrumbs](../../systems/breadcrumbs/), [Memory Compiler](../../systems/memory-compiler/), [Agent Memory Doctrine](../../systems/agent-memory-doctrine/), [Hippo Memory](../../systems/hippo-memory/), [Memmy](../../systems/memmy-agent/), [plur1bus](../../systems/plur1bus/), [Sonder Runtime](../../systems/sonder-runtime/), [Open Second Brain](../../systems/open-second-brain/), [Nova AI](../../systems/nova-ai/), [remem-mcp](../../systems/remem-mcp/), [aimee](../../systems/aimee/), [fireweed-mcp](../../systems/fireweed-mcp/), [NexusMem](../../systems/nexusmem/), [RCK](../../systems/rck/), [OpenMake LLM](../../systems/openmake-llm/), [Argos](../../systems/argos/), [no_human](../../systems/no-human/), [SAGE](../../systems/sage-memory/), [Memora](../../systems/memora/), [Scope Recall](../../systems/scope-recall-hermes/), [Recollect](../../systems/recollect/), [TideMind](../../systems/tidemind/), [Utopia](../../systems/utopia/), [Velantrim Crystal](../../systems/velantrim-exocortex-crystal/), [marm-memory](../../systems/marm-memory/), [vir](../../systems/vir/), [MGI-Mind](../../systems/mgi-mind/), [Flowly](../../systems/flowly/) | The write is refused. No row, or no activation |
| **Collided** — the key stays occupied | [Mnemosyne](../../systems/mnemosyne/), [Wenlan](../../systems/wenlan/), [memoir-cli](../../systems/memoir-cli/), [ShellBrain](../../systems/shellbrain/) | The write lands *on* the rejected row, which stays rejected. Accidental in Mnemosyne, held in place by a missing filter and pinned by no test; deliberate in Wenlan, where the unique key is the value and the no-op is a named outcome the caller handles |
| **Suppressed** — the read path hides it | [OmniMem](../../systems/omnimem/) | A copy enters the store and is stopped on the way out — in OmniMem by a suppression set matched on word boundaries against content, written only by `suppress_topic` and applied by the recall pipeline and not by the briefing its session-start hook injects |
| **Hybrid** | [Daimon](../../systems/daimon/), [Provem](../../systems/provem/) | Daimon is consulted at every checkpoint write, where `drop_forgotten` removes the value before it reaches disk; also collided by content-addressed id, suppressed on every read, and consulted by one emitter. Provem is consulted at write, where the re-asserted record is stored quarantined rather than dropped, and suppressed on every read |

**The Consulted row, then, is the strong form** — value-keyed, consulted before
the write, refusing activation. The collided form
is the rarer one, and Nova AI shows why the distinction is worth drawing:
its refusal held by a missing filter, which its author then replaced with an
explicit check, a `blocked` return value and seven tests. A property nothing
claims is one a tidy-up can delete. The mark is broader than this page's
argument, and a reader deciding what to build should use the table rather than
the count.

**[Memory Compiler](../../systems/memory-compiler/) is the cheapest complete
instance, and the one that shows where the cost actually lands.** Its store is
four Markdown files; the tombstone is a table with a `Rejected value` column; the
consultation is `tombstone_collision_check()`, thirty lines that scan the other
canonical files for that value verbatim and emit a blocking finding. The session
cannot be sealed while a hit stands. No database, no normalization pipeline, no
embedding — the *Cost to adopt* section above is answered here with a substring
search and a chokepoint, which is worth knowing before anyone concludes the
pattern needs infrastructure.

What it also demonstrates is that the hard half is the comparison, exactly as
this page argues. The scan skips any rejected value shorter than twelve
characters, commented *"ignore short/generic strings, too noisy"* — and both
tombstones in the project's own worked example are ten characters: a superseded
go-live date and a superseded hex colour. The automatic check cannot see either.
Two hand-written `must_not_return` cases in its test file cover them instead, so
the example is correct and the mechanism that makes it correct is the one an
adopter has to remember to write. A length threshold is the simplest possible
answer to "when is a match meaningful", and it fails on precisely the values —
dates, prices, versions, identifiers — that get corrected most often. Scope the
comparison to a field or a whole cell instead of to a length.

**[MemoryOps AI](../../systems/memoryops-ai/) comes close without arriving**, and it is the best argument on this page that the expensive
half of the pattern is not the hard half. Its records carry
`normalized_content`, computed on write, persisted on every row, and already
compared — the normalization this page's *Cost to adopt* section calls "where the
real work is" is simply done. Deletion is a soft delete setting `deleted_at`,
followed by a compaction pass.

Then the lookup that would catch a returning value reads:

```python
MemoryRecordORM.status == _ACTIVE,
MemoryRecordORM.normalized_content == _norm(content),
```

A value that was deleted and is later re-asserted matches nothing, and lands as a
new active memory with an audit entry that looks like a legitimate creation —
because on its own terms it is one. **The gap is one predicate wide**: the same
comparison run without the `active` filter, or a rejection table keyed on
`(tenant_id, user_id, normalized_content)` consulted before activation.

**Its own benchmark measures the half of deletion that works, which is the
distinction this page exists to draw.** `benchmark/COMPARISON.md` runs two
deletion-leakage probes — a deleted memory must not resurface on an exact probe,
nor on a paraphrased one — and MemoryOps passes both, as do a plain vector
baseline, Mem0, and its own governance-disabled ablation twin. Every one of those
cases is a *read* after a delete. None of them writes the deleted value again,
which is the event this pattern is about, and a reader taking the four green
scores as "deletion is settled" would be reading a result that was never
measured. The document is careful about this in general terms — it says the
probes leave "deletion lineage" unexercised — and the specific case that would
exercise it is: delete, re-assert the same value through the ordinary write path,
and assert that what comes back is a refusal rather than a new active record.

**[AIMAOS](../../systems/aimaos/) is the other near-miss, and it stores the value
it rejected.** When its duplicate detector decides a new statement contradicts an
existing belief rather than restating it, the row adopts the newer wording and
keeps the old one in `previous_content` — the rejected value, retained, keyed to
the belief it was replaced in. Nothing reads that field. Re-assert the old value
and the same contradiction logic fires in reverse: it supersedes back, the
evidence trail resets again, and the store oscillates between two values with no
record that either was ever judged wrong. **The field this pattern asks for
exists; the lookup does not** — which is the same one-predicate gap as
[MemoryOps AI](../../systems/memoryops-ai/) above, reached from the opposite
direction, by a system that kept the value rather than one that normalised it.

Worth holding beside the rest of [MemoryOps AI](../../systems/memoryops-ai/), because its gap makes the page's central
claim concrete. This is a project that enforces tenancy through Postgres
row-level security, chains its audit per tenant so it cannot fork, holds
sensitive writes for human approval, and commits eval cases that plant a
cross-tenant memory before asserting it is unreachable. It is *more* careful than
most of the corpus about what may enter. **Admission and rejection are different
problems, and building the first extremely well does not build the second.**

Most of the near-misses below stop at supersession, archival, or deletion —
mechanisms that remove a value from view without recording that it was *judged wrong*:

- [Gini](../../systems/gini-agent/) declares a `rejected` **status** on a unit that
  no native path writes — only a migration importer reaches it — and nothing is
  keyed on the value: an equivalent claim can be retained again under a new id.
- [OpenSRE](../../systems/opensre/) is where the re-extraction this page warns
  about runs on a **timer**. Its automatic extractor reads the last thirty turns
  after every recorded turn; `forget` unlinks the file and records nothing. So a
  user who asks the agent to forget a fact they stated earlier in the same
  session has removed the row while leaving the sentence that produced it inside
  the window the next pass reads — and the grounding gate that admitted it will
  admit it again, for the same reason. The prompt's only defence is an
  instruction not to extract what an existing memory already covers, which is
  exactly false for a memory that was just deleted. Everything else in that write
  path is gated carefully, which is what makes the omission legible.
- [SESA](../../systems/sesa/) is the case with the strongest *evidence* for a
  tombstone and none of the machinery. A skill card is deleted only after it has
  been retrieved at least three times and its measured net usefulness has gone
  negative — a rejection backed by more observation than any judgement on this
  page — and then the row is dropped, the duplicate check compares only against
  the live bank, and the next similar failure regenerates the card at score zero.
  The system pays three rollouts to learn the value is harmful and forgets that
  it learned it.
- [RRSI](../../systems/rrsi/) states the refusal as a property of the method — its README says the proposer is conditioned on the full edit history *so a falsified hypothesis is not redrawn* — and enforces it only as prompt text. The ledger keeps every rejected edit with its hypothesis and measured loss, and the proposer sees the 40 most recent records under an instruction not to redraw them unchanged. Nothing compares a new hypothesis or diff with a rejected one, the derived tried and prune sets are keyed on component rather than value, and the ledger does not survive into the next run.
- [FARM](../../systems/farm/) is the robotics form of the gap. A person can delete an object in its Viser UI, and the delete clears the row's `active` bit — the same bit a merge, a keyword prune and an unclear-caption drop clear. Neighbour search masks inactive rows out, so the next time the robot sees the object the detection finds no match and opens a new row, which the caption worker describes and the retriever returns. The only value-keyed exclusion in the tree is a configured prune keyword list no correction writes to; the rejection a perception memory needs is keyed on what the next observation carries — a place and a category — not on the row.
- [Distillery](../../systems/distillery/) has a correction verb, and a test that keeps the deduplicator from seeing what was corrected. `distillery_correct` stores the new entry, a `corrects` edge and the old entry's archival in one transaction, and `find_similar`, which drives both the 0.95 duplicate refusal and the conflict check, filters `status != 'archived'`. `test_find_similar_excludes_archived` pins that, reasoning that an archived entry is conceptually removed. The reasoning holds for a deleted duplicate and fails for a corrected value: the wrong statement stored again matches nothing and lands active beside its correction. The `corrects` edge already names the rejected record; consulting its target in the duplicate check is the missing read.
- [open-bridge](../../systems/open-bridge/) has the lookup a tombstone needs and none of the refusal. `learning-ledger.py prior-rejections` lists rejected proposals on exactly the same `target.path`, and five skills are told to cite what it returns or drop the candidate — but it is keyed on a file path rather than a value, its docstring says it *"never blocks a write"*, and two of the procedures that propose memories, `/archive` Phase 5 and the curator's strong-pattern pass, do not call it. Below it, an inline archive reject records nothing, and `memory-location.py migrate` copies back any legacy fact missing from the target, so a deleted fact returns on the next run.
- [mem-mastero](../../systems/mem-mastero/) has the durability without the value key. A note's id hashes its whole record, and `forget` writes a content-free marker on that id which syncs ahead of the notes, so a capture replay, a stale peer, a fresh machine and a re-import all stay refused. But the record includes the source session, the event and `createdAt`, and a manual save adds a random nonce, so the same fact from another message is a new id no marker names. Its summary receipt is the nearer miss: it is keyed on the provider and the sorted source ids, which stops a reworded regeneration and nothing derived from other notes.
- [Agent Memory OS (yamantaka520)](../../systems/agent-memory-os-yamantaka/) keys its sync tombstone on a random id and lets any sync-token holder write one. A delete records the UUID so a peer's older copy is skipped, with a test, and the same statement stored again is a new UUID no tombstone names. Retention archives rows without a tombstone, so a peer re-inserts them, and `_apply_tombstone` takes no trust argument, so a pushed bundle deletes any id it names (`src/agent_memory_os/db.py:316-334`, `src/agent_memory_os/sync.py:470-486`).
- [LLMSlim](../../systems/llmslim/) has the key a tombstone needs and records nothing under it. `llmslim import` derives each turn's id from its source, the source's message id or a hash of role, timestamp and text, and stores only ids it does not find, which `docs/IMPORT.md` presents as making a daily import of `~/.claude/projects` free (`llmslim/memory/_import.py:48-52`, `:385-395`). `forget` deletes the row and leaves nothing (`llmslim/memory/stores.py:349-354`), so the next import finds no id and stores the forgotten turn again under the same one. An `update` survives the same rerun because its id is still present.
- [MegaMemory](../../systems/megamemory/) refuses the right re-creation for the wrong reason. Concept ids are slugs of the name under the parent, `remove_concept` keeps the row with `removed_at` and a reason, and `createConcept`'s existence check skips removed rows, so re-creating the concept passes the check and then fails on the removed row's primary key with a raw SQLite `UNIQUE` error. The name is blocked for good, with no message saying why, while the same claim under any other name is admitted and searchable. The refusal is keyed on the identifier, not the value.
- **[Memoose](../../systems/memoose/) is the case where the write path undoes the retirement.** A relation's id is a hash of its source, name and target, and `upsert_relation` on an existing id sets `superseded=0, superseded_by=NULL`, so the triple that was replaced becomes current again the moment anything re-asserts it. The re-asserter is not a person deciding a value is true again, the case [breadcrumbs](../../systems/breadcrumbs/) defends, but a background Haiku keeper reading transcripts and an onboarding skill reading an old README. Where both values of a functional relation carry `valid_from`, the ordering re-supersedes the arrival; where neither does, the revived row wins on write time and retires its replacement.
- **[DreamGraph](../../systems/dreamgraph/) has the value key and consults it on the write path, and lets it expire.** `deduplicateAndAppendEdges` keys every incoming dream edge on the sorted endpoint pair and the relation with its qualifier prefixes stripped, and drops a duplicate of a `rejected` edge without reinforcing it — the right key, checked at the right place. The key lives on the rejected row itself, which decays at double rate and is gone in about four cycles. Its key then moves into an in-process `reinforcementMemory` that hands the next re-derivation the old reinforcement count and up to +0.20 confidence, so the store remembers the evidence and forgets the verdict.
- [Claude Engram (mlapeter)](../../systems/claude-engram-mlapeter/) shows the gap from the other side: its compression is careful never to destroy, and that makes deletion incomplete. Gist promotion overwrites an old memory's text and archives the verbatim original under a fresh id with a `gist_of` pointer, and merges archive their sources with `merged_into`, while the `forget` tool filters only the active file. The forgotten memory's original wording stays in `deep_archive.json`, where `deep_recall` finds it by substring and `reactivate: true` returns it to the active store. Nothing keyed on the text stops the extractor re-deriving it either.
- [Immune](../../systems/immune/) names a store for the negative and keeps no rejection in it. An antibody is a defect to catch in generated output, phrased as the safe action and keyed on an id the agent picks, and it reaches only the scan agent's prompt. The duplicate check before a write compares a new rule with live rules of its own type, so a strategy recommending what an antibody forbids is admitted, and housekeep's archive files have no reader, so an archived rule is relearned as new.
- [Atomic Agent](../../systems/atomic-agent/) deprecates lessons and retains the
  row — good for history, silent on re-distillation from later episodes.
- [Mercury](../../systems/mercury-agent/) has a `dismissed` boolean on the record.
- [Magic Context](../../systems/magic-context/), [MetaClaw](../../systems/metaclaw/),
  [Redis Agent Memory Server](../../systems/redis-agent-memory-server/),
  [nanobot](../../systems/nanobot/), [CowAgent](../../systems/cowagent/),
  [Holographic](../../systems/holographic/), [OpenClaw](../../systems/openclaw/),
  [Hermes Agent](../../systems/hermes-agent/), and
  [LlamaIndex](../../systems/llamaindex/) have supersession, archival, or exact
  deletion and no value-level negative memory at all.
- [claude-mem-sync](../../systems/claude-mem-sync/) is the replica form of the same gap. Its import inserts every row of a team's merged file whose `memory_session_id|title|created_at_epoch` key the local claude-mem lacks (`src/commands/import.ts:115-134`, `src/core/mem-db.ts:72-84`), and neither claude-mem's deletion nor the tool's own `maintain` prune leaves anything the import consults, so a removed row returns at the next import whose merged file changed. The merged file itself only grows until a cap evicts, and eviction there does not reach any database the row already reached.
- [Loomem](../../systems/loomem/) has the same shape with a test that states the other side of the trade. `dedup_check` and `find_candidates` skip any row with `deleted_at`, and `test_dedup_check_does_not_match_tombstoned_chunk` asserts that a new store matching a deleted chunk returns `New` and leaves the tombstone untouched, to stop a write being swallowed as a duplicate of a deleted row (`loomem-core/tests/contradiction_tombstone_filter.rs:141-171`). The guard is right about the write it protects and leaves nothing that remembers the deletion: the same value stored again is a new live chunk. A value-keyed record beside the soft delete would let the dedup keep ignoring the row and still refuse the value.

The absence matters most where it co-occurs with **automatic re-derivation**,
which is now the common case. CowAgent re-distils `MEMORY.md` nightly from
retained daily files. Atomic Agent re-clusters. Magic Context and Redis Agent
Memory Server both extract on a schedule from retained history. OpenClaw's
forget tombstones the session rather than the claim, so the same sentence from
another session is learned again. In each, "forget that" is a
statement about the present that the next background pass is free to undo.

[llm-wiki-memory](../../systems/llm-wiki-memory/) shows the limit:
operational supersession can archive an old leaf but cannot prevent the same
rejected content from being distilled again.

[Memanto](../../systems/memanto/) shows that a *resolution* is not a tombstone
either. Its conflict workflow ends in a human choosing `remove_both`, which is a
deliberate, reasoned, human judgement that two memories are wrong — and it
deletes them. The next night's extraction pass runs over the same sessions with
nothing to consult, so a carefully made correction can be undone by a
scheduled job. The lesson generalizes: the quality of the *decision*
does not matter if the decision leaves no trace the write path can check.

[Memora](../../systems/memora/) shows the two halves side by side. Its
supersession pass classifies memory pairs into a defined vocabulary — including
`contradicts` as an edge between two named memories — and hides rather than
deletes the superseded row, so the decision is reversible; that edge is between
two *ids*, and rich relation modelling is not by itself negative memory.
Retirement is the value-keyed half. It writes a `tombstones` row keyed on
`content_tombstone_hash(content)`, which normalises case and whitespace, with no
foreign key, so the schema comment's *"Tombstones survive the deleted row"* holds
literally; both automatic ingest paths consult it — `absorb_memory` skips a
tombstoned digest and records `action: tombstoned` with the retirement reason,
and import skips the entry. `memory_create` is exempt by design, so the gate
binds the automatic paths and not the operator, and a paraphrase has a different
digest and passes.

**[Memora Engine](../../systems/memora-engine/) is both near-misses at once.** Its
deduplication is MemoryOps AI's lookup — lowercased, whitespace-collapsed text
compared against memories with `status: 'active'` — and its conflict pass is
AIMAOS's reversal: a model classifies a new memory as superseding an older one,
and a guard allows that only when the new memory is the newer. A superseded value
repeated in a later conversation is not active, so it is stored as new, and being
newer it is eligible to supersede the correction. What it keeps is better than
either: a `SUPERSEDES` edge with the model's stated reason and the loser's row
intact, which is the record this page asks for, keyed on memory ids rather than
on the value. And its committed evaluation is the MemoryOps benchmark's shape —
a superseded memory must not reach the top five, asserted over full result sets
— which proves the read half and never re-asserts the value.

**[Memory Garden](../../systems/memory-garden/) consults its rejection and keys it
on the wrong thing.** A person who denies a proposed change in their own views
leaves a reviewed discovery that every later scan checks before writing the same
pair again — the consulted form this page argues for. The key is the pair of
source-atom ids, and an atom's id hashes its note's whole-content revision, the
importer version and its position. Editing any line of either note reissues every
id in the file, and the denied pair is eligible again. A living notes vault is
edited constantly, so the rejection decays exactly where it is needed. Keying the
check on the normalised text of the two statements would make it the value.

**One sighting outside the corpus, because of where it was found.**
`os-factory/har` is a harness for running coding agents in isolated worktrees —
no memory in it, no report, [recorded as an
exclusion](../../appendix/#known-limitations) — and its
Mission Control dashboard carries an `UnregisteredRepository` table whose schema
comment reads *"Paths removed via unregister — blocks auto-sync re-registration
until force register."* The delete path writes the path into it before dropping
the row; the register path consults it on every write and refuses with a 409
unless the caller passes `force: true`, which deletes the tombstone as the same
act that overrides it. That is the consulted form, with the audited-override
shape this page's tradeoff list asks for. It goes one step further than any
holder above: the client handles the 409 by dropping the path from its *own*
local registry, so the sync loop stops re-asserting instead of failing at the
gate forever — a tombstone that quiets the writer rather than only refusing it.

Two things to take from that and one not to. The failure it closes is the one
named at the top of this page — a periodic pass re-reading an unchanged source
and restating what a person deleted — which is why a `deleted_at` on the row
would not have worked and somebody noticed. It is keyed on a filesystem path, so
it never meets the normalization problem that defeated Verel's round 9 and
Memori's key; this is the pattern on easy mode, and the easy mode is where it
gets built. Its tests came a release after the mechanism: one file asserts the
server's 409, another that the client drops the path on it. The mechanism is not hard. It is reached when a concrete
re-assertion loop makes the need undeniable, and memory systems have exactly
that loop and mostly have not noticed.

[Noosphere](../../systems/noosphere/) implements the form this page argues for,
and it answers a question a plain digest never has to.
Its key is an **HMAC** of the capture, not a plain digest — so rotating the
secret would make every stored key uncomputable from new input and silently
readmit every value the system had ever refused. The check therefore computes
the candidate's digest under **every retained key version** and matches the
tombstone against the whole set, with the reasoning in the comment: *"A
tombstone from any retained key version blocks recreation. Historical keys
remain in the bounded keyring until their tombstones and source TTLs have
expired."* The check runs inside a serializable transaction after the lineage
rows are locked, and the write is refused with a 409.

**If your value key is derived under a secret, this is a fifth property the
strong form needs**, and it is invisible when it fails: the tombstone table
stays full, the check keeps running, and nothing ever matches again.

Its tombstone also carries a deliberate **expiry**.
Retaining the historical keys is what makes the check work, so the keyring is
bounded by the tombstone's ninety-day TTL. That is a defensible trade for a
privacy revocation whose source data expires anyway, and it means the guarantee
is *not again for ninety days* rather than *never again* — a distinction worth
making explicitly wherever this shape is copied.

**[ShellBrain](../../systems/shellbrain/) has the collided form on one record type and not on the one that matters most.** `add_claim` looks up a concept claim by `(repo_id, concept_id, claim_type, normalized_text)` with no status predicate and returns the existing row, backed by a total unique constraint, so a claim its librarian marked `wrong` stays `wrong` when re-added — and the new evidence is attached to it as `supports`; no comment claims this and no test pins it. Relations, groundings and memory links use partial unique indexes on `active` instead, and memories have no value key at all. Worse for memories, the librarian's duplicate search is the same read that hides `wrong` rows, so the rejection is invisible at the moment it would be consulted.

**[HiveMind (projectmentor)](../../systems/hive-mind/) gets the collision from content addressing and the suppression from a projection.** Facts are identified by their exact text: `persist_fact` maps a new entry whose `content` matches an existing row onto that row, as corroboration (`hivemind/parts/04_projection.py:55-67`). An owner-signed `retract` names one entry, and `_content_evidence` resolves it to that entry's text and sets `forget` on the text, so every row and every later assertion of the same string projects to `FORGET_FLOOR`, -1.0 (`:1158-1201`). Every default read keeps rows at or above zero. No table holds the rejection: the journal entry is the record and the projection is the consultation. Two limits come with that design. The key is the literal string, so a trailing period makes a new fact. And the journal is replicated and append-only, so the forgotten text stays on every device, one `--min-confidence -1` away from the agent.

### The tombstone that must not retain what it protects

A tombstone that stores the value in order to key on it is fine for a rejected
fact. For an erased *person* it is a
contradiction: a record whose purpose is to prove someone was removed, holding
their name.

[Fireweed MCP](../../systems/fireweed-mcp/) keys on a digest instead.
`name_fingerprint` is a SHA-256 over the whitespace-normalized lowercased name,
written into the durable `ERASE` ledger event as `subject_name_hash`, and the
write gate hashes the names in an incoming claim to compare. The refusal still
works — an identical claim naming the erased subject is turned away with
`previously_erased` — and the store holds no copy of the name to do it. The cost
is the ordinary cost of a digest key: it matches exactly or not at all, so a
spelling variant walks straight past, which is the limitation every exact-match
key has and is merely more visible here.

**The second half is what makes it a tombstone rather than a ban, and it is the
part to copy.** `acknowledge_erasure=true` admits the claim anyway. The stated
reason is specific to the subject matter and worth quoting, because it is the
argument against the strongest form of this pattern in the one domain where the
strongest form is wrong:

> *"erasure is not a permanent ban on a person ever being mentioned again —
> someone may lawfully re-consent, or the same name may be a different person.
> The requirement is that re-admission be a DECISION SOMEONE MAKES, recorded as
> such, rather than something that happens quietly because nothing was looking."*

Two committed tests hold both sides: one asserts the identical claim is refused
after an erasure, the other asserts it is admitted with the acknowledgement. A
suite carrying only the first would pass on a store that had stopped accepting
writes at all — the same trap this atlas keeps finding in exclusion tests that
never assert anything is still returned.

**[ZizkaDB](../../systems/zizkadb/) takes the other branch: its erasure keeps the trace and neither the value nor a digest of it.** `forget` selects events whose top-level data key equals the given value, deletes them and their vectors, and leaves a tombstone of each row's chain link and checksum (`core/api/memory.py:366-415`). The value is logged only as the first 12 hex digits of its SHA-256, and no table stores it. Nothing refuses the next event carrying `user_id = alice`, which is stored and served as though no erasure had happened. That is the price of retaining nothing about the subject, and it is why the mark is withheld.

[Luna](../../systems/luna-local-agent/) claims the digest's property without the digest's strength. Its design comment says the fingerprint keeps *"Never the words"*, and each hash covers one stemmed dictionary word under a salt that is a constant in the source (`mind/forgetting.py:9-11`, `:95-96`). Hashing a system word list recovers the stored set for *"Ryan works at the bakery"* as `work` and `bakery`. A word-level key is what lets the match survive rewording, and it is also what makes the record readable.

[Renor Engine](../../systems/renor-engine/) keeps a digest of the event rather than of the value. Its erase rewrites the ledger so that a retired fact's event becomes `original_digest`, the SHA-256 of the whole event, beside the ids it had closed, and its retire and restore events are dropped (`src/memory/lifecycle.ts:1907-1912`). That proves an erasure happened without keeping the value, and it cannot match anything: a new event saying the same thing has a different id and time, and `rememberCritical` never consults `retired_facts` or `erased_facts` before storing. Retirement, the reversible step, is keyed on the event too, so the same statement saved after a retire is a new current fact.

[Geniuz](../../systems/geniuz/) takes the same branch for images and tests it as intended. Its owner-only withdrawal keeps the image's row so the memories that showed it can say an image is unavailable, and erases the bytes, the SHA-256 and the size together. A CHECK constraint requires all three to be absent once `withdrawn_at` is set (`schema/schema.sql:119-135`, `src/db.rs:1757-1818`). The hash was also the deduplication key, so nothing remains to match. The withdrawal test asserts that the same bytes kept again come back as a new image with a new ID: *"the hash went with the bytes"* (`src/db.rs:2070-2072`). Note text has no withdrawal at all.

[CheeseDB](../../systems/cheesedb/) salts every content digest, so the value cannot become the key. Each record's SHA-256 covers 16 random bytes before the data (`internal/record/record.go:143-170`), and a recall is a RECALL record naming a target id. The engine refuses a memory built on a recalled parent (`internal/ledger/state.go:426-441`), which stops re-derivation through the recalled lot and not through the same text added as a new one: `AddLotIn` checks the source type and scope and reads nothing of the content (`internal/ledger/ledger.go:271-292`), and the CLI's `learn` extracts from the new lot again.

### The refusal that reaches the inference

[RCK](../../systems/rck/) is the instance that closes the loop this page has
been leaving open. Its denial is an ordinary row — `deny(kb, s, r, o)` writes
`(X, NOT_R, Y)` into the same substrate as any assertion, so it survives, merges
and replays by machinery that already exists, with no second schema and nothing
to keep in sync. The module draws the distinction the design turns on before it
writes a line of code: a negative fact is *"positive certainty about
non-membership"*, which is *"structurally different from 'we don't know'"* and is
handled by a separate epistemic state.

**What is new is where the lookup runs.** Every tombstone above guards a write
path or filters a read. RCK offers a read filter the caller has to apply — no KB
query invokes it — and checks the same denials automatically on the two
paths that *manufacture* facts: `chain_induction.py` calls `denied_pairs_for`
before an induced fact is accepted, and `rule_instantiation.py` calls it at a
score floor before a rule fires. So the refusal is not defeated by the system's
own derivation — the answer you rejected cannot be re-derived from the facts you
kept.

That is the gap most of this page's instances have. A
store with any inference step — a consolidation pass, a rule engine, a summariser
— can regenerate a rejected value from material that was never itself rejected,
and a tombstone consulted only at ingest will not see it. Perseus Vault reaches
the same problem from the other direction and solves it by *lineage*, suppressing
a derived record whose source was rejected; RCK solves it by *predicate*,
refusing the derivation before it produces the record. Lineage catches what was
already built; the predicate check stops it being built. A store that derives
wants one of the two.

The committed test is the shape this page asks for — `deny`, then assert the
denied object is absent while a legitimate one is present, with a separate
passthrough case establishing the filter returns candidates when nothing is
denied, so neither half can pass vacuously.

### The one that answered the question three times, in three stores

[breadcrumbs](../../systems/breadcrumbs/) reaches the value-keyed question three
times in one repository, answers *no* for one store on grounds this page has to
take seriously, and *yes* for the other two. All three answers are in the same
repository and none is a compromise.

Take the *no* first, because it is the argument. The conclusions ledger's
correction model is ordinary supersession: a newer JSONL line names the
older one through `obsoleted_by`, keyed on the record. What is not ordinary is
that it ships a committed test asserting a superseded entry must not win
retrieval — and a second one pinning why that test keys on the supersession
marker rather than on the value. From the fixture comment:

> "The revert case: a value flips A -> B -> A. Both earlier entries carry
> obsoleted_by; the final entry RESTATES the original value as a new current
> entry."

A value-keyed tombstone would suppress that final entry, which is legitimately
current. The reasoning is correct for the store it is defending: entries are
hand-authored, so a value only reappears because a person decided it was true
again, and that decision should win.

**The reasoning stops holding the moment anything re-derives entries, and the
same repository documents that case.** Its provenance doc describes a backfill
pass mining facts out of git history, and its schema doc records what happened
when one ran: the backfill *"swamped the session-verified entries and wrecked
lookup precision."* A re-mining pass that re-derives a fact somebody already
retired writes a fresh line with a new date and walks past every `obsoleted_by`
in the file — which is exactly the laundering path Verel's red team found, minus
the adversary.

**Its engine tier gives the *yes*, and it is a clean instance.**
`reject_fact(category, key, value, reason)` writes `.memory/tombstones.json`
keyed by `category/key` and then by the rejected value itself, deletes the fact
entry if that value is the one held, and logs a `REJECTED` episode.
`store_fact()` reads the tombstone file before it reads `facts.json` and raises
when the incoming value matches — *"a rejected value may not be silently
re-asserted"* — and `lift_tombstone()` is the deliberate way out, requiring its
own reason and logging its own event. An empty reason is refused on either call,
on the stated parallel that *"an unexplained rejection is as unauditable as an
unexplained verification"*. Seven selftest checks pin the behaviour, including
that a different value under the same key still stores and that a rejection
naming an alternative cites it in the refusal.

**Its memory desk gives a second *yes*, keyed on key and answer together.**
`mem reject "<key>" --reason` removes the index row and appends the key, the
retired answer, the reason and the date to `tombstones.tsv`; `mem check` fails
in CI when that key returns carrying that answer, a different answer under the
same key passes as a correction, and the gardener's `promote.py` refuses a
matching candidate before it writes. It guards curation rather than capture:
`mem add` never reads the file, the tombstone holds the canonical key only, so
an entry keyed on the retired row's old alias passes, and the gardener's
case-and-whitespace normalisation is looser than `mem`'s token one, so a
punctuation variant is caught only by the `check` after the write.

Note what the answers do *not* do: reconcile. The engine, the desk and the
ledger are separate stores with separate write paths, and nothing in the ledger
tooling consults either tombstone file. So the backfill hazard the project documents —
`PROVENANCE.md`'s mining pass, `CONCLUSIONS_TEMPLATE.md`'s record of one that
*"swamped the session-verified entries"* — sits on the side that answered no.

The general lesson survives the split intact, and it is sharper for having both
halves in one repository. The value-keyed form is unnecessary *while every write
is a human decision*, and that condition is a property of the write path rather
than of the store. Any system here that adds model-driven extraction to a
hand-curated ledger crosses that line without the schema changing, and nothing
signals the crossing. That is a better argument for the pattern than a
prevalence count, and it came from the project that stated the objection to it
best.

**And then there is the case that derives this page's thesis from first
principles.**
[memoir](../../systems/memoir-cli/) publishes a format spec whose merge section
derives the mechanism from first principles, for the reason this page states in
its intent: under union-by-identity across replicas, *removal cannot be an
absence*, because any replica still holding the item re-unions it on the next
merge. So a removal must be a record — and the spec gets the hard half right,
which most implementations do not. **The record must be monotonic and
date-independent.** If either side of a merge carries `hidden: true`, the merged
copy carries it *regardless of which copy has the newer date*, because
tombstoning legitimately does not touch the item's date and the tombstoned copy
therefore usually *loses* the newest-wins comparison. *"Suppression must be
monotonic or it is not suppression."* The implementation matches: `unionByText`
resolves by date, then makes a second pass re-applying the tombstone from the
losing copy onto the winner, and partitions tombstones out of the visible cap so
a suppression cannot evict a live memory while enforcing itself.

It then splits the mechanism in two, which the tradeoff list above implies. A suppressed decision gets an **absolute**
tombstone because the text is junk permanently; a completed action gets a
**temporal** one, suppressed only against copies whose `added` predates the
`done_at`, because *"'Fix the flaky test' can legitimately be finished and later
added again."* **"Implementations MUST NOT substitute one class for the other."**
That distinction is the answer to the objection that a value-keyed tombstone is
too blunt for anything that can recur.

The absolute one has a writer for a person and one for the model.
`memoir forget "substring" [--purge]` resolves the decision, states that hiding
cannot be undone, and calls `hideDecision` to set `hidden` and `hidden_at`, with
`--purge` redacting the text while keeping a sha256 identity; the MCP tool
`memoir_forget` reaches the same `hideDecision`. Downstream, three read paths
filter it, the validator enforces its timestamp by spec section number, and a
test asserts its exclusion at three surfaces including a live protocol call. The
limit is the key: retraction is keyed on the decision text, so a paraphrase of a
hidden decision is a different identity and is not suppressed. Read it as
evidence that the idea is reachable by reasoning rather than by a red team.

[Open Second Brain](../../systems/open-second-brain/) is an independent arrival
with a **scope dimension**, which is this page's standing objection answered in
code. Its nightly consolidation pass promotes repeated
corrections into preferences; `o2b brain reject --reason <text>` retires one and
writes `user_rejected_reason` into the retired file — set *only* for a user
rejection and left undefined for the automatic retirements beside it. On the next
pass that retired rule becomes a **suppressor**: signals on its topic are
swallowed before candidate planning, with the reasoning in the source — *"the
user explicitly rejected the rule — re-growing it from fresh signals is exactly
what they were asking us not to do."*

Three details are worth taking. **The block is scoped rather than blanket**: an
unscoped suppressor swallows every signal on the topic, a scoped one only signals
sharing its scope, and a signal carrying no scope matches an unscoped suppressor
but never a scoped one — so a rejection in one project does not silence the same
topic everywhere, which is the tradeoff this page lists third. **Non-matching
signals fall through** and stay eligible for candidate planning, so the tombstone
narrows rather than closes the topic. And **every suppression emits an event**
naming the retired rule and the reason, so a refusal is visible to the user whose
rejection caused it — the answer to a tombstone that silently swallows input and
is indistinguishable from a bug.

What it does not have is a lift. `user_rejected_reason` arms the suppressor
permanently and nothing found removes it short of hand-editing the retired file,
which is the expiry problem this page's tradeoff list names and which most
implementations here also leave open.

[Velantrim Crystal](../../systems/velantrim-exocortex-crystal/) shows where the
boundary of the pattern runs, because it has two records that look alike. Its
erasure writes a content-free receipt with a hash of the erased claim, and no
write path reads that hash: a deletion receipt, which proves removal and cannot
say what may not return. Its immune memory (`core/immune.py`) is the tombstone:
a table of rejected claim patterns keyed on the normalized text, recorded by a
curator or by the strict ingest path, and consulted before the truth gate by
ingest, import and the review diagnosis, so a claim containing a recorded
pattern is refused with the reason `Immune:`. A force approval with a named
actor and a reason gets it past only as `CURATOR_OVERRIDE`, a status strict
grounding refuses, and a curator's `immune forget` lifts the pattern under an
audited event. The two tables have no edge between them,
which is the first tradeoff on this list in its plainest form: erasing a claim
for being wrong does not record it, and recording it does not erase it.

[Scope Recall](../../systems/scope-recall-hermes/) keys its suppression on the claim rather than the row. `_inherits_suppression` runs inside `put_source` for every incoming source event and asks whether the text contains a suppressed claim's subject, predicate, `value_text` and every one of its conditions in the same scope; the claim's head version must be `active` or `disputed`. If it does, the event is written already suppressed, and a claim derived from it is suppressed with it. So a statement suppressed once and said again in an unrelated later turn does not return. The match is literal containment, so a paraphrase passes. The one committed test restates the claim in a source that also cites the suppressed source, which a separate rule, `link_source`, suppresses on its own, so no test isolates the value-keyed rule.

[Uteke](../../systems/uteke/) records the tombstone only when the reason says the value was wrong. A forget or supersede with the reason `wrong` writes the SHA-256 of the value's normalised text — NFKC, lowercase, invisible characters removed, whitespace collapsed — to `rejected_values`, and `commit_memory`, the step every memory insert passes, refuses a match; update and the structural import check it too (`crates/uteke-core/src/tombstone.rs:35`, `:62-116`, `crates/uteke-core/src/operations/write.rs:437`). An ordinary forget records nothing, so the dedup gate's skipping of deprecated rows lets that text return as new. A test asserts the tombstone survives the thirty-day prune. Two paths leave a gap: `undo_supersession` restores a row superseded as wrong and leaves its tombstone standing beside it, and documents are never checked.

[Utopia](../../systems/utopia/) writes the *triple* rather than the row: rejecting a queued fact inserts `(kb_id, subject_id, predicate_id, object_id)` into `rejected_facts`, and `pending::propose` runs that lookup — after checking whether the claim is already asserted or already queued — before creating any new proposal. Because entity resolution maps the same name to the same row, a re-extraction of the same sentence hits the key rather than re-asking. It is also the clearest illustration on this page that a tombstone's value is bounded by where it is consulted: only documents belonging to the implicit memory source reach `propose` at all, so an uploaded PDF restating a rejected triple writes it straight to the ledger, and the table has no `object_value` column, so a rejected salary blocks nothing. Both limits are argued in the source — keying attribute facts on `(subject, predicate)` would turn *this salary is wrong* into *never mention salary again*.

[Signet AI](../../systems/signetai/) ships a table named for tombstones and a route named `/tombstone`, and neither is this pattern. The table is keyed on agent and session with removed paths — a record of what the rolling memory-file window dropped, so a privacy removal survives a re-index — and the route forces a soft delete. Nothing is keyed on the rejected value: the uniqueness index and the dedup lookups both filter out deleted rows. The retention worker copies a row it hard-deletes after thirty days, content hash included, into a cold table that only a repair statistics route reads, so the hash survives and the write path never consults it. The consequence is sharper here than in most systems that lack the pattern, because the same store runs a background pass that re-derives beliefs from evidence: a value the user forgot is accepted as a new memory the next time it is said, and the next dreaming pass may cite it and re-assert the claim it was removed from.

**[GrayMatter](../../systems/graymatter/) builds the durable half and skips the value-keyed half.** Its supersession marker excludes a fact from recall immediately and unconditionally, before any signal is scored, and the update path latches it — when the stored fact is retired and an incoming snapshot is not, the write is dropped, so a consolidation cycle holding a pre-retirement snapshot cannot resurrect a corrected value. That is more retirement durability than most systems here manage. What is absent is anything keyed on the value: the write path performs no exact-text lookup, no similarity query and no history check, so a forget followed by the same sentence stores a second live fact at full weight. The pattern's distinction is visible in one repository — a record-keyed retirement engineered carefully, and the re-assertion it cannot see.

[marm-memory](../../systems/marm-memory/) arrives at the pattern from a place most of the corpus does not: not a claim extractor that might re-assert a corrected fact, but a derived graph its own product tells you to throw away and rebuild. Removing a concept writes its name into a suppressions table *before* it deletes the entity row, so the record is keyed on the name in its scope; name resolution follows the alias chain and then returns nothing for a suppressed name, and the build engine skipping that result is the only place the reading is used. What makes it a clear worked example is the table list in the reset: a full rebuild drops entities, relationships, code links, build runs and schema metadata, and leaves aliases, suppressions and dismissals standing. The committed test does the thing the pattern is for — remove, reset the whole graph, assert the name still resolves to nothing. The limit is worth stating beside it: the mechanism covers the *derived* layer only. A memory row is hard-deleted with nothing left behind, so the same text logged again is stored as new, and the entity gets suppressed on its way back out while the sentence that produced it does not.

[Lobu](../../systems/lobu/) carries the mark on its identity graph and the record-keyed kind on its events, and the contrast is the instructive part. A delete appends an empty event whose supersedes pointer names the target, a partial unique index permits one superseder per target, a trigger blocks a top-level delete on the events table, and the current-records view removes the target from every recall arm — a clean, durable retraction of a *row*, and nothing keyed on the text, so the same content saved again becomes a new live head. Identity links are handled differently. A link between two records that a person rejects, or a live one a person withdraws, is remembered by the normalised pair and the evidence that supported it; an agent or automation proposing the same pair without new evidence is answered `suppressed`, new evidence routes the proposal to a person, and a guard trigger refuses deletion of the withdrawal record while both records exist. That is the pattern, scoped to one kind of assertion: the key is "A is B", so a fresh proposal record walks into the refusal rather than past it, though recreating either record under a new id escapes it. One layer over, field controls mark a field human-owned and block an automation's write to it indefinitely — a refusal of the *field*, not the value, so it prevents silent application and not re-assertion.

[create-context-graph](../../systems/create-context-graph/)'s session connector gets most of the way and stops at the key. A corrections pass reads a user turn matching one of ten patterns, writes the preceding assistant turn as an alternative carrying a not-chosen flag and a reason, and links it as rejected from a decision — a durable, reasoned record of a value a person rejected, which is more than most of the corpus has. Its name is derived from the session id and the message's index in the transcript, so importing a second session in which the model proposes the same thing creates a second node and consults neither. The distinction this page draws — keyed on the record versus keyed on the value — is the whole difference here, and it is one hash function wide.

[elizaOS](../../systems/elizaos/) is a near-miss that came close to having
built it by accident. It already computes the key: `normalizeFactTextKey`
canonicalizes a claim to lowercase, letters and numbers only, whitespace
collapsed, unicode-aware — and `findEquivalentFact` looks that key up against
the recent fact window, scoped by room and entity, before every fact insert. It
also already has a retirement state that every read path respects. The two are
one `continue` apart: the dedupe loop opens with
`if (!isActiveMemoryEvidence(candidate)) continue;`, so a retired row is skipped
as a match candidate and the identical normalized text is written again as a new
fact with a new id.

That leaves the system where this page's problem statement starts. Deletion is
real — `runtime.deleteMemory`, an agent action and a `DELETE` route — and so is
evidence-linked retirement, and both are keyed on the record, so *"forget that"*
survives exactly until the next message asserts the claim again. The change that
would close it is unusually small for this corpus: write the canonical key the
dedupe already computes into a rejected-values table, and consult it in the loop
that already skips inactive rows. The one argument for the current behaviour is
that fresh evidence arguably *should* revive a claim — which is the tradeoff this
page's *Tradeoffs* section names, and nothing in the repository states it as a
decision.

**[pi-jarvis](../../systems/pi-jarvis/) keys its tombstone on the slot a fact occupies, and its tests assert that choice.** A note's id is a SHA-256 of its scope, project and normalized title, and a forget writes that id into `tombstones`. Every automatic save with the id returns `forgotten`, and only a person's `remember` command lifts it (`memory-store.ts:90-95`, `:491-499`). A rename tombstones the old title in the same transaction. The committed test saves a changed body under a forgotten title and asserts the refusal (`test/memory-store.test.ts:181-182`), so the record refuses the slot rather than the value, and the same fact under a new title is a new identity. **Key the tombstone on what a writer will re-assert, and decide whether that is the title or the body.**

**[Hy-Memory](../../systems/hy-memory/) stores a forget request as an ordinary fact, and only derived artifacts read it.** An extracted fact such as "the user asked the assistant to forget that they like hiking" is detected by regex, its target terms are extracted, and in ultra mode the balanced-catalog and specific-supplement builders suppress entries matching them while System 2 retires matching schemas (`hy_memory/pipelines/balanced_catalog.py:76-237`, `hy_memory/pipelines/system2_agent.py:1800-1875`). All three are behind flags that default to `false`, and the System 1 extractor and reconciler that would re-assert the value never consult a marker. MemHub, in the same repository, keeps its memories in the SDK and sets none of the flags. **A value-keyed record consulted only downstream of the write that re-asserts the value is a filter, not a tombstone.**

**[Cindy](../../systems/cindy/) keeps a value-keyed rejection for skill drafts and none for memories.** When a person declines a candidate skill, the nightly routine stores the candidate's title in `declined` and drops any later observation with that exact title before it reaches the candidate list (`apps/desktop/src/main/maker-ipc/botNightlyLearning.ts:553-560`, `:646`). It is consulted, which is the form this page argues for, and it is narrow: keyed on a model-written title, capped at 40 entries, and read by no other skill writer. Memory has nothing of the kind. `memory_delete`, consolidation and the nightly delete unlink the shard, and the next `memory_write` of the same claim lands as a new file.

**[Graphicle](../../systems/graphicle/) keeps two durable rejections, both keyed on a record.** A forgotten connector document leaves a hash of connector and document id in `am_forgotten_sources`, which every import consults, so a resent document is skipped and the later turns of a forgotten session are blocked before they exist (`crates/graphicle/src/deletion.rs:242-276`, `crates/graphicle/src/connectors.rs:440`). A rejected claim keeps its `am_claims` row, whose id is the sha256 of the scope and the whole claim object, so the identical proposal replays as rejected (`crates/graphicle-memory/src/semantic.rs:183`, `crates/graphicle/src/claims.rs:58-66`). The same text under a new document id, or the claim reworded or citing another quote, is a new source or draft. **Hashing the evidence into the key turns a rejection into a deduplication.**

**[Friday](../../systems/friday/) gets its tombstone from a dedup lookup that ignores status, on one of its two gateways.** On the opt-in SQLite gateway a fact's id hashes kind, project and text, and a revoke keeps the row. `add` looks the text up across every row of that kind and project, so the same text re-added returns the revoked row as `duplicate` (`storage/local.py:136-155`, `:332-344`). The key is the exact string, the answer misnames a refusal, and no test pins it. On the Compose gateway the duplicate check skips superseded entries, so the same text appends an active copy under the same id (`gateway/main.py:395-401`). **One predicate on the dedup query decides whether a revocation is durable.**

[Zeroshot](../../systems/zeroshot/) gets a value-keyed tombstone without a tombstone table. A discovered lesson's id is the SHA-256 of its canonical scope and its whitespace- and case-normalized recommendation, and retirement keeps the row with a null body at the next revision. A later postmortem that proposes the same advice derives the same id and arrives as an insert expecting no row, which the revision check refuses inside the transaction; a committed test recomputes the hash and asserts the store stays empty. Two limits come with the economy. The key is exact, so a reworded recommendation or a different file list is a new id, and an adapted lesson keeps its first id, so retiring it tombstones text it no longer carries. And the refusal is a transaction failure, not a filter: every other mutation in that publication is rolled back, the retry sees an unchanged snapshot, and the run publishes nothing. The tombstone holds no content, only id and revision.

[Willder](../../systems/willder/) keeps the tombstone for one kind of value, an
erased person, and none for an ordinary deleted fact. `erasure_suppressions`
holds a SHA-256 over org id, kind and the normalized email, full name, contact
id or version id, written before the erasure removes anything
(`services/memory/person-erasure.ts:282-284`). A connector sync loads the list
per item and records a matching item as seen without writing it
(`lib/inngest/connector-text-items.ts:368-378`); an upload extraction and an
import check it too, and the read paths apply it to rows a restored backup
brought back until a re-apply removes them. Like [Fireweed](../../systems/fireweed-mcp/),
the record that protects the person does not retain the person. The limit is
the write path it guards: `memory_ingest` and the app's own ingest are not
checked, on the stated ground that a member or agent naming the person again is
a new act. A fact deleted through the app leaves `memory.delete` audit rows and
a change event keyed on its id, and the same sentence can be written again.

[Rakho](../../systems/rakho/) writes its tombstone from the write gate and not from the delete. A `keep` that the gate refuses stores a BLAKE2b fingerprint of the case-folded, whitespace-collapsed note under the actor, and every later `keep` looks the fingerprint up after the gate, so the text stays refused when the store is reopened with the gate off (`src/rakho/store.py:90-97`, `:108-113`). `forget` has no call to it: a note the user deleted can be kept again at once. The key is the `content` whichever field caused the refusal, so a secret in `metadata` blocks the clean note beside it for good, and the fingerprint of a refused secret is unsalted and survives every forget.

[Synap Core](../../systems/maximem-synap-core/) ships the guard and refuses to run it. `_retired_value_blocks_supersession` blocks a supersession whose new text carries an email address, URL or phone number the user already retired, unless the text signals a deliberate switch back (`synap/cloud/agents/ingestion/storage/coordinator.py:1129-1137`); its docstring cites the case, an old notification email re-asserted by a later extraction retiring the new one. `SYNAP_KU_RETIRED_VALUE_GUARD` is in `CORE_REFUSED_SWITCHES`, so the Core edition stops at start-up when it is set (`synap/cloud/shared/edition.py:224`), and the echo guard beside it is refused the same way. What Core does instead runs the other way: `memories.superseded_by` is `ON DELETE SET NULL`, so deleting the correcting memory makes the corrected one live again, and the graph reopens the records it had closed (`synap/db/core_migrations/002_graph_sync_restore.sql`). A forgotten memory keeps its text in a soft-deleted row that no extraction path consults.

[Mnemonic Proxy](../../systems/mnemonic-proxy/) is the case where a careful hard delete needs the tombstone most. `mnemonic-proxy forget` removes one conversation from every table found in the schema, rebuilds the FTS index under `secure_delete`, vacuums, deletes engine state files and filters the journal, and its test proves no table or file still holds the id. It records nothing about what it removed. Capture is the client's full history on every request, so the client's next request archives the forgotten conversation again, under a new id or under the same one when the client sends a conversation header. A record keyed on the forgotten content, consulted where `prepare` archives, is what the deletion is missing.

**[Mimir's Memory Hub](../../systems/mimirs-memory-hub/) deletes the row and leaves what was built from it.** `forget` removes the memory, shifts every position-keyed index and drops its embedding (`vividmimir/write_mixin.py:491-533`). It does not touch the near-permanent `semantic` copy that consolidation made of a recurring memory, a chunk that absorbed it, or the conversation snapshot written beside it, and no code deletes a snapshot (`vividmimir/neuroscience_mixin.py:368-508`, `vividmimir/persistence_mixin.py:465-470`). The model can tag the same content again on the next turn and it is stored as new. **A deletion has to reach every derived copy before a tombstone is worth adding, or the value returns from a source the tombstone never checks.**

**[LokalBot](../../systems/lokalbot/) keys its tombstone on a digest and writes it only where the person rejects a learned value.** Forgetting a learned Personal Context claim, or dismissing a suggestion, appends a SHA-256 of the case-, width- and accent-folded text, and the overnight writer skips any candidate with that key before saving, on the meeting, typed and work-memory paths alike (`LokalBot/Services/PersonalModel/PersonalClaim.swift:369-374`, `:441-447`). The store keeps no copy of the forgotten words. Three choices bound it. A source deletion retracts a learned claim with no tombstone, by design, so the value may be learned again from evidence that still exists. `update` writes none for the text it replaces, so a value corrected by editing can return. And the ledger expires after 180 days and goes with *Forget everything*. A reworded value passes the exact hash, though the near-duplicate check against current claims does not apply to tombstones.

**[LRC](../../systems/lrc/) keys a forget on the value and spends it once.** A short "forget X" sent to its consolidate endpoint suppresses every existing memory containing X within the same owner and project, and the instruction is deliberately not stored, since its text would match X (`src/v1_api.rs:2821-2839`, `src/memory_store.rs:7455-7499`). Nothing records X afterwards. The batch path that receives the instruction skips similarity merge, so the same text written later is a new active memory. The single-write path does merge, into the suppressed record, which hides the new text by accident rather than by refusal. **A value-keyed forget needs a durable record the writers read, not a one-time sweep.**

[ContextLattice](../../systems/contextlattice/) has the key and not the refusal. A claim's id defaults to a hash of project, subject, predicate and object, so a retracted claim and a later assertion of the same triple land on one row; `upsert` then takes the status from the new payload, defaulting to `active`, and the retraction is gone. The `contradicts` link that `correct --category wrong` writes leaves the target `active` and labels it `contested`. The value-keyed identity is already in place, and the missing piece is a check in `upsert` that keeps `retracted` unless the new write says why it should not.

[ResiMind](../../systems/resimind/) gets a value-keyed refusal from an id. Its lifelong learner names each schema `abstract:` plus a digest of the statement's `lhs`, `rhs` and `variables`, and skips any id the library already holds — *"Includes terminally revoked identities"* — so a revoked rule re-derived from new examples is never re-admitted, and the revocation is saved and re-applied on load (`src/resimind/domains/schema_learning.py:78-79`, `src/resimind/domains/lifelong_math.py:147-152`). Two neighbours show how easily it is lost. The distiller path folds the task id into the digest, so the same identity from another task walks past (`src/resimind/domains/polynomial_learning.py:561`), and `freeze` rebuilds a snapshot from the verified lookup, dropping every revoked record (`lifelong_math.py:157-166`). The key is the anti-unified text, so an equivalent schema written in another operand order is a new id, and no test re-learns a revoked schema.

**[LMC-5](../../systems/lmc-5/) blocks a re-asserted value by accident, and blocks the correction with it.** `memories.content_hash` is unique over title, content and fact key, and `add_memory` returns any existing row with that hash before it supersedes the current row for the key (`src/lmc5/store.py:865-886`). A value once superseded therefore cannot be written again under its key: the write lands on the superseded row, reports `created: false`, and the newer value stays current. It is the value-keyed refusal [MGI-Mind](../../systems/mgi-mind/) builds deliberately, with nothing recording that the value was rejected, so it refuses a legitimate reversal as readily as a stale re-extraction, and a one-word change to the title walks past it.

**[AnythingMCP](../../systems/anythingmcp/) keeps a dismissed skill as the key its generators check.** `knownSkills` collects a case-, accent- and punctuation-folded key of the title and of the instruction of every applied and dismissed skill in a scope, and `insertSkill` drops a model draft matching either; the fixed-error generator skips a dismissed title outright. The record is the dismissed row, so deleting it deletes the refusal, the read takes the newest 1,000 rows by `updatedAt`, a paraphrase passes, and manual creation and the agent's `skills_save_to_workspace` never consult it. The same repository carries the near-miss beside it: a learning lesson is unique on its text hash, and re-recording a rejected one sets it back to draft, so the key that would refuse the value is the one the writer uses to revive it.

[Engrama (scops)](../../systems/engrama-scops/) makes the title the value by construction. Each reflect detector builds an Insight title from the entities of the pattern and leaves the counts out, a test pins that a fourth member does not change the title, and both reflect entry points drop a draft whose title is dismissed or approved in the caller's scope before the merge (`engrama/core/reflection.py:9-12`, `:82-93`, `engrama/adapters/mcp/server.py:2853-2901`). The refusal is the dismissed row, so it covers only reflect's own proposals: `status` is not a reserved key, so `engrama_remember` can rewrite the row, and a fact the agent re-asserts after `forget` is an ordinary merge.

[IBEX Harness](../../systems/ibex-harness/) shows erasure and a value tombstone pulling in opposite directions. Its forget sets a terminal `tombstoned` flag a trigger refuses to clear, replaces the content with `'[forgotten]'` and the `content_hash` with a random value, deletes every child row, and bumps the source session's revision so an in-flight extraction from that session cannot write again (`services/memory/app/lifecycle.py:150-213`). That fence covers one session's queued work; the value itself is gone, so exact dedup cannot match it and a later session, an MCP `write_memory` call or the HTTP API stores it again. A product that must both erase and not relearn needs a keyed hash of the forgotten value kept apart from the content.

[Recall (Polign)](../../systems/recall-polign/) keys its retraction on the value and lets the next assertion override it, on purpose. `forget` appends an event holding subject, predicate and value, and the fold drops that value (`internal/engine/store.go:437-534`, `internal/engine/event.go:293-303`). A later assertion of the same value is applied after it and held again; the test `TestReassertionAfterForgetting` requires exactly that, and the text forget tool tells the model *"remembering it again brings it back"* (`internal/engine/store_test.go:283-300`, `cmd/recall/mcp_text.go:65`). The record a tombstone needs is already in the log, keyed the right way. What is missing is a write path that reads it: the extractor, the replay of a recorded extraction and a backdated import all assert past it.

**[Kenfold](../../systems/kenfold/) keeps the rejected row and reads it by value, from one writer.** `Reject` and `forget` set a memory `deleted` and leave its generated `content_key`, which folds case, every Unicode space and trailing punctuation, and `SeenContent` returns any row in the scope with that key in any status; the extractor skips a candidate it finds (`internal/store/extraction.go:142-161`, `internal/extract/worker.go:139-147`). A worker test re-extracts a rejected codebase memory beside three new ones and counts it skipped. The record is the rejected row itself, so the refusal is exact-match only, `export --active` drops it, and the agent's `remember` path checks active and proposed rows and never deleted ones, so an agent re-asserting the rejected value stores it, active at once unless it is typed as a preference.

**[Engram (macayu17)](../../systems/macayu17-engram/) gets a meaning-keyed refusal by accident, from one missing predicate, and keeps it only while it is the nearest row.** The dashboard's Forget sets a fact `rejected` and keeps the row and its embedding. `store_memory_with_deduplication` looks up the single nearest row in the project with no status filter, and an extracted fact whose nearest is a rejected row above 0.8 cosine is passed to `propose_revision`, which excludes rejected rows and so skips it (`api/services/deduplication.py:30-55`, `api/services/revisions.py:26-31`). Three things leak. A closer live memory takes the `LIMIT 1`; reconciliation, which runs first over approved and pending rows only, can route the value into a proposal on another memory; and a manual add near the rejected row overwrites its text and stays rejected. No test pins any of it. **Query rejected rows on their own before the live-row lookup, or the tombstone depends on what else is nearby.**

[Walrus Memory](../../systems/walrus-memory/) names a record-keyed table `memory_tombstones` and uses it well for what it is: `forget` tombstones the deleted rows and every non-terminal job in the namespace in one transaction, and every insert path refuses a row whose job id is tombstoned, so a worker finishing after the forget cannot land the memory. It is not this pattern, and the code says so in the other direction. Forget NULLs the idempotency key on purpose so that analyzing the same text again is a new write, and restore re-indexes the same blob under a fresh uuid, which the id-keyed tombstone cannot see.

[CROW (llm-wiki-v2)](../../systems/llm-wiki-v2/) writes a tombstone on every `forget` and keys it on the hash of the memory's key, and it exists to finish the delete, not to refuse the value. It is durable before anything is deleted, so a purge cut by a crash is completed by whichever process next holds the journal's lease. The filer's docstring then says *"an entry of the same key written after it is a new memory"*, and `Wiki.remember` never reads it (`src/llmw2/filer.py:390-394`, `src/llmw2/wiki.py:2251-2265`). The deletion is as thorough as any in the corpus, and the next remember of the same text files it again.

[Senrelay (ContextCore)](../../systems/contextcore/) tombstones on deletion and keys the record five ways: the raw content hash, a whitespace-folded hash, a canonical key over category, normalized title and claim, a category-agnostic key, and a title-free claim key for claims of 12 or more normalized characters. It writes them for the current body and for every stored version. Create, update, the agent reconciler, background distillation, agent summaries, document import, version restore, relation creation and every retrieval read consult the set, and a test re-submits a deleted decision as a preference with extra spaces and asserts nothing is saved. Two limits are instructive. Every key includes the project id, so a value deleted in one project is not blocked in another. And no path removes a memory tombstone, so a person who deletes a rule cannot later re-create it in the same words from the workbench either.

[IronRAG](../../systems/ironrag/) is the deliberate opposite, and its reason is a good one for a mirror. Deleting a document soft-deletes the row and releases its external key, because the active-only unique index otherwise held the key for a projection left behind, *"and a periodic connector loses the same pages on every pass"* (`apps/api/tests/it/document_external_key_reclaim.rs:1-16`). Every suppression in the tree is keyed on a document, a revision or a session. So an agent that deletes a connector-synced page has removed one copy, and nothing stops the next ingest of the same key or the same text from creating a new document.

**[GURU](../../systems/guru-unus-lumen/) has the right key and no check.** Facts are identified by the SHA-256 of their text, and a delete keeps the row in place as `Archived`, so the record of the deletion is keyed on the deleted value. The curate executor's Upsert replaces whatever row holds that id without reading its lifecycle, and the 15-minute extraction pass dedups against the live listing, which excludes archived rows, so a fact a person deleted is written back to active the next time the model words it the same way (`cerebrum-curate/src/lib.rs`, `HiveMindWorker.kt`). Half of a tombstone is free with content addressing; the other half is a read in the writer.

**[Mnemosyne OS](../../systems/mnemosyne-os/) refuses a forgotten value by accident, and refuses the person with it.** `create_memory` looks up `sha256(content|category|user_id)` with no test on `is_deleted`, and the partial unique index covers deleted rows, so the same text written after a delete returns `duplicate` with the deleted id and stores nothing (`main.py:838-865`, `:902-908`). Neither delete, purify nor update clears the column, so an edited row also absorbs a rewrite of its old text. It is an idempotency key, not a refusal: a deliberate re-add is refused the same way, a paraphrase or another category passes, session rows add the session id, extracted facts carry no fingerprint, and compaction's hard delete releases it. The provider's mirror of Hermes's memory tool shows the cost: replacing a value and then replacing it back leaves no live copy. [LMC-5](../../systems/lmc-5/) has the same shape.

[SGME](../../systems/sgme/) keeps the rejected row and hides it from exactly the reads that would stop it returning. A user correction or `memory_reject` sets `status = 'rejected'` and leaves the text in place (`sgme/data/memory_dao.py:400-425`). The write path checks for duplicates three times: an exact-text lookup that reads `status='active'`, a bge-m3 near-duplicate search that joins on `status != 'rejected'`, and an LLM verdict over a pool built from that search and `list_memories_by_dimension`, which appends the same predicate (`sgme/engine/l3_adjudicate.py:784-798`, `:405-470`, `sgme/data/search/vector.py:341`). The next extraction of the same statement, even word for word, finds nothing and is stored as a new active row. The record a tombstone needs is present; turning it into one means dropping the status filter from the write path's three reads, not from the read path's.

**[aelfrice](../../systems/aelfrice/) is SGME's repair already made: the write path opts into retired rows, and the read path does not.** `content_hash` is the SHA-256 of the exact sentence and unique, and retiring sets `valid_to` and keeps the row. `insert_or_corroborate` looks the hash up with `include_retired=True` and, for every background source — transcript, commit, filesystem, wonder, the MEMORY.md mirror — returns the retired id and writes nothing, not even a corroboration row; onboarding's candidate filter and `wonder_ingest` read the retired hash the same way (`src/aelfrice/store.py:5316-5334`, `src/aelfrice/classification.py:212-229`, `src/aelfrice/wonder/lifecycle.py:159-166`). Only `cli_remember`, which `aelf lock` writes, revives the row, with a `reassert:revive` audit row. The tests pair each capture case with a live-content control, because a broken corroboration path passes "did not revive" too (`tests/test_reasserted_retired_belief_1215.py:100-172`). It is collided rather than consulted, and three things walk past it: a reworded sentence, a value whose row `aelf delete` removed, and an agent that runs `aelf lock` from its own shell.

**[Katra](../../systems/katra/) keeps a retraction by omission and nowhere else.** `retract_memory` sets `status: 'retracted'` on a semantic fact, and neither upsert names `status`: `store_memory` matches on a hash of user and trimmed content, and extraction first looks for the same proposition key in the same user and `shared_id` (`server/src/mcp-server.ts:1681-1689`, `:1743-1754`, `server/src/services/memory/memory-manager.ts:390-398`, `:420-428`). An exact restatement therefore merges into the retracted row and stays hidden, while `store_memory` replies that the memory was stored. Nothing reads the status on write, a restatement under another `shared_id` inserts a live row, the insert-only writers bypass it, the episodic event carrying the same words stays searchable, and no test covers any of it.

**[Sigil](../../systems/sigil/) refuses a forgotten fact by accident, through its admission record.** Every atomic fact is first written as a document keyed `thought:<sha256>` of its text, and a text whose document has a nonzero `fact_count` is skipped and reported as already known (`src/ingestion/pipeline.js:436-448`). `forget` deletes the fact and leaves the document and its count, so the same text remembered again stores nothing; a superseded or contradicted fact is refused the same way. As with [Mnemosyne OS](../../systems/mnemosyne-os/), the record was written at acceptance, refuses the person as well as the extractor, and a paraphrase passes.

**[xopc](../../systems/xopc/) writes the tombstone from every removal and keys half of it without the value.** Reject, archive, delete, correction and scope move each write two SHA-256 fingerprints of NFKC-folded, lower-cased JSON — slot plus value, and scoped statement — and knowledge writes one per revision's content and canonical key; `reconcileAssertion` and `writeKnowledgeItem` check them inside the write transaction, and `restoreMemory` is the only delete (`src/user-model/repository.ts:361-371`, `:744-794`, `src/user-context/memory-suppression.ts:4-21`). For a single-cardinality slot the slot key leaves the value out (`repository.ts:744-752`), so rejecting one preference refuses every later inferred value of that predicate in that scope. Restore is a flag per write path: the background reviewer and the console pass it on an explicit command, and the in-turn `personal_memory` remember does not and fails with `memory_suppressed`. Decide whether a refusal names a value or a slot, and test that a different value of the same slot is admitted.

**[Gary](../../systems/gary/) has SGME's shape in a lesson store: the person's retirement is locked and attributed, and the dedup that would stop it returning reads active rows only.** A person who retires a lesson sets `status = 'retired'` and `locked = 1`, and the store refuses every later change to that row from the dream. `add` checks a new rule against `similar`, which loads `lessons(agent, retired=False)` (`gary/learning/store.py:261-268`), so the same sentence from the `learn` tool or the dream lands as a new active row and enters the next prompt. The dream is shown the retired texts under a heading telling it never to add them again (`gary/learning/dream.py:236-241`), and the live tool is shown nothing. Passing the retired-and-locked rows to `similar` and raising on a match would make it the consulted form with one query.

**[Miaomory](../../systems/miaomory/) writes the forgotten value down and gives the file to no reader.** `forget()` archives each removed claim's text in `workspace/memory/forget/FORGOTTEN.md`, whose header says it is neither shown to the assistant nor searched, and hides the source messages by id (`src/miaomory/engine.py:34`, `:398-492`). The booking gate compares a new claim with active claims only (`src/miaomory/core/newmem_opt.py:488`), so the same fact said again is booked again. The archive already holds the rejected value; a check of new claims against it is the missing half.

**[Evolving Profile](../../systems/evolving-profile/) ships the value tombstone and not the table it lives in.** When consolidation deletes an observation it stores the text with its tag scope and effective time, and retain drops any new fact within 0.62 similarity of it in the same scope unless the fact is dated after it (`api/evolving_profile_api/engine/memories/supersession.py:69-144`, `api/evolving_profile_api/engine/retain/orchestrator.py:1266-1275`). The table is created only by `scripts/migrate_6_2_3_supersession.sql`, which no migration, installer or startup path runs, and both sides swallow the error (`consolidator.py:3064-3065`, `supersession.py:162-164`). The writers are the wrong ones too: the dedup merge writes a tombstone for a claim the store keeps, and a user's delete or correction writes none (`consolidator.py:589`, `:2460`). The key is right; the provisioning and the producer are what to fix.

**[CogniRepo](../../systems/cognirepo/) deduplicates against live rows only, so a superseded learning comes back as a new one.** `supersede_learning` marks the old learning `deprecated` and links the replacement with `supersedes`, and retrieval drops deprecated rows (`data/memory/learning_store.py:207-223`, `:280`, `:338-354`). The store's own dedup compares a new text with rows that are not deprecated (`:184-192`), so the superseded text, written again by any `store_memory` or `log_episode` carrying a signal phrase, is a fresh live row. The vector stores keep no record of a deleted text at all.

**[Mergen OS](../../systems/mergen-os/) tombstones the row and re-extracts by phrase.** `forget` sets `deleted_tombstone` and writes an event and a correction (`services/core/contextual-mind/index.js:46-51`), and the gateway's key check reads active rows only (`context-gateway.js:20`). The rule extractor keys a name and a reply language (`memory-extractor.js:3-5`), so "remember, my name is X" after forgetting X writes a fresh active row. Two durable records of a refusal sit beside it, both keyed on a tool name: a rejection rule after repeated approval refusals and an anti-rule from the receipt (`services/core/agent.js:423-426`, `services/operator/receipt.js:152-169`). They stop the agent proposing an action, not a value.

**[MemVault](../../systems/dreamor-memvault/) computes the value key on every erasure and checks only the id.** `forget` writes a SHA-256 of the content into `forgotten_log` before purging the row and its history, and the Markdown backend refuses to recreate a forgotten id (`crates/memvault-core/src/forget.rs:348-380`, `crates/memvault-core/src/storage/markdown.rs:948-956`). No write path reads the hash back, and extraction mints a new id per candidate, so the forgotten text extracted again is a new pending draft. Rejecting a draft deletes it and records nothing. The hash is already the right key; one lookup in `MemoryWriter::save` would make it a refusal.

**[wallaby-agent-rules](../../systems/wallaby-agent-rules/) keeps the rejected text and consults it from the one reader that writes nothing.** `write reject` removes a proposal and logs `Rejected proposal: <text>` in `LOG.md`, and `profile harvest` folds those lines into the texts it will not nominate again (`extras/memory-governance/memory_governance.py:3592-3593`, `:4236-4244`). The write faces check only `MEMORY.md` and `PROPOSALS.md`, so `write propose` and the MCP `memory_propose` accept the rejected text as a new proposal (`:3570`, `extras/memory-mcp/wallaby_memory_mcp.py:449-452`). The record is value-keyed and durable; the check sits on the nomination list instead of the write.

[cc-memory](../../systems/cc-memory/) keeps the value key on the retired row and filters it out of every lookup. Archiving sets `is_active = 0` and leaves the row's case-folded SHA-256 prefix in `content_hash`, and nothing deletes a memory row (`cc_memory/core/db.py:183-190`). The reconcile transaction's duplicate check, `find_by_hash` and the partial unique index all read `is_active = 1` only (`cc_memory/core/db.py:1890-1897`, `:2693-2702`, `:1313-1316`), and the extractor is shown active rows only. A sentence a person archived through `/cc-mem archive`, whose docstring names the wrong-memory case it exists for, is inserted again as an active row the next time extraction produces it (`cc_memory/cli/mem.py:1581-1592`). One more lookup, over archived rows a person retired, would make the archive a refusal; the row records no actor, so that needs a column first.

[Love House](../../systems/love-house/) records what a person forgot rather than what a person rejected, and checks it where a replaying client would bring it back. `forget` stores the SHA-256 of every forgotten text in a per-library `forgotten_texts` table, and `_receive` replaces any string in a later event whose hash matches before the receipt is archived (`nkb/service/connections.py:247-258`, `:338-349`). Persona formation refuses the same hashes as evidence (`nkb/companion/persona.py:291-292`). The key is the whole string, so a forgotten sentence inside a longer message passes. The agent's `memory_remember` and the dialogue importer do not consult it, and a correction leaves no value record at all. No committed test sends a forgotten text under a new event id.

[ais](../../systems/ais/) keys its delete on the value and lets the newest save win. `ais_del` appends `id|ts|hash` to `tomb`, compaction keeps the hash-bearing entry, and a sync peer's copy stamped before the delete stays deleted, which a test pins (`c/ais.c:497-523`; `c/tests.c:6382-6405`). A local save carries no time and counts as newest, so it removes the entry and brings the value back, and the agent's MCP `save` is a local save (`c/ais.c:441-451`, `:514-516`). The rule is right for a person re-filing something on purpose and wrong for an agent re-filing what the person removed. Giving the agent's writes a time that cannot outrank a person's delete would make the same file a tombstone against the agent.

[Jarvis](../../systems/sunnyhuihui-jarvis/) makes the archived draft its own tombstone, for the writer that proposes and not the one that saves. An unconfirmed `capture` walks the scope's notes and, when an archived suggestion has the same kind, title, body and occurrence date, returns `dismissed` and writes nothing (`jarvis/capture.py:184-206`). A test pins it for a recurring event whose rejected third occurrence stays out while a fourth date is accepted (`tests/test_capture.py:213-227`). A confirmed write skips archived rows and creates a new active note, so `remember_memory` restores what the person dismissed. The key is exact text, and restoring the archived draft lifts it.

[Mnemos (klarlabs)](../../systems/klarlabs-mnemos/) has the value-keyed form in its store and points it at the wrong object. A source dependency removed by hand stays as a row keyed on the episode pair, and the detector's `INSERT OR IGNORE` cannot bring it back, which a test pins (`sql/sqlite/schema.sql:286-292`, `internal/pipeline/late_citation_tombstone_test.go:13-19`). Beliefs get nothing like it. The restatement lookup reads live claims only, so a deprecated belief's text, extracted again, becomes a new active claim linked `derived_from` the old one, and `TestPersistArtifacts_RelearnedBeliefIsLinkedToTheRetiredClaim` asserts exactly that (`internal/pipeline/known_claims.go:24-31`, `:40-47`). It is [CogniRepo](../../systems/cognirepo/)'s live-rows-only dedup with the history kept and the outcome chosen on purpose.

**[VERA (KKloudTarus)](../../systems/kkloudtarus-vera/) gets the key right and checks it on one side of the trust line.** A fact's identity is a SHA-256 of scope, subject, predicate, object and qualifiers, and a rejected or self-retracted fact keeps its row. A second agent proposal of that value is refused as `conflicted`, and reconciliation from a tier that does not publish lands on the retracted row and leaves it retracted (`src/vera/entrypoints/knowledge/service.py:972-991`, `src/vera/application/curation/reconciliation.py:272-275`). A tier-1 or tier-2 source walks past it, because `upsert` looks only for an active row with the key and inserts a new active fact (`src/vera/adapters/persistence/repositories/fabric.py:274-277`). The value is refused by the writers the review gate already holds back, not by the ones that publish.

**[Cortex (MOCA)](../../systems/cortex-app/) checks the ban in every writer, including the two that usually skip it.** `forget` writes a signed row keyed on the SHA-256 of the folded value, `UNIQUE(scope_id, value_hash)`, plus a second key on claim and value for a retracted belief (`packages/core/src/gateway.ts:414-425`, `packages/core/src/engine.ts:7144-7178`). Evidence upload, belief assertion and the LLM enricher's batch refuse a match (`engine.ts:4905-4912`, `:6026-6036`), and `rebuildFromEvidence` and replica import retract rows a tombstone now covers (`:7727`, `:7773-7779`, `:23618-23640`). The fold covers case, accents, homoglyphs and punctuation, and a conformance case pins six look-alike variants against a control (`evals/conformance/src/acceptance-20.ts:691-729`). The key is the whole text, so a paraphrase still walks past, and the TTL prune expires beliefs through `forget`, so an expired value is banned as well (`packages/core/src/ttl-prune.ts:18-24`).

[Agent Memory Bridge](../../systems/agent-memory-bridge/) gets a value-keyed refusal for revised text by accident of its dedup, and loses it on forget. `store` matches the exact content hash against every row in the namespace, superseded ones included, so re-storing a revised decision's text returns the predecessor as a duplicate and recall keeps it hidden (`src/agent_mem_bridge/repository.py:286-296`, `src/agent_mem_bridge/recall_eligibility.py:128-157`). `forget` deletes the row and writes `memory_tombstones` keyed on the id, which no write path reads, so the same text stored again is recalled again (`src/agent_mem_bridge/repository.py:564-623`). No committed test covers either case.

[Neuron (recla93)](../../systems/recla93-neuron/) keeps every retired value and checks none of them at write. `retire_fact` flips a fact to `retired` and keeps the row, and `restore` flips it back (`src/neuron/models.py:811-828`). `add_fact`'s twin check, the one place a new text meets an old one, reads active facts only (`src/neuron/models.py:736-737`), so the same sentence from the next `store_turn` is a new active fact. The project records rejection as content instead: a `failed_for` link lists a failed fix under its procedure, and `bench/recall_tried.json` measures whether a rejected idea is recalled when proposed again in other words. Both inform the model; neither refuses the write.

[Piia Engram](../../systems/piia-engram/) keys the refusal on the claim and writes it only from a person's review. An Owner reject of a staged row appends the SHA-256 of the NFKC-folded, case-folded claim with labels and punctuation stripped, with its project scope, to `tombstones.jsonl`; a decision hashes question and choice as separate fields (`src/piia_engram/tombstones.py:67-143`, `:256-287`). `_insert_guard` checks it inside the insert lock on every lesson and decision route and answers `rejected_before` (`src/piia_engram/core.py:2249-2306`), which a test pins for a re-proposal differing in case and punctuation (`tests/test_dedup_candidates.py:461-472`). A token-set hash flags near re-proposals in the review export and refuses nothing. The gap is the other door: archiving a row that was auto-verified writes no tombstone, only a revocable duplicate check (`src/piia_engram/core.py:2335-2339`).

[Memoria](../../systems/openclaw-memoria/) deletes on rejection and undoes the correction on forget. A Review-screen rejection runs `hardDeleteFacts` and leaves a `rejected` import item keyed on the deleted fact's id, which no writer reads, so the next conversation that states the value creates a new fact, active under the default capture mode (`packages/core/src/engine/memoria.ts:4015-4079`). `forget` goes further: after deleting a replacement it resets `superseded` on every row that pointed to it, so forgetting a correction restores what was corrected (`memoria.ts:4566-4582`). Exact-text deduplication does see dormant rows, and in auto mode an agent re-declaring a pending fact's text activates it instead (`:1478-1482`).

[Continuity Plane](../../systems/continuity-plane/) keeps a revocation against one file's exact bytes. Native-note ingest keys a record on consent and file and skips the write when the content hash equals the stored one, so a revoked note stays revoked while the file is unchanged (`continuity_plane/controller_memory.py:485-499`). Any edit writes a fresh `candidate` over the revoked row, and the same text under another file or consent is a new record (`:500-515`). The refusal is keyed on where the value came from, not on the value.

[Nyx](../../systems/nyx/) keys its tombstone on a hash of timestamp, sender and text, and its own history import walks past it. Forget blanks the hub row's `text` and `content_hash` and writes `tombstones(mem_id, …)`, which repair and rebuild honour (`nexsandglass/core/memid.py:476-479`, `:835-853`). `hermes nyx import` treats a message as already present only if a row with `deleted_at IS NULL` carries the same hash, and a session recorded live has no import watermark (`nexsandglass/history_import.py:192-218`). Importing that session writes the forgotten message back as a new record. No committed test imports after a forget.

[causal-memory](../../systems/causal-memory/) writes the inverse of a tombstone into its upsert. `record_fact` is idempotent on `(key, value, scope)`, and a match on a retired row sets `valid_to` and `superseded_by` back to null, which the docstring states as *"the fact is true again"* (`crates/causal-memory/src/store/facts.rs:9-33`). The CLI distiller and the MCP `remember` tool write facts through that upsert, so an extraction that restates a retired value revives it. The distilled-event path's exact-text dedup returns an existing chunk whether or not its edge is still valid, but the `[date]` prefix in that text makes the match fail on any other day (`crates/causal-memory/src/store/write.rs:399-421`).

[Citadel](../../systems/citadel/) makes the correction a property of the corrector. A `supersedes` edge hides the older atom on every recall path, plaintext and sealed, but only while the superseding atom is live: the exclusion joins on its `expires_at`, and forgetting it deletes every edge it touches (`crates/citadel-mem/src/engine.rs:11061-11071`, `:12721-12725`). `mem_forget` on the correction, an expiry on it, or `mem_unlink` therefore returns the corrected value to recall, and a forgotten text remembered again is a new atom with nothing against it. A committed test pins the expiry half as intended (`crates/citadel-mem/src/engine_tests.rs:6930-6968`). Forgetting there destroys the key, so the erase is thorough and refuses nothing afterwards.

[jevmem](../../systems/jevmem/) keeps the retired value and lets no writer read it. `jevmem forget` re-tags a line `[retired]` in place, text unchanged and old kind in `was:` (`src/store.ts:166-175`). Decide, MCP `add_memory` and all three dedupe checks list live lines only (`src/hook.ts:466`, `:481`, `src/gate.ts:36`, `:46`), and the command's own help says *"A line said again later is saved anew"* (`src/cli-main.ts:309`). The record a tombstone needs is in the file; the consult is missing.

[THOR](../../systems/thor-memory-bible-for-ai/) calls its retraction a tombstone and keys it on the id. `retract` appends a `fact_retracted` head whose body is `{"retracted": id, "reason": ...}`, and a revise citing it is refused (`thor2/model/src/store/retract.rs:340-352`, `thor2/core/src/event_store/append.rs:181-200`). The near-duplicate check reads live items only (`thor2/model/src/store/duplicates.rs:104-112`), and two committed tests assert that the same text comes back under a new id and that a remember on the retracted id makes it live again (`thor2/mcp/tests/a_dispute_needs_a_reason.rs:182-240`).


[AgentNavi](../../systems/agentnavi/) puts the tombstone on a layer it deletes and rebuilds on every scan. A person's `reject_edge` is a row keyed on subject, relation and object, and `reject_concept` on the concept's slug, both appended first to `semantic-overlays.jsonl` (`src/agentnavi/semantic_overlays.py:310-330`, `:96-120`). Each scan re-derives the graph from scratch and then re-applies every overlay, deleting the edge again or setting the concept inactive (`src/agentnavi/engine.py:13-32`, `src/agentnavi/semantic_overlays.py:1019-1070`). A test rejects a derived edge, rescans, deletes the database and rescans, and finds it absent each time (`tests/test_replay_benchmark_semantics.py:324-383`). The refusal comes after the write: the rebuild commits before the overlays apply, and the rejected concept is only demoted on the search path, so a query naming it returns it at confidence 1.0 (`src/agentnavi/semantics.py:308`, `src/agentnavi/query.py:62-65`).

[Meelin](../../systems/meelin/#9-reliability-safety-and-trust) gives a dismissed rule two chances to match the next proposal. Study supplies a key containing the source note id and a hash. `proposeRule` also compares the cleaned text against every saved rule, so a new source id carrying the same words cannot reopen the question. The refusal governs publication in `AGENTS.md`. The source note can keep supplying those words to the prompt.

## Tests to require

- **Run the laundering sequence**: reject a value, supersede the claim with a
  different value, then restate the original and corroborate it. Verel's round-7
  finding is that this walks a rejected value back to verified in three steps,
  and it is the concrete attack this pattern exists to stop.
- Age the store past every TTL and prune you have, then run the laundering
  sequence again. Verel's round 8 was exactly this, at about ninety idle days.
- Attack the key normalization with unicode look-alikes and case and whitespace
  variants. Verel's round 9 was an NFKC bypass of `strip().lower()`.
- Reject a value, rerun extraction, and prove it stays inactive. Every system
  in the atlas that carries this mechanism should have this test; Mnemosyne,
  with 65,228 lines of tests, does not, and holds the property by accident.
  Daimon's `test_deletion_durability_protocol.py` runs it end to end: forget a
  value, re-feed the original transcript through the real serializer, and pair
  every step with a never-forgotten twin. Nova AI is the cheapest to copy: `tests/test_tombstone.py` is 246 lines, isolates a store
  in a temporary directory, and asserts that a re-asserted rejected definition
  changes no status and creates no second sense. A tombstone is the one mechanism
  whose silent failure looks exactly like success.
- **Run the lookup while the candidate is already in the table.** A tombstone
  consulted after the row is inserted and before it is admitted can match the
  candidate itself. SAGE's did before v10.1: the dedup predicate was `status !=
  'deprecated'`, the voter ran with the candidate sitting there as `proposed`,
  and on a single-validator chain every memory was rejected as a duplicate of
  itself and deprecated on arrival. The first repair, v10.1, narrowed the lookup to
  committed rows and deleted the tombstone with the bug; the second, on
  12 September 2026, excludes the candidate's own id and ignores other
  in-flight candidates, so two identical proposals cannot veto each other.
  Assert all three: own row never matches, another proposed row never blocks,
  a deprecated row always does.
- Correct A to B, then try to reintroduce A through a different source.
- Verify scope isolation between users, projects, and agents.
- Verify trusted override and tombstone reactivation are audited.
- Exercise normalization variants without conflating materially different values.
- Propagate privacy deletion to tombstones when policy requires true erasure.

Run these as a matrix rather than a checklist — see [the contradiction test](../../benchmarks/#contradiction-test) for the case shapes and the four outcomes worth scoring separately.

## Related patterns

- [Trust-state machine](../trust-state-machine/)
- [Governed write gateway](../governed-write-gateway/)
- [Append-only memory audit](../append-only-memory-audit/)
