---
name: reanalyze-memory-system
description: Re-read a repository Agent Memory Atlas already has a report for, at a newer commit, and fold what changed into the existing report. Use when asked to re-analyze, re-read, re-pin, refresh, or check for updates on a system already in the atlas, when an upstream project reports a fix, or when a freshness check flags a stale pin.
---

# Re-analyze Memory System

The atlas pins every report to a commit. Upstream moves; the pin does not. This
skill covers the second-most-common workflow in the repository: reading a system
again at a newer commit and folding the result into the report that exists.

**Before cloning, check the existing report for `archive_name: ""`.** An
explicit empty value excludes the upstream from archiving, including conversion
and recovery of old pins. For these reports, clone with `--filter=blob:none
--no-checkout`, inspect the current tree by path and check out only the current
revision. Compare tree entries with `git ls-tree` instead of fetching historical
file contents. This exception takes precedence over the full-clone and archive
instructions below.

**Screen the new checkout first, every time.** Run the `screen-repository` skill
before reading the diff:

```sh
python3 scripts/screen_repo.py /absolute/path/to/source-repository
```

A re-read clones a *newer* commit than the one that was screened, and the newest
commit is exactly where a compromise would arrive — a `postinstall` added last
week, a hook that was not there at the pin, a dependency range that resolved to
something new. Screening once at first reading is worth nothing here. Compare the
screen against the previous one where it matters: a new `RUNS` finding since the
pin is itself a reason to slow down, and a `FRESH` finding is close to guaranteed
— a project that just moved has just changed its dependency surface, which is
exactly the seven-day window the cooldown exists for. Re-reads are the common
case for that finding, not the exception.

It is not `add-memory-system`. There is no scaffolding, no new slug, no new
homepage card. Read that skill for the report format, the capability
definitions, the matrix rules and the build/validate loop — all of that still
applies. This one covers what is different.

## The rule that gets broken

**Write the result, not the re-review.** The report describes the system at the
pinned commit. It is not a changelog of the atlas's own understanding.

Grep the repository's history for `Fold the .* re-review into the report instead
of narrating it` and you will find the same correction applied more than once.
The forms that keep appearing and must not:

- "Re-read on <date>, N commits past the previous pin…"
- "At the commit this report first covered…"
- "This report previously said…" / "the atlas had missed…"
- "The report was updated to reflect…"

Check the finished report with:

```sh
rg -n -i 're-read|re-review|re-pin|previously (said|reported)|this report (first|named|called)|the atlas (found|missed|had)' content/systems/<slug>.md
```

Every hit is either a fact about the *subject system's* own history — which is
allowed and often the point, e.g. "until 31 July 2026 neither variable was
assigned anywhere in the repository" — or process narration, which is not. If a
sentence would have to change when the atlas changes rather than when the system
changes, it is the second kind.

### The forms that grep misses, which are the common ones

The list above is what the failure looks like when it is *explicit*. It almost
never is. The re-review leaks in as ordinary adverbs, and a report can pass the
grep above while every section quietly narrates the diff:

- "There are **now** two ways to reject a value" — there are two.
- "Where it **still** inverts" — where it inverts.
- "Trust is **now** a state, not only a score" — trust is a state.
- "Committed negative cases **now** run to five" — they run to five.
- "The review queue is the **newer** half" — newer than what the reader cannot see.
- "The mark is earned and the finding is **narrower than it was**" — grades the
  atlas's position, not the code.

Every one of those is invisible to the first grep and says the same forbidden
thing. So run the second check too, over the body only:

```sh
sed '/^## History$/q' content/systems/<slug>.md \
  | rg -n -i '\b(now|still|no longer|used to|already|newer|earlier|these days|has since|as of this reading)\b'
```

**Stop at `## History`.** That section is the log and its tense is correct there;
including it buries the real hits under the entry you just wrote, and a check
whose output is mostly noise is a check that gets skipped.

This one has a **high false-positive rate by design** — it is a prompt to apply
the test, not a list of defects. Triage each hit by asking what the word is about:

| Keep — the word is about the subject | Delete — the word is about the report |
| --- | --- |
| "values this key has **previously** lost" | "there are **now** two write destinations" |
| "evaluated against **now** or against an `asOf`" | "**still** archived at the third re-assertion" |
| "the pattern must **still** rank in the top five" after consolidation | "the audit gap is **no longer** open" |
| "what the store believed then against what is **now** claimed about then" | "**already** covered in the previous pin" |

The rule is unchanged and the adverbs are just where it hides: a sentence that
has to change when the atlas changes is the wrong kind, whatever word carries it.

Sweep the same vocabulary through every file the re-read touched, not only the
report. The homepage card is the one that gets missed — it is three sentences
written last, and "a rejected candidate **now** writes a suppression" shipped to
the published homepage exactly that way.

The one place a re-review *is* recorded is the **`## History` section at the
bottom of the report** — one dated entry per reading, newest first, carrying the
full 40-character sha. That is the log. The report body is the state, and
`scripts/check_history.py` fails the build if the newest entry's date is not the
report's `analyzed_at`, so a re-pin cannot ship without one.

What a reading taught the *method* rather than the system — that criticisms are
the claims most likely to go stale, that an orphaned pin is not a stale one, that
a hand-maintained list drifts where the process touches it — goes in the
`## History` section at the bottom of `content/overview.md`. Nothing dated goes
in the verdicts in section 9 or in the known-limitations list; those hold the
system's verdict and the atlas's standing limits, neither of which is an event.

## Establish what moved

Read the existing report's frontmatter for `revision` and `analyzed_at`. Clone
the upstream at `HEAD` — a full clone, not `--depth`, or the pinned commit may
be unreachable and commit counts will be clone artifacts rather than facts about
the project.

```sh
git log --oneline <pinned-sha>..HEAD
git diff --stat <pinned-sha>..HEAD
git diff --stat <pinned-sha>..HEAD -- <the memory paths the report's appendix names>
```

The appendix file index of the existing report is the map: it already names the
files that carry the mechanism. Diff those first, then read the commit subjects
for anything the appendix would not have listed — a new binary, a new entry
point, a new package.

If the upstream repository 404s, check for a rename before concluding it is
gone: GitHub redirects renamed repositories, and the new name is in the redirect.
See "A project that renamed itself" below.

**Wiring moves without the mechanism moving.** A producer can appear or vanish in
a diff that changes no schema and adds no function, so a mechanism the report
called live can go dead and one it called unwired can be finished — both have
happened here. Re-run the producer check from `add-memory-system` against the
appendix files rather than carrying the previous report's verdict forward. A
policy loaded from config in one pin and hardcoded `{}` in the next, or a caller
that starts passing the parameter every caller used to omit, is a one-line diff
and a different finding.

**Check for a paper, whether or not the code moved.** Grep the README and docs
for `arxiv`, `bibtex`, `@article`, `@misc`, `Citation`, `CITATION.cff` and `doi`.
A paper can appear after a report was written, and an existing report may predate
one — a citation block at the bottom of a README is easy to scroll past. If the
report cites no paper and one exists, that is a reanalysis reason on its own,
even when the pinned commit is still current: read at least the abstract and any
ablation table, and check every absence claim in the report's section 10 against
it. "No ablation" is a claim about the work; "no result is committed to this
repository" is a claim about the artifact, and only the second is one a reading
of the tree can support.

## Re-read the licence

A licence changes between pins more often than a mechanism does, and a report
that still names the old one misleads on the first line of its header.

```sh
git diff --stat <pinned-sha>..HEAD -- $(git ls-files | grep -i -E '(^|/)(licen[sc]e|copying|notice|contributing)') .gitattributes
git ls-files | grep -i -E '(^|/)(licen[sc]e|copying|notice|contributing|third.party)'
```

Read every licence-bearing file in full at the new pin, whether or not the diff
is empty: a report first written before the licence check existed has never had
one. Apply the list under *Read the licence, and say what is wrong with it* in
the `add-memory-system` skill, and write or rewrite the `**Licence.**` paragraph
in section 1 to its rules: the primary issue first with its clause, secondary
issues only if they are really bad, minor ones omitted, about 120 words.

Three things are specific to a re-read:

- **A relicensing is a finding about the project.** State the date and the
  commit, what the old licence granted that the new one does not, and whether
  the new text leaves earlier versions under their earlier terms.
- **Files that went dark.** A tree can keep its licence and encrypt or remove
  what the licence invites people to read. Compare the count of readable files,
  and check that the anchors the report cites are still plain text.
- **A critique that stopped being true is removed, not softened.** If the
  upstream fixed the issue, delete the sentence and say so in History.

## Decide the shape, then write

Four outcomes. Name which one you are in before editing, because they call for
different work.

**Nothing moved.** The mechanism is unchanged and no published claim is stale.
Re-pin `revision`, `revision_url` and `analyzed_at`, update the commit in
`content/appendix.md`'s repositories-inspected list, and say so plainly in a new
History entry. This is a real result and worth recording — it is the common case,
and it is the one a commit-id comparison cannot distinguish from the others.
"Nothing moved" is still a reading, so it still gets an entry; the check requires
one whatever the outcome was.

**A published claim went stale.** The report asserts something that is no longer
true at the new commit. Correct the body — do not append a correction beside the
old text. Then check the *criticisms* specifically: the most common stale claim
is a gap the project has since closed, which is the failure direction least
likely to be reported by a reader. Re-check every capability mark, in both
directions.

**Re-run every absence claim, and treat an unsearchable one as a defect.** The
criticisms that go stale are overwhelmingly of the form *no X / only Y / nothing
does Z*, and `add-memory-system` requires the search that grounds one to be
recorded in the appendix's command list. A re-read's cheapest high-yield pass is
to execute that list against the new checkout before reading anything else: a
Spanish outcome lexicon added upstream turned *"an English-only lexicon as a
correctness gate"* into a criticism of code that no longer existed, and the
report kept publishing it through a later pin because nothing re-ran the grep
behind it. Collect the report's absence claims with:

```sh
sed '/^## History$/q' content/systems/<slug>.md \
  | rg -n -i '\bno\b.{0,40}(exists?|found|committed|implemented|anywhere|asserts?|tests?|covers?)|\bnothing\b|\bnever\b|\bonly a\b|is not in this (tree|repository)'
```

Each hit needs a command that still returns nothing at the new commit. A hit
whose grounding search is not in the appendix is a claim nobody can re-verify —
rewrite it as a scoped claim you can run, or delete it. The pattern is a
floor, not a fence: *"no test asserts it"* shipped in the daimon report for two
pins without matching the original pattern, over a test that existed at both —
`asserts?|tests?|covers?` were added for it. Sentences of the shape *"there
are tests that X, and none that Y"* are absence claims too, and the grep will
not see them; read section 10 for them by hand.

A recorded command that cannot match proves nothing however often it is
re-run. Under `git grep -E`, macOS git matches nothing for `\b`, `\s`, `\w`,
`\d`, `\<` or `\>`, and both greps read `\|` as a literal pipe. Write `-w`,
`(^|[^[:alnum:]_])`, `[[:space:]]` or a bare `|` instead (the `rg` above is
unaffected). `list_inert_recorded_commands.py` fails the build on these.

**The code is gone.** The upstream deleted the implementation, or rewrote history
past it. Do not re-pin: a pin to a tree with nothing in it makes every section of
the report false, and the reading it records was of real code. Keep `revision`
where it is, fetch the pinned commit from the atlas's archive copy by full sha
(`git init` a scratch dir, `git remote add`, `git fetch --depth 1 <remote> <sha>`
— the archive keeps the objects after upstream drops them; a standalone copy
also carries the tag `atlas-pin-<sha>`), and re-read from there.
Bump `analyzed_at` if you actually re-read the whole report, and leave the
screening ledger record alone: it is keyed to the pinned revision, which has not
moved. Say the deletion plainly and early in the body — a reader who goes looking
for the file paths in the appendix must not find out at the repository. Aeris was
the first of these: 129 files and 16,729 lines removed in one commit on
2026-08-11, and the re-read from the archive fork withdrew two of its three marks.

**The mechanism is unchanged and the context is not.** The report's findings
hold and something else has appeared — a second entry point, a new mode, a
subsystem that bypasses the mechanism. Extend the report where the new material
belongs and leave the rest alone.

**Readability pass on what you opened, whichever of the four you are in.** A
re-pin bumps `analyzed_at`, which puts the report under
`check_report_shape.py`: measure `licence`, `size`, `activity` and `tests`
at the new pin — never copy them from the summary, whose census describes
whichever reading wrote it — reproduce the old figure at the old pin first so
the method is the same one, and delete the census from the summary, shorten `description` to one sentence,
and write the new History entry as the delta, at most 150 words, linking the
section that carries the evidence. In the sections you edited, apply *Reading
order* from `content/methodology/per-repo-report-format.md`. Leave untouched
sections and older History entries alone: they convert when a reading opens
them, not in a campaign.

## What must be updated together

- `revision`, `revision_url`, `analyzed_at` in the report frontmatter.
- `licence` in the frontmatter and the `**Licence.**` paragraph in section 1,
  if the licence text, the files it covers or what the tree withholds changed;
  and the row under *What the licences actually say* in `content/appendix.md`.
- Any `matrix:` value the change touches, and `capabilities:` if a mark moved.
- A new entry at the top of the report's `## History`, dated to `analyzed_at`,
  with the full 40-char sha and what changed — including, when a published claim
  was wrong, what was wrong and in which direction.
- The system's paragraph in `content/families.md`, if what it says changed —
  a mark count stated there is not compared with `capabilities:` by any check,
  and PLUR's said six for six days after a re-read withdrew one.
- **The system's entry in `content/verdicts.md`, whenever a mark moved.** This is
  a separate file from the overview and it was on no checklist until 30 August
  2026, so an entry written at a first reading kept its original mark count
  through every later pin. Four were stale when that was found, and the worst
  argued *against* a mark the report awards: lossless-context-mcp's read
  *"It carries no capability mark and that is the honest answer: history is a
  ring rather than an audit log"* while the report credits `audit_log` on a
  per-writer append-only event log. `scripts/check_verdict_marks.py` now fails
  the build on a stated count that disagrees with the report, so this line and
  the check were added together; the check cannot see a stale *reason*, which is
  what that example was.
- The commit link in the repositories-inspected list in `content/appendix.md`. This is a
  separate hand edit from the frontmatter and it is the one that gets forgotten —
  three entries had drifted before `scripts/check_inspected_pins.py` existed, all
  three on re-reviewed systems.
- An entry in `content/overview.md`'s `## History` **only** when the re-read
  taught something about the method rather than about the system.
- The homepage card in `site/index.html` when the headline finding changed, and
  its `data-search` terms when new mechanism names appeared.
- **Every page that cites this system, whenever a mark or a mechanism moved.**
  Find them with `grep -rln 'systems/<slug>/' content/patterns content/families.md content/verdicts.md content/overview.md`
  and read each citation against the new reading. The checks see only part of
  it: `check_family_marks.py` compares the families page's mark counts and
  `check_pattern_exemplars.py` the *Read these first* lists, and neither sees a
  catalogue paragraph that still describes the old mechanism. On 2026-09-25 an
  audit of the pattern pages found 87 verified errors, most of them paragraphs
  left behind by re-reads between 2026-09-17 and 2026-09-20 — three of the
  trust-state exemplars had lost the mark the page cited them for.
- Nothing for counts: corpus and mark counts are `PLACEHOLDER_*` tokens filled at
  build time (see `add-memory-system`).

Line numbers in the existing report are pinned to the old commit and are the
thing most likely to be silently wrong after a re-pin. Re-verify every one you
keep:

```sh
for spec in path/to/file.rs:123 path/to/other.py:456; do
  f=${spec%:*}; n=${spec#*:}; printf "%-44s %s\n" "$spec" "$(sed -n "${n}p" "$f")"
done
```

## When an upstream fixes something the atlas reported

State it as the system's history, not as the atlas's. "`<sha>` wired it" is a
fact about the project; "the atlas was right" is not. If the upstream's own
commit message or test file cites this atlas, that citation is a fact about
their repository and can be reported as one.

Then look for what the fix reveals rather than stopping at the fix:

- Did it leave the original defect reachable by another path? A fix in the
  callers leaves the library default intact for the next caller.
- Did it trade the defect for a weaker property? A boundary that now exists may
  be weaker than the one the design claimed.
- Did the same commit fix something the atlas did not find? Say so, and say what
  kind of reading would have caught it.
- Is there now a test? Run it if the toolchain is present and the run is cheap,
  and report what you ran and what passed. A report that says "nothing tests
  this" is a claim with a date on it.

## When a third party reports a finding

Verify it yourself at the **atlas's pinned commit**, not only at the reporter's
`main` — a report that answers a question at a different commit than it
publishes creates the drift it was meant to remove. If the code differs between
the two, say which one the answer applies to.

Then add what the report cannot get from the claim alone: whether a committed
test covers the property, whether the reporter's paraphrase matches the code
they quoted, and what the adjacent unasserted case is. Credit the reporter in
place, with a link to the issue. Remove the open question the finding answers.

## Archive the new pin

An empty `archive_name` exempts the report from this step and the archive
publication check. Keep it empty and verify the pin directly upstream.

A re-pin moves `revision`. The maintainer's agent must publish and verify that
commit in [agent-memory-atlas-archive](https://github.com/agent-memory-atlas-archive)
before pushing the updated report. If the copy is missing, create it with the
standalone mirror command below. For an existing repository, check its `fork` field
(`gh api repos/agent-memory-atlas-archive/<owner>--<repo> --jq .fork`):

- **A standalone copy** (`false`, topic `atlas-mirror`): run
  `GITHUB_TOKEN=$(gh auth token) python3 scripts/archive_mirror.py --only <owner>/<repo>`.
  It pushes `refs/tags/atlas-pin-<sha>` for the new pin, pushes branches
  without force so a history upstream rewrote stays in the copy, and reads the
  pin back.
- **A fork** (`true`, every repository archived before 2026-11-01): convert it to
  a copy. Never sync it — moving a fork's branch adds a cross-reference line to
  every upstream issue and pull request the new commits name. Run the dry run
  first, then the conversion:

  ```sh
  GITHUB_TOKEN=$(gh auth token) python3 scripts/archive_convert.py --dry-run --only <owner>/<repo>
  GITHUB_TOKEN=$(gh auth token) python3 scripts/archive_convert.py --only <owner>/<repo>
  ```

  It collects every pin the reports cite for the upstream — `revision` and each
  `<source_url>/commit/<sha>` link, History entries included — fetches each by
  sha from the upstream or else from the fork, and **deletes nothing unless
  every pin is held locally**. It then pushes branches, tags and an
  `atlas-pin-` tag per pin to a `<owner>--<repo>--staging` copy with Actions
  off and reads every pin back from it. Only then does it delete the fork and
  rename the staging copy to the fork's name. Replacing that one fork is
  standing policy for a re-read, not a question to ask. Do not pre-screen the
  history for secret-shaped strings: push it and let GitHub decide.

  Exit code 2 means the push was refused, most often by push protection. The
  staging copy is deleted, the fork is untouched, and GitHub's message is
  printed. Stop and give the maintainer what GitHub flagged; allowing it is
  their decision. A failure after the fork is deleted names the staging copy,
  which holds every pin; renaming it finishes the job.

  The licence is not consulted: every fork is converted to a copy. The one
  refusal is more than about 1.8 GB of history, which GitHub will not take in
  one push. That fork stays frozen at its old pins. Keep the report update
  local and describe the blocker in the completion summary.

If the upstream changed owner or name, `archive_name` has to follow
`source_url`, so rename the archive repository to the new `<owner>--<repo>`
(`gh api -X PATCH repos/agent-memory-atlas-archive/<old> -f name=<new>`). GitHub
redirects the old name, a fork keeps its saved branches, and the History entry
records the rename. Wenlan's 2026-09-13 and 2026-11-01 entries are the
precedent.

## A project that renamed itself

The report's slug is the atlas's, not the project's, and changing it breaks a
published URL. The repository has a convention for this:

1. `git mv content/systems/<old>.md content/systems/<new>.md`.
2. Update `title`, `source_name`, `source_url`, `revision_url`.
3. State the rename in section 1, including whether it is complete in code —
   package manifests, licence headers and changelogs usually lag the README.
4. Add `site/redirects/<old-slug>.html`, copying an existing one. It is a
   meta-refresh page carrying `data-redirect-stub` on its `<body>`.
   `scripts/build_site.sh` copies every file in that directory to
   `docs/systems/<slug>/index.html`, and `scripts/test_site.sh` excludes
   stubs from its one-report-per-content-file count by looking for that
   attribute.
5. Sweep the old slug out of `content/overview.md`, `content/families.md`, `content/appendix.md`, `site/index.html` and any
   pattern page. Generated files (the matrix, the capability grid, the A–Z
   index, `content/systems-index.md`) rebuild themselves — do not hand-edit
   them.

Check whether the rename predates the atlas's own analysis. If the README at
the pinned commit already carried the new name, the report was wrong when
published rather than overtaken, and the known-limitations bullet should say so.

## Build and validate

Same as `add-memory-system`:

```sh
npm run build
npm test
```

`npm test` will catch a matrix out of sync, a stale count, an abbreviated commit
link, a missing Mermaid diagram, a missing or misdated History entry, and an
inspected-list pin that disagrees with the report. It will not catch a line number
that moved or a claim that is no longer true.

Nor will it catch a diagram too wide to read. When a re-read redraws the diagram,
or inherits one whose rendered `viewBox` is wider than tall, draw it tall and
narrow as `add-memory-system` describes: `flowchart TD`, parallel sources stacked
in a subgraph, detail in node labels, at most about 900 units across.

Follow [Publish the report](../add-memory-system/SKILL.md#publish-the-report)
for the maintainer's standing commit and push instructions and the contributor
pull request workflow.
