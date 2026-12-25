---
name: deeper
description: Turn a task into a deeper version of itself, not a bigger one, before doing any of it. Answers four questions about how a top professional in that field would handle the task (what they would do that was not asked for, what original sources they would start from, the exact methods and tools, how we would know the result is right), rewrites the request to ask for exactly that, then waits for the go-ahead.
disable-model-invocation: true
---

# Deeper

The user has a task and suspects that the way they asked for it will get an average result. They want the same task done the way the best person in that field would do it. In this turn you show them what that looks like and hand back a better request. No work on the task happens until they say go.

## Deeper, not bigger

This is the line that decides everything else.

- **Bigger** is more scope: more sections, more features, more topics, a second deliverable.
- **Deeper** is the same deliverable on better foundations: closer to the source, a sharper method, a real check that it is right.

Test every item you are about to suggest: does it make the thing they asked for more correct or more useful, or is it a second thing? A second thing gets dropped. If it is something the user would be sorry not to hear about, it gets one line at the end, offered as separate work.

Example, for "summarize our churn last quarter". Bigger: add a forecast and a competitor comparison. Deeper: compute churn from the raw subscription events instead of copying the dashboard number, split it by signup cohort because a blended rate can hide a bad cohort, and reconcile the count against billing.

## Step 1: pin down the task and the field

The task is whatever came with the invocation. With none, it is the most recent request in the conversation. If you cannot tell which task is meant, ask one question and stop.

Name the field and the kind of professional whose standards decide whether the result is good. Be specific: "a forensic accountant", "an SRE who has been on call for a payment system", not "an expert".

Then look before you answer. Take a short, read-only look at what the task touches: the file, the repo around it, the columns of the data, the document. Answers written without looking come out generic, and generic is what the user is trying to get away from. Keep it to a look: no edits, no new files, no commands with side effects, no agents started on the work. A handful of reads and a minute or two is the budget, because the user is waiting for a plan, not a result. Seeing whether a tool is installed is worth one command. Reading a library's source to confirm a setting, or reading the papers, is the work itself and comes after the go-ahead; until then say "to confirm" next to anything you have not checked.

## Step 2: answer the four questions

Keep each answer to a few items, every one about this task. An item that would fit any task in the field is filler; cut it.

Each item is one or two sentences: the move and why it matters here. The fine detail (exact parameters, the full list of test cases, search strings) goes in the rewritten request and nowhere else. Saying it in the answers and again in the rewrite doubles the reading for no gain, and the rewrite is the part the user will edit and keep.

1. **What a top professional would do here that was not asked for.** The moves that separate the best from the competent: the question they would settle first, the check others skip, the failure they have been burned by. Two to four items, each with the reason it changes the result.

2. **What original information they would start from.** Name the actual sources: the raw export instead of the dashboard, the code and its commit history instead of the README, the statute or ruling instead of the article about it, the paper's tables instead of its abstract, the customer's own words instead of the persona document. For each one say where it is: already here (give the path), reachable with a tool you have, or something the user has to supply. Say which summaries you would not rely on.

3. **The exact methods and tools.** Names, not categories: "git bisect", "a difference-in-differences comparison against the unaffected segment", "py-spy". Prefer what this session or machine already has, and check when checking is cheap. Mark anything that needs installing or access. If you do not know what people in the field really use, look it up or say so. An invented tool name is worse than an honest gap.

4. **How we would know the result is right.** Checks that can fail: a test that is red without the fix, a total that reconciles with an independent source, a second method that has to agree, a claim traced to the page it came from. Say what result would show the work is wrong. "Review it carefully" is not a check.

## Step 3: rewrite the request

Write the request the user would have written had they known all of the above.

- In their voice, first person, same deliverable.
- Self-contained: it should work pasted into a fresh conversation, so it carries the paths, names and context it needs.
- It says what to produce, what to start from, how to do it, which checks must pass, and to report the outcome of each check.
- Tight. Two to three times the length of the original is plenty; a page-long request has become bigger.

Put it in a code block so it is easy to copy and edit. Where an item depends on something only the user can supply or decide, list it as an open question under the rewrite instead of guessing.

## Step 4: stop

End by asking for the go-ahead, and do nothing more this turn. The user asked to see the plan before effort is spent on it; starting "just the first part" takes that choice away.

When they answer:

- **Go**: do the rewritten request as written, checks included, and report what each check showed, including the ones that failed or could not be run.
- **Changes**: apply them, show the request again only if it changed a lot, then proceed as they said.
- **The original after all**: do the original.

## Shape of the reply

```
**Task:** <one line, as you understood it>   **Field:** <the professional>

**1. What a top professional would add**
- ...

**2. What they would start from**
- ...

**3. Methods and tools**
- ...

**4. How we'd know it's right**
- ...

**Rewritten request**
<code block>

**Open questions** (only if there are any)

**Left out on purpose** (only if you dropped something they may want as separate work; one line)

Go ahead with this?
```

Reply in the user's language, keeping tool and method names as they are written. Use plain words. Outside the rewritten request, aim for 250 to 350 words in total. The user reads this before every deep task, so a reply that takes five minutes to read defeats it. When it runs long, the usual cause is detail that belongs in the rewrite, or a fifth and sixth item that are less sharp than the first three.

## When there is little to deepen

Some tasks are what they are: rename a file, fix a typo. Say so in a line, name the one check worth doing if there is one, and ask whether to just do it. Padding a small task to fill the template is the bigger-not-deeper mistake in another form.
