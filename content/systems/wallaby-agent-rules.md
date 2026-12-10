---
title: "wallaby-agent-rules"
eyebrow: "Markdown memory files, a checked write CLI with a hash-chained event log, and an approval queue the agent drains itself"
description: "Plain Markdown memory files for coding agents, with a zero-dependency Python CLI that writes checked lines and logs each write to a hash-chained event file."
root: ../..
page_kind: system
source_name: "Dawncoral/wallaby-agent-rules"
source_url: https://github.com/Dawncoral/wallaby-agent-rules
archive_name: "Dawncoral--wallaby-agent-rules"
revision: d72eec05110dfbc23142dca61b29e3ffc57f0264
revision_url: https://github.com/Dawncoral/wallaby-agent-rules/commit/d72eec05110dfbc23142dca61b29e3ffc57f0264
analyzed_at: 2026-12-10
licence: "MIT with the Commons Clause appended in LICENSE: no right to Sell, defined to include fees for hosting, consulting or support; the README says releases before v4.0.1 stay plain MIT; no rider on analysis"
size: "About 12,700 lines of Python: the governance CLI memory_governance.py (4,562), its quickstart (862), the memory MCP server (903), the Skill Forge MCP server (1,261), two weekly check scripts shipped twice (602 and 234), and 3,236 lines of tests and smoke scripts; about 4,300 lines of Markdown prompts, templates and docs"
activity: "58 commits on main from 13 September to 21 November 2026, all by one author account, Dawncoral; the pin is the v1.4.6 tag"
tests: "164 unittest methods in 10 files under extras/memory-governance/tests, plus MCP smoke scripts for the memory server and Skill Forge; one GitHub Actions workflow runs them on Ubuntu, macOS and Windows under Python 3.9 and 3.12"
capabilities: "audit_log"
capability_evidence:
  audit_log: "the governance CLI's event log over the Markdown memory files | extras/memory-governance/memory_governance.py:2895-2925, :3734-3775, :2962-2989, :3006-3028 | record_event appends one JSONL line per changed file to .memory/events.jsonl under a file lock, carrying seq, ts, actor, event, the file's SHA-256 after the write and prev, the first 16 hex digits of the SHA-256 of the line before it; write_entry calls it for every face (log, now, close, propose, promote, reject, confirm, fact, index, capability, map, failure), and splits, map sync, ID takes, contradictions and receipts call it too; events verify reports a broken chain and any logged file whose hash no longer matches. Limits: the actor is whatever --actor, WALLABY_MEMORY_ACTOR or the MCP client name says, defaulting to cli; the chain is unkeyed, so anyone with write access can rewrite it consistently; the event is appended after the write and a failure to append is a warning; with no .memory/ directory the log is off and MCP writes go straight to the files; a hand edit is detected only as a changed hash, and events adopt records it under any actor | extras/memory-governance/tests/test_stream.py:95-107, :118-130, :132-142"
stack_storage: "files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "One dated, sourced Markdown line, written as a dash, a bracketed date, the text and a source, in MEMORY.md for facts and rules, NOW.md for work in flight, LOG.md for what happened, PROPOSALS.md for facts awaiting approval and PROFILE.md for the user's own words; plus INDEX.md, MAP.md and CAPABILITIES.md tables and FAILURES.md entries"
  storage: "Markdown files at the project root, under git; a .memory directory beside them holding events.jsonl, ids.json, receipts.jsonl and JSON files for premises, contradictions and impact rules; Skill Forge keeps a separate failure ledger at ~/.skill-forge/ledger.jsonl"
  retrieval: "None ranked: the entry file tells the agent to read MEMORY.md and NOW.md whole at session start, or for one explicit fact to locate it through INDEX.md and read its section; memory_locate matches every query word as a substring against INDEX.md rows and dated lines in NOW, MEMORY, LOG and PROPOSALS, newest first, under a 1.5 KB budget"
  write: "The agent edits the files by hand per the entry file, or runs the governance CLI write command, whose faces insert one dated line and refuse any edit that changes an existing line; the MCP server's propose, note and now tools call that CLI. Everything is synchronous and uses no model"
  update_delete: "No CLI face removes or rewrites a MEMORY.md line; correction and deletion are hand edits, kept by git and flagged by events verify. close moves a NOW.md line to LOG.md, promote and reject empty a proposal, confirm re-dates a PROFILE.md line, and split moves finished LOG months and MEMORY topics into files with a manifest and a rollback"
  scoping: "One project root per install, passed as --target or --root; no scope key on any line. PROFILE.md export and import copy one user's lines between projects. The Skill Forge ledger is one file per user account across projects"
  integration: "An entry file per tool (AGENTS.md, CLAUDE.md, GEMINI.md, .cursorrules) generated from PROMPT.md; the governance CLI run through the agent's shell; an optional stdio MCP server with ten tools; a Hermes skill packaging the templates and both check scripts"
  background: "None running; doctor, health_check.py and reconcile.py are weekly checks the user or agent starts, and the closeout ritual is an instruction the agent follows when told to wrap up"
  trust: "A conflict rule of files over memory over inference; a trust-building mode in which new MEMORY.md facts are proposed for two weeks, enforced only by the entry file, with the agent running promote on the person's yes and the fact face writing MEMORY.md directly; harvest skips quotes already rejected"
  strengths: "A write command that proves every existing byte survives before it writes; an event log whose chain and per-file hashes make a hand edit or a deleted event visible; a source required on every fact and proposal; redaction of keys, emails and home paths at write time; tests that run on three operating systems"
  risks: "The approval queue is drained by the agent it guards, and the fact face skips it; the rejection record is read only by harvest, so a rejected fact can be proposed again; the event log's actor is self-declared and its chain unkeyed; correction and deletion of a fact have no command and leave only git history"
---

## 1. Executive Summary

wallaby-agent-rules is a set of Markdown memory files for coding agents and a
zero-dependency Python CLI that maintains them. An entry file tells the agent
to read `MEMORY.md` and `NOW.md` at session start, log what happened to
`LOG.md`, and keep `INDEX.md` as a map of the project. The notable part is the
CLI's `write` command. It inserts one dated, sourced line and refuses any edit
that would alter an existing byte. It then appends an event to a hash-chained
log that also catches hand edits. The weak part is the approval story. New
facts wait in `PROPOSALS.md`, but the agent runs `promote` itself on the
person's yes, and a `fact` face writes `MEMORY.md` with no queue at all.

The system is from Wallaby Token, an inference provider. The README's cost
section prices its prefix-cache example against the provider's own rates and
gives the API base URL to switch to (`README.md`, *What this costs to run*).
The README also quotes 96.0% on LongMemEval-S from a blog post. No harness or
result for it is committed to this repository.

**Licence.** The Commons Clause appended to MIT withholds *"the right to Sell
the Software"*, and its definition of Sell includes *"fees for hosting or
consulting/support services related to the Software"* (`LICENSE`). A
consultancy that installs this for a client, or a platform that hosts it, needs
the commercial licence. The licensor also states that the open release is a
subset: `COMMERCIAL.md` reserves *"multi-agent and team memory discipline"* and
*"the advanced governance and audit suites"* for the commercial layer. The
README says releases before v4.0.1 remain plain MIT.

## 2. Mental Model

A memory is a line of Markdown: a dash, a bracketed date, the text, and
`— source: …`. Its meaning comes from the file it sits in. `MEMORY.md` holds
facts, decisions and rules under *Active*, *Standby* and *Dormant*. `NOW.md`
holds work in flight. `LOG.md` is a dated log, newest first. `PROFILE.md`
holds the user's preferences in the user's own words. Nothing is extracted,
embedded or summarised by code; the agent writes every line, by hand or
through the CLI.

**A line becomes a fact in one of three ways.** The agent writes it into
`MEMORY.md` with its file tools, as the entry file instructs. It runs
`write fact`, which requires a source and refuses an exact duplicate
(`extras/memory-governance/memory_governance.py:3594-3603`). Or it runs
`write propose`, which appends the line to `PROPOSALS.md` with a
`(proposed)` suffix (`:3564-3576`). A proposal becomes a fact when
`write promote` moves it into `MEMORY.md` under its original date
(`:3577-3591`).

**Who promotes is the agent.** The governance README states the procedure:
*"the agent runs `write promote --match …` … on a yes"*
(`extras/memory-governance/README.md:402`). The trust-building mode that
routes facts through the queue is an entry-file section, active for two weeks
from install or until the user says *"trust mode off"* (`PROMPT.md:57-59`).
No code reads the install date or the mode.

**A line stops being a fact by being edited out.** No CLI face removes or
rewrites a `MEMORY.md` line. The only removals are a NOW item on `close`, a
proposal on `promote` or `reject`, a PROFILE line re-dated on `confirm`, and
an INDEX row updated in place (`:3531`, `:3557`, `:3589`, `:3624`). Aging is
an instruction: past about 150 dated lines or 8k estimated tokens, the agent
moves facts idle 30 days to `LOG.md` at closeout (`PROMPT.md:69`). A rejected
proposal leaves `Rejected proposal: <text>` in `LOG.md` (`:3592-3593`). The
conflict rule served with every read is that the files outrank what the model
remembers or infers (`extras/memory-mcp/wallaby_memory_mcp.py:80-81`).

```mermaid
%% caption: every path into MEMORY.md is one the agent can take; the event log records the CLI's writes and flags the rest as hash changes, and the rejection record is read only by harvest
flowchart TD
  agent["Agent: entry file,<br/>shell, optional MCP"]
  agent --> face{"Which path"}
  face -->|"write propose or<br/>memory_propose"| queue["PROPOSALS.md<br/>line marked proposed"]
  face -->|"write fact,<br/>CLI only"| mem
  face -->|"file tools,<br/>no CLI"| mem
  queue -->|"write promote, run by<br/>the agent on a yes"| mem["MEMORY.md<br/>dated, sourced line"]
  queue -->|"write reject"| rej["LOG.md line:<br/>Rejected proposal"]
  rej --> harvest["profile harvest<br/>skips that quote"]
  harvest ~~~ readpath
  mem --> readpath["memory_read: MEMORY.md<br/>and NOW.md, whole"]
  queue -->|"labelled not a fact"| locate["memory_locate:<br/>substring match"]
  readpath ~~~ events
  events[".memory/events.jsonl<br/>seq, actor, sha256, prev"]
  face -->|"every CLI write"| events
  events --> verify{"events verify"}
  verify -->|"hash differs"| outside["changed outside<br/>the CLI: report only"]
  verify -->|"chain breaks"| broken["EVENTS BROKEN"]
```

## 3. Architecture

The repository ships four things that share one file layout.

- **The rules pack.** `PROMPT.md` is a prompt the user pastes to an agent; the
  agent then writes the entry file and the memory files from `templates/`.
  `AGENTS.md` and `MEMORY.md` at the root are the v1 starter templates.
- **The weekly checks.** `templates/health_check.py` (602 lines, ten scans:
  stray files, index drift, stale NOW entries, entry-file size, undated facts,
  the MEMORY budget, secrets, commit silence) and `templates/reconcile.py`
  (234 lines, LOG closures against open NOW items). Both are copied into the
  project's `scripts/`, and identical copies ship in
  `skills/agent-memory-rules/scripts/`.
- **The governance CLI**, `extras/memory-governance/memory_governance.py`,
  4,562 lines. `init` creates `.memory/` with `impact.json`, `premises.json`
  and `contradictions.json` (`:251-290`). It adds `write`, `events`, `id`,
  `route`, `verify`, `audit`, `map sync`, `rules sync`, `split`, `profile` and
  `doctor`, which runs everything and the weekly scripts (`:656-705`).
- **Two MCP servers.** `extras/memory-mcp/wallaby_memory_mcp.py` serves the
  same files over stdio with ten tools (`:622-661`). Skill Forge
  (`extras/skill-forge/`) is a separate toolkit for generating and optimising
  skills, with an append-only failure ledger at `~/.skill-forge/ledger.jsonl`.

The MCP server's three write tools shell out to the governance CLI when the
project has `.memory/`, passing the MCP client's name as `--actor`
(`extras/memory-mcp/wallaby_memory_mcp.py:311-325`). Without `.memory/` they
write the file directly and no event is recorded (`:461-465`). Both MCP
servers reload changed code on macOS and Linux (`HotReload`, `:673`).

Concurrency is one writer per machine. `FileLock` creates a lock file
`O_EXCL` and removes one older than 120 seconds as left by a dead run
(`memory_governance.py:132-164`). Every file write is atomic through a temp
file and `os.replace` (`:730-747`).

### Deployment and ergonomics

Nothing runs. The memory is Markdown in the project, the CLI needs only the
Python standard library, and no API key or network is needed to store or read
anything. `quickstart.py demo` runs a fictional project offline. The store is
readable and repairable in any editor, and the README treats hand edits as
normal. The cost of that is the one `events verify` reports: a hand edit is a
changed hash with no event behind it.

## 4. Essential Implementation Paths

**Capture.** The agent writes. Through the CLI, `cmd_write` maps arguments to
a face and calls `write_entry` (`memory_governance.py:3808-3838`).
`write_entry` takes `.memory/write.lock`, builds every edit with `_build`,
takes an ID if the face needs one, runs `Edit.check` on each file, writes them
all, and undoes the ones written if a later one fails (`:3734-3772`). The
event is appended after the lock is released (`:3773-3775`). `write batch`
reads JSON Lines and stops at the first bad line (`:3810-3828`).

**The byte-preservation check.** `Edit` tracks, for each line, its index in
the old file. `check()` rebuilds the old file minus the lines deliberately
removed and compares it with the surviving old lines of the new text, byte for
byte. Any difference raises and nothing is written (`:3283-3327`). The one
allowance is a missing final newline.

**Proposal queue.** `propose` requires a source, refuses text already in
`MEMORY.md` or `PROPOSALS.md`, and appends the line (`:3564-3576`). `promote`
and `reject` need `--match` words that hit exactly one queued line
(`_one_match`, `:3497-3505`). `reject` writes the rejection into `LOG.md`
(`:3577-3593`).

**Retrieval.** There is no ranker. `memory_read` returns `MEMORY.md` and
`NOW.md` whole, the conflict rule, and a status block of at most 600 bytes
that counts waiting proposals without showing them
(`wallaby_memory_mcp.py:214-277`). `memory_locate` splits the query on
whitespace and keeps INDEX rows containing every word. It adds the newest five
dated lines containing every word from NOW, MEMORY, PROPOSALS and LOG and its
volumes, under 1,536 bytes (`:340-439`). It flags `NOW.md` still listing work
that `LOG.md` calls done (`:405-409`).

**Correction and drift.** `reconcile.py` and `doctor` report contradictions
between LOG and NOW. `contradict add | resolve` keeps a JSON list of
old-versus-new statements with an appended history per entry
(`memory_governance.py:594-632`). `premise check` evaluates hand-written
assumptions against file signals and returns nonzero for a failing P0 or P1
(`:520-584`). `route` and `verify` open an impact receipt before a change and
refuse to close it while old terms remain (`:1191-1229`, `:439-508`).

**Preferences.** `profile harvest` scans `LOG.md`, `FAILURES.md` and their
month volumes for quotes attributed to the user, drops short approvals and
replies marked as answering the agent's question, and drops quotes already
proposed, kept or rejected (`:4193-4255`). It writes nothing.
`profile check` lists PROFILE lines past a per-section review age: 60, 90 or
180 days, or never for *Always ask me first* (`:3998-4056`).

**Integration.** `PROMPT.md` generates the entry file. The MCP tool registry
is `TOOLS` (`wallaby_memory_mcp.py:622-661`).

**Tests.** `extras/memory-governance/tests/` and the two smoke scripts; see
section 10.

## 5. Memory Data Model

The data model is a line grammar, `DATED_LINE = ^- \[(\d{4}-\d{2}-\d{2})\]\s+(.*)$`
(`memory_governance.py:3248`), plus file and section placement. A proposal is
a line in `PROPOSALS.md` ending `(proposed)` or `(proposed · from <origin>)`.
A failure is a `### F-NNN · date · kind` block with trigger, observed,
expected, root cause, fix, regression check and `Status: open`
(`:3713-3731`). INDEX, MAP and CAPABILITIES are Markdown tables matched by
header words in English or Chinese (`:716-719`). A capability row has a
free-text state; `route` sorts `active` first and annotates `retired` rows
*"do not build on it"* (`:1048-1055`).

**Identity.** IDs come from one counter per series in `.memory/ids.json`,
starting above the highest number already written in any memory file, so two
agents on one machine never take the same `F-`, `C-` or receipt number
(`take_id`, `:3141-3157`). Ordinary fact lines carry no ID.

**Time.** A line carries one date. It defaults to the local date, honours
`WALLABY_MEMORY_TZ_OFFSET`, and can be set by `--date` (`:3269-3280`).
`promote` keeps the proposal's date, so the promotion date exists only in the
event log (`:3591`). A PROFILE line's date is when the user last confirmed it,
and `confirm` replaces it in place (`:3515-3535`). Nothing separates when a
fact held from when it was written.

**Scope.** One project root per install. No line carries a user, agent or
project key, and the MCP server serves one `--root`.

**Redaction.** Every written text passes `redact`, which replaces `sk-` keys,
Bearer tokens, `token=`-style assignments, email addresses, IPv4 addresses and
`/Users/<name>/` or `/home/<name>/` prefixes (`:3240-3262`). The MCP server
carries its own copy of the rules (`wallaby_memory_mcp.py:83-99`).

## 6. Retrieval Mechanics

Retrieval is the agent reading files. The entry file sets two modes. For
open-ended work the agent reads `MEMORY.md` and `NOW.md` whole, a stable
prefix the README argues is cache-friendly. For one explicit read-only fact,
added at the pin, it locates the owning section through `INDEX.md` or
`memory_locate` and reads only that, at most two reads, and falls back on a
miss, a conflict or a broader question (`PROMPT.md:45`).

`memory_locate` is a conjunction of substrings with no stemming, synonyms or
widening. A query with one word absent from every row returns *Nothing in
INDEX.md matches* and tells the agent not to guess a path
(`wallaby_memory_mcp.py:434-437`). That is the designed behaviour: the
README's first-lookup test asks for *"an honest miss, not a widened search"*.
Over-recall is bounded by the 1.5 KB state budget and five lines per source.
Under-recall is the price of exact substrings.

Proposals reach the agent by one path and not the other. `memory_read` shows
only their count. `memory_locate` returns matching proposal lines beside
facts, under a header saying *"PROPOSALS.md is not a fact yet"*
(`:343-344`, `:380-393`).

## 7. Write Mechanics

Writes happen in the agent's turn, through its file tools or the CLI. The
closeout ritual triages a session's output into MEMORY, LOG, NOW or the bin
when the user says *"wrap up"* (`PROMPT.md:196-226`). No code runs it.

**Deduplication** is exact, case-insensitive text equality on the part before
`— source:`, against `MEMORY.md` for `fact` and against `MEMORY.md` and
`PROPOSALS.md` for `propose` (`memory_governance.py:3570-3572`, `:3600-3602`).
A paraphrase is a new line. **Conflict** is left to the agent and the weekly
checks.

**Rejected values come back through `propose`.** `reject` records the
rejected text in `LOG.md`. `harvest` reads that record and stops nominating
the quote (`:4236-4244`). The `propose` face and the MCP `memory_propose` tool
check only `MEMORY.md` and `PROPOSALS.md` (`:3570`;
`wallaby_memory_mcp.py:449-452`). An agent that proposes a rejected fact again
gets a new queue line. `test_stream.py:300` asserts the duplicate check
against `MEMORY.md`, and no case covers the rejection.

**Malicious input** is not filtered beyond redaction. A line's source is
required but is free text the writer supplies.

### Operational cost

Writes are synchronous file edits with no model call, and a line is readable
by the next read. Nothing rewrites the whole store in the background. Per
session, the open-ended path injects `MEMORY.md` and `NOW.md` whole; the
health check warns past 150 dated lines or about 8,192 estimated tokens,
CJK-weighted (`templates/health_check.py:94-97`, `:316-350`). That prefix
changes only when a fact does, which is the README's case for prompt caching.

## 8. Agent Integration

The integration is the entry file. `PROMPT.md` has an L0 one-click install,
an L1 nine-question interview, an L2 upgrade check and the L3 closeout. The
generated entry file carries the memory protocol, ritual words, red lines and,
optionally, *Code & releases* and *Trust-building mode* sections
(`PROMPT.md:121`). `templates/integrations/` has one card per tool. The
agent's agency is total: it holds file tools over every memory file.

The MCP server is for agents that never load an entry file. Its tools are
`memory_read`, `memory_locate`, `memory_propose`, `memory_note`, `memory_now`,
`memory_check`, `memory_status`, `memory_lookup`, `memory_route` and
`memory_changes` (`wallaby_memory_mcp.py:622-661`). None promotes, rejects or
writes a fact. `memory_changes` takes the files and fingerprints an agent read
and reports which changed since, so an agent can check its view is current
before it delivers (`:586-619`). `--tools` limits the registry (`:864-868`,
`:897`).

Adapting it to another agent is cheap: it is a prompt and files.

## 9. Reliability, Safety, and Trust

**Provenance** is a required `--source` string on `fact` and `propose`, which
the writer chooses. The event log records the writer's declared name:
`--actor`, else `WALLABY_MEMORY_ACTOR`, else `cli`, stripped of characters
outside a small set (`memory_governance.py:2864-2867`). The MCP server passes
the client's `initialize` name. Neither is verified.

**The event log is the strongest mechanism here.** Each line carries `seq`,
the file's SHA-256 after the write and `prev`, a truncated SHA-256 of the
previous line (`:2895-2925`). `events verify` reports a sequence gap, an
edited or removed line, and every logged file whose current hash differs from
its last event (`:2962-2989`). `events adopt` records such a change so the log
matches again, and refuses while the chain is broken (`:3019-3028`). The chain
is unkeyed, so it shows an edit made by a careless tool, not one made by
anyone who recomputes it. It records what was added, not what was removed
from a hand-edited file.

**The approval queue does not bind the agent.** Three paths reach `MEMORY.md`
without a person: `write fact`, the agent's file tools, and `write promote`,
which the documented procedure has the agent run. The MCP surface alone has
no reach, but the MCP server is the optional integration. The trust-building
mode that makes the queue the default is entry-file prose that expires after
two weeks.

**Data loss.** Writes are atomic per file and undone across files on an
`OSError` (`:3759-3769`). `split` keeps a manifest and backups and can roll
back (`:2388-2515`). Git is the history of everything else, and the README
relies on it for aged-out facts.

**Privacy and deletion.** Redaction runs at write time on the CLI and MCP
paths, not on hand edits. `health_check.py` scans tracked files for
credential paths and key patterns (`templates/health_check.py:369-409`). A
fact deleted from `MEMORY.md` survives in git, in `LOG.md` if it was rejected,
and in the event log's 200-character `summary` of the line that added it
(`:2919-2920`).

## 10. Tests, Evals, and Benchmarks

I ran nothing. By reading: 164 unittest methods across ten files, the memory
MCP smoke script (310 lines) and the Skill Forge smoke script (307 lines),
all run by `.github/workflows/quickstart.yml` on three operating systems and
two Python versions.

What is tested and can fail:

- **The event log.** Three writes give `seq` 1 to 3, the declared actors, the
  file hash and the `prev` chain, and `events verify` prints `EVENTS OK`
  (`test_stream.py:95-107`). Removing a middle line makes verify and doctor
  report broken, and `adopt` refuses (`:132-142`). A hand edit appears as
  changed and is adopted under a named actor (`:118-130`).
- **The queue.** Propose, promote and reject, with redaction of a key in the
  queue and the rejection line in `LOG.md` (`:281-300`).
- **Exclusion from a nomination list and a lookup.** `test_harvest.py:70-85`
  proposes one quote, proposes and rejects another, and asserts neither is
  returned by `harvest` while `known == 2`, so the filter fired on a populated
  set. The memory smoke script asserts that a pricing lookup returns the
  pricing row and not the deploy row of the same two-row index
  (`smoke_test.py:60-74`). Neither earns `negative_eval`. Harvest's exclusion
  keeps a rejected quote out of a list the agent turns into proposals, which
  is a write decision rather than a retrieval result. The lookup case is an
  ordinary term-matching recall test, not an assertion that particular
  material stays out of what the agent reads.
- **Byte preservation** across CRLF files and a missing final newline
  (`test_stream.py:379-388`), and published-release upgrades read from old
  tags (`:606-639`).

Missing: no case asserts that `memory_read` leaves proposal text out, no case
covers re-proposing a rejected fact, and nothing tests that a promote cannot
be run without a person. The LongMemEval-S result is a blog claim; no harness,
configuration or output for it is in the tree. No paper is cited.

## 11. For Your Own Build

### Steal

- **Prove the edit preserves every existing byte before writing it.** Track
  each line's origin and compare the surviving old lines with the old file
  minus deliberate removals. It costs forty lines and makes an append command
  safe on files people also edit.
- **Record a hash of the file after each write in the event.** A later check
  then finds edits made outside the tool, and an `adopt` verb turns each into
  an attributed event instead of a permanent alarm.
- **Require a source on every fact and refuse an empty one** at the command
  layer, not in the prompt.
- **Give the agent an honest miss.** A lookup that answers *nothing matches,
  do not guess a path* beats a fuzzy one that returns something.
- **Take IDs above the highest number already written,** so counters survive
  hand-numbered entries.

### Avoid

- **An approve verb on the producer's own CLI.** If the agent runs `promote`
  when it believes the person said yes, the queue records the agent's belief.
  Read the yes from a channel the agent cannot write, or have the person run
  the command.
- **A second write face that skips the queue.** A queue the default path
  routes around is a suggestion.
- **A rejection record that only one reader consults.** Check it on every
  path that can propose or write, or the value returns by the path you did
  not check.
- **A self-declared actor in an audit log.** Label it as declared, or derive
  it from something the writer cannot choose.

### Fit

This suits one developer, or a small team on one machine, who wants project
memory they can read and diff, and is willing to run a weekly check and keep
the closeout habit. It assumes the agent follows instructions, since every
safeguard except the byte check and the event log is prose. Anyone who needs
memory the agent cannot write unreviewed, memory per user or tenant, or recall
over a large corpus should look elsewhere. A commercial installer must read
the Commons Clause first.

## 12. Open Questions

- Is the trust-building queue meant to bind the agent, or to show the person
  what the agent chooses to remember? The README says *"Nothing reaches memory
  without the person's yes"* and the procedure has the agent run `promote`.
- Should `propose` and `fact` read the `Rejected proposal` lines that `harvest`
  already reads?
- Is there a plan to key the event chain or record the removed text of an
  adopted hand edit?
- Does the LongMemEval-S setup in the blog post use these files and this CLI,
  and at which commit?

## Appendix: File Index

- **Storage and schema:** `templates/*.md`, root `MEMORY.md` and `AGENTS.md`,
  `memory_governance.py` (`DATED_LINE`, `PROPOSALS_HEADER`, `DEFAULT_*`,
  `ids.json` and `events.jsonl` paths).
- **Write path:** `memory_governance.py` (`Edit`, `_build`, `write_entry`,
  `cmd_write`, `FileLock`, `redact`).
- **Event log:** `memory_governance.py` (`record_event`, `record_files`,
  `events_status`, `cmd_events`).
- **Retrieval:** `extras/memory-mcp/wallaby_memory_mcp.py` (`t_read`,
  `t_locate`, `state_hits`, `status_block`), `PROMPT.md` (entry-file memory
  protocol).
- **Review and preferences:** `memory_governance.py` (`harvest`,
  `profile_check`, `cmd_contradict`, `premise_rows`),
  `extras/memory-governance/README.md`.
- **Weekly checks:** `templates/health_check.py`, `templates/reconcile.py`.
- **MCP:** `extras/memory-mcp/wallaby_memory_mcp.py` (`TOOLS`, `cli_write`,
  `HotReload`), `extras/skill-forge/mcp/wallaby_skill_forge_mcp.py`.
- **Tests:** `extras/memory-governance/tests/test_stream.py`,
  `test_harvest.py`, `extras/memory-mcp/smoke_test.py`,
  `.github/workflows/quickstart.yml`.

### Recorded searches

Run from the tree root at the pin. Each pattern was first run against a term
it ought to match.

- `git grep -n -E '"memory_[a-z]+": \(' -- extras/memory-mcp/wallaby_memory_mcp.py | wc -l` — 10, the whole registry.
- `git grep -n -E 'promote|reject' -- extras/memory-mcp/wallaby_memory_mcp.py` — one docstring line, `:17`; no tool.
- `git grep -n 'Rejected proposal' -- '*.py'` — the writer at `memory_governance.py:3593`, the two harvest reads at `:4217` and `:4238`, and `test_stream.py:299`; no read in `propose` or `fact`.
- `git grep -n -E '\.remove\(' -- extras/memory-governance/memory_governance.py` — `:3531` confirm, `:3557` close, `:3589` promote and reject, `:3624` index update; none on a `MEMORY.md` fact.
- `git grep -n -i -E 'embedding|vector|sqlite|bm25' -- '*.py'` — no match; control `git grep -c -i -E 'sha256|redact' -- '*.py'` matches 45 lines in `memory_governance.py`.
- `git grep -n -i -E 'valid_from|valid_to|valid_until|expires_at|effective' -- '*.py'` — no match.
- `git grep -n -i -E 'user_id|tenant|namespace' -- '*.py'` — no match.
- `git grep -n -E 'isatty' -- '*.py'` — no match; control `git grep -c -E 'sys\.stdin' -- '*.py'` matches in three files.
- `git grep -l -i 'longmemeval'` — `CHANGELOG.md`, `README.md`, `README.zh-CN.md`; none in code, data or workflow files.
- `git grep -n -i -E 'arxiv|bibtex|citation|doi\.org'` — no match.
- `git ls-files | grep -i -E 'security|notice|contributing'` — no match.

## History

**2026-12-10** — [`d72eec05110dfbc23142dca61b29e3ffc57f0264`](https://github.com/Dawncoral/wallaby-agent-rules/commit/d72eec05110dfbc23142dca61b29e3ffc57f0264) — first report, at the v1.4.6 tag (*Add targeted read-only fast path*, dated 21 November 2026). One mark, `audit_log`; `negative_eval`, `human_review` and `tombstone` withheld for the reasons in [section 10](#10-tests-evals-and-benchmarks), [section 9](#9-reliability-safety-and-trust) and [section 7](#7-write-mechanics). Screened before reading: one root `AGENTS.md` addressed to agents, read as data, and no other auto-run surface. Read with `git grep` and `sed`; nothing installed, built or run.
