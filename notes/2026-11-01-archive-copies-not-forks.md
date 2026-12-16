# Archive copies, not forks

**Status:** decided 2026-11-01 for new repositories; since 2026-11-24 the archive
never forks for any reason (below). Older forks convert to copies at re-read.

## What happened

`archive_sync.py` keeps each fork's default branch at the upstream head by
moving the ref over the API. It pushes nothing, but GitHub treats the commits as
arriving in the fork, and a fork shares its parent's network, so a short `#969`
in a commit message resolves to the parent's issue 969. Every moved commit that
names an issue (`Closes #969`) or carries a squash-merge title (`(#993)`) added
a timeline line to that upstream thread: "neoneye added a commit to
agent-memory-atlas-archive/... that referenced this issue".

The ledger records seventeen runs between 2026-09-13 and 2026-10-28 that moved
forks, 499 of them on 2026-10-28. On wenlan-app/wenlan, issue #969 and pull
request #993 each got a line at 21:35:52 UTC, nine seconds after the fork moved
past `d9018db`, and the maintainer asked what it was. Nothing upstream changed:
fork activity runs no upstream CI, and a closing keyword acts only on the
upstream's own default branch. It was noise in other people's trackers, under
the atlas maintainer's account. The size of it across the archive is inferred
from the run counts, not measured issue by issue.

## The decision

New repositories are archived by `scripts/archive_mirror.py` as standalone
repositories under the same `<owner>--<repo>` name, so `archive_name` and its
check are unchanged. A copy outside the fork network resolves `#969` to its own
issue tracker, which is switched off. The script:

- refuses a repository whose licence does not grant redistribution, since a copy
  outside GitHub's fork mechanism is one; the fallback is a fork taken once and
  never synced;
- switches Actions off and reads it back before pushing, so upstream workflows
  never run in the organisation;
- pushes branches and tags without force, plus `atlas-pin-<sha>` tags for each
  pinned revision, and reads every pin back.

`archive_sync.py` now refuses to move a fork without
`--allow-upstream-references` and skips copies tagged `atlas-mirror`.

## What is deferred

- **The existing forks, in bulk.** Converting them all at once means several
  hundred deletions in the organisation. They convert one at a time instead, at
  the re-read that touches each (below).
- **Full references.** A commit message that writes `owner/repo#969` or an issue
  URL cross-references from any repository, copy or fork, and the atlas's own
  repository is one: commit `93cb59a69e499703eef3e44c33bdae5decb3799b`, which made
  this decision, wrote the Wenlan reference in full in its message and added a
  line to that issue at 01:06:42 UTC on 2026-11-01. The skill now forbids it.
  How often upstream commit messages do it has not been measured.
- **Keeping copies current.** `archive_mirror.py` adds pins when it is re-run;
  nothing follows an upstream's default branch between re-reads. That is the
  part of the old sync this decision gives up.

## Converted at re-read (2026-11-02)

A re-read updates the archive, and a forked one is converted rather than
synced: `scripts/archive_convert.py --only owner/repo` gathers every pin the
reports cite for the upstream (`revision` and every `<source_url>/commit/<sha>`
link, History included) from the upstream or else the fork, deletes nothing
unless all of them are held locally, pushes a copy with an `atlas-pin-` tag per
pin under a `--staging` name, and reads every pin back. Only then does it delete
the fork and rename the copy to the fork's name, so a push GitHub refuses leaves
the fork in place and is reported for the maintainer to decide. A licence or size the
mirror refuses leaves that fork frozen. Every report is archived, whatever marks
it earns. The first two conversions were TokenMizer (four pins, the first of
them unreachable from the upstream's default branch) and ThoughtDAG (fourteen).

## Never fork (2026-11-24)

The fork fallbacks are gone. From 2026-11-14 `archive_mirror.py` forked a
repository whose licence it did not recognise or whose history was over the
push limit, and the original fallback above forked one whose licence did not
grant redistribution. Each of those forks sits in its parent's network, and
any later move of its branch would ping upstream threads again. Now:

- the licence is recorded and consulted by nothing: every repository is
  archived as a copy;
- a history over about 1.8 GB is refused (`failed: refused-size`) rather than
  forked, since GitHub rejects a single push over 2 GB;
- `archive_convert.py` converts a fork whatever its licence says;
- `archive_fork.py` lists what is missing from the archive and refuses to fork.

The reason is the one at the top of this note, the pings in upstream trackers.
It is easy to misremember as force-pushes, and it was misremembered that way
on 2026-11-24. Force-pushes were never the reason: `archive_sync.py` already
kept a fork's rewritten-away history by saving the old head on a dated branch
before moving the default branch, and a pin tag holds a commit in a fork as
well as in a copy. What a copy fixes is that its `#969` resolves to its own
issue tracker, which is switched off.

## Push before deleting (2026-12-16)

`archive_convert.py` used to delete the fork and then push the copy, so a push
refused after the deletion left the archive empty. It now pushes to a
`--staging` copy first, as described under *Converted at re-read*. Re-reads had
also been keeping a fork whenever its history matched a secret-shaped regex,
since a refused push would empty the archive. One push test showed GitHub
accepting fixture keys that regex flagged. The maintainer then decided against
keeping forks: every fork is cloned and pushed, and only a push GitHub refuses
comes back to them. Sixteen forks kept that way were converted the same day,
and GitHub refused none.
