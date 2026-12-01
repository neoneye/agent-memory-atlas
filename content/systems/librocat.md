---
title: "librocat"
eyebrow: "A shared library for every agent on a team, where a librarian proposes and the agent that proposed may also approve"
description: "A hosted or self-hosted Markdown knowledge base that coding agents share over MCP, with a weekly review that proposes merges and retirements."
root: ../..
page_kind: system
source_name: "laughinghermit/librocat"
source_url: https://github.com/laughinghermit/librocat
archive_name: "laughinghermit--librocat"
revision: 91b72fa95256a9d9f4c2013ffe27d04e5597aec1
revision_url: https://github.com/laughinghermit/librocat/commit/91b72fa95256a9d9f4c2013ffe27d04e5597aec1
analyzed_at: 2026-12-01
licence: "Apache-2.0 in LICENSE and the package and plugin manifests; the hosted service's code and billing are in the same tree"
size: "18,895 lines of TypeScript in 59 Convex backend files, 2,654 in the core and MCP packages and 15,056 in the Next.js site; the memory is model.ts (2,553), libro.ts (1,524), mcp.ts (822), sources.ts (1,509), reference.ts (237) and core/format.ts (865)"
activity: "21 commits from 27 October to 30 November 2026, all under one name, the first a whole 0.0.0 drop; two tags, v0.0.0 and v0.0.1"
tests: "about 246 unit cases, 59 end-to-end cases that skip without a running stack, and 45 browser cases; CI runs the unit suites, and the end-to-end workflow starts by hand; none run for this reading"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "concepts, bodies, links, revisions, proposals, sources and questions — the library a row belongs to | apps/web/convex/schema.ts:178-284, apps/web/convex/mcp.ts:64-151, apps/web/convex/model.ts:735-740, :1144-1166, apps/web/convex/sources.ts:1473-1488, apps/web/convex/membership.ts:104-123 | every row stores `workspaceId`; both search indexes take it as an equality filter beside the query, and every list, link walk, revision and proposal read leads its index with it; the library is resolved from the OAuth identity, as the `?library=` slug if the user is a member, else the library the person picked for that agent on the consent page, else the default, and a pick that no longer holds stops the agent instead of moving it; a Reader's agent is refused every write | apps/web/tests/dashboard.e2e.test.ts:461-506, apps/web/tests/mcp.e2e.test.ts:587-618. Limits: the unit is the library, so every member's agent reads all of it; `shelf` is a caller's filter over the leading directory of an id, not a boundary; an unpinned agent may name any library its person belongs to"
  negative_eval: "MCP list and search — another library's and another author's concepts absent from populated results | apps/web/tests/dashboard.e2e.test.ts:461-506, :603-663, :670-683, apps/web/tests/mcp.e2e.test.ts:587-618 | `several libraries` writes one concept in each of two libraries and requires each list to equal exactly its own; the teams case requires a search for `team` filtered to one author to equal that author's concept while the other member's concept, which also says team, is in the library, and requires a person whose default library is their own to list only it and to find the team's concept when the slug names the team library; the MCP case reads a concept in the second library and requires the same id to be not found through the plain URL | the same files. Limits: exact-list assertions over two or three rows; every one is in an end-to-end file that skips without `LIBROCAT_E2E_CONVEX_URL` or a token, and the CI workflow runs none of them; no case requires a deprecated or superseded concept to be absent, because search returns them"
stack_storage: "convex"
stack_retrieval: "lexical, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A concept: one Markdown idea of at most 16 KB hosted or 64 KB self-hosted, typed Note or Decision, with title, one-sentence description, tags, status draft, stable or deprecated, superseded_by, sources, a stale_after review date and verified events; beside it, a source, the kept text or file a concept cites"
  storage: "Convex tables, one row per concept with its body, search text, links, facets and full-snapshot revisions in their own tables; attached files in Convex file storage; a self-hosted copy runs the open-source Convex backend in Docker; export is a zip of Open Knowledge Format Markdown"
  retrieval: "Two Convex full-text indexes over stemmed words, the catalog record weighted twice the body, fused by reciprocal rank; the query is expanded through a tag thesaurus; deprecated hits sink below live ones; a question asked before gets the concept that answered it first; kept sources follow the concepts; no embeddings"
  write: "Sixteen MCP tools, ingest and update among them, called by the person's agent; a secret scan refuses credentials; up to three possible duplicates come back with a new concept; a judgment model fills a blank description with one of the concept's own sentences and tags from the library's vocabulary; import of an exported zip"
  update_delete: "ingest with an existing id overwrites the whole record and clears a past retirement; update changes fields; superseded_by retires a concept; delete removes the concept and its revisions and keeps its id and title as retired; a rename rewrites inbound links"
  scoping: "A library (workspace) on every row, resolved from the signed-in user and the agent's consented pick; admin, editor and reader roles; shelves are id prefixes a caller may filter on"
  integration: "Streamable HTTP MCP with OAuth 2.1, one plugin folder for Claude Code, Codex, Cursor, Copilot and others carrying the MCP entry and three skills, a Next.js dashboard, and Docker Compose for self-hosting; no hooks and no automatic injection"
  background: "Cataloging seconds after a write; a weekly review per library that files proposals and runs three model screens; a weekly refetch of cited pages on paid plans; daily retries; a nightly prune of search questions at 90 days"
  trust: "Nothing withholds a concept from a read: deprecated sinks, stale is a flag, draft is a label; verified events record who checked; merge drafts carry a model's probability that they invent nothing; a proposal changes nothing until decide, which the agent holds"
  strengths: "Review dates tied to what a concept cites, so a commit or a changed page raises the concepts that name it; a cataloger that selects and never writes; a dismissal that stays dismissed; a library resolved from identity with a pick that fails closed"
  risks: "The agent that files a proposal can approve it; the ready-reference answer puts a superseded concept back on top; deleting a concept deletes its history; an approved merge overwrites edits made since the draft; a verified mark survives a rewritten body"
---

## 1. Executive Summary

librocat is a team's shared notebook for coding agents: one library of
Markdown concepts that Claude Code, Codex, Cursor and Copilot read and write
over one OAuth MCP server, hosted at librocat.com or run from Docker. Notable:
it treats staleness as a property of what a concept cites. A concept names the
files, pages or attachments it came from, and a commit or a changed page puts
every concept that names them up for review. Weak: the review has no one behind
it. `decide` is an MCP tool, so the agent that proposed a merge can approve it,
and the answer cache can put the concept that merge retired back at the top of
the results.

The design is a library in a literal sense. A **concept** is one idea with a
catalog record, its id is a call number, its leading directory is a shelf, and a
thesaurus controls the tags. **Libro**, the librarian, runs weekly and files
proposals: same-title supersessions, retirements, tag synonyms, review dates,
concepts past their date. Libro writes one thing on its own, the blank fields
of a catalog record, and it fills those by choosing one of the concept's own
sentences and tags already in use (`apps/web/convex/indexation.ts:350-437`).
Agents write everything else.

Nothing extracts memory from a session. A concept exists because an agent
called `ingest`, usually after a person said to remember something, and it
reaches a later session only when an agent calls `search`.

Two marks are present. Five are withheld, each for a stated reason
([section 9](#9-reliability-safety-and-trust)).

**Licence.** Apache-2.0 in `LICENSE`, in the app and MCP package manifests and
in the plugin manifests, with no second file that disagrees. The hosted
service's code, billing included, is in the same tree, and a self-hosted copy is
one flag, `LIBROCAT_SELF_HOST=1`.

## 2. Mental Model

A concept is believed from the moment it is written. `ingest` defaults its
status to `stable` (`apps/web/convex/model.ts:1694`), and no state keeps a
concept out of a search. The lifecycle moves a concept down the results and
attaches flags; it never takes one out short of deletion.

Four things can be true of a live concept, and they are independent:

- **Status**: `draft`, `stable` or `deprecated`, writable by any editor's
  agent. `draft` is a label a filter can ask for; no backend path branches on it.
- **Stale**: the review date `stale_after` has passed. Computed at read time
  and returned as `stale: true`.
- **Superseded**: `superseded_by` names a replacement, which sets `deprecated`
  unless the caller gave a status (`apps/web/convex/model.ts:2090`).
- **Verified**: a list of up to ten `{by, at}` events, appended when someone
  says the concept still holds
  (`packages/core/src/format.ts:591-601`).

The review shelf is a second object. A **proposal** is keyed on its kind,
subject and target and is filed once ever: `fileProposal` returns null when any
row with that key exists, open or decided
(`apps/web/convex/model.ts:2252-2275`). That is how a dismissal stays
dismissed. A stale proposal carries the review date as its target, so a concept
that is verified and falls due again produces a new one.

Approving applies the change as a revision in the proposer's name. Merge
rewrites the target with the draft and supersedes the subject; deprecate and
stale retire; date sets `stale_after`; synonym edits the thesaurus and retags.

```mermaid
%% caption: agents write concepts straight to the library; Libro and agents file proposals that decide applies, and decide is reachable from the same agent; deprecation sinks a concept in search, and the ready-reference step runs after the sink and can lift it back to first
flowchart TD
    A["Agent: ingest, update"] --> C["Concept<br/>stable by default"]
    J["Libro, weekly<br/>rules and judgments"] --> P["Proposal<br/>filed once per key"]
    A2["Agent: propose"] --> P
    S["Cited file or page<br/>changed"] --> P
    P --> D["decide: a person on<br/>the dashboard, or the<br/>same agent over MCP,<br/>told to ask first"]
    D -- "approve" --> X["deprecated or<br/>superseded"]
    D -- "verify" --> C
    C --> R["search: words,<br/>two indexes fused"]
    X --> R
    R --> K["deprecated<br/>sinks to the end"]
    K --> Q["ready reference:<br/>past answer to first,<br/>status not read"]
    Q --> O["Hits to the agent"]
    O -- "first one opened<br/>becomes the answer" --> Q
```

## 3. Architecture

One TypeScript monorepo. The MCP route is a Next.js handler that verifies the
agent's access token and forwards it; every tool is one Convex mutation that
checks the token again, resolves the library and counts what it reads
(`apps/web/src/app/mcp/route.ts:60-106`, `apps/web/convex/mcp.ts:64-218`).
Reads are mutations so that they can be metered. Pure rules live in
`packages/core`: the Open Knowledge Format text, ids, links, weeding, the
thesaurus and the stemmer.

Storage is Convex tables. A concept is a small catalog row plus a body row,
because a Convex transaction reads at most 16 MiB and the metadata paths read
thousands of rows (`apps/web/convex/schema.ts:178-252`). A `facets` table
indexes type, status, tag, author, citation and code path, so a filter or
"which concepts cite this file" is a lookup.

One model is used, for typed judgments: yes or no, or a choice among
candidates, with a probability. Hosted, it is Jev through the Vercel AI
Gateway; self-hosted, the operator picks Jev, an open model on their own server,
or none (`apps/web/convex/ai.ts:1-35`). Search and writes call no model.

### Deployment and ergonomics

Hosted, adoption is a plugin install and a browser sign-in. Self-hosted, it is
`setup.sh` and four containers: the Convex backend, a one-shot deploy, the site
and an optional Convex dashboard. The Convex images are pulled at `latest`
(`self-host/compose.yaml:9`, `:85`). It runs offline with no model key; what
stops is cataloging and the three screens. Nothing needs a key to store or
search. The live store is not hand-editable, and the export zip is plain
Markdown that imports back.

## 4. Essential Implementation Paths

- **Write.** `mcp.ingest` → `model.ingest` → `writeRow`
  (`apps/web/convex/model.ts:1969-2046`, `:1675-1774`): derive or canonicalise
  the id, look up three word neighbours, refuse secrets and oversize bodies,
  normalise tags through the thesaurus, write the row, body, links, revision and
  facets in one transaction, and schedule cataloging if the record is
  incomplete.
- **Cataloging.** `indexation.index`: reserve a credit, ask the model to choose
  a sentence and tags, apply without overwriting a writer
  (`apps/web/convex/indexation.ts:150-330`).
- **Search.** `mcp.searchWords` → `model.search`, then `readyReference` and
  `promote`, then the question log, then kept sources
  (`apps/web/convex/mcp.ts:276-307`, `apps/web/convex/model.ts:1113-1210`).
- **Read.** `mcp.get` counts the retrieval at most once an hour and links it to
  the question the same asker asked in the last ten minutes
  (`apps/web/convex/mcp.ts:326-356`, `apps/web/convex/reference.ts:88-105`).
- **Review.** `libro.reviewOne` → `proposalsFor`, then `pairsScreen`,
  `datesScreen` and `synonymsScreen`
  (`apps/web/convex/libro.ts:98-192`, `:366-385`, `:1246-1256`).
- **Staleness.** `model.changed` for code paths, `sources.applyWatch` for pages
  and `fileCatalog` for attached files, all ending in a `stale` proposal
  (`apps/web/convex/model.ts:2122-2245`,
  `apps/web/convex/sources.ts:665-790`).
- **Decide.** `libro.decideProposal` → `applyProposal`
  (`apps/web/convex/libro.ts:209-266`, `:1424-1476`), reached from the
  dashboard's `decide` and from the MCP `decide`
  (`apps/web/convex/mcp.ts:808-822`).
- **Delete.** `model.deleteConcept`
  (`apps/web/convex/model.ts:1935-1955`).

## 5. Memory Data Model

- `concepts`: id within the library (`cid`), type, title, description, tags,
  status, frontmatter, links, authors, `updatedAt`, `lastAccessedAt`,
  `accessCount`, and the stemmed catalog record.
- `bodies`: the Markdown and the stemmed full text.
- `revisions`: a full snapshot per write with a sequence number, kind, `by`
  (agent, indexer, libro or human), the user and the OAuth client's name.
- `links`: source and destination ids, extracted from Markdown links.
- `sources` and `sourceParts`: the kept text of a document or page in parts of
  about 4,000 characters, a content hash, the original's location, and any
  attached file.
- `proposals`: kind, subject, target, reason, an optional draft, the model's
  `support` score, who filed it, status, `decidedAt` and `decidedBy`.
- `questions`: each search's text, its folded key, its first five results and
  the result opened next; kept 90 days.
- `tombstones`: a retired id with its date, its title and where it moved.

The tag vocabulary is one reserved concept, `thesaurus`, so it has revisions
and exports like any other. Times are record times. `stale_after` says when to
check again, not when a fact was true.

Provenance has two halves. `sources` in the frontmatter says what the concept
came from and is free text the writer supplies. `cataloged` says which fields
the cataloger filled and how, and an entry goes when a writer changes that field
(`packages/core/src/format.ts:198-214`).

## 6. Retrieval Mechanics

Search is words. The query is expanded with thesaurus synonyms and one level of
narrower tags, prepended so that the reader's own words survive the cut to the
last 16 (`packages/core/src/library.ts:218-236`,
`packages/core/src/stem.ts:129-131`). Two Convex indexes rank it, 20 hits each:
the catalog record at weight 2 and the full text at weight 1, fused as weight
over 60 plus rank (`apps/web/convex/model.ts:1136-1178`). Type and status
filter inside the index; tag, shelf and author filter after, with up to 100 more
bodies read when a filter uses the hits up.

Deprecated hits are partitioned to the end
(`packages/core/src/format.ts:528-533`). A superseded hit carries
`superseded_by`, a stale one carries `stale: true`, and neither changes rank.

**The answer cache runs after the demotion and does not read status.** Every
search is logged under its folded words. The first result the same asker opens
within ten minutes becomes its answer, and the next search with those words
moves the most-voted answer to first place, marked `ready_reference`
(`apps/web/convex/reference.ts:88-139`, `apps/web/convex/mcp.ts:287-290`). When
fewer than `limit` live concepts match, the deprecated ones are still in the
list, and the promotion lifts one above its replacement. The vote counts the
last 50 askings, and the log is pruned at 90 days. Because the promoted hit is
first, it is the one opened, which is another vote. The committed cases cover a
live answer only.

Nothing is injected. The server's instructions tell the agent to search before
writing, and the skills say what belongs.

The project measured the choice to drop embeddings. Its architecture page
reports that an agent's first search put the right concept first 75% of the
time by words and 84% with embeddings, and that with retries the top-three rates
were 93% and 95% (`docs/architecture.md:108-122`). The 137 concepts and 69
questions are committed in `apps/web/scripts/search-eval.json`; the rankings
behind the figures are not.

## 7. Write Mechanics

Writes are explicit tool calls. A new concept returns up to three
`possible_duplicates` found by words, and the agent is asked to update one,
delete its own, or propose a merge; nothing forces it to
(`apps/web/convex/model.ts:1225-1242`).

**An `ingest` over an existing id is a replacement that forgets the
retirement.** It sets the status to `stable` when the caller gives none and
passes `supersededBy: null`, so writing to a retired id makes it live with no
warning (`apps/web/convex/model.ts:1694`, `:2016-2030`). The comment beside it
says the reference is meant to go. The returned value has a `reused` note for an
id that was deleted and none for one that was deprecated.

**A check outlives the text it checked.** A write rebuilds five standard keys
and keeps every other frontmatter key, `verified` among them
(`packages/core/src/format.ts:156-190`). `update` with a new body, and `ingest`
over the id, both leave the earlier events in place, so `get_concept` returns a
person's check dated before the sentence it now sits under.

**An approved merge writes the draft over whatever the target has become.** The
proposal stores the draft and no revision of the target, and `applyProposal`
passes the draft to `update` (`apps/web/convex/libro.ts:243-249`). An edit made
between the filing and the approval is replaced. It remains in the target's
revisions. The model's `support` score is computed once, when the draft is
filed.

**A dismissed merge cannot be refiled with a better draft.** The key is kind,
subject and target, so a second `propose` for the same pair answers "the same
proposal is on the shelf" after the first was dismissed
(`apps/web/convex/mcp.ts:798-804`).

Synonyms are reviewed on one path and not the other. Libro's tag pairs wait on
the shelf, and `set_term` lets any editor's agent write the same thesaurus entry
at once, changing how every later search expands.

### Operational cost

A write blocks on one Convex transaction and no model. Convex's search indexes
follow the write; cataloging runs seconds later. The weekly review reads up to
5,000 catalog rows or 4 MB, most recently changed first, and sends at most 20
concept pairs, 20 concepts for dates and 20 tag pairs to the model. Search reads
up to 40 catalog rows and bodies, or 140 with a narrow filter.

## 8. Agent Integration

Sixteen tools, described in the code as a table with behaviour hints
(`packages/mcp/src/tools.ts:269-286`): `search`, `get_concept`, `list`, `graph`,
`ingest`, `update`, `delete`, `files_changed`, `thesaurus`, `set_term`,
`status`, `add_source`, `get_source`, `review_shelf`, `propose`, `decide`.
`delete`, `set_term` and `add_source` carry the destructive hint; `decide` does
not.

One plugin folder holds the MCP entry and three skills, with manifests for
Claude Code, Codex, Cursor, Copilot and the plugins CLI. There are no hooks, so
`files_changed` fires only when an agent remembers to call it after a commit.
The server's instructions say to.

The person's own acts are separated. Emptying or deleting a library, team
roles, billing and disconnecting an agent refuse any token that names an agent
(`apps/web/convex/identity.ts:22-30`), and a committed case requires five of
those refusals. Deciding a proposal is not on that list.

## 9. Reliability, Safety, and Trust

### Review without a reviewer

`decide` approves, dismisses or verifies, and its tool description ends *"never
on your own"*. Nothing enforces that. The end-to-end suite performs the
sequence: one MCP client proposes a merge, reads it off the shelf and approves
it, and the case requires the target rewritten and the subject superseded
(`apps/web/tests/mcp.e2e.test.ts:341-380`).

The record cannot separate the two doors afterwards. An approval writes its
revision in the proposer's name, whoever approved, and the proposal's
`decidedBy` holds the user id alone (`apps/web/convex/libro.ts:216`, `:1451`).
A person's click and their agent's call leave the same row. Verify is the
exception: over MCP it stamps the agent's client name.

### What retirement reaches

Deprecation is read by duplicate search, cataloging, the weekly rules, the
citation index and the demotion sort. It is not read by `get_concept`, `list`
without a status, `graph`, or the ready-reference step. A caller that acts on
the first hit must read `status` itself.

### What delete keeps

`delete` removes the concept, its body, links and every revision, and keeps the
id, title and date (`apps/web/convex/model.ts:1935-1955`). It is an agent tool
with no confirmation and no actor recorded. A derived id skips a retired one; an
explicit id takes it back with a note. The same text under a new id is a new
concept. Links to a deleted concept break and appear in the weeding report.

A hosted library prunes history too: the last 100 revisions of a concept and
2,000, 10,000 or 30,000 in all by plan. A self-hosted one keeps every revision
of every concept it has not deleted (`apps/web/convex/model.ts:209-218`,
`:1839-1869`).

Two writes leave no revision. A rename rewrites the links inside other
concepts' bodies and repoints their `superseded_by` without recording either
(`apps/web/convex/model.ts:2329-2367`), so the linker's history shows the new
text only when something else is written to it.

### Signals that mislead

**Retrieval is counted only by `get_concept`.** A search returns the
description, which the writing skill says should be enough to act on, and
counts nothing. A concept whose description answers the question is proposed
for retirement as never retrieved after 90 days
(`apps/web/convex/libro.ts:146-166`, `apps/web/convex/mcp.ts:334`).

**The kept weeding report can miss a day of writes.** Its key is the revision
and concept counts, and once a library or a concept is at its revision cap an
update inserts one revision and deletes one
(`apps/web/convex/model.ts:713-732`, `:1846-1868`). The key then does not
change. A self-hosted library has no cap.

### Boundaries that hold

The library is resolved from identity. A slug must name a library the user
belongs to, an agent's consented pick that no longer holds is an error, and an
agent never moves by itself (`apps/web/convex/mcp.ts:82-127`). Each MCP call
checks that the grant exists. Ten credential formats are refused in concept
text, drafts and sources, and a question that matches one is not logged
(`packages/core/src/format.ts:32-63`). A file's links are signed and expire in
one to two hours.

When a paid plan ends, what is over the free limits is kept a year and then
deleted, least recently changed first, after two emails
(`apps/web/convex/grace.ts:1-22`, `apps/web/convex/graceTrim.ts:27-102`). Age is
the only criterion: a concept in daily use that nobody edits is among the first
to go. Self-hosting has no plans.

### Marks

- **`scope_enforced`** — present. Every row carries the library and every
  retrieval path filters on it.
- **`negative_eval`** — present, on scope and author, in a suite CI does not
  run.
- **`trust_state`** — withheld. Three statuses exist and none withholds a
  concept from a read: `draft` is never consulted and `deprecated` sorts last.
- **`human_review`** — withheld, because `decide` is on the proposing agent's
  tool surface. The dashboard is a second door.
- **`audit_log`** — withheld. Revisions are close: an actor, a client and a full
  snapshot for each write. A delete by an agent erases them, a hosted plan
  prunes them, and a rename skips the linkers.
- **`tombstone`** — withheld. The `tombstones` table is keyed on the id and
  keeps no value; a dismissed proposal is remembered by its ids and stops Libro
  from asking again, not an agent from writing.
- **`bitemporal`** — withheld. Every time is a record time or a date to check.

## 10. Tests, Evals, and Benchmarks

The unit suites cover the pure parts: format, ids, links, secrets, weeding,
thesaurus, stemming, the review rules, the judgment questions and their
thresholds, billing, limits and file parsing. CI runs them on every push to
`main` with the linters, the build and the plugin check
(`.github/workflows/ci.yml`).

The storage behaviour is in the end-to-end files, which drive a local Convex
backend and a fake model gateway. They are detailed: exact lists per library,
roles, retired ids, revisions per approval, dismissed proposals not refiled, a
model outage that leaves its pairs for the next round, and a watched page whose
change raises one citing concept and leaves the other. Each file's `run` is
`test.skip` without its environment, and the workflow that supplies it is
`workflow_dispatch`. A green CI badge says nothing about them.

Cases to want first: a superseded concept that was once the ready reference,
asserted below its replacement; a merge approved after its target was edited; a
body rewritten after a `verified` event; an agent's approval distinguishable
from a person's; and a concept read only through search, not proposed for
retirement.

The search evaluation is committed with its questions and prints first, top-three
and mean reciprocal rank, plus how often an unanswerable question finds nothing;
no result file is committed. The judgment probe (`apps/web/convex/judgeCases.ts`)
is committed too; `SELF_HOSTING.md` reports 92% for Jev and 39% for one open
model, with no run behind it in the tree. No paper was found.

## 11. For Your Own Build

### Steal

- **Make a concept name what it depends on, and let that thing's change raise
  it.** A path index turns `git diff --name-only` into a list of concepts to
  check, and a refetched page does the same. The review date moves only when
  someone verifies.
- **Let the model select and never write.** A description chosen from the
  concept's own sentences cannot add a fact, and `cataloged` says which fields
  were filled that way until a writer takes them over.
- **Key a proposal so a dismissal is permanent, and put the date in the key when
  the question should come back.** Stale proposals reappear at the next date;
  everything else is asked once.
- **Fail a scope that stopped holding.** An agent whose picked library is gone
  stops with the reason rather than falling back to the default.
- **Log the questions that found nothing.** The gap list is the cheapest signal
  of what nobody wrote down.

### Avoid

- **Do not give the proposer the approve verb** and rely on its description.
  Either take it off the tool surface or require a token the agent does not
  hold.
- **Do not rerank after the status filter.** A learned shortcut that runs last
  must re-check the state the earlier step enforced.
- **Do not carry a verification across a change to what was verified.** Clear
  it, or store the revision it was given for.
- **Do not apply a stored draft without the base it was drafted from.**
- **Do not measure use at one read path** when another answers the question.

### Fit

Fits a small team that wants several vendors' agents to share decisions and
runbooks, will tell its agents to write them, and will look at a review list
once a week. The vocabulary and shelves pay for themselves when people name
things consistently and cost attention when they do not. Self-hosting means
running Convex, which is a database, a function host and an auth issuer at once.

Walk away if memory must accrue without being asked for, if recall must work by
meaning on the first try, if members of one library must not see each other's
notes, or if a compliance reader will ask who approved a change.

## 12. Open Questions

- Whether `ready_reference` is meant to skip concepts that have been superseded.
- Whether a `verified` event is meant to survive a rewritten body.
- Whether an approval made through an agent is meant to be distinguishable from
  one made on the dashboard.
- How often the weekly screens are right on a real library; the thresholds are
  constants and the probe's results are not committed.
- How the hosted deployment differs from the tree, if at all.

## Appendix: File Index

- Schema: `apps/web/convex/schema.ts`
- Storage, search, revisions, proposals' filing: `apps/web/convex/model.ts`
- MCP functions and library resolution: `apps/web/convex/mcp.ts`,
  `apps/web/convex/membership.ts`, `apps/web/convex/agents.ts`,
  `apps/web/convex/identity.ts`
- Tool table and route: `packages/mcp/src/tools.ts`,
  `apps/web/src/app/mcp/route.ts`, `apps/web/src/lib/mcp-backend.ts`
- Librarian: `apps/web/convex/libro.ts`, `apps/web/convex/indexation.ts`,
  `apps/web/convex/fileCatalog.ts`, `apps/web/convex/fetching.ts`,
  `apps/web/convex/crons.ts`
- Answer cache: `apps/web/convex/reference.ts`
- Sources: `apps/web/convex/sources.ts`, `packages/core/src/sources.ts`
- Pure rules: `packages/core/src/format.ts`, `packages/core/src/library.ts`,
  `packages/core/src/stem.ts`
- Plans and retention: `apps/web/convex/grace.ts`,
  `apps/web/convex/graceTrim.ts`, `apps/web/convex/limits.ts`
- Skills: `plugin/skills/librocat-write/SKILL.md`,
  `plugin/skills/knowledge-review/SKILL.md`
- Tests: `apps/web/tests/dashboard.e2e.test.ts`,
  `apps/web/tests/mcp.e2e.test.ts`, `apps/web/tests/libro.e2e.test.ts`,
  `apps/web/tests/reference.e2e.test.ts`
- Evaluation: `apps/web/scripts/search-eval.ts`,
  `apps/web/scripts/search-eval.json`

### Recorded searches

Run from the repository root at the pinned commit with `/usr/bin/git grep`.

- **The answer cache reads no status.**
  `git grep -n -E 'deprecated|superseded' -- apps/web/convex/reference.ts apps/web/tests/reference.test.ts apps/web/tests/reference.e2e.test.ts`
  returns nothing; the control
  `git grep -c -E 'deprecated' -- apps/web/convex/model.ts` counts 7.
- **One writer of revisions, and the deletes.**
  `git grep -n -E 'insert\("revisions"' -- apps/web/convex` returns
  `model.ts:1817`; `git grep -n -F '"revisions"' -- apps/web/convex` lists the
  pruning, concept-delete, library-delete and plan-end readers that delete rows.
- **No backend path branches on draft status.**
  `git grep -n -E '"draft"' -- apps/web/convex packages/core/src packages/mcp/src`
  returns the status list and a proposal's draft type.
- **Retrieval is counted once.**
  `git grep -n -F 'touchAccess(' -- apps/web/convex` returns the definition and
  `mcp.ts:334`.
- **Nothing reads `verified` but its writer.**
  `git grep -n -E '\.verified' -- packages/core/src apps/web/convex/model.ts apps/web/src`
  returns `format.ts:597`, `:599` and `model.ts:2284`.
- **No vector index.**
  `git grep -n -E 'vectorIndex|vectorSearch' -- apps/web/convex` returns
  nothing; the control `git grep -c -F 'searchIndex(' -- apps/web/convex/schema.ts`
  counts 4.
- **`decidedBy` is a user id.** `git grep -n -F 'decidedBy' -- apps/web` returns
  `libro.ts:1451` and the schema.
- **CI runs no end-to-end suite.**
  `git grep -n -F 'pnpm run e2e' -- .github` returns the pull-request template
  and `e2e.yml`, whose only trigger is `workflow_dispatch`.
- **No submodules, no paper.** `.gitmodules` and `CITATION.cff` are absent;
  `git grep -n -i -E 'arxiv|doi\.org|bibtex|@article|@misc' -- . ':!pnpm-lock.yaml'`
  returns nothing.

## History

**2026-12-01** — [`91b72fa95256a9d9f4c2013ffe27d04e5597aec1`](https://github.com/laughinghermit/librocat/commit/91b72fa95256a9d9f4c2013ffe27d04e5597aec1). First reading, read at the user's request, from a full clone at the head of `main` (tag v0.0.1), read only. Screened: three auto-run surfaces (`.claude-plugin/`, `plugin/.claude-plugin/plugin.json` and `plugin/.mcp.json`, which names a remote HTTP server), five dependency surfaces inside the cooldown, no build-time execution, four manifests with floating ranges beside one lockfile; `AGENTS.md` and `CLAUDE.md` read as data. Nothing was installed, built or run. Two marks ([section 9](#9-reliability-safety-and-trust)).
