---
description: Break an epic into sequenced, complexity-scored stories with JSON definitions and dependency tracking
argument-hint: [help | --epic-title="title" | --from-idea="IDEA-NNN"]
allowed-tools: [Read, Glob, Grep, Bash, Write, Edit]
---

# Mode of Operation

Break down a brainstormed epic into sequenced stories stored as JSON files in `.solution-factory/`. Each story is complexity-scored, dependency-tracked, and evaluated against existing ADRs/constraints/capsules.

**Pipeline position:** `/ideate` → **`/create-stories`** → `/solution`

---

# Argument Routing

Parse arguments before doing anything else:
- `help` → print the reference in **Command: help** below and **STOP**. Do not run any scripts.
- `--from-idea="IDEA-NNN"` → run the promote-from-idea workflow (Step 3-alt) instead of the interactive Step 3.
- anything else (or no arguments) → run the create-stories workflow.

---

# Command: help

1. Print the skill-specific block below verbatim.
2. Read `~/.claude/skills/solution-factory/docs/pipeline-help.md` using the Read tool and print its full contents verbatim immediately after, with no gap between the two blocks.

Do not run any scripts. Do not summarize or paraphrase either block.

```
/create-stories — break an epic into sequenced, complexity-scored stories.

USAGE
  /create-stories                      Start a new epic interactively
  /create-stories --epic-title="title" Seed the epic title up front
  /create-stories --from-idea="IDEA-NNN" Promote a planned idea (from /ideas)
                                        into a real epic
  /create-stories help                 Show this reference

PREREQUISITES
  .solution-factory/ must exist (run /ideate or /bootstrap first).
  At least some decisions or constraints should be present for context
  evaluation — without them, ADR/constraint refs in stories will be empty.

WHAT IT DOES
  1. Asks for the epic focus (one question)
  2. Drafts vertically-sliced stories using a Plan agent (model: sonnet)
  3. Enforces the per-epic cap — splits into sequential epics if scope exceeds
     the cap rather than dropping work
  4. Runs a cross-story duplication filter — merges or rewrites "test twin"
     stories whose AC restate a dependency's AC (require_tests means the
     implementing story already ships those tests)
  5. Scores each story from 1 to the threshold (1 + dimension points); splits
     any that exceed the threshold
  6. Declares each story's file outputs (files it creates / modifies) so
     /solution epic can run file-disjoint stories concurrently
  7. Sequences stories by dependency order (foundation → vertical slices →
     enhancements → integrations)
  8. Evaluates each story against ADRs, constraints, and capsules
  9. Writes story JSON, epic JSON, and updates sequence.json
 10. Validates and presents the epic for your review, flagging hot files
     that several stories modify (those stories can't run concurrently)

STORY SCORING
  Complexity is a whole number from 1 to complexity.threshold (default 3).
  1 is the lowest possible score; 0 is never a valid complexity.

    complexity = 1 + (dimension points)

  Dimension points (each starts at 0 = "adds nothing"):
  Change Surface   0–3  (file | layer | stack | cross-stack)
  Implementation   0–3  (copy | familiar | new pattern | new arch)
  Uncertainty      0–2  (clear | minor unknowns | significant unknowns)
  Scope            0–2  (1-2 AC | 3-4 AC | 5+ AC)

  With threshold 3: complexity 1 = 0 points (trivial), 2 = 1 point,
  3 = 2 points. A story with 3+ points scores above the threshold and MUST
  be split, no exceptions.

  Implementation calibration (most commonly over-scored):
    I=0  Adding a field to an interface, removing an import, prop drilling,
         array add/remove when the pattern already exists, adding a constant
    I=1  New validation logic in an existing handler, new component following
         established conventions, conditional render with an already-used hook
    I=2  Pattern not yet used in this codebase (first multi-step wizard, first
         optimistic UI update, new middleware layer)
    I=3  New infrastructure resource, new AWS service, new cross-cutting arch

  Sanity check: if more than half the stories score at the threshold, that is
  a calibration error — re-examine Implementation and Change Surface first.
  A healthy epic has a mix of 1s, 2s, and a few 3s.

KEY PRINCIPLES
  Vertical slices     thin working features end-to-end, not horizontal layers
  Tests travel with   never a standalone "test <feature X>" story when the
  their feature       feature story's require_tests already covers it
  Foundation first    models/schema/core before feature slices
  Declare outputs     every story lists the files it creates/modifies;
                      stories that share a file run one at a time
  IDs are numeric     no letter suffixes (01.001, 01.002 — never 01.001a)
  Execution order     array position in sequence.json, NOT numeric sort

PROMOTING FROM AN IDEA
  --from-idea="IDEA-NNN" skips Step 3's interview and uses an idea's approved
  plan.md (written by /ideas plan) as grounding context instead. The idea
  must be in state "planned" — /create-stories reads its title, body, and
  Technical Approach writeup via read_idea_plan.py, then runs its own normal
  Plan-agent story-drafting step (4a) using that context in place of a fresh
  interview, followed by the exact same splitting/scoring/validation gates as
  an interactively-drafted epic. The idea's plan.md is a technical approach,
  not a pre-made story list — story sizing still happens here, in
  /create-stories, same as always. On success the idea is marked promoted.

INSERTION MODE
  If you describe work that belongs in an existing in-progress epic,
  /create-stories detects this and inserts stories at the right position
  rather than opening a new epic.

REFINEMENT LOOP
  After presenting the epic summary, /create-stories waits for your approval.
  You can add, remove, split, merge, or resequence stories before approving.

NEXT STEP
  /solution          implement the next ready story interactively
  /solution epic NN  run all stories in epic NN autonomously
```

**Key principles:**
- Story complexity is a whole number from **1** (lowest) to the threshold in `config.json` (default: 3, highest), computed as `1 + dimension points` (step 4b). Never record a complexity of 0 or above the threshold.
- Each epic MUST have ≤ `stories.max_stories_per_epic` from `config.json` (default: 10) — larger scope splits into sequential epics, never one oversized epic
- Vertical slicing — not horizontal layers. This includes the **"build it, then test it" pairing**: never draft a standalone "write/verify tests for `<feature X>`" story for a feature whose tests a dependency story is already obligated to ship (see `stories.require_tests` in `config.json` and the cross-story duplication pre-filter in step 4a.6). Tests for a feature's own behaviors belong inside that feature's story — a downstream twin restates the same AC and is structurally redundant, not added coverage (see adr-014).
- Story execution order = array position in `sequence.json`, NOT numerical sort
- Story IDs are numeric only (never letter suffixes)
- Every story declares `outputs: {create, modify}` (step 4c.5) — `/solution epic` runs stories concurrently only when their declared files don't overlap

> **Why the per-epic cap:** epics run autonomously via `/solution epic`, where the main-thread orchestrator accumulates a small ledger entry per story. Capping the count keeps that growth bounded, keeps the blocker blast-radius small (the run stops on the first blocker), and keeps the EPIC-2 confirmation manifest reviewable.

---

# Workflow

## Step 1: Validate Prerequisites

```bash
python3 ~/.claude/skills/solution-factory/scripts/config_loader.py
```

- If `.solution-factory/` doesn't exist → tell user to run `/ideate` first, STOP
- Extract complexity threshold AND `stories.max_stories_per_epic` (default 10) from config

Check that decisions and/or constraints exist:
```bash
ls .solution-factory/decisions/ .solution-factory/constraints/ 2>/dev/null | head -20
```

- If both empty → warn user that no architectural context exists, suggest running `/ideate`

---

## Step 2: Build Reference Inventory

Load existing context efficiently:

```bash
python3 ~/.claude/skills/solution-factory/scripts/read_docs.py
```

Read ADR and constraint summaries (just titles/IDs, not full content):
```bash
for f in .solution-factory/decisions/*.md; do head -1 "$f" 2>/dev/null; done
for f in .solution-factory/constraints/*.md; do head -1 "$f" 2>/dev/null; done
ls .solution-factory/context/capsules/ 2>/dev/null
```

Keep this as a lookup table — do NOT load full file contents yet.

---

## Step 3: Determine Epic Scope

Read `sequence.json` to understand what epics already exist:
```bash
python3 ~/.claude/skills/solution-factory/scripts/get_status.py
```

### 3a. Detect insertion mode

**If the user's request references an existing in-progress epic** (e.g. mentions specific files, bugs, or topics already covered by a backlog epic), check whether the new stories belong in that epic rather than a new one.

- If adding to an **existing epic** → skip "What is the focus?" question, proceed with the known scope. Set `insertion_mode: true`.
- If creating a **new epic** → ask: **"What is the focus of this epic?"** (one question)

### 3b. Define scope

Based on their answer + documentation + existing context:
- Define epic theme and objective
- Determine epic number (next available, or existing if `insertion_mode`)
- Identify functional boundaries

---

## Step 3-alt: Promote from an Idea (`--from-idea` only)

Skip Step 3's interview — the idea's `plan.md` already defines the problem, scope, and technical approach; use it as the interview transcript's replacement, not as a finished story list.

1. Determine `EPIC_NUM`: the next available epic number (same lookup as 3b), unless the request explicitly targets an existing in-progress epic.
2. ```bash
   python3 ~/.claude/skills/solution-factory/scripts/read_idea_plan.py <IDEA-NNN> --root .
   ```
   This fails fast (non-zero exit) if the idea isn't `planned`, has no `plan.md`, or its Technical Approach section is missing/empty. Surface the error to the user and **STOP** — do not attempt to work around it or draft stories from the bare idea title alone.
3. Carry the returned `title`, `body`, and `technical_approach` forward as the epic theme/objective input to **Step 4a** — in place of what an interactive Step 3 would have produced, not instead of running 4a.
4. Continue at **Step 4a** (Draft Stories with Plan Agent) — do **not** skip it. Run it and every step after it (4a.5, 4a.6, 4b, 4c, 4d, 4e, 4f, 5a–5f) exactly as written for an interactively-drafted epic; the idea's technical approach is additional grounding for the Plan agent, not a substitute for its own vertical-slicing and complexity-scoring pass.
5. After Step 5f validation passes, promote the idea as the sole terminal step:
   ```bash
   python3 ~/.claude/skills/solution-factory/scripts/idea_store.py promote <IDEA-NNN> --epic-num <N> [<N2> ...] --root .
   ```
   If step 4a.5 split this idea across several epics, pass **every** one of their numbers — roadmaps read this list to tell whether the idea is finished.
   This is the only place anything calls `promote` — `/ideas` never marks its own ideas promoted.

---

## Step 4: Generate Stories

### 4a. Draft Stories with Plan Agent

Use Agent tool with subagent_type=Plan, **model=sonnet** to generate the initial story draft. Provide:
- Epic theme and objective (from Step 3 interactively, or from the idea's `title` + `body` + `technical_approach` when `--from-idea` was used — pass the technical approach through verbatim so the Plan agent drafts against its stated design decisions and YAGNI cuts rather than re-deriving them)
- Full ADR and constraint reference inventory (IDs + titles from Step 2)
- Existing epic count and the next epic number
- Complexity threshold (from config.json, default 3)
- Scoring rubric: dimension points Change Surface (0–3), Implementation (0–3), Uncertainty (0–2, max), Scope (0–2, max); story complexity = 1 + total points, which must be between 1 and the threshold (so total points ≤ threshold − 1). Tell the agent explicitly that complexity 0 does not exist and the lowest story is 1.

Prompt the agent to draft vertically-sliced stories — **no more than `max_stories_per_epic` (default 10) per epic** — following these principles:
- **Foundation first** — models, schemas, core setup
- **Vertical slices** — thin working features end-to-end
- **Tests travel with their feature** — never draft a separate downstream "test `<feature>`" story; the feature's own AC (and its `require_tests` obligation) already cover its behaviors. A dedicated test story is only legitimate when it targets a genuine gap the feature story's AC doesn't name (e.g. integration wiring across components, regression suites, edge cases nobody specified) — and its AC must be phrased against that gap, not as a restatement of the feature story's AC.
- **Progressive enhancement** — happy path → validation → error handling → edge cases
- Score each story on all 4 dimensions, report both the points and the resulting complexity (1 + points); flag any whose complexity exceeds the threshold for splitting
- List dependencies between stories (which stories must complete first)
- For each story, list the repo-relative files it will **create** and the existing files it will **modify** (test files included) — the agent is already reasoning about change surface to score complexity, so this is the same reasoning written down. Finalized in step 4c.5.
- Suggest which ADR/constraint IDs apply to each story

Review the agent's draft — challenge complexity scores, split any over-threshold stories, reorder dependencies as needed. Use this draft as input for steps 4b–4e rather than drafting from scratch.

### 4a.5. Enforce the Per-Epic Cap (split into sequential epics)

**MANDATORY — runs after drafting, before scoring.**

If the draft (or, in `insertion_mode`, the existing epic plus the new stories) exceeds `max_stories_per_epic`, do NOT shrink scope by dropping work. Instead **split the work across sequential epics**:

1. Group the stories along the natural dependency seam — foundational/earlier slices in `epic-NN`, later enhancements in `epic-NN+1` (and so on), each ≤ the cap.
2. Cross-epic dependencies are fine: a story in `epic-NN+1` may depend on a story in `epic-NN` (dependencies are global story IDs; epics run sequentially).
3. Scaffold and write each epic separately in Step 5, and surface the split in the Step 6 summary so the user sees it.

State the split reasoning (which seam, which stories land in which epic, and why) before writing any files. The goal is the same total scope delivered as two right-sized epics, never one oversized one.

### 4a.6. Cross-Story Duplication Pre-Filter

**MANDATORY — runs after drafting (and any epic-cap split), before complexity scoring.**

For every draft story that has at least one dependency, diff its draft acceptance criteria against the **full acceptance-criteria list** of each story it depends on — read the actual AC text, not just the dependency's title or goal. Look specifically for the **"build it, then test it" anti-pattern**: a later story whose AC are restatements of an earlier story's AC, just reframed as "Test: `<earlier AC>`" or "Verify `<earlier behavior>`".

This matters most when `stories.require_tests: true` (check `config.json`) — under that config every implementation story is *already* obligated to ship with tests proving its own acceptance criteria. A standalone "write/verify tests for `<behavior X>`" story, where `X` is the literal AC of a dependency, is then **structurally redundant by construction, not by accident** — the dependency's own implementation will already deliver that exact coverage. (See `adr-014`, which documents this exact failure mode from epic-04: story 04.007 restated story 04.005's AC nearly verbatim as "Test: ...", and the implementing worker found 04.005 had already shipped all 9 scenarios under a different filename.)

For each suspected duplicate pair, classify and act:
- **>~50% of the later story's AC are restatements of the dependency's AC** → merge the later story into the dependency (fold its AC into the dependency's acceptance list / testing strategy) or drop it from the draft entirely. Do not carry it forward as a separate backlog story.
- **Some AC restate, some target genuinely distinct behavior** (integration wiring across components, edge cases the original AC never named, regression/visual suites) → discard the restated AC and keep only the distinct ones, rewritten so each is phrased against the **gap** — what the dependency's AC does *not* already cover — never as an echo of what it does.
- **No overlap found** → no action; move on.

State your duplication analysis (which dependency pairs were checked, what overlap was found, what was merged / rewritten / dropped / kept as-is) before proceeding to scoring. This is the cross-story analogue of `/solution`'s per-story YAGNI pre-filter (3b.5) — same rigor, one level up: across the draft set instead of within a single story.

### 4b. Score Complexity

**Complexity is 1-based.** Every story's complexity is a whole number from 1 to the threshold (default 3). It is computed as:

```
complexity = 1 + ChangeSurface + Implementation + Uncertainty + Scope
```

The dimension columns below are *points added on top of the base of 1* — a dimension scored 0 adds nothing, it does not make the story "complexity 0". The smallest possible story (one file, copy/paste, no unknowns, 1–2 AC) is complexity **1**. **Never write `"complexity": 0`**, and never write a value above the threshold — with threshold 3, total points must be ≤ 2.

| Dimension points | 0 | 1 | 2 | 3 |
|-----------|---|---|---|---|
| **Change Surface** | single file | single layer / package | full stack (frontend + backend) | cross-stack + infra |
| **Implementation** | copy/paste | familiar pattern | new pattern for this codebase | new architecture |
| **Uncertainty** | clear | minor unknowns | significant unknowns | *(max 2)* |
| **Scope** | 1–2 AC | 3–4 AC | 5+ AC | *(max 2)* |

**Calibration examples for Implementation (the most commonly over-scored dimension):**
- I=0 (copy/paste): adding a field to a TypeScript interface, removing an import, prop drilling, `useState` with array spread add/remove when the same pattern already exists elsewhere in the codebase, adding a constant, writing a new test that follows an existing fixture pattern
- I=1 (familiar pattern): adding validation logic to an existing handler, new React component using established project conventions, adding a conditional render using a hook already used elsewhere (`useMatch`, `useDisclosure`), extending an existing API with a new optional field
- I=2 (new pattern): introducing a pattern not yet used in this codebase (e.g. multi-step wizard if none exist, optimistic UI if none exist, a new middleware layer)
- I=3 (new architecture): new infrastructure resource, new AWS service, new cross-cutting concern that changes how the whole system works

**Post-scoring sanity check (MANDATORY before proceeding to 4c):**

After scoring all stories, count how many are at the complexity threshold. If **more than half** are at the threshold, that is a strong signal of systematic over-scoring — not that the work is genuinely hard. Apply this check:

1. Look at every story scored at the threshold. For each, ask: *"Could a developer who knows this codebase complete this in a single focused session without significant design decisions?"* If yes, it is likely over-scored.
2. Re-examine the **Implementation** dimension first — it is the most commonly inflated. Copy/paste and prop-drilling are I=0, not I=1. Adding a field to an existing interface is I=0. A pattern that already appears elsewhere in the codebase is I=0 or I=1 at most.
3. Re-examine **Change Surface** — editing one file is S=0 even if that file is tested (the test file is part of the same unit). S=1 requires touching files in meaningfully different packages or layers.
4. After re-scoring, state the before/after count of threshold-scored stories and explain what changed and why.

A healthy epic has a mix of complexity scores (1s, 2s, and a few 3s). An epic where every story scores at the threshold is almost always a calibration error, not a genuinely hard epic.

Before moving on, confirm every story's recorded complexity is `1 + points` and falls in `1..threshold`. A 0 or a value above the threshold is a scoring error — fix it (split if above), do not write it.

### 4c. Split Over-Threshold Stories

For any story whose complexity (1 + points) exceeds the threshold, split along the highest-scoring dimension. Re-score after splitting. Repeat until every story is between 1 and the threshold.

### 4c.5. Declare File Outputs

**MANDATORY — runs after splitting, since a split changes which files each story touches.**

For every story, finalize `outputs` from the 4a draft and the codebase:

```json
"outputs": {
  "create": ["src/api/routes/export.py", "tests/api/test_export.py"],
  "modify": ["src/api/router.py"]
}
```

- Paths are repo-relative; include test files; `modify` lists existing files, `create` lists new ones.
- Verify each `modify` path exists (Glob) and each `create` path does not. A wrong guess isn't fatal — an undeclared write surfaces as a merge conflict and is reworked — but the declaration is only useful when it's honest.
- Every story gets an `outputs` block. A story that genuinely touches no repo files (pure investigation) may omit it; it will then run alone.

`/solution epic` uses `outputs` to run stories concurrently: two in-flight stories must not share a declared file. So when several stories `modify` the same file, they can never run at the same time. If that file is central to the epic (e.g. "async-convert N handlers in `utilityMethods.js`" as N stories), consider splitting by file instead of by handler. Validation (5f) reports these hot files as warnings; surface them in Step 6.

### 4d. Sequence with Dependencies

1. Identify foundation stories (no dependencies)
2. Create first vertical slice (depends on foundation)
3. Plan progressive enhancements (depends on vertical slice)
4. Add integration stories last

For each story, list ALL prerequisite story IDs.

### 4d-insert. Insertion point analysis (insertion_mode only)

**MANDATORY when adding stories to an existing in-progress epic.**

Before choosing where to insert, reason through noise impact (will unresolved state break other stories' quality gates?), unblocking (does this fix something other stories depend on?), and safety (is it purely additive?). State your insertion reasoning before writing files, then use `--insert-before` when calling `generate_sequence.py add-story`:
```bash
python3 ~/.claude/skills/solution-factory/scripts/generate_sequence.py add-story \
  --epic epic-NN --story NN.NNN --insert-before NN.NNN
```

### 4e. Evaluate Against Context

For each story, check the reference inventory:
- Which ADRs apply? → populate `decisions.refs` in story JSON
- Which constraints apply? → populate `constraints.refs`
- Which capsules are relevant? → populate `context.capsules`

Mark `evaluated: true` on each block.

### 4f. Link Wireframes (UX Stories)

If the story is UX-related, check for wireframes:
```bash
python3 ~/.claude/skills/solution-factory/scripts/wireframe_linker.py
```

Present available wireframes and ask user to select one for the story.

---

## Step 5: Scaffold and Write Files

### 5a. Create Epic Directory
```bash
python3 ~/.claude/skills/solution-factory/scripts/scaffold_structure.py epic --epic [N]
```

### 5b. Create Story Directories
For each story:
```bash
python3 ~/.claude/skills/solution-factory/scripts/scaffold_structure.py story --epic [N] --story [NNN]
```

### 5c. Write Story JSON Files

For each story, prepare JSON and generate the story file:
```bash
python3 ~/.claude/skills/solution-factory/scripts/story_templates.py generate-yaml \
  --data '{"id":"NN.NNN","title":"...","epic":"epic-NN","goal":"...","acceptance":[...],"complexity":N,"dependencies":[...],"outputs":{"create":[...],"modify":[...]},"decisions":[...],"constraints":[...],"context":[...]}' \
  --output '.solution-factory/epics/epic-NN/stories/backlog/NN.NNN/NN.NNN.json'
```

### 5d. Write Epic JSON
```bash
python3 ~/.claude/skills/solution-factory/scripts/story_templates.py generate-epic-yaml \
  --data '{"epic_num":N,"title":"...","description":"...","stories":[...]}' \
  --output '.solution-factory/epics/epic-NN/epic-NN.json'
```

### 5e. Update Sequence
For each story:
```bash
python3 ~/.claude/skills/solution-factory/scripts/generate_sequence.py add-epic --epic epic-NN
python3 ~/.claude/skills/solution-factory/scripts/generate_sequence.py add-story \
  --epic epic-NN --story NN.NNN --dependencies [dep1 dep2]
```

### 5f. Validate
```bash
python3 ~/.claude/skills/solution-factory/scripts/validate_stories.py --epic epic-NN
```

If validation fails, fix issues and re-validate. Keep the result's `warnings` list — Step 6 prints it.

---

## Step 6: Present Summary

Display (add a `Promoted from: IDEA-NNN` line if this run used `--from-idea`; the `Concurrency notes` block is the validator's `warnings` list verbatim — omit the block when it's empty):
```
Epic [NN]: [Title]

Stories: [X]
Total Complexity: [Y]
Per-Story Range: [min]-[max] (threshold: [Z])

Stories:
  NN.001: [Title] (Complexity: N, Deps: None)
  NN.002: [Title] (Complexity: N, Deps: NN.001)
  ...

Context References:
  Decisions: [list of ADR IDs referenced]
  Constraints: [list of constraint IDs referenced]
  Capsules: [list of capsule topics referenced]

Validation: PASSED
Concurrency notes:
  - Epic epic-NN: hot file src/utils.py is modified by 3 stories (NN.001, NN.002, NN.003) — they will never run concurrently; consider splitting by file
```

Ask: **"Review this epic. Approve, or request changes?"**

---

## Step 7: Collaborative Refinement

If user requests changes (add, remove, split, merge, resequence, clarify), apply the change, then:
- Update story JSON files
- Update epic JSON
- Update sequence.json
- Re-validate
- Re-present summary

Repeat until user approves.

---

## Step 8: Interjection Support

To insert a story before an existing story in the sequence:
```bash
python3 ~/.claude/skills/solution-factory/scripts/generate_sequence.py add-story \
  --epic epic-NN --story NN.NNN --dependencies [...] --insert-before NN.NNN
```

The new story gets the **next available ID** (not renumbered). Array position determines execution order.

---

# Error Handling

| Condition | Action |
|-----------|--------|
| No `.solution-factory/` | Tell user to run `/ideate`, STOP |
| No docs/ADRs/constraints | Warn, suggest `/ideate`, allow override |
| Complexity > threshold | MUST split, no exceptions |
| Complexity of 0 (or not 1 + points) | Scoring error — recompute as 1 + points; the lowest valid complexity is 1 |
| Validation fails | Show errors, fix, re-validate |
| Duplicate story ID | Error from script, assign different ID |
| Dependency cycle | Error from validation, fix deps |
| Draft story's AC restate a dependency's AC (the "test it twin" pattern) | Apply 4a.6 — merge into the dependency or rewrite to target the uncovered gap; never carry forward as a separate story |
| `--from-idea` on an idea that isn't `planned` | `read_idea_plan.py` fails fast with a specific error — STOP, do not work around it |
| `--from-idea` plan has a missing/empty Technical Approach section | `read_idea_plan.py` refuses to return context — tell the user to run `/ideas plan-check` and fix, STOP |

---

# Token Efficiency

**Model strategy:**
- **Scripts** (zero tokens): Steps 1, 2, 5 (validate, inventory, scaffold, write files)
- **Sonnet/Opus** (full tokens): Steps 3, 4, 7 (scope analysis, story generation, refinement)

**Context compression:**
- Do NOT load full ADR/constraint content during story generation — just IDs and titles
- Only load full context when evaluating specific story-to-ADR relevance
