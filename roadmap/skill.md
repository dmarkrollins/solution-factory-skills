---
description: Build and track product roadmaps — one objective, ordered into outcome milestones made of ideas and epics
argument-hint: <new|revise|close|help> [roadmap-id]
allowed-tools: [Read, Glob, Grep, Bash, Write, Edit, WebSearch, WebFetch]
---

# Mode of Operation

Help the user think at the level above a single idea: shape one product objective, order ideas into outcome milestones that reach it, and keep that roadmap honest as work lands.

**Pipeline position:** `/roadmap` (which ideas, in what order, toward what) → `/ideas plan` (design one idea) → `/create-stories` (size it) → `/solution` (build it)

A roadmap never sizes stories, never phases the inside of an idea, and never starts work. It carries no dates.

Parse arguments to determine subcommand. No arguments → **show**.

---

# Subcommand Routing

```
/roadmap                 → Progress and next step
/roadmap new             → Build a roadmap for a new objective
/roadmap revise [id]     → Fold in new input and re-challenge a roadmap
/roadmap close [id]      → Retire a roadmap
/roadmap help            → Show this command reference
```

---

# Command: help

1. Print the skill-specific block below verbatim.
2. Read `~/.claude/skills/solution-factory/docs/pipeline-help.md` using the Read tool and print its full contents verbatim immediately after, with no gap between the two blocks.

Do not run any scripts. Do not summarize or paraphrase either block.

```
/roadmap — order ideas into milestones that reach one product objective.

USAGE
  /roadmap              Progress on active roadmaps and the next step
  /roadmap new          Build a roadmap: interview, study the project,
                        draft, challenge, save
  /roadmap revise [id]  Fold in new input, re-challenge, and sort out ideas
                        or epics that changed or aren't listed yet
  /roadmap close [id]   Retire a roadmap (objective met or abandoned)
  /roadmap help         Show this reference

HOW PROGRESS WORKS
  Progress is looked up from your ideas and epics each time; there is no
  checklist to keep. /solution shows it when an epic finishes and in
  /solution status. A milestone goal and the objective count as met only
  when you confirm them: finished stories don't prove an outcome.

WHERE IT LIVES
  .solution-factory/roadmaps/ROADMAP-NNN/
    roadmap.md     progress block (generated) plus your notes and decisions
    roadmap.json   milestones and confirmations, kept by the script
  Several roadmaps can be active, one per objective.

PREREQUISITES
  A scaffolded .solution-factory/ (run /ideate or /bootstrap first).
```

---

# Command: show (no arguments)

1. ```bash
   python3 ~/.claude/skills/solution-factory/scripts/roadmap_store.py status --root .
   ```
2. Print `text`. If there are no roadmaps and `text` is empty, say so and suggest `/roadmap new`.
3. For each entry in `pending_confirmations`, one at a time, ask: **"Is this goal met: [goal]?"** Only on an explicit yes:
   ```bash
   python3 ~/.claude/skills/solution-factory/scripts/roadmap_store.py confirm <ROADMAP-NNN> <M1|objective> --root .
   ```
   Then show the new next step, and commit (see **Committing**).
4. State the next command. Do not run it.

---

# Command: new

## 1. Prerequisites

```bash
python3 ~/.claude/skills/solution-factory/scripts/config_loader.py
```
If the project has no scaffolded `.solution-factory/` (no `sequence.json`), tell the user to run `/ideate` or `/bootstrap` first, STOP.

## 2. Interview

Ask **one question at a time**. Establish:
- the objective, and why it matters now
- the **success test**: what someone could observe that proves it is met
- who it is for, what is off the table, and what they already believe must happen

Take in anything they paste, and ask whether there are files to read (old roadmaps, notes, stakeholder requirements). Read those; **never edit or move them**. Don't research the web unless they ask for it.

## 3. Gather the inventory

```bash
python3 ~/.claude/skills/solution-factory/scripts/idea_store.py list --root .
python3 ~/.claude/skills/solution-factory/scripts/get_status.py
for f in .solution-factory/decisions/*.md .solution-factory/constraints/*.md; do head -1 "$f" 2>/dev/null; done
```

## 4. Draft with `product-strategist`

Use the Agent tool with `subagent_type=product-strategist`. Provide the objective, success test, interview transcript, pasted material, paths of pointed-to files, the inventory from step 3, and whether web research was asked for.

## 5. Challenge hard

You are not a scribe. Present the draft briefly, then work through it with the user one point at a time:
- Is each goal checkable, or is it a list of features in disguise?
- Which milestone could be cut and still meet the success test?
- Which assumption, if wrong, sinks the order? Can it be tested first?
- What is the case for the competing route?
- Say plainly where you disagree, and why. Recommend; don't just list options.

Also confirm, one at a time:
- every **extra epic** the strategist found behind an idea — add each confirmed one to the milestone's items alongside the idea;
- every **suggested new idea**.

## 6. Add approved ideas only

For each new idea the user **explicitly approved**:
```bash
python3 ~/.claude/skills/solution-factory/scripts/idea_store.py add --title "<title>" --body "<body>

Suggested by the roadmap for: <objective>" --root .
```
Rejected suggestions are never added; put them in `parked` if the user wants the reasoning kept.

## 7. Save

Show the final milestones and get a yes. Then pass the content on stdin through a quoted heredoc:
```bash
python3 ~/.claude/skills/solution-factory/scripts/roadmap_store.py new --spec - --root . <<'JSON'
{
  "title": "First paying organisers",
  "objective": {"text": "...", "success_test": "..."},
  "milestones": [
    {"title": "Demo ready", "goal": "...", "items": ["IDEA-004", "epic-65"]}
  ],
  "parked": [{"item": "IDEA-002", "reason": "..."}]
}
JSON
```

Then use Edit on the new `roadmap.md` to fill in, **below the generated block**:
- `## Where the product stands`
- `## Open questions`
- `## Decisions` — dated entries for the choices just made, including the route not taken

Don't repeat the milestone list there, and never edit between the `roadmap:generated` markers or touch `roadmap.json` by hand.

Commit (see **Committing**), then show the next step with `status`.

---

# Command: revise

1. If no ID was given and more than one roadmap is active, ask which.
2. ```bash
   python3 ~/.claude/skills/solution-factory/scripts/roadmap_store.py status <ROADMAP-NNN> --root .
   ```
   Read its `roadmap.json` and `roadmap.md`.
3. Ask what changed. Take pasted material and files as in **new** step 2.
4. Raise, one at a time:
   - items marked discarded, missing, deferred or empty — what replaces them? (An idea that was split or merged says so only in its text; read it.)
   - milestones confirmed earlier whose work is open again
   - `unlisted` ideas and epics — do they belong in a milestone, in parked, or nowhere?
5. When the direction itself is in question, or there is substantial new input, use `product-strategist` again (**new** steps 3–4, adding the current roadmap and status). Then challenge as in **new** step 5, and add approved ideas as in step 6.
6. After a yes, send the **whole** content (not a diff) to `save`, keeping each surviving milestone's `id`:
   ```bash
   python3 ~/.claude/skills/solution-factory/scripts/roadmap_store.py save <ROADMAP-NNN> --spec - --root . <<'JSON'
   {"title": "...", "objective": {...}, "milestones": [{"id": "M1", ...}], "parked": [...]}
   JSON
   ```
   A confirmation is dropped when a milestone's goal changes or items are added to it. Tell the user if that will happen.
7. Append a dated entry under `## Decisions` and update the other prose sections. Commit.

---

# Command: close

1. Pick the roadmap as in **revise** step 1. Ask whether the objective was met or abandoned, and why.
2. ```bash
   python3 ~/.claude/skills/solution-factory/scripts/roadmap_store.py close <ROADMAP-NNN> --reason "..." --root .
   ```
3. Append a dated entry under `## Decisions`. Commit. Ideas and epics are left as they are.

---

# Committing

After any write, if the project is a git repository, commit only the roadmap and idea files:
```bash
git add .solution-factory/roadmaps
[ -d .solution-factory/ideas ] && git add .solution-factory/ideas
git commit -m "Roadmap: <what changed>" -- .solution-factory/roadmaps $(ls -d .solution-factory/ideas 2>/dev/null)
```
Don't run `new` or `revise` in a checkout where an epic run is in progress.

---

# Error Handling

| Condition | Action |
|-----------|--------|
| No scaffolded `.solution-factory/` | Tell user to run `/ideate`/`/bootstrap`, STOP |
| `new`/`save` reports a validation error | Fix the spec and resend; nothing was written |
| `warning` about markers | Tell the user the progress block in `roadmap.md` is damaged; offer to restore the two marker lines |
| Roadmap is closed | It can't be changed; start a new one |
| Any other script error | Print it, do not retry blindly |
