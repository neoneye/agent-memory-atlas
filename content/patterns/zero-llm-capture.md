---
title: Zero-LLM Capture
eyebrow: Pattern · Capture
description: Durably record memory-worthy events without putting a model call on the synchronous write path.
root: ../..
page_kind: pattern
stance: reporting
---

## Intent

Make capture cheap, deterministic, and available even when an extraction model
is slow, unavailable, rate-limited, or unnecessary.

## The problem

If every hook, message, or tool result must pass through an LLM before it can be
stored, memory inherits provider latency and failure. A transient outage can
erase a session from memory, and high-volume agent traces can make capture
prohibitively expensive.

Skipping all processing has its own cost: raw events are noisy, private, and
hard to retrieve. The pattern is therefore not “never use an LLM.” It is “do
not require one to preserve the event.”

**Which means the name overstates it**, and the more standard term for the shape
is *asynchronous enrichment* or a *decoupled write path*. The reason this page
keeps a narrower name is that the standard terms describe a *scheduling* choice —
do the expensive work later — while the load-bearing property here is an
*availability* one: the durable write must be able to complete when no model is
reachable at all. A system with async enrichment that still needs one model call
before anything is persisted has adopted the scheduling and not the guarantee,
which is the failure this page exists to prevent. Read the name as "zero LLM on
the path that must not fail".

## The pattern

Write a deterministic event envelope first:

```mermaid
%% caption: the durable scoped event and its lexical index are written without a model in the loop, so raw recall works whether or not the optional async extraction ever runs
flowchart TD
    A["Hook, message,<br/>tool result"] --> B["Validate + redact"]
    B --> C["Durable scoped event"]
    C --> D["Lexical /<br/>metadata index"]
    C --> E["Optional async<br/>extraction"]
    E --> F["Summary, fact,<br/>graph, embedding"]
    C --> G["Raw fallback<br/>recall"]
    F --> H["Derived recall"]
    D --> H
    G --> H
```

The synchronous path may compute IDs, hashes, timestamps, scope, file paths,
and a lexical index, but it makes no model call. Expensive compression,
embedding, graph extraction, and consolidation run later and remain optional.

The raw event is useful before enrichment and remains a fallback afterward.
Derived records reference the event ID, and callers can observe whether
enrichment is pending, failed, or complete.

## Why it works

- Capture latency and availability no longer depend on a model provider.
- Provider outages become delayed enrichment rather than lost memory.
- Low-value events can remain raw instead of incurring extraction cost.
- New extractors can reprocess the retained corpus.
- Deterministic lexical and metadata search provides a useful baseline.

## Tradeoffs

Raw capture can retain secrets, huge tool outputs, and irrelevant noise.
Redaction, size limits, retention, and explicit scope still belong on the
synchronous path. Lexical-only recall misses paraphrases, while deferred
enrichment creates a freshness window. A zero-LLM capture claim is misleading
if the system cannot retrieve or inspect the event until later processing
finishes.

## Cost to adopt

**Build:** a synchronous write path with no model dependency, and an enrichment
stage that runs later against the same records.

**Forces elsewhere:** you now store material that has not been structured yet,
so retrieval must handle both enriched and raw records, and the enrichment lag
becomes user-visible — something said is not yet recallable in the enriched
form.

**Ongoing:** two representations of the same memory drift unless enrichment is
idempotent and re-runnable.

**Skip it if** capture volume is low and the model call is reliable. The pattern
buys resilience, and resilience you do not need is complexity.

## Seen in the atlas

### Read these first

- [OpenWolf](../../systems/openwolf/) — the argument in one repository: the hook-captured half never fails, and the half left to a model's obedience goes stale.
- [Helm](../../systems/helm/) — the smallest instance, and the failure that matters next: capture without a model is easy, and the key it is stored under is the hard part.
- [CSM](../../systems/csm/) — the pattern at scale with the keying done right, and a failed embedding that stores the row instead of failing the capture.
- [Midas](../../systems/midas/) — the model taken off both ends, which is what makes recall against gold source turns measurable at all.
- [Daimon](../../systems/daimon/) — the variant for a system that must extract with a model: every guard around that call is deterministic code.

### Every instance

[OpenWolf](../../systems/openwolf/) is the pattern applied per tool call rather
than per session, and it is worth reading beside what the same repository does
*without* it. Its hooks write the file map, the action log and the bug index
synchronously, with no model call anywhere on the path — so a memory is durable
the instant a tool returns and nothing is lost when a provider is down. The store
it leaves out of that arrangement is the one holding beliefs, which no hook
writes; until release 2.5 it was also rewritten wholesale by a weekly model call,
since removed. The contrast is the argument for this pattern in one repository:
the mechanically captured half never fails, and the half that depends on a model
obeying an instruction is the half that goes stale.

[OpenClaw](../../systems/openclaw/) captures with no model call at all, and
spends its effort on a problem model-based capture never has to face: 567 lines in
`memory-capture-sanitization.ts` stripping its own message envelope — media
notes, `⟦openclaw:ctx⟧` markers, reply headers, sender prefixes, timestamps —
with `looksLikeEnvelopeSludge()` rejecting whatever is still mostly wrapper.

[Redis Agent Memory Server](../../systems/redis-agent-memory-server/) shows the
scheduling version: messages land in TTL-scoped working memory immediately, and
`should_extract_session_thread` plus `schedule_trailing_extraction` defer the
model call behind a trailing-edge debounce. The message is durable before
anything expensive happens.

[Magic Context](../../systems/magic-context/) applies the same ordering inside a
single write: `promoteSessionFactsDurable` persists synchronously and
`embedPromotedFacts` runs as a best-effort async pass. Durable first, enriched
after.

[Holographic](../../systems/holographic/) is the minimal version — six regexes
over user turns (`I prefer|like|use`, `we decided/agreed/chose`) storing the raw
matching message, at session end and only when `auto_extract` is turned on; it
defaults to off. It also demonstrates the cost: what is stored is conversational
prose rather than a normalized claim, which then degrades the contradiction
detection built on top of it.

[Moltis](../../systems/moltis/) writes the last 50 messages of a session raw into
its Markdown corpus on `/new` or `/reset`, beside a sanitizing exporter nothing calls; [GenericAgent](../../systems/genericagent/) archives raw sessions
to an L4 layer on a 12-hour cron; [agentmemory](../../systems/agentmemory/) keeps
a synthetic observation path on the hot loop; [Claude-Mem](../../systems/claude-mem/)
queues hook events durably before its observer runs; and
[engram](../../systems/engram/) is the no-model baseline: the agent writes each observation, and `mem_capture_passive` adds a regex extractor over `## Key Learnings` sections.

[Daimon](../../systems/daimon/) is the variant worth studying if you have already
decided you need an LLM. Its extraction is a model call and cannot be anything
else — but every mechanism that *guards* that call is stdlib code: quote
verification by string match, outcome grounding by lexicon, redaction by regex,
carry and dedup by term overlap, code anchors by `ast.dump` hashing, external
checks by a `gh` subprocess under a 0.8-second budget.

One of its zero-LLM passes goes further and adds memory the model did not
produce. The opt-in scar harvester drafts negative-knowledge candidates from a
session by regex, dropping any hit with no real file path in its own span, on
the stated principle that a scar system dies from noise rather than from a
missed lesson. It is cheap, it is auditable, and it cannot hallucinate.

**The recurring hazard is capturing your own output.** Independent guards
against it include OpenClaw's envelope sanitizer, Holographic excluding
compaction handoff summaries that were being stored as facts on every context
rollover, and nanobot filtering its own `cron:` and `dream:` sessions. Moltis
ships a transcript sanitizer that nothing calls, so its session logs enter raw. If you capture
without a model, capture cheaply enough that everything flows in — which means
something must decide what does not.

[Helm](../../systems/helm/) is the smallest instance and demonstrates a second
failure mode: the problem is not only *what* you capture without a
model, it is *what you key it on*. One regex over the user's turn, run after every reply — `remember that`,
`note that`, `for the record`, `fyi` — lifts the following span into a durable
fact with no model call and no latency on the turn. The key is
`'note-' + Date.now().toString(36)`.

Because every capture mints a new key, three mechanisms that exist in the same
file never fire: the unique index over `(kind, key)` never matches, supersession
can never trigger, and the evidence counter never increments. Saying "remember
that I prefer X" twice with different values leaves two live, equally-confident,
mutually contradictory facts. Worse, those rows are uncorroborated by
construction, and the nightly pass prunes uncorroborated rows below a confidence
floor — so the one thing the user stated *explicitly* is on the fastest path to
silent deletion.

A model-based extractor gets keying for free by being asked for a subject. A
zero-LLM path has to choose one deterministically, and a timestamp is not a
choice — it is the absence of one. Normalizing the captured span into a slug, or
routing the write through an existing key when one matches, is the work this
pattern skips at its peril.

[CSM](../../systems/csm/) holds the pattern at a large scale — 46 tables and 57,000 lines in which the only outbound call
is an embedding request, and a failed embedding stores the row with a NULL
vector rather than failing the capture — and it gets the keying right where Helm got it wrong: a
partial unique index on pending candidates over `(candidate_type, dedup_key)`, a
unique index on `(session_id, metadata->>'messageId')` for transcript rows with a
unique-violation handler that returns the existing row rather than failing the
capture, and an `md5(compressed)` index on distilled summaries.

Its failure is the one *after* keying: **naming**. The operational ledger
declares twenty-five event types and its single writer is a switch on the tool
name that can produce seven, so `decision`, `blocker_identified`,
`verification_evidence` and `goal_achieved` are schema no code path emits, and
everything unrecognised becomes `note` with the first 200 characters of tool
output as its summary. The repository's own committed front page shows the
result: 5,111 events, 49 sessions, and a current-state projection reporting no
goal, no phase and no blockers. Determinism buys you a capture path that cannot
hallucinate; it does not decide what is worth capturing, and a classifier with a
catch-all bucket will record volume in place of state. If your event vocabulary
is richer than your emitters, shrink the vocabulary or write the emitters —
leaving the gap open produces a store that looks well-designed and answers
nothing.

[Midas](../../systems/midas/) is a strong form, because it removes the
model from *both* ends: nothing is extracted at ingest and nothing is rewritten
at query. Recall returns the verbatim source turn, which is what makes its
`recall@k` computable against gold supporting turns at all — a metric a system
returning LLM-rewritten facts cannot report. It also publishes the cost of the
bet rather than hiding it: whole-conversation aggregation and summarisation are
listed as out of scope by design, "because top-k retrieval can't cover it".

**[Context Mode](../../systems/context-mode/) deploys the idea at full
width**, and it shows what the ceiling costs. `src/session/extract.ts`
is 2,960 lines of parsers over hook payloads from seventeen different harnesses,
turning a `PostToolUse` into typed events — `file_read`, `error_tool`,
`git_branch`, `decision`, `task`, the plan-mode transitions — with no model
consulted anywhere and no extraction prompt in the tree. Capture is therefore free
and complete, and the entire quality of the memory is the quality of those
parsers: a harness whose payload shape drifts stops producing events, and nothing
notices, because there is no downstream signal that a session was thin.

It is also the clearest case of the pattern's other consequence. Because nothing
judged the material on the way in, nothing can judge it later either — no
statement rewrites an event's content, and there is no confidence to revise. The
one `UPDATE` on the event table re-keys rows when OpenClaw renames a session, so
the events survive the rename unchanged. A zero-LLM capture path
tends to arrive with a zero-correction store, and the two are the same decision
seen twice.

**[memoir](../../systems/memoir-cli/) shows what the pattern costs when the
input is prose rather than a typed hook payload, and it documents paying that
cost rule by rule.** Its capture pass parses Claude Code's own JSONL
transcripts and mints decisions from seven regexes over the conversation, behind
a nine-rule quality gate — reject under 15 or over 200 characters, containing a
pipe (a table cell), under three words, opening with a pronoun or filler,
containing a question mark, with unbalanced brackets, or 140+ characters not
ending in terminal punctuation. Every rule cites the junk that caused it. The
last two are **truncation signatures**: a capture cut off by a length cap ends
mid-thought, so an unbalanced closing paren means *"the opening '(' was in the
text BEFORE the capture started"*. The refinements to the patterns themselves
carry the same evidence — `going` was dropped from a bare alternation because
*"going on Monday to the office"* minted a decision, with the live store's
`"going on PostDash"` quoted as proof, and the explicit remember-this pattern was
anchored to message start after a phrase like "note that" matched mid-paragraph
inside a long pasted spec.

Two transfers. **Anchor an instruction pattern to the start of a message, and
scope it to the first few hundred characters** — a genuine "remember that X"
opens a turn, while the same words deep inside pasted content were never an
instruction. And **run the quality gate once, before every persistence sink**:
`push.js` applies `isQuality` to the parsed decisions before either sink, so the
two sinks cannot disagree about what counts as junk.

What it does not do is the thing this page's other instances also miss, and here
the fix was one field. The extractor computes a `type` for every match —
`user-note` for the explicit instruction path, `rename`/`tech`/`design`/`stack`
for the inferential ones — and discards it at the write, encoding provenance
instead as the string `auto-captured:` prefixed onto the entry's prose rationale.
The inferential patterns also run over the assistant's text joined with the
user's, so the model's own suggestion can mint a durable decision. A zero-LLM
extractor is cheap enough to run on everything, which is exactly why it needs to
record *whose sentence* each memory came from.

[GENOME](../../systems/genome/) is the pattern taken to its limit and then
cashed in for something the other instances do not claim. Its write path embeds
the message with a local model and stores it — no extraction, no LLM, no
network, and a `verify` module that monkeypatches `socket.socket.connect` to raise
before writing two hundred memories, so the offline claim fails loudly rather
than being asserted. The payoff it names is not cost. **A deterministic write
path can be replayed**: because storage is a pure function of the input, an
append-only hash-chained journal of mutations is enough to rebuild the store
exactly, which is what makes the record auditable. Its journal sits at the
store boundary *after* extraction on purpose, so replay stays deterministic even
for the configurations where an LLM did produce the content — the model's
nondeterminism happened upstream of the line.

Two cautions come with it, and both generalise. **The reproducibility claim is
only worth what its exceptions say**, and this one enumerates them: embeddings
are re-derived rather than journaled, a synthesized record replays with its
content vector rather than the original recombined one, access statistics are
excluded — all stated in the module docstring *"rather than discovered."* And
**a replayable log is an undelete**. A deleted memory's text stays in the
journal and `replay_journal(until_seq=N)` before the delete rebuilds it, offered
as a rollback feature; nothing in that repository redacts or compacts the log.
Cheap deterministic capture makes an audit trail affordable, and an audit trail
is the thing a deletion request has to survive.

[marm-memory](../../systems/marm-memory/) runs the pattern across the whole write path and then names the one decision it will not make deterministically. Classification is a keyword scan over lowercased content; deduplication, off unless `CONSOLIDATION_ENABLED=1`, is a hash of normalised text with the content compared before a merge; entity extraction is noun chunks and named entities typed by keyword triggers in the surrounding sentence, with predicates read off a dependency-parse lowest common ancestor. No model call appears anywhere on the write path, and a write succeeds with a null embedding when the encoder is unavailable. The interesting part is what it does about summarisation, which it accepts needs a mind: a background pass, off unless `COMPACTION_ENABLED=1`, clusters a session by cosine and union-find, stages the cluster, and then the HTTP middleware prepends a request to the *connected agent's next tool result* asking it to write the summary, which the agent then applies or discards. That keeps the model out of capture entirely and borrows one already in the room for the one job capture cannot do — at the cost of putting standing instructions in a tool result, which is the half of the arrangement not to copy.

[Rust Self-Learning Memory](../../systems/rust-self-learning-memory/) has the pattern's availability property in full — reward, reflection, salient features, summaries, patterns and playbooks are all computed by rule, and no path calls a model — and shows that a deterministic gate in front of the durable write can fail as reliably as a provider outage. `complete_episode` scores quality on five weighted features before it generates the reflection and extracts the patterns that two of them read, so a fresh episode tops out at 0.64 against the 0.7 the shipped MCP server uses. The CLI and the MCP tests set the threshold to 0.0, so by that arithmetic a capture path with no model in it stores nothing through its own MCP server, and no test notices.

[Cloud Alter Ego](../../systems/cloud-alter-ego/) is capture with nothing after it. Two hooks write a line for every question and answer whatever the model does (`tools/auto_journal.py:129-186`), and the model's own summary line is an optional extra; the journal then reaches a later session only if the agent follows an instruction to read the newest file. The capture side also shows the scope hazard this pattern inherits from being automatic: the destination is a machine-wide `.current-context` file reread at every write, so a hook firing for one session lands in whichever client another session last selected.

[brain-mcp](../../systems/brain-mcp/) captures at two independent entry points with no model on either, and reconciles them on one identity. A Claude Code Stop hook spools the lines added since the last turn and exits 0 on every path, and a 60-second poll-scan reads every origin by size and prefix hash; both call `ingest_chunk`, which appends to the lake, then the manifest, then DuckDB (`plugin/scripts/brain-stream-on-turn.sh`, `brain_mcp/recorder/drain.py:66-143`, `visit.py:92-198`). A delta overlapping what the scan took is trimmed, a gap is deferred to the scan, and a test asserts one file identity and no double-ingest across both paths (`tests/test_recorder_floor.py:158-174`). The heartbeat is a file touched before anything else, so health reads an mtime rather than a self-report; the hook's own comment records that the version it was ported from wrote its heartbeat after `exit 0`.

[aigent-OS](../../systems/aigent-os/) captures by regex on the operator's own words and makes the scan, not the match, the gate. A UserPromptSubmit hook strips tool output, code and tables from the prompt, matches seven explicit and five correction patterns, and appends each hit as an `unscanned` row (`daemons/memory-capture.sh:111-179`, `:272-279`). An injection guard then promotes a clean row to `staged` and marks a hostile one `blocked`, keeping its text as evidence (`daemons/memory-candidates-guard.mjs:55-92`). The queue file lives in an indexed vault directory and the search reads no status, so a blocked phrase is searchable after the next re-index.

[ReFind](../../systems/refind/) moves the model to the read side entirely. Add commits raw messages to SQLite before HTTP 200, with a payload hash that makes a retry free and a conflicting replay a 409, and no model, extraction or index work on the write (`app/store.py:131-174`). Search rebuilds a BM25 index per request and spends up to four GPT-4o-mini actions choosing evidence, and it fails with a 502 rather than falling back to BM25 when the declared agent mode has no model. The trade is the one this page predicts in reverse: nothing is lost to a provider outage at write time, and every question pays a full re-tokenization of the user's history plus the model calls.

[sqlite-graph-memory](../../systems/sqlite-graph-memory/) is capture with no reader. A Claude Code Stop hook parses the new transcript bytes after each turn and appends one row with the ask, the assistant text, files written, tools, commands and lines matching a bilingual decision regex, with no model and no output (`src/sqlite_graph_memory/turnstate_hook.py:131-235`). Only a terminal viewer reads it; the MCP tool recalls from the user's notes and never from the ledger. Two details generalise. The hook advances its byte offset before the insert, so a locked database loses the turn rather than retrying it (`:160`). And the crash guard that makes it safe sits under `__main__`, while the console script the settings snippet installs calls `main` directly (`pyproject.toml:81`); its tests exercise `python -m`, the guarded path.

[Memgraph Context Graph](../../systems/memgraph-ai-toolkit/) keeps the model off capture and off indexing, and pays for it in when the index exists. Hooks on every runtime event write messages, tool calls and results into Memgraph after a regex redaction pass, and a detached process embeds each turn inside the database (`context-graph/memgraph-context-graph/src/memgraph_context_graph/capture_policy.py:1-17`, `context-graph/sessions-graph/src/sessions_graph/connector.py:148-150`). Extraction is local GLiNER2 in an out-of-band `reconcile --pending` sweep, behind an extra setup does not install. A default install therefore recalls by turn vectors and full text, and finds memory files by full text alone until a sweep embeds them (`context-graph/sessions-graph/src/sessions_graph/reconciler.py:571`). The family's one LLM call learns the user's relation vocabulary, adopted only when a held-out gate passes.

[Mnemonic Proxy](../../systems/mnemonic-proxy/) captures at the transport. Every message of every request is written to SQLite before the call is forwarded, verbatim and with no model, and the receipt that replaces a hidden tool output in the prompt is computed from the archived bytes too: exit code, size, error type and first error line. The only model-written thing it stores is the handoff note at a segment switch, and that is the one stored item that can be wrong about the session rather than merely out of date. The capture also defuses what it re-presents: a client control frame copied into notes or a pins block is relabelled as a quotation, so a copy cannot be read as a fresh instruction. The cost of capturing at the transport shows on deletion: the client resends the whole history on every request, so a forgotten conversation is captured again by the next one.

[TOMC Memory](../../systems/tomc/) has no model on either side of the store. `remember_memory` appends the text verbatim, and recall compiles the notebook with a rule router, a `key = value` parser executed in line order, and BM25 over the rest (`src/tomc/store.py:82-99`, `src/tomc/strategies/latest.py:162-257`). Its distinguishing move is to defer interpretation rather than skip it: because nothing is extracted at write time, a parser fix applies to every notebook already saved, and the stale-value benchmark that measured one such fix recomputes from its committed rows. The cost is the one a deterministic reader carries everywhere: the latest-value compile runs only when the task contains a state keyword, so a question worded another way gets lexical retrieval over old and new assignments alike (`src/tomc/routing.py:12-15`, `:48-56`).

[UniSessions](../../systems/session-export/) has no capture path: the transcript each tool writes is the event, and the index is derived from it on request. The cost the pattern avoids at write time arrives at read time instead. A new session is invisible until something calls `refresh_chats_index` or searches with `stale_policy="refresh"`, because the default search reads only what was already indexed (`session_sdk/search.py:1065`, `:1089-1100`), and the MCP tool's docstring tells the model to check the index first. What the derived index buys is a correction for free: extraction walks the branch Claude Code, OMP or Command Code would resume, so an exchange the user rewound is dropped at the next re-index, with a populated test (`session_sdk/converters.py:611-653`, `tests/test_omp.py:662-675`).

[dsh-session-recall](../../systems/dsh-session-recall/) has no capture path either, and handles the derived index failing as a whole. In [DeepSeek Harness](../../systems/deepseek-harness/) one log the index cannot migrate fails every indexed search with `SESSION_QUERY_PERSISTENCE_FAILED`; on that code the plugin scans the source logs instead (`src/tool.ts:645-687`). The scan reads one header line per log through a streaming zstd decoder, filters scope and age before decompressing a body, skips a corrupt line or log and counts it, and stops at a session count or a 20-second budget, telling the model which share of the store it covered (`src/resilient.ts:371-398`, `src/tool.ts:676-678`). Because the transcript is the record and the index only derived from it, the read can always fall back to the record.

[LLMSlim](../../systems/llmslim/) keeps the model off both sides and puts the interpretation a capture model would have done into a deterministic selector. Every writer — the `remember` tool, `POST /v1/memories`, the chat relay and `llmslim import` — inserts the turn verbatim (`llmslim/memory/_core.py:625-670`). Each search lists the whole scope and reserves budget for user turns, links later statements on the same subject by rare shared terms so a correction is shown beside what it corrects, and gathers standing requests and possibly conflicting statements into sections (`llmslim/memory/_turns.py:1-27`, `llmslim/memory/_later.py:1-20`). The cost moves to the read, which scans every turn of the scope on every query. A correction is never written as one, so it reaches the model only when the linking rule finds it.

[Lucid Memory](../../systems/lucid-memory/) captures without a model and then lets an embedding decide what the capture replaces. The Claude Code prompt hook stores every prompt of five characters or more through the CLI, and `Stop` and Codex hooks store replies under an id hashed from session, prompt and text, so a replayed hook is a no-op (`packages/lucid-server/hooks/user-prompt-submit.sh:184`, `packages/lucid-server/src/storage.ts:718-748`). The prompt path runs `store()`, which compares the new text with the nearest memory in the same project and, in a middle band of similarity, overwrites that memory's content in place instead of adding a row (`packages/lucid-server/src/retrieval.ts:1200-1293`). Capture is cheap and deterministic; what survives it depends on a cosine threshold no test exercises. The hook also stores its stdin unparsed, and Claude Code delivers that as a JSON object.

[Fractera](../../systems/web4-node-starter-kit/) copies the session log after every turn and records what it skipped by moving a cursor. A Claude Code Stop and SessionEnd hook appends the person's typed words, Telegram messages, the agent's text and its Telegram replies to a monthly JSONL diary, drops tool calls, slash commands and every line of a `claude -p` session, and calls no model (`lib/agent-kit/memory/record.cjs:39-107`). With memory switched off it still reads the log and advances the per-session byte offset, so turning memory on never copies what was said meanwhile, and forgetting a day relies on the same offset. That offset lives in one file that every ending session reads and rewrites whole with no lock (`lib/agent-kit/memory/record.cjs:73`, `:103-105`).

[CarryMem](../../systems/carrymem/) keeps the model off the write path and puts a rule classifier in the admission seat instead. `classify_and_remember` redacts, types the message with pattern detectors and stores each match in one synchronous SQLite transaction; a message no rule matches is reported as `should_remember: False` and kept nowhere, so there is no raw event for a later pass to enrich (`src/carrymem/core/_memory_crud.py:223-313`). That trades the pattern's availability guarantee for a recall guarantee the classifier's phrasing coverage sets. Model calls arrive only as optional MCP sampling for consolidation and session summaries, borrowed from the client (`src/carrymem/integration/layer2_mcp/server.py:375-416`).

[Czip](../../systems/czip/) captures at the moment the host discards. Its Hermes context engine runs the native compressor, diffs the message list before and after, and appends every removed message to a per-session JSONL and a lossless pack copy under a file lock before the compaction is accepted; when the write or the count check fails it returns the uncompacted context (`hermes_context_engine/czip/__init__.py:297-363`). No model touches the archive, and ranges page the raw JSONL with a hash per field, so the copy a later session reads is the bytes that left the window, which the same project's pack path does not guarantee: it cleans whitespace in every mode.

[Mergen OS](../../systems/mergen-os/) lets the phrase decide the authority. Every chat turn runs four regular expressions for a name, a reply language, a preference and an always-or-never rule, and stamps the candidates `user` only when the message carries an explicit remember phrase in Turkish or English, `model` otherwise (`services/core/contextual-mind/memory-extractor.js:3-15`). With saving on, only the `user` candidates are written, so an inference without the phrase is discarded rather than stored at lower confidence (`index.js:31-34`). Capture is one insert on the turn, and the secret scan runs before it (`context-gateway.js:13-14`).

[Hermes Vault Memory](../../systems/hermes-vault-memory/) captures from the host's own session table rather than from a hook payload, and spends its only judgement on what not to keep. A background export renders each finished Hermes session from `state.db`, opened read-only, into one Markdown note, with no model on the path (`vault_memory/exporter.py:75-110`). Before writing, the scrubber removes blocks other providers inject into user turns, `<memory-context>` recall first among them, *"and could copy one memory system's recall into another"* otherwise (`vault_memory/scrub.py:3-29`). The cost of capturing from the source is that the note stays a projection of it: a session that continues is re-rendered over whatever a person edited.

[Obsidian CLI Memory Bank](../../systems/obsidian-cli-memory-bank-skill/) keeps the model off capture and off consolidation, and pays for it in fixed vocabulary. Claude Code, Antigravity, Codex and Cursor hooks write each edited turn through `obmem record-run`, and a pending same-session save is folded into the earlier note as an update rather than becoming a new one (`scripts/obsidian_memory.py:3217-3279`). `compact-project` distils runs into `Current Memory.md` and topic notes by regex, so the topic a run lands in is decided by `TOPIC_RULES`, a table naming camera formats, colour management and video export (`:157-185`). A run outside that vocabulary is filed under its first tag or `general`. The only model call in the tree is an opt-in reranker on the read side (`:3475-3571`).

[termem](../../systems/termem/) keeps the model out of the memory layer altogether and leaves distillation to the caller. The index is derived from the files five tools already write, re-parsed only when a file's mtime or size changes (`src/index.rs:221-321`). `recall` returns each session with its primer and a state derived on the read: `needs_summary` with no primer, `cached` when the primer's recorded `source_updated` equals the session's `updated_at`, `stale` otherwise (`src/memory.rs:142-146`). Uncached sessions carry a 1,200-character preview and a note telling the agent to have a cheap subagent read and save them (`src/mcp.rs:236-264`). The availability guarantee holds trivially, since nothing is written without an agent; the cost is that recall quality is whatever the last agent chose to distil, and `save_summary` overwrites it with no prior version.

[passbaton](../../systems/passbaton/) keeps the model off capture and then measured what its rules captured. The Stop hook reads the transcript by rule and stores feat/fix commits as learnings and decision-regex hits from the last ten assistant messages; on the author's workspace all 146 regex "decisions" were fragments and none was ever read, so hits are now stored at importance 2 tagged `unverified`, and SessionStart quarantines older ones in place with their original type and importance kept in `metadata.quarantine` (`src/hooks/session-end.ts:1632-1642`, `src/hooks/session-start.ts:78-97`). Directives get a stronger version: each row keeps the prompt text it came from, and every injection re-runs the current extractor on that text, so a rule tightened later applies to every stored row (`src/utils/directive.ts:198-209`). Two gaps show where a rule-only pipeline leaks: the same regex hits merge untagged into `project_context.architecture_decisions`, and no product path removes `unverified`. **A rule extractor needs the same quarantine as a model one, on every store it writes.**

[SuperBrain](../../systems/superbrain/) keeps the model off capture and decides when to spend it by rule. A `PostToolUse` and `UserPromptSubmit` hook appends the prompt, tool name, Bash command and file path, and a scorer raises a marker on a commit, five writes, a directory switch or a pushback phrase (`bin/sb-observe.ts:21-45`, `src/salience.ts:24-64`). A detached `claude -p` distils the delta from a byte cursor only at compaction, session end or a marked stop (`bin/sb-checkpoint.ts:29`). The cost of keeping capture this small is what the distiller cannot see: the agent's replies and tool output never enter the log, and the transcript snapshot taken at each checkpoint is deleted unread (`src/transcriptStore.ts:4-18`).

[Citadel](../../systems/citadel/) keeps the model out of capture and publishes a benchmark run on that basis. `remember` embeds the caller's text and inserts it in one transaction, with no summariser or extractor, and the adapters store raw turns or documents (`crates/citadel-mem/src/engine.rs:3914-3916`). `RESULTS.md` reports LoCoMo at 87.2% over three runs with `gpt-4o-mini` reading and judging, from raw turns plus supplied photo captions and date prefixes, ranked by vector, BM25, recency and a cross-encoder (`crates/citadel-membench/RESULTS.md:22-35`). The per-question reports are gitignored and the runs predate the 3.x line, so the number is recorded rather than recomputable. What a capture model would have done for correction is left to the agent, which links `supersedes` by hand.

[crispy-recall](../../systems/crispy-recall/) keeps a language model off both sides, with a local embedder the only model, and strips tool results before anything is stored. A Stop hook inserts the user and assistant text of the finished transcript, with tool calls, tool output, thinking and `isMeta` boilerplate dropped, so the agent's own `recall` output, which arrives as a tool result, is never re-indexed (`src/recall/transcript-utils.ts:34-71`, `src/recall/message-ingest.ts:301-332`). Insert-or-ignore by message id makes re-ingest idempotent, and the index deliberately outlives the transcripts. The cost is on the other end: no path forgets one session (`src/recall/message-store.ts:287-300`).

[memhole](../../systems/memhole/) has no capture path of its own and runs no language model at write time; a sweep parses five agents' transcript files into verbatim turns and embeds their chunks on the local CPU. Its README puts the claim into numbers: on LongMemEval-S, one 20 KiB `whole` search returns 888 labelled messages out of 896, and the per-question CSV on the v1.13.0 release recomputes the figure exactly. The questions were used during development, and a model graded the answers. Removing the write-time model moved the hard work to deletion. The stored turn is a copy of a file the harness owns, so `rm` rewrites the harness's JSONL line, saved tool output and prompt history, not only the index (`core/remove.ts:174-212`, `:343-373`).


[rememb](../../systems/rememb/) captures every non-read tool call with no model and lets the duplicate check do the filtering. Its `post-tool` hook writes the tool name, working folder and 200 characters each of input and output into an `actions` entry, skipping its own tools and successful reads, greps, globs and listings (`src/rememb/hooks.py:123-140`). A repeated event is dropped as an exact duplicate rather than stored twice (`src/rememb/hooks.py:155-161`). The cost is on the handoff: a Stop payload carrying none of the keys the hook reads produces the same text for every stop in a folder, so only the first is kept and SessionStart leads with the oldest (`src/rememb/hooks.py:143-152`, `:164-212`). The captured output is stored as said, so a fetched page can reach the next session's injected block.

## Implementation checklist

- Assign a stable event ID before acknowledging capture.
- Validate scope, actor, timestamp, and source deterministically.
- Redact private blocks and cap oversized payloads before persistence.
- Make raw events searchable through metadata, exact keys, or FTS.
- Record enrichment state and processor version separately.
- Link every derived record back to the event.
- Keep the enrichment queue idempotent and replayable.
- Define retention for raw evidence independently of derived memory.

## Tests to require

- Capture succeeds with every model provider disabled.
- A crash immediately after acknowledgement does not lose the event.
- Duplicate hooks produce one stable event or an explicit duplicate relation.
- Private and oversized payload policy runs before the durable write.
- Raw recall works while enrichment is pending or failed.
- Replaying enrichment does not duplicate derived memory.
- Deleting an event handles queued and derived artifacts safely.

## Related patterns

- [Evidence before belief](../evidence-before-belief/)
- [Recoverable background work](../recoverable-background-work/)
- [Scope as a first-class key](../scope-as-a-first-class-key/)
- [Hybrid retrieval fusion](../hybrid-retrieval-fusion/)
