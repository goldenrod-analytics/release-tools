> **Copied from `goldenrod-analytics/house-style` at commit d22217e.** Edit it there, not here; this copy is overwritten by `sync.py`.

# Working agreements

How code and documents get written in every Goldenrod repository. Each repository's `CLAUDE.md`
pulls this file in with an import line, then adds what is specific to that project: what it is, its
own boundaries, its documents, its commands, and its actual repository settings.

**A project may tighten or override a rule here, and its `CLAUDE.md` says so and why.** Without that
note, this file wins. Change a shared rule in `house-style`, which holds the one copy that gets
edited — a change made to a project's copy is overwritten by the next sync.

---

## Before and While Writing Code

### Discuss the test list before writing tests

**This is the primary review gate.** Before writing test code for any feature or fix:

1. Present the list of test cases in prose — what will be covered, what is deliberately not
   covered, and which edge cases matter.
2. Wait for the human to approve or redirect.
3. Then write the tests, then the implementation.

Tests are the executable specification. If the suite targets the right functionality, the
implementation follows. The human does not need to review every line of implementation, but must
always have a real conversation about what the tests are aiming at — that conversation is where
disagreements about intent surface, and redirecting a list is far cheaper than redirecting a file.

A test list is not a formality. It should be specific enough to disagree with. "Handles bad input"
is useless. These are reviewable:

- "Degree days computed in Fahrenheit equal 1.8 times the same day computed in Celsius, for
  equivalent thresholds."
- "A grid requested twice within 24 hours is served from the cache on the second call, with no
  second network request."
- "Rejects a signup whose region ID is absent from the current region config, without writing a
  pending record."

This gate applies to every task, including small ones. Skipping it because a change "obviously only
needs one test" is exactly the case where an unexamined assumption slips through.

### Follow TDD

Tests first, then implementation (test-driven development, or TDD). The approved test list *is* the
plan for the red phase — the phase where the new tests exist and fail. Do not write implementation
code before its failing test exists.

### Do not claim something works without running it

Run the tests. Show the output. "Should work" and "the change is complete" are not verification. If
a step was skipped or a test fails, say so plainly.

### Keep the documents current as decisions are made

Each project's `CLAUDE.md` lists its documents and which kind of decision each one owns. A decision
updates the document that owns it, in the same change that makes the decision — not afterwards.
Decisions reached in review are recorded before the pull request merges.

A decision that lives only in a review thread is lost, and the document that contradicts it becomes
actively misleading — worse than no document at all. When a decision reverses an earlier one, say so
and say why. A reversal without its reasoning reads as an inconsistency to the next person.

When a document and the code disagree, that disagreement is a bug worth fixing — don't let it stand.

### Write for the reader

All prose — documentation, reviews, pull request descriptions, commit messages, **and answers given
in conversation** — follows `writing_style.md`: plain language, no long noun strings, active voice,
and concrete examples rather than narrative alone when explaining a calculation, an output, or a
choice between designs.

Conversation is included deliberately. It is the largest volume of prose we produce and the only
kind nobody reviews before it is read, and it is where decisions actually get made — so an answer
that is hard to follow produces a decision made on a misreading rather than merely costing a
re-read.

---

## Boundaries Every Project Shares

These exist because breaking one silently undoes a decision that was made deliberately. If one seems
wrong, raise it — do not route around it.

### Do not invent a formula or a parameter from memory

Where a method's definition or a biological parameter is uncertain, stop and check a primary source,
or surface the question. Do not implement a plausible-looking version from recollection or from a
blog post. Getting two degree-day cutoff definitions backwards is an easy error and a consequential
one.

### Do not manufacture reference values

Expected values in tests come from outside the repository: a published table, a documented
calculator with its settings and access date recorded, or a worked example in a paper. **Never
generate an expected value by running the implementation.** That produces a test with full coverage
and zero validation. Record where each reference value came from in a file beside it, so a reviewer
can check the claim that the implementation matches the published reference.

**Do not loosen a tolerance to make a test pass.** A widened tolerance has usually destroyed the
test's ability to detect the bug it just found. If an invariant fails, either the implementation is
wrong or the invariant is wrong. Surface it rather than tuning until green.

### Units are read, never inferred

Read units from the data or the configuration. If they are missing, or two inputs disagree,
**raise**. Do not guess and do not default. The same goes for the other facts a weather value depends
on, such as when a data source's day ends and which coordinate system a grid uses. Silently mixing
Celsius and Fahrenheit is the most likely way our code produces a confidently wrong date.

### Missing data is never zero, and never fabricated in storage

A missing value propagates: `NaN` in gives `NaN` out, so a hole shows up in the answer instead of
silently lowering a season's total. Never write a filled-in value into a stored record of what was
observed — a fabricated day written once is indistinguishable from a measurement forever after.

Whether and where a gap may be filled is a decision for each project, recorded in its own documents.

### Provenance travels with the data

Output carries how it was produced — data source, method, thresholds, configuration version, package
versions — and passes through whatever provenance the input already carried. That is what makes "why
don't these numbers match last year's run" answerable by reading a file.

### Do not suppress numerical warnings

A `RuntimeWarning` from `arcsin` or from a division marks a degenerate case that occurs in real
data — a day with no range between minimum and maximum temperature, or a rounding error pushing an
argument just outside its valid range. Fix it at the source; do not silence it.

### Never commit secrets or client information

- **No credentials, tokens, or keys** anywhere in the repository, including configuration or
  environment files checked into git.
- **No client or customer names, no client-supplied data, and no outputs derived from either.** That
  covers commit messages, branch names, pull request titles and descriptions, and review comments,
  not only files. A pre-commit hook can check files and commit messages, but nothing that happens
  only on GitHub ever passes through git, so care has to cover those.
- **Naming a pest and a region is fine.** Alfalfa weevil in New Mexico is published science. Naming
  the institution, the engagement, or the people paying for the work is not.
- **One exception: a client who is an author of the software.** When a client's people helped make
  a package and the human decides they are its authors, their names and affiliations go in that
  repository's `CITATION.cff`, and in the archive record built from it, such as Zenodo's. Nowhere
  else: not code, documents, commit messages, branch names or pull requests. Where the machine-wide
  commit check protects a name, the repository's `.commit-check-allow` lists it, so the exception
  is a visible decision in that repository's history rather than a one-time override.
- **A second exception: acknowledging the funding.** When the human decides a package should
  acknowledge the grant or award that funded it, the acknowledgement goes in its README, and in
  the archive record, such as Zenodo's, through the release workflow. Copy it exactly as given;
  a funder often specifies the wording. It names the award, not the client or the engagement.
- **No business documents or terms.** Proposals, statements of work, quotes, contracts and
  invoices stay out of git, and so do the prices, rates, hours and budgets in them. That holds for
  files, commit messages, branch names and pull requests. Business development usually lives apart
  from the project's repository. When the two share one, the business documents go in a git-ignored
  folder (`sow/`, for example), and the project's `CLAUDE.md` names it. The machine-wide commit check
  blocks a few business phrases, but not a price.
- **Write every commit as one a stranger will read.** Some of our repositories will be published,
  and there is no cleanup pass before that. The rule is the same whatever a repository's visibility
  happens to be today, and it applies from the first commit.

Each maintainer's machine runs a commit check that blocks client names, personal information and
business content in every repository (`machine_commit_check.md` in `house-style`). Its list of names
lives on the machine, outside every repository, because the list must not itself enter git.

### Never send personal information to an outside service

**Do not put anyone's personal information into a request to an outside service**: email
addresses, names, phone numbers, home or business addresses, or account details. That covers API
parameters, web forms, sign-ups, headers and URLs. It holds even when the service says it requires
the information. Ask first, every time, and wait for a yes.

The same goes for anything done on a person's behalf outside the computer: filling in a form,
registering, requesting access, or contacting anyone. Ask first.

- **When a website blocks a scripted download, ask the human to download the file** instead of
  looking for a workaround. It is usually quicker for them, and workarounds are where information
  gets handed over.
- **Don't browse personal folders outside the repository** (`Downloads`, `Documents`) without
  asking.

This rule exists because it was broken: an email address was sent to an open-access lookup service,
to find a free copy of a paper, without asking. The instruction not to do that was already in
place, which is why each machine should also run a hook that enforces it. The hook runs before
every command and web request. It blocks any call containing the strings in a local, private list,
and asks before sending anything that looks like an email address, phone number or street address.

### Do not change repository settings or push without being asked

**Never change a repository's visibility, add or remove collaborators, or push to a remote the human
has not asked you to push to.** Ask first, every time — including when a document says the
repository is or will be public. A document states an intention; only the setting states the fact.
Check the fact with `gh repo view` rather than inferring it, and let the human decide when it
changes.

This rule exists because it was broken: one repository was created public on the strength of two
documents saying it would be, while its sibling was private. It was made private again, and when
the two go public is the human's decision.

---

## Git

Trunk-based: feature branches and `main`.

- **Commit or push only when asked.** If on `main`, branch first.
- **Pull requests are squash merged by default.** Each pull request becomes one commit on `main`
  whose message is its title and body, so write descriptions accordingly; they are the permanent
  record.
- **Rebase merge instead when the commits carry distinct decisions worth keeping.** Squashing suits a
  branch that is one piece of work arrived at in steps. It is wrong for a branch where each commit
  records a different decision and its reasoning, because squashing collapses that reasoning into
  whatever the description found room for. Ask whether a reader six months from now would want the
  commits separately; if yes, rebase merge.
- **Check the branch is still live before pushing to it.** Merging deletes the remote branch, but a
  local branch keeps accepting commits and `git push` will recreate the remote one — with no pull
  request and no CI, so the work is invisible. Branch from `main` for each new piece of work, and run
  `gh pr view <n> --json state` before pushing to a branch you are returning to. To recover work
  stranded that way, branch fresh from `main` and cherry-pick only the commits that are missing.
- **Opening the pull request is part of pushing.** A pushed commit without a pull request is as
  invisible as one on a dead branch.

### Stacked pull requests: retarget before merging, then rebase

A stacked pull request is one whose base is another pull request's branch rather than `main`.

**Where approvals are required and a new commit dismisses them, merge an approved stack with merge
commits instead, and skip everything below.** In such a repository, such as `goldenrod-governance`,
each step below would make the other Member approve the upper pull request again. GitHub dismisses
an approval when new commits are pushed, and also when the point where the branch meets `main`
moves. A squash merge of the lower pull request moves that point, and so do the rebase and a change
of base before the lower one merges. Instead:

1. Merge the lower pull request on GitHub with "Create a merge commit", with the repository's
   automatic branch deletion on.
2. Leave the upper pull request's base alone. GitHub moves it to `main` itself when the lower branch
   is deleted, and the point where it meets `main` stays the same, so its approval stands.
3. Check that the upper pull request now targets `main` and is still approved, then merge it the
   same way.

Simulate the stack in a scratch clone first: for each pull request, its merge base with its base
branch now and with `main` after the merges below it, which must match, and whether each merge is
clean. This worked for a stack of four on 2026-10-08. A placeholder left for after approval forces a
second approval just the same, so fill every one before review.

**After a rebase merge of the lower branch, `git rebase main` on the upper branch is clean.** GitHub
rewrites every commit id when it rebase merges, but each commit's diff is unchanged, so git
recognizes those commits as already on `main` and skips them. A squash merge replaces them with one
combined commit that matches none of them, which is why the rest of this section exists.

**Record every branch tip before you start.** Two steps below need them, and both are unavailable
once the branches are gone:

```bash
for n in <pr numbers>; do
  gh pr view "$n" --json number,headRefOid --jq '"\(.number) \(.headRefOid)"'
done
```

**Retarget the child to `main` before merging its parent.** GitHub does *not* retarget a stacked
pull request on its own when its base branch is deleted. Merging with
`gh pr merge --squash --delete-branch` **closes** the child instead, and a closed pull request whose
base branch no longer exists cannot be reopened or retargeted. The branch survives, but the pull
request has to be created again under a new number, losing its review history. So, for each pair,
in this order:

```bash
gh pr edit <child-pr> --base main          # first, while the parent branch still exists
gh pr merge <parent-pr> --squash --delete-branch
```

**Then rebase onto `main`, naming the old base as a commit, not a branch name.** The upper branch
still carries the lower branch's pre-squash commits, so `git rebase main` replays content that is
already on `main` and conflicts on every commit of it. Merged branches are deleted, so
`origin/<old-base>` is gone the moment anyone runs `git fetch --prune`.

**The old base is the tip your branch was actually created from**, which is not necessarily the tip
that got merged. In a stack of three or more, each branch is rebased in turn, so by the time you
reach the third, its parent has a *new* tip — and passing that new tip replays the whole stack's
history onto `main` again. It does not conflict; the branch quietly ends up with every earlier edit
applied twice. Use the tip you recorded before any of this started:

```bash
git fetch origin --prune
git rebase --onto origin/main "$OLD_TIP_OF_THE_PARENT_BRANCH" <your-branch>
git push --force-with-lease origin <your-branch>
```

**Check the diff before merging**, every time: `git log --oneline origin/main..HEAD` should show only
your own commits, and `git diff --stat origin/main...HEAD` only the files your branch touched. If an
earlier branch's files are in it, the replay picked up commits that were already merged —
`git reset --hard <your recorded tip>` and start again with the right base.

### Repository settings we default to, and why

Each project's `CLAUDE.md` records its actual settings. These are the defaults and their reasons.

- **`main` is protected, with no bypass actors**, so "branch first" is enforced rather than
  remembered.
- **A pull request is required; approvals are not.** The review gate is the test-list conversation,
  which happens before code exists. Requiring a second human on a two-person repository would block
  on availability rather than improve review.
- **Unresolved review threads block merge, and the author may resolve a thread once they have
  answered it.** Leaving it to the reviewer alone would bring back the wait on one person that the
  approvals rule avoids. Answer first — an unanswered thread that disappears is worse than one that
  blocks.
- **Merged branches are deleted.**
- **Required status checks are added once CI exists**, and updated when a check is renamed —
  otherwise pull requests block on a check that can never run again.
