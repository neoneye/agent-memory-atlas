---
title: "ARC-Forge"
eyebrow: "Cards from other games"
description: "An ARC Prize 2026 submission whose ARC-AGI-3 harness turns each game's cleared levels into a card that reviewers of other games read mid-run."
root: ../..
page_kind: system
source_name: "fieldsmodelorg/ARC-Forge"
source_url: https://github.com/fieldsmodelorg/ARC-Forge
archive_name: "fieldsmodelorg--ARC-Forge"
revision: afa685a586c0587102c4799e2048a976ad5b08b0
revision_url: https://github.com/fieldsmodelorg/ARC-Forge/commit/afa685a586c0587102c4799e2048a976ad5b08b0
analyzed_at: 2026-12-07
licence: "MIT-0 for the code and documentation; the model weights, distributed outside the tree, under the Qwen Community License 1.0"
size: "185,944 lines of Python in 493 files: 28,164 in agi3/, 39,748 in agi2/, 116,383 in training/, 1,574 in runtime/; 25 static game cards"
activity: "One commit, dated 10 November 2026, by one author"
tests: "None: no test file, test directory or CI configuration; a scheduler docstring mentions a fake used by tests that are not in the tree; nothing run for this reading"
capabilities: "audit_log"
capability_evidence:
  audit_log: "`cards/cards.jsonl`, one appended row per card write, published or failed, beside each version's request, response and text | agi3/work/arc_code/review_scheduler.py:341-363, :726-783, :830-848, agi3/work/arc_code/card_library.py:153-165, agi3/work/arc_code/run_arm.py:4206-4219 | `card_library.publish` is the only writer of `cards/live/`, and its only caller is `run_card`, whose result `_run_card` hands to `card_recorder` whether the write published, failed or raised. The recorder opens `cards/cards.jsonl` for append and writes the game, the card id `Cnn`, the levels covered, the published path or the failure, and the token counts. `run_card` writes `request.json`, `response.json` and `CARD.md` under `cards/<game>/Cnn/` before publishing, so every version a live card replaced survives beside its row. Nothing in the card code deletes a live card or rewrites the log | the row is written after the publish, so a process killed between the two leaves a published card with no row; the player's own `notes.md` and `levels/` have no such record; no test"
stack_storage: "files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A game card: a Markdown file with a title, keywords, a description of the first board, and sections for rules, levels, blind spots, breakthroughs and lessons that carry to other games. Inside one game, the player's own notes.md and one levels/LNN.md per cleared level"
  storage: "Files. 25 static cards shipped in the tree; live cards in `cards/live/` under the run directory, one Markdown file and one JSON sidecar per game, every version kept under `cards/` by game and attempt; the player's notes in its own workspace"
  retrieval: "When a review starts, the harness copies every static card and the best live card per other game into the reviewer's game_cards/ with an INDEX.md; the reviewer model greps and reads them. The player never reads a card"
  write: "After a level clear, once levels/LNN.md and notes.md are both newer than the clear, one chat request with thinking off rewrites that game's card from its level documents, notes, statistics and previous card; a cut reply or a malformed card is not published"
  update_delete: "Each successful write replaces the game's live card whole; the previous card is the writer's input, told to correct what newer level documents show was wrong. Nothing deletes a card. A failed write blocks the next attempt until another level clears"
  scoping: "One run directory per Kaggle run, one workspace and one POSIX uid per game. Cards cross games on purpose; the only filter withholds the cards of the reviewed game's own base game"
  integration: "A patched codex CLI drives a local sglang server; reviewers are read-only codex sessions in idle slots whose REVIEW.md is delivered into the player's review/ directory and announced through the sampling proxy"
  background: "A scheduler thread launches reviews of stalled games and card writes after level clears, sharing one capacity cap with the players"
  trust: "None as a field. The INDEX and the reviewer prompt call a card a hypothesis about another game; static cards were checked against the rule books offline, live cards only for shape"
  strengths: "Every card version kept with its exact request and response; a format gate on publish; a card is written only from cleared levels and only after the player documented them; cards reach the player only through a reviewer told to test each idea against this game's record"
  risks: "No tests. Live cards are model-written from a player's own level documents and nothing checks their rules; static and live cards share one index; a failed write leaves the older card live until another level clears; the notes-finished gate is two modification times; the static-card builder and its evidence are outside the tree"
---

## 1. Executive Summary

ARC-Forge is the code behind four ARC Prize 2026 submissions, two for ARC-AGI-2
and two for ARC-AGI-3. Both tracks run the same pruned, INT3-quantised Qwen model
behind a patched codex CLI. Most of the tree is model compression, serving and
training. The memory is in the ARC-AGI-3 harness, and it is a library of **game
cards**: a short Markdown account of one game's rules, its levels, where its
player lost time and what cracked it. One kind of reader uses it: a read-only
reviewer looking at a different game whose player is stuck.

Two sources feed it, in one format. Twenty-five static cards of the public
games ship in the tree. According to their README they were written offline from
37 to 39 played copies each and checked against the published rule books. Live
cards are written during the scored run. Once a game clears a level and its
player has written that level's document, one chat request rewrites the game's
card from the cleared levels, with the previous card as input. When a review
starts, the harness copies every card except those of the reviewed game into the
reviewer's workspace.

The design is careful about what a card may claim. The writer is told to use
only cleared levels and to leave out the level in play. The index tells the
reader that *"an idea from a card is a hypothesis to test here, never evidence
about this game"*. The reviewer may pass on at most three such ideas, each with
the test that would settle it. What code enforces is narrower. A live card is
checked for shape, not content, and it sits in the same index as the static
cards, which were checked. Nothing in the tree tests any of it.

The submissions placed 1st on the ARC-AGI-2 private leaderboard and 2nd on
ARC-AGI-3. The ARC-AGI-3 placing came from the selected entry without cards. The
entry with cards scored lower on the private set, and reruns of one unchanged
notebook spread wider than the gap, so the results say nothing about the cards
either way ([section 10](#10-tests-evals-and-benchmarks)).

**One mark, `audit_log`.** Every card write, published or failed, is appended to
`cards/cards.jsonl`, and each version's request, response and text are kept
beside it. `scope_enforced` is withheld: the one game-keyed filter excludes a
game's own cards from its reviewer, so its purpose is to share across games, not
to contain one.

## 2. Mental Model

There are three layers, and they hold different kinds of belief.

**Inside one game**, the player keeps `notes.md` (what it believes now) and
`levels/LNN.md` (one document per cleared level: goal, rules relied on, the
clearing sequence, what failed, earlier beliefs that were wrong). The brief
calls these all the player has after a compaction
(`agi3/work/arc_code/prompts/v14tk5an/brief.md:233-257`). This layer has the
same shape as [arc-code](../arc-code/), whose harness the submission carries as
a patched dependency. The middleware owns `record/` and is the only path to the
game.

**Across games in one run**, the card turns those documents into a claim
another game can borrow. Its unit is the cleared level, never the level in play
(`review_prompts/c2/card.md:63-67`). A card is revised, not appended to: each
write takes the previous card and is told to *"keep what still holds, correct
what the newer level documents show was wrong, add the new levels"* (`:25-27`).

**Across runs**, the 25 static cards carry what earlier runs learned about the
public games. Their production is a human-run pipeline outside the tree
(`agi3/work/arc_code/game_cards/README.md:1-7`).

A card never reaches a player directly. It reaches a reviewer, and only a
finding the reviewer writes under *Ideas from other games* reaches the player,
which is the filter the design relies on.

```mermaid
flowchart TD
%% caption: a level clear in one game becomes a card that only a reviewer of another game reads, and only a reviewer's report reaches that game's player
    subgraph G["one game's workspace"]
    direction TB
    P["player session<br/>codex, one uid per game"] ~~~ N["notes.md<br/>levels/LNN.md"]
    end
    G --> C{"level cleared and<br/>both files newer<br/>than the clear?"}
    C -->|"no"| G
    C -->|"yes, run total<br/>over 10 clears"| W["card writer<br/>one chat request<br/>thinking off"]
    PC["previous live card<br/>of this game"] --> W
    W --> K{"reply complete and<br/>seven sections in order,<br/>400-14,000 chars?"}
    K -->|"no"| F["row: failed<br/>older card stays live"]
    K -->|"yes"| V["cards/game/Cnn/<br/>request, response, CARD.md"]
    V --> L["cards/live/game.md<br/>replaced whole"]
    F --> J["cards/cards.jsonl<br/>one row per write"]
    L --> J
    L --> A
    S["25 static cards<br/>public games, written<br/>offline, checked vs<br/>rule books"] --> A
    A["assemble for a review<br/>every card except the<br/>reviewed game's own<br/>plus INDEX.md"]
    T["another game stalled<br/>45 min on one level,<br/>after the run's first 2 h"] --> R
    A --> R["read-only reviewer<br/>tests ideas against<br/>this game's record"]
    R --> D["REVIEW.md, at most 3<br/>ideas from other games"]
    D --> PL["other game's player<br/>review/Rnn.md, root-owned<br/>notice via the proxy"]
```

## 3. Architecture

**Infrastructure.** The scored ARC-AGI-3 run is one Kaggle notebook on one RTX
PRO 6000. It starts one sglang server with a 240,000-token context and 110
concurrent requests, then plays every game with one codex session per game for a
nine-hour wall clock (`agi3/README.md:9-20`; `wall_seconds` 32,400 in the final
arm config). The notebook is built deterministically by
`work/arc_code/kaggle/build_notebook.py`, which carries `card_library.py` and the
static cards in its payload (`:76`).

**Isolation.** Each game gets its own workspace and POSIX uid. The run directory
holds `games/`, `reviews/` and `cards/`, and `run_arm.py` sets `cards/` to mode
`0700` before the first write, so neither players nor reviewers can reach it
(`run_arm.py:4209-4212`). A reviewer works in a hard-linked snapshot of the
player's workspace refreshed during the review (`review_scheduler.py:539-565`). Its
report is delivered into the player's `review/` directory after
`claim_delivery_dir` reclaims that directory for root and refuses one holding
symlinks (`:786-806`), and `seal` makes the delivered tree read-only (`:809-827`).

**Capacity.** Players, reviewers and card writers share one cap, `max_total`
64. Players never yield: the cap only blocks reviewer and writer launches. At
most four card writers run at once, each with a 300-second timeout and 6,000
output tokens (final arm config, `cards` block).

**What an operator stands up.** All of it runs inside the notebook with no
network: the runtime archive, the sglang fork tree, the patched codex binary,
the model and drafter weights, and the harness payload. The root README lists 15
Kaggle inputs across both tracks, each with its builder. The memory adds nothing
to that list: it is files in the run directory.

## 4. Essential Implementation Paths

**When a card is written.** `ReviewScheduler.card_candidates` walks every game,
finished ones included, and keeps a game once it has cleared more levels than at
its previous card write, has fewer than `max_cards_per_game` writes, and passes
`notes_done` (`review_scheduler.py:274-302`). `notes_done` is the same condition
as the player's `./act note_done`. `levels/LNN.md` and `notes.md` must both be
regular files modified after the clear, symlinks not followed (`:182-195`;
`agi3/src/arcforge/arc_code/act_client.py:1201-1221`). Nothing is written until
the run's total clears exceed `min_total_clears`, 10 in the final config
(`:299`). The game whose newly cleared levels took longest goes first.

**A failed write counts as a write.** The comment at `:289-290` says it plainly.
A game is due again only once it clears more levels than at the previous
attempt, *"success or failure both count"*. A card cut off at the token limit
therefore leaves the older card live until the player clears another level,
which on the last level of a run never happens.

**What the writer sees.** `card_documents` assembles one request from the
snapshot (`:685-703`). It contains a per-level statistics table computed from
`record/history.jsonl` (minutes, actions, RESETs and GAME_OVERs per cleared level,
`card_library.py:131-150`), the level document of each cleared level, `notes.md`,
this game's previous live card and one static card as an example of the shape.
Documents over 200,000 characters are not sent (`review_scheduler.py:82`,
`:743-745`).

**What gets published.** `run_card` sends the request with thinking disabled
(`:726-760`). It refuses a reply whose `finish_reason` is not `stop` (`:769-772`).
It strips one outer code fence if the model added one, and runs `check_card`:
a `# ` title, 400 to 14,000 characters, and the seven section headings in order
(`card_library.py:42-55`). Only then does it write `CARD.md` into the attempt
directory and call `publish`. `publish` writes the card and then its JSON sidecar,
each through a temporary file and `os.replace`, card first because the reader
keys on the sidecar (`card_library.py:153-165`).

**How a review gets its cards.** `run_review` calls `card_library.assemble`
when cards are on (`review_scheduler.py:564-565`). `assemble` copies every static
card except the one whose base id matches the reviewed game. From the live
cards, `live_cards` keeps one per base game: the one with the most levels
cleared, ties to the newest (`card_library.py:84-99`). The reviewed game's own
base id is dropped from those as well (`:106`, `:113`). The copy gets an
`INDEX.md` with one line per card. Each line gives the file, title and keywords,
and a source column: *"public game, written from many plays"* or *"played in
this run: N of M levels cleared"* (`:101-128`).

**How a review reaches the player.** The reviewer's `REVIEW.md` is copied into
the player's `review/Rnn.md`, and a notice is dropped for the sampling proxy.
The proxy appends one line after the player's next tool output. It re-attaches
the line when a compaction pushes it out of context and the player has not yet
opened the report (`review_notice.py:1-24`).

## 5. Memory Data Model

**A card** is Markdown with seven required sections, in order: `Keywords:`,
`Looks like:`, `## Rules`, `## Levels`, `## Blind spots`, `## Breakthroughs`,
`## Lessons that carry to other games` (`card_library.py:27-28`). The prompt
fixes the shape inside each: four to eight rule bullets, one line per cleared
level with its minutes, and two to six blind spots. Each blind spot is written
as **Believed** / **Actually** / **Cue** / **Test**, and each lesson as *"a
thing to check, not a law"* (`review_prompts/c2/card.md:35-74`). The blind-spot
form records how a belief failed, not only what turned out true.

**A live card's sidecar** holds `game`, `levels_completed`, `win_levels`,
`step`, the card id and `written_unix` (`review_scheduler.py:779-781`,
`card_library.py:161`). The sidecar is all the provenance the reader sees. The
full provenance — the exact request, which embeds every source document, and
the raw response — is in `cards/<game>/Cnn/`, which only the harness can read.

**A static card** has the same sections. Its blind spots are counted across the
copies that were played, for example *"Win test misread (9 copies, mostly L5, L7,
L8)"* in `game_cards/AR25.md`, and its levels carry clear rates and median
minutes. Nothing in the tree records which runs or rule-book checks produced a
given line. The README names the directory that does, outside the repository.

**The player's notes** have no schema. The brief asks for confirmed mechanics,
ruled-out hypotheses and current attempts, and asks the player to correct a
wrong note *"there and then: after a compaction a wrong note misleads you
again"* (`brief.md:236-239`).

## 6. Retrieval Mechanics

There is no ranking. The harness selects by rule: all static cards, one live
card per other base game, and none of the reviewed game's own. It writes them
into the reviewer's workspace as files. The reviewer prompt makes card use
conditional on the player being stuck. It is told to open `INDEX.md` and *"the
two or three cards whose keywords or first board most resemble this game"*. It
should check each blind spot or breakthrough against this game's record and
*"keep only the ideas the record does not rule out"*
(`review_prompts/r9/brief.md:76-84`). A reviewer can grep the files; the harness
runs no search of its own.

Two properties of the selection matter. The reviewer never sees the reviewed
game's own card: what the player learned about its game reaches its reviewer
through the player's `notes.md` and `levels/`, which are in the snapshot. And
reviews open only after the run's first 7,200 seconds, for games that have
spent at least 2,700 seconds on their current level. A game that clears every
level in under 45 minutes never receives anything from another game.

## 7. Write Mechanics

**Blocking.** Card writes never block the player: they run in scheduler threads
on a snapshot. The player is blocked only by its own `./act note_done` gate,
when the arm config enables `note_gate`, which the final arm does not.

**Lag.** A card is retrievable from the moment `publish` returns, and a review
that starts after that copies it. A review already running keeps the copy it
was given at launch. The lag from a clear to a card is the player's time to
write two files, plus the queue behind four writers, plus one request of up to
300 seconds.

**Whole-store rewrites.** None. Each write replaces one game's card, and the
previous text survives in that game's earlier `Cnn/CARD.md`.

**The player's notes** are written with ordinary file tools. The patched codex
sends `compact_reminder.md` once the context passes 85,000 tokens, asking the
player to bring `notes.md` up to date and correct anything in `notes.md` or
`levels/` it now knows is wrong (`run_arm.py:694-705`). The brief asks for a
level document after each clear. Nothing reads either file back into the
context: the brief and the resume prompt tell the player to read them in
full (`prompts/v14tk5an/resume.md:9-12`).

## 8. Agent Integration

The player is codex CLI 0.154.0 with the patch set p8. The patches add, among
other things, an external compaction request, a pre-compaction reminder, and a
patch that drops that reminder at compaction
(`runtime/patches/codex-0.154.0-p8/0004-external-compact-request.patch`,
`0005-pre-compact-reminder.patch`, `0006-compaction-drops-reminder.patch`). The final arm is a
generation-1 harness: the config sets no `harness` key, so `run_arm.py`
defaults to `gen1` (`:1012-1016`). The tree also has generation-2 hooks that
inject `notes.md` and the level documents at session start and after compaction
(`agi3/work/arc_code/gen2/hooks/common.py:165-217`), and they are not installed in
this arm.

The reviewer is a second codex session with the r9 prompt, a 100,000-token
output cap and a 3,000-second wall clock. It is read-only by construction: it
works on a snapshot, and its only output is `REVIEW.md`.

The ARC-AGI-2 track has a smaller version of the same idea within one task. A
second session starts after the first and gets a read-only `previous/` with the
first session's solution, notes and check result
(`agi2/work/arc_code/arc2/run_arc2_seq.py:9-13`). Nothing crosses tasks.

## 9. Reliability, Safety, and Trust

**Two kinds of card, one index.** The static cards were checked against the
rule books by a second model call, and their evidence quotes were matched to
source documents by program, according to their README. Live cards are checked
for headings and length. The `INDEX.md` source column distinguishes them in
words, and the reviewer prompt does not tell the reviewer to treat them
differently. A live card is the player's account of its own cleared levels.
When the player cleared a level for a reason it misread, which its own level
document will not reveal, the card states the misreading as a rule.

**The guard is in the reader's prompt.** Two sentences carry the trust policy.
One is the `INDEX.md` header written by code: *"an idea from a card is a
hypothesis to test here, never evidence about this game"*
(`card_library.py:121-127`). The other is the reviewer rule that a card's ideas
*"go only under 'Ideas from other games', never into a finding"*
(`review_prompts/r9/brief.md:136-138`). Nothing checks a review against either.

**The notes-finished gate is two modification times.** `notes_done` passes as
soon as both files are newer than the clear. A player that touches the files
without writing to them triggers a card write from stale documents. The guard
against that is the card prompt's instruction to use only what a level document
says the clear relied on.

**The record directory is defended.** Both `run_review` and `run_card` refuse to
snapshot a workspace whose `record/` is not owned by root, which would mean the
player replaced it (`review_scheduler.py:545-548`, `:731-733`). The statistics
a card is written from come from the middleware's record, not from the player.

**What survives the run.** The scored rerun is the hidden-game run whose output
nobody sees. A card written there is read by that run's reviewers and goes
nowhere after it. The cross-run path is the static set, built by hand from
earlier runs.

## 10. Tests, Evals, and Benchmarks

**No tests are committed.** There is no test file, test directory or CI
configuration. `ReviewScheduler`'s docstring says `review_one` is *"a fake in
tests"* (`review_scheduler.py:198-200`), so a suite exists or existed somewhere,
and the tree does not contain it. I ran nothing.

**No result is committed to the tree.** The README names the four submissions
and their Kaggle kernels and states no score. The results are on Kaggle. Both
are code competitions whose notebooks Kaggle reruns on hidden games or tasks.
The private leaderboard scores about half of that hidden set, and the final
standing takes the better private score of a team's two selected entries.
Final private standings, read on 7 December 2026 from the
[ARC-AGI-2](https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2/leaderboard)
and [ARC-AGI-3](https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-3/leaderboard)
leaderboards:

| Track | Place | Private score | Next team | Teams |
| --- | --- | --- | --- | --- |
| ARC-AGI-2 | 1st | 91.25 | Tufa Labs, 90.00 | 3,544 |
| ARC-AGI-3 | 2nd | 71.16 | Tufa Labs, 72.56, 1st | 4,926 |

The author's write-ups
([ARC-AGI-2](https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2/writeups/arc-agi-2-public-2nd-place-engineering-reasonin),
[ARC-AGI-3](https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-3/writeups/arc-agi-3-2nd-place-solution))
give the per-entry figures. On ARC-AGI-2 the selected
entries scored 87.22 (57747104, without RL weights) and 85.97 (57848658, with
them) on the public set. The write-up does not say which one produced the
private 91.25, and five runs of the 87.22 notebook ranged from 84.31 to 87.22
on public.

On ARC-AGI-3 the write-up, dated 6 December 2026, pairs public and private
scores per run:

| Notebook | Run | Public | Private |
| --- | --- | --- | --- |
| v35, no cards (57678190) | selected | 75.56 | 71.16 |
| v35 | late rerun | 77.01 | 74.56 |
| v35 | late rerun | 71.07 | 74.74 |
| v39, no cards | before the deadline, not selected | 74.05 | 75.01 |
| v39 | late rerun | 69.08 | 71.45 |
| v40, cards (57846476) | selected | 75.44 | 70.68 |
| v40 | late rerun | 75.20 | 72.87 |

The 2nd place recomputes from the table: 71.16 is the better of the two selected
private scores, and it is v35's, which has no cards. One unchanged notebook
moved 3.58 points on private across three runs, more than any difference
between the arms. The write-up gives a public–private rank correlation of 0.19
over the last ten entries. Its best private score, 76.34, came from an
unselected v38 entry.

The comments record measurements the design responded to. One example:
codex took 12 minutes per card, and in a 90-minute test its four writers had
carded 24 games while 106 had cleared a level, which is why the writer is one
request with thinking off (final arm config, `note`;
`review_scheduler.py:31-33`). The run logs behind such figures are not in the
tree.

**The paper is outside this tree.** Chen and Frieder, *Engineering Reasoning
Agents for ARC-AGI-2 and ARC-AGI-3* (technical report, November 2026), is
[`paper.pdf`](https://github.com/ycchen-tw/ARC-Forge-2026/blob/bc4d26593b7256083100fb1c8c771b5224a49c43/paper.pdf)
in the author's own repository, `ycchen-tw/ARC-Forge-2026`. Its
first commit, `db72378`, has the same tree as this pin. The paper was added in
`bc4d265` on 9 November 2026, and a README note there points to this
repository. Section 5 describes the cards as the code implements them: 25
static cards, a writer after each clear, and a reviewer that never gets the
reviewed game's card and opens two or three. The paper keeps the cards on
mechanism-level observations and calls their effect at the full deployment
budget unresolved. It cites a per-game score-difference SD of 19.2 between
repeated runs, and states that no leaderboard score isolates any single
component of the ARC-AGI-3 entry. The tree's own arXiv citations are for
training methods (`training/`).

## 11. For Your Own Build

### Steal

**Write the cross-task note from the finished unit only.** A card is rewritten
only after a level clears and the player has documented it, and the level in
play is excluded by instruction. That keeps the claim surface to what has been
confirmed at least once.

**Ask for failures as Believed / Actually / Cue / Test.** It is the most
reusable shape here. It records a wrong belief, the observation that should
have broken it and the cheapest test that settles it, and the test is directly
usable as advice in another task.

**Revise from the previous version, and keep every version.** Feeding the old
card to the writer with *"correct what the newer level documents show was
wrong"* makes each write a revision. Keeping `Cnn/` with the exact request makes
any card's claims traceable to the documents it was written from.

**Put a reviewer between shared memory and the actor.** Cards reach a stuck
player only through a reviewer who must test each idea against this game's
record and may pass on three. That filter is where cross-task transfer is
cheapest to get wrong.

### Avoid

**One index for verified and unverified cards.** If a second check is worth
running on the static cards, the live cards need either the same check or a
different label the reader is told to act on.

**Counting a failed write as a write.** A transient failure should not cost a
game its card until the next clear.

**Inferring "documented" from file times.** Check that the level document
exists and mentions the level, or have the player declare it, as `note_gate`
does in arms that use it.

### Fit

This is a design for many agents working in parallel on related tasks within one
bounded run, with a fixed budget and one operator. It does not hold
memory for a person or a product. The card format and the reviewer-as-filter
are the parts that transfer. If your tasks share structure and your agents run
concurrently, and a wrong borrowed idea costs a few actions to refute, this is a
cheap and well-instrumented way to share what one agent learned. If a wrong
shared belief costs more than that, the missing content check on live cards is
the first thing to build.

## 12. Open Questions

**How often did a live card carry a wrong rule, and did a reviewer pass it on?**
The run directories that would answer it are not committed.

**What did the cards add?** The final arm config's change log records two
differences between the v39 and v40 arms: the cards, and a final-call notice
moved from 10 to 15 minutes before the end. Two private runs each give 75.01
and 71.45 for v39, and 70.68 and 72.87 for v40. Those ranges overlap, and one
v35 notebook alone spanned 3.58 points. A paired comparison on fixed games with
repeated runs is the measurement neither the tree nor the paper reports.

## Appendix: File Index

| Path | What it holds |
| --- | --- |
| `agi3/work/arc_code/card_library.py` | Card format, the shape check, live-card selection, `assemble`, level statistics, `publish` |
| `agi3/work/arc_code/review_scheduler.py` | When reviews and card writes launch, `run_review`, `card_documents`, `run_card`, delivery, both recorders |
| `agi3/work/arc_code/review_prompts/c2/card.md` | The card-writing prompt |
| `agi3/work/arc_code/review_prompts/r9/` | The reviewer prompt that reads cards |
| `agi3/work/arc_code/game_cards/` | The 25 static cards and their README |
| `agi3/work/arc_code/prompts/v14tk5an/` | The player's brief, resume and pre-compaction reminder |
| `agi3/work/arc_code/review_notice.py` | The proxy-side notice that a review was delivered |
| `agi3/work/arc_code/run_arm.py` | The arm driver: wiring of reviewer, cards and recorders |
| `agi3/work/arc_code/configs/kaggle-competition-v14tk5an-c110-p8-dyn-v512r2-review9-cards-click-final.json` | The scored arm's config, with the change log in `note` |
| `agi3/src/arcforge/arc_code/act_client.py` | The generated `./act` client, including `note_done` |
| `agi2/work/arc_code/arc2/run_arc2_seq.py` | ARC-AGI-2 sessions per task and the read-only `previous/` |

### Recorded searches

Checked with `/usr/bin/git` against the checkout at the pinned revision, from the
tree root. Line counts: `git ls-files -z | grep -z '\.py$' | xargs -0 cat | wc -l`
gives 185,944 over 493 files, and the same per top-level directory gives the
figures in the header.

- `git ls-files | grep -i -E '(^|/)tests?/|test_[^/]*\.py$|_test\.py$'` — no match. `git ls-files | grep -i -E '(^|/)(conftest|pyproject|setup\.py|requirements|package\.json|Makefile|Dockerfile|\.github)'` — no match.
- `git grep -n -E '^def test_|^    def test_'` — one match, a helper in `training/work/arc_code/arc2/check.py`, not a test.
- `git grep -n -E 'publish\(|cards_live|card_recorder\(|CardContext\(' -- '*.py'` — the only `card_library.publish` call is `review_scheduler.py:779`; `cards_live` is set only in `run_arm.py:4206` and `:4216`.
- `git grep -n -E 'rmtree|unlink\(|os\.remove|truncate|open\([^)]*"w"' -- agi3/work/arc_code/card_library.py agi3/work/arc_code/review_scheduler.py` — no match; both recorders open their logs with `"a"` (`review_scheduler.py:838`, `:858`).
- `git grep -n -I -E 'agi3_game_cards|dossier'` — the README and docstring naming `$ARC_RUNS/agi3_game_cards_20261031/`, and an unrelated use in `training/work/seed_bank/TRAINING.md`; no builder of the static cards.
- `git grep -n -E 'game_cards' -- 'agi3/*.py'` — read only by `card_library.py` and its callers in `review_scheduler.py` and `run_arm.py`; no player-side reader.
- `git grep -n -E '"harness"|cfg.get\("harness' -- agi3/work/arc_code/run_arm.py` — the `gen1` default at `:1012`; the final config sets no `harness` key.
- `git grep -n -i -E 'score|rhae|leaderboard' -- README.md agi3/README.md submissions/README.md` — one match, *"the scored rerun"* in `agi3/README.md:17`; no result.
- `git grep -n -i -E 'arxiv|bibtex|citation|doi\.org'` — arXiv citations in `training/` comments and one in a Chinese-language prompt comment under `agi2/`; none for this system.
- `git grep -n -i -E 'writeups|ARC-Forge-2026|paper\.pdf|Frieder'` — no match; the write-ups and the paper are reached from Kaggle, not from this tree.

## History

**2026-12-07** — same commit; results added from the Kaggle private leaderboards and the author's two write-ups: 1st on ARC-AGI-2 (91.25), 2nd on ARC-AGI-3 (71.16, from the selected entry without cards). The ARC-AGI-3 write-up's rerun table shows the spread between runs of one notebook exceeding the difference the cards made. The technical report, which the first entry missed because it sits in the author's other repository, describes the cards as the code does and calls their effect unresolved. No mark moved.

**2026-12-07** — [`afa685a586c0587102c4799e2048a976ad5b08b0`](https://github.com/fieldsmodelorg/ARC-Forge/commit/afa685a586c0587102c4799e2048a976ad5b08b0) — first reading. Screened before reading: `NOTHING SCANNED`. The tree has no manifest the screen parses, and its shell builders and notebooks were checked by hand. Nothing auto-runs on checkout. Nothing was installed, built or run. One mark, `audit_log`, for the append-only card log with every version kept. `scope_enforced` is withheld: the one game-keyed filter shares across games rather than containing one. `trust_state` is withheld because no card carries a status, and `negative_eval` because no test is committed.
