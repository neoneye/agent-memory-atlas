# Working in this repository

A code-grounded field guide to agent memory systems: one report per system, each read at a pinned commit, plus design patterns extracted from them.

There are two jobs here, and they use different parts of the repo.

---

## Job 1 — You are designing or building memory for some other product

**Start with the `use-the-atlas` skill** (`.agents/skills/use-the-atlas/`). It is
this section as a workflow: read the target repository, pick a profile, write a
build brief, stop for approval, implement in an order where each stage stands
alone, then run the tests by id. The rest of this section is what it is built on.

**Do not read the reports.** There are hundreds and reading widely is how an
agent ends up recommending the most interesting mechanism instead of the smallest
sufficient one. Read five things, in this order.

1. **[`content/patterns/index.md`](content/patterns/index.md), the section
   *How to use the library*.** It is a list of failure modes, each pointing at
   the pattern that closes it. **Start from the failure the product cannot
   tolerate**, not from the mechanism that sounds most rigorous.

2. **The *Stacks, by what you are building* table on the same page.** Five rows —
   single-user tool, multi-tenant, companion/roleplay, autonomous actor, and
   memory that must be correctable and defensible — each naming the failure that
   actually hurts for that shape. Pick the row, then read the *What you can
   defer* paragraph under it, which is the part that keeps the build small.

3. **The pattern pages you selected.** Each carries `Cost to adopt`,
   `Tradeoffs`, `Implementation checklist`, `Tests to require`, and
   `Seen in the atlas`. The last one opens with *Read these first* where the
   catalogue is long — three to five systems to start from, each with the reason
   — and that is your entry point into the corpus, and the only one you need.

4. **[`content/overview.md`](content/overview.md) §8 *What I Would Build* and §10
   *Practical Checklist*.** §8 gives a build order in which each stage works on
   its own; vector search and model-based extraction come last, deliberately.

5. **[`content/benchmarks.md`](content/benchmarks.md) §6 and §7** when you need
   tests: a thirteen-step deletion sequence with a six-method adapter, and a
   contradiction test with five case shapes. Both are specified in enough detail
   to implement and neither has been run by this project.

Two machine-readable artifacts package the above:
[`.agents/protocol/tests.yaml`](.agents/protocol/tests.yaml) — portable
acceptance tests with stable ids, each citing the page it came from and stating
what a pass does *not* prove — and
[`.agents/protocol/build-brief.md`](.agents/protocol/build-brief.md), the brief,
closure report and lock-file formats.

Read a system report only when a pattern page cites it for the exact mechanism
you are borrowing.

### Rules for using what you find here

- **The correctable stack is not the default.** Scope → evidence → governed
  gateway → tombstone is the answer for memory that must be correctable and
  defensible. A single-user CRUD memory genuinely does not need a tombstone, and
  the pattern index says so in its own words. Applying the whole stack to
  everything is the failure mode this file exists to prevent.
- **Patterns are not a checklist.** Adopt the smallest set that closes a
  demonstrated failure. Record what you deferred and why — that record is worth
  more later than the code you wrote instead.
- **Every claim here is pinned.** A report describes one commit. "Not found"
  means *not found in the inspected code at that commit* — never "does not
  exist". Do not upgrade an absence into a fact about a project or the field.
- **Never cite stars, downloads or adoption** as evidence about a mechanism.
  This project has a standing rule against it and a note explaining what it cost
  to learn.
- **Counts are placeholders.** A corpus or mark count in prose is written as a
  token — `PLACEHOLDER_TOTAL_COUNT`, `PLACEHOLDER_PATTERN_TOMBSTONE_COUNT` — and
  the build fills it in from report frontmatter (`scripts/placeholders.py --list`
  prints every token). Never write the number itself: `scripts/check_homepage.py`
  fails a corpus count written by hand, and `scripts/check_claim_counts.py` fails
  a mark token placed beside the wrong mechanism. Other numbers are digits.

---

## Job 2 — You are extending the atlas itself

Five skills under `.agents/skills/`. Follow the matching one; do not do the work
freehand. Claude Code looks in `.claude/skills/`, which holds a link to each skill;
a new skill needs one too:

- **`screen-repository`** — run `python3 scripts/screen_repo.py <path>` before
  reading or running anything from a checkout. Reports auto-executing hooks,
  build-time execution and unpinned dependency surfaces without executing the
  tree.
- **`add-memory-system`** — pins the commit, scaffolds the report, guides the
  review against the seven-mechanism rubric, updates the affected patterns, and
  validates the site.
- **`reanalyze-memory-system`** — re-reads a system at a newer commit and records
  what moved, including claims the atlas published that stopped being true.
- **`remove-meta-narrative`** — run over anything edited under `content/` before
  committing. A page states what is true; a `## History` entry states what
  changed. This catches the second leaking into the first, including the form no
  grep sees: a paragraph superseded by the next one, both retained.

- **`work-the-queue`** — takes the top repository off the queue, does it with one
  of the skills above, and commits it. The queue holds five at most, and that is a
  stopping point: when a request would go past it, say so and do not raise the cap.

Read [`content/methodology/atlas-rubric.md`](content/methodology/atlas-rubric.md)
first: it defines each of the seven marks strictly, and a mark awarded on a
loose reading is worse than no mark.

**Where the next repository comes from.** `scripts/triage` reads Scout's
candidate index, assesses it cheaply, and writes one bounded shortlist a day to
[`scout/`](scout/) — see [`scripts/triage/README.md`](scripts/triage/README.md).
It gates on committed tests and a readable implementation, ranks on inspection
value rather than popularity, and never clones or runs anything it fetched. It
is the intake stage before `add-memory-system`; it does not analyse anything
itself, and its rubric is uncalibrated, which the README says in its own words.

### House rules that have all been learned the hard way

- **Before writing "nothing does X", grep the whole tree for X** — not the
  directory that ought to contain it. Positive claims fail loudly when wrong;
  negative ones fail silently, and two published ones failed on the same day.
- **A report that does not claim a test run did not do one.** Say in the first
  person what you ran and what passed.
- **Every system report carries a Mermaid diagram of the real mechanism**, and
  the build enforces it.
- **Verify before you claim.** `npm run build && bash scripts/test_site.sh` runs
  the anchor, pin, history, diagram, homepage and count checks. Green is the
  minimum, not the evidence.
- **The archive never forks.** A fork shares its parent's network, so GitHub
  resolves a short `#969` in the fork's commit messages to the upstream's issue
  969, and every time a fork's branch moved, each commit naming an issue or a
  squash-merged pull request pinged that upstream thread under the atlas
  maintainer's account, until the Wenlan maintainer asked what it was. Archive with
  `scripts/archive_mirror.py`, which makes a standalone copy whatever the
  licence says. Force-pushes were not the reason: a fork kept rewritten history
  on dated branches. Decision and history:
  [`notes/2026-11-01-archive-copies-not-forks.md`](notes/2026-11-01-archive-copies-not-forks.md).

### Reading code without fooling yourself

- **Documentation is not the code**, not even the project's own. Cite the path
  that runs. Before quoting a query, flag or setter, find its caller; before
  describing a state, find what writes it.
- **"Unchanged since the pin" also means the last reading's errors are
  unchanged.** Test the old claims again on a re-read.
- **Check that a search could have found something.** Quote globs
  (`--include='*.py'`), since zsh drops the command otherwise. `rg`, and some
  `grep` replacements, skip committed files that match `.gitignore`. In
  `git grep -E`, `\b`, `\s`, `\w` and `\d` may match nothing.
- **Never complete an identifier from memory.** Copy the full commit id, and open
  an arXiv id to see that it is the paper you mean. The build checks the shape and
  not the truth.
- **Check for a rename before adding a report.** The project may be here under its
  old name.

### What a page says

The readers are senior engineers, the developers of the system, and coding
agents. File paths, config keys and exact names stay in.

- Lead with what the system is and does, not with its licence.
- Say a fact once. Do not rank a system against the corpus ("the second to…");
  the next addition makes it wrong.
- No "last updated" dates, and nothing about who pointed out a correction.
- A `matrix:` field carries no links. It is also shown on the compare page, where
  a relative link breaks.

### What stays off the page

- **A private message is a pointer, not a source.** Verify what it says in the
  code and cite only what is public. Do not mention the message in a page, a note
  or a commit.
- **An exploitable defect in somebody's project does not go in a report, a note or
  a commit.** Tell the atlas maintainer, and read that project's `SECURITY.md`
  before anything is sent upstream.
- **Read the licence while screening.** If its terms refuse this kind of analysis,
  stop and ask.
- **Respect `scripts/triage/exclusions.txt`.** Do not bring back a repository that
  was removed.

### Working in this checkout

- **At most two agents at a time.** More overheats the machine. For the same
  reason, and for cost, do not propose running the analysed systems or their
  benchmarks; read one layer further down.
- **Never discard work with git here** (`reset --hard`, `checkout -- <file>`,
  `stash`). Other work may be uncommitted in the same tree. Try a fault for a
  checker on a copy in `mktemp -d`.
- **One process uses git at a time**, and each step runs only if the one before
  succeeded (`&&`). Read the exit code of the build itself, not of the command
  around it.
- **Integrate parallel readings one by one in a `git worktree`**, since the build
  reads every report in the tree. Push from there with
  `git push origin HEAD:main`: from a detached HEAD, `git push origin main` sends
  nothing and says all is well.
- **Do not survey how far the pins are behind during a session.** A scheduled job
  does that.

### Commits

The maintainer's own agent commits finished work to `main` and pushes it without
asking, one commit for each report or fix. Finished means
`npm run build && npm test` has passed. The build rewrites generated pages, so
stage them too: `git add -A content docs notes site`, then check that
`git status --short` is empty. A contribution from anybody else is a pull request;
see [CONTRIBUTING.md](CONTRIBUTING.md).

---

## The protocol, and its limits

The workflow above is packaged in three places: the
[`use-the-atlas`](.agents/skills/use-the-atlas/SKILL.md) skill (modes, steps,
rules), [`.agents/protocol/tests.yaml`](.agents/protocol/tests.yaml) (acceptance
tests with stable ids), and
[`.agents/protocol/build-brief.md`](.agents/protocol/build-brief.md) (brief,
closure report, lock file). `scripts/check_protocol.py` validates the catalogue
against the pages it cites, and runs in `scripts/test_site.sh`.

Two things it deliberately does **not** do. It produces no conformance
statement — this project certifies nothing and has run its own deletion sequence
against no system, so the artifact is a list of which failure modes are closed
and which are open. And it carries no machine-readable *applicability* or
*conflicts* field per pattern, because those are uniform judgements nobody has
made uniformly; the reasoning, and the condition that would change it, is in
[`notes/2026-08-07-the-atlas-as-an-agent-protocol.md`](notes/2026-08-07-the-atlas-as-an-agent-protocol.md).
Read that before proposing either again.
