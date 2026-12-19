---
title: "Taku OS"
eyebrow: "A phone that remembers what it saw, where an entry the user deleted stays deleted when the organizer rewords it"
description: "An Android OS for agents whose memory app captures screens, notifications and chats on-device and organizes them nightly into a graph, board and user card."
root: ../..
page_kind: system
source_name: "Taku-OS/taku-os"
source_url: https://github.com/Taku-OS/taku-os
archive_name: "Taku-OS--taku-os"
revision: 69b1e81ee35c4e24753d72aa401c9191ee8e5a59
revision_url: https://github.com/Taku-OS/taku-os/commit/69b1e81ee35c4e24753d72aa401c9191ee8e5a59
analyzed_at: 2026-12-19
licence: "Apache-2.0 in LICENSE, LICENSES/ and the package manifests, with REUSE annotations; the MIT and internal terms that preceded it kept under docs/license-history"
size: "5,429 lines of Java in 35 files in system/memory/src, 1,004 in the assistant broker's memory classes (MemoryGen, MemoryBridge, MemoryDecisionJson, HarnessContext, TakuChatMemory, MemoryChoice), and 1,406 lines of memory tests, in a 6,458-file repository; the memory is MemoryStore.java (879 lines, about 91 KB), Recall.java (649), ImmediateRecall.java (318), ExplicitMemory.java (279), Privacy.java (171) and Organizer.java (156)"
activity: "1,167 public commits from 18 November to 19 December 2026 under 23 author names, 31 of them under system/memory; the module's own notes describe versions 0.4 to 0.18, the earliest from October, before the public history"
tests: "about 483 `check` assertions in instrumented memory fixtures that run on an Android device or emulator, the saved-entry and recall cases in suites chosen by argument; the acceptance records dated 16 December report the default, explicit and hybrid suites passing on an emulator and commit UI receipts, not suite output; CI runs none of them; LongMemEval and LoCoMo harnesses that run a Python mirror of search are committed with their results; none run for this reading"
capabilities: "tombstone, negative_eval"
capability_evidence:
  tombstone: "board and user-card entries the user deletes — the item name, the habit text, the person, or a person's note | system/memory/src/org/agentos/memory/MemoryStore.java:650-672, :612-620, system/memory/src/org/agentos/memory/Privacy.java:124-155, system/memory/src/org/agentos/memory/Organizer.java:133-140 | a delete appends the deleted value to `suppress_board` or `suppress_profile`; every later board or card version passes through `suppressBoard`/`suppressProfile` before it is saved and again before it is shown or handed to the assistant, which drop an entry equal to a deleted one after dates and filler words are removed, contained in it, or sharing half its character bigrams; the organizer's prompt also lists them under *Deleted by the user; do not restore*; the card read for recall before each reply is the filtered one (ImmediateRecall.java:275); clearing and rebuilding the board and card keeps the list | system/memory/tests/fixture/StoreTests.java:46-59. Limits: at most 60 entries per kind, the oldest dropped first; graph nodes are not covered; a deleted page is blocked only by an exact digest of its source and text for 30 days, and a forgotten saved entry by its message and span, both keyed on the record (MemoryStore.java:790-807, :293, ExplicitMemory.java:86-92, :147-150)"
  negative_eval: "the user card and board handed to the assistant, memory_search, recall before the reply, and reply citations — deleted, private, withdrawn, stale, past and assistant-said material absent from populated results | system/memory/tests/fixture/StoreTests.java:46-59, :120-160, :634-662, :209-234, :380-411, :465-490 | the organizer is made to write back a person the user removed beside one they kept, and the card must hold exactly the kept one; a reworded board item the user removed must stay out; the per-message card must contain due items and not another person's hospital stay, a care event with nothing for the user to do, a past payment or routine notices that lose to a penalty deadline; an ordinary search must not return the assistant's own reply, which a question about what it recommended returns; the agent list must hold the one shared entry beside a private one, a stopped or privately saved entry must not be read, the turn context must be empty after withdrawal and after a general switch is turned back on, and a citation must resolve neither an older quote nor a withdrawn one | the same file. Limits: instrumented cases that need a device or emulator and run in no CI workflow; the saved-entry and recall cases run only when their suite is chosen (:819-830); the card cases call `profileFor`, which shares `renderProfile` with the per-turn card; the board case asserts an empty list; no case asserts that a forgotten captured record stays out of `memory_search` beside a record that remains"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "An evidence record: the new lines of one captured screen or notification from a selected app, or one turn of a conversation with the assistant, with source, title, speaker, first and last seen, revision and an on-device category; a saved entry of up to 500 characters the user chose, with its own grant and revision; above them, versioned graph nodes (person, event, task, preference, item, place, fact) that cite evidence, a nightly board of current matters and a user card of habits and important people"
  storage: "One app-private SQLite database: records with a speaker column, a deduplicated line store, vectors as blobs, append-versioned graph nodes, board and card versions, a key-value table holding the deletion suppressions, an analysis queue, and a saved-entry table with a per-entry grant beside its own vector table, which loses an entry's vector on any change to it"
  retrieval: "Keyword scan over evidence, reduced to a question's content words when it reads as a question; multilingual bekko-embedding-v1-a8m vectors over evidence and nodes on-device; node keyword match; fused by reciprocal rank, then one hop along node relations; optional date window over first-seen time; the assistant's own replies searched when asked or when an on-device classifier reads the query as asking what it said; shared saved entries searched first; up to 50 results; before each assistant turn, the board, a per-message card and up to two saved entries or earlier chat messages of at most 300 characters"
  write: "Accessibility and notification capture, debounced 900 ms, from apps the user selects; only lines new against the last 60 pages of the same title are kept; with an opt-in switch, each chat turn with the assistant that an on-device classifier finds worth keeping; a saved entry only from the memory app's editor or after the user taps a native card quoting their own message; an on-device model classifies captured batches of five; a nightly organizer sends new evidence, never the assistant's replies or saved entries, through the assistant broker to the user's model account and writes graph, board and card"
  update_delete: "The user, or a caller of the open-access provider, edits a record (five prior versions kept) or forgets it; a forget drops the record, its vector, every node version citing it and every board and card version since it was seen, blocks the same page for 30 days, and rewinds the organizer; a deleted board or card entry is suppressed by value; a saved entry is edited, withdrawn or forgotten from the memory app, a confirmed card or a reply's citation, and forgetting clears its text and keeps the row"
  scoping: "One device, one store; the database is private to the app's Android UID; agents read through a signature-protected provider or an open-access provider gated by caller UID and an app-permission centre; a saved entry reaches the model only while its own grant is on; no scope key on a record"
  integration: "Native tools in the on-device assistant: memory_search (limit, date window, assistant replies on request), memory_get, and memory_remember and memory_manage behind a confirmation card; the board, user card and recalled items injected each turn; reply citations that resolve only to the revision the reply was given; proactive reminders to notifications, a home feed and the assistant's event bus; a shell skill that reads and changes memory through content calls"
  background: "Analysis batches every 15 seconds at most; nightly organizing at 23:00 or the next chance after; a 15-minute maintenance job for retention, vectors and indexes; a rebuild right after a deletion or correction"
  trust: "Evidence is labelled untrusted reference data in every prompt; rule-based privacy filters run before saving and before showing, and text in a language they cannot read is treated as sensitive; the assistant's own replies are kept out of the organizer and the card; node status (active, done, cancelled, superseded) is written by the organizer model and filters the agenda, not search; a deletion or withdrawal voids what the assistant was told earlier"
  strengths: "Deletion that reaches every derived layer and discards an organize run that overlapped it; a deleted card entry blocked by wording rather than by row; a per-entry grant checked on every read of saved entries; citations bound to a revision and the current grant; the assistant's replies kept out of what memory organizes; capture that stores only new lines; vectors and model on the phone"
  risks: "The value block covers board and card only, so a graph node can come back from a new capture of the same fact; superseded and cancelled nodes are returned by search; the agent's shell skill can forget and edit records; the memory tests run in no CI workflow, and the saved-entry and recall suites run only when chosen"
---

## 1. Executive Summary

Taku OS is an Android system built around an on-device agent, and its memory is
one app, `org.agentos.memory`, with its own Android UID and a private SQLite
database. It records what the user's selected apps put on screen and in
notifications and, when the user turns it on, what the user says to the
assistant. A small on-device model classifies captured records, and a nightly
organizer, running on the user's own model account through the assistant's
broker, turns new records into a versioned memory graph, a "current work"
board and a short user card.

Beside the capture sits a second, smaller store: entries the user saves on
purpose, from a chat or the memory app, each with its own grant to the model.
Before every assistant turn the board, a per-message card and up to two saved
entries or earlier chat messages are added to the context. The assistant also
has `memory_search` and `memory_get` for the records.

Notable: deletion is designed to reach everything derived from what was
deleted. Forgetting a record drops every graph-node version that cites it and
every board and card version written since it was seen, and an organize run
that started before the deletion discards its result. A board or card entry
the user deletes is kept as a value and filtered out of every later version, so
a reworded restatement stays out too. A saved entry's grant is read on every
query of that table, and a citation in a reply resolves only to the revision
the reply was given.

Weak: that value block stops at the board and the card. A forgotten page is
blocked by an exact digest for 30 days, and nothing blocks a graph node rebuilt
from a new capture of the same fact. Node status is the organizer model's word
and filters the agenda, not search. The agent's own shell skill can forget and
edit records.

Two marks are present. Five are withheld, each for a stated reason
([section 9](#9-reliability-safety-and-trust)).

**Licence.** Apache-2.0 in `LICENSE`, identical to `LICENSES/Apache-2.0.txt`,
with REUSE annotations naming the memory sources and the root and agent-app
manifests agreeing. `NOTICE` records that the project was public under MIT on
10 October 2026, then private under internal terms, and keeps both texts under
`docs/license-history/`. The ONNX Runtime package and the embedding model are
downloaded at build time and pinned by SHA-256 in
`system/memory/vector-dependencies.json`, both MIT.

## 2. Mental Model

A record is evidence, never a belief. It holds what one screen, notification
or chat turn showed, labelled untrusted reference data wherever it reaches a prompt
(`system/assistant/broker/org/agentos/lab/MemoryBridge.java:39`,
`PhoneNativeTools.java:193`, `:213`). The things the assistant treats as knowledge
are derived from records by the organizer: graph nodes, the board and the user
card. Each derived thing points back at the records it came from or was written
after them, and that link is what deletion follows.

- **Record.** Captured once, deduplicated by a digest of source and text
  (`system/memory/src/org/agentos/memory/MemoryStore.java:289-317`). A user
  edit makes a new revision and keeps five old ones (`:747-758`, `:512`). A chat
  turn carries a `speaker` of `user` or `assistant`, set once when it is stored
  (`:350-406`, `:396`).
- **Graph node.** Written by the organizer as a new version per change, never
  overwritten; a version carries `evidence`, the records it cites, and a
  `status` of active, done, cancelled or superseded (`:572-607`).
- **Board and card.** One new version per nightly run, filtered by the privacy
  rules and by the user's deletions before it is saved (`:612-620`).
- **Saved entry.** A row in `explicit_memory` with a body, a revision, a source
  of `taku-chat` or `manual`, and `allowed`, the grant to the model
  (`system/memory/src/org/agentos/memory/ExplicitMemory.java:27-35`). Saved
  entries are not records: the organizer, the graph and the capture search do
  not read them.

Forgetting a record walks those links in one transaction. Node versions citing
it are deleted, and the other records those versions cited go on a redo list so
the next run rebuilds the nodes without it (`MemoryStore.java:772-786`). Board and card versions
at or after the record's first sighting are deleted, the organizer's cursors
rewind to what the surviving versions had read, and `derivedGen` is bumped so a
run in flight cannot save (`:679-697`). The page's digest goes into `forgotten`
for 30 days (`:790-807`).

```mermaid
%% caption: a forget walks from the record to everything derived from it, and a deleted board or card entry is kept as a value that filters every later version, while graph nodes and new captures of the same fact have no such filter; saved entries sit apart, reach the turn only while their own grant is on, and a reply's citation resolves only to the revision it was given
flowchart TD
    CAP["Screen or notification<br/>from a selected app"] --> F1{"digest in<br/>forgotten?"}
    CHAT["Chat turn with Taku<br/>opt-in switch"] --> F1
    F1 -- "yes, within 30 days" --> DROP["not stored"]
    F1 -- "no" --> REC["Record<br/>new lines only"]
    REC -- "captures and<br/>the user's words" --> ORG["Nightly organizer<br/>user's model account"]
    REC -- "speaker assistant" --> TR["searched only<br/>when asked"]
    ORG --> NODE["Graph node versions<br/>cite records"]
    ORG --> BC["Board and card<br/>versions"]
    SUP["Deleted entries<br/>by value, 60 per kind"] --> BC
    CARD["User taps a native card<br/>or saves in the memory app"] --> SAVED["Saved entry<br/>allowed 0 or 1"]
    SAVED -- "allowed = 1" --> CTX["Turn context:<br/>board + card + 2 items"]
    BC --> CTX
    REC -- "user's chat words,<br/>card switch on" --> CTX
    CTX --> AST["Assistant turn<br/>and tools"]
    NODE --> AST
    REC --> AST
    TR --> AST
    AST --> CIT["Reply citation<br/>id + revision"]
    CIT -- "resolved against<br/>current grant" --> SAVED
    DEL["User forgets<br/>a record"] --> X1["drop citing node<br/>versions, redo the rest"]
    DEL --> X2["drop board and card<br/>versions since it was seen"]
    DEL --> X3["bump derivedGen:<br/>run in flight discarded"]
    DEL --> F1
    DE2["User deletes a<br/>board or card entry"] --> SUP
```

## 3. Architecture

The memory is a standalone APK with no INTERNET permission
(`system/memory/AndroidManifest.xml`). It captures through an accessibility
service and a notification listener, keeps everything in `memories.db`, and
computes vectors on the phone with ONNX Runtime and bekko-embedding-v1-a8m, a
multilingual model of 384 dimensions whose tokenizer is ported to Java
(`system/memory/src/org/agentos/memory/Embedder.java`, `Bpe.java`,
`Recall.java:38-75`). When the native libraries are missing, recall falls back
to keywords. Two small fitted classifiers over the same vectors run on the phone:
`MemoryIntents` decides whether a short chat message is worth keeping and
whether a query asks what the assistant said, and `RecallModel` scores items
for recall before a reply (`MemoryIntents.java:20-26`, `RecallModel.java:10`).

Two model paths leave the app, both through other system components. Per-record
classification goes to an on-device model through the assistant's shared AI
client. Nightly organizing writes a job row, asks the assistant's TaskBroker to
run it, and polls for the result for up to eight minutes
(`MemoryStore.java:700-718`); the broker runs the organizer prompts on the
user's own model account with the agent's usual context stripped
(`system/assistant/broker/org/agentos/lab/MemoryGen.java:1-20`, `:153-187`).

Two paths come in from the broker. `TakuChatMemory` watches the assistant's
main chat and sends each user message, and the readable text of each completed
reply, to the provider's `chat` method, which only root may call
(`system/assistant/broker/org/agentos/lab/TakuChatMemory.java`,
`CodexAppServer.java:421`, `:1115`, `MemoryProvider.java:115`). The store keeps
turns only while capture and the separate `takuChats` switch, off by default,
are both on (`MemoryStore.java:326`, `:358`). Before each turn,
`HarnessContext.memoryContext` calls the provider's `context` method with the
user's own words only, never a tool or background prompt
(`system/assistant/broker/org/agentos/lab/HarnessContext.java:132-165`).

Two providers expose the store. `org.agentos.memory` requires a signature
permission, and its organizer, batch, chat, citation and saving methods
require root, which is how the broker reaches them; `context` also admits the
app itself
(`MemoryProvider.java:14-126`).
`org.agentos.memory.open-access` is exported: root, system, the ADB shell and
platform-signed callers pass straight through, and any other app is checked
against the assistant's App Permission Center for `memory.read` or
`memory.write` (`MemoryOpenAccessProvider.java:24-87`).

The notification listener serves a second consumer. Before the memory checks
run, it publishes every app's notification, Taku's own packages excepted, to
the assistant's proactive event bus, whose `notification` source only a user's
binding can receive (`NotificationTap.java:16-49`,
`system/assistant/broker/org/agentos/lab/ProactiveEventSources.java:61`).
Due reminders go to the same bus as `memory_nudge`
(`system/memory/src/org/agentos/memory/ProactiveNotice.java:25-35`).

### Deployment and ergonomics

The module is built with the repository's Soong configuration into a ROM or an
emulator image; `build.sh` downloads and verifies the vector model on the first
build. The 0.5 acceptance record is emulator-only and states that the ONNX
Runtime and model declarations had not been built in an AOSP tree. Nothing here runs off an Android device. A user
turns on capture, picks apps, enables the accessibility service, and separately
turns on analysis, agent access, chat recording and proactive reminders; each has its own
switch, and reads of captured memory by agents stop when `queryEnabled` is off
(`MemoryStore.java:191`). Saved entries need none of these switches, and
turning `queryEnabled` off withdraws every grant (`:230`).

## 4. Essential Implementation Paths

- **Capture.** `ObservationService` and `NotificationTap` → `MemoryStore.ingest`:
  refuse unselected and never-observed apps, check `forgotten` and the digest,
  diff against the last 60 pages of the same title with `Delta`, store new lines,
  queue analysis and a vector (`MemoryStore.java:244-249`, `:289-317`,
  `system/memory/src/org/agentos/memory/Delta.java`).
- **Chat.** `TakuChatMemory` → provider `chat` → `MemoryStore.chat`: refuse when
  a switch is off, when the message is one memory handed to the assistant, when
  it holds a secret, or when the classifier finds a short message not worth
  keeping, and drop the reply to a refused message. Mask card numbers, skip a
  message the user saved on purpose, and store the whole turn with its speaker,
  with no analysis queue (`MemoryStore.java:319-406`,
  `system/memory/src/org/agentos/memory/ChatTurn.java:49-61`).
- **Save on purpose.** The model calls `memory_remember` with a quote from the
  user's message; the broker checks the quote against the live user turn it
  holds and shows a native card with *Save and allow use*, *Save privately* and
  *Cancel*; the tap carries a UI voucher, and only then does the broker call
  `remember` (`system/assistant/broker/org/agentos/lab/MemoryChoice.java:37-91`,
  `NativeBridge.java:1023-1039`, `:1797-1822`, `:1905-1928`).
- **Classify.** `claimBatch` → broker → `completeBatch`: five records, a category,
  an importance and a next step with a confidence; an offer at 0.75 or more
  (`MemoryStore.java:845-879`).
- **Organize.** `Organizer.start` → `graph`, `board`, `profile`, each through
  `generate` and then `applyGraph` or `commitDerived`; `pending` leaves out
  `speaker = 'assistant'`
  (`system/memory/src/org/agentos/memory/Organizer.java:20-131`, `:37-43`,
  `MemoryStore.java:572-607`, `:693-697`).
- **Search.** `MemoryStore.agentQuery` → shared saved entries first, then
  `MemoryStore.search` → `Recall.search` with a `Scope` of date window, reply
  choice and the current turn excluded (`MemoryStore.java:120-157`, `:516-537`,
  `Recall.java:166-173`, `:205-284`).
- **Inject.** `HarnessContext.memoryContext` → provider `context` →
  `ImmediateRecall.context`, which returns the board, the card, recalled items
  and `revokedAt` (`system/memory/src/org/agentos/memory/ImmediateRecall.java:268-317`).
- **Forget.** `forget` → `remove(id, true)` → `purgeNodes`, `invalidateDerived`
  (`MemoryStore.java:764`, `:772-807`, `:679-687`).
- **Correct.** `update` → revision row, new lines, `purgeNodes` with the record
  queued for redo, `invalidateDerived` (`:747-758`).
- **Delete a derived entry.** `deleteBoardItem`, `deleteProfileItem` → `suppress`
  (`:650-672`).
- **Manage a saved entry.** `ExplicitMemory.manage`: `edit`, `use` (the grant)
  or `forget`, each against the current revision, bumping it and marking the
  context revoked (`ExplicitMemory.java:221-252`).

## 5. Memory Data Model

- `memories`: id, source package, page, title, `head` and `fresh` (first line
  and the new lines), `lines` (keys into the line store), `digest`
  (SHA-256 of source and text, unique), `first_seen`, `last_seen`, `revision`,
  `speaker` (empty for captures, `user` or `assistant` for a chat turn), and the
  analysis outcome: category, score, decision, confidence, task id and
  state (`MemoryStore.java:68-70`, `:88-103`).
- `line_store` and `line_pairs`: each distinct line once, and the line pairs
  seen under a page key.
- `revisions`: up to five prior title and body pairs per record.
- `forgotten`: a page digest and the time its block ends.
- `vectors`: one 384-float vector per record.
- `nodes`: node id, version, record time `t`, the JSON body (type, title,
  summary, `when`, `due`, `stake`, `amount`, `status`, people, related nodes,
  evidence refs), and a vector.
- `boards`, `profiles2`: one JSON version per time.
- `kv`: cursors, `derivedGen`, `nextNid`, the redo list, the two suppression
  lists, `revokedAt`, and `chatSkipped`, the last 64 refused chat turns.
- `nudges`: reminders said, kept 30 days.
- `explicit_memory`: id, `operation` (unique; the chat message's digest with
  the quote's offset and length, or `manual:` and a caller's id), `turn_key`,
  `revision`, `body` (null once forgotten), `allowed`, `source`, `created`,
  `modified`. `explicit_captures` holds the chat messages a save claimed
  (`ExplicitMemory.java:27-35`, `:86-92`).
- `explicit_vectors`: one vector per shared entry and revision; a trigger
  deletes it on any update of the entry (`ImmediateRecall.java:33-38`).

Times are record times. A node's `when` and `due` are the dates of the thing it
describes, as text the model wrote, and a node version's `t` is when the
organizer wrote it. A search's `from` and `to` bound `first_seen`, the time a
record was captured, or `created` for a saved entry. Node ids are never reused: the next id is reserved before
any node is deleted (`MemoryStore.java:771`, `:581-584`).

## 6. Retrieval Mechanics

`Recall.search` builds ranked lists: a keyword scan of record title, first line
and new lines, newest first; the records nearest by vector; graph nodes whose
text holds every query word; and the nodes nearest by vector. Each list is
`max(30, limit)` deep. It fuses them as one over 60 plus rank and adds half a
seed's score to each neighbour of the five best nodes, along `related` in both
directions (`Recall.java:259-263`, `:333`). The vector work runs on its own
thread beside the keyword scan. Up to 50 results return to a caller; the
assistant's tool asks for 20 unless it passes a limit (`MemoryStore.java:518-521`,
`system/assistant/broker/org/agentos/lab/PhoneNativeTools.java:465`).

A query that reads as a question is reduced to its content words: Chinese runs
are segmented with ICU's dictionary, English function and question words are
dropped, and every remaining word must match, when at least two remain (`system/memory/src/org/agentos/memory/SearchTerms.java:72-80`,
`:158-182`). The rule's comment records top-1 on the 0.17 phone-style set at
0.89 with it, against 0.88 for vectors alone (`SearchTerms.java:138-147`).

Two parts of the store are read only on request. The assistant's own replies
form separate keyword and vector lists, added when the caller passes
`takuReplies` or when the `MemoryIntents` classifier reads the query as asking
what the assistant said (`Recall.java:248-253`, `:290-297`). A search with
`from` or `to` reads evidence only and skips graph nodes, since node dates are
the organizer's (`Recall.java:220-227`). A search from the assistant's tool
leaves out the current turn's own messages (`:264-271`).

When any saved entry is shared, a search reads those first: entries whose
body holds every content word, then by vector, both under `allowed=1`, and
captured records fill the remaining slots only while `queryEnabled` is on
(`MemoryStore.java:144-155`, `ImmediateRecall.java:128-144`).

Every list is cut at the current time, so a debug build's simulated clock
replays a timeline, and the node list takes each node's latest version at or
before it (`Recall.java:128-131`, `:208`). Search does not read `status`: a node the
organizer marked cancelled or superseded is ranked like an active one and
returned with its status in the item (`MemoryStore.java:560-562`). The agenda,
the due-soon list and the reminder paths take `active` nodes only
(`Recall.java:370`, `:508`, `:629`).

**Recall before the reply.** `ImmediateRecall.context` runs for each user
message of at most 500 characters. It encodes the message, lets `RecallModel`
abstain, and scores shared saved entries and, when the card is allowed, the
user's chat messages from the last seven days not yet on the card
(`ImmediateRecall.java:268-306`, `:95-124`). It keeps at most two items, 300
characters in all, drops one the board already holds or that repeats another,
and prefers a saved entry and a newer correction (`:153-179`). Candidates that
read as instructions, links or sensitive text are skipped (`:89-93`).

The board and the card come with the same call. The board is added while
`queryEnabled` is on; the card while that and the card switch are on
(`ImmediateRecall.java:270-275`, `:181-183`). The card holds the user's habits
chosen for this message, core family, people the message names, people with
dates in the next three days, the next two days' plans from active nodes, tasks
first seen in the last day, and up to three of today's quotes not yet
organized, never from the assistant's replies (`Recall.java:436-494`, `:475`).

## 7. Write Mechanics

Capture blocks no one: the accessibility event is debounced 900 ms and the
write is one transaction. A record is searchable by keyword at once and by
vector when the embed worker finishes. Classification follows within about 20
seconds, at most one batch every 15 seconds and 60 an hour. Graph, board and
card change only at the nightly run, or right after a deletion or correction.

**Only new lines are stored.** A page is compared with the last 60 pages of the
same source and title, and lines held, or line pairs seen before, are
referenced rather than repeated (`MemoryStore.java:296-308`). A page with
nothing new stores nothing.

**A chat turn is stored whole, and the reply is kept from the organizer.** The
user's message is evidence like a page: searched, organized and quoted on the
card. The organizer reads it as "Message the user sent to Taku", so the user's
facts are not credited to the assistant (`Recall.java:102`). The reply is stored
with `speaker = 'assistant'` and left out of `Organizer.pending`, the redo list
and the card's quotes (`Organizer.java:39`, `:74`, `Recall.java:475`). A reply
to a refused message is refused too, since it may repeat what was not to be
kept (`MemoryStore.java:352-357`).

**A saved entry is written once the user has chosen.** The broker keeps the
live user turn itself and refuses a quote that is not in it
(`MemoryChoice.java:14-23`, `:37-53`). The store re-checks the quote, refuses
secrets and hand-offs, keys the save on the message and the quote's position,
and removes the automatic copy of that message if it was recorded
(`ExplicitMemory.java:80-117`). A retry returns the same receipt. The memory
app's editor saves typed text with its own grant checkbox (`MemoryActivity.java:213-257`).

**The organizer writes what the assistant will believe, and it is a model.**
The graph prompt asks it to output a complete new version of a changed node
under the same id and to set `status` (`MemoryGen.java:153-167`).
`applyGraph` keeps only the seven node types and four statuses, drops
`evidence` refs outside the batch, maps new ids, and appends; it does not check
the content against the records (`MemoryStore.java:572-607`). Board and card
runs commit only when `derivedGen` is unchanged (`:693-697`).

**A correction is a delete of what was derived.** `update` keeps the old text as
a revision, drops every node version that cited the record, puts the record on
the redo list, and drops board and card versions since it was first seen
(`MemoryStore.java:747-758`).

### Operational cost

Capture and recall cost no model call. Classification is an on-device model
call per batch of five; chat turns skip it. Organizing is a graph, a board and a card call per batch of new
content on the user's account; the 0.5 acceptance record puts nightly
organizing at about 90,000 to 100,000 tokens per user per night. Recall before
a reply encodes the message on the phone each turn. A deletion schedules a rebuild of the
board and card from the surviving records. Every kept chat turn is a record
with a vector.

## 8. Agent Integration

The assistant holds `memory_search` and `memory_get`, described as user-
authorized evidence and untrusted data (`PhoneNativeTools.java:193-213`), and
receives the board, the card and recalled items in each turn's context.
`memory_search` takes `limit` up to 50, `from` and `to` dates, and
`takuReplies`. Its description also instructs the model: search several times
for counting questions, pass dates for time-bound ones, take the latest record
as the current state when records disagree, and say when memory holds nothing.
After a deletion, correction or withdrawal, a conversation in progress is told
on its next turn that boards, cards, records and quotes it was given before may
be invalid and must not be repeated; the field stays set for 30 days
(`HarnessContext.java:119-129`, `:154-155`).

`memory_remember` and `memory_manage` save, edit, stop or forget a saved entry,
and both go through the native card in every permission mode; read-only mode
refuses them (`PhoneNativeTools.java:187-192`, `:459-462`,
`NativeBridge.java:1023-1026`). `memory_manage` can only narrow a grant: the
card sends `allowUse` false (`MemoryChoice.java:85-86`).

**Citations.** A record reaches a reply's citations only if the final
successful `memory_search` or `memory_get` of that turn returned it marked
eligible, or the turn's context supplied it; each is bound by id and revision
(`system/assistant/broker/org/agentos/lab/MainReplySession.kt:36-56`, `:65-78`,
`:253-268`). A saved entry is eligible while shared; a chat message while the
card switch is on (`ImmediateRecall.java:187-193`). Reading, editing, stopping
or forgetting through a citation takes the refs from the completed reply, never
from the caller, and the store resolves each against the same revision and the
current grant (`NativeBridge.java:425-449`, `ImmediateRecall.java:195-209`). The
thread's stored context keeps only ids and revisions for recalled items and a
hash for the board and card (`HarnessStore.java:59-76`).

Accepting a suggestion or a reminder in the memory UI hands a read-only task to
the agent, which is told to verify the record with `memory_get` or
`memory_search` first (`MemoryBridge.java:84-132`).

The assistant also ships a `taku-open-access` skill for its shell. It reaches
the open-access provider by content call and lists `update` and `forget` among
the memory commands, and `explicitList`, `explicitSave`, `explicitManage` and
`explicitRevokeAll` for saved entries
(`system/assistant/assets/skills/taku-open-access/references/assistant.md:54-55`,
`:149-157`); the provider passes the ADB shell UID straight through
(`MemoryOpenAccessProvider.java:28-32`, `docs/agent-open-access.md:30-34`). The
same calls are the management API for the system's own apps.

## 9. Reliability, Safety, and Trust

### What a deletion reaches

The forget path is the most complete in the module. A committed case forgets a
record and requires board and card versions after it dropped, the organizer
rewound, a rebuild due at once and finished organizer jobs discarded; another
requires node text written from a deleted record to be gone even where another
record also supported the node, that record queued for redo, and node ids not
reused (`system/memory/tests/fixture/StoreTests.java:40-45`, `:61-77`). What
stays outside it is a new capture of the same fact.

### The value block and where it stops

Deleting a board item, a habit, a person or a person's note appends the value to
a list in `kv` (`MemoryStore.java:650-672`). `Privacy.same` compares entries
after removing dates, filler words and punctuation, and treats containment or a
bigram Jaccard of 0.5 as the same entry (`Privacy.java:124-134`). Every board and
card version passes through the list before it is saved and before it is shown,
and the organizer is told the list under *Deleted by the user; do not restore*
(`Organizer.java:133-140`). The card that recall before the reply reads is the
filtered one (`ImmediateRecall.java:275`, `MemoryStore.java:620`). The list
keeps 60 entries per kind and survives a clear and rebuild.

Graph nodes have no such list. A forgotten record's nodes are deleted, and its
page is refused for 30 days by `sha256(source + text)` (`MemoryStore.java:293`,
`:792`). The same fact in a new message, or the same page with one line changed,
is a new record, and the next organize run can write the node again. A chat
turn's digest includes its thread and turn, so a forgotten chat message
repeated in a later turn is a new record (`ChatTurn.java:29-31`, `:44-46`).

### Saved entries: what the grant reaches

Every query of `explicit_memory` that serves the model carries `allowed=1 AND
body IS NOT NULL`: `get`, `list`, the search, recall before the reply, citation
resolution and the vector index (`ExplicitMemory.java:193-219`,
`ImmediateRecall.java:47`, `:59`, `:71`, `:100`, `:200`). Private entries are
read only with `local` set, which only the memory app's activity passes
(`MemoryActivity.java:158`, `:244`). Withdrawing a grant keeps the row, bumps
its revision, deletes its vector, and sets `revokedAt` (`ExplicitMemory.java:221-252`,
`ImmediateRecall.java:36-37`).

Forgetting a saved entry clears its text and keeps the row and its key
(`ExplicitMemory.java:236-239`). A retry of the same save is refused with
`MEMORY_FORGOTTEN`, and the recorder does not store that message again
(`:147-150`, `:39-48`). The key is the message's digest and the quote's
position, so the same words in another message are a new save.

A grant is written by the memory app's editor and by `remember`, which the
provider admits only for root callers (`MemoryProvider.java:108-110`,
`MemoryStore.java:174-183`). The open-access interface can save privately and
edit, stop or forget an entry, and refuses a grant with
`MEMORY_USER_CONFIRMATION_REQUIRED` (`MemoryStore.java:178-179`,
`ExplicitMemory.java:233`). An answer to the native card needs a voucher that
only the signed assistant UI issues (`system/assistant/src/org/agentos/assistant/AssistantRequests.kt:27-29`,
`:80`, `:317-320`).

### Who can change memory

The user, through the memory app. The agent, through the shell skill, and any
platform-signed component, with no review step: `forget`, `update`,
`deleteBoardItem` and `deleteProfileItem` apply at once, and so do the
narrowing saved-entry actions. A third-party app needs a `memory.write` grant
from the App Permission Center, whose default is deny. Only the broker, as
root, can add a chat turn.

### Signals that mislead

**Status is the model's word.** `superseded` and `cancelled` come from the
organizer's JSON and filter only the agenda and reminders. A node the organizer
retired is a search hit all the same.

**"The latest record is the current state" is an instruction, not a rule.**
The tool description tells the model to prefer the latest `seenAt` when records
disagree (`PhoneNativeTools.java:198`); the store ranks both and marks
neither.

**The privacy rules are patterns.** `Privacy` drops another person's
conditions, relationships, money and plans to quit, the user's own diagnoses,
medication and income, and instruction-like text, by Chinese and English
regular expressions, before saving and before showing (`Privacy.java`). Text in
a language those rules cannot read is treated as sensitive and kept off the
card and the agenda, and is stored and searchable like the rest
(`Privacy.java:51-52`, `:78`, `Lang.java:13-14`). The committed cases cover
named phrasings (`StoreTests.java:90-107`).

### Marks

- **`tombstone`** — present. A deleted board or card entry is kept as its value
  and checked on every later write and read of those layers, reworded matches
  included, and on the card that recall before the reply reads. Not graph
  nodes; at most 60 per kind. A forgotten saved entry keeps its key, the
  message and the quote's position; that is a record-keyed marker, which the
  mark does not count.
- **`negative_eval`** — present. Committed cases require a removed person, a
  removed board item, another person's medical events and past items to be
  absent from the card and board the assistant receives, beside kept entries.
  A search case requires the assistant's own reply to be absent from an
  ordinary search and present when the query asks what it recommended
  (`StoreTests.java:642-645`). Saved-entry cases require a private entry absent
  from the agent list beside a shared one, and a withdrawn entry absent from
  recall and citations (`:209-211`, `:406`, `:480`). Instrumented, and in no CI
  workflow.
- **`trust_state`** — withheld. Node status is a lifecycle the organizer writes,
  and search does not filter on it. `speaker = 'assistant'` keeps a record out
  of the organizer, the card and default search, but it names who said it and
  is set once at write (`MemoryStore.java:396`); it is provenance, not a
  status. A saved entry's `allowed` decides whether the model may read it, not
  whether it is true.
- **`bitemporal`** — withheld. Node versions carry the time they were written;
  `when` and `due` are the dates of the thing described, as text. The search
  date window reads capture time, and a saved entry carries `created` and
  `modified` only.
- **`scope_enforced`** — withheld. One store per device, private to the app's
  UID, with no scope key on a record. A saved entry's grant is a per-entry
  consent flag checked on every read of that table, not a key naming a user,
  project, agent or tenant. The boundary is physical.
- **`audit_log`** — withheld. Record revisions keep five versions and are
  deleted with the record; node versions citing a forgotten record are deleted.
  A saved entry keeps only its current body and a revision counter. Nothing
  records who changed what.
- **`human_review`** — withheld. The confirmation card is the step before a
  save, not a state a memory waits in, and the pending card is held in the
  broker's process memory (`NativeBridge.java:210`). Captured records have no
  review; the user edits and deletes after the fact, and the agent's shell
  skill holds the same verbs. A grant is consent to use, not review of content.

## 10. Tests, Evals, and Benchmarks

I read the tree statically at the pinned commit. Nothing was installed, built
or run, and no test was run for this reading.

The memory tests are instrumented fixtures: `build-tests.sh` builds a test APK
that runs against the store on a device or emulator. `StoreTests` covers
deletion and correction reaching nodes, board and card; the value block;
privacy rules in both languages; the agenda; change detection; reminder triggers;
capture rules (source allowlist, never-observed apps, stale generation, digest
dedup, the forgotten block). It also covers retention; languages and content-word search;
chat turns (the switch, refused secrets and hand-offs, short messages, replies
kept out of the organizer and default search, date windows); and the search
cap of 50 (`StoreTests.java:895-896`). `QueueTests`, `OpenAccessQueryTests` and
others cover the analysis queue and the providers. Host tests check the
native-library packaging, the keyword fallback and the language coverage.

Saved entries and recall before the reply have suites of their own, chosen by
argument, which the default run does not call (`StoreTests.java:17-24`,
`:819-830`). `explicit` covers quotes, retries, private reads refused, stop,
bulk withdrawal and forgotten spans (`:185-343`); `immediate` covers what
recall selects, withdrawal and citations (`:361-491`).

CI runs the repository's Node checks, Python patch tests, the agent app's
build checks and host tests for the proactive event bus
(`.github/workflows/ci.yml`); no step builds or runs the memory tests. The
acceptance record for saved entries reports the default suite passing 496
checks, `explicit` 87 and the vector-enabled `hybrid` 13 on an emulator, and
the default suite failing at `query escaping` against the vector-enabled APK
(`docs/reviews/taku-memory-explicit-2026-12-16/README.md:39-47`). It commits
the UI receipts of three chat choices, not the suites' output. The citation
record reports four emulator sessions; forget there is covered by store tests
only (`docs/reviews/taku-memory-citations-2026-12-16/README.md:28`).

**Benchmarks are committed with their harness and per-question results**
(`docs/reviews/taku-memory-0.18.0-2026-11-27/`). On LongMemEval_S, all 500
questions, the final configuration scored 469/500 (93.8%) against 86.0% for
0.17. The record calls this optimistic: the guidance that raised it was written
from failures on the same 500 questions, and a third round of rules that scored
92.8% was reverted (`README.md:98-114`). On LoCoMo's 1,540 questions in
categories 1 to 4, untuned, the same setup scored 88.3% with the Mem0 paper's
judge prompt and 93.2% with Mem0's 2026 judge. Sonnet 5.5 given each chat's
whole history scored 93.8% and 96.1% (`README.md:175-219`).

What those runs exercised is narrower than the module. Search ran in a Python
mirror of `Recall.search` that reads its word lists from the Java sources, not
on a device. No organizer ran, so no graph node, board or card was involved.
Sonnet 5.5 was both reader and judge, with no temperature set
(`README.md:71-86`, `:257-259`). They measure the record store and the tool
guidance on chat transcripts, from before saved entries and recall before the
reply existed.

Cases to want first: a forgotten fact re-captured from a new message, asserted
absent from the graph after the next run; a superseded node asserted below or
out of `memory_search`; and a forgotten captured record asserted absent from
search beside a record that remains.

No paper was found.

## 11. For Your Own Build

### Steal

- **Make deletion follow derivation.** Store which records each derived item
  cites, drop every version that cites a deleted record, and send its other
  sources back through the builder.
- **Fence background runs with a generation number.** A delete bumps it, and a
  run that read the old generation throws instead of saving.
- **Tell the agent what it must stop repeating.** A dated note in context that
  memory it was given may be void costs a sentence and covers what left the
  store.
- **Block a deleted value by wording, not by row.** A model that rewrites the
  card nightly will reword what the user removed; compare after stripping dates
  and filler.
- **Bind a citation to a revision and re-check the grant on use.** Take the
  refs from the finished reply, not the caller, so an edit or withdrawal makes
  an old citation resolve to nothing rather than to the new text.
- **Keep the assistant's own words out of what memory builds.** Store its
  replies for "what did you tell me", exclude them from the organizer and the
  card, and drop a reply whose message was refused.
- **Store only new lines.** Screens repeat; a line store keyed on content keeps
  capture cheap without losing a page.

### Avoid

- **Do not stop the value block at the layers the user can see.** The graph the
  card is built from can carry the same fact back.
- **Do not let a lifecycle field written by the model decide only some reads.**
  Either search filters `superseded`, or the status is advisory everywhere.
- **Do not give the agent's shell the user's delete verbs** without recording
  which of them acted.
- **Do not keep the evidence of a passing suite only in a README.** A memory
  module this careful about deletion should fail a build when deletion
  regresses, and a suite nothing runs drifts from the code it describes.

### Fit

Fits a phone-first assistant that should know what the user saw, agreed to and
told it, where the person is the only user and the device is the
boundary, and where a nightly model pass on the user's own account is
acceptable. The deletion machinery is the part worth copying into any design.

Walk away if memory must be shared across people or devices, if capture of
other apps' screens is unacceptable, if the store must be correctable by
someone who can show who changed it, or if you need the system off Android: the
memory is an APK that depends on the assistant, broker and on-device model of
the same OS.

## 12. Open Questions

- Whether graph nodes are meant to honour the board and card suppression list.
- Whether `memory_search` is meant to return cancelled and superseded nodes.
- Whether the shell skill's `forget`, `update` and `explicitManage` are meant
  for the agent or only for developers at the ADB shell.
- Whether the `explicit` and `immediate` suites are meant to join the default
  run.
- How the module behaves on a physical phone over weeks; the acceptance records
  are emulator and cloud-machine runs, and the benchmark runs used a search
  mirror.

## Appendix: File Index

- Store, capture, chat turns, deletion, suppression: `system/memory/src/org/agentos/memory/MemoryStore.java`,
  `system/memory/src/org/agentos/memory/ChatTurn.java`
- Saved entries and their grant: `system/memory/src/org/agentos/memory/ExplicitMemory.java`
- Recall before the reply and citations: `system/memory/src/org/agentos/memory/ImmediateRecall.java`,
  `system/memory/src/org/agentos/memory/RecallModel.java`
- Recall, agenda, card selection: `system/memory/src/org/agentos/memory/Recall.java`,
  `system/memory/src/org/agentos/memory/SearchTerms.java`,
  `system/memory/src/org/agentos/memory/MemoryIntents.java`
- Privacy rules and value matching: `system/memory/src/org/agentos/memory/Privacy.java`,
  `system/memory/src/org/agentos/memory/Lang.java`
- Embedding: `system/memory/src/org/agentos/memory/Embedder.java`,
  `system/memory/src/org/agentos/memory/Bpe.java`,
  `system/memory/vector-dependencies.json`
- Nightly organizer: `system/memory/src/org/agentos/memory/Organizer.java`,
  `system/memory/src/org/agentos/memory/MemoryMaintenance.java`
- Line diff: `system/memory/src/org/agentos/memory/Delta.java`
- Providers and the memory app: `system/memory/src/org/agentos/memory/MemoryProvider.java`,
  `system/memory/src/org/agentos/memory/MemoryOpenAccessProvider.java`,
  `system/memory/src/org/agentos/memory/MemoryActivity.java`
- Capture and events: `system/memory/src/org/agentos/memory/ObservationService.java`,
  `system/memory/src/org/agentos/memory/NotificationTap.java`,
  `system/memory/src/org/agentos/memory/ProactiveNotice.java`,
  `system/memory/src/org/agentos/memory/EventSourceClient.java`
- Broker side: `system/assistant/broker/org/agentos/lab/MemoryGen.java`,
  `system/assistant/broker/org/agentos/lab/MemoryBridge.java`,
  `system/assistant/broker/org/agentos/lab/HarnessContext.java`,
  `system/assistant/broker/org/agentos/lab/HarnessStore.java`,
  `system/assistant/broker/org/agentos/lab/PhoneNativeTools.java`,
  `system/assistant/broker/org/agentos/lab/TakuChatMemory.java`,
  `system/assistant/broker/org/agentos/lab/MemoryChoice.java`,
  `system/assistant/broker/org/agentos/lab/NativeBridge.java`,
  `system/assistant/broker/org/agentos/lab/MainReplySession.kt`
- Confirmation vouchers: `system/assistant/src/org/agentos/assistant/AssistantRequests.kt`
- Shell skill: `system/assistant/assets/skills/taku-open-access/references/assistant.md`
- Tests: `system/memory/tests/fixture/StoreTests.java`,
  `system/memory/tests/fixture/QueueTests.java`,
  `system/memory/tests/fixture/OpenAccessQueryTests.java`,
  `system/memory/tests/host/`
- Acceptance records and benchmarks: `docs/reviews/taku-memory-*`
- Notes: `system/memory/README.en.md`

### Recorded searches

Run from the repository root at the pinned commit with `/usr/bin/git grep`.

- **Graph nodes are not passed through the suppression list.**
  `git grep -n -E 'suppress(Board|Profile)?\(' -- system/memory/src` returns
  the two `suppress*` filters in `Privacy.java`, `suppress` in `MemoryStore.java`
  with its callers in `boardView`, `saveBoard`, `saveProfile`, `profile`,
  `agentProfileAt` and the two delete methods; `applyGraph` is not among them.
- **Search reads no node status.**
  `git grep -n -F 'status' -- system/memory/src/org/agentos/memory/Recall.java`
  returns the render at `Recall.java:136` and the agenda, due-soon, change and
  newly-added paths at `:364`, `:370`, `:508`, `:545`, `:562` and `:629`;
  none is in `search` (`:205-284`).
- **The speaker is written once.**
  `git grep -n -F 'speaker' -- system/memory/src` returns reads, the column
  migration at `MemoryStore.java:88-90`, and one write, the insert in
  `recordChat` at `:396`. The control
  `git grep -n -i -E 'UPDATE memories SET|update\("memories"' -- system/memory/src`
  returns the head backfill at `:107`, the edit at `:751` and the analysis and
  task updates at `:814`, `:820` and `:822`, none of which sets `speaker`.
- **The organizer reads no assistant reply and no saved entry.**
  `git grep -n -E 'pending\(s,|redoItems\(s' -- system/memory/src/org/agentos/memory/Organizer.java`
  returns the graph, board and card inputs at `Organizer.java:52`, `:54`, `:102` and `:121`;
  both functions select from `memories` with `speaker<>'assistant'` (`:39`, `:74`).
  `git grep -n -i -F 'explicit' -- system/memory/src/org/agentos/memory/Organizer.java system/memory/src/org/agentos/memory/Recall.java system/memory/src/org/agentos/memory/Proactive.java system/memory/src/org/agentos/memory/MemoryMaintenance.java`
  returns comments only (`Recall.java:191`, `:403`, `Proactive.java:136`, `:173`, `:176`).
- **Every model-facing read of a saved entry checks the grant.**
  `git grep -n -E 'explicit_memory|explicit_vectors|" FROM " \+ TABLE' -- system`
  returns the schema, `exists` (`ExplicitMemory.java:52`), the save lookup by
  operation (`:147`), `get` and `list` (`:194`, `:213`, `allowed=1` unless
  local), `revokeAll` (`:258`), the indexer (`ImmediateRecall.java:47`, `:59`,
  `:71`), recall (`:98-100`) and citation resolution (`:200`), and a device
  check script and two test lines. `git grep -n -E 'explicitPage\(|explicitAction\(' -- system/memory/src`
  shows `local` set to true only in `MemoryActivity.java:166`, `:199` and `:244`.
- **Only two writes can turn a grant on.**
  `git grep -n -E 'put\("allowed"|SET allowed' -- system/memory/src` returns
  the insert at `ExplicitMemory.java:172`, `use` at `:234`, and three writes of
  false at `:238`, `:258` and `:274`.
- **Nothing records who changed a record.**
  `git grep -n -i -E 'audit|changed_by|actor' -- system/memory/src` returns
  nothing; the control `git grep -n -F 'auditSnapshot' -- system/assistant/broker`
  returns the broker's redacted record of what a turn's context held
  (`HarnessStore.java:59`, `HarnessContext.java:191`), which records delivery,
  not change.
- **No case asserts a forgotten captured record absent from search beside one that remains.**
  `git grep -n -F 'forget(' -- system/memory/tests` returns
  `QueueTests.java:30`, a queue case with no search in its file, and
  `StoreTests.java:40`, `:68`, `:603`, `:627`, `:665` and `:870`; `:627` follows
  a search that found the record, and `:870` is followed by a search asserting
  an empty result from an empty store.
- **CI runs no memory test.**
  `git grep -n -i -E 'memory|build-tests|instrument' -- .github/workflows`
  returns nothing; the control `git grep -c -F 'run:' -- .github/workflows/ci.yml`
  counts its 38 steps.
- **The open-access provider lets the shell UID through.**
  `git grep -n -F 'SHELL_UID' -- system/memory/src` returns
  `MemoryOpenAccessProvider.java:29`.
- **No paper.** `CITATION.cff` is absent;
  `git grep -n -i -E 'arxiv|doi\.org|bibtex|@article|@misc' -- . ':!*.json'`
  returns one hit, `docs/archive/proactivity-events-2026-10-24.md:324`, a DOI
  for an outside paper on mixed-initiative interfaces cited in a design note.

## History

**2026-12-19** — [`69b1e81ee35c4e24753d72aa401c9191ee8e5a59`](https://github.com/Taku-OS/taku-os/commit/69b1e81ee35c4e24753d72aa401c9191ee8e5a59), 645 commits on. Merge `7737b063` added saved entries with a per-entry grant, and `1f60cd1d` recall before the first reply with citations bound to a revision ([section 8](#8-agent-integration), [section 9](#9-reliability-safety-and-trust)). Both marks hold; `tombstone` reaches the new per-turn card, and `negative_eval` gains saved-entry and citation cases. The grant was weighed against `scope_enforced` and `human_review` and fails both. Corrected: the search-cap case asserting 20 against a cap of 50 was fixed in `4394ca0c`, so that criticism is removed; the test field said runs stopped at 0.15.1, and the 16 December records report emulator runs; the reply lane uses an on-device classifier, not per-language patterns; every line anchor. Screened: hook, `postinstall`, floating ranges and `AGENTS.md` unchanged; eight dependency surfaces inside the cooldown. Read only; nothing installed, built or run.

**2026-12-13** — [`a53742f8b624f72a8a830ed13bbbf2215771a0c3`](https://github.com/Taku-OS/taku-os/commit/a53742f8b624f72a8a830ed13bbbf2215771a0c3), 294 commits on. Memory moved from 0.16 to 0.18: bekko-embedding-v1-a8m (384 dimensions, multilingual) replaced bge-small-zh; an opt-in recorder stores chat turns, with the assistant's replies kept out of the organizer, card and default search ([section 7](#7-write-mechanics)); search takes date windows and up to 50 results. LongMemEval and LoCoMo harnesses and results are committed ([section 10](#10-tests-evals-and-benchmarks)). Corrected: the embedder, the 20-result cap, the 512-float vector, every line anchor. Both marks hold; `negative_eval` gains a search case. Withheld marks re-checked both ways; `speaker` is provenance, not `trust_state`. Screened: a committed `.githooks/pre-push` (`e21b9e176529a23d30d40a1267ea8feb12969840`, 8 December 2026) is new; the `postinstall` and floating ranges are unchanged; `AGENTS.md` read as data. Read only; nothing installed, built or run.

**2026-12-03** — [`1b2fdbf002d5f2f43157cec102f2d5926b09ff59`](https://github.com/Taku-OS/taku-os/commit/1b2fdbf002d5f2f43157cec102f2d5926b09ff59). First reading, read at the user's request, from a shallow clone at the head of `main`. Screened: no auto-run surface; nine dependency surfaces dated inside the cooldown, which a shallow clone reports for every file; one `postinstall` in `system/agent-app/package.json`; one manifest with 21 floating ranges beside a lockfile; `AGENTS.md` read as data. Nothing was installed, built or run, and no test was run. Two marks ([section 9](#9-reliability-safety-and-trust)).
