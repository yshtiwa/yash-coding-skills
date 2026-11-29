---
name: explain
description: Draw a step-by-step page that explains a change or a part of the code, with the real code, the hard lines in plain words, and a self-check question per step. Optional, at any time. Use when the user says "explain this", "what did you build", "walk me through it", "you lost me", or types /explain, with or without a ticket number.
---

# Explain

A page that explains code to someone who may not read code. It shows the
change one step at a time: what was done and why, the file, the real code,
the hard lines in plain words, and one question to check the step landed.

This step is **optional**. Nothing waits on it: no ticket state changes, and
`/pr` does not need it. Other skills offer it at each milestone; the user
can also ask for it at any time. The page is the whole explanation. The user
reads it on their own, and nothing has to come back to the chat.

The page is drawn by a script beside this file, `build_walkthrough.py`. It
checks every piece of code against the file it came from, so nothing on the
page is invented.

## 1. What to explain

- **`/explain` alone:** the latest change. The uncommitted diff
  (`git diff HEAD` and new files) if there is one; otherwise the last commit.
- **`/explain NN`:** ticket NN's change, from its diff or its commits.
- **`/explain` with a file, function or topic:** that part of the code as it
  is now.

Name the page after what it covers: `NN-walkthrough` for a ticket, or a
short slug otherwise.

If `.agent-notes/learning-notes.md` exists, read it: what the user already
understands. Every other idea is explained from zero.

## 2. Plan the steps

Four to seven steps:

- **In the order the data moves,** not the order of the files. Start with the
  smallest complete version: one input, what happens, one output, using the
  example the change was proven with.
- **One idea per step.** A step shows at most 30 lines of code; 20 is
  better. A step may have no code when it only sets up an idea.
- **Cover what matters most:** the main logic, what happens when the input
  is bad or missing, and how we know it works (the test or the proof).
  Plumbing gets one sentence, not a step.

## 3. Write the walk-through

Write `.agent-notes/<name>.json` in the shape of `walkthrough-template.json`
beside this file.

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

One question per step that has code; at least three in all. Mix the kinds:
what does this part do; why this way and not another; what happens if the
input is bad, empty or missing; how do we know it works.

Each question has three or four options and exactly one right answer.

- A wrong option is a mistake a newcomer would really make, not a joke.
- Every option says why it is right or wrong. The reader sees that sentence
  the moment they pick it, so write it to teach.
- The wording must not give the answer away: the right option is not always
  the longest, and it does not repeat a phrase from the step that the others
  lack.

## 4. Build the page and open it

```
python3 <this skill's folder>/build_walkthrough.py \
  .agent-notes/<name>.json --out .agent-notes/<name>.html
```

Make sure `.agent-notes/` is in the repo's ignore file. If the script
refuses, it says what is wrong: fix the walk-through and run it again. Do
not change the code in the repo to make the page build.

*Done when* the script prints the number of steps, questions and hard lines.

Open the page (on a Mac, `open .agent-notes/<name>.html`). Then, in the same
reply, give the next step, worked out the way the `next` skill does. Do not
wait for the user to finish the page.

If the user would rather not use a page, or no browser is at hand: go
through the same steps in the chat, one step and one question at a time.

## Questions and "you lost me"

The user may ask about the page in the chat at any time. Answer plainly,
pointing at the file and line. If the answer needs a picture, add a step and
rebuild the page.

When the user says they are lost: say the last thing again in three short
parts. More background first. Then simpler words. Then the terms it used,
each defined. If it was a step on the page, rewrite that step and rebuild.

If a part cannot be explained simply because the code itself is hard to
follow, say so: that is a fault in the code, worth a note for the next
`/build` or a small ticket.

## Finish

```
Walk-through: <path to the page>
Covers: <the change or the part of the code, in one line>
Next step: <what the next skill would say, in plain words>
Type this: /next
```

Replace `/next` in "Type this" with the exact command the next step needs
(for example `/pr`), when you know it.
