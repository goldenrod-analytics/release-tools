> **Copied from `goldenrod-analytics/house-style` at commit 52debbe.** Edit it there, not here; this copy is overwritten by `sync.py`.

# Writing style

How we want prose written in our projects — documentation, design specs, review
comments, PR descriptions, commit messages, and anything else a person reads. The aim is
text that is easy to read the first time, prompts fewer clarifying questions, and needs
less editing before it is committed.

**This includes conversation, not only committed files.** Answering a question in
chat, explaining a calculation, walking through a decision, proposing options —
all of it. That is worth stating because the list above reads like a list of
artifacts, and the exclusion was never intended.

**Conversation is where it matters most**, for two reasons. It is by far the
largest volume of prose our projects produce, and it is the only kind nobody
reviews before it is read — a badly-led paragraph in a design document gets
edited, while the same paragraph in an answer just costs the reader the time.
Explanations given in chat are also where decisions actually get made, so an
answer that is hard to follow does not merely irritate; it produces a decision
made on a misreading.

This applies to Claude's writing and to ours. It is a living document; add components as
conventions surface — in `house-style`, which holds the one copy that gets edited. Each project
carries a copy of this file, and changes made there are overwritten by the next sync.

---

## Plain language over jargon

Write so a reader coming to the text cold — a teammate, or the original author a year
later — understands it without decoding. **Do not assume a term is "known" just because it
appeared in a document we wrote.** The author will not remember it in a week either, and a
reader who was not in the conversation never had it.

Guidelines:

- **Say what a named thing *does*, not just its name.** When you reference a rule, a field,
  a mechanism, or a mode, explain it in the same sentence. Don't make the reader hold an
  undefined label and hope it's explained later.
- **Prefer the plain word to the insider one** when they mean the same thing. Don't make
  the reader translate.
- **One idea per sentence.** Most re-reads and clarifying questions come from a single
  sentence that stacked three concepts into one clause. Break it up.
- **Expand a coined phrase or acronym the first time it appears — even our own.** Give the
  meaning, then the shorthand in parentheses if you'll reuse it.
- **Define a term where it's used, not elsewhere.** A reader should not have to hunt for a
  glossary or scroll to another section.
- **Cross-references count as names too.** "See §5" or "this is what F4 is for" makes the
  reader look something up before your sentence resolves. Say what lives there: "the section
  on the cache mechanism (§5)." The number is a locator, not the thing's identity.
- **Terseness is fine only for vocabulary the reader definitely already holds** — not
  merely because we defined it once. When unsure, expand. A few extra words now is a good
  trade against a clarifying question later.

Being clear usually makes the text a little longer. That is the correct trade. Length is
not the cost to minimize; re-reads and back-and-forth are.

### Example (from an actual review edit)

**Too terse:**

> Projected slices excluded from the suppression guardrail (§2) — projected ≠ imputed, and
> counting future climatology days would suppress spuriously.

**Plainer:**

> Future ("projected") days don't count toward the data-quality alarm that suppresses
> alerts (§2). That alarm is for too many *failed* weather fetches; projected days are
> normal forecast placeholders, so counting them would trip it every night.

The plainer version spells out what the "suppression guardrail" is instead of naming it,
splits the compressed clause into two sentences, and drops the `≠` shorthand. It's longer,
and it's the one a reader understands the first time — and still will a year from now.

---

## Avoid long noun strings

A noun string (or noun stack) is a chain of nouns piled up as modifiers — like
"shifted-prediction-notify question." The reader has to work out which noun modifies which
before the phrase resolves. Unpacking the chain into a short phrase built around a
preposition or a verb reads far more easily, even when it takes more words.

- **When three or more nouns stack up as modifiers, unpack them** — reach for "of," "for,"
  "when," or a verb to show how they relate.

### Examples from real reviews

Each is longer than the stack it replaces, and each reads more easily. Add to this list as
more surface in review.

1. **A question stacked in front of a noun** — unpack it into an actual question with a verb.

   > **Noun stack:** the shifted-prediction-notify question
   >
   > **Unpacked:** the question of how to notify when a prediction shifts

2. **A condition and its outcome both crammed ahead of the noun** — lead with the condition
   ("when … is refused"), then ask the plain question.

   > **Noun stack:** what HTTP status/body a refused second-same-file download returns
   >
   > **Unpacked:** When a second download of the same file is refused, what HTTP status/body
   > is returned?

   "refused second-same-file download" forces the reader to resolve four modifiers before
   reaching the noun — it's a *download*, of the *same file*, for the *second* time, that was
   *refused*. Naming the condition first means nothing has to be held in suspense.

---

## Metaphor comes after the plain statement, never instead of it

Words like *load-bearing*, *blast radius*, or *the primary interface* are pictures standing
in for a plain fact. They read well **once the reader already holds the fact** — and read as
fog before that. State the fact first, then reach for the metaphor if it adds something.

- **Plain first, picture second.** "The mechanism the cloud job actually depends on" — *then*
  "it's the load-bearing wall here," if you want the image at all. A reader who doesn't share
  the picture is left holding nothing.
- **A metaphor is never the only version of a claim.** If deleting the figure of speech would
  leave the sentence meaningless, the sentence never made its point in plain words to begin
  with.
- **Do not use "land" as a verb.** "The re-run should land the published numbers" is a picture
  standing in for a plain fact. Say *reproduce*, *match*, or *reach*. Taking the word out of a
  document does not record the preference, which is why it is written here as a rule.

---

## A lead sentence has to work before the paragraph does

Our documents are written as a bolded claim followed by the paragraph that supports it,
and they get read that way too — somebody looking for one decision skims the bolded lines
and stops at the one they want. So a lead sentence that only makes sense *after* you have
read what is underneath it fails twice: it tells the skimmer nothing, and it makes the
careful reader hold an unresolved phrase while the explanation catches up.

**The test:** cover the paragraph and read the lead alone. If it no longer says something
a stranger could act on, it is a label for the claim rather than the claim.

This is close to the metaphor rule above, and not the same. A metaphor is one way to fail
it. A compressed technical phrase fails it just as badly, and that one is harder to catch,
because undefined precision sounds more rigorous than a bad picture rather than less.

**The fix is nearly always the same:** say what happens, in the words the document has
already taught the reader.

### Examples, each from a real edit

1. **A metaphor standing in for the whole rule.**

   > **Before:** One door per job, and no second door to the unchecked path.
   >
   > **After:** One public function per job, with no unchecked variant beside it.

   The doors were the only statement of the rule anywhere in the paragraph. Nothing in the
   library is called a door, so a reader has to guess whether it means a module, a
   function, or an entry in the public namespace — and the second half names "the
   unchecked path", which the document had not defined yet.

2. **Precise words, none of them yet defined.**

   > **Before:** The reduction is faithful on the interior of a stage and normalises a
   > boundary state to the later stage.
   >
   > **After:** Turning a stage and a banked age into a single offset loses nothing while
   > a cohort is partway through its stage.

   Four terms doing work the reader cannot follow: which reduction, faithful to what, what
   the interior of a stage is, what a boundary state is. Every one of them is accurate.
   That is the trap — this reads as more careful than the doors above, and it is less
   readable.

3. **A riddle where a plain noun would do.**

   > **Before:** The split is for the caller that is not a person.
   >
   > **After:** The split is for callers that are programs rather than people.

   Defining a category by what it is not makes the reader work out what it *is* before the
   sentence can start. Naming it directly costs two words.

4. **A picture that cancels itself out.**

   > **Before:** A value produced by this library and then frozen is a regression test
   > wearing a test's clothes — useful, and verifying nothing about correctness.
   >
   > **After:** A value produced by this library and then frozen records what the code did
   > on the day it was frozen: worth having, because it catches an unintended change, and
   > no evidence at all that the number was ever right.

   A regression test *is* a test, so the disguise has nothing to hide behind and the image
   says nothing. The real point was stranded after the dash, where a skimmer would never
   reach it.

---

## A status summary is sentences, not table cells

When reporting where work stands, what is left, or what comes next, write each item as one
or two full sentences: what the thing is, what it does, and whether it is written, run,
both or neither. Labels borrowed from our own documents ("method 1", "the cleaning script",
"P-007") count as jargon under the plain-language rule above, and need their meaning in the
same sentence.

**Tables are where this rule breaks most.** A cell has room for a label and not for its
explanation, so the explanation is what gets squeezed out. Keep tables for short facts that
need no explaining, such as dates, counts and file names. Anything a reader has to
understand before they can decide goes in bullets with whole sentences.

The reader this matters most for is the one who wrote the plan and has been away from it for
three weeks. They remember the shape of the work, not its labels.

### Example (adapted from an actual status review, with the project's details changed)

> **Before** (two cells of a status table):
>
> | Objective | Left |
> | --- | --- |
> | Readers and refactor | … The cleaning script for all five sites. |
> | Habitat maps | … Method 1 drafted on site B. Its change maps follow the old direction. |
>
> **After:**
>
> - **The cleaning script** is one Python script that reads every site's raw survey files with
>   the reader functions, checks them against the table of visits, and writes the cleaned
>   tables to `outputs/`. Not written yet. Once written, running it on all five sites takes
>   minutes.
> - **A corrected version of the original method ("method 1") is drafted on site B.** Its change
>   maps compare this year's plant cover with last year's. At the last review meeting the
>   reviewers asked instead for this year's cover to be shown on its own, as present, absent or
>   not surveyed, and for the year-on-year comparison to move to a separate map. So the change
>   maps need redoing; its cover maps are fine.

"The cleaning script for all five sites" did not say whether the script was to be written or
run. "Follow the old direction" pointed at a decision the reader had to go and find, and did
not say what the maps show or what has to change. Both cells were accurate. Neither could be
acted on.

---

## Prefer active voice

*(Stub — replace this with a real before/after example when one comes up.)*

Prefer active voice: name who does the action, rather than leaving it implied. Passive voice
is fine when the actor is genuinely unknown or beside the point, but it should be the
exception, not the default.

---

## Show the call, not just the concept

When explaining a calculation, an output shape, or a choice between two designs,
**show what the caller would type and what comes back.** Narrative alone makes the
reader rebuild the concrete case in their head before they can judge it — and if
they rebuild it differently from what you meant, the disagreement is about
different things.

This applies hardest to the two places abstraction creeps in: describing an output
by naming its properties rather than showing one, and describing a design option
without showing the call site it would produce.

### Example (from an actual exchange)

Asked what a "dense stage index" was, the first answer described it: one value
per day, meaningful for a single cohort, reserving a value for unknown. All true,
and the reader still could not picture it. The second answer showed it:

> For a ladder of egg / instar1 / instar2 / pupa / adult, and six days of
> cumulative totals `[0, 60, 120, 180, nan, 400]`:
>
> | output | value | shape |
> | --- | --- | --- |
> | stage index | `[0, 0, 1, 2, -2, 4]` | `(6,)` — one per day |
> | crossings | `[2, 3, 5, 5]` | `(4,)` — one per boundary, time gone |
> | stage distribution | — | `(6, 5)` — days by stages |
>
> So "dense" is about which axis survives.

The table does the work the three paragraphs before it could not, because the
reader can see that the time axis is length 6 in one row and absent in the next.

### The same for a choice between designs

Do not describe two options and ask which. Write the call each one produces:

> **What I built** — the caller slices first:
> ```python
> summer = stage_distribution(cumulative[120:180], params=ladder, cohorts=c)
> ```
>
> **The alternative** — an argument naming the times:
> ```python
> summer = stage_distribution(cumulative, params=ladder, cohorts=c, at=range(120, 180))
> ```

Six lines, and the trade is visible: one needs no new concept, the other needs an
argument with its own rules about ranges, emptiness and whether a single day keeps
its axis.

**Where the numbers come from matters.** Run the code and paste what it returned,
rather than writing what it ought to return. An invented example that is subtly
wrong is worse than none, and our working agreements refuse manufactured values
in tests for the same reason.
