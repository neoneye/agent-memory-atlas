---
title: Memory as an Editing Surface
eyebrow: Pattern · Control
description: Treat the memory store as a document a person edits, not a database a person is shown.
root: ../..
page_kind: pattern
stance: reporting
---

## Intent

Make the memory a user can *change* the same object the model reads. Not a
viewer, not an export, not a support ticket — an editor whose writes are
authoritative.

## The problem

Every automatic memory system is wrong sometimes. Extraction misreads a joke as a
preference, a summary drops the thing that mattered, a consolidation pass merges
two people into one. The corpus in this atlas shows this is not rare, and shows
something sharper: **most systems have no path from a user noticing to the store
changing.** Correction, where it exists, means telling the model in conversation
and hoping the next extraction pass agrees.

The usual response is a memory dashboard. A dashboard that only displays is worse
than none, because it shows the user a wrong fact they cannot fix and teaches
them the memory is not theirs.

There is a second, less obvious cost. A system whose memory cannot be edited must
be *right*, so it accumulates machinery — trust scores, confidence thresholds,
verification passes — to approximate a judgement a person could have made in one
click.

## The pattern

Give the store an editor, and make every verb the automatic path has available to
a person too:

```mermaid
%% caption: the automatic path and the editor write to the same rows, so a person can edit, delete, pin, merge, regenerate or suppress what extraction produced
flowchart TB
    A["automatic path<br/>extract / summarise / score"] --> S[("the store")]
    S --> P[prompt]
    S --> E["editor over the same rows"]
    E -->|edit text| S
    E -->|delete| S
    E -->|pin / protect| S
    E -->|merge| S
    E -->|"regenerate, then accept or reject"| S
    E -->|suppress without deleting| S
```

Five verbs distinguish an editor from a viewer:

1. **Edit the text** in place — the stored value, not a note attached to it.
2. **Delete**, and have the deletion hold against the next automatic pass.
3. **Pin**, so a unit is exempt from eviction, decay, or budget pressure.
4. **Merge**, because the automatic path over-splits.
5. **Regenerate with a preview** — run the model again on one unit and accept or
   reject the result *before* it replaces anything.

The fifth is what separates a good editor from a dangerous one, and it
generalises: any lossy rewrite a system performs automatically is safer as a
previewed action a person triggers.

A sixth verb is worth having where it fits: **suppress without deleting**, a
third state between present and gone, for material you want kept and not
surfaced.

## Why it works

- It is the cheapest correction mechanism that exists. One click beats a trust
  state machine at fixing one wrong fact, and needs no model.
- It puts the authority where the knowledge is. The user knows whether the fact
  is right; the extractor is guessing.
- It changes what the automatic path has to achieve. Recall can be aggressive if
  a person can prune, so the write path does not have to be conservative.
- It makes the store legible, which is how users come to trust it — and trust is
  why they tolerate an imperfect memory rather than switching.

## Tradeoffs

It does not scale past what a person will maintain. This is the pattern's real
boundary, and it is why systems that must *learn* cannot rely on it alone.

**An edit with no history is a new failure mode.** Overwriting in place loses what
was there, and a deletion with no record can be re-derived by the next extraction
pass from the same source material — so the editor appears to work and quietly
does not. Pair it with the
[rejected-value tombstone](../rejected-value-tombstone/) or an
[append-only audit](../append-only-memory-audit/); an editor over a store with
neither is a correction that does not hold.

Editing is a write path, and it needs the same scope checks as any other. A
shared memory with an unauthenticated editor is worse than no editor.

## In the analyzed systems

### Read these first

- [SillyTavern](../../systems/sillytavern/) — the editor is the only write path, so the memory is exactly what the person decided.
- [Binder](../../systems/binder/) — the person's edit becomes the same typed transaction the agent's tool writes.
- [Luna](../../systems/luna-local-agent/) — the page's delete is the model's forget, every edit is logged, and restore is blind to what replaced the row.
- [remindb](../../systems/remindb/) — two editing surfaces, and the agent's loses at every session start.
- [COF](../../systems/cof/) — the editor sits in front of the write rather than after it.

### Every instance

[Meat Map](../../systems/meatmap/) gives a handoff author three choices. A plain link follows a document id. A link to an exact edition requires that copy to exist. An input pin also lets the checker ask whether the basis of a downstream decision changed. The CLI refuses to pin an unresolved document while allowing inspection with a warning.

**[SillyTavern](../../systems/sillytavern/)** is the extreme case: the editor is
the *only* write path. Nothing extracts, so there is no automatic path to
correct — a person authors entries, keys and activation settings directly. It
carries no rubric mechanism in this atlas, and that is the design rather than a
gap: hand-authoring means the memory is exactly what the person decided.

**[RisuAI](../../systems/risuai/)**'s HypaV3 modal is the most complete editor
over *machine-written* memory on this page, and carries all five verbs: edit text,
delete-from-here, merge with a union of source ids, pin via `isImportant`, and
bulk re-summarise **with the result previewed before it is accepted**. That last
one is the same operation its 2023 generation performed silently on a threshold,
which makes a clear before-and-after of this pattern.

**[Soul of Waifu](../../systems/soul-of-waifu/)** is the cautionary version. Its
`SoulMemoryViewer` carries two of the five verbs: a person can edit the index,
the profile, any topic and any diary in place, and delete a topic or diary file.
Neither holds against the automatic path. A deleted topic can come back with the
next `create` action that names it, an edit to the index survives only if the
next full rewrite carries it forward, and neither reaches the log that records
every automatic mutation.

Restore is the verb that went missing, and it shows both ways the gap can close.
At `3d032badc07335012ae6917e29ea16b8203252f5` the API was right —
`restore_backup` took a backup of the current state before overwriting, so a
restore was itself undoable — and nothing in the application called it, alongside
`list_backups`, `list_topic_files` and `get_memory_stats`. At
`747048b3b3ad7d321a667630018f7ffc04eb5f6d` all four functions are deleted and the
backups they would have read are written as before, five each of the index and
the user profile. The store gained a copy and lost its only reader. This pattern
is a product property rather than an architectural one: unreachable correctness
is not correctness, and deleting the unreachable half leaves the cost in place.

**[Skales](../../systems/skales/)**'s v7 snapshot, withdrawn from its repository
in September 2026, shows partial adoption, which is worse than none. Two of its
three stores delete correctly from the memory page; the third answers a delete
request by telling the user to "ask in chat", and no such verb exists, while a
chat phrase such as *"remember that"* can add the facts the page cannot remove.
One page, three stores, inconsistent authority.

**[Logseq](../../systems/logseq/)** inverts the framing usefully: it is an editor
that acquired an agent, rather than an agent that acquired an editor. Its
conflict handling is last-write-wins by editing, which is what happens when the
human path is assumed to be the only one.

The pattern is not confined to companion clients.
[kube-coder](../../systems/kube-coder/)'s dashboard has a create/edit form over
the same rows its MCP tools serve. [llm-wiki-memory](../../systems/llm-wiki-memory/)'s
web editor writes **through the engine** rather than over the file, pinned by
*"PUT edits the body through the engine (re-read reflects it)"*.
[openyak](../../systems/openyak/) lets a person replace the workspace document
with a `PUT`, delete it, or force a regeneration with `POST /refresh`, over the
same text the model reads. And [grok-build](../../systems/grok-build/) keeps
Markdown files under `~/.grok/memory/` as the source of truth, with the SQLite
index derived from them.

Elsewhere in the atlas, `human_review` is held by a minority of systems, and most
of those are approval of a queue rather than editing of the store — a reviewer
says yes or no to what the extractor proposed and cannot rewrite it.

**The pattern at its limit is an editing surface with nothing behind it.**
In the corpus, [memory-compiler](../../systems/memory-compiler/) keeps its memory
in four Markdown files — diffable, reviewable in a pull request, correctable
in any editor — and [opensre](../../systems/opensre/)'s `/memory list` tells the
user they may *"edit or delete the files directly"*. Outside the corpus, Cline's
**Memory Bank** — six markdown files in
the user's own repository, read at the start of a session and rewritten at the
end — carries every verb on this page for free. A person edits the file, and
that edit *is* the memory; the model's write goes through the same file with the
same tools; a diff shows what changed; a PR review catches a bad one; git holds
the history. There is no store to fall out of sync with the editor because there
is no store. It gets no report — [recorded as an
exclusion](../../appendix/#known-limitations) — for the reason that makes it
useful here: grepping the checkout for the mechanism returns two files and both
are documentation, so what implements it is a prompt plus the agent's ordinary
file tools.

Read against the systems above, it isolates what the pattern is actually buying.
SillyTavern is hand-authored and needs no correction path; RisuAI built a real
editor over machine-written memory and it took a modal with five verbs; Soul of
Waifu wrote the API and never wired it up. Memory Bank skips all of that by
making the memory a document in the first place — and pays for it in the one
place a document cannot help: **nothing consults the file before a write.** A
deletion holds until the next update pass re-derives the same paragraph from the
same conversation, because no record survives saying it was removed on purpose.
OpenSRE has the same gap inside the corpus: `/memory forget` unlinks the file,
nothing records that the value was rejected, and extraction runs over the last
thirty turns after every recorded turn, so the statement that produced the memory
is still in the window the next pass reads. That is the
[rejected-value tombstone](../rejected-value-tombstone/) gap, arrived at from the
direction of having no database at all, and it is the argument that
editability and negative memory are separate properties rather than two views of
one.

**[Windie Sandbox](../../systems/windie-sandbox/) is the pattern taken as far as
it goes, and it shows a property the five verbs do not cover: whether the
editor keeps what it replaced.** The whole product is an editing surface — the
conversation is a SQLite tree of messages addressed by id, and a person can
replace a message's text, splice one out, truncate a subtree, or fork a branch at
any node. The model has no say in any of it. Two mechanisms here are worth
lifting on their own: a mutation is *refused* while a `Running` or
`WaitingForApproval` session depends on that message, with the error naming both;
and any derived summary covering the edited history is deleted in the same
transaction as the edit, so a stale summary cannot outlive its source.

Then `replace_message` is `UPDATE messages SET content = ?`. The prior text is
gone — no version row, no supersession pointer, no mutation event, and the
message's only timestamp still says when it was *first* written. Forking, in the
same store, is perfectly lossless: a branch is one insert and every ancestor
stays put. So the system has a lossless history operation and a destructive one
side by side, and the destructive one is the one called "edit".

That splits this pattern's central question in two. Every system above is judged
on whether a person *can* change machine-written memory; none of them is judged
on whether the previous value is recoverable afterwards. Those are different
guarantees, and a store that already keeps a tree of alternatives has no
structural excuse for lacking the second — writing the edit as a sibling and
moving the head would cost one insert. Editability, negative memory, and
**recoverable correction** are three properties, not one.

In [marm-memory](../../systems/marm-memory/) the bundled console is not the secondary surface — it is the *more* capable one, and the gap is the finding. A person there creates, replaces and deletes memory rows, and adjudicates the concept graph through merge, dismiss and remove, each under the leased build lock and each aborting on a lost lease rather than half-applying. The connected agent can do none of it: its delete tool accepts only two document kinds and cannot address a memory row, and the flag that lets a caller set a memory's project and platform instead of inheriting the server process's has exactly one caller in the tree, the console's create path. The editing surface is authoritative in the sense this page means, and it is the only place the store's scope key can be written on purpose.

[Wordcell](../../systems/wordcell/) is the case where the editing surface *is* the store: the memory is a folder of Markdown a person opens in any editor, and every index rebuilds from it, so an edit needs no second path to take effect. Deletion is where it stops holding. No command deletes a note, the migration guide tells a user leaving Supermemory to delete the file instead, and the importer keys existing notes on `external_id` found in the vault. A deleted imported note is therefore absent from that set and re-created as `created` by the next import of the same export (`src/import-supermemory.ts:1134-1157`). An edit is protected by a stored digest; a deletion leaves nothing to compare against.

**[Archiver RAG](../../systems/archiver-rag/) makes the editor the user's own note app and the index a cache of it.** Agent memory is Markdown in an Obsidian vault; a person edits or trashes a note in Obsidian, and a watcher deletes the note's chunks by path and re-adds them on every save, so the edit reaches retrieval in seconds with no memory-specific tool. The verbs the agent holds are thinner than the person's: `log_note` appends `-1` to a taken name instead of finding the note it restates, and its only other mutating tool, `move_notes`, reaches `.trash/` without the confirmation the CLI's delete asks for. **When the editing surface belongs to the person, give the agent a lookup before it writes, or every correction it attempts is a second note.**

**[Binder](../../systems/binder/) turns the person's edit into the same typed transaction the agent's tool writes.** Records render to Markdown by navigation rules; on save, the LSP diffs the file against the snapshot it rendered, matches anonymous list items to entities by a similarity score and an auction assignment, and submits one validated transaction carrying the prior value of every field it changes (`packages/cli/src/lsp/handlers/save-handler.ts:41-105`, `packages/cli/src/diff/auction-match.ts`). A person's correction is therefore invertible and schema-checked like any write. It is also unlabelled: the save and the agent's MCP `transact` both carry the workspace author and no channel (`save-handler.ts:93-96`, `packages/cli/src/mcp/tools/transact.ts:101-105`), so the log records that a correction happened and not that a person made it.

**[sqlite-graph-memory](../../systems/sqlite-graph-memory/) makes the vault the only editing surface and then ignores part of what the editor writes.** A person corrects memory by editing or deleting a markdown note, and the next manual `sgm-index` re-embeds or drops it by hash. The graph hop reads links from the live file, so a relinked note changes recall without a rebuild (`src/sqlite_graph_memory/index_notes.py:216-232`, `brain_ask.py:146-152`). Supersession written in frontmatter is read only as a link to follow, which adds the replacement to the pool and demotes nothing, and on the project's bench the replaced decision ranks first on all six current-deadline questions with the cross-encoder and on five at the default order. **If the editing surface is the store, every field the person can write is part of the read contract, or it is a note to themselves.**

**[Luna](../../systems/luna-local-agent/) makes the page's delete the same forget the model has, logs every edit as the page's, and leaves restore blind to what replaced the row.** Its localhost memory page adds, edits, confirms, retires, restores and deletes facts by id in the same `facts.db` the prompt queries, so an edit is in the next turn, and each change lands in the fact's change log under `memory page`, which the page's History tab lists (`memory-manager/manager.py:139-212`). A delete buries a fingerprint and waits for the sweep of the summary, transcript, episodes, lessons, pages, profiles, conclusions and thought log; an add lifts a matching fingerprint as a person's request; one button lifts them all. The page also marks a conclusion wrong, which keeps every later read-back from writing it again, or restores it. Restore clears `superseded_at`, `superseded_by` and `valid_to` without looking for the row that replaced it, so a restored fact sits active beside its replacement (`mind/factstore.py:863-878`). **A delete on the editing surface is only as good as the forget behind it, and a restore needs the same care in reverse.**

**[Agora](../../systems/agora/) is the absence of the surface, in a system that has one for everything else.** Its only memory is the summary a coding agent's CLI returns at the end of each run, which a fresh conversation inherits when the native session is dropped. The session and run APIs omit it and no route edits or clears it, so the one thing a person cannot see in a platform built to let them watch and steer agents is what a restarted agent will believe about its own work. Its only visible copy is the first line, used as a commit subject (`agora-host/src/review.ts:222-233`). **Memory that steers a later run belongs on the screen where the run is steered.**

**[DNA Memory](../../systems/dna-memory/)** makes the editor the truth store. Each memory is a Markdown page in an Obsidian-style vault and SQLite is an index rebuilt from the pages, so an edit, a deleted file or a frontmatter status of `archived` or `rejected` takes effect at the next reindex, and recall serves only `active`. Two things sit outside the editable layer. Recall feedback and the pending proposal queue exist only in SQLite, so the rebuild the README advertises drops both. And a deletion holds only until the next extraction of the same text: the duplicate check reads active pages, so the importers' next match writes the deleted conclusion as a new page. The write side is careful, since a write and every page it supersedes install and roll back together.

**[Operator Memory](../../systems/operator-memory/)** is the case where the editor and the automatic path are the same verbs. The store is Markdown in three directories, the model writes it with the harness's ordinary file tools, and a person edits the same files; there is no other write path to override an edit. What the pattern needs and this lacks is the person's edit holding against the model's next one. v2.0 guidance asks the model to mark user-authored documents and *"not change without user intent"*, nothing records who wrote a file, and the private partition sits in the global git excludes, so a person's edit the model later rewrites has no undo.

**[Agent Memory Forest](../../systems/agent-memory-forest/)** makes the editing surface the store and puts a judge after it. Every fact is a line in a Markdown leaf that the keeper agent or a person edits with ordinary tools; the package writes no fact, and `forest check --sync`, a lint held against the run's own baseline and `forest levels apply` decide afterwards whether the page is in shape and where it belongs. A changed fact is meant to leave its old statement in the page's Update record, and nothing checks that an edit did. The correction also stops at the page: the search index serves the Update record and superseded leaves as ordinary sections, so the old value is found as readily as the new one.

**[remindb](../../systems/remindb/) has two editing surfaces, and the one the agent holds loses at every session start.** Notes are files a person edits, compiled into nodes whose id is file, parent and sibling index, and the agent holds `MemoryWrite`, `MemorySummarize` and `MemoryForget` on the same rows. The rescan's first scan after each `serve` start compiles every file, so an edit or summary on a file-derived node goes back to the file's text and a forgotten one comes back (`pkg/mcp/rescan/rescan.go:136`, `:273-277`, `pkg/diff/engine.go:14-64`); only nodes under the pseudo-file `mcp:write` keep the agent's change. The `memorize` skill warns about the write and not about the summary or the forget, which the server's cold-node notice asks for. **When a compiled view is authoritative, an editor on the view has to write back to the source or be refused.**

**[COF](../../systems/cof/) puts the editor in front of the write.** In its browser player a model proposes memories and psyche revisions from the conversation; code sets each to unticked whatever the model said, the person edits the text, feeling and salience, and only ticked items reach the file (`tools/player/player.js:2970-3004`, `:3062-3076`). The dialog states what will be added and what will not. The cost is in the default: the conversation is ticked and the proposals are not, so a person who only confirms stores a transcript nothing searches under a gist that counts its messages.

**[Notarium](../../systems/notarium/) puts the agent's memory in the person's own editor and gives the person one switch over it that is not a correction.** Each memory category is a Markdown note in a reserved mount of the same space as the person's notes, written through the same store and the same revision journal, so the Memory explorer lists each category with the token that wrote it and a person edits or trashes it (`packages/core/src/semanticOps/memory/memory.ts:151-271`, `test/fake-server/projectMemory.test.ts:136-163`). The memory-specific verb is `muted`, set over REST: it drops the category from the session profile and from recall and leaves it in `search` and `get_note` with no label (`packages/core/src/semanticOps/recall/recall.ts:276-284`). Because the append finds the category note without reading the flag and carries it forward, every later observation in a muted category is stored, reported `appended` and never recalled (`packages/core/src/semanticOps/memory/memory.ts:107-128`, `packages/core/src/knowledgeStore/knowledgeStore.ts:903-905`). A fact removed with `edit_note` lands again on the next remember.

**[Dictator for Windows](../../systems/dictator-win/) gives the person a full editor over the notes and none over their sources.** The Memory page adds, edits, forgets and clears notes in `memory.json`, and its graph only displays (`src/dictator/app/pages/memory.py:547-583`). The store also keeps 1,500 raw turns, and `recall` returns matching ones as `conversations` from any chat (`src/dictator/tools/memory_service.py:89-91`). Forgetting a note therefore removes the summary while the sentence it came from stays retrievable. In Hindsight, `forget` deletes the `fact-<id>` document and never a conversation document (`src/dictator/memory/deep.py:500-510`). An editing surface over a derived layer has to reach the layer it was derived from, or recall has to stop reading it.

**[Aikito](../../systems/aikito/) has no automatic path, so the person's editor and the agent's file tools are the same surface.** Notes are Markdown in a Git workspace; `aikito edit memory` opens `$EDITOR`, `rename` rewrites wikilinks and `rm` unlinks and lists what still links in. Both repair only the note's own scope, while the doctor resolves a bare link into Global too, so a renamed global note leaves project links dangling until `aikito doctor` reports them (`src/aikito/memory.py:324-338`, `src/aikito/doctor.py:685-716`). With nothing re-extracting, a deletion holds locally. It loses across machines: in a sync conflict the side still holding the file wins (`src/aikito/workspace/auto_sync.py:513-518`). **A deletion that sync treats as absence is undone by any concurrent edit.**

**[Herduck](../../systems/herduck/) keeps the editing surface out of the model's reach and hands the same verb to every agent.** Its Work plan, a goal, up to three next steps and a blocker, sits in a table that no classification, title or merge pass writes, while model-inferred topics live in another the schema calls *"a discardable inference"* (`src/projects/cover.rs:1`, `src/projects/catalog.rs:418-429`). The person's editor always sends an `updated_at` guard; `herduck work plan update` from any pane sends it only when asked, and the row records no writer (`src/projects/catalog/topic_cover.rs:56-88`, `src/cli/work.rs:149-152`). A committed test has an agent's unguarded goal land while a person's draft is open, and the draft fail on save (`src/app/input/topic_cover.rs:700-740`). **An editing surface shared with agents needs the writer on the record, or the person cannot tell which line is theirs.**

**[Hermes Vault Memory](../../systems/hermes-vault-memory/) hands the person an editor over files its exporter owns.** Session notes live in a folder the README invites the user to open in Obsidian, and the index picks up an edit or a deletion by mtime and size at the next refresh (`vault_memory/index.py:123-156`). The exporter, though, re-renders a session from Hermes's `state.db` whenever it continues, replacing the file whole (`vault_memory/exporter.py:87-104`), and the skill tells the agent never to write there because *"the exporter regenerates it"*. A deletion holds only while `export-state.json` records the session. **An editable projection needs either a separate file for the person's changes or an exporter that refuses to overwrite bytes it did not write.**

**[coding-os](../../systems/coding-os/) makes git the editing surface and lints only its shape.** Notes are one fact per Markdown file behind a `MEMORY.md` index, written by Claude Code's own memory writer through a symlink and by Codex with its file tools, and committed beside the code, so a correction is a diff a pull request can review. `cos memory-lint` fails an unindexed note, a dangling link, a status word in an index line or an index past Claude Code's 200-line and 25 KB load, and the Hub's Memory tab is a read-only view of the same parse (`src/core/scripts/memory_lint.py:42-46`, `:153-203`; `src/core/web/routes/memory.py:80-126`). Nothing records which writer made a note, and the freshness date warns only on a staged file (`memory_lint.py:238-243`). **When git is the editor, a lint can hold the index's shape; who wrote a note and whether it is still true stay with the reviewer.**

**[Second Brain (stancsz)](../../systems/stancsz-second-brain/) calls the Markdown canonical and refuses a person's edit to it.** Every write records a receipt hashing both the SQLite index and the Bundle, and `open_brain` refuses with "out of sync" when either differs, so a note corrected in Obsidian blocks every CLI and MCP call until the user rebuilds the index from the files (`scripts/store.py:128-136`). The suite pins the refusal (`tests/test_canonical_store.py:289-301`). The prompt-time recall hook catches the error and returns nothing (`hooks/recall_memories.py:162-169`). The editing surface the project supports is the agent's `update` by id and import from a vault, both of which pass through the same lock and verification.

**[Graphium](../../systems/graphium/) lets an outside assistant propose an edit and gives only the person the verb that applies it.** `propose_note_revision` applies replace, insert and delete by block id to a copy, writes the copy to `appdata/` and leaves the note byte-identical; the app shows the diff, the person adopts selected changes as a new version or dismisses the offer, and an unadopted offer expires after 14 days (`src/mcp/note-revision-offer.ts:310-400`, `src/note-app.tsx:8520-8557`). No MCP tool adopts. The surface covers edits to existing notes only: `create_note` writes a new note at once under `source: "human"`, so a correction the assistant files as a new note bypasses it.

**[PCS](../../systems/pcs/) types the owner's correction and puts it out of the background writer's reach.** The owner chooses `incorrect`, `changed` or `scope`, reads a preview whose digest the commit recomputes, and the new revision stores the owner's exact words under writer `owner`, recording whether the replaced account was wrong or only historical (`source/pcs/memory_corrections.py:40-115`). The formation pass may cite an owner-written memory and may not revise it (`source/pcs/memory_formation.py:944`, `:489-490`). A model can still write a new memory restating the corrected value, since the protection is keyed on the record. **Protecting the corrected record is not the same as protecting the correction.**

**[brainstem-mcp](../../systems/brainstem-mcp/) shares the person's editor with the agent for notes and withholds it for the agent's own rules.** Claude and the owner write the same Obsidian files, and a read's content hash passed back as `expectedHash` turns the agent's stale write into `CONFLICT` instead of overwriting the person's edit, though the guard is optional (`src/storage/write-gate.ts:63-80`). The instructions sent to every connection live in `_brainstem/instructions.md`, which the owner edits in Obsidian and which the path policy refuses to every tool by any spelling or link (`src/vault/instructions.ts:124-175`, `src/storage/path-policy.ts:11-34`). With no instructions written, the defaults tell the model to draft them and ask the owner to paste the text in. Nothing records which lines of a note the agent wrote. **The file that steers every session is the one an agent should be able to propose and never write.**

## Tests to write first

- Edit a unit, then run the automatic pass, and assert the edit survives.
- Delete a unit, re-feed the source material that produced it, and assert it does
  not come back. This distinguishes an editor from a suggestion box, and it is
  the property the [tombstone](../rejected-value-tombstone/) mark measures.
- Assert a pinned unit survives eviction, decay and budget pressure.
- Merge two units and assert provenance is the union, not the newer one.
- Reject a previewed regeneration and assert the store is byte-identical.
- Assert every editor verb is reachable from the shipped UI. A test that the
  function exists is not the same as a person being able to reach it — which is
  exactly the gap in Soul of Waifu.
- Edit a unit, then assert the previous value is still readable from somewhere —
  a version row, a mutation event, a sibling node. If nothing answers, the editor
  is a one-way door, and the user who wanted to compare two phrasings has lost
  the first one. Windie Sandbox refuses a mutation a running session depends on
  and deletes a stale summary with the edit, and has no answer to this one.

## Related

- [Rejected-value tombstone](../rejected-value-tombstone/) — what makes a user's
  deletion hold against re-extraction.
- [Append-only memory audit](../append-only-memory-audit/) — what makes an edit
  recoverable.
- [Retrieval hysteresis](../retrieval-hysteresis/) — the per-unit knobs an editor
  usually exposes.
- [Trust-state machine](../trust-state-machine/) — the machinery this pattern
  partly substitutes for, and partly needs.
