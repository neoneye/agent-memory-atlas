---
title: "Daimon"
eyebrow: "Session-boundary checkpoint memory"
description: "A session-end checkpoint and session-start briefing whose every item is marked verbatim or inferred, with the quote machine-verified against the transcript before it is stored."
root: ../..
page_kind: system
source_name: "Daily-Nerd/daimon"
source_url: https://github.com/Daily-Nerd/daimon
archive_name: "Daily-Nerd--daimon"
revision: 5874d4809e831c57759b02cd573bdd24aec585b2
revision_url: https://github.com/Daily-Nerd/daimon/commit/5874d4809e831c57759b02cd573bdd24aec585b2
analyzed_at: 2026-12-15
licence: "Apache-2.0"
size: "303,447 lines of Python in 757 files: 84,329 in the plugin/daimon_briefing/ package, 193,203 under plugin/tests/, the rest in hook scripts and research/ experiments; 805 lines of TypeScript and JavaScript; release 0.93.1"
activity: "1,641 commits on main, 1,544 by one author, 4 by a second contributor, 3 by a third and the rest by the github-actions, commit-signing and Dependabot bots, 3 July – 14 December 2026 (UTC)"
tests: "11,630 test functions in 485 files under plugin/tests/, counted by `def test_` lines; none run for this reading"
capabilities: "tombstone, trust_state, scope_enforced, audit_log, human_review, negative_eval"
capability_evidence:
  tombstone: "checkpoint store, write boundary and forget path | plugin/daimon_briefing/store.py:1472-1492, :1623, :2740-2760, plugin/daimon_briefing/policy.py:87-100, :335-355, plugin/daimon_briefing/normalize.py:135-216, plugin/daimon_briefing/forget.py:152-190, :244-264, plugin/daimon_briefing/cli/lifecycle.py:785-818 | `daimon forget` appends, in one write, a tombstone on the item id, on every sibling id that held the value and on a random key ref of its own, each carrying a content hash and never the text, before the rewrite; `append_event` refuses a `forgotten:` status from any other caller. Every `write_checkpoint` reads the events ledger once through `admission_gate`, refuses the admission when that ledger cannot be proven instead of reading it as holding no tombstones, and runs `policy.admit_checkpoint`, whose `drop_forgotten` removes any item whose canonical text hashes into the standing set before it is stamped, signed or indexed. Every check asks with both keys a text may hold, the current one and the one written before #1434, because a stored hash cannot be recomputed. A reopen on an item id cannot reach the key ref, so only `daimon unforget` lifts a forget: it requires a terminal, has no agent channel, appends a lift on every standing ref and restores nothing. The index build and the read view withhold a forgotten value or id, the supersede-candidate emitter skips values already in the ledger, and `loops add` refuses a forgotten text. A ledger append — a refutation, a quarantine's reason, a request's ask or title — does not consult the set at write; every read of such a row withholds a forgotten whole value through the view | plugin/tests/test_forget_reassertion_e2e.py:81, plugin/tests/test_forget_tombstones.py:147, plugin/tests/test_write_checkpoint_posture.py:68, plugin/tests/test_unforget.py:68, plugin/tests/test_forget_refutations.py, plugin/tests/test_recall_judged.py:101"
  trust_state: "human quarantine ledger over checkpoint values, applied by one read view on every surface | plugin/daimon_briefing/trust.py:51-52, :306-381, plugin/daimon_briefing/view.py:607-626, :1060-1089, :1770, :2006, :2384-2405, plugin/daimon_briefing/briefing.py:1054-1254, plugin/daimon_briefing/recall.py:1098-1155, :1439-1478, plugin/daimon_briefing/inspector.py:450, plugin/daimon_briefing/refutation_guard.py:22-94, plugin/daimon_briefing/checks_sync.py:69-110 | `trust.jsonl` folds to `candidate`, `active`, `dismissed` or `released` per kind, project and value key, and `active` withholds. `view.classify` returns `Visible` or a `Withheld` that carries no text, closed first, then forgotten, then a quarantine of the field's kind. Every briefing host opens the checkpoint through it (`briefing.prepare_view`); the recall build judges each row before inserting it and every hit is judged again; `why`, `blame` and `diff` answer through `view.lineage` and `view.lookup_many`; `resolve`, `forget` and `reverify` bind through `view.match`; every ledger prose printer, the MCP `requests_inbox` tool included, prints through `view.masked`; the refutation guard and `refute search` match only the values the view judged visible, and the armed-check manifest is built from rulings read through it, so a withheld anchor or check pattern fires nothing and arms nothing; an unreadable trust ledger withholds every item. The project's read census drives every CLI leaf, MCP tool and Hermes hook against sentinel values and asserts that none leaks, with a person at a terminal reading a quarantine's evidence as the declared exemption. Only a human channel reaches `active`, and a release returns the value. Supersession and contradiction stay rank-only | plugin/tests/test_view_classify.py, plugin/tests/test_recall_judged.py:94, :118, plugin/tests/test_recall.py:1970, :2014, plugin/tests/test_mcp_server.py:531, plugin/tests/test_hooks.py:748, plugin/tests/test_read_sentinel.py:710, plugin/tests/test_enforcement_reads_through_view.py, plugin/tests/test_refute_search_masking.py"
  scope_enforced: "per-project bucket filter on every recall and briefing read, with one decision on leaving it | plugin/daimon_briefing/view.py:402-427, :500-574, plugin/daimon_briefing/recall.py:1358-1373, :1492, plugin/daimon_briefing/mcp_tools.py:73-91, plugin/daimon_briefing/cli/__init__.py:167, :258-270, plugin/daimon_briefing/config.py:586-590, :628-637 | `view.read_scope` turns a read request into `Own`, `Named`, `All` or `Denied`, and `recall._scope_filter` appends a slug `IN` clause for the first two and `AND 0` for `Denied`, so the SQL fails closed for a caller that forgot to stop. One comparison, `view._decide`, decides whether a request leaves the own bucket: another slug, every project, the global pointer, or a `project` path in another bucket. Such a request is refused out loud unless the surface's grant is set. On the MCP tools (`view.model_read`) the grant is the host's `DAIMON_MODEL_CROSS_PROJECT`; on the CLI (`view.cli_read`, `view.cli_grant`) it is that variable or an attended terminal; under `DAIMON_TENANT_SCOPED` neither grants. The shipped skill tells the agent that the host or the person decides and that a refusal is final. Limit: the grant is read from the process environment, so a same-user shell can set it or read the store files directly, which the project calls *\"a guardrail, not isolation\"* and pins in a test; every bucket sits in one machine-wide directory | plugin/tests/test_cli_read_follows_host.py:82, :140, :160, :193, :275, plugin/tests/test_mcp_model_scope.py:109, :132, plugin/tests/test_mcp_server.py:812"
  audit_log: "events.jsonl, with forget's whole-value redaction as its one documented carve-out | plugin/daimon_briefing/store.py:2659-2667, :2773-2876, :2966-3045, plugin/daimon_briefing/forget.py:152-190, plugin/daimon_briefing/cli/_observe.py:52-63, plugin/daimon_briefing/jsonl.py:434-488, :979-1019 | `append_event` and `append_events` write one row per lifecycle event — `ts`, `event_id`, `kind`, `item_ref`, `status`, `source` — through `_event_row`, the ledger's one row builder, which takes `source` as a required keyword with no default, and `jsonl.append_lines`, which judges the ledger's health under its lock before each write. No production path removes or reorders a parsed row; `bucket merge` folds one bucket into another by appending every line the target lacks and unlinks the source only once each line is held. Limits: the one exception is `scrub_event_fields` (#599), called only by forget after its tombstone lands, which replaces an `item_text`, `status` or `note` whose whole value folds to the forgotten key with a marker, under the lock `append_event` takes, and keeps every row and every other byte. The tombstone rows are the record of that redaction: they carry the content key, a timestamp and, on the id row, the reason, and their `source` is `cli-tty` or `agent`, read off whether a terminal was attached when forget ran; they name no author. The corroboration docstring's *\"append-only and never rewritten\"* (`capture.py:355`) is contradicted by that carve-out, which `write_event`'s own docstring documents. Forget drops every row of a matched refutation, amendment, request or relation record and redacts a quarantine's prose in place; those are memory ledgers, not the mutation log | plugin/tests/test_store.py, plugin/tests/test_forget_tombstones.py, plugin/tests/test_ledger_split_rows.py, plugin/tests/test_ledger_repair.py, plugin/tests/test_deletion_durability_protocol.py"
  human_review: "refutation, relation and quarantine ledgers, reverify and unforget — authority observed from the channel, with a flag that can only narrow it | plugin/daimon_briefing/authority.py:59-84, :102-116, plugin/daimon_briefing/channels.py:41-46, plugin/daimon_briefing/cli/_observe.py:26-38, plugin/daimon_briefing/cli/_ledger.py:237-251, plugin/daimon_briefing/cli/ruling.py:180-183, plugin/daimon_briefing/trust.py:459-489, plugin/daimon_briefing/cli/trust.py:39-55, plugin/daimon_briefing/cli/lifecycle.py:43-57 | `authority.py`, the one owner of the table for every ledger, maps five channels to three authorities — `cli-agent` to agent, `cli-tty`, `ui` and `signed` to human, `mechanical` to mechanical — and activation, overturn and ruling ratification require a human one. What makes it a producer test rather than a label is `_refute_channel`, and its docstring is the clearest statement of the rule this atlas has found in any tree: *\"`--by agent` is a self-declaration of the NARROWER authority … A human path has to show an interactive terminal, and the CLI can mint nothing stronger: `ui` and `signed` are in-process-only, because a channel an agent can reach by shelling out is the deleted `--by human` renamed.\"* So the only flag available lowers your authority; the human path is the absence of that flag plus an attached terminal, read in one module (`cli/_observe.py`) and refused with a message naming the missing terminal; and the two strongest channels cannot be reached from a shell at all, by deletion of the flag that once could. `CHANNEL_LABEL` then renders each tier honestly — `agent-proposed`, `ratified (interactive)`, `ratified (ui)`, `ratified (signed)` — never *\"human-ratified\"* unqualified. The fold holds the rule a second time on its own: a `ratified` row that applies a pending agent revision to an already-active ruling requires a human channel *in the fold*, not only at the writer, *\"because the fold is the authority for a row that reaches the ledger another way\"*, so a correctly pinned agent-channel row stays inert and arms nothing. The quarantine ledger repeats the shape on the four shared channels: `trust propose --by agent` folds to `candidate` and withholds nothing, `confirm`, `dismiss` and `release` raise unless the channel is human, the fold skips a lifecycle row from any other channel, and no MCP tool writes the ledger. The limit is the general shell, which the mark does not count against: an agent that can run arbitrary commands can allocate a pseudo-terminal or append a row naming a human channel to the file itself, and the project names that ceiling — *\"Nothing local is unforgeable\"* | plugin/tests/test_refutations.py:73-76 (`test_agent_cannot_self_ratify` asserts both the `requires a human channel` refusal and that `records()` is still empty), plugin/tests/test_refutation_authority.py, plugin/tests/test_trust.py:125-129, :444, plugin/tests/test_trust_cli.py:68-81, plugin/tests/test_unforget.py:68"
  negative_eval: "refutation guard read path, the judged recall index, the quarantine read paths, the enforcement readers and the read census | plugin/tests/test_refutations.py, plugin/tests/test_recall_judged.py, plugin/tests/test_recall.py, plugin/tests/test_mcp_server.py, plugin/tests/test_read_sentinel.py, plugin/tests/test_enforcement_reads_through_view.py | `test_guard_fires_on_exact_issue_anchor_not_broad_topic` asserts a broad topical query must not surface an active guard; `test_a_quarantined_row_is_never_inserted` and `test_a_forgotten_value_is_never_inserted` assert the index holds exactly the visible row and the other withheld one, and `test_no_withheld_byte_reaches_the_index_file` reads the database bytes; `test_search_notices_a_quarantine_confirmed_after_the_index_was_built` asserts the hit before the confirmation and its absence after; `test_brief_tool_withholds_a_quarantined_value` asserts the MCP brief omits the value and renders an unrelated item; `test_the_drive_runs_and_nothing_unexpected_leaks` asserts no sentinel reaches any output or written byte of any read surface; `test_guard_does_not_match_a_forgotten_anchor` and its quarantined twin run beside `test_guard_still_matches_a_visible_anchor` | plugin/tests/test_refutations.py:135, plugin/tests/test_recall_judged.py:94, :101, :118, plugin/tests/test_recall.py:2014, plugin/tests/test_mcp_server.py:531, plugin/tests/test_read_sentinel.py:710, plugin/tests/test_enforcement_reads_through_view.py:151, :176, :187"
stack_storage: "sqlite, files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "Trust-classed checkpoint item: open question, decision, belief, uncertainty"
  storage: "Per-project JSON checkpoints plus a disposable SQLite FTS5 index"
  retrieval: "Automatic session-start injection; FTS5/BM25 for `recall`, ranked by importance x decay, with contradiction and supersession as tiers applied before the weighting on both read paths — demotion keys and never filters; a forgotten value and a human-confirmed quarantine are judged out before a row is indexed and again on every hit"
  write: "Detached LLM extraction at session end, or a bounded `daimon import` of past transcripts through the same capture, then deterministic quote and outcome gates"
  update_delete: "A value-keyed tombstone on the item id, every sibling id and a key ref of its own, appended before the rewrite and consulted at every checkpoint write, so a re-extracted forgotten value is dropped before it reaches disk and an unreadable ledger refuses the write; also consulted by the supersede-candidate emitter and the index build; forget runs every registry step, reports each surface it could not reach, rebuilds the index, purges the chunk cache and redacts every ledger, keeping a quarantine's verdict; only a human unforget lifts it"
  scoping: "Per-project bucket, bound to a folder by the root the bucket records, with a linked worktree binding to its main repository's bucket, on every unaddressed read, each latest-read naming a route and an admit rule; cross-project reads by explicit slug, all_projects, a host-declared allowlist, or a ruling layer — an ancestor directory outside every git working tree whose own bucket claims it by name, read-only and never written from below. One decision refuses every selector that leaves the own bucket unless the host sets a cross-project grant or, on the CLI only, a person is at the terminal; a tenant flag refuses it whatever the grant, and the shipped skill tells the agent a refusal is final"
  integration: "Host hooks (Claude Code plugin, Windsurf, Codex, Gemini, Kimi Code, Antigravity), including a second pre-action hook that recalls on the shell command in record-only mode, opt-in delivery of cross-project asks into a running session at its next turn boundary, rulings ratified once at a directory above a set of repositories and rendered into each one at brief time, a CLI split into subcommand family modules behind one render seam, a read-only stdio MCP of six tools that reads only its own project unless the host grants more and whose recall rows name a stale item in plain words, an in-process host API that renders the machine briefing with a state, plans or launches a serialize repair and reads a received request's text behind a durable receipt, and a transport ingest verb that takes custody of another person's messages into one machine ledger without moving request state"
  background: "A pre-action hook runs a human-armed ruling check before a matching shell action, under a deadline two seconds short of the hook's timeout, where a check that times out or crashes is unresolved and denies under enforce, and logs every firing; a check armed at a ruling layer re-arms in every repository below it on a machine that never synced the layer directly; detached serialize child, retry ledger with self-heal and a serial heal of every healable session under one machine-wide lock, index rebuild"
  trust: "verbatim vs inferred as a stored field, verified by code against the transcript, with corroboration as a separate axis that can never become a trust class; a candidate/active/overturned ledger carrying both polarities, whose authority is read off the observed write channel and whose polarity is derived from the founding event name rather than any writable field; a candidate/confirmed/rejected relation ledger in shadow mode with no mechanical channel at all; a human quarantine ledger whose active state one read view withholds from every read surface, closing outright when the ledger cannot be read, proposed by an agent and confirmed or released only through a human channel; and a contradiction slot on the recall index that only receipt, file, branch and PR probes may write, each cure bound to its own claim and recorded rather than erased"
  strengths: "Authority derived from the observed write channel rather than a caller-set flag, with the strongest channels unreachable from the CLI; a surface registry where every file shape declares its delete strategy and a guard refuses an undeclared one; a residue auditor whose third exit code separates cannot-prove from clean; a placebo arm that has refuted the project's own features; one value-keyed human verdict that withholds where every machine signal only ranks, through one read view and a census asserting no surface leaks it"
  risks: "One live checkpoint per project; the chunk cache is purged wholesale because it is keyed by chunk text and cannot be searched by value; the negative-knowledge guard is agent-invoked and advisory, and nothing reaps its ledger by age; world evidence is collected only with worldcheck switched on, a brief read by slug runs no check, and a dependency-version contradiction moves no rank; one ratification at a ruling layer arms a shell-blocking check in every repository beneath it, and only `ruling propose` carries the guard against a directory resolving to a layer the caller did not name; an agent with a shell can forget an ordinary item, recorded at agent tier and not refused; the cross-project grant is an environment variable that a same-user shell can set for itself; forget redacts whole-value event fields in place, leaving the tombstone rows, which name a tier and no author, as the record of the redaction, and drops every row of a matched refutation, amendment, request or relation record"
---

## 1. Executive Summary

Daimon is **session-boundary memory for a coding agent**. It is not a retrieval
service and does not try to be one. A `SessionEnd` hook serializes the ending
transcript into one JSON *checkpoint*; a `SessionStart` hook renders the latest
checkpoint into a "while you were away" *briefing* and injects it. Everything
else — search, code anchors, signed receipts, cross-project requests — is built around
that one loop.

The design commitment is this: **every memory item
carries a trust class, and the trust class is not taken on the model's word.**
The extraction prompt asks for `trust: "verbatim"` plus an exact `quote`, and
then `serializer.verify_quotes` (`plugin/daimon_briefing/serializer.py:1413`)
greps that quote against the rendered transcript. A miss is not a warning — the
item is *downgraded* to `inferred`, the failure is logged, and a pointer to it is
appended to a rejection ledger. Plenty of systems in this atlas store a
confidence the model supplied. This is one of the very few that treats the
model's own trust label as a claim to be falsified before it is stored.

A second gate goes further, and is the most interesting thing here. Quote
verification certifies *transcription*, not truth: the model can conclude "the
tests pass", be wrong, and the transcript will faithfully record it saying so.
`ground_outcomes` (`serializer.py:1869`) narrows that gap by lexicon — if an
item's text asserts a completed outcome (merged, deployed, tests green) and the
item cites no tool-result message as evidence, the item is downgraded to
`inferred` even though its quote verified. The comment in the source states the
problem more plainly than most papers do: *"an unwitnessed outcome is a report,
not a fact"*.

Strongest parts: the deterministic gates around the LLM — quote verification,
outcome grounding, exact-copy carry and LLM-render validation. Beside them sits the correction surface (`resolve` / `forget` /
`reverify`), with a lifecycle event stream behind it that only a forget
rewrites, and an evidence requirement on re-opening. The operational posture is unusually honest:
`daimon status` reports capture failures, and the benchmark README refuses to
publish figures the project did not measure itself.

One verdict withholds. Every machine signal that an item has gone bad —
staleness, a supersession guess, contradicting evidence — ranks it down and
hides nothing. A value a person has
quarantined is withheld by one read view that every read surface goes through,
until a person releases it, and an agent can propose that verdict and never
confirm it (`trust.py`, `view.py`, section 2).

Weakest parts: the live working set is **one checkpoint per project**, so
anything not carried forward is reachable only through a lexical FTS5 index with
no semantic component; and the retrieval numbers the repo does commit are modest
and small-sample. The project boundary is a read-path rule rather than
isolation. The MCP tools and the CLI refuse a read outside the own project
unless the host grants it or, on the CLI, a person is at the terminal. The grant
is an environment variable that a same-user shell could set for itself, a limit
the project states and pins in a test (section 5).

The codebase is mature by the measures that can be checked — tests outweigh source roughly two and a half to one,
every non-obvious invariant carries the issue number and the failure that forced
it, and defeated approaches are written down as scar files rather than quietly
deleted — but that maturity is concentrated on the trust half. The retrieval
half is much less proven.

**Licence.** Apache-2.0, in `LICENSE` at the root and in an identical copy at
`plugin/LICENSE`; `plugin/pyproject.toml` and the plugin manifest declare the
same. Neither copy names a copyright holder, since the only copyright line is
the licence's own appendix template, and the tree has no `NOTICE` file. Two
vendored data files under `plugin/daimon_briefing/_handsal/`, a registry and a
reason-class table pinned to a handsal commit, carry no licence statement of
their own. The website's fonts ship under the SIL Open Font License 1.1, stated
beside them. `CONTRIBUTING.md` asks for no contributor licence agreement.

## 2. Mental Model

A memory is a **checkpoint item**: a sentence of working state, classified into
one of six fields, with a trust class and a provenance trail.

| Field | Carries | Why not, where it does not |
| --- | --- | --- |
| `working_context.active_topic` | no | a singleton, *"per-session by definition"* |
| `working_context.open_questions` | **yes** | |
| `working_context.recent_decisions` | **yes** | |
| `epistemic_snapshot.strong_beliefs` | no | *"beliefs regenerate cheaply"* |
| `epistemic_snapshot.uncertainties` | **yes** | |
| `epistemic_snapshot.contradictions_flagged` | no | no dedicated scoring rules, and its item shape varies — it may be a bare string |

Three of six carry, and the column is not decoration: `carries` is the last field
of `ItemField` (`schema.py:67`), and `carry.merge` reads it rather than
consulting a list of its own.

Which fields carry is declared once, in `schema.ITEM_FIELDS`
(`plugin/daimon_briefing/schema.py:83`), and every consumer — store, serializer,
recall, carry — derives its view from that table. The module docstring records
why: the four hand-maintained copies had drifted, and one field was silently
skipping first-seen stamping.

### How a thing becomes a belief

```mermaid
%% caption: the extraction downgrades to inferred when a quote is not found verbatim in the transcript, or when a claimed outcome cites no tool result — grounding is a deterministic gate, not a model's self-report
flowchart TB
    T["transcript span"] --> EX["LLM extraction, D-019 prompt"]
    EX -->|"claims verbatim + quote"| S["sanitize_source_ids<br/>derive_stated_by"]
    EX -->|"claims inferred"| INF["trust: inferred<br/>grounded: false"]

    S --> Q{"quote found<br/>in transcript?"}
    Q -->|yes| QV["quote_verified: true<br/>last_verified: stamp"]
    QV --> G{"claims an outcome,<br/>cites no tool result?"}
    G -->|no| GT["trust: verbatim<br/>grounded: true"]

    Q -->|no| D[["DOWNGRADE"]]
    G -->|yes| D
    D --> INF

    GT --> W["redact, stamp id, write"]
    INF --> W

    style D fill:#f4e2bd,stroke:#b8860b
```

`sanitize_source_ids` drops message ids the transcript cannot vouch for;
`derive_stated_by` sets who said the item from those ids, never from the model.
Neither can reject an item — they clean it. Read the two diamonds as the design:
**the model's own trust claim is the input to a test, not the verdict.** Nothing
promotes an item — the only movement between lanes is downward, and it is code
that moves it.

The check is a flat scan over the rendered transcript, so a quote assembled
from two messages, or from a user line and an assistant line, verifies as long
as its fragments appear in order. The extraction prompt forbids exactly that —
*"Never stitch text from different speakers or turns into one quote"* — and the
verified receipt records whether it happened anyway.

`quote_provenance.stitching`
carries `cross_message` and `cross_role`, each true only when *no* single
message, or no single role's messages joined in transcript order, can account
for every matched fragment (`_stitching_flags`, `serializer.py:1163`). The
necessity semantics are the careful part: a flat scan that happened to satisfy
a fragment across a boundary it did not need to cross is not a stitch. It is
recording only. The verification outcome is untouched, the format version moved
from D-018 to D-019 because the receipt shape changed, and the comment gates any
refusal on the rate this measures. A doctrine in a prompt became a number before
it became a rule.

The number is published. The project's claims page reports 17 stitched quotes
among 2,934 verified receipts that carry a stitching result on its own store
on 2 November 2026, which is 0.6%, with 2 of the 17 crossing roles. A further
1,372 verified receipts carry no result and are reported as unmeasured, not
counted as clean (`website/docs/reference/claims.md:24`). `daimon stats
--json` prints the same count for any install, one item counted once by id.

The item's identity is content-derived: `id = <kind-initial>-sha1("<field>:<text>")`
truncated to a hex slice, minted by `policy.stamp_item_ids` (`policy.py:204`,
re-exported as `store._stamp_item_ids`). Two sessions that extract the same
sentence into the same field produce the same id. That single decision is what
makes the tombstone work, and also what bounds it.

**The width of that slice is a correction the project made to itself, and the
docstring carries the arithmetic.** Ids were minted at 6 hex until 1 August 2026. The
docstring that replaced it states the exposure: collision detection is scoped to
one checkpoint, "so a cross-session collision is undetectable here by
construction. At 6 hex that is ~2.4% over ~2k distinct texts per project and
grows quadratically; the consequence is a `resolve` or `forget` silently
withholding an unrelated live memory." That is the failure mode of the forget
mechanism itself — a forget hitting the wrong item — arrived at by
counting rather than by incident.

The fix is a width ladder of `(12, 16, 24, 40)`
with a counter suffix as the last resort. Stamped ids keep their width
forever and both shapes coexist, every consumer regex accepting `{6,}`, so the
migration is a no-op: the tombstone resolves by canonical content key, never by
id, which is why widening the id could not break it.

### How a belief stops being one

Lifecycle is *not* stored on the item. The checkpoint is append-only in
practice — `last_verified` is stamped in exactly one place and the docstring
forbids any other writer — and liveness is a **fold over an event log at read
time** (`store.resolutions`, `store.py:3075`; `store.is_resolved`, `store.py:3349`).
The fold reads lifecycle rows only — kind `resolution`, `tombstone` or `lift`,
or no kind at all — so a handoff, a corroboration, a note or an opened loop in
the same file moves no item (`LIFECYCLE_KINDS`, `store.py:3119-3129`, #1363):

| Latest event for an id | Effect at read |
| --- | --- |
| *(none)* | live |
| `supersede-candidate:<new-id>` | **live**, stamped for display — a machine guess must never suppress |
| `reopen*` | live again |
| `forgotten:<content-hash>` | withheld from briefings, **deleted from the index** |
| any other status on a lifecycle row | resolved, withheld |

Statuses are free-form by design and readers prefix-match, so an unknown status
on a lifecycle row resolves rather than vanishes — the writer bothered to
record a lifecycle fact. An unknown *kind* stays inert until it is listed on
purpose.
Same-second ties break on event *content*, never file order, so a reordered log
folds identically (`_tie_wins`, `store.py:3063`).

A forget is the one status a reopen on the item cannot undo. `forget.write_tombstones`
appends, in one write, the tombstone on the item id, one on every sibling id
that held the same value, and one on a **key ref** of its own — a random
`forgotten-key:` token that carries nothing of the key and that no item id can
equal (`forget.py:152-190`, `store.py:2705`). The item fold never returns a key
ref, and `store.standing_tombstones` is the one parser that reads both kinds
(`store.py:2740-2760`). A reopen replaces only its own id's latest event, so the
value stays withheld through the key ref; the lift is `daimon unforget`, which
appends `reopened:unforget` on every standing ref that carries the key
(`forget.py:244-264`). A tombstone written before the key ref existed is a
single id row, and `forget --resume` gives it one.

One more withholding outcome comes from a different ledger. An item whose text
or quote matches an active quarantine is withheld before any row of this table
is consulted (`view.classify`, `view.py:1060-1089`); *The quarantine ledger*
below describes it.

Three actors can move an item, and the code is explicit about which is which.
**Code** downgrades trust classes and emits supersede *candidates*. **The
model** proposes items and typed `supersedes` links but never writes the
code-owned fields — `strip_code_owned_keys` (`serializer.py:2600`) deletes any
the model emits. **A human** resolves, forgets, and re-opens. An agent's
`resolve --by agent --evidence` writes a `resolving-candidate`, which withholds
nothing until capture finds the quoted evidence in the session transcript and
appends `resolved-agent-verified` (`capture.py:415`, `:442-483`).

Re-opening a resolved item requires evidence: either the item's code anchor
checks out live, or an explicit `--evidence` string. `_cmd_reverify`
refuses otherwise, and its docstring gives the reason: *"re-stamping a resolved
item without evidence would mark an unchecked claim verified — the one thing
this tool must never do to its own audit trail"* (`cli/lifecycle.py:961-963`).

The system therefore treats memory as **attested transcription plus explicitly
labelled inference**, never as ground truth. The briefing's own top section is
called `VERIFY BEFORE TRUSTING`.

### The second store, where a rejected approach lives

A checkpoint item is a thing that was said. A **refutation** is a thing that
lost, and `refutations.py` gives it a separate append-only stream with its own
lifecycle fold. The module header states the reason: refutations *"describe
approaches that lost under named evidence and scope, so their lifetime cannot
depend on checkpoint carry, ranking, or an LLM re-emitting the wording"*.
Negative knowledge that survives only by being re-extracted is negative
knowledge that expires the first time the model forgets to mention it.

A record is `{subject, verdict, scope, anchors, evidence, revisit_when}` keyed by
`make_id(subject, scope)`, so a second assertion of the same subject in the same
scope is refused with a pointer to `daimon refute revise`. It lives at
`~/.daimon/<project-slug>/refutations.jsonl`, one row per lifecycle event —
`asserted`, `ratified`, `activated`, `revised`, `overturn-proposed`,
`overturned` — folded into three states: **candidate**, **active**,
**overturned**. The write path is zero-LLM.

**What makes it worth studying is that authority is a property of the write
channel, never a claim the caller makes about itself.** Every row records the
channel it arrived through — `cli-agent`, `cli-tty`, `ui`, `signed`,
`mechanical` — and one module maps that to agent, human or mechanical for
every ledger (`authority.py:68-84`). The four shared channels live in
`channels.py:41-46`; the refutation, request and amendment ledgers add
`mechanical`, and the relation ledger adds two importer channels.

`authority.of_row` derives the tier from the row's channel and never reads the
row's stored `authority` field, which is *"the row's claim about itself"*
(`authority.py:109-116`). `test_authority_census.py` parses the package and
fails on a second reader of the table, a comparison against a channel literal,
a read of the stored field, or an `isatty()` call that decides a tier outside
`cli/_observe.py`. Until 0.64.2 each ledger module did its own lookup, and the
events ledger classified a separate set of `source` values. The comment in
`refutations.py` says what was deleted and why:

> `--by human` was a flag whose only function was to let the caller assert its
> own authority, which is the echo-defense hole (#512) and the
> self-assigned-identity hole (scar 0032) one layer up: an actor acting as
> witness for its own claim.

What survives is `--by agent` with `choices=["agent"]` — a flag that can only
*narrow* authority. The human path is the **absence** of the flag plus a
terminal attached to stdin, which `cli/_observe.py` alone reads
(`cli/_observe.py:26-38`), and a non-interactive caller is refused with a message
telling it to pass `--by agent`. `ui` and `signed` are unreachable from the CLI
at all, *"because a channel an agent can reach by shelling out is the deleted
`--by human` renamed"*. The honesty about the ceiling is in the same comment:
*"Nothing local is unforgeable… forgery costs deliberate impersonation instead
of one word, and the channel stays auditable afterwards. That is strictly more
than the zero bits recorded before"*.

Three consequences follow, and each is enforced in `fold`. An agent's assertion
folds to `candidate` and nothing an agent can do promotes it. A `revised` event
returns an active record to `candidate` unless the revising channel is itself
human — so, exactly as with a re-opened checkpoint item, approval attaches to the
content rather than to the row. And `overturned` requires a human channel;
an agent gets `overturn-proposed`, which is recorded on the record and leaves it
active. `_EVENT_RANK` resolves same-order ambiguity toward *less* authority:
a ratification that sorts before a revision leaves the revision candidate.

The two properties the design refuses are as clearly stated as the ones it
claims. **Evidence is cited, not verified** — `_evidence` validates the shape of
a `kind:payload` source and *"does not resolve the reference, does not check
that the measurement or artifact exists, and cannot establish that it entails
the verdict"*, which is why evidence text alone never activates a guard and why
every rendering surface says so. And nothing reaps the ledger by age: `daimon
status` prints *"append-only negative knowledge; forget reaches it by value,
nothing reaps it by age"*, which is the project reporting growth in place of a
retention policy it does not have.

The read side is deliberately two-tiered. `search` is a scored lexical match
over subject, verdict, scope and anchors. `guard` is high-precision and returns
`active` records only, matching on a stable anchor or a subject phrase of at
least eight characters contained in the query. Both match only the values the
read view judged visible, so a forgotten or quarantined anchor or subject can
neither fire the guard nor decide or rank a search hit
(`refutation_guard.py:22-94`). Until 0.59.0 both ran over the folded ledger
(#1208, #1211).

Neither is called by a hook, a
briefing or an injection path: `daimon refute guard` is a command, and the
skill text handed to hosts says the quiet part — *"A hit is advisory, not a
command veto: verify evidence, scope, and `revisit_when`"*. The instrumentation
is built for the question that follows, splitting usage by outcome and rail
(`refute:guard:hit:anchor`, `refute:guard:hit:subject`, `refute:guard:miss`)
because *"one aggregate count cannot separate a hit from a miss, so the
false-veto rate the design named as its own expansion gate is uncomputable from
field data."*

### The same ledger, in the other direction

`#693` widened this store to **both polarities**. A **ruling** is a
human-ratified standing constraint — a positive record — sharing the id space,
the fields, the deletion contract and the audit machinery with a refutation.
The design decision that makes it safe is where the discriminator lives:
**polarity is derived at fold time from the founding event name** (`ruled`
versus `asserted`), never from a caller-supplied field, so nothing that can
write a row can choose what that row *means*.

The forward-compatibility property falls out of the same choice and is worth
copying. An older reader's `events()` drops event names it does not know, and
its fold treats the resulting orphan lifecycle rows as inert — so an install
predating the change *"never renders a ruling as a refutation — it simply does
not see it"*. A new polarity was added to a shared append-only stream with no
migration and no version gate, and the failure mode for old code is silence
rather than inversion.

The lifecycle is deliberately asymmetric: **no agent path changes what a ruling
renders.** An agent-authority `revised` row on an active ruling is fully inert
and stays in the raw audit; a retired ruling cannot be revived by one; and an
agent proposal may not move a ruling's rendered age or its list order. Two
guards bound the shape rather than the authority — `_MAX_RULING_TEXT` refuses
anything past 280 characters because *"a standing rule that long is a document,
not a ruling"*, and `_guard_ruling_cap` is a single chokepoint every activation
path routes through, naming the active rulings in its refusal so the operator
knows what to retire.

The obvious human flow was broken for a while, and the shape of the fix is the
part to carry. `ruling ratify` on an *active* ruling with a pending
agent revision appended a `ratified` row the fold read as a re-stamp of
activation. The proposal stayed pending, a check it carried was never armed —
`ruling checks` reporting `armed 0 of 0 wanted` — and `activated_at` moved on a
ruling that had never stopped being active. Agent proposes, human ratifies,
reported success and did nothing.

The fold splits `ratified` into two cases. When the content pins match it
applies the proposal's fields, check and policy the way a human `revised` row
would, and a stale pin stays inert. The verb refuses before any write when
nothing is pending. What makes it a producer test rather than a repair is where
the human-channel requirement landed: **in the fold, not only at the writer**.
The writer refused a non-human caller, and the fold is the authority
for a row that reaches the ledger by some other route. A correctly pinned
`ratified` row carrying an agent channel therefore stays inert and arms
nothing.

Since 0.41.0 a ruling can carry a **check**: a script body of at most 8,192
bytes and a command pattern of at most 200, stored in the row so the check
travels with the ruling, with an intent of `enforce`, `warn` or `record-only`
(`refutations.py:143-151`, `:457-525`). Its hash is computed by the writer over the stored
bytes and *"never accepted from a caller"*, the way `verdict_key` pins the rule
text. A body naming a host-local path — `~/`, `$HOME/`, `/Users/`, `/home/` —
is refused at propose time, line by line, because such a script *"travels to
another machine as a script whose real content is a file that is not there"*.

The check's lifecycle follows the ruling's: `active` folds to `armed`,
`overturned` to `disarmed` (`:1339-1340`), so only a human ratification arms
anything, and `ruling check try` runs a check against a command *"arming
nothing"* (`cli/ruling.py:755`). `checks_sync.sync` is the only writer of
`~/.daimon/checks/`. Every ledger writer that can change what is armed calls
it, and so does `daimon check sync`. It writes a six-key manifest and one
executable body per armed check at mode `0o500`, atomically, and skips the
write when the bytes on disk match (`checks_sync.py:1-66`).

The manifest is built from what a reader may see. `_wanted` reads the active
rulings through `view.masked`, and a ruling whose anchors, check pattern or
body lost a value to a forget or a quarantine arms nothing; the sync reports
how many it skipped and nothing else about them (`checks_sync.py:69-110`).
The same judgment stamps every ruling row with `as_ratified`, false when an
enforcement value was withheld, and the briefing tags such a rule
`[not as ratified]` rather than render a shortened anchor set as the one a
person signed (`view.py:2373-2377`, `briefing.py:1995-1998`). Until 0.59.0
the manifest was built from the raw ledger (#1208).

**The bug this shipped with is the more instructive half, and the project wrote
it down**. Scar 0053 records that the CLI was scoped (`refute list` passes
`polarity="refutation"`) while the local viewer of that release called
`refutations.listing(project_dir=slug)` unfiltered — so a human-ratified ruling
rendered there as *an active refutation of its own subject*: the
exact inversion the feature existed to prevent, on the one surface a person
actually looks at.

And **the viewer's test mirrored the unfiltered call, so the suite locked the
bug in green.** The scar generalises it: when a shared read surface gains a
discriminating field, every call site must be decided explicitly, because a
caller nobody touched inherits the widened result set silently. It encodes the
recurrence as a regex violation pattern with an expiry condition. The scar
retires when `listing` grows a *required* polarity parameter, making an
unscoped call impossible to write.

### A ruling above the project

A ruling holds for one project bucket, which makes a rule a person means for
every repository under `~/work` a thing they re-ratify per repository.
`config.layer_scopes` (`config.py:1250`) resolves that by naming **ruling
layers**: the ancestors of a project's resolved root, nearest first, that a
child may inherit active rulings from. It is the only place that knows the
shape, and the three conditions it applies are the mechanism.

An ancestor qualifies on three conditions. It is at or below `Path.home()`,
with the filesystem root excluded by its own branch rather than as a side
effect: *"an `HOME=/` misconfiguration must not turn every directory on disk
into a layer"*. Neither it nor anything above it carries a `.git` entry. And
its bucket's **root record** names that exact directory.

That record is a one-line file holding the absolute resolved directory that
first wrote to the bucket, stamped by every write path that can create one and
never overwritten after. `surfaces.py` declares it as a shape that carries no
user text and so needs no deletion strategy. The containment rule is what keeps
a nested repo, a submodule and a worktree's scaffolding from becoming layers of
one another. The ancestor's bucket is looked up through `store.project_slug`
rather than `resolve_project_dir`, because the resolver walks the git toplevel, *"which
is exactly what would collapse a plain ancestor OUTSIDE any repo into whatever
repo happens to sit below it in the walk"*.

The direction is one-way. `inherited_active` reads a layer's ledger and returns
its active rulings tagged with `inherited_from`, deduped nearest-wins, with
`request_policy` rows dropped. The render names the owner through
`config.home_relative` as `[from ~/work]` rather than printing the developer's
full home path.

Nothing writes upward. `_guard_layer_only_id` refuses `retire`, `ratify` and
`revise` against an id that only a layer holds, and names the `--project` to
run them under instead. `_guard_layer_active_collision` refuses a child that
tries to found, activate or rename into an id a layer holds active —
*"a same-id collision is the only conflict code can detect"*. A prose
contradiction between a child's ruling and a layer's is left to the ceremony to
disclose rather than to code to adjudicate.

The activation cap counts inherited rows at a child, so a project at seven of its
own rulings cannot be pushed past the cap by a layer ratified tomorrow.
Under `tenant_scoped()` no layer is read unless the host also sets
`DAIMON_TENANT_LAYERS`, because on a host with one folder per person the folder
above a project may belong to someone else; the flag opens ancestor rulings and
nothing else (`config.layers_readable`, `config.py:608-618`).

The consequence to weigh before copying it is on the check contract above.
`checks_sync.sync_layers` re-arms a layer's checks *"on a machine that has never
synced the layer's own project directly"*, so one ratification at `~/work`
places a shell-blocking `PreToolUse` check in every repository beneath it,
everywhere that home is checked out. The authority table is untouched — a human
channel arms — but the reach of one human act is a subtree rather than a
directory.

Two smaller edges sit beside it. Only `ruling propose` carries the guard
against a requested directory that resolved to a different bucket, the other
write verbs answering *"unknown ruling"* on a wrong bucket.
The commit that added the layers,
[`0d8fdccbd496965457b1c7c0e483ec732501ca48`](https://github.com/Daily-Nerd/daimon/commit/0d8fdccbd496965457b1c7c0e483ec732501ca48),
leaves wiring them as *"a small follow-up if it turns out to matter"*. And a
bucket with no root record is accepted as a layer when it holds no active
ruling, because accepting one unconditionally would let an unrelated directory
sharing a lossy slug — `~/code/my/app` and `~/code/my-app` — inherit a ruling
meant for the other, while refusing every unstamped bucket would orphan the
layers that began before the record existed.

The first bug in it is the familiar one. `ruling checks`, `status` and `stats`
let a project's retired own copy of a promoted ruling shadow the layer's active
row, reporting the check disarmed while the briefing rendered it in force. The
fix, `refutations.own_active_ruling_ids`, is one helper the three share, built
on the briefing's own `active` filter.

### A third store and a fourth

`relations.py` (555 lines) is a project-scoped **typed relation ledger** —
`revision-of`, `answers`, `supersedes`, `reclassified-from` — folded from
`proposed`/`confirmed`/`rejected`/`retracted` events into the matching states.
It ships in **shadow mode**: recall, lifecycle, corroboration, carry and the
read view read nothing from it. The module header names a viewer's History
lane as its reader-facing surface, rendering confirmed records alone, *"a chain
a reader sees is always one a human vouched for"*, and the package ships no
viewer, only a `daimon serve` stub that exits 2 (`cli/search.py:173-180`); the
`daimon relations list` and `show` verbs print the ledger.

Two constraints carry the design. Every writable string is a hash-derived id or
drawn from a closed set and refused at the seam otherwise — load-bearing
because rows referencing forgotten items survive on disk, so **no field may ever
be able to carry item text**. And there is no mechanical channel at all in v1,
*"because Phase 1 proved no evidence rail qualifies for automatic
confirmation"* — a negative experimental result spent on removing a capability
rather than on qualifying it.

`amendments.py` (659 lines) records that a briefed item's state advanced while
the item stays open — approved, unblocked, rescoped — *"the verb between"* a
resolution and a reverify. Its header is an argument against reusing the store
that existed before it, on three counts. `events.jsonl`'s `source` field
*"is caller-declared and defaults to the human tier"*, with no write path
attesting it (*"authority as a caller's claim about itself, the hole
refutations.py names"*). Its fold is latest-wins
per ref, so a confirmation would overwrite the amendment it confirms. And
forget reaches its prose only by whole-value match without ever removing a row.

So the module
follows the refutation contract instead — own append-only stream, observed
channel on every row, deterministic full-pass fold, rewrite deletion that
reaches the bytes. A system naming the weaknesses of its own older store as the
reason not to extend it is rarer than either store.

The first count describes the events ledger as it was before 0.64.2. At this
commit `_event_row`, the one builder of an events row, takes `source` as a
required keyword with no default, and every CLI writer passes `cli-tty` or
`agent` from what `cli/_observe.py` read off the terminal, or `agent` when the
caller passed `--by agent` (`store.py:2659-2667`, `:2773-2798`). The header's
sentence was not changed with the code.

### The quarantine ledger, where one state withholds

`trust.py` (782 lines) is a project-scoped ledger of human quarantines over
checkpoint *values*. Its header states the rule every other signal follows and
the exception this module makes. Stale, superseded and contradicted all rank an
item down, and *"none of them withholds it"* — the wrong answer, it says, for
*"an item a human has looked at and judged unsafe to act on, such as a planted
instruction or a fabricated decision"*. `schema.py` carries the same doctrine
in one line: *"a human-confirmed verdict may withhold; a machine signal only
ever ranks down"*.

A record is keyed on the value, the way a forget tombstone is. `value_key` runs
the redacted, whitespace-collapsed text through `normalize.content_key`, and
the record id hashes kind, project slug and that key (`trust.py:169-195`). A
carried or re-extracted copy under a new item id stays covered, and the
`item_id` on the row *"is never the gate"*. Text under 20 characters is
refused, because *"a short, generic value risks quarantining unrelated items
that canonicalize the same"*. Four events — `quarantined`, `confirmed`,
`dismissed`, `released` — fold to `candidate`, `active`, `dismissed` or
`released` (`trust.py:51-52`, `:306-381`).

Authority is the refutation ledger's, on the four shared channels.
`daimon trust propose --by agent` writes a candidate, which withholds nothing.
The same verb from an interactive terminal lands `active` at once. `confirm`,
`dismiss` and `release` raise unless the channel is human
(`_human_transition`, `trust.py:513-546`), and the fold skips a lifecycle row
from any other channel: *"no agent channel moves state, whatever the event
says"* (`:367-369`). There is no mechanical tier — *"there is no automatic
quarantine signal, by design"* — and a dismissed or released value can be
proposed again.

**`active` withholds through one read view.** `view.py` (2,501 lines) decides
*"what a reader may see of a project"* for every reader that shows a checkpoint
value.
`snapshot` reads the bucket's ledgers once, and `_trust_index` folds
`trust.jsonl` through `trust.records` and keeps the `active` pairs
(`view.py:607-626`). `classify` returns `Visible` or `Withheld` by canonical
value over `text`, `quote` and `scene`, in a fixed order: a closed snapshot
withholds everything, then a forgotten value or id, then a quarantine of the
field's kind (`view.py:1060-1089`). `Withheld` has no text, quote or scene
attribute, so a refused value cannot be printed from it by accident. The topic
singleton and a bare-string contradiction go through the same call.

| Read | How it reaches the view |
| --- | --- |
| `daimon brief` in every shape (including the global fallback), `daimon loops`, MCP `daimon_brief`, the Hermes `pre_llm_call` hook | `briefing.prepare` opens the checkpoint with `view.open` (`briefing.py:1214-1254`), and the rulings, request, owed and verdict panels take their rows through `view.masked` |
| `search`, `suggest`, `lookup_item`, MCP `daimon_recall`, both recall hooks | the build judges each row before it is inserted (`recall.py:1098-1155`); `query`, `find` and `suggest` judge every hit again and rebuild when one is dropped (`:1439-1475`) |
| `why`, `blame` and `diff` | `view.lineage` and `view.lookup_many` answer an exact id from the pointer window, the recall index as a locator, then the hints (`view.py:1770`, `:2006`); `inspector.inspect_item` composes from the lineage and reads no session file itself (`inspector.py:450`) |
| `resolve`, `forget`, `reverify` binding by id or query | `view.match` and `view.label`; a candidate list prints a withheld row as a marker, and an exact id that is withheld is refused off a terminal |
| every ledger prose printer — the `refute`, `ruling`, `request`, `trust` and `amend` verbs, `decide`, MCP `requests_inbox` | `view.masked` judges every declared prose string as a whole value, plus every string leaf of a folded record (`view.py:2384-2405`) |
| `refute guard`, `refute search` and the armed-check manifest | `view.masked_rows` and `view.masked`: a match runs over the visible values alone, and a ruling with a withheld anchor, check pattern or body arms nothing (`refutation_guard.py:22-94`, `checks_sync.py:69-110`) |
| `status --suppressed`, `daimon projects`, MCP `daimon_projects` | `view.suppressed`, `view.projects`; a quarantine prints its id, kind and `[withheld: quarantine tr-…]`, never its text |

The rule fails closed. A trust ledger that cannot be read closes the snapshot,
and a closed snapshot withholds every item. The briefing renders its greeting,
a `⚠` line naming the ledger, the rulings and the panels, and then *"this
project's items are withheld while a ledger above cannot be read"*. The recall
build inserts no row for that bucket, and a query touching it carries a
`closed` note. A torn line is read around rather than closing anything, with a
`⚠` line naming the degraded ledger, so a quarantine whose own row is the torn
one withholds nothing.

`trust.jsonl` is an input to the index fingerprint (`surfaces.py:557-561`),
so a confirmation after the index exists forces a rebuild. Scar 0107 records
why that was missed first: every test confirmed the quarantine before any
index existed, so *"the test proves nothing about staleness"*.

**A census asserts that no surface leaks.** `test_read_sentinel.py` builds a
store through the real writers holding one sentinel value per item field,
three quarantined by a human and three forgotten through `daimon forget`. It
drives every CLI leaf, every MCP tool and both Hermes
hooks against it, in text and `--json`, and scans everything each run printed
and every byte it wrote. The assertion is that the set of leaks is empty
(`test_read_sentinel.py:710`). A second scan looks for the forgotten values'
content keys and key refs, because a raw tombstone status printed by a reader
names the value it hashes.

What a surface may show on purpose is a declared exemption with a reason.
`HUMAN_CHANNEL` lists the cases where a person at a terminal sees a quarantined
value — `trust show` printing the evidence they are about to confirm, `forget
--dry-run` naming its target — and a companion test runs each of them on the
agent channel and requires that run to leak nothing. `KEY_EXEMPT` lets `audit
privacy` and the forget receipt print content hashes. The MCP tools take no
item id, by design, so the id verbs live on the CLI and the in-process
`api`.

The binding verbs refuse rather than print. `resolve`, `forget` and `reverify`
by exact id refuse an item withheld by a quarantine unless a person at a
terminal runs them. `ruling ratify`, `ruling revise` and the `refute` ratify,
revise and overturn verbs refuse before any append when the record holds
withheld text, on every channel, because *"a person signs the whole text or
nothing"* (`cli/_ledger.py:128`). `why --source` is refused while the machine holds
any forgotten value or the project any quarantine (`inspector.py:275-286`), so
a transcript window cannot hand one back.

A quarantine is local to the machine that holds the ledger. Nothing
publishes it, and no other machine's verdict is read.

**A forget redacts a quarantine and keeps it.** `trust.redact_content_key`
(`trust.py:565-634`) is the trust ledger's step in the surface registry
(`surfaces.py:557-561`), which `forget.run` walks for both forget and `ledger
repair`. A `reason` or one `evidence` entry
whose value is the forgotten one becomes the marker the events scrub writes; a
quarantine *of* the forgotten value loses all its prose; the verdict and
`value_key` stay, because dropping the rows *"would lift the withhold and let
the value show again"*. Scar 0115 fences it.

One thing in the tree lags the wiring. The module header and the
surface-registry comment name `trust.active_value_keys` as the readers' entry
point (`trust.py:12-14`, `surfaces.py:553-554`), and nothing in the package
calls it: the view folds `trust.records` itself.

### How a value stops being shown

```mermaid
%% caption: two value-keyed ledgers decide what no reader sees; a forget stands on a key ref no reopen reaches and is lifted only by unforget at a terminal, a quarantine moves only on a human channel, and the write gate refuses rather than admit through a ledger it cannot read
flowchart TB
    F["daimon forget"] --> EV["events.jsonl<br/>id row + key ref + sibling rows<br/>forgotten:&lt;content key&gt;"]
    RO["reopen on the item id"] -.->|"lifts the id row only"| EV
    UF["daimon unforget<br/>terminal, no agent channel"] -->|"lift on every ref"| EV
    EV --> ST["standing_tombstones<br/>forgotten set"]
    TP["trust propose --by agent"] --> TL["trust.jsonl<br/>candidate"]
    TC["confirm / release<br/>human channel only"] --> TL
    TL -->|"active"| QS["quarantined pairs"]
    ST --> GATE{"write_checkpoint<br/>ledger proven?"}
    GATE -->|"no"| REF[["admission refused<br/>held for heal"]]
    GATE -->|"yes"| DROP["drop_forgotten<br/>before stamp, sign, index"]
    ST --> V["view.classify"]
    QS --> V
    V -->|"Withheld, no text"| OUT["briefing, recall index, id verbs,<br/>ledger printers, guard, armed checks,<br/>MCP"]

    style REF fill:#f4e2bd,stroke:#b8860b
```

## 3. Architecture

Nothing runs. There is no server, no daemon, no queue, no embedding model, and
no database process — a `uv tool install` of a package that declares no
runtime dependency, plus hook scripts the host invokes. The `pretty` extra pulls in `rich` for terminal output and is
optional.

```mermaid
%% caption: the checkpoint files are authoritative and the FTS5 index is disposable; one read view judges every value any surface shows, withholding forgotten and quarantined values and closing when the trust ledger cannot be read; the signed receipt is opt-in
flowchart TD
    subgraph Host["Agent host (Claude Code / Codex / Windsurf / others)"]
        SS["SessionStart hook"]
        UPS["UserPromptSubmit hook"]
        SE["SessionEnd hook"]
    end
    SE -->|"detached child"| SER["daimon serialize"]
    SER --> LLM["LLM endpoint<br/>(OpenAI-compatible, gemini-api,<br/>or a named claude or codex CLI)"]
    SER --> GATES["deterministic gates<br/>verify_quotes / ground_outcomes"]
    GATES --> STORE["checkpoint_dir/<br/>&lt;session&gt;.json + &lt;slug&gt;/latest.json"]
    STORE --> EV["events.jsonl<br/>verification.jsonl"]
    TR["trust.jsonl<br/>human quarantine"]
    EV --> VIEW["view: snapshot + classify<br/>Withheld carries no value"]
    TR --> VIEW
    STORE --> VIEW
    VIEW -->|"judged before insert"| IDX["recall index, one per store<br/>SQLite FTS5, disposable"]
    IDX -->|"every hit judged again"| SUG["recall query / suggest"]
    VIEW -->|"briefing.prepare"| BRIEF["daimon brief, MCP brief,<br/>Hermes hook, loops"]
    VIEW --> IDV["why, blame, diff,<br/>ledger printers"]
    SS --> BRIEF
    BRIEF --> INJ["injected briefing text"]
    UPS --> SUG
    UPS -.->|"opt-in"| DLV["request-inject"]
    STORE -.->|"opt-in"| RCPT["vitni Ed25519 receipt"]
```

**Persistence** is a flat directory of `<session_id>.json` files plus pointer
files: a global `latest.json` and one `<project-slug>/latest.json` per project,
with `prev-1..N` rotation. Writes are temp-file + `os.replace`, and the
check-rotate-write pointer sequence is serialized by an `flock` on a sidecar
dotfile that **fails open** on contention (`jsonl.dir_lock`, `jsonl.py:266`,
which `store._pointer_lock` delegates to and every ledger append and rewrite
also takes).
A monotonicity guard rejects a write whose session is older than the pointer's.
Per-session files are garbage-collected to the newest 100 by default, never
pruning one a live pointer references.

**Search** is a derived SQLite FTS5 index, declared "NEVER source of truth" in
the module docstring: `~/.daimon/recall.db`, or one file per non-default store
that records which store it was built from. Any doubt — missing, corrupt,
foreign schema, stale fingerprint — resolves to a full rebuild by rescanning
the JSON. There are no incremental upserts: *"correctness over cleverness"*.

**The LLM** is the one external service, and only on the write path. The
default backend is a hand-rolled `urllib` client against any OpenAI-compatible
endpoint (`llm.py` is stdlib — the backend is *named* `litellm` because it
targets a LiteLLM-style gateway, not because it imports the library). A host
CLI becomes the backend only when named: `DAIMON_LLM_BACKEND=claude-cli` runs
`claude -p --model haiku`, and `codex-cli` runs `codex exec` read-only and
ephemeral (`llm.py:1004-1012`, `:1057-1070`). A `gemini-api` preset points the
same client at Google's OpenAI-compatible endpoint with its own key variables
(`config.py:1567-1574`). A `claude` on `PATH` selects nothing
by itself, because *"the identity of the process RECEIVING the transcript"*
should be the operator's choice (#546). Briefing rendering is deterministic string assembly by default — the
LLM re-render is opt-in and post-validated.

### Deployment and ergonomics

- **What has to be running:** nothing. Files and an ephemeral subprocess.
- **Offline:** everything except serialization. `brief`, `recall`, `status`,
  `resolve`, `forget`, `anchor` are all local and stdlib-only. With no LLM
  reachable, no new checkpoints are written and the last briefing keeps
  rendering.
- **API key:** required to *store* anything, unless the operator names the
  `claude-cli` or `codex-cli` backend, whose own auth carries it. This is the real adoption cost — the
  capture path is an LLM call per session end.
- **Install:** one command (`uv tool install`), plus `/plugin install` on Claude
  Code or `daimon hooks install <host>` on another host.
- **Repairable by hand:** yes, and unusually so. Checkpoints are readable JSON,
  the event log is JSONL, and the index is disposable — `rm recall.db` is a
  supported recovery.
- **Python version caveat:** code anchors fingerprint symbols with
  `ast.dump`, whose output is stable only within a Python version. The
  docstring flags this and notes it fails toward "verify", never toward a false
  "live".

## 4. Essential Implementation Paths

**Capture.** `hook/daimon-session-end.py` reads the `SessionEnd` payload and
spawns `daimon serialize <transcript_path>` as a **detached** child
(`start_new_session=True`), then exits 0 immediately — the docstring notes that
blocking `/exit` on a 30-second LLM call is unacceptable. `transcript.from_file`
(`transcript.py`) normalizes host rows into `{role, content, id?}`.

Claude Code
and Kimi rows carrying only tool results are surfaced as `role: "tool"` with a
capped payload, which is what makes outcome grounding possible on those two
hosts and nowhere else (`transcript.py:20-25`).

One predicate, `transcript.excluded_reason`, decides which host
rows a capture never reads: sub-agent sidechains, host meta rows, every
`attachment` row, compaction summaries, a recorded model API request body,
and a named set of host bookkeeping row types, excluded whatever role a row
of that type carries (`transcript.py:1206-1230`). The request body is excluded even
though it carries `role: "user"`, because it replays skill bodies, hook context
and system reminders whose turns are in the transcript as rows of their own
(#1458).
Attachments are where hooks write their output, daimon's own injected briefing
among them, and a summary is text the model wrote that is *"never credited to
the person"*. Until 0.56.0 only the first two were skipped. A transcript that
has rows and no admitted conversation fails the capture instead of producing
an empty checkpoint.

**Extraction.** `serializer.serialize_strict` (`serializer.py:2879`) gates on
`min_messages` (10 by default), counted as text turns plus admitted tool
results minus daimon's own tool output (`serializer.substance_count`,
`serializer.py:2790`), renders the transcript,
and chunks it at 1,200 lines with 100 lines of overlap. Chunks run concurrently
through the D-019 prompt, each cached by content hash under
`(EXTRACTION_VERSION, lane)`, then merge through a second prompt. One schema
validation failure earns exactly one resample, with an appended note — because a
byte-identical retry against a caching gateway replays the same bad body.

**The gates**, in order, all after validation and all deterministic:
`sanitize_importance` → `sanitize_scene` → `sanitize_source_ids` (drop cited
message ids the transcript cannot vouch for) → `derive_stated_by` →
`verify_quotes` → `ground_outcomes` → the `preceding_tool_context` stamp →
`_stamp_llm_provenance` (`serializer.py:3116-3157`). Before 0.79.0 a
`pin_imperatives` pass sat between the speaker and quote gates, pinning every
person-typed line holding *must*, *never* or *always* as a verbatim item that
the quote check passed by construction. Commit
[`537e917dd679ac61ccac9f0d30155e7ae0df56a6`](https://github.com/Daily-Nerd/daimon/commit/537e917dd679ac61ccac9f0d30155e7ae0df56a6)
deleted it with its code-owned key, recall column and age-gate exemption.

**Carry.** `carry.merge` (`carry.py:317`) folds the previous checkpoint's
unresolved items into the new one **by exact copy, in code**. The docstring
records the experiment behind that choice: LLM re-emission lost whole items even
from lossless input, while exact-copy carry held 1.0 fidelity. Items expire by
`scoring.effective_weight` below a floor (0.05) and cap at 8 carried items per
field. Dedup is salient-term overlap with a per-kind generic-term filter
computed per merge — no static stoplist, so it stays language-neutral — plus a
`_quantity_conflict` guard that stops "ten" and "twelve" from merging.

Both write paths carry. Until 29 August 2026 the introspection path —
`daimon end`, which writes a checkpoint from what the agent reports rather than
from a transcript — rotated the pointer chain without calling `carry.merge`,
and because `brief` renders `latest` alone and never walks the `prev-N` chain,
two sessions sharing a bucket left the first session's record unreachable
(#811). The fix moved carry beside the rotation it has to accompany, so a third
write path would inherit the behaviour rather than the bug; on that path it
runs after the provenance strips on purpose, since carry's freeze prefers
`verbatim` and a model-claimed verbatim this path can never check must not beat
extracted prior content.

**Retrieval.** `recall.query` (`recall.py:1492`), behind `search`, runs an FTS5 `MATCH`, AND-joined
first, retrying OR-joined when AND matches nothing, ordered by
`invalidated_by IS NOT NULL`, then `superseded_by IS NOT NULL`, then bm25, then
a silent `frontier` recency tiebreak, and judges every hit before returning it.
`recall.suggest` (`recall.py:1702`) is the
proactive path behind
`UserPromptSubmit`, gated hard toward silence: unknown project, fewer than two
salient terms, or fewer than two distinct shared terms with a matched session all
return `[]`.

**Context assembly.** `briefing.prepare` opens the checkpoint through the view,
which drops withheld values and resolved loops at read time only, and
`briefing.build` orders sections by effective weight (decisions stay
chronological). One allocator, `briefing.select`, fits a 3,000-token budget for
every host: long non-verbatim items are shortened first, then whole items drop
in one global order — stale carried items before anything else, background
sections before actionable ones — and each cut is announced. Verbatim item text
is never rewritten; it may be dropped whole.

**Correction.** `cli._cmd_resolve` / `_cmd_forget` / `_cmd_reverify` /
`_cmd_unforget` / `_cmd_log` append to `events.jsonl` via `store.append_event`
or `append_events`, which refuse a `forgotten:` status from any caller but
forget (before #1139, `resolve --status` could write a tombstone with no
scrub). `forget.run` then walks the forget steps the surface registry declares,
in phase order — tombstone, value-keyed scrubs, id-keyed scrubs, wholesale
purges, derived caches (`surfaces.py:120`). Each step returns what it reached, judged by
reading the surface again, and one that raises is reported by its exception
type and never its message, which could carry the value. Any plaintext surface
left unreached moves the exit code to 4 and names its cure, and `forget
--resume` finishes every phase for every standing tombstone. Among those steps
`scrub_event_fields` (`store.py:2966`) redacts a field whose whole value is the
forgotten one and removes no row.

**MCP.** `mcp_server.py` is a hand-rolled stdio JSON-RPC server — no SDK,
because zero runtime dependencies is a product claim — exposing six read-only
tools (`daimon_recall`, `daimon_brief`, `daimon_projects`, `daimon_status`,
`requests_inbox`, `daimon_admission_epoch`) through thin shims in
`mcp_tools.py` (`mcp_server.py:64-149`, `mcp_tools.py:248-255`). The sixth
returns one constant, the epoch peer admission stamps on its decisions, so a
transport holding messages knows when to offer them again. `daimon_brief` and the
in-process `api.render_briefing` share one body, `briefing.machine_brief`
(`briefing.py:2578`).

**Tests.** 11,630 test functions in 485 Python files under `plugin/tests/`,
which holds 508 Python files and 193,203 lines in all. The count is
`grep -E '^\s*def test_'`, so methods on test classes are included; 11,545 sit
at column 0. The source is 84,329 lines in `plugin/daimon_briefing/`, 78,637
outside its `_hooks/` directory. All are raw `wc -l` counts at the pin.

## 5. Memory Data Model

The checkpoint is a single JSON document:

```json
{
  "session_id": "...", "created": "2026-07-29T12:00:00Z",
  "format_version": "D-019", "project_slug": "-Users-x-proj",
  "transcript_hash": "...", "redactions": {"api_key": 1},
  "working_context": {"active_topic": {...}, "open_questions": [...],
                      "recent_decisions": [...]},
  "epistemic_snapshot": {"strong_beliefs": [...], "uncertainties": [...],
                         "contradictions_flagged": []},
  "worker_queue": []
}
```

An item carries: `text`, `trust` (`verbatim` | `inferred`), `quote`, `because`,
`importance` (1–10), `id`, `first_seen`, `last_verified`, `quote_verified`,
`quote_provenance`, `grounded`, `source_message_ids`, `stated_by`,
`external_state`, `carried_from`, `anchored_to`, and typed `links` of
the form `{type: "supersedes", target}`.

**The contract for every one of those fields is one table.** `field_table.py`
(877 lines) declares, per field of the envelope and of an item, the JSON type,
whether it may be absent or null, who owns it — model or code — and what
happens to an out-of-contract value: reject, clamp, drop, pass or strip
(`ITEM_RULES`, `field_table.py:90`). The serializer's validator and its
normalizers are generated from that table, and the same table renders
`docs/checkpoint-schema.json` (770 lines), versioned by `format_version`, so a
consumer that cannot import daimon can test its own normalizers against the
producer's contract.

The module header records the incident: consumer-side
normalizers had been guesses about the producer shape, and two of them
silently deleted real data — importance clamped to 1–5 against a producer that
writes 1–10, and `quote_provenance.verifier` read as a string where the
producer writes an object. Row order is load-bearing, because the generated
validator applies reject rows in table order and so reproduces which reason a
multiply-invalid input is refused with; two test files pin the table to the
live serializer constants and to the real on-disk corpus.

**`stated_by` is code-owned, and the field the model is least allowed to
touch.** It records whose statement an item is, distinct from
`author`, the machine identity that wrote the checkpoint, and it is derived by
code from the host's per-message speaker joined through the item's validated
`source_message_ids` (`derive_stated_by`, `serializer.py:918`).

The rule is unanimity: bindings naming two speakers, or one speaker and one unattributed
message, yield nothing, because *"picking a winner would manufacture exactly
the misattribution the field exists to prevent"*. A host that owns a whole
session to one person may declare that out of band. The default then fills
only rows the loader marks as authored by the person (`transcript.authored_by`,
a per-host table), never a host-written or unknown row, because a verbatim
quote is usually the assistant's words and a blind default would put the
human's name on them (`serializer.py:742-775`).

Absent means unknown, never the reader: the index stores NULL rather than defaulting to `author`, since a
default *"would make every legacy item a first-person claim"*. The comment on
the code-owned list gives the reason a model-supplied value is stripped: *"a
model naming who said something is an agent asserting an identity it cannot
verify, and the field would carry more authority than any other while being the
least checkable"*.

**Provenance** is layered: `transcript_hash` binds the checkpoint to its source
bytes; `source_message_ids` binds an individual quote to the exact host message
it came from (a resolvable-but-mismatched binding is *dropped* rather than
stored as false provenance); `_stamp_llm_provenance` records which model and
backend produced the extraction; and the opt-in vitni receipt signs the final
blob against the raw transcript.

**Temporal fields are all record-time.** `first_seen` is a birth stamp
propagated by exact text match; `last_verified` is the moment code checked the
quote; `created` is the checkpoint's. There is no validity interval — no
"this was true from X to Y" — so this is **not** bi-temporal, and the atlas's
bi-temporal systems (Graphiti, Gini) answer a question daimon cannot. The
nearest thing, `invalidated_by` on the recall index, holds the latest
contradiction evidence with its timestamp rather than an interval (section 6).

The briefing says which clock it is reading. A carried item whose text names a
PR, an issue, a branch, a file or a dependency version renders with a suffix
such as `(noted 2026-10-16 09:30Z, re-check before acting)`, taken from
`first_seen` (`briefing.stamp_noted`, `noted_suffix`, `briefing.py:736-785`).
A missing, unparseable or future stamp prints nothing, since a clamped one
*"would state a capture time nobody recorded"*, and the suffix is dropped when
worldcheck answered that claim in the same brief. The docstring ends on the
classification this page makes: *"The time is capture, not state."* The
worldcheck outcome ledger beside it keeps the first confirmed and the first
contradicted probe result per note (`store.append_world_outcomes`,
`store.py:2341`), which is an observation time.

**Scope** is the project's bucket, and the bucket's seed is the location slug:
every character outside Python's Unicode `\w` and `-` becomes `-`
(`/Users/x/proj` → `-Users-x-proj`, `store.location_slug`, `store.py:93-107`). It is
deliberately not the Claude CLI's own directory scheme — the two diverge on
underscores, measured over 711 directories — and re-slugging would orphan
every bucket whose path carries one: *"Two slugs is the correct end state, not
one"*.

**Which bucket a folder is, is decided by what the buckets record** (#1384,
`identity.py`, 589 lines). A bucket's directory name is its permanent id and
its `root` file the one binding to a location. `identity.resolve` answers, in
order: a slug the host declared under SEALED; the seed's own bucket when its
root names this folder; the single bucket anywhere whose root does; a legacy
bucket with no root; otherwise an unbound name, which a write creates whole in
a staging directory and renames into place (`identity.py:258-303`, `:514`). A
stamped bucket is never returned for a folder its root does not name. In the
ambient posture a linked worktree binds to its main repository's bucket, but
only when that repository's own `git worktree list` names the exact path; the
`.git` file is never believed (`hostgit.linked_main`, `hostgit.py:970-996`).
Tenant scope skips both the cross-bucket index and the worktree step
(`config.py:873-885`).

Nothing rebinds on its own. A folder no bucket answers for gets one fixed
notice asking the user to run `daimon bucket doctor` themselves, with no
project name in it, because an agent reads it. `bucket adopt` and `bucket
remap` are the only verbs that rewrite a root, and `bucket merge` folds one
bucket into another by appending each ledger line the target lacks and
unlinking the source only once every line is held (`bucket_tools.py:511`,
`:677`, `buckets.py:1047-1065`). All of them refuse on a tenant-scoped home,
and the two rebind verbs refuse under SEALED (`cli/projects.py:282-324`).

A host can state the identity instead. `hostgit.py` (1,310 lines) is the one
module that spawns `git` or `gh` or reads a `.git` entry, and a census test
fails on any other. Under its `sealed` posture, chosen per process or by
`DAIMON_GIT_POSTURE`, the checkout is found by an `lstat` walk below a
ceiling directory, never by git. A `.git` that is a file or a symlink, a
`commondir` pointer, an alternates file, or any config key outside an
allowlist is a refusal that spawns nothing (`hostgit.py:1-136`, `:869-884`).
A host may then `declare` a root's slug and origin, and `project_slug`
returns the declared slug for it (`hostgit.py:1133-1174`, `store.py:93-107`).
The default posture, `ambient`, is the CLI's and runs no gate. The stated
cost of the sealed one is that a linked worktree or a submodule is refused.

Which directories under the store count as buckets is one enumeration.
`store.bucket_dirs` accepts a directory only when `scope.parse_bucket` accepts
its name, and reports any other as a stray that no reader opens
(`store.py:1826-1845`). The machine-wide forgotten-key walk does not use it:
it reads every directory that is not one of the store's own internal ones
(`store.py:3557-3571`).

The slug is a directory name, a stamped column in the index, and a
read-path filter in both. **Every latest-read names two things**: a
`Route` — the project's own pointer only, or own-then-global — and an
`Admit` rule — any payload, or only one whose stamp is this project's or
nobody's (`store.py:2078`, `:2090`). Both are required keywords with no
default, *"so an omitted argument is a TypeError instead of a silently
unsafe answer"*, and the one reader the persist path uses,
`read_own_stream_latest` (`store.py:2098`), takes no policy argument at
all: nothing an environment variable can reach may change what carry
writes.

The comment where the previous single `fallback` flag was deleted names
the reason: *"fallback named a mechanism while callers reasoned about a
policy; four defects shipped from its default"*. One of the four was the
session-start injection — a project with no bucket of its own was briefed
with another project's checkpoint on its first session, on the one path
with no human reader (#784). The injection route falls back to the global
pointer only when the project is unknown or the operator opted in with
`DAIMON_BRIEF_GLOBAL_FALLBACK` (`briefing.injection_read_route`,
`briefing.py:432`). A refused foreign payload leaves behind a `Marker`
of exactly two header fields, slug and created, *"and NOTHING more"*.
Stdout inside an agent session is checkpoint input, so a wider marker
would copy foreign content into this project's checkpoint (scar 0055).

The contract is a forty-cell table, ten store states by four
route-and-admit pairs, each cell marked by *why* it holds — forced by
shipped behaviour, definitional, or additive — in `test_read_contract.py`,
and a manifest test pins that own-then-global never appears in the four
modules that persist what they read or hand out ids (scar 0063). The
display path keeps its old shape: a header saying activity is in another project,
never a hundred foreign lines under a warning.

**Tenant scope is a host decision, not a caller's.** `DAIMON_TENANT_SCOPED`
(`config.py:586`) makes every caller-chosen cross-project address a refusal:
`--slug`, `--all-projects` and a `--project` naming another bucket on the CLI,
the same three selectors on the MCP tools, and `daimon projects` and MCP
`daimon_projects` show only the caller's own bucket, through one enumeration
(`view.buckets`). One layer down, `view.read_scope` ignores an in-process
`all_projects` request under tenant scope and returns the caller's own slug
plus the host allowlist (`view.py:402-427`). The reasoning
is that for a host running one daimon home with a project directory per
person, those surfaces are *"cross-tenant read and enumerate primitives, one
prompt injection away from every tenant's memory"*.

`DAIMON_EXTRA_READ_SLUGS`
(`config.py:674`) is the host declaring, out of band, which other buckets a
session may read ambiently; an entry that is not slug-shaped is dropped rather
than widened into a path, and no write path takes a slug. The refusal is loud
by design: *"a caller who asked for a scope and silently got their own instead
would read the answer as complete"*. What this is not is isolation — one
process, one home, one `author` string — and the flag is read from the process
environment, so it is exactly as strong as the host's control of that
environment.

**Both read surfaces hold the boundary; the environment bounds the grant.**
One function decides every read scope: `view.read_scope` returns
`Own`, `Named`, `All` or `Denied`, and a project with no slug is `Denied` and
reads nothing (`view.py:402-427`). Two callers put a grant in front of it,
through one comparison, `_decide`, which asks whether the request leaves the
own bucket — another `slug`, `all_projects`, the global pointer, or a
`project` path whose bucket is not the server's own (`view.py:500-516`).

`model_read`, which every MCP handler reaches through `mcp_tools._read`,
refuses such a request out loud unless the host set
`DAIMON_MODEL_CROSS_PROJECT`, and never under tenant scope
(`view.py:519-538`, `config.py:628-637`, `mcp_tools.py:73-91`). Without the
grant the tool schemas do not declare the selectors at all, and
`daimon_projects` lists only the own bucket (`mcp_server.py:34-61`,
`mcp_tools.py:190-202`). `test_mcp_model_scope.py` walks every declared tool
argument and fails one that is neither a classified selector nor a listed
non-selector, and asserts that every selector is refused without the grant.

`cli_read` is the same comparison with a second way to be granted
(`view.py:540-574`). A request that leaves the own bucket is answered when a
person is at the terminal, as `cli/_observe.py` reads it, or when the host set
the same `DAIMON_MODEL_CROSS_PROJECT`, and never on a tenant-scoped home.
Otherwise the CLI exits 2 with a refusal that names both ways out
(`config.py:659-670`). `_resolve_project`, `_refuses_caller_scope` and the
brief verb are its callers (`cli/__init__.py:167`, `:258-270`,
`cli/brief.py:265`), and a test asserts that each passes the observed terminal.

The shipped skill says *"the host or the person at the terminal decides which
project you read, never you"*, and tells the agent to ask the user or send a
`daimon request` instead. It adds that *"A refusal is final"* and names the
workarounds it must not use (`skill_content.py:316-329`). So
**`scope_enforced` is awarded**: a stored bucket key filters every read, and
an agent driving a shell without a terminal cannot choose another bucket by
argument. Every unaddressed read also holds the stamped column and the
route-and-admit rule.

The limit is stated in the test that pins it, *"A guardrail, not isolation"*.
The grant is read from the process environment, so a same-user shell that sets
the variable, or reads the store files directly, is outside what daimon can
stop (`test_cli_read_follows_host.py:275-286`). The refusal an agent reads
names that variable.

**Staleness** has a dedicated read-time signal. `briefing.stamp_stale_carried`
(`briefing.py:690`) stamps carried items whose effective last-verified age
exceeds seven days, and they are the first items the budget drops. The
threshold's docstring states the reasoning: a fresh checkpoint restating a
carried item **is not corroboration**, because both sources trace back to the
same agent-written original (`config.stale_days`).

## 6. Retrieval Mechanics

There are three read paths, and only one of them is search.

**Automatic injection** is the primary one and does no ranking beyond weight
ordering: `SessionStart` renders the project's latest checkpoint. This is the
"retrieval declines" case the atlas keeps asking about, inverted — the system
never chooses *what* to inject per turn, it injects the working set and bounds
it at 3,000 estimated tokens.

**Lexical search** (`daimon recall`) is FTS5 bm25 over `text`, `quote`, and
`scene`. `plugin/daimon_briefing/` holds no embedding and no reranking
model. `_dedupe_rows` collapses the same item appearing once per checkpoint that
carried it, with a 4x overfetch so dedup does not under-fill the limit.
Superseded items rank down but are **never hidden** — "an old decision is still
evidence" — and contradicted items rank below them, on the same terms. The
rows a search cannot return are a forgotten value and a value a person
quarantined. Neither is inserted at rebuild, and every hit is judged again
before it is returned, so the exclusion is both a property of the index and a
predicate on the read (section 2). A withheld row never fills a result slot.

Both `search` and `suggest` read the project's own slug plus any host-declared extra
slugs. Where the caller holds a grant (section 5), an explicit slug is the scope
and `all_projects` is everything, and a hit from another scope names its origin
project in the rendered line.

**A contradiction is a rank input, and only a probe writes it.** The index has
two Graphiti-inspired slots, `superseded_by` and `invalidated_by`, and the
module docstring is careful about what the second holds: evidence, not a
verdict. `_apply_verification_invalidations` (`recall.py:780`) folds each
bucket's own `verification.jsonl` at rebuild and stamps an item's standing
contradiction as `"<check>:<reason>@<ts>"`. The fold is by timestamp and never
by line order, and it is bound to this install's `author`, so machine-local
evidence can never brand another author's copy of the same item id.

Four check classes may write the slot: `receipt`, `file-exists`,
`branch-state` and `pr-state` (`_INVALIDATION_CHECKS`, `recall.py:772`;
`store.WORLD_CHECKS`, `store.py:2391`). Capture-time rejection rows describe
the capture rather than later disproof, and a model-flagged contradiction has
no path to the slot at all — *"derived world evidence writes the slot, or
nothing does"*. A dependency-version contradiction stays a transient
annotation on the briefing (`_WORLD_LEDGER_CLASSES`, `worldcheck.py:214`).

**A world verdict is bound to its claim, and a cure clears only that claim.**
`worldcheck._claim_key` (`worldcheck.py:217-222`) hashes the probe class, the
target and the expected assertion, so the ledger row carries no raw target.
`latest_world_verdicts` keeps the latest verdict per item, class and claim key.
`latest_invalidation_verdicts` (`store.py:2494`) then summarises the item for
the index under one rule: *"ANY outstanding contradiction wins"*. Scar 0117
records the bug this prevents — taking the
latest verdict across a whole item *"lets a receipt confirmation erase
unrelated contradiction evidence"*.

Every briefing path collects the evidence. `briefing.prepare` runs the probes
when `DAIMON_WORLDCHECK=1` and the caller names a project directory
(`briefing.py:1120-1127`). The renderer writes nothing: `daimon brief`, the MCP
`daimon_brief` tool, the host API and the Hermes hook each hand the rows to
one commit, `effects_commit`, after the text is produced
(`briefing.py:2663-2690`, `cli/status.py:88`). An MCP brief read by `slug`
runs no check, because a slug names a bucket and not a repository path
(`mcp_tools.py:180`). The project's configuration page states the cost: about
three seconds worst case per brief, during which the single-threaded MCP loop
answers nothing else. Until 0.64.0 only the CLI brief collected.

Both read paths sort the same way, and `suggest` reaches that ordering twice. Its candidate-fetch SQL and its final Python sort
each apply two boolean tiers before `match_score` is consulted: invalidation
primary, so every non-invalidated row sorts ahead of every invalidated one, and
supersession secondary within each half. That mirrors `search`'s `ORDER BY`
literally, while `search` keeps a three-way split inside the superseded half
that puts a person's recorded resolution below a model-authored link. The tier
has to bind before the fetch and not only at the end: the candidate window is
256 rows (`_SUGGEST_CANDIDATE_LIMIT`, `recall.py:1673`), and a wall of strongly-matching demoted rows can fill it on its
own and truncate a weaker, better-tiered row away before the Python sort ever
sees it.

Inside a tier the weights do the work. `suggest`
multiplies by 0.4 for contradiction, 0.7 for a supersession the
model's typed link wrote and 0.5 for one a human resolution wrote, stacking
because the axes are independent — a replaced decision was right at the
time, whereas contradiction says a check disagreed with the claim itself
(`_suggest_weight`, `recall.py:1676`, `_RESOLVED_WEIGHT`). The read side
demotes in the order the write side keeps, the resolution fold
overwriting the link fold, and an unattributed row — legacy, or a writer the
fold could not name — takes the model-link rate, *"the weaker claim, never the
person"*. Neither filters, on the ground that the
evidence is machine-local and *"burial must remain visible and reversible
rather than silent"*.

Invalidation was a weight-only penalty on `suggest` until #1063, so a strongly
matching invalidated row could outrank a weaker live row. Four committed cases
pin the tiers: an invalidated row built to outweigh a live one sorts after it,
a row with both marks lands lowest, a wall of invalidated matches cannot
starve the fetch window, and `suggest` and `search` agree on one live, one
superseded and one invalidated row.

That window is also where this design comes closest to the filter it refuses
for machine signals: a demoted row past the 256th candidate falls out of the pull
entirely. It is a consequence of ranking rather than an admission predicate —
nothing reads the mark and decides what may be returned — but it is the edge at
which "ranked down, never hidden" is paid for by the truncation instead of by
the reader.

**The delivery log records refusals as well as admissions.** Every recall row
carries a `rank_score`, the `relevance * weight` product `suggest` sorted on,
beside the raw bm25 `match_score`, and `daimon stats` summarises both. When a
pull delivers nothing, all three recall surfaces write an honest-empty row
carrying `best_refused`, the raw score of the strongest candidate an active
gate turned away, and a guard keeps it from counting as an injection. A log
that records only deliveries cannot answer what a gate cost.

The cure is the better half. A passing probe on a claim that currently stands
contradicted appends a cure row — `receipt-ok`, or the world check's name with
`-ok`. Once no claim on the item stands contradicted, the fold clears
`invalidated_by` and writes `cured_by`, because clearing alone had made
*"challenged and survived"* indistinguishable from *"never questioned"*.

A cure row is written only when it changes something (`append_receipt_cure`,
`store.py:2522`; `append_world_cure`, `store.py:2509`). The rejection ledger
therefore stays a ledger of problems found rather than work done, and
`verification_counts` excludes cures — *"a cure is not a catch"*. One ordering,
`_latest_verification_verdicts` (`store.py:2442`), serves both cure gates and
the index fold, because *"a recorder deriving from a different view than the
verifier is the failure this codebase keeps paying for"*.

`superseded_by` gained the same discipline in a `superseded_source` column:
`link` when the model's typed link wrote it, `resolution` when a human's event
did, the second overwriting the first. Both writers produce a bare id and the
column is a rank input, so the ambiguity was acted on rather than merely
displayed.

The cure has no human channel, on purpose. The comment beside the confirmation
checks says a human ruling on a contradiction *"stays deliberately unbuilt,
because that WOULD widen the model"*. A person who distrusts a claim outright
has the quarantine ledger, which withholds where this slot ranks.

**The weight is published with its arithmetic.** `scoring.explain`
(`scoring.py:147`) returns the same ordering key `effective_weight` returns,
together with the inputs and factors that produced it and a `computed_at`
stamp, because a weight decays and a stored one *"still looks authoritative"*.
The bar it sets is that a consumer can redo the multiplication and land on the
published number. Two rules in the payload are the reusable part: a substituted
importance is labelled `default`, since an unscored item is not an
importance-5 item, and an unstamped item publishes `age_days: None`, never 0.0,
because unknown age and brand new are different facts. The factors are derived
independently of `effective_weight` and pinned to their product by test, since
a delegating wrapper would make the obvious equality assertion a tautology.
`daimon why <item-id>` renders the same receipt for a person.

**Proactive recall** at `UserPromptSubmit` is the one place ranking gets
interesting: FTS5 relevance multiplied by `scoring.effective_weight`, which is
`importance/10 × tiered recency × per-type linear decay`, with one inversion —
open questions past a 14-day expected lifespan get an *escalating* boost
(`age**1.5 / 100`, capped at 3.0). Staleness means "unresolved", not
"irrelevant", for that type alone. Per-session cooldown files stop the same
suggestion firing repeatedly.

**Failure modes.** The honest one is under-recall: a purely lexical index over
extracted sentences cannot find a memory the user describes in different words,
and the extraction is itself a lossy summary of the transcript. The committed
benchmark measures exactly this and the numbers are modest (§10). Over-recall is
structurally bounded — the briefing is capped, `suggest` defaults to silence,
and cross-project reads require an explicit selector and a grant.

## 7. Write Mechanics

Writes are **deferred and detached**. The `SessionEnd` hook returns immediately;
the child does the LLM work and writes when it finishes. Nothing on the agent's
critical path blocks. A spawn is skipped when a serialize for the same
transcript stem is in flight. Two runs of one transcript were measured
as last-writer-wins and uncorrelated with quality, and the case that
reaches it is Codex, where a `Stop` child can be running when `SessionEnd`
fires (#813). The guard fails open, since *"a broken guard must not cost a
capture"*.

**Lag before a memory is retrievable:** the duration of the serialize call —
tens of seconds for a short session, minutes for a chunked long one — and, in
practice, until the *next* session starts, since the briefing is a session-start
artifact. On Claude Code the transcript is serialized once, at session end. On
Codex and Kimi a `Stop` hook also serializes mid-session, throttled by default
to one run per 300 seconds (`hook/daimon-codex-stop.py`,
`hook/daimon-kimi-stop.py`). Antigravity has no session-end event, so its
`Stop` hook is the capture path, under the same default throttle
(`hook/daimon-antigravity-stop.py:1-24`). Proactive recall excludes the current session
(`recall.py:1750-1751`), so a mid-session checkpoint reaches the session that
wrote it only through an explicit `daimon recall`. That is a deliberate scope
choice, and it means daimon cannot remember something said thirty seconds ago.

**A second door fills the store from past sessions.** `daimon import` plans a
bounded run before it spends anything (`importer.py:1-45`). Each transcript
must stat and name one session, and it must belong to the project by its
recorded working directory. It must not have been captured before, by the ledger or
by a success line in `serialize.log`. It must not be the live session — the
host's session id, or a file modified inside 600 seconds (`importer.py:66`).
It must also clear the too-short gate. The planned call count comes from the
serializer's own chunk arithmetic, and discovery takes the five newest
transcripts unless told otherwise (`:70`).

Each session then goes through the
live capture, `capture.run`, to `store.write_checkpoint`, so the forget and
admission gates are the same ones (`cli/serialize.py:256`, `capture.py:135-143`).
The import door stamps the code-owned `capture_door: "import"` after the
model's keys are stripped, and the briefing prints an imported-history note
off that stamp. A checkpoint that lands behind the live latest keeps the
pointer where it is, and its items do not inherit the later session's birth
stamps (`store.py:624-631`).

The first failed session stops the run, and heal
never retries an import attempt (`ledger.py:695-696`).

**A third door opens one loop mid-session.** `daimon loops add` and
`api.open_loop` call `loops.open_loop`, which appends one `opened` row to
`events.jsonl` and nothing else (`loops.py:1-17`, `:362`). The row is pending
while it was written after the latest checkpoint, the view shows it before any
serialize (`view.with_pending`, `view.py:1311`), and the next checkpoint write
absorbs it into the chain (`carry.absorb`, `carry.py:685`). The text is refused
rather than cut: over 500 characters, more than one line, a forged
`[o-…]` handle, or a forgotten value, checked through the same
`policy.admit_checkpoint` a capture passes (`loops.py:108-112`). The CLI writes
the tier it observed of the terminal and the API always writes agent tier, so
*"an agent's open can add work; it can never close, withhold or verify
anything"*.

**Background passes** are bounded. There is no consolidation sweep over the
whole store: carry touches exactly the previous checkpoint, and the only
whole-corpus pass is the index rebuild, which is pure file scanning with no
token cost. Token spend scales with sessions ended, not with corpus size. The
chunk cache persists across successful serializes so a grown transcript re-pays
only for its new chunks.

**Deduplication** happens in carry, not at write: exact text match first, then
salient-term overlap. On a dedup hit against a *verbatim* prev item, the prev
item's text and quote **overwrite** the reworded native twin — a freeze, with
the reconsolidation literature cited in the comment. Inferred items are allowed
to reword.

**Correction and deletion.** `resolve` closes a loop. `forget` is the strong
form: the item is deleted from the live checkpoint, the checkpoint is rewritten
and its receipt re-minted, and `forgotten:<sha256[:12]>` events are appended
on the item id, its siblings and a key ref, carrying a content hash and never
the text (section 2). `forget` then rebuilds the live
index at once and deletes every other cache of the same store
(`recall.refresh_store_caches`, `recall.py:696`). The build judges each row
before it is inserted, so a forgotten value, or any row carrying a forgotten
item's id, across every historical checkpoint, is never written to the index,
and it runs with `secure_delete` on.

**A re-extraction is refused at the write.** `write_checkpoint` runs every
checkpoint through `policy.admit_checkpoint` (`store.py:1623`). Its
`drop_forgotten` removes any item whose canonical text hashes into the
forgotten set before the item is stamped, signed or indexed
(`policy.py:87-100`). The docstring names what that buys over a filter on the
read: it is *"not merely a render-time withhold, which leaves the value sitting
on disk"*. `test_forget_reassertion_e2e.py` asserts the forgotten sentence is
absent from the live checkpoint file after a second session re-extracts it,
beside a never-forgotten twin that must be present
(`test_forget_reassertion_e2e.py:125-128`).

The gate cannot be satisfied by an empty set. `write_checkpoint` reads the
project's `events.jsonl` once, through `admission_gate`, for the forgotten keys
and the ledger's health together (`store.py:1472-1492`). A ledger that is
transient or unreadable refuses an admission or a human write with
`jsonl.Refused` before a byte lands; a degraded one is proven, its good lines
the set. A refused capture lands in `serialize.log` as `admission refused`, is
held back without burning a retry, and `daimon heal` serializes it once the
ledger reads again. `test_an_admission_is_refused_when_events_is_unreadable`
pins the refusal (`test_write_checkpoint_posture.py:68`). Every other ledger
write judges its health the same way, under the ledger lock, from a write
column on the surface registry.

`daimon heal --all` repairs every healable session in scope serially under one
machine-wide lock, and `api.heal_plan` and `api.heal_all` let a host plan and
launch that run. A call whose project resolves to no bucket, naming no session
and not `everywhere=True`, plans nothing, because *"an empty slug must never
widen a plan to the whole machine"* (`heal_host.py:22-34`, `:48-49`).

That is a genuine rejected-value tombstone, and the key is canonical rather
than literal. `normalize.canonical_text` strips what the display hides,
collapses whitespace, decomposes, casefolds, **translates confusables** through
a substitution table, and composes once at the end, so it is a fixed point by
construction (#1438, `normalize.py:135-158`). `content_key` then bounds the
input length and truncates a SHA-256 digest to 16 hex, under a docstring that
names the direction it fails in — *"a prefix collision over-blocks, the
fail-safe direction for a deletion guarantee"*. A system that deliberately
accepts over-blocking on a deletion key has thought about which error it would
rather make.

Changing that fold changed the key, and a tombstone holds a hash with no text
to hash again. So every question of the form *is this text forgotten* asks with
`content_keys`, the current key and the frozen pre-#1434 one, while every new
tombstone writes the current key alone (`normalize.py:166-216`). The policy
gate, the forget path and the read view ask through it.

The ledger is consulted where it has to be to matter. `forget` appends the
tombstone **before** the rewrite and removes by value, so a sibling id carrying
the same text cannot survive; the index build judges by content key, so a
historical session cannot reintroduce a copy; and the supersede-candidate
emitter skips values in the ledger, which is the write path most systems
in this atlas leave open. Deletion also reaches the serializer chunk cache, and
the way it does is the honest version of a hard case: cache entries are keyed by
chunk text and cannot be searched by value, so the cache is purged **wholesale**
rather than selectively.

**Noisy and malicious input.** Secret redaction runs at capture over `text`,
`quote`, `scene`, and link targets, with the pattern module shipped to the hook
directory and a test pinning the shipped copy byte-identical to the package's; a
stale install missing it *skips* the write rather than persisting raw text.
Supersede-candidate payloads are shape-gated before they can reach a rendered
command suggestion, because that string rides into injected LLM context and is
an injection surface. Every prompt that embeds session text — extraction, the
partials merge and the LLM briefing render — wraps it in a fence whose markers
are a domain-separated hash of the wrapped text, so the text cannot contain its
own end marker. The module calls it *"a mitigation, not a guarantee"*
(`fence.py:1-17`). Regexes that scan checkpoint text use bounded quantifiers
by house rule, with a scar file recording the quadratic-backtracking incident
that made it one.

## 8. Agent Integration

Integration is via **host hooks**, which is what makes this feel different from
the MCP-tool systems in the atlas: the agent does not decide to remember, and
does not decide to recall at session start.

- **Claude Code:** a plugin (`.claude-plugin/`, `hooks/hooks.json`) wiring
  `SessionStart`, `UserPromptSubmit`, `SessionEnd` and two `PreToolUse` hooks
  on `Bash`. Described as live-validated daily. The prompt hook carries two injections in one
  interpreter: an opt-in delivery of undecided cross-project asks
  (`DAIMON_LIVE_DELIVERY`, default off, given a 1.5-second slice of the hook's
  budget) and then proactive recall. A second hook entry would spawn a second
  interpreter per prompt for every user, to serve a feature that ships off
  (measured at ~36 ms). Their noise gates are
  separate on purpose: recall skips slash commands, while *"an ask addressed to
  this project is owed regardless of what the user typed."*
- **Claude Code, before a shell action:** the first `PreToolUse` hook runs
  armed ruling checks (section 9). The second, `daimon-action-recall.py`, runs
  a recall keyed on the shell command, because a prompt that names no action
  brings no memory about it. It is a separate interpreter so that a recall
  fault can never turn a ratified deny into a silent allow, and it never emits
  a permission decision. On Claude Code it is `record-only`: the query runs and
  the ledger row exists, and nothing is injected until the rows show the line
  would help (`hook/daimon-action-recall.py:1-46`).
- **Windsurf:** live-validated. **Codex:** live-validated capture since
  6 August 2026, per the README. **Gemini:** the host page names a version floor and an
  unverified half — the upstream `transcript_path` stub was fixed in
  `gemini-cli` v0.21.0, so the path arrives, and *"Whether a Gemini
  transcript actually parses into a checkpoint is unverified by this project"*.
  The page tells the reader what to look for and what to report.
  **Antigravity:** briefing and capture, live-validated on one CLI version per
  the README. A Hermes path shares the brief hook's render.
- **MCP:** opt-in, read-only, six tools. Every `daimon_recall` row carries a
  `status` field: a plain-words phrase when the row is resolved, superseded,
  contradicted or cured, and `null` when it is live. It shares one parse
  (`recall.describe_status`) with the CLI's text mode and the hook line. The
  tool had returned the raw `superseded_by`, `invalidated_by` and `cured_by`
  columns and nothing else, and the commit that changed it,
  [`7ce0ddef0bd8094af30e82737a03deb5b271ee25`](https://github.com/Daily-Nerd/daimon/commit/7ce0ddef0bd8094af30e82737a03deb5b271ee25),
  gives the rule: *"A pull and an injection should never describe one item two
  ways"*. The field is added after telemetry records the delivery, so the
  recall ledger's row shape is unchanged.
- **MCP brief:** `daimon_brief` deliberately serves the
  deterministic render — "a machine consumer wants stable bytes" — and refuses
  to fall back to another project's checkpoint, returning an orientation message
  instead. That refusal is labelled in the source as contamination, not
  convenience, and on a tenant-scoped home even the project *count* in that
  message is zeroed, because *"even the count is enumeration."* The same body
  serves the in-process `api.render_briefing`, which returns the text with a
  state — `briefing`, `closed`, `no-checkpoint`, `empty` or `unavailable` —
  and never raises (`briefing.py:2578-2647`).
- **Skills:** two, in `skills/`, teaching the agent when to call `resolve` and
  how to end a session. They are procedural instructions *about* daimon, not
  procedural memory in the Voyager sense. The packaged skill text also teaches
  `daimon trust propose --by agent`, and says `confirm`, `dismiss` and
  `release` are human-only: *"print the command, never run it"*
  (`skill_content.py:296-308`). It leaves `reverify` to the person and says
  *"`forget` stays human-only"* (`skill_content.py:254-255`).

**The human's half has a surface.** `daimon decide` lists what is waiting on a
person: undecided asks, quote-verified amendments awaiting confirmation, and
agent-proposed rulings, refutations and quarantines awaiting a human verdict.
Its composer (`pending.py`, 913 lines) is a pure reader with a structural
admission rule: *"A record belongs here only when some verb's write path
REFUSES a non-human channel… No guard, no entry"*. That test is checkable, and
it is why an agent's own proposal cannot promote itself onto the queue. A
candidate quarantine enters through `_trust_rows` (`pending.py:303-330`) with
its `confirm` and `dismiss` commands, and its headline is the reason, cut to
one line through the shared display helper, never the quarantined value.

The composer writes no `surfaced` stamp. That stamp is what staleness is
measured against, and a composer that stamped would make the person reading
their queue the mechanism that ages asks out of the agent's panel — *"decay
inverted into deletion"*. Other projects' queues appear as integers only, and
only to a caller holding the CLI grant; their text is behind `--all-projects`,
which takes the same grant (`cli/lifecycle.py:1409-1427`). The reason is scar 0055's: inside an agent
session CLI stdout is checkpoint input, so printing another bucket's text
copies it where the origin project's `forget` cannot reach. Ordering is
blocking first, then oldest first — *"this is a backlog, and the oldest
undecided item is the one rotting"*.

An amendment row shows what it is about before a person decides. It carries the
target item's own text, slug-scoped and capped at 120 characters, and the state
it is claimed to move from and to (`open → progressed`). It also says where the
quote was found — `in a user turn`, `in tool output`, `agent's own words ⚠`,
`source unknown ⚠` — which names the evidence role and never who spoke.

Rows sharing evidence collapse into one fan-out card with a confirm line per
target and a single `reject all`. **There is no pre-assembled `confirm all`,
on purpose.** The card exists to force the question *"does one quote really
close these N things?"*, so *"it must never hand over a one-paste yes — if the
human decides yes, they type the ids"*. `amend ratify` and `reject` take
several ids and check every one against the current fold before the first
write. One unknown or wrong-state id refuses the whole batch with nothing
written, and the human-channel check is unchanged.

Model agency over memory is deliberately low. The model proposes items and typed
supersession links inside one constrained JSON emission; it cannot write
code-owned fields. An agent with a shell reaches two lifecycle verbs. Its
`resolve --by agent` is a candidate until capture finds the quoted evidence in
the transcript (section 2).

The second, `forget`, *"takes no --by and asks no confirmation"*
(`cli/lifecycle.py:377-393`). It demands a terminal in two
branches only, to remove an active ruling and to forget a value a person
quarantined (`:539-554`). The skill text calls `forget` human-only, and no code refuses an
agent that forgets an ordinary item. The tombstone records which it was: its
`source` is `agent` when no terminal was attached and `cli-tty` when one was
(`store.py:2659-2667`). Reverify, ratify, confirm, release,
`forget --resume` and `unforget` check for a terminal, and `unforget` has no
agent channel at all, so an agent can delete but cannot undo a deletion. The counterweight is that
a wrong extraction persists until someone notices it in a briefing.

Porting to another host is cheap: the adapters are thin, stdlib-only
scripts sharing `_daimon_hook_lib.py`, and the contract is "read the payload,
spawn the CLI". The one non-portable piece is tool-result parsing, which
Claude Code and Kimi support and no other host does — so outcome grounding is
silently a no-op everywhere else, by design, since absence of evidence about the *host* is not
evidence against the claim.

**A human verdict has to be made where a human can be.**
`_human_cli_channel` returns *"the observed human channel, or refuse[s] an
unattended write"* — and what it checks is whether a terminal is attached
to stdin, asked in `cli/_observe.py` and nowhere else. With no
terminal attached, the write does not proceed: the caller is told that the verb
*"is a human verdict and requires an interactive terminal"* and is given the two
honest ways forward, run it from a terminal, or declare what it actually is with
`--by agent --evidence "<verbatim transcript quote>"`. The recorded source is
then the observed channel rather than whatever the caller passed, the comment
making the distinction explicit: the agent path writes `source="agent"`, *"NOT
`args.status`/`"cli"`"*, and human writes carry the channel that was observed.

Most systems in this corpus establish that a person approved something by
accepting a flag that says so. This one asks whether anybody is there, treats
the absence of a terminal as evidence that nobody is, and makes the alternative
a declaration of agency with a quote attached.

## 9. Reliability, Safety, and Trust

**Provenance** is the strongest axis. Transcript hash, per-message quote
bindings, model/backend stamp, a lifecycle event log, a separate rejection
ledger, and an opt-in Ed25519 receipt binding the exact checkpoint bytes to the
exact transcript bytes. The split of verification effort is documented and
deliberate: the briefing does a cheap sidecar-present-and-hash-matches check with
no subprocess, and full signature verification lives in an on-demand
`verify-receipt`. When the cheap check fails, every `verbatim` label in the
render is downgraded to `⚠ unverified (verbatim)` and a header note is
prepended.

**Corroboration is a separate axis, and the rule governing it is the
best-argued thing in the repository.** When another session independently
restates a claim, a namespaced pointer row records *who agreed* — status
`corroborated-by:<session>`, source `serializer`, and **no `item_text`, ever**.
The docstring gives the reason: *"this log is append-only and never rewritten, so
a value written here outlives every deletion the user can ask for"*
(`capture.py:355-356`).

That rule keeps the corroboration rows out of the conflict between an audit and
a right to erasure, which most systems in this atlas either ignore or discover
late: they hold pointers and witnesses, so there is nothing in them for a
deletion to miss. The docstring's premise is the part to check against the
code. Resolve and reopen rows on the same log carry `item_text`, and forget
rewrites them in place, as the next paragraphs describe.

Items under a value tombstone cannot be corroborated at all, idempotency is bound to
every row ever written rather than to the rows that currently count (so a
demotion cannot hand an existing witness a second vote), and the gates are
documented as refusing in one direction: *"a missed corroboration costs a boost;
a forged one costs the axis"*. It renders as a badge and is stated never to
become a trust class, so independent agreement cannot launder an `inferred` item
into `verbatim`.

**Two event streams, kept separate on purpose.** `events.jsonl` holds
lifecycle facts; `verification.jsonl` holds one row per *rejection* the checkers
made. The comment explaining why they are not one stream is the sharpest piece
of design reasoning in the repo: the resolutions fold keys on `item_ref` alone
and treats any unknown status as resolved, so writing a rejection there would
**hide the very item it describes** — from the briefing, from carry, and from
recall. A downgraded item must stay visible and merely read as inferred.

**`events.jsonl` is the mutation audit, with one documented carve-out.** No
production path removes, adds or reorders a parsed row. `write_event`'s
docstring names the exception, `scrub_event_fields` (#599), *"forget's
redaction-in-place, which replaces a field VALUE but never drops, adds, or
reorders rows"* (`store.py:2801-2839`). It runs only after the forget's
tombstone lands, replaces an `item_text`, `status` or `note` whose whole value
folds to the forgotten key with a marker, and holds the ledger lock
`append_event` takes (`store.py:2966-3044`).

The tombstone rows are the record of that redaction. Each carries the content
key and a timestamp, and the id row carries the reason. The `source` is the
tier the CLI observed, `cli-tty` with a terminal attached and `agent`
without, and no row names an author (`store.py:2773-2798`,
`forget.py:152-190`, `cli/_observe.py:52-63`). Rows written before 0.64.2
say `cli` whoever ran the forget, and the ledger is not rewritten to correct
them. The memory ledgers beside it are erased differently: the
refutation, amendment, request and relation ledgers lose every row of a
matched record, and a quarantine's prose is redacted in place
(`refutations.py:890`, `amendments.py:618`, `requests.py:3405`,
`relations.py:551`, `trust.py:631`). No production path rewrites
`verification.jsonl`, and it records checker rejections and cures rather than
lifecycle mutations.

**Prompt injection.** Partially addressed and honestly bounded. Session text
inside daimon's own model prompts is fenced (section 7), while the briefing
injected into the agent is trust-labelled rather than fenced, so a transcript
containing hostile text can produce an item — but it will be an item with
a verified quote attributing the text to the transcript, which is a materially
different failure from an unattributed "fact". The candidate-id shape gate is an
explicit injection defence at the one place free-form event text reaches
rendered output.

**Concurrency.** Every ledger append goes through `jsonl.append_lines`, one
unbuffered write per batch, and every append and rewrite takes the bucket
`flock` the pointer writes take, bounded and fail-open (`jsonl.py:266`,
`:434-488`, `:979-1019`). The event fold is order-independent by construction.

**Data loss.** Low. Checkpoints are atomic writes with pointer rotation and
generous GC. The index is disposable. The one real exposure is that the *live*
memory is a single pointer: if carry drops an item and no later session
re-extracts it, it survives only in historical session files and the index,
reachable by `recall` but never again by a briefing.

**The ledgers lost rows to their own rewriters until 0.53.0.** Each split text
with `str.splitlines()`, which also breaks on the U+2028, U+2029 and U+0085
that `ensure_ascii=False` rows hold raw, so a forget tore such a row into
fragments the deleters dropped and the events scrub wrote back unparseable. The
privacy audit split the same way and reported the file clean, and the scrub
took no lock, so a racing append was lost (#1139, #1145, scar 0112).
`jsonl.split_rows` splits on `"\n"` only, and `jsonl.rewrite` writes every
unparseable line back verbatim. `daimon ledger repair`, on no MCP or skill
surface, moves torn and unparseable lines into a declared
`<name>.quarantined-lines` sidecar that forget also reaches, leaves parsed rows
byte for byte, and re-runs forget (`ledger_repair.py:242-274`). `daimon
status` counts the rows that hold a forgotten value.

**Uncertainty representation** is the point of the system, and it does it in
four registers: the trust class, the `uncertainties` field, the
`VERIFY BEFORE TRUSTING` section driven by `external_state`, and the opt-in
`worldcheck` pass.

**`worldcheck` is where a stored claim is checked against the world**, and it
covers five claim classes (`worldcheck.py:112-122`):

| Class | Answered from | Shells out |
| --- | --- | --- |
| `pr-state` | `gh pr view` / `gh issue view` | yes |
| `file-exists` | `Path.exists()` | no |
| `branch-state` | git's on-disk refs | no |
| `dependency-version` | the lockfile or manifest | no |
| `receipt-validity` | the item's origin checkpoint's Ed25519 receipt | no |

Four of the five are pure disk reads, so the majority of the pass works with no
`gh` on `PATH`, no GitHub remote and no network — which matters because it makes
verification available to a project that has none of those.

**The fifth class stands apart**, because its subject is not anything the
memory says. The first four are *text-derived*: `claim_for` walks a fixed
priority list and the first match wins, so an item mentioning both a PR and a
path keeps a stable reading as classes are added. `receipt-validity` is
deliberately **not in that list**. It is collected in its own pass from the
item's `origin_session` stamp, so an item may legitimately carry both a text
claim and a receipt claim.

The claim it makes is *"implicit and absolute: carrying an item asserts its
origin's provenance still holds, and only a full VALID says so"*. Where the
other four ask whether the world still matches what the memory said, this one
asks whether the memory is still the record that was signed. An edited artifact
and a receipt the verifier rejected are stamped as two different incidents,
from a fixed literal vocabulary, because *"probe output is trusted for truth,
never for text"*.

One aggregate `BUDGET_SECONDS = 0.8` and one `MAX_PROBES = 5` bound the pass
across every class (`worldcheck.py:82`, `:88`). The cap is *allocated in
checkpoint order* rather than consumed first-come, so a burst of `gh` claims at
the top of a checkpoint cannot starve the cheap local probes below them. A
contradicted item is flagged and never dropped.

The pass itself writes nothing to disk. `check()` returns its verdicts under a
reserved key, and the CLI appends them to the rejection ledger at the write
boundary: a pointer-and-reason row for a failed receipt, and a claim-keyed row
for a file, branch or PR verdict. Those are the rows the recall index folds
into `invalidated_by` (section 6). A dependency-version verdict stays on the
in-memory checkpoint.

The aggregate counts once per item under a precedence rollup, contradicted over
confirmed over skipped. Before #830 and #833 a probe-cap-starved claim's
`skipped` swallowed a real answer on the item's other axis — an undercount that
*"fired exactly when the probe cap bound, i.e. on the largest checkpoints"*.

The local probes read like code written by someone bitten by each of these
cases, and the reasoning sits beside the mechanism:

- `_probe_branch` (`:501`) consults **both halves of git's ref storage** — a
  loose `refs/heads/<name>` file *and* `packed-refs` — because *"every fresh
  clone packs its refs, so missing this would contradict on sight."*
- `hostgit.refs_dir` (`hostgit.py:1098-1125`) follows the linked-**worktree**
  indirection, `.git`
  as a file to `gitdir:` to `commondir`, absolute or relative, because reading
  the worktree dir instead *"would report every branch gone for anyone working
  out of a worktree"*. Absent `refs/heads` returns `None` — a skip — rather than
  `MISSING`, since *"answering MISSING there would fabricate a contradiction for
  every claim."*
- `_probe_path` (`:489`) resolves the target and **refuses when it escapes the
  project root**, on the grounds that a symlink out of the tree *"answers about
  ANOTHER checkout"* — the same stance as the cross-repo refusal that keeps
  `owner/repo#12` out of the `gh` path.
- `_MANIFESTS` (`:523`) is ordered lockfiles-first because a lock records a
  resolved version and a manifest usually records a range, and consulting both
  *"would leave every real project with two conflicting answers and nothing to
  say"*.

The first three carry named tests — `test_check_branch_found_in_packed_refs`,
`test_check_branch_probe_follows_relative_worktree_gitdir`,
`test_check_file_exists_symlink_escape_is_skipped` — as do the budget rules,
in `test_shared_probe_cap_is_allocated_in_item_order` and
`test_exhausted_budget_skips_local_probes`. `test_worldcheck.py` holds 167
tests, and `test_worldcheck_recall_evidence.py` adds 12 on the path from a
probe verdict to a recall rank.

One of them stands out for its method.
`test_check_file_exists_never_spawns_a_subprocess` patches `subprocess.Popen`
and `subprocess.run` to raise, then asserts the check answers — an
architectural constraint expressed as an executable assertion rather than a
comment, which is rarer in this atlas than it should be.

The manifest ordering is covered too:
`test_check_dependency_version_lockfile_wins_over_manifest` writes a `uv.lock`
beside a `pyproject.toml` whose range would otherwise read as a contradiction,
and asserts the lockfile answers.

**The gap the system names itself.** Trust classes certify that a quote was
*said*, not that it was *true*. `worldcheck` answers the truth question for
claims with a checkable referent — a PR state, a file path, a branch, a pinned
version. For a claim shaped like a diagnosis, wrong and stated confidently and
quoted exactly, there is nothing to probe: verification passes and the briefing
carries it forward as `✓ verbatim`. The boundary is what has a referent on disk
or on one host, which is a narrower gap than a lexicon over outcome words and
a gap all the same.

**The one boundary that crosses projects is built so that crossing it costs
nothing to delete.** `requests.py` is a cross-project ask: project X records a
request of project Y, with a rationale, in its own ledger. The design decision
that matters is that the recipient never writes the sender's store. It
discovers the ask by read-through at brief time and answers with verdict rows in
its *own* `requests.jsonl` citing the request id, so *"every logical request
spans two buckets by construction and the joined record is a read-time join"*.
The header's next sentence is the consequence: *"Nobody writes a foreign
ledger, and deletion happens once at the source: read-through has no copies to
chase"*.

That last clause is the general lesson. Every system in this corpus that
propagates a memory across a boundary by **copying** it inherits the problem of
chasing those copies on erasure — the failure the atlas records as deletion
residue, and the problem [Fireweed MCP](../fireweed-mcp/) had to build a Merkle
tree over document parts to solve. A read-time join has no residue because it
never made a second copy.

The authority split on top of it is asymmetric on purpose: any channel may ask,
revise, withdraw or report completion, but a **verdict** — accept, reject, needs-info — is
human-only, *"enforced at the write boundary AND re-checked in the fold"*.
`suppressed` is human-only for a stated reason worth quoting, because it names
the attack rather than the rule: *"an agent that could mute an addressed ask from
its own project's attention would have a soft-reject with no record"*.
Suppression affects panel attention only, the row stays visible in `request
list`, and a later verdict reverses it.

The one way an agent reaches either half is through a ruling a person
ratified first. A ruling may carry a `request_policy` — `{"to": "<recipient
slug>", "kind": "info", "verb": "open", "by": "agent"}` for opening an ask,
and a `verb=accept` shape for answering one — with an exact recipient slug and
no wildcard, and the validator branches on the verb so mixing the two is
refused. At the write boundary an agent-channel `open` with `kind=info`
resolves a covering ruling from the *sending* project's own ledger, stamps the
row, and re-checks that exact stamped row against the order-aware history
before appending.

The fold re-derives the same answer rather than trusting the stamp. A row is
`info` only when the ruling was activated in the origin's own ledger, the hash
matches, and the row's own order falls inside the activation interval. An
unreadable or absent ledger reads as no policy, so the row
folds to `work` rather than to the weaker classification. `--to-human` stays
refused before any of it.

Two bounds complete it. A human rejection is **sticky per id** — *"a human
verdict may never be buried by a later sender event"* — so asking again means a
new request citing `supersedes`, which makes re-asking an append-only fact with
visible lineage. And revision is capped at three per record lifetime, on the
ground that *"without it, revise is a nag loop the recipient cannot stop"*.

A verdict may also name the version of the request the person read. A stale
pin is refused at the write with nothing written, and the fold ignores a
pinned row when the request just before it in fold order has moved on, so a
signature never lands on a revision nobody saw (`requests.py:2826-2870`,
`:1844-1846`).

The join is wider than two buckets in one case, without any write reaching
a foreign one. A human decides from whatever directory they are standing
in, so a verdict can land in a *third* bucket holding no `opened` row for
the id. The recipient's join keeps such orphan groups when the id is
addressed to it, and discards a bucket's rows for ids the project is not party
to. The header states why that is safe: *"a row claiming an agent channel is still refused by the fold's
authority re-check, so widening the read adds no write reach anywhere"*.

An ask reaches a running session at its next turn boundary when
`DAIMON_LIVE_DELIVERY` is on, rather than at that session's next start,
deduplicated by a `delivered` row keyed on revision epoch *and* session id
— a brief renders an ask once per epoch, while live delivery owes it to
every session running in that epoch.

The verdict travels back the same way. An accepted ask moves to an *owed*
lane with its own event name, kept apart from `delivered` because
accepting never bumps the revision, so reusing that key *"would drop the
accepted card with no error and no log line"* (`_RECIPIENT_OWED`,
`owed_renderable`, `requests.py:3767`); and staleness deliberately does
not reach it, since *"work does not expire by being ignored"*. The
predicate deciding whether an ask deserves ambient attention is one
function shared by the panel and the live path (`_deserves_attention`,
`requests.py:3731`), named once because *"the day the two filters
disagree, one of them is nudging about an ask the other decided
was not worth attention"*.

**An accepted ask can be answered before it is finished.** `request reply`
appends a `replied` event to the recipient's own `requests.jsonl`, and the fold
enforces the rules itself: a non-empty note, a record in state `accepted`, and
a row not written from the sender's bucket (`requests.py:1288-1296`, `:3301`). An
agent may reply, and the sender's panel labels it `Reply (agent, unverified)`
(`requests.py:4078`). A reply moves no verdict, so the human-only split above
is untouched, and an older reader drops the event and nothing else. Before
0.52.0 the only verb carrying text after acceptance was `done`, so a long
answer became a second request in the opposite direction.

A sender may give a request a title of at most 80 characters, refused rather
than cut past that, and every surface that titles a request leads with it
through one helper, `requests.headline`, which re-bounds the folded value
because *"a ledger line edited on disk must not widen a headline"*.

**Each event counts only from its own side.** `EVENT_ROLE` names, once, which
party may write each event: the sender opens, revises, withdraws and sets
severity, and the recipient gives the verdicts, `done` and `suppressed`. The
fold applies a row only when it sits in its role's bucket, and the write path
refuses the wrong side from the same table (`requests.py:125-172`). A sender
can take its own ask back with a required reason, on either channel, which is
terminal and distinct from the recipient's `reject` (`requests.py:2724-2752`).
A sender sets one of four severities, which orders the recipient's panels and
the `decide` queue and moves no state (`requests.py:2771-2800`). An ask the
sender is owed and nothing has moved for a configured number of days reads as
overdue, derived at read and never written (`requests.py:4034-4045`).

An agent can answer an `info` ask only with the receiving project's consent.
Its `accepted` lands only under a `verb=accept` ruling of that project, and
its `done` on an ask nobody accepted stays a pending claim whose text the
sender does not see (`requests.py:446-453`, `:2882-3044`).

Both rules start at a fixed nanosecond `order`, 8 and 15 November 2026, so a
ledger written before the cutoff folds as it did. The cutoff is compared with the row's
own stamp. The exemption for older rows covers only the events that existed
then, after a backdated `withdrawn` row was found to bypass the rule.

**Another person's messages land in one machine ledger, and custody is a
type.** `daimon transport ingest` takes one message a transport delivered, on
stdin, and writes only `checkpoints/.peers/inbound.jsonl`; it reads no project
and resolves no bucket (`cli/transport_cmd.py:1-16`, `transport_ledger.py:1-29`).
`peer_messages.admit` returns `Custody`, `Hold` or `Reject`, and only `Custody`
carries a row, so a caller holding a `Hold` *"has nothing it could append or
acknowledge"* (`peer_messages.py:1-42`, `:536-587`). The answer is `ack` only
after the row is on stable storage, and it is a `retry` while the local forget
set cannot be known, because an acknowledgement deletes the transport's copy
(`transport_ledger.py:157-169`). A body has exactly one valid encoding, checked
by re-encoding and comparing bytes. Forget rewrites a custody row whose prose
holds a forgotten value down to its closed fields (`surfaces.py:472-477`).

The fold over that ledger, `peer_reports.py`, moves no request state: a report
is what a device said, labelled *"reported through daimon transport, not
proven"* (`peer_reports.py:1-42`). Remote prose prints only when the caller
passes `human=True`, which `daimon request peer list` derives from an attached
terminal, and the briefing and the MCP `requests_inbox` tool carry counts alone
(`cli/request.py:327-335`, `briefing.py:1340-1345`, `mcp_tools.py:233-238`).
A host reads one received opening's text through `api.received_request_text`,
which records the host's declared reference for the act behind the read in a
`read` receipt row before any text leaves. Daimon *"verifies nothing about
it"*, so the receipt never labels the read human or proven
(`peer_reports.py:623-639`).

`request open --to` also takes the short project name `daimon projects` prints.
One match resolves and says so on stderr. Two or more refuse and list the
slugs, because two checkouts with one directory basename share a name
(`cli/request.py:653-658`).

**A ruling can stop an action, and the hook that does it is the first in
the tree that can.** `hook/daimon-pre-action.py` is registered on `PreToolUse`
for `Bash` with a ten-second timeout, and its docstring opens: *"THIS IS THE
FIRST DAIMON HOOK THAT CAN FAIL A HOST ACTION. Every other hook in this
directory observes a session and cannot change it"*. The logic lives in
`checks_host.py` and `checks_runtime.py`, both stdlib-only by scar 0049 and
mirrored byte-for-byte into `hook/` and `_hooks/` by a sync script. A host hook
runs in whatever interpreter the host launched, with no package on its path.

A host is a profile row naming its event, its shell tools, where the command
sits and which modes it can deliver; Codex has no warn channel, so its `warn`
degrades to `record-only` rather than *"emitting something the operator never
sees"* (`checks_host.py:72-168`).

The runner resolves pipes, heredocs and the
files a command reads, and appends every firing to a `checks.jsonl` capped in
place (`checks_runtime.py:40-48`, `:1065-1116`). One check is capped at five
seconds, and the whole action at the host row's hook timeout less a two-second
reserve, eight seconds on the shipped rows (`checks_runtime.py:772`,
`checks_host.py:400-405`). A check that times out, crashes or never gets budget
is `unresolved`, and under `enforce` an unresolved check denies: *"letting it
through because time ran out is exactly the fail-open the deadline exists to
prevent"* (`checks_host.py:676-704`). The hook always exits zero, because the
host reads a non-zero exit as an unconditional block: *"The deny is the
deliberate path"*.

Nothing here widens the model's reach. The check is a human's script on a
human's ruling, and `ruling checks` shows what is armed, in what mode on each
host, and whether it ever fired (`cli/ruling.py:625`).

**A forget binds the explanation surface too.** `daimon why <id>`
is composed from `view.lineage`, whose snapshot carries the machine-wide
forgotten set — every local project's tombstones — and the project's
quarantined pairs (`inspector.py:450-470`). A withheld
item answers through `_withheld_result`, which *"never receives an item, so no
value, quote, tool context or transcript window can reach it"*. The id, the
kind and the lifecycle print, because *"a person has to see that a
quarantine or a forget exists to act on it"*, and the evidence axes report from
a textless projection the view took when it withheld the copy
(`inspector.py:381-421`). `why` reads the project's own bucket only, so the host
allowlist does not widen it.

**Eleven item fields are code-owned and stripped from anything a model authors.**
`_CODE_OWNED_ITEM_KEYS` is `origin_session`, `origin_author`, `quote_verified`,
`last_verified`, `quote_provenance`, `id`, `carried_from`,
`restated_after_resolve`, `first_seen`, `preceding_tool_context` and
`stated_by`, removed by `strip_code_owned_keys` on both
capture doors before the code stamps its own values (`serializer.py:2587-2600`). The reasoning behind `id` is the sharpest of
them: the id stamper treats any present id as authoritative, so a model-supplied
one is either an identity the code never derived or, on collision, **a silent
inheritance of another item's entire lifecycle and corroboration history**.
Item ids key the recall index, the forget tombstones, the supersede
candidates, the corroboration references and the relation-ledger endpoints.

The function's docstring carries two qualifications that are the reusable part.
It is *"fail-safe, not fail-fast: a model that names one of these fields is not
an error worth failing an otherwise-good write over — just a value that must
never be load-bearing"*. And it must **never** be called on a checkpoint read
back from disk, because that would erase the code's real stamps and let a later
`setdefault` silently re-date `created` and jump `format_version`. The same
function is correct on one class of input and destructive on another, and the
docstring says which.

## 10. Tests, Evals, and Benchmarks

11,630 tests across 485 files, about two and a half times the source in lines. Coverage tracks the
design claims closely: `test_quote_verification.py`, `test_carry.py`,
`test_briefing.py` (liveness semantics, including
`test_id_bearing_item_never_fuzzy_closed`), `test_store.py`,
`test_recall.py` (hostile queries never raise, candidates never mark, typed
links never guess), `test_redact_leak_gaps.py`, `test_receipts.py`,
`test_isolation.py` (every path escapes the real `$HOME` under test). I did not
run the suite.

**The refutation ledger carries 123 of those across four files — 66 in
`test_refutations.py`, 35 in `test_forget_refutations.py`, 15 in
`test_refutation_privacy.py`, 7 in `test_refutation_authority.py` — and they are
adversarial rather than illustrative.** The seven in
`test_refutation_authority.py` are all about the CLI's own write boundary:
`test_by_human_is_not_an_accepted_choice`,
`test_non_interactive_caller_cannot_claim_the_human_channel`,
`test_cli_cannot_mint_the_ui_or_signed_channels` and
`test_every_lifecycle_row_records_a_channel`.

The properties the channel table exists for are asserted one layer down, against
`fold` itself, in `test_refutations.py`: `test_agent_cannot_self_ratify`
(`:73`), `test_agent_overturn_proposal_does_not_disable_active_guard` (`:118`),
and `test_tampered_agent_ratification_flag_cannot_activate` (`:177`) — a
hand-edited `ratified: True` on a `cli-agent` row folds to `candidate` anyway,
because the fold re-derives authority from the channel rather than trusting the
flag. That is the sharper placement: it holds for a row written by anything,
not only for one the CLI would have refused to write. The same file covers the
fold's determinism under reorder
(`test_malformed_order_does_not_sink_the_ledger`, `:166`), identity
(`test_a_revision_cannot_take_over_another_records_identity`, `:492`), and guard
precision (`test_guard_fires_on_exact_issue_anchor_not_broad_topic`, `:135` — a
negative retrieval case in the strict sense, asserting that a broad topical
query must *not* surface an active guard). `test_forget_refutations.py` and
`test_refutation_privacy.py` bind the second store to the deletion contract, and
`test_log_text_privacy.py` covers the downgrade lines that must log a hash rather
than the item's text.

**The quarantine and the view carry their own suites, and the must-not cases
have controls.** `test_a_quarantined_row_is_never_inserted` and
`test_a_forgotten_value_is_never_inserted` assert the index's row set equals
exactly the visible value and the other withheld one, and
`test_no_withheld_byte_reaches_the_index_file` reads the database file's bytes
for both withheld sentinels and the visible one (`test_recall_judged.py:94`,
`:101`, `:118`). `test_rebuild_quarantine_spares_a_sibling_of_the_same_kind`
asserts a second decision in the same checkpoint is returned
(`test_recall.py:1970`), and
`test_search_notices_a_quarantine_confirmed_after_the_index_was_built` asserts
the hit before the confirmation and its absence after, with no manual rebuild
(`:2014`).

The MCP brief case and the Hermes hook case each assert the quarantined text is
missing and an unrelated live item renders (`test_mcp_server.py:531`,
`test_hooks.py:748`). A candidate, a dismissed and a released quarantine are
each asserted to withhold nothing (`test_recall.py:1914`, `:1929`). Authority
is tested at the library, the fold and the CLI:
`test_agent_channel_cannot_confirm` (`test_trust.py:125`),
`test_fold_ignores_a_lifecycle_event_from_a_non_human_channel` (`:444`), and
`test_cli_confirm_by_agent_is_refused` beside `test_cli_confirm_requires_tty`
(`test_trust_cli.py:68`, `:76`). `test_quarantine_readpaths.py` builds the id
divergence through the shipping writers and pins the accepted gap: a
paraphrase that changes the canonical text is not withheld
(`test_quarantine_readpaths.py:108`). `test_forget_trust_ledger.py` drives
`forget` and asserts the quarantine's prose is redacted, its record and latch
kept, and an unrelated quarantine byte for byte unchanged.

The enforcement readers carry the same pairs.
`test_enforcement_reads_through_view.py` asserts that a forgotten or a
quarantined check pattern arms nothing beside a clean ruling that stays armed,
and that the guard matches neither a forgotten nor a quarantined anchor while
it matches a visible one (`:50-92`, `:151-196`).
`test_refute_search_masking.py` holds the pair for search, a withheld field
deciding no match beside a visible value that matches (`:41-72`).

The read census in section 2 drives the id-addressed verbs, `forget`, the
`daimon brief` command and a `topic` quarantine, and asserts that nothing
leaks. Its exemptions are a person at a
terminal reading a quarantine's evidence, each paired with an agent-channel run
that must show nothing. The forget key row has its own must-not cases:
`test_a_reopen_on_the_id_leaves_the_value_withheld` reopens the id and every
sibling and asserts the key stands (`test_forget_tombstones.py:147`), and
`test_another_project_that_forgot_the_value_keeps_it_withheld` asserts an
unforget in one project leaves the value withheld by another
(`test_unforget.py:231`).

**Two of these tests were found passing for the wrong reason, and the project
recorded both as scars rather than fixing them quietly.** Scar 0054 is the
sharper one. `test_capture_path_admits` pinned that the capture path opts into
the echo-admission filter by asserting `"admit=True" in
inspect.getsource(capture.run)` — and the call site carried the house-style
comment `# admit=True (#693): capture is one of the two admission paths`, so
**deleting the actual keyword argument left the assertion green: the comment
alone satisfied it.**

The scar's generalisation is the part worth carrying out
of this repository: the project's own comment discipline — name the flag you are
explaining — makes that collision *the norm rather than a fluke*, because any
source-text substring assertion about a call site will usually also match the
comment documenting it. Its prescription is a seam spy or an end-to-end drive,
and failing that, proving the test fails with the real code removed and the
comment left in place. Scar 0053 is the polarity inversion above, whose test
mirrored the caller's unfiltered call.

Both were exposed by mutation testing rather than by review reading, which is
the same lesson one level up from the suite: a test that cannot be shown to fail
is a claim nobody has checked, and 11,630 of them do not change that for any
individual one.

**The lesson became a rule with discovery**. `test_gate_controls.py` scans the
package source for every constant matching `_*GATE*` and requires a named
control for each that produces *a different outcome on each side of it* — a
control that only ever shows the firing case *"passes against a gate wired to
fire always; one that only ever shows silence passes against a gate wired to
fire never. Only the pair separates a live gate from either dead one"*.

The docstring records that the first shape, a registry of gate metrics, was killed
by its own inventory: daimon had two such metrics, both controlled, so
the registry *"would have refused nothing and reported a clean sweep, which is
the defect it existed to prevent"*. The population that had failed was the
tests — one asserted no residue using the same enumeration the code walks, so it
could not fail for a missing case — and the rule is aimed there, with the
constants found by scanning so an unproven gate fails the suite rather than
shipping. A gate that fires reports its margin, and an all-exempt quote
check says it proved nothing (#960).

**The benchmark is the notable part**. `benchmark/` runs LongMemEval-S through
the *real* serializer and answers only from what `daimon recall` surfaces, with
a reporting policy that is worth more than the numbers: publish only
self-measured figures with the full config stamp, label third-party figures as
their publishers' claims, never report a figure without its backend, and report
the trade rather than only the win. `min_messages` is lowered from 10 to 2 for
the benchmark and the run config records it — a real limitation surfaced rather
than hidden.

Two result files are committed:

| Run | Sample | Recall@5 | Hit@5 | MRR |
| --- | --- | --- | --- | --- |
| `longmemeval-s-baseline.json` (D-013, Haiku 4.5) | 5 questions | 0.80 | 1.00 | 0.85 |
| `interim-317-baseline-first54.json` (Haiku 4.5, scene off) | 54 questions | **0.60** | 0.69 | 0.61 |

The published five-question run costs 3,337 seconds of wall clock and 192
serialize calls. The 54-question interim file commits per-question rows but no
aggregate block — it is an A/B baseline awaiting its paired arm — so the second
row is the unweighted mean over all 54 committed rows, two of which carry
`abstention: true`, not a figure the project publishes. Dropping those two moves
it to 0.58 / 0.67 / 0.59. Either way it is the more meaningful of the two, and it
is a modest number: roughly a third of questions never surface a gold session in
the top five.

**The deletion claim is tested end to end**, and the test is the most complete
of its kind in this atlas. `plugin/tests/test_deletion_durability_protocol.py`
walks a forgotten value through eleven steps. It writes the value, forgets it,
**re-feeds the original source transcript through the real serializer**,
rebuilds the recall index, runs a subsequent carry, and serializes with
`DAIMON_TEAM=1` set, asserting that nothing is mirrored. It then probes four derived artifacts:
the rendered brief string, recall's SQLite rows, the signed receipt, and the
append-only audit trail, which must record the deletion while holding none of
the forgotten text. Last it sweeps the chunk cache over the accumulated state.

**Every step is paired with a
never-forgotten twin that must stay retrievable**, so no negative assertion can
pass vacuously, and the whole thing runs deterministically on a canned model and
a stubbed signer with a fixed clock, at zero model quota.

The benchmark harness also scores a forbidden-hit dimension against the assembled
brief, of the kind [open-cowork](../open-cowork/)'s `forbiddenHits` provides.

**Two mechanisms sit above that test and are the stronger claim, because a test
proves a case while these bind the design.**

*Every file shape daimon writes is declared, with a delete strategy.*
`surfaces.py` is a registry of every shape written under `~/.daimon`, each row
stating whether it can hold item plaintext, which walker owns it, and how
deletion reaches it — `rewrite`, `append-tombstone`, `wholesale-purge`, `reap`,
`exempt-no-plaintext`, or **`known-gap` with an issue number**. The write-audit
guard then asserts that every observed write shape is declared
(`test_every_observed_write_shape_is_declared`), with **a sensitivity twin
proving the alarm rings against an empty registry**, so a new store cannot ship
without saying how forgetting reaches it. `known-gap` being a legal value is the
part worth copying: the registry records what is not covered rather than leaving
it undeclared, which is the difference between a gap and a surprise.

*And the contract is audited in the field, with a third exit code.*
`daimon audit privacy` is a read-only residue audit that, in its own words,
*"proves forget's contract instead of trusting it"* — with the parenthetical that
matters, *"a passing test once asserted the residue"*. It exits **0 proven clean,
1 residue found, and 3 cannot-prove**, and the source states why the third exists:
*"'could not check' must never look like 'all clean'"*. The usage tags are split
the same way, because *"'the auditor ran' and 'the auditor found residue' answer
different questions"*. This is [Cambium](../cambium/)'s refusal to return an
unearned pass, applied to deletion durability by a system that had
shipped the most complete deletion test here and then declined to trust it.

*The registry also catches its own writers.* The downgrade lines in
`verify_quotes` and `ground_outcomes` land in `logs/serialize.log`, a shape the
registry declares `exempt-no-plaintext`, and they log
`normalize.content_key(item["text"])` rather than the text — *"the same
`normalize.content_key` a later `forget` of this text would tombstone, so 'which
item downgraded' stays answerable"* while the text itself never lands. The
adjacent case is declared rather than fixed: the LLM child's stderr sink can echo
prompt fragments, so it is registered as plaintext purged wholesale, *"a value
inside prose diagnostics cannot be located when the tombstone is a hash"*. The
registry's value is visible in both halves — it names which writers are bound by
which promise, and it makes the one that cannot be bound a declaration instead of
a leak.

**A refutation is subject to the same contract.** `refutations.jsonl` is a second
plaintext store, so `forget` was extended to reach it. `forget_content_key`
matches on **every plaintext field rather than the subject alone**, and removes
**every row of a matched record, not only the row that matched**. A
revision rewrites the subject, so a prior row can hold a prior subject the
folded record does not render, and *"keeping it would leave forgotten text on
disk in a row nothing displays"*. The match is whole-value equality after
canonicalization, never substring containment, so *"a record goes when a field
IS the forgotten value, never when one mentions it"*. `_cmd_forget`
also stops bailing when no checkpoint exists, since a value can live in the
ledger with no checkpoint at all.

**The deletion protocol is also structurally cheap here, and the reason
generalizes.** Step 8 asserts absence from "recall's SQLite rows", and that is
the *whole* index — there is no embedding anywhere in `plugin/daimon_briefing/`,
and the FTS5 database is disposable and rebuilt from the checkpoints. So the
class of failure described under
[the layer below delete](../../overview/#the-layer-below-delete-what-the-storage-engine-does-with-the-vector)
— a soft-deleted vector persisting in an HNSW graph until an unscheduled
compaction — has nowhere to happen. The atlas's most complete deletion test
belongs to the system with the least retrieval machinery, and those two facts
are related: an index you can throw away and rebuild is one you can prove things
about.

### The measuring instrument, and what it refuted

The most interesting thing in the tree is not a memory mechanism. It is
`research/experiments/recall-replay-ab/` — a deterministic
offline rig for asking whether a proposed change to recall would inject better
rows than what ships. Arm A is the shipped `recall.suggest()`, untouched; arm B
is a pluggable variant; both replay the same real historical prompts against the
same time-filtered snapshot through a faithful replica of the downstream
post-filter, and the rows where the arms disagree go to a **side-blind judge**.
Its README states the discipline the design rests on: the harness "holds no
opinion about what recall should do. It is the measuring device, not the bet."

Three properties stand out, because this atlas's
[benchmarks page](../../benchmarks/) argues that almost nobody has them:

- **A placebo arm.** The `placebo` builtin suppresses rows at random at a
  per-age-band rate, so a treatment that merely removes rows can be compared
  against removing rows *for no reason*. This is the null control whose absence
  the benchmarks page treats as the default failure of vendor-run comparisons.
- **Self-verification of the instrument.** `verify.py` builds a synthetic daimon
  home through the real write path and asserts determinism (two runs
  byte-identical), that the identity variant reproduces arm A exactly, and that
  blind-file hygiene holds.
- **Published refutations of the project's own features.** Two commit subjects
  say it outright — `#483 measured and refuted`, `#470 measured and refuted`.
  `research/experiments/gate-491/measurements.json` commits the third: the age
  gate's open-question exemption admits a class graded **10% relevant (Wilson
  95% CI 3.5–25.6, n=30)**, inside the 6–10% band the gate blocks. The
  file records that the pre-registered 40% bar was *not* used, and why — it was
  not derivable from anything measured and held exempt rows to a higher standard
  than the policy applies to rows it keeps. It lists two rejected alternative
  explanations, each with the verdict that it "separates the WRONG way". It
  carries a `not_measured` block naming the silence cost it is structurally
  blind to. And its `index_composition` note flags that its own count is
  "conservative in the direction that weakens the finding".

That last habit — stating which way your own conservatism cuts — is the thing
this atlas asks of benchmark publishers and has found almost nowhere. Here it is
applied by a project to a feature it then removed.

**The rig could not run for ten days.** A required `width` argument added to
`_suggest_line` on 14 September 2026 (#1032) made the harness raise `TypeError`
in its own `--verify`. #1113 restored it on 24 September
(`replay_ab.py:368-381`) under the line *"An instrument that cannot run is a
claim, not a tool"*. No file under `plugin/tests/` or `.github/` references
the harness.

### The ungated arm, and what zero means

`research/experiments/ungated-arm/` answers a question the benchmark README had
carried as an assertion — that daimon *"trades some raw recall for
verifiability"* — by replaying the frozen per-question stores behind the
54-question interim file with zero LLM calls. The gated arm rebuilds the index
from each store's checkpoints as written; the ungated arm reverts every
trust-gate downgrade in a copy, rebuilds, and re-runs the same searches. An
item is flipped back to `verbatim` only when it carries a code-owned marker no
model output produces — `quote_verified: false` or `grounded: false` — so a
natively inferred item is never touched. The prediction was frozen before the
run: identical rankings, because the gates rewrite labels, `text` and `quote`
are the only fields FTS5 indexes, and `search` does not rank on trust.

| Questions | Scored | Items flipped | Recall@5 gated | Recall@5 ungated | Rankings identical |
| --- | --- | --- | --- | --- | --- |
| 54 | 52 | 726 | 0.581 | 0.581 | all 54 |

The README states the result with its scope: on this instrument the trade
*"is paid in metadata honesty, not recall"*, the 726 flips are 2.9% of indexed
items, and what stays unmeasured is whether a lenient serializer would accept
or phrase sessions differently, which needs model runs.

Two readings of the zero are worth separating. The prediction was a reading of
the code — a label the index does not index cannot move a bm25 ranking — so the
experiment establishes that the gate's cost on `search` is structurally nil
rather than empirically small, and the benchmark, which answers only from
`daimon recall`, was never going to see it. The path where trust *is* a rank
input was not replayed. `suggest` multiplies relevance by `effective_weight`,
whose trust ceiling lids an inferred item at 0.7 against a verbatim item's 3.0,
and the briefing orders its sections by the same weight and exempts verbatim
text from truncation. Whatever the gate costs in retrieval terms, it costs on
the proactive and briefing surfaces, and the rig that measured zero on `search`
is the same shape needed to measure it there.

**What is missing** is a completed paired A/B on the 150-question LongMemEval
sample. The replay rig
answers a different question — precision of what *is* injected on the
maintainer's own prompts — and says so, in a `not_measured` block, rather than
letting the two be confused.

## 11. For Your Own Build

### Steal

- **Verify the quote, not the confidence.** Asking a model to label its own
  certainty produces a label. Asking it to *cite a span* produces something a
  `grep` can falsify — and falsification is cheap, deterministic, and runs once
  at write. This is the highest-value 90 lines in the repository.
- **Separate transcription from truth, and say which one you checked.** A
  verified quote proves the sentence was said. If your memory records outcomes,
  add a second gate that demands a tool result, an exit code, or a diff — and
  downgrade the claim when none exists.
- **Put the rejection ledger in a different file from the lifecycle log.** If
  your liveness fold treats unknown statuses as "resolved", a rejection written
  into it silently deletes the item it was describing. Two streams, two folds.
- **Derive item identity from content.** A content-addressed id makes the
  tombstone, the carry dedup, the withhold binding, and the index exclusion all
  the same mechanism with no extra plumbing.
- **Gate re-opening on evidence.** A correction surface that lets a human mark
  something verified without checking anything is a laundering path through the
  audit trail.
- **Derive authority from the channel you observed, never from a flag the caller
  set.** A `--by human` argument records zero bits: the actor asserting the claim
  is also the witness to its own identity. Stamping the observed channel on every
  row — and making the strongest channels unreachable from the surface an agent
  can shell out to — costs one lookup table and converts forgery from one word
  into deliberate impersonation, auditable afterwards. Say the ceiling out loud:
  nothing local is unforgeable, and the claim earned is provenance, not proof.
- **Let a revision demote its own record.** If editing an approved thing leaves
  the approval attached, the approval is on the row rather than on the content.
  Returning a revised record to candidate — unless the revising channel is itself
  the approving one — is the same rule applied to negative knowledge.
- **Make carry code, not a model call.** Re-emitting prior state through an LLM
  loses items from lossless input; exact copy does not. The measurement is in
  the repo's logbook.
- **Validate a generated rewrite against what it must preserve.** The optional
  LLM briefing render is checked for every verbatim quote surviving intact, and
  falls back to the deterministic render on any loss.
- **Let staleness mean "unresolved" for some types.** An open question past its
  expected lifespan should rise, not sink. One inverted decay rule buys a real
  behaviour.
- **Measure a doctrine's violation rate before enforcing it.** The prompt
  forbids a stitched quote and the verifier accepts one. Rather than refuse,
  the receipt records `cross_message` and `cross_role` with necessity
  semantics, and the refusal is gated on the rate. A rule enforced before it is
  measured is a rule whose cost nobody knows.
- **Give a contradiction its own axis, derived writers only, and a recorded
  cure.** Replacement and contradiction are different facts, so demote by both
  and filter by neither. Let only derived evidence write the mark, so a model
  cannot bury an item by claiming it was contradicted. Bind each cure to the
  claim it answers, so a valid receipt cannot clear a missing file. And when
  the mark clears, write what cleared it, or "challenged and survived"
  collapses into "never questioned".
- **Let one kind of signal withhold, and make it a person's.** Daimon ranks on
  every machine signal and filters on one human verdict. The verdict is keyed
  on the value, so a re-extraction under a new id stays covered; the same
  person can reverse it; and the agent can propose it and never confirm it. The
  line it draws is who can move the state, not where the state is stored.
- **Put the withhold in one view, then census every surface against it.** A
  `Withheld` result with no text attribute cannot be printed by accident. A
  store seeded through the real writers with sentinel values, driven through
  every CLI leaf, MCP tool and hook, finds the readers a feature's call-site
  list misses. Daimon's census asserts zero leaks, and every surface that
  shows a value on purpose is declared, given a reason and paired with an
  agent-channel run that must show nothing.
- **Make a forget something a reopen cannot undo.** A tombstone written only
  on the item id is lifted by any later event on that id. Daimon writes a
  second tombstone on a random ref nothing else addresses, so the lift is one
  named verb, and that verb needs a person at a terminal.
- **Keep asking with the old key after you change the fold.** A tombstone
  holds a hash and no text, so it cannot be recomputed. Daimon writes every
  new tombstone with the current key and asks every forgotten-value question
  with both the current and the frozen previous one, rather than guessing which
  texts the change affected.

### Avoid

- **A tombstone keyed on literal text.** If the key is a hash of the raw
  string, a paraphrase defeats it and the guarantee you advertise is narrower
  than the one readers will assume. Canonicalize first — invisibles,
  whitespace, case, confusables, composed once at the end so the fold is a
  fixed point — and pick the collision direction on purpose:
  over-blocking is the safe error for a deletion key, and daimon's own docstring
  says so.
- **A single live pointer as the whole working set.** Everything not carried
  forward depends on a lexical index to be findable again. That is a defensible
  trade for a briefing product, but it is a trade, and it should be stated where
  users can see it.
- **A hand-curated lexicon as a correctness gate, when the gate fails silent.**
  `ground_outcomes` decides whether an item asserts a completed outcome by
  matching curated verb regexes. A language nobody enumerated does not produce a
  warning; it produces an item that is never downgraded, which is indistinguishable
  from an item that passed. Daimon's own `_OUTCOME_ES_RE` is the worked example
  and the comment states the incident behind it: the gate was English-only, so a
  Spanish *"los tests pasan"* sailed through ungrounded *"while its English twin
  was downgraded"* (#401). The fix was a second hand-written lexicon plus a
  mirrored `_HEDGE_ES_RE` — two languages instead of one, by the same method, so
  the n+1 language remains an invisible no-op. If your gate can only ever be
  extended by enumeration, count the enumeration as the contract and say what is
  outside it.
- **A grant the refused caller can set.** Daimon's cross-project grant is an
  environment variable, the refusal an agent reads names it, and the skill
  tells the agent not to set it. The project calls this a guardrail and pins
  the limit in a test. If the boundary has to hold against the agent, the
  grant belongs where the agent's process cannot write it.
- **Trusting a benchmark's headline sample size.** Five questions is not a
  result. The repo is more honest about this than most; readers have to
  look at the config stamp.

### Fit

This is a **single-developer, single-machine tool**, and it should be read
that way. If what you want is "my coding agent should not
start each session amnesiac", it is close to ideal: one install command, nothing
running, readable files, an honest status command, and a briefing you can skim
in thirty seconds. The maintenance budget it assumes is essentially zero — but
the *reading* budget is not, because the code's density of design commentary is
extraordinary and most of the interesting invariants live in comments rather
than types.

Walk away if you need memory *within* a session, semantic retrieval, or a
shared service; none of those is here. Multi-tenancy is the one of the usual
four with a foothold, and it is a narrow one: a host-set flag makes a shared
daimon home refuse caller-chosen scope, which closes the enumerate-and-read
primitives without adding isolation — one process, one `author` string, one
environment the flag is read from. Walk away also if you cannot afford an LLM
call per session end, which is the one recurring cost the offline-first framing
can obscure.

The strongest reason to read this repository even if you never install it is the
verification chain. Most of the atlas has to be argued into caring whether a
memory is true. This one starts there, ships the gates, and then documents where
they stop working.

## 12. Open Questions

- **How wide is the canonical key in practice?** Confusable folding and
  casefolding defeat the obvious paraphrases; a genuine restatement in different
  words produces a different key, and nothing measures how often a
  re-assertion arrives reworded rather than repeated.
- **What is recall quality at a real sample size?** The paired A/B behind the
  54-question interim file is unfinished; a completed 150-question run with both
  arms would replace the best available number here. The replay rig does not
  close this — it grades precision of what was injected on the maintainer's own
  prompts, which is a different corpus answering a different question, and its
  own README says to read the resolution block before taking a delta off a run.
- **How often does verification actually fire in the field?**
  `store.verification_counts` exists precisely to answer this per install
  (*"has verification ever caught anything on THIS install"*), but no aggregate
  is published. The downgrade rate is the single most interesting unpublished
  statistic in this repository, and the counter is kept honest for it — a cure
  row is excluded, so it counts catches and not work done.
- **What does the trust gate cost where trust is a rank input?** The ungated
  arm settled the `search` half at exactly zero, by construction: a label FTS5
  does not index cannot move a bm25 ranking. `suggest` and the briefing order by
  `effective_weight`, whose trust ceiling is the one place the label changes a
  rank, and the replay rig is shaped to run that arm. The delivery log
  became the other half of that instrument when it started recording
  `rank_score` — the weighted number `suggest` actually sorted on — beside the
  raw bm25 score, and an honest-empty row naming the strongest candidate a
  gate refused; neither is aggregated anywhere yet.
- **What does a dependency-version contradiction do?** It annotates the
  briefing and moves no rank on any host, and a brief read by slug collects no
  world evidence at all.
- **What answers a received message?** `daimon transport ingest` takes
  custody and the briefing counts what arrived, but the fold moves no request
  state, the relay and its client are outside this tree, and the shipped
  briefing line says answering through daimon is not available.
- **Can a forget reach a value that lives only in a quarantine?** `forget`
  picks its target from checkpoint items, so a value that appears only in a
  quarantine's reason cannot be named by its text; the commit that extended
  forget to the ledger says so.
- **Does the exact-copy carry freeze accumulate wrong items?** A verbatim item
  frozen against rewording, carried for weeks, world-checked by nobody, is
  exactly what `stamp_stale_carried` marks. The budget drops it first, and
  under budget it renders with the mark; the stamp expires nothing.

## Appendix: File Index

**Storage and schema**
- `plugin/daimon_briefing/schema.py` — the section-field table every consumer derives from
- `plugin/daimon_briefing/field_table.py` — the per-field contract the validator, the
  normalizers and `docs/checkpoint-schema.json` are generated from
- `plugin/daimon_briefing/store.py` — checkpoint files, pointers, the route-and-admit
  latest-read, ids, redaction, events, the verification ledger and its cure gate
- `plugin/daimon_briefing/config.py` — every `DAIMON_*` knob and default, and
  `layer_scopes`, the one place that decides which ancestor directories are
  ruling layers
- `plugin/daimon_briefing/identity.py` — which bucket a folder is, from the
  buckets' root records; the one place a bucket is born; the worktree binding
- `plugin/daimon_briefing/bucket_tools.py` — `bucket stamp`, `doctor`, `adopt`
  and `remap`, the human repair verbs over root records
- `plugin/daimon_briefing/normalize.py` — the canonical fold, `content_key`
  and `content_keys`, the current key and the frozen pre-#1434 one

**Write path**
- `plugin/daimon_briefing/serializer.py` — D-019 prompt, chunking, all deterministic gates, and the stitching receipt
- `plugin/daimon_briefing/carry.py` — exact-copy cross-session carry, dedup, supersession links
- `plugin/daimon_briefing/transcript.py` — host transcript normalization and tool-result surfacing
- `plugin/daimon_briefing/redact.py` — capture-time secret scrubbing
- `plugin/daimon_briefing/fence.py` — the hash-marked fence around session
  text in every model prompt
- `plugin/daimon_briefing/loops.py`, `handoff.py` — the mid-session loop open
  and the handoff baton, each one appended `events.jsonl` row

**Retrieval path**
- `plugin/daimon_briefing/view.py` — the read view: snapshot, `classify`, the
  typed `Withheld`, the projections, `lookup_many` and `lineage` for the id
  verbs, `masked` for every ledger prose printer, `read_scope` with
  `model_read` and `cli_read`, the one scope decision and its two grants, the
  machine-wide forgotten set, and the index's `judge`
- `plugin/daimon_briefing/index_locate.py` — a read-only, stdlib-only locator
  over the recall index for an exact id, which never rebuilds
- `plugin/daimon_briefing/recall.py` — FTS5 index judged before insert and per
  hit, search, proactive suggest, the contradiction fold, the two-tier ordering
  both read paths share, and `describe_status`, the one parse the CLI, the hook
  line and the MCP tool render
- `plugin/daimon_briefing/recall_telemetry.py` — the delivery log, its rank
  scores and its honest-empty rows
- `plugin/daimon_briefing/scoring.py` — importance x recency x decay, with overdue escalation, and `explain`

**Context assembly**
- `plugin/daimon_briefing/briefing.py` — `prepare`, build, the stale-carry stamp, the one budget allocator, LLM-render guard
- `plugin/daimon_briefing/render.py` — terminal presentation

**Verification and trust**
- `plugin/daimon_briefing/anchor.py` — AST-hash code anchors and drift detection
- `plugin/daimon_briefing/worldcheck.py` — budgeted spot-checks over five claim
  classes; only the PR/issue class shells out to `gh`
- `plugin/daimon_briefing/trust.py` — the human quarantine ledger, its fold, and
  `redact_content_key`, the forget deleter that keeps the verdict
- `plugin/daimon_briefing/authority.py`, `channels.py` — the one owner of the
  channel-to-tier table for every ledger, and the four shared channels it is
  built from
- `plugin/daimon_briefing/cli/_observe.py` — the one reading of the terminal
  that chooses a channel or an event source
- `plugin/daimon_briefing/hostgit.py` — the one module that spawns `git` or
  `gh`, with the sealed posture and host-declared project identity
- `plugin/daimon_briefing/scope.py` — bucket-name parsing and the bucket,
  store-internal or stray classification of a store directory
- `plugin/daimon_briefing/peer_messages.py` — the wire grammar and custody
  decision for messages from another person
- `plugin/daimon_briefing/transport_ledger.py`, `peer_reports.py`,
  `cli/transport_cmd.py` — the machine's peers ledger, its fold and display,
  and `transport ingest`, the one verb that writes it
- `plugin/daimon_briefing/inspector.py` — `daimon why`, the id-addressed
  receipt, composed from `view.lineage` and reading no session file itself
- `plugin/daimon_briefing/refutations.py` — the project-scoped negative-knowledge
  ledger, its channel-derived authority table and its lifecycle fold
- `plugin/daimon_briefing/relations.py` — the typed relation ledger, shadow mode
- `plugin/daimon_briefing/amendments.py` — evidence-carrying state transitions on
  briefed items, on its own append-only stream
- `plugin/daimon_briefing/requests.py` — the cross-project request ledger, its
  read-time joins, live delivery and the owed lane
- `plugin/daimon_briefing/checks_sync.py` — the armed-check manifest writer,
  built from rulings read through the view; `sync_layers` and `audit_layers`
  re-arm and grade a layer's checks from a project below it
- `plugin/daimon_briefing/checks.py`, `checks_runtime.py`, `checks_host.py` —
  the firing-log fold and `check try`, the stdlib runner and the host profile
  table; the last two mirrored into `hook/` and `_hooks/`
- `plugin/daimon_briefing/refutation_guard.py` — `refute guard` and
  `refute search`, matched over the values the view judged visible
- `plugin/daimon_briefing/buckets.py` — the bucket migration across the
  0.42.0 path-resolution change and `bucket merge`, each leaving a receipt
  alias-aware readers join on
- `plugin/daimon_briefing/pending.py` — the `decide` queue composer, a pure reader
- `plugin/daimon_briefing/receipts.py` — vitni Ed25519 provenance receipts
- `plugin/daimon_briefing/ledger.py` — serialize log, health classification, heal plan
- `plugin/daimon_briefing/heal.py`, `heal_host.py`, `serialize_liveness.py` — the
  heal plan core, the machine-wide heal lock and launcher, the host heal verbs
  and the per-session serialize liveness rows
- `plugin/daimon_briefing/jsonl.py`, `ledger_repair.py` — the one append,
  split, health read, write posture and locked rewrite every ledger uses;
  `ledger repair` and its sidecar
- `plugin/daimon_briefing/forget.py` — the forget run: the tombstone rows with
  their key ref, every registry step in phase order with its reach, and the
  lift `unforget` writes
- `plugin/daimon_briefing/surfaces.py` — the registry of every file shape under
  `~/.daimon`, with its delete strategy, its forget steps and its read and
  write postures

**Integration**
- `hook/` and `plugin/daimon_briefing/_hooks/` — per-host adapters and the shared stdlib helper
- `plugin/daimon_briefing/mcp_server.py`, `mcp_tools.py` — read-only stdio MCP,
  whose every selector reaches `view.model_read` through `_read`
- `plugin/daimon_briefing/api.py`, `testing.py` — the in-process host surface
  (`render_briefing`, `heal_plan`, `heal_all`, `serializes`,
  `received_requests`, `received_request_text`) and the sandbox
  and seeders a host test runs against
- `plugin/daimon_briefing/cli/` — one module per verb family, among them
  `lifecycle.py` (`resolve`, `forget`, `reverify`, `loops`, `decide`),
  `search.py` (`recall`, `why`), `ruling.py`, `trust.py`, `ledger_cmd.py` and
  `history.py` (`diff`, `blame`)
- `hook/daimon-pre-action.py` — the `PreToolUse` hook on `Bash`, the one hook
  that can deny an action
- `hook/daimon-action-recall.py` — the second `PreToolUse` hook, a recall keyed
  on the shell command, `record-only` on Claude Code
- `plugin/daimon_briefing/render.py` — the single output seam every lifecycle,
  report and ledger verb routes through

**Extras**
- `plugin/daimon_briefing/harvest.py` — zero-LLM scar-candidate drafting

**Tests and evals**
- `plugin/tests/` — 11,630 tests across 485 files, including
  `test_read_sentinel.py`, the read census
- `benchmark/` — LongMemEval-S harness, reporting policy, committed results
- `research/experiments/recall-replay-ab/` — the replay A/B rig, its placebo
  arm and its self-verification
- `research/experiments/ungated-arm/` — the zero-LLM replay that measured the
  trust gate's cost on `search`, with its pre-registered prediction
- `research/`, `.scars/` — the project's own decision and negative-knowledge trail,
  including `gate-491/measurements.json`, a committed refutation of a shipped feature

## Appendix: Recorded Searches

Run at the repository root at the pinned revision with `/usr/bin/grep`, or
with `git grep` where a search spans the whole tree. Each absence is paired
with a control that returns hits.

- **No validity interval on an item.**
  `grep -rn -E 'valid_from|valid_to|valid_until|event_time|occurred_at|as_of' plugin/daimon_briefing`
  returns nothing. Control: `grep -rn invalidated_by plugin/daimon_briefing`
  returns 22 lines. Over the whole tree,
  `git grep -n -i -E 'valid_from|valid_to|valid_until|validity interval|bi-temporal|event_time|occurred_at' -- . ':!website'`
  finds the deferred design named in docs, research notes, two comments and a
  stale-issue test, two test names that contain the strings `valid_toml` and
  `valid_from` as words of a sentence, one validity-interval engine, `research/experiments/track-c/pipeline/run.py`,
  an offline harness over a synthetic fixture, and a research benchmark under
  `research/memory-backend/benchmark/state/` that drives Graphiti's
  bi-temporal edges as a comparison arm.
  `git grep -l -E 'track.c|pipeline\.run' -- plugin/daimon_briefing` returns
  nothing.
- **No embedding in the package.**
  `grep -rn -i -E 'embedding|faiss|hnsw' plugin/daimon_briefing` returns one
  line, `unsafe_text.py:35`, a comment on Unicode bidi embeddings and
  overrides, not a vector, against the same control.
- **No id verb reads a session file itself.**
  `grep -n -E 'read_checkpoint|read_latest' plugin/daimon_briefing/inspector.py plugin/daimon_briefing/cli/history.py`
  returns nothing. Control: `grep -c 'view\.'` on the same two files returns 6
  and 18.
- **The read census carries no leak allowlist.**
  `grep -c KNOWN_LEAKS plugin/tests/test_read_sentinel.py` returns 0. Control:
  `grep -c -E 'KEY_EXEMPT|HUMAN_CHANNEL'` on the same file returns 13.
- **`trust.active_value_keys` has no caller.**
  `grep -rn 'active_value_keys(' --include='*.py' plugin/daimon_briefing hook`
  returns its definition alone, `trust.py:392`. Control: `grep -n
  redact_content_key plugin/daimon_briefing/surfaces.py` returns two lines, the
  trust row's comment at `:547` and its forget step at `:561`.
- **`ledger repair` is on no MCP or skill surface.**
  `grep -rn -E 'ledger repair|ledger_repair|trust repair' plugin/daimon_briefing/mcp_tools.py plugin/daimon_briefing/mcp_server.py plugin/daimon_briefing/skill_content.py skills`
  returns nothing. Control: `grep -c -E 'daimon (resolve|forget)'
  plugin/daimon_briefing/skill_content.py` returns 6.
- **Where the lifecycle verbs check for a terminal.**
  `grep -n -E 'isatty|_human_cli_channel\(|_observe\.attended\(' plugin/daimon_briefing/cli/lifecycle.py`
  returns the definition at `:43`, then `resolve` (`:127`), `forget --resume`
  (`:278`), the active-ruling branch of `forget` (`:383`), the
  quarantined-target branch of `forget` (`:539`), `unforget` (`:795`),
  `reverify` (`:973`) and the `decide` footer's grant (`:1427`). No line calls
  `isatty` itself. `grep -n '"--by"'` on the same file returns three lines,
  `:1490`, the `resolve` parser's, `:1592`, the `loops add` parser's, and
  `:1621`, the `loops block` parser's, each with `agent` as its only choice.
- **One module reads the terminal to decide a tier.**
  `grep -rn -E 'isatty\(' --include='*.py' plugin/daimon_briefing` returns
  `cli/_observe.py:23` and `:60`, three lines in `render.py` on stdout, two in
  `cli/configure_cmd.py`, one in `host_detect.py` and one in
  `cli/projects.py` on stdout, the last four files deciding prompts, colour
  and whether a bucket name may be printed.
- **The transport moves no request state.**
  `git grep -n -E 'append_event|write_checkpoint|requests[.](append|accept|reply|open)' -- plugin/daimon_briefing/transport_ledger.py plugin/daimon_briefing/peer_reports.py plugin/daimon_briefing/peer_messages.py plugin/daimon_briefing/cli/transport_cmd.py`
  returns nothing. Control: `git grep -n -E 'requests[.][A-Za-z_]+'` over the
  same four files returns the role, kind and limit tables they read.
- **The auto-pin pass is gone.** `git grep -n pin_imperatives -- .` returns one
  line, a comment in `plugin/tests/test_serializer.py:3359` recording the
  deletion. Control: `git grep -n 'def derive_stated_by' -- plugin` returns
  `serializer.py:918`.
- **The refutation guard has one caller.**
  `grep -rn -E 'refutation_guard\.(guard|search)\(' --include='*.py' plugin/daimon_briefing hook`
  returns two lines, both in `cli/refute.py` (`:211`, `:241`), and the same search for
  `refutations\.(guard|search)\(` returns nothing.
- **Recall, carry, the briefing and the read view's withholding read nothing
  from the relation ledger.** `grep -rln -E '\brelations\.' --include='*.py' plugin/daimon_briefing`
  lists ten files, and `recall.py`, `carry.py`, `briefing.py` and `view.py`
  are not among them. `view.py` imports the module as `relation_ledger`, and
  `grep -n 'relation_ledger\.' plugin/daimon_briefing/view.py` returns six
  lines, all inside `view.relations` (`view.py:2452-2465`), the projection
  behind `relations list` and `relations show`.
- **Two model-facing call sites and three CLI call sites decide scope.**
  `git grep -n 'model_read(' -- plugin/daimon_briefing ':!plugin/daimon_briefing/view.py'`
  returns two lines, `mcp_tools.py:83` and the Hermes hook's selector-less
  call at `hooks.py:300`. The same search for `cli_read(` returns three,
  `cli/__init__.py:167`, `:266` and `cli/brief.py:265`, each passing
  `_observe.attended()`. `git grep -n 'granted=' --
  plugin/daimon_briefing/view.py` returns two, `:535` (the host grant) and
  `:571` (`cli_grant(attended)`).
- **The skill names a cross-project flag only as the person's to run.**
  `git grep -n -e '--all-projects' -- plugin/daimon_briefing/skill_content.py`
  returns one line, `:323`, under *"ask the user, who can read it at a
  terminal"*.
- **Forget rewrites the ledgers in place.**
  `git grep -n -E 'jsonl\.rewrite\(' -- plugin/daimon_briefing` returns seven
  call sites: `store.py:3043` inside `scrub_event_fields`, the four ledgers'
  forget deleters, `trust.py:631` and `ledger_repair.py:91`; none names
  `verification.jsonl`.
- **The noted suffix prints capture time.**
  `git grep -n 'capture, not state' -- plugin/daimon_briefing` returns
  `briefing.py:778`.
- **No viewer and no team reader in the package.**
  `git grep -n -i -E 'publish_quarantine|quarantines[.]jsonl|read_team|admit_foreign|machine_sets' -- plugin/daimon_briefing hook`
  returns nothing, and `git ls-files | grep -i -E 'daimon_ui|viewer'` returns
  one scar file. Control: `git grep -n 'def _cmd_serve' -- plugin/daimon_briefing`
  returns `cli/search.py:173`, the stub that exits 2.
- **No runtime dependency.** `grep -n -E '^dependencies' plugin/pyproject.toml`
  returns `dependencies = []`. Control: `grep -n optional-dependencies
  plugin/pyproject.toml` returns `:32`.
- **Nothing in the product's suite or its workflows references the replay
  harness.** `grep -rln -E 'replay_ab|recall-replay-ab' plugin/tests .github`
  returns nothing. Control: the same pattern over `research/` lists
  `recall-replay-ab/verify.py` among its hits.

## History

**2026-12-15** — [`5874d4809e831c57759b02cd573bdd24aec585b2`](https://github.com/Daily-Nerd/daimon/commit/5874d4809e831c57759b02cd573bdd24aec585b2) — 141 commits on, releases 0.86.0 to 0.93.1. Screened again: four auto-run surfaces, two build-time paths, one unpinned manifest and four files in cooldown; nothing installed or run. `scope_enforced` awarded: the CLI leaves the own bucket only for an attended terminal or the host's grant, and the skill no longer tells the agent to pass `--all-projects` (#1532, [section 5](#5-memory-data-model)). Removed upstream: team sync with its published quarantines and tombstones, taking the forged-quarantine risk and the foreign-apply gap with it, and the local viewer. New: a data fence in every model prompt ([section 7](#7-write-mechanics)), a received-request text API behind a read receipt and verdict version pins ([section 9](#9-reliability-safety-and-trust)), an Antigravity adapter and a `gemini-api` preset. The too-short gate counts tool results, and no runtime dependency remains.

**2026-12-05** — [`0011fdbf02168b21360d90d20d3bf42d2f6d2993`](https://github.com/Daily-Nerd/daimon/commit/0011fdbf02168b21360d90d20d3bf42d2f6d2993) — 325 commits on, releases 0.69.0 to 0.85.0. Screened again: four auto-run surfaces, three build-time paths, one unpinned manifest and three files in cooldown; nothing installed or run. No mark moved. Overtaken: the auto-pin pass and its code-owned key were deleted ([section 4](#4-essential-implementation-paths)); the events fold reads lifecycle kinds only ([section 2](#2-mental-model)); the peer-message grammar has its caller, `transport ingest` ([section 9](#9-reliability-safety-and-trust)). New: buckets bound by recorded roots, worktrees bound to their main repository ([section 5](#5-memory-data-model)), `loops add`, a second forget key ([section 7](#7-write-mechanics)), a sixth MCP tool and a `codex-cli` backend. Wrong at the previous pin: the check budget, which denies rather than fails open; a `claude` on `PATH` selecting the backend; tool rows on Claude Code alone; two module sizes. 295 citations re-resolved.

**2026-11-16** — [`1afddb69492f9ad246568b30a15097c79e4d01b2`](https://github.com/Daily-Nerd/daimon/commit/1afddb69492f9ad246568b30a15097c79e4d01b2) — 160 commits on, releases 0.64.0 to 0.68.0. Screened again: four auto-run surfaces, three build-time paths, one unpinned manifest and four files in cooldown; nothing installed or run. No mark moved. Overtaken: tombstone rows carried a constant `cli` source, and since 0.64.2 they carry the observed tier ([section 9](#9-reliability-safety-and-trust)); the MCP and Hermes briefings collected no world evidence, and since 0.64.0 they do ([section 6](#6-retrieval-mechanics)); the stitch rate is published, 0.6% ([section 2](#2-mental-model)). New: one authority module with a census test, a sealed git posture with host-declared project identity ([section 5](#5-memory-data-model)), request roles, withdrawal, severity and receiver consent, and a peer-message grammar with no caller. The amendments header describes the events ledger as it was. 170 citations re-resolved, 35 by hand.

**2026-11-02** — [`b6c46c5ccac07b243a8018902b5e4cda5b695d2f`](https://github.com/Daily-Nerd/daimon/commit/b6c46c5ccac07b243a8018902b5e4cda5b695d2f) — 206 commits on, releases 0.59.2 to 0.63.1. Screened again: the same three auto-run surfaces, three build-time paths and one unpinned manifest, and two files in cooldown; nothing installed or run. No mark moved. The MCP tools refuse a foreign project unless the host sets `DAIMON_MODEL_CROSS_PROJECT` (#1223). That refusal covers the brief tool's `project` path, which at the previous pin passed even the tenant check. `scope_enforced` is withheld on the CLI instead: it grants every request off tenant scope, and the shipped skill tells the agent to pass `--all-projects` from a shell ([section 5](#5-memory-data-model)). New write door: `daimon import`, through the same capture ([section 7](#7-write-mechanics)). The size figures for six files were stale at the previous pin. 104 citations re-resolved.

**2026-10-22** — [`7aca1e946a12bd778a260e1a28ef81db24579cf9`](https://github.com/Daily-Nerd/daimon/commit/7aca1e946a12bd778a260e1a28ef81db24579cf9) — 107 commits on, releases 0.56.0 to 0.59.1. `scope_enforced` withdrawn, wrong at the previous pin on identical code: the shipped MCP recall and brief tools take `slug` and `all_projects` from the model, and only a host-set tenant flag refuses them ([section 5](#5-memory-data-model)). `audit_log` holds: forget's in-place redaction of whole-value event fields keeps every row, and the tombstone is its record, which names no actor ([section 9](#9-reliability-safety-and-trust)). `tombstone`, `trust_state`, `human_review` and `negative_eval` hold, and `bitemporal` is absent across the tree. Overtaken: the refutation guard, `refute search` and the armed-check manifest match only values a reader may see, and a ruling missing one reads `[not as ratified]` ([section 2](#2-mental-model)). Captures skip attachment and compaction rows. Screened: three auto-run surfaces and two manifests in cooldown, changed only in version; nothing installed, built or run.

**2026-10-13** — [`f05d6340c36231f99a00b8c4410345456a416938`](https://github.com/Daily-Nerd/daimon/commit/f05d6340c36231f99a00b8c4410345456a416938) — 32 commits on, release 0.55.0. Screened again: three auto-run surfaces, three build-time paths, one unpinned manifest, two files in cooldown, the plugin manifests changed only in version; nothing installed, built or run. All six marks held, and `bitemporal` is absent across the whole tree. `why`, `blame`, `diff`, the binding verbs and every ledger printer read through the view, and the census asserts that no surface leaks ([section 2](#2-mental-model)). An active quarantine reaches teammates as a hash-only row. A forget stands on a key ref no reopen reaches, and only `unforget` at a terminal lifts it. Until this release an unreadable events ledger read as no tombstones at the checkpoint write; it refuses the write ([section 7](#7-write-mechanics)). No published claim was wrong at the previous pin.

**2026-10-08** — [`fb1ccd03e42f735568fd1477cea22c71af8956a6`](https://github.com/Daily-Nerd/daimon/commit/fb1ccd03e42f735568fd1477cea22c71af8956a6) — 32 commits on, through releases 0.53.0 and 0.54.0. Screened again: unchanged from the previous screen apart from version strings; nothing installed, built or run. All six marks held, `bitemporal` absent. Every briefing host, recall and the viewer now read through one view ([section 2](#2-mental-model)): the index is judged before insert and on every hit, an unreadable trust ledger withholds every item rather than none, the topic line is covered, and `status --suppressed` stops printing a quarantined value. Forget redacts quarantine prose and keeps the verdict; `ledger repair` moves unparseable lines to a declared sidecar ([section 9](#9-reliability-safety-and-trust)). Missed at the previous pin: forget's rewriters tore rows holding U+2028 into fragments no reader parses until #1139, and `relations list` and `show` print that ledger. `why`, `blame` and `resolve` still show quarantined values, pinned by the project's own census.

**2026-10-02** — [`3e52568961ca223dc6d43f588ea25a57f9a9f508`](https://github.com/Daily-Nerd/daimon/commit/3e52568961ca223dc6d43f588ea25a57f9a9f508) — 10 commits on, through releases 0.51.0 and 0.52.0. **`trust_state` awarded** ([section 2](#2-mental-model)): a human quarantine ledger folds to an `active` state that the briefing, the recall index, the MCP tools and the viewer filter on; `why`, `blame`, `diff` and the candidate list `resolve` prints do not. Six marks, `bitemporal` absent. File, branch and PR contradictions write `invalidated_by`, with claim-scoped cures ([section 6](#6-retrieval-mechanics)). Wrong at the previous pin: a re-extracted forgotten value is dropped at the write, not only withheld on read ([section 7](#7-write-mechanics)); `forget` redacts event fields and checks for no terminal; an agent's `resolve` is confirmed by a transcript quote; Codex and Kimi serialize mid-session; five line citations, three counts and seven quotations were off. Screened as before: three auto-run surfaces, three build-time paths, one unpinned manifest, two files in cooldown. Nothing installed, built or run.

**2026-10-01** — [`c967baa7084839494f86883407963b25c1eec8c3`](https://github.com/Daily-Nerd/daimon/commit/c967baa7084839494f86883407963b25c1eec8c3) — audited at the same commit; **`scope_enforced` kept**, and its record now says why. The record opened on the per-project directory under `~/.daimon`, which on its own would be a physical partition the mark excludes. The slug is also a key on the row in both stores. The recall index is one SQLite file across every bucket, with a `project_slug` column that `search`, `lookup_item` and `suggest` filter with `project_slug IN (...)` (`recall.py:1101-1102`, `:1145`, `:1250`, `:1618`). Each checkpoint is stamped at write (`store.py:1369-1371`), and `_admit_payload` refuses a foreign stamp served through the shared global pointer (`store.py:1637-1648`). The record names two limits: `search` applies no filter when the project cannot be resolved, and an explicit slug or `all_projects` widens at the caller's choice. No mark moved. Nothing was installed, built or run. Section 4's test census is re-measured at the pin.

**2026-09-24** — [`c967baa7084839494f86883407963b25c1eec8c3`](https://github.com/Daily-Nerd/daimon/commit/c967baa7084839494f86883407963b25c1eec8c3) — re-pinned 26 commits on, through releases 0.48.0 to 0.50.0; 134 files and +11,891 lines. Re-screened at the new pin: the same three auto-run surfaces, three build-time execution paths, one unpinned website manifest and two files inside the seven-day cooldown, with no finding the previous screen did not carry. Nothing was installed, built or run, and the read was made from a full clone. No mark moved — five of seven, `tombstone`, `scope_enforced`, `audit_log`, `human_review` and `negative_eval`, with `trust_state` withdrawn at the previous reading and `bitemporal` absent. The grep over `plugin/daimon_briefing/` for `valid_from`, `valid_to`, `valid_until`, `event_time`, `occurred_at` and `as_of` returns nothing at exit 1, and so does one for `embedding`, `faiss` and `hnsw`, both against a control that returns 23 hits for `invalidated_by`.

The new surface is the **ruling layer** (#1092 and five slices): an ancestor directory of a project, outside every git working tree, at or below home and named by its own bucket's root record, whose active rulings a project below it inherits at brief time. It is a read, never a write — two guards refuse a child that would retire, ratify, revise or found into a layer's id and send the human there with `--project` instead — and `tenant_scoped()` returns no layers at all. Sections 2, 5 and the matrix carry it.

The consequence to weigh is on the check contract: `checks.sync_layers` re-arms a layer's checks on a machine that never synced the layer's own project, so one human ratification at `~/work` places a shell-blocking `PreToolUse` check in every repository beneath it. The authority table is unchanged, which is why no mark moved; the reach of one human act is now a subtree, which is why the risks field says so.

Two mechanisms that bear on marks got stronger. `ratify` on an already-active ruling with a pending agent revision had appended a row the fold read as a re-stamp — the proposal stayed pending, its check was never armed, and the flow reported success and did nothing. The fix requires a human channel **in the fold** rather than only at the writer, *"because the fold is the authority for a row that reaches the ledger another way"* (#1097). And `daimon why` now reads the union of local and foreign tombstones before rendering an item's text or stored quote, so an explanation surface stops being the one read path where a teammate's forget did not reach (#1074).

`suggest` stopped treating invalidation as a weight-only penalty. It now applies the same two boolean tiers `search` applies — invalidation primary, supersession secondary — in the candidate-fetch SQL and in the final Python sort, with four committed cases including one that a wall of invalidated matches cannot starve the 256-row fetch window. This is the ranking half of the `trust_state` distinction held harder, not moved: nothing reads the mark and decides what may be returned. Section 6 names the one edge it creates, a demoted row past the 256th candidate falling out of the pull by truncation.

Four claims were wrong at the previous pin rather than overtaken by it, and three were counts. `_CODE_OWNED_ITEM_KEYS` holds **twelve** fields, not ten, and the report's enumeration omitted `restated_after_resolve` and `preceding_tool_context`; the tuple is byte-identical at both commits. `amendments.py` was 545 lines, not 526, and `relations.py` 644, not 640. And fourteen line citations pointed at unrelated lines or blank ones *at the commit the report published* — `verify_quotes`, `ground_outcomes`, `stale_carried`, `injection_read_route`, `latest_receipt_verdicts`, `_deserves_attention` and `owed_renderable` among them, with `field_table.py:402`, `config.py:390` and `config.py:411` naming rows and branches of unrelated functions. Every citation in the body has been re-resolved against this commit, the ranges checked at both ends.

Also in range: a `request_policy` with `verb=open`, so an agent may open a `kind=info` ask only under a ruling a person ratified in the sending project's own ledger, re-derived in the fold rather than trusted from the stamp (#1085). A `status` field on every MCP `daimon_recall` row, sharing one parse with the CLI and the hook line because *"a pull and an injection should never describe one item two ways"* (#1080). `rank_score` and an honest-empty row with `best_refused` on all three recall surfaces, closing a delivery log that could see admissions and never refusals (#1075). `decide` amendment rows carrying the target's text, its claimed state transition and the evidence role, with batch ratify-or-reject atomic across ids and no `confirm all` line on purpose (#1088). And a Gemini host page that replaces a closed upstream blocker with the honest gap, an unverified transcript parse (#1081).

Counts: 6,500 `def test` across 186 files, ~106,700 test lines against ~47,300 source lines; 119 refutation tests across four files; 103 numbered scars.

**2026-09-19** — [`cd84ec2d7fc9d631054242545b8b93bc7e3aaa78`](https://github.com/Daily-Nerd/daimon/commit/cd84ec2d7fc9d631054242545b8b93bc7e3aaa78) — **`trust_state` is withdrawn**, at the unchanged pin, and the project's own comments are the citation. The mark asks for a state that withholds a memory from being treated as true. Daimon has the states and has decided, explicitly and with issue numbers, that they will not withhold: *"Neither is a filter. #112's rule holds for both: an overturned item is still evidence… so it ranks down and renders flagged rather than disappearing."*

Supersession and contradiction are two independent multiplicative demotions — 0.7 for a link, 0.5 for a recorded resolution, 0.4 for contradiction evidence — stacked because the axes are independent. The recall docstring repeats the rule for the auto-inject path: *"Superseded items are INCLUDED, ranked down and flagged… it still never hides a result."* Even the candidate fetch window is annotated as *"not an admission gate"*. That is the ranking half of the distinction this mark exists to draw, held deliberately and argued for.

The record's other clause was the `verbatim` versus `inferred` field, which `verify_quotes` checks against the transcript — a write-time provenance genre recording how a line was obtained, not a judgement that can be revised, and the atlas does not award the mark for those. The state machines that do gate — `relations.py`'s candidate / confirmed / rejected / retracted set and the amendment guards that refuse a transition unless the current state is candidate or verified — are write-path transition rules, not admission predicates on a read.

Everything else stands: `tombstone`, `scope_enforced`, `audit_log`, `human_review` and `negative_eval` are untouched, and the flagged-not-hidden design remains one of the clearer positions in this corpus on what to do with a claim you no longer trust. Nothing was installed and no suite was run.

**2026-09-18** — [`cd84ec2d7fc9d631054242545b8b93bc7e3aaa78`](https://github.com/Daily-Nerd/daimon/commit/cd84ec2d7fc9d631054242545b8b93bc7e3aaa78) — re-pinned from `7a936f3`; 44 files and +2,673 lines, re-screened at the new pin. All six marks hold, and the `human_review` record is rewritten because it undersold the mechanism. It said authority is derived *"from the observed write channel rather than a caller flag"*, which is true and is not the whole of it. `_refute_channel` also establishes that the only flag available, `--by agent`, declares the **narrower** authority, so a caller can lower what it may do and never raise it — the inverse of the `confirm=true` and `override_operator` shapes this atlas has had to withdraw the same mark for elsewhere.

The human path is the absence of that flag plus `sys.stdin.isatty()`, and `ui` and `signed` are in-process-only for a reason the docstring gives outright: *"a channel an agent can reach by shelling out is the deleted `--by human` renamed."* A `--by human` flag existed and was removed as the defect it was.

This reading was the twenty-fourth `human_review` mark re-tested in one pass and the strongest of them. The [rubric's](../../methodology/atlas-rubric/#human-review-surface) statement of the test now cites this implementation.

**2026-09-16** — [`7a936f3ce69577996bba6e4308aab4f95114392e`](https://github.com/Daily-Nerd/daimon/commit/7a936f3ce69577996bba6e4308aab4f95114392e) — re-read at a commit dated 2026-09-16, 44 commits past the previous pin. All six marks re-tested and held, and the review one is materially stronger: a human verdict is now refused unless `sys.stdin.isatty()`, so an unattended write cannot claim to be a person's, and the recorded source is the observed channel rather than a flag the caller set. The refutation path also gained several typed refusals. Screened before reading: three auto-run surfaces, three build-time execution points, one unpinned dependency surface and two dependency files inside the seven-day cooldown. Nothing was installed, built or run.

**2026-09-08** — [`8d66b441bbb98db53f6d586f025af7fcaeb0a7fd`](https://github.com/Daily-Nerd/daimon/commit/8d66b441bbb98db53f6d586f025af7fcaeb0a7fd) — re-pinned 41 commits on, through releases 0.38.1 to 0.42.0. Screened before reading: three auto-run surfaces, three build-time execution paths, one unpinned website manifest, two files inside the seven-day cooldown; nothing was installed, built or run, and the read was made from a full clone. No mark moved — six of seven, `bitemporal` still absent, and the grep for `valid_from`, `valid_to`, `valid_until`, `event_time`, `occurred_at` and `as_of` over the package still returns nothing.

The new mechanism is the check on a ruling (#943 and its slices). A human-ratified ruling may carry a script that a `PreToolUse` hook on `Bash` runs before a matching shell action, with an intent of enforce, warn or record-only. Around it sit a hash pinned at ratify, host-local paths refused in the body, a manifest and bodies under `~/.daimon/checks/` that every ledger writer re-syncs idempotently, a stdlib-only runtime and host profile table mirrored into the hook directories, a five-second fail-open budget, and a firing log capped in place. It is the first daimon hook that can fail a host action, and its script says so in its first line. Sections 2, 8 and 9 carry it; no mark moves, because the ruling's authority table is unchanged and only ratification arms.

One published claim was stale: `suggest`'s demotion had one supersession weight, and since #908 a human resolution demotes at 0.5 against a model link's 0.7 with `search` ordering the same way; section 6 now says so. Also in range: a receipt evidence kind on refutations (#930), the foreign tombstone apply naming the surfaces it cannot reach (#945), a gate-control test that discovers every `_*GATE*` constant and demands a control on each side (#947), gate margins in the render (#960). Also: a one-shot bucket migration across the 0.42.0 path-resolution change (#963), and a README section that cites this atlas's reading of the project, strong half and weak half together (#910).

Counts: 5,247 `def test` across 158 files, ~84,300 test lines against ~38,600 source lines excluding the mirrored check modules; 74 numbered scars. Five explicit line citations had drifted and were re-resolved — `derive_stated_by` 793, `injection_read_route` 349, `stale_carried` 624, `_suggest_weight` 1412, `append_receipt_cure` 2088; a mechanical pass over the relative citations found none pointing at a blank line.

**2026-09-02** — [`dce182cd95ce759a381ce58a58e811ac5a730217`](https://github.com/Daily-Nerd/daimon/commit/dce182cd95ce759a381ce58a58e811ac5a730217) — re-pinned 98 commits on, through releases 0.34.0 to 0.38.0. Screened before reading: three auto-run surfaces (the plugin manifests and `hooks/hooks.json`, unchanged since the previous pin apart from version numbers), three build-time execution paths, one unpinned website manifest, and three files inside the seven-day cooldown — `plugin/pyproject.toml` and `plugin/uv.lock` changed the same day, `website/package-lock.json` three days before; nothing was built or run. No mark moved — six of seven. `bitemporal` stays absent: the grep for `valid_from`, `valid_to`, `valid_until`, `event_time`, `occurred_at` and `as_of` still returns nothing, and the one slot that came alive, `invalidated_by`, holds contradiction evidence with a timestamp rather than an interval.

Five mechanisms moved. The store's single `read_latest(fallback=)` was deleted for a `Route` and an `Admit` enum, both required, after four defects shipped from the flag's default, one of them a foreign briefing injected into a project's first session. A forty-cell contract table and a manifest test pin the replacement. The recall index's `invalidated_by` slot, a placeholder at the previous pin, is populated from worldcheck receipt contradictions and demotes in both `search` and `suggest`, with a conditional cure row and a `cured_by` column so a cleared mark is not erased.

The ungated arm the previous open question called unbuilt was built and run: 726 flips across 54 questions, every ranking identical, a result the pre-registered prediction derived from the `ORDER BY` clause before the run. `stated_by` became the tenth code-owned field, derived by code from the host's per-message speaker under a unanimity rule. And a `quote_provenance.stitching` verdict records, without enforcing, whether a verified quote needed more than one message or one role.

Around them: a declarative field table that generates the validator and a published schema document, an opt-in live delivery of cross-project asks at the turn boundary with an owed lane and a third-bucket verdict join, a `daimon decide` queue whose admission rule is structural, and a host-set tenant-scoped mode that refuses caller-chosen slugs without adding isolation.

Six claims were wrong at the previous pin rather than overtaken by it, and the three that hurt were absences. Section 9 said no test asserted the lockfile-before-manifest precedence; `test_check_dependency_version_lockfile_wins_over_manifest` was in the tree at that commit. Section 9 said nothing the worldcheck pass learns is persisted; the CLI had appended receipt-class rows to the rejection ledger since #439. Section 8 said the Codex adapter was awaiting its first live run; the README at that pin dated live-validated capture to 6 August 2026. The MCP served five tools, not four — `requests_inbox` was present. The skills lived in `skills/`, not `plugin/skills/`. The prompt was D-018, not D-016, and is D-019 at this pin.

Counts: 4,388 `def test` across 140 files, ~70,800 test lines against ~34,600 source lines; 124 worldcheck tests; 52 in `test_refutations.py`; 67 numbered scars, eleven of them since the previous pin, two — 0055 and 0063 — on the read surface above. Nineteen line citations had drifted and were re-resolved, `_pointer_lock` at 131 and `verify_quotes` at 1207 among them; every test-file citation and the `schema.py` block held.

**2026-08-31** — [`90dc82eaa6aa6741a9e6dc8bb3ba76c2a3cff614`](https://github.com/Daily-Nerd/daimon/commit/90dc82eaa6aa6741a9e6dc8bb3ba76c2a3cff614) — audited at the same pin; no mark moved and no matrix field changed. Six claims were wrong at this commit rather than overtaken by it.

The one with teeth was a *criticism*, which is the direction this atlas keeps finding stale. Section 11 faulted `ground_outcomes` for an English-only lexicon that leaves a Spanish session ungrounded. `serializer.py` carries `_OUTCOME_ES_RE` and a mirrored `_HEDGE_ES_RE` (#401), `_asserts_outcome` is documented "English + Spanish", and the comment records that this exact hole — a Spanish "los tests pasan" sailing through while its English twin was downgraded — is closed. The bullet now faults the shape the fix preserves: a gate extended only by enumeration, failing silent on the language nobody enumerated.

Three counts in the body disagreed with the counts in section 10 and the History: section 4 said 1,974 test functions over ~29,700 lines against ~15,200 of source and the appendix said 3,679 tests across 129 files, against a measured **3,929 `def test` across 135 files, ~62,300 test lines against ~30,800 source lines** in `plugin/daimon_briefing/`. `relations.py` is 637 lines, not 578.

`test_agent_cannot_self_ratify`, `test_tampered_agent_ratification_flag_cannot_activate` and `test_agent_overturn_proposal_does_not_disable_active_guard` live in `test_refutations.py`, not `test_refutation_authority.py` — they assert against `fold` directly rather than through the CLI, which is the stronger placement and is now stated as such. The 106-across-four-files count was right: 51 + 33 + 15 + 7.

The quoted clause *"matching only the current subject would leave exactly the text `forget` exists to reach unreachable"* is in no file; `forget_content_key`'s real docstring matches every plaintext field rather than the subject alone and removes every row of a matched record, on whole-value equality after canonicalization. The mechanism was right and the quotation was not.

The interim-317 aggregates were computed with the filter unstated, over all committed rows but the two carrying `abstention: true`. Across every committed row they are 0.60 / 0.69 / 0.61.

Eight line citations had drifted: `ground_outcomes` 1380, `strip_code_owned_keys` 2029, `serialize_strict` 2174, `resolutions` 2110, `is_resolved` 2151, `_tie_wins` 2098, `suggest` 1099, `stale_carried` 602, the reverify refusal at `cli/lifecycle.py:749`, and the four `worldcheck.py` probe cites uniformly +101.

**2026-08-26** — [`90dc82eaa6aa6741a9e6dc8bb3ba76c2a3cff614`](https://github.com/Daily-Nerd/daimon/commit/90dc82eaa6aa6741a9e6dc8bb3ba76c2a3cff614) — re-pinned 23 commits on, through releases 0.32.0, 0.32.1 and 0.33.0. Screened again before reading: three auto-run surfaces, three build-time execution paths, one unpinned surface and two files inside the seven-day cooldown; nothing was built or run. No mark moved — six of seven. `bitemporal` remains absent and a grep of the whole package for `valid_from`, `valid_to`, `valid_until`, `event_time`, `occurred_at` and `as_of` returns nothing, so the absence is structural rather than a missing consumer.

The new surface is the cross-project request family, three PRs against one issue: a request object, an inbox and panel, and a return path. Section 9 covers the design; the property worth carrying is that a request is a row in the sender's bucket which the recipient answers in its own ledger by read-through, so no project ever writes a foreign store and a deletion at the source has no copies to chase. A verdict is human-only at the write boundary and again in the fold, a human rejection is sticky per id, and revision is capped at three per record lifetime.

Two fields the model could previously set became code-owned in this range, taking `_CODE_OWNED_ITEM_KEYS` to nine: `id` (#724) and `carried_from` with `first_seen` (#726). The id case is the one with teeth — the stamper trusts any present id, so a model-emitted one that collided with an existing item's id inherited that item's lifecycle and corroboration history, across the recall index, the tombstones, the supersede candidates and the relation endpoints.

Also in range: `forget` no longer counts a ruling hit as an item hit, the relations contradiction fold catches item-level cycles, and the serializer's retries carry the failure diagnostic back to the model rather than retrying blind. 3,929 tests across 135 files; 58 scars, two more than at the previous pin.

The research record is worth one line because it is a published null. The frozen merge-fidelity instrument was re-run on 2026-08-26 and **joined none of the 241 sessions**. Every exclusion was counted against the pre-registration, and the stamp formula was verified unchanged, so the zero is population structure rather than instrument drift, and — the part most projects skip — *"no rate claim, decision rule not evaluated."* The re-run exists because an earlier status had predicted the joinable population would accrue forward, and it did not.

**2026-08-16** — [`7f2f16eb74f226a61e726171e11c8274dcd86b04`](https://github.com/Daily-Nerd/daimon/commit/7f2f16eb74f226a61e726171e11c8274dcd86b04) — 32 commits on. Screened first: 0 auto-run surfaces, 3 build-time execution paths (a third `conftest.py` under `research/experiments/multicycle/`), 1 unpinned surface, and `plugin/pyproject.toml` and `plugin/uv.lock` both inside the seven-day cooldown; nothing was built or run. No mark moved — six of seven, `bitemporal` still absent, and no validity-time field exists anywhere in the package.

The refutation ledger gained a second polarity. A **ruling** is a human-ratified standing constraint sharing the id space, fields, deletion contract and audit machinery with a refutation, and polarity is derived at fold time from the founding event name (`ruled` versus `asserted`) rather than from any writable field. The forward-compatibility consequence is the reusable part: an older reader drops unknown event names and folds the orphan lifecycle rows as inert, so a pre-change install never renders a ruling as a refutation — it does not see it. The lifecycle is polarity-asymmetric; an agent-authority `revised` row on an active ruling is inert, and `_MAX_RULING_TEXT` (280) plus a single `_guard_ruling_cap` chokepoint bound the shape.

Two further stores: `relations.py`, a typed relation ledger in shadow mode whose every writable string is a hash-derived id or a closed-set value so no field can carry item text, and which has no mechanical channel because Phase 1 established that no evidence rail qualified for automatic confirmation. The other is `amendments.py`, whose header argues against reusing `events.jsonl` by naming three of that store's own weaknesses — a caller-declared `source` no write path attests, a latest-wins fold, and a forget that never removes a row.

`cli.py` is now a package of subcommand family modules, and every lifecycle, report and ledger verb routes through one `render.py` seam.

Two tests were found passing for the wrong reason and recorded as scars rather than fixed quietly. Scar 0053: the viewer called `refutations.listing` without the polarity argument the CLI passes, so a human-ratified ruling rendered as an active refutation of its own subject — and the viewer's test mirrored the unfiltered call, so the suite locked the bug green. Scar 0054: `test_capture_path_admits` asserted a substring of `inspect.getsource`, which the house-style comment naming the flag satisfied on its own, so deleting the real keyword argument left the test passing. Both were exposed by mutation testing. 56 scars, 3,679 tests across 129 files.

Citations re-resolved against this commit. `serializer.py:1015` pointed at a blank line (`verify_quotes` is at 1064), `store.py:1972` and `store.py:2013` were a blank line and the wrong function (`resolutions` at 2087, `is_resolved` at 2128), and `cli.py:1558` no longer exists — the reverify refusal is at `cli/lifecycle.py:713`.

**2026-08-10** — [`214fa7c4b90c529c59aee96cc2b53e34fb53a79d`](https://github.com/Daily-Nerd/daimon/commit/214fa7c4b90c529c59aee96cc2b53e34fb53a79d) — 20 commits on. Screened first: 0 auto-run surfaces, 2 build-time execution paths, 1 unpinned surface, and `plugin/pyproject.toml` and `plugin/uv.lock` both inside the seven-day cooldown; nothing was built or run. No mark moved — six of seven, `bitemporal` still absent — and `stack_source` was promoted from `seeded` to `reviewed` after checking both lists against the tree.

The material change is a second store: `refutations.py` and a `refutations.jsonl` per project, holding approaches that lost under cited evidence, with a candidate/active/overturned fold whose authority is read off the observed write channel rather than a caller-set flag.

Two published claims were wrong, and both were wrong at the previous pin rather than overtaken by it. `worldcheck` covers **five** claim classes, not four: `receipt-validity` is collected in its own pass from the item's `origin_session` stamp rather than from its text, and `worldcheck.py` is byte-identical to the previous pin, so the count was miscounted rather than outdated. And fourteen line-number citations pointed at unrelated lines — `store.py:1083` was `try:`, `store.py:1124` was blank, `cli.py:987` was a call to `carry._generic_terms` — apparently carried forward from a pin several readings old; every one has been re-resolved against this commit.

Elsewhere the deletion contract absorbed the new store and two of its own writers: `forget` reaches every subject a refutation has ever carried rather than only the folded one, and the quote-downgrade log lines record a content key instead of the item's text, closing a plaintext residue in a shape the surface registry had already declared `exempt-no-plaintext`.

**2026-08-07** — [`4222243e40352691b957d6e3242b5aed25e8c851`](https://github.com/Daily-Nerd/daimon/commit/4222243e40352691b957d6e3242b5aed25e8c851) — 42 commits on, and the deletion contract is where nearly all of them landed. Screened first: 0 auto-run surfaces, 2 build-time execution paths, 1 unpinned surface, and `plugin/pyproject.toml` and `plugin/uv.lock` both inside the seven-day cooldown; nothing was built or run. No mark moved — six of seven, `bitemporal` still absent — and the mechanisms behind two of them grew materially.

`surfaces.py` now declares every file shape written under `~/.daimon` with its delete strategy, and a guard asserts every observed write shape is declared with a sensitivity twin against an empty registry, so a new store cannot ship without stating how deletion reaches it. `daimon audit privacy` adds a read-only residue audit with a three-valued exit code whose third value exists so that *"could not check" must never look like "all clean"*.

`forget` now reaches quote, scene, links and topic fields and redacts the event ledger; the serializer crash log and the Windsurf adapter's own transcript store were brought inside the deletion contract; and a forget in team mode publishes a hash-only `{ts, key, author}` row so teammates suppress the value by default, never carrying the text. A CLI trust inspector was added. The project's own scars file records the methodological rule behind the auditor — residue tests must not enumerate through the scrubber's own walk — which is the same failure this atlas records as a search scoped to the place the answer ought to be.

**2026-08-03** — [`3025ee3edecd1958e9e9181fe607a5b1a30309bf`](https://github.com/Daily-Nerd/daimon/commit/3025ee3edecd1958e9e9181fe607a5b1a30309bf) — 41 commits on. The mechanism did not move — the eleven-step deletion-durability protocol and its three sibling tests are byte-identical, and no capability mark changed. One published claim was stale: item ids are minted at 12 hex through a `(12, 16, 24, 40)` width ladder in `policy.stamp_item_ids`, not at 6 hex in `store.py`, because the project measured a ~2.4% cross-session collision rate at 6 hex over ~2k texts per project whose consequence is `forget` withholding an unrelated live memory. What is new is not a memory mechanism but a measuring instrument: a replay A/B harness with a placebo arm, self-verification, and committed refutations including one of a shipped feature.

**2026-07-30** — [`3f79a952cf8e7f96b7fbcaa322147a7236dd47d0`](https://github.com/Daily-Nerd/daimon/commit/3f79a952cf8e7f96b7fbcaa322147a7236dd47d0) — 29 commits on. Three published claims were no longer true — the tombstone key is canonical rather than literal text, a re-assertion test exists, and committed negative-retrieval cases exist. Two of the three were *criticisms*, faulting gaps the project had since closed. Marks moved from five of seven to six.

**2026-07-30** — [`ecb7fafefa817f0726f46b221ddd4c7f4400a30a`](https://github.com/Daily-Nerd/daimon/commit/ecb7fafefa817f0726f46b221ddd4c7f4400a30a) — Re-pinned. World-verification had stopped requiring GitHub.

**2026-07-29** — [`522a217bba088fa4f65324b0b79ad90b50e6df5b`](https://github.com/Daily-Nerd/daimon/commit/522a217bba088fa4f65324b0b79ad90b50e6df5b) — First reading.
