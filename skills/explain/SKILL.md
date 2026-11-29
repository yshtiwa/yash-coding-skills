---
name: explain
description: Walk the user through the change just built, as a step-by-step page with the real code and a question per step, and check they can answer for it in review. Use after /build or /bugfix, or when the user says "explain this change", "what did you build", or "you lost me".
---

# Explain

The user did not type this code, but their name is on it and a reviewer will
ask them about it. This step makes the change theirs. A summary does not
replace it.

The user learns from pictures and full sentences, and is not a programmer.
So the explanation is a page they open on a big screen and go through at
their own speed: one step at a time, each with the file, the real code, the
hard lines in plain words, and one question. The page is drawn by a script
beside this file, `build_walkthrough.py`, which checks every piece of code
against the file it came from, so nothing on the page is invented.

## 0. Start from what they know

Read `.agent-notes/learning-notes.md` if it exists: what the user has
already shown they understand, and what was corrected before. Every other
idea is explained from zero on the page.

## 1. Plan the steps

Look at the real diff (`git diff HEAD` and new files) and the ticket. Plan
four to seven steps:

- **In the order the data moves,** not the order of the files. Start with the
  smallest complete version: one input, what happens, one output, using the
  example this change was proven with.
- **One idea per step.** A step shows at most 30 lines of code; a step with
  20 is better. A step may have no code when it only sets up an idea.
- **Cover what a reviewer will ask about:** the main logic, what happens
  when the input is bad or missing, and how we know it works (the test or
  the proof). Plumbing a reviewer would skim gets one sentence, not a step.

## 2. Write the walk-through

Write `.agent-notes/NN-walkthrough.json` in the shape of
`walkthrough-template.json` beside this file.

- **The picture:** the stages the data passes through, each marked as
  already there, added by this change, or coming later.
- **Each step,** in this order: why this step exists (the problem); what the
  code does about it; the file and the code, copied exactly; then the hard
  lines.
- **Hard lines:** any line a newcomer could not read aloud and explain. A
  loop written on one line, a lookup by a pair of values, a function passed
  as a value, an unusual symbol. For each: what it means in plain words, and
  why it is written that way. Two to four per step is usual.
- **Trade-offs, what it does not do yet, and the words used.**

Rules for the writing:

- **Plain words and full sentences.** Explain a technical word the moment it
  appears, and list it under the words. Spell out short forms.
- **Why before what.** The reader should feel the problem before seeing the
  code that solves it.
- **Nothing invented.** Code comes from the files. Examples come from the
  tests or the proof. If the files do not say why, say so; do not guess.
- **Nothing private** that the project's rules keep out of documents. Only
  made-up example data.

### The questions

One question per step that has code; at least three in all. Mix the four
kinds across the page:

1. What does this part do?
2. Why this way and not another?
3. What happens if the input is bad, empty or missing?
4. How do we know it works, and is not only passing the tests?

Each question has three or four options and exactly one right answer.

- A wrong option is a mistake a newcomer would really make, not a joke.
- Every option says why it is right or wrong. The reader sees that sentence
  the moment they pick it, so write it to teach.
- The wording must not give the answer away: the right option is not always
  the longest, and it does not repeat a phrase from the step that the others
  lack.
- The answer must come from understanding the step, not from recalling a
  name on the page.

## 3. Build the page and open it

```
python3 <this skill's folder>/build_walkthrough.py \
  .agent-notes/NN-walkthrough.json --out .agent-notes/NN-walkthrough.html
```

Make sure `.agent-notes/` is in the repo's ignore file. If the script
refuses, it says what is wrong: fix the walk-through and run it again. Do
not change the code in the repo to make the page build.

*Done when* the script prints the number of steps, questions and hard lines.

Open the page (on a Mac, `open .agent-notes/NN-walkthrough.html`) and tell
the user, in these words or close to them:

```
Your walk-through is open: <path>
Go through it one step at a time. Each step has a question, and a box for
anything that is unclear. At the end, press "Copy my results" and paste
them here. You can also ask me anything here at any point.
```

Then stop and wait. Do not ask the questions in the chat as well.

If the user would rather not use a page, or no browser is at hand: go
through the same steps in the chat, one step and one question at a time,
asking before telling.

## 4. When the results come back

The user pastes their results: how each question went, the questions they
wrote, and the change in their own words.

- **Their questions first.** Answer each one plainly, pointing at the file
  and line. If the answer needs a picture, add a step to the walk-through
  and rebuild the page.
- **A question they got wrong first, or asked to be shown:** explain that
  part again in different words, with more background first. Then ask one
  short follow-up in the chat to check it landed. This is not an exam.
- **They could not follow a step because the code is hard to follow:** that
  is a fault in the code. Note it. At the end, go back to `/build` step 3 to
  simplify that part once, then rebuild the page for only what changed. If
  it is still hard to follow, stop with a decision card.
- **Their own words are missing or one line:** ask for two or three
  sentences before going on. The reviewer will ask them, not the page.

## "You lost me"

Whenever the user says they are lost, or asks for it plainly: say the last
thing again in three short parts. More background first. Then simpler words.
Then the terms it used, each defined. If it was a step on the page, rewrite
that step and rebuild.

## 5. Write it down

- In the ticket, under `## What I can say about this`: two or three sentences
  in the user's own words, taken from what they wrote on the page. Short,
  casual, first person. Edit their words; do not replace them.
- In `.agent-notes/learning-notes.md`: one line on what they showed they
  understand and one on anything that was corrected. Evidence only, no
  praise.
- Save the diff fingerprint (standards section 6) in `.agent-notes/` as
  `NN-explained.txt`.
- Set the ticket's `Progress:` to `explained`.

Do these only after the results have come back. A page that was built but
not gone through is not an explanation.

## Finish

Be honest about how it went. If two or more questions needed the full
explanation, offer one more pass on those parts before moving on.

```
Explained: <ticket title>
Walk-through: <path to the page>
Right first time: <n> of <total>. Worth re-reading: <steps, or "nothing">
Next step: package it for review.
Type this: /pr
```
