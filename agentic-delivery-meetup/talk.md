# Agents do the typing; I decide how it is checked

Guardrails, feedback loops and checks for AI-assisted delivery

Slides as [PDF](talk.pdf) and [PowerPoint](talk.pptx); the same talk as a [web page](https://kristjanhs.github.io/talks/agentic-delivery-meetup/).

## 1. Agents do the typing; I decide how it is checked

![Slide 1: Agents do the typing; I decide how it is checked](slides/slide-01.png)

The claim of this talk: agents do the typing; I decide how their work is checked.

I do not pitch speed. I pitch guardrails, feedback loops and checks you can count, because speed without them only moves the rework later.

Every example comes from my own personal projects, so each claim can be followed back to the check behind it.

<details><summary>Slide text</summary>

- Guardrails, feedback loops and checks for AI-assisted delivery
- Kristjan Sillmann

</details>

## 2. Coding in a different way

![Slide 2: Coding in a different way](slides/slide-02.png)

I could read code but had stopped writing it, so I came back as the reviewer of an agent rather than as its typist.

That position forced the question this talk answers: if I do not read the implementation, what do I read instead?

My answer is a process I own: plans, critiques, rules, tests and using the running app.

<details><summary>Slide text</summary>

- I could read code, but I had stopped writing it long ago.
- I came back to building software in a different way.
- Agents do the typing now; my part is deciding how their work gets checked.

</details>

## 3. The trust question

![Slide 3: The trust question](slides/slide-03.png)

Not reading the code is the honest starting point for most managers adopting AI coding, and for many developers by now too.

The answer is not that I trust the agent; it is that every claim the agent makes meets a check I own.

Hold me to it: after each story, ask which check would have told me I was wrong.

<details><summary>Slide text</summary>

- I build applications with AI agents, and I do not read the code they write.
- If I never read the code, what makes the agent's work trustworthy?
- And am I still the one making the decisions?

</details>

## 4. Five steps I can own without reading code

![Slide 4: Five steps I can own without reading code](slides/slide-04.png)

Five steps I own without reading code: plan, critique, rule, test, use.

Each step produces something I can open and judge: a document, a ranked list, a file, a red or green run, a screen.

A passing gate is a claim, and claims need falsifiers, so every green check turns into a question: what did this actually execute?

<details><summary>Slide text</summary>

- Can a process I own stand in for code I cannot read?
- This talk is about where that process reached, and where it did not.
- The process I own
- 1   Plan: a document I can open
- 2   Critique: weak points ranked
- 3   Rule: an instruction file that loads for the files it covers
- 4   Test: fails when a rule is broken
- 5   Use: try the running app yourself
- the question
- Is that enough to trust the result?

</details>

## 5. Which rung are you on?

![Slide 5: Which rung are you on?](slides/slide-05.png)

The ladder names each rung after what you hand the agent: a question, a snippet, a task, a plan, a policy, a process.

It maps where the checking happens; it is not a ranking of skill or of how much code an agent writes.

Answer for an ordinary week, not your best day; the bracket marks where I expect most hands.

For a team lead the useful question is which rung the team works on, because each rung needs a different check.

<details><summary>Slide text</summary>

- Each rung is named after what you hand over, not how much code you write. Answer for an ordinary week, not your best day. Hands up, one rung at a time: which do you hand the agent most days?
- most hands expected here
- asking
- suggesting
- delegating
- planning
- configuring
- governing
- what you hand over
- a question
- a snippet
- a task
- a plan
- a policy
- a process
- you're here if…
- you paste code in and out of a chat
- an editor finishes the line as you type
- you name a task and read the list of changes
- you approve a plan before any code
- standing rules and automatic checks load before the agent starts work
- you review the whole process, not each change

</details>

## 6. Planning the next move

![Slide 6: Planning the next move](slides/slide-06.png)

Read the table down, not across: find the column that sounds like your week, then take its bottom cell as the next move.

Every next move is the same move in a new place: take a check that lives in someone's head and put it in a file or a gate.

The climb is not smooth: for me the first rungs came close together, and the plan rung came much later.

<details><summary>Slide text</summary>

- Now that you know your current rung – what is your next move?
- asking
- suggesting
- delegating
- planning
- configuring
- governing
- what you hand over
- a question
- a snippet
- a task
- a plan
- a policy
- a process
- you're here if…
- you paste code in and out of a chat
- an editor finishes the line as you type
- you name a task and read the list of changes
- you approve a plan before any code
- standing rules and automatic checks load before the agent starts work
- you review the whole process, not each change
- the next move
- move the working prompt into a file
- hand over a whole task, not a line
- write the plan before the task, not after
- move the standing rules into config
- add a check that fails when the agent ignores a rule
- write a gate that fails when the process breaks
- Left to right is the order I climbed. Read down the one column that sounds like your week.

</details>

## 7. Rungs 5–6: a policy and its gate

![Slide 7: Rungs 5–6: a policy and its gate](slides/slide-07.png)

Both rungs run in ai-coding-journey, the private repo this talk is built from. At rung five the policy lives in the repo: I ask for hype in one sentence and the writing rule swaps in evidence, without my repeating the rule in the prompt.

At rung six /impag hands the agent a plan file, and the agent works through it without stopping to ask; it breaks its own new test on purpose before it trusts the green.

A gate that has never failed proves nothing; red first, then green, is what makes the green mean something.

The same run ends with /sweep: every security and policy scanner, one table, the worst finding on top.

<details><summary>Slide text</summary>

- What is the item that YOU hand over to your coding agent most days?
- That's your rung.
- The same agent in a real repo: CLAUDE.md, rules that load by path, /impag to carry out a written plan, /sweep to run every scanner
- 5  configuring  ·  Claude Code, ai-coding-journey
- 6  governing  ·  Claude Code, ai-coding-journey
- /context
- In content/atoms/governing--
- the-agent-meets-the-gate.md,
- add a sentence after "addressed
- to the build." calling this
- setup a game-changer. Then name
- the rule that shaped your edit,
- in one line.
- /impag docs/plans/
- atom-total-minutes.md
- code -> RED -> GREEN
- -> review -> archive
- /sweep  -> 8 scanners, one table
- A gate that has never failed proves nothing: I break it before you trust the green.

</details>

## 8. help me debug the cursor ide problem: Both Write and…

![Slide 8: help me debug the cursor ide problem: Both Write and…](slides/slide-08.png)

The agent's write tool reported success while the files on disk stayed unchanged.

The component reporting the outcome was the component with the defect, so it reported what it intended, not what happened.

I believed that report for longer than I like to admit, because nothing outside the tool was looking.

The lesson for any team: a tool's own success message is a claim, not evidence.

<details><summary>Slide text</summary>

- asking · test + use
- “help me debug the cursor ide problem: Both Write and StrReplace tools are failing (returning success but not making changes).”
- – My own question to a chat model

</details>

## 9. Checks I could run without writing code

![Slide 9: Checks I could run without writing code](slides/slide-09.png)

None of these checks needs code: each reads something the tool that made the change did not produce.

Modification time, a diff, a terminal the agent does not control: three outside views of one claim.

Ask who is telling you the change landed, and whether you have ever checked that claim from outside the tool.

<details><summary>Slide text</summary>

- asking · test + use
- What the agent reported
- What I could read from outside it
- The write tool: success
- The file's modification time
- The replace tool: success
- A diff of the file
- The shell: the same failure, whatever the command
- A separate terminal the agent does not control

</details>

## 10. Right by coincidence

![Slide 10: Right by coincidence](slides/slide-10.png)

Green before the fix and green after: a test suite checks what the code does, not why it does it.

The setting worked only because no folder matched the name; a review read the intent and caught it.

That is why review is a separate step from testing in my process, not a nice extra.

The fix, with the review finding in its message: https://github.com/KristjanHS/learning-hands-on-llm/commit/e296fdd280d20dc5993a8a3280056d8acd7fd766

<details><summary>Slide text</summary>

- planning · plan + critique
- A setting in my first learning project's build file was right for the wrong reason, and every test stayed green.
- It was meant to say: package nothing.
- It said: package only folders whose name starts with hands_on_llm. No folder had that name, so it was right by luck.
- A review caught it. The tests were green before and after the fix.

</details>

## 11. A plan I cannot open cannot be critiqued

![Slide 11: A plan I cannot open cannot be critiqued](slides/slide-11.png)

A plan I cannot open is a plan nobody can critique before the code exists.

Once the plan became a file beside the code, review could happen while changes were still cheap.

The part of a plan I re-read most is what it rejected, because the code can never tell me that.

In one plan, two of the three rejected options lost for being hard to read, not for failing.

<details><summary>Slide text</summary>

- planning · plan + critique
- Before: the plan lived inside the editor
- Later: the plan is a doc committed beside the code
- Kept in the editor's internal app data, not as files beside the code
- The chosen approach sits next to the alternatives it rejected
- No plans folder on disk I could open
- The code holds the design that won; the plan holds why the others lost
- Opaque database and cache files, not readable plan text
- Two of the three rejected options lost for being hard to read, not for failing
- Meant to live only on screen, with no supported way to reuse it
- The rejections are the part of the doc that gets re-read

</details>

## 12. The wind direction bug

![Slide 12: The wind direction bug](slides/slide-12.png)

Every wind between 337.5 and 360 degrees rendered as undefined, and no reader noticed.

Those bearings are a sixteenth of the compass, so the page still looked right to the eye.

The first boundary test caught it and the same change fixed it: finding what the eye never checked is the first job of a test.

The test, with the fix named in its comment: https://github.com/KristjanHS/dewpoint-ts/blob/e5b5ca5f7c1643ddf818d31f44cf6554a148f59d/lib/geo.test.ts#L50-L55

<details><summary>Slide text</summary>

- configuring · rule + test
- Every wind from between 337.5 and 360 degrees had rendered as undefined since a port to a new language, and no reader had noticed.
- The boundary case was the first thing the new test asked.
- It was the first thing that broke.
- The change that added the test fixed the bug in the same change.

</details>

## 13. The same correction, first a prompt, later a rule

![Slide 13: The same correction, first a prompt, later a rule](slides/slide-13.png)

Each of these started as words I retyped into a prompt every time the problem came back.

A prompt binds one session; a rule binds every session, and I no longer have to remember to say it.

For a team this is the cheapest guardrail there is: a correction you made twice belongs in a file, not in someone's memory.

The longest chain ends in a test: a value restated in a second place, fought by hand, then refused by a test that fails when a threshold value is typed again outside the file that owns it: https://github.com/KristjanHS/crash-dash/blob/508fa94d8f57f9e6de2d1d8e6a884e9f40624e9a/src/threshold-single-source.test.ts#L8-L12

<details><summary>Slide text</summary>

- configuring · rule + test
- First typed into a prompt, again each time
- Later a standing rule, written once
- Brevity: a plea for shorter answers, so the reply would not exceed a free tier's output limit
- One global rule now asks for short answers, so I stopped pasting the request
- Debugging: describe what the failing test asserts, then what the code does, before choosing which is wrong
- A rule loaded in every session: a likely explanation is only a guess, and every diagnosis comes with a test that could prove it wrong
- One value: asked twice to replace a hardcoded address with a name resolved by one function
- A standing rule: fewer places to change when a threshold moves, and never a threshold hardcoded into a comment or a test
- A reviewer: typed out in full in the prompt box, to be retyped for the next plugin
- Later, a reviewer agent file, with one line on when the tool should call it

</details>

## 14. The cost of instructions

![Slide 14: The cost of instructions](slides/slide-14.png)

The always-loaded instruction file is paid for on every task, including tasks it has nothing to say about.

My instinct was to add a line whenever something went wrong, and every addition taxed unrelated work.

So the design problem is subtraction: decide where each instruction lives, because the place decides who pays for it.

<details><summary>Slide text</summary>

- Context cost (Configuring stage)
- The one instruction file an agent reads at the start of every session:
- is paid for on every task, including tasks it has nothing to say about
- so every line costs something, even on work it never touches
- So the hard part is deciding what to leave out.
- So its design problem is subtraction.

</details>

## 15. Duplicated thresholds: only review caught the misses

![Slide 15: Duplicated thresholds: only review caught the misses](slides/slide-15.png)

An agent can follow a precise rule like never copy a threshold value; a vague keep it tidy it can only agree with.

Copies of one value went stale silently and only review caught them, so the defect depended on someone reading.

Now one file holds each value and a retune is a one-place edit: write the constraint where it can be checked.

<details><summary>Slide text</summary>

- governing · use + test
- An agent can follow a precise rule like "never copy a threshold value". A vague "keep it tidy" it can only agree with.
- Tuning values lived in the registry that owns them and again in docblocks, test fixtures, mock levels and plan prose.
- Every retune became a grep-and-replace sweep, and the copies I missed were found by review, not by anything failing.
- A standing rule now names the one file that may hold a value and forbids every restatement, the friendly ones included.
- One value, restated wherever it was documented
- After the rule: one place
- Retune the value where it lives
- One file holds each threshold value; copying it anywhere else is forbidden
- Sweep the docblocks, fixtures, mock levels and plan prose
- Review finds the copy the sweep missed
- a retune is a one-place edit
- every retune, by hand

</details>

## 16. A rule is an instruction, and an instruction is a request.…

![Slide 16: A rule is an instruction, and an instruction is a request.…](slides/slide-16.png)

A rule is a request: my banned-word list was politely ignored until the same list became a grep in the test suite.

Now a match fails the build, and I broke that check on purpose once to prove it could fail.

That is my answer to the trust question: a check that refuses the work, and that I have watched refuse.

<details><summary>Slide text</summary>

- governing · use + test
- “A rule is an instruction, and an instruction is a request. The banned-vocabulary list only became reliable once the same list existed as a grep in the test suite”
- – My write-up of my own site's content rule

</details>

## 17. A 100% score that checked the formatting

![Slide 17: A 100% score that checked the formatting](slides/slide-17.png)

A documentation pass graded its own output and gave itself 100%.

Its validator checked that 318 references resolved: a real property, but not the one the number sounds like.

An agent review of the same work found five concrete defects the pass had missed.

A passing gate is a claim only as wide as what it executed, so ask any score what its inputs were.

<details><summary>Slide text</summary>

- governing · use + test
- A documentation pass wrote six documents for a small Python tool, then scored itself 100%.
- Its validator checked that 318 references resolved: reference integrity, not whether the documents were true.
- The score's inputs were link resolution, a count of document types against a checklist, and a length limit.
- An agent review of the same work found five concrete defects; the pass had found none.
- The pass's own score: 100%
- looks like
- actually is
- The documentation is correct
- 318 references resolve
- set by  the same pass that wrote the documents
- link resolution, a document-type count, a line-count limit

</details>

## 18. Beliefs tested on live data

![Slide 18: Beliefs tested on live data](slides/slide-18.png)

I believed I knew why two feeds diverged, and walking the live data proved me wrong twice.

One feed had quietly died, and my staleness plans measured past gaps, which cannot see a feed that dies today.

I learned both from the walk's findings, not from the code: using the running system is a check anyone on a team can run.

<details><summary>Slide text</summary>

- governing · use + test
- I asked the agent to walk me through the scoring code step by step, in plain language, as if I understood none of it.
- The live data showed a feed that had quietly died, and my plans had missed it. Using the running system is a check I can run without reading the code.

</details>

## 19. Eleven of twenty rule changes reversed their author

![Slide 19: Eleven of twenty rule changes reversed their author](slides/slide-19.png)

Eleven of twenty changes to my instructions reversed or narrowed my own earlier rule or a tool default.

The rule file is not a list of settled truths; it is a log of my own corrections, with me on both sides.

That is the feedback loop: keep rules in version control, so each change of mind is reviewable and reversible.

<details><summary>Slide text</summary>

- What I thought: the rule file holds settled truths
- What it is: a log of my own corrections
- A survey of 20 changes to my instructions found that 11 reverse or narrow my own earlier rule or a default of the tool.
- A skill's auto-load became opt-in, an ignore file was retired as never implemented, and a check that blocked releases with uncommitted changes was removed.
- One reversal happened inside a design: a review pass killed the first version of a gate before it shipped.
- The rule file is a correction log, kept in git so every change of mind is on record.
- What the rule said first
- What I changed it to
- A skill that loaded itself on a trigger
- Opt-in only
- An ignore file the rules relied on
- Retired: it was never implemented
- The tool's default: start a new branch first
- Stay on the current branch

</details>

## 20. Checks that need no code reading

![Slide 20: Checks that need no code reading](slides/slide-20.png)

Three claims an agent's work makes, and three checks that need no code reading.

The file itself for the edit, a deliberate break for the test, the running app for the chart.

Each check needed me to name what would look different if the claim were false; that is the skill to teach a team.

<details><summary>Slide text</summary>

- What the agent's work claimed
- The check I ran, outside the code
- The edit landed
- The file's modification time, a diff, a separate terminal the agent does not control
- The test passes
- Break the check on purpose and watch it go red, then restore it
- The chart is right
- Use the running app and look at the chart

</details>

## 21. Summary

![Slide 21: Summary](slides/slide-21.png)

Agents do the typing; I decide how it is checked.

Every section is the same move: take a check out of someone's head and put it in a file, a test or a gate.

One thing to take back to your team: before you trust what an agent built, name the check that would tell you it is wrong.

<details><summary>Slide text</summary>

- Checking AI output · What a tool reports is a claim until I check it from outside the tool.
- Plan before code · Green tests missed a setting that was right by luck; a review caught it, and a plan in a file gets that review before any code.
- Rules in files · The jump came when my corrections became files that a test enforces.
- Context cost · Every instruction is paid for on every task, so each rule loads only where it matters.
- Enforcing rules · A rule is a request until a check refuses the work, and I have watched it refuse.
- Name the check · Before you trust what an agent built, name the check that would tell you it is wrong.

</details>

## 22. Questions

![Slide 22: Questions](slides/slide-22.png)

Answer each question with the check behind the claim, not with an opinion.

If a question has no check behind it yet, say so: that gap is the next rung.

<details><summary>Slide text</summary>

- Q&A
- Your questions, and the check behind each answer.

</details>
