---
description: Implement stories with structured planning, mandatory gates, discovery tracking, and incremental delivery
argument-hint: <status|next|list|start|resume|complete|rollback|plan|epic|consolidate> [story-id|epic-id]
allowed-tools: [Read, Glob, Grep, Bash, Edit, Write, Task]
---

# Mode of Operation

Implement stories from `.solution-factory/` one at a time with mandatory quality gates. Each story follows: resolve → activate → plan → implement → complete.

**Pipeline position:** `/ideate` → `/create-stories` → **`/solution`**

Parse arguments to determine subcommand. Default to `next` if no arguments.

## Working Directory Rule

**CRITICAL — applies to every command in every phase:**

All `python3 ~/.claude/skills/solution-factory/scripts/...` invocations **must** be prefixed with the project root:
```bash
cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/...
```
Never assume the cwd is correct after running package-level commands (e.g. `npm test`, `npx tsc`, `cd packages/...`). Always anchor to the project root before invoking solution-factory scripts.

---

# Subcommand Routing

```
/solution help         → Show this command reference
/solution              → next (default)
/solution status       → Show progress overview
/solution next         → Resume active epic if one exists, else find next ready story
/solution list [--status] → List stories with optional filter
/solution start <id>   → Start a story (planning → implementation)
/solution resume       → Resume paused epic run if one exists, else resume in-progress single story
/solution complete <id> → Complete a story
/solution rollback <id> → Reopen completed story
/solution plan <id>    → Create/review plan only
/solution stop         → Pause an active epic run; state saved to epic JSON
/solution epic <id>    → Autonomously run all ready stories in an epic
/solution epic <id> --review-merges → Same, but pause for approval before each merge
/solution epic all     → Autonomously run every ready epic, in sequence order, back to back
/solution consolidate  → Review existing decisions/constraints for overlap and merge duplicates
```

> **Interactive vs autonomous:** `next`/`start`/`resume`/`complete` are the
> interactive single-story commands — they stop at the plan-approval gate and
> ask questions one at a time. `epic` is the autonomous runner: one upfront
> confirmation, then it works the whole epic backlog unattended. The two share
> the exact same Phases 1–5 processing rules; `epic` only converts the human
> gates into autonomous decisions (see that command for the override table).

---

# Command: help

1. Print the skill-specific block below verbatim.
2. Read `~/.claude/skills/solution-factory/docs/pipeline-help.md` using the Read tool and print its full contents verbatim immediately after, with no gap between the two blocks.

Do not run any scripts. Do not summarize or paraphrase either block.

```
/solution — implement stories from .solution-factory/ with quality gates.

WORKING A SINGLE STORY (interactive — you approve the plan, answer questions):
  /solution                 Resume active epic if one exists, else find next ready story
  /solution next            Same as above (explicit)
  /solution start <id>      Start a specific story (e.g. /solution start 03.002)
  /solution resume          Resume paused epic run if one exists, else pick up in-progress story
  /solution plan <id>       Write/refine a plan only — no branch, no code
  /solution complete <id>   Validate, test, merge, and close a finished story
  /solution rollback <id>   Reopen a completed story as active

RUNNING A WHOLE EPIC (autonomous — one confirmation, then unattended):
  /solution epic <id>                  Run every ready backlog story in the epic
  /solution epic <id> --review-merges  Same, but pause for yes/no before each merge
  /solution epic all                   Run every ready epic, in sequence order, back to back
                                        (always automerges — no --review-merges in this mode)
  /solution epic <id> --sequential     Force one story at a time (see CONCURRENT RUNS)
  /solution stop                       Pause the active epic run; resume later with /solution next

SEEING WHERE THINGS STAND:
  /solution status              Progress overview across all epics
  /solution list [--status X]   List stories (optionally filter by status)
  /solution help                This reference

INTERACTIVE vs AUTONOMOUS
  Interactive commands stop at the plan-approval gate and ask questions one at a
  time — use them when scope is still fuzzy or you want to steer each story.
  `epic` is the engine: it confirms the run once, then plans, implements, tests,
  reviews, and merges each story unattended, cleaning context between stories.
  Use it when stories are already well-formed from /create-stories.

  Both modes run the IDENTICAL Phases 1–5 quality gates (YAGNI filter, complexity
  re-assessment, two-tier testing, code review, security review, documentation
  cleanup, discovery tracking). `epic` only converts the human gates into
  autonomous decisions; on a genuine blocker it stops and asks rather than guessing.

  --review-merges gives you per-merge approval for a single run without changing
  config — the on-demand equivalent of automerge=false. Only the merge is gated;
  everything else still runs unattended.

  `epic all` chains this same engine across every epic that has ready stories,
  in sequence order, with a single upfront confirmation covering the whole
  cross-epic run. No new "epic readiness" concept — it just keeps asking for
  the next ready story globally instead of stopping at one epic's backlog. A
  blocker anywhere stops the ENTIRE run, not just the current epic.

CONCURRENT RUNS
  When epic_run.max_concurrent (config.json, default 3) is above 1, `epic`
  works several stories at once. Each in-flight story gets its own git
  worktree under .sf-worktrees/slot-N; the main checkout stays on the merge
  branch and is the only place the ledger is written or merges happen. Two
  stories run together only when their declared `outputs` (written by
  /create-stories) share no file — a story with no outputs runs alone. The
  full test suite runs once per story, on its branch after the latest merge
  branch is merged in, right before merging. A blocked story is left active
  and skipped; everything that doesn't depend on it keeps going.
  --sequential and --review-merges both force the one-at-a-time loop.
  epic_run.worktree_setup runs once per new slot (installs, .env copies).

STOP / RESUME AN EPIC RUN
  Hit Escape to interrupt, then:
    /solution stop     saves run state to the epic JSON (via epic_run_manager.py)
                       and commits it — safe to close Claude
    /solution next     detects the paused run and resumes the EPIC-3 loop
    /solution resume   same — both commands check for a paused epic run first,
                       then fall back to the next/active single story if no run found

  State is stored in the `run` block of .solution-factory/epics/<id>/<id>.json:
    status: active | stopped | complete
    mode: sequential | concurrent
    current_story, review_merges, started_at, stopped_at
    (in concurrent mode the in-flight set is whatever is `active` in
    sequence.json; current_story is unused)

  `epic all` reuses this same per-epic run block — it doesn't add its own
  tracking file. If interrupted, /solution next resumes whichever epic was
  active; once that epic finishes you need to re-run `/solution epic all` to
  keep going into the next ready epic (it won't auto-chain past an
  interruption on its own).

TYPICAL FLOW
  /solution status          see what's ready
  /solution epic epic-03    run one epic unattended
  /solution epic all        run every ready epic, back to back
  /solution stop            pause mid-epic; close Claude
  /solution next            resume where you left off
```

---

# Command: status

```bash
python3 ~/.claude/skills/solution-factory/scripts/get_status.py
```

Display formatted output:
```
Progress: [done]/[total] stories ([active] active, [backlog] backlog, [deferred] deferred)
Epics: [total_epics]

[Per-epic breakdown]

[If active story:] Currently working on: [story_id] in [epic_id]
```

Then show roadmap progress. Print the result's `text` above the epic breakdown;
if it is empty (no roadmaps) or the command errors, say nothing about roadmaps:
```bash
cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/roadmap_store.py status --summary --root . || true
```

---

# Command: next

First checks for an active or paused epic run. If one exists, resumes the epic
loop. Otherwise resolves the next single story and flows into planning.

1. **Check for active epic run:**
   ```bash
   cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/epic_run_manager.py find --root .
   ```
   - If `found: true` → announce `[RESUMING EPIC] [epic_id]: [title]`, run
     `resume` to flip status back to `active` (it keeps the stored
     `review_merges` and `mode` — never call `start` here, which would rewrite
     the run block and reset both), then re-enter the EPIC-3 orchestration
     loop using the stored `epic_id`, `review_merges` and `mode`:
     ```bash
     cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/epic_run_manager.py resume --epic [epic_id] --root .
     ```
   - If `found: false` → continue to step 2.

2. **Resolve next story:**
   ```bash
   python3 ~/.claude/skills/solution-factory/scripts/story_resolver.py next
   ```

3. **Parse result:**
   - `status: "active"` → story in progress, execute `resume` immediately
   - `status: "ready"` → execute the `start` command (Gates → Activation →
     Planning through step 3f) with no confirmation prompt. The user invoked
     `/solution next` — that IS the intent to proceed. The first stop point
     is the plan approval in step 3f.
   - `status: "complete"` → display "All stories completed or blocked"

> Tip: run `/clear` before starting a new story for a clean context.

---

# Command: list

```bash
python3 ~/.claude/skills/solution-factory/scripts/story_resolver.py list [--status <filter>]
```

Display formatted list of stories with IDs, titles, statuses.

---

# Command: start

## PHASE 1: Story Resolution

Parse story ID from arguments. Determine epic ID from story ID prefix.

```bash
python3 ~/.claude/skills/solution-factory/scripts/story_resolver.py next
```

Verify the requested story is ready (deps met). If not, show blocking dependencies.

## PHASE 2: Activation

```bash
python3 ~/.claude/skills/solution-factory/scripts/story_activator.py --story [ID] --epic [EPIC_ID]
```

This single call moves the story folder to `active/` **and** syncs its
`sequence.json` status in the same operation — there is no separate
status-update step, so the folder location and the recorded status can never
drift apart (not even across an interruption mid-activation; re-running it
self-heals any prior drift).

Commit this immediately, before planning begins, so it never sits uncommitted
waiting to be swept into a later, unrelated commit:
```bash
git add .solution-factory/
git commit -m "Activate story [ID]: [title]"
```

Load story context:
```bash
python3 ~/.claude/skills/solution-factory/scripts/context_loader.py full --story [ID] --epic [EPIC_ID]
```

**ANNOUNCE story header immediately:**
```
══════════════════════════════════════
Story [ID]: [Title]
Epic: [EPIC_ID]
Complexity: [N]
══════════════════════════════════════
```

## PHASE 3: Planning

**NO CODE YET — this is a mandatory gate.**

### 3a. Understand Requirements

Read from context_loader output:
- Story JSON (goal, acceptance criteria)
- Referenced ADRs, constraints, capsules
- Dependency summaries

If UX story with wireframe reference → read wireframe file.

### 3b. Explore Codebase

Use Agent tool with subagent_type=Explore, **model=haiku**:
- Thoroughness: "medium"
- Haiku is sufficient for read-only codebase reconnaissance

The exploration prompt **MUST** instruct the agent to:
1. Read all files directly named or referenced in the story
2. Search for **related patterns across the entire codebase** — e.g., if the story fixes a bug in one file, search for the same bug pattern in sibling files
3. Run TypeScript/lint checks if applicable to surface any pre-existing errors
4. Identify all files that will need to change to fully satisfy the acceptance criteria

**The goal is a holistic picture, not just the named file.** The plan must reflect the full scope of changes needed — not just the obvious entry point. If related files have the same issue, they belong in the plan.

> **Explore limitation:** The Explore agent reads file excerpts and will miss content past its read window. After exploration, for any critical file identified as needing changes that is >300 lines, use Read directly on the relevant sections — do not rely solely on what the agent surfaced.

### 3b.5. YAGNI Pre-Filter

**MANDATORY — must complete before requirements interview or plan creation.**

Using the acceptance criteria (from 3a) AND the codebase findings (from 3b), explicitly determine what will NOT be built. This step runs after exploration so exclusions are informed by what already exists and what can be reused.

For each acceptance criterion, ask:
- What is the absolute minimum implementation that satisfies this criterion?
- Is there an existing pattern or utility in the codebase that can be reused as-is?
- Would a reasonable engineer question whether this belongs in this story?

Then produce a **YAGNI Exclusion List** and output this block before proceeding:

```
YAGNI Pre-Filter:
  Story: [ID] — [Title]
  Exclusions:
    - [Thing NOT being built] — [reason: no acceptance criterion requires it / belongs in future story / existing code handles it]
    ...
  Minimum Viable Scope:
    [1-3 sentence statement of the smallest implementation that satisfies ALL acceptance criteria]
```

**Rules:**
- The exclusion list must be non-empty. If you cannot identify anything to exclude, think harder — common exclusions include: error handling beyond what's tested, configuration options not required by any criterion, abstractions for hypothetical reuse, logging/metrics not in acceptance criteria, UI polish not specified, and features "that would be nice."
- Do NOT add any excluded item to the plan in step 3d.
- If an item in the exclusion list maps to an acceptance criterion → it is not an exclusion, remove it from the list.
- The Minimum Viable Scope statement becomes the north star for the plan — every implementation step must trace back to it.
- **The YAGNI exclusions from this step MUST populate `## NOT Doing (YAGNI)` in plan.md verbatim.**

### 3c. Complexity Re-Assessment (Post-YAGNI)

**MANDATORY — must run immediately after YAGNI, before plan creation.**

Re-score the story based on the YAGNI-filtered scope (not the original story text). The exclusion list may have removed significant work — the re-assessed score must reflect that.

Use the same 1-based scale `/create-stories` uses (its step 4b holds the full rubric): **complexity = 1 + dimension points**, a whole number from **1** (lowest) to the configured `complexity.threshold` (highest, default 3). Dimension points: Change Surface 0–3, Implementation 0–3, Uncertainty 0–2, Scope 0–2. A dimension scored 0 adds nothing; it never makes the story "complexity 0". **Never report a complexity of 0.** Stories written before the 1-based scale may carry an original score of 0; re-assess them on the new scale and note the change.

```
Complexity Re-Assessment:
  Original: [N]
  After YAGNI: [M]            ← 1 + points below; 1 to threshold
  Change Surface: [points]    ← files/systems actually touched after exclusions
  Implementation: [points]    ← effort for what remains
  Uncertainty: [points]       ← unknowns in the remaining scope only
  Scope: [points]             ← breadth of the YAGNI-filtered work
  Note: [what YAGNI removed that drove the score down/up]
```

- If score unchanged → document why exclusions didn't affect complexity
- If score dropped → this is expected; proceed with confidence
- If score > threshold after YAGNI → **MUST offer to split** — do not proceed without resolution

### 3d. Requirements Interview

**ONE QUESTION AT A TIME — this is a mandatory gate.**

Exception: max 3 tightly coupled questions about the same subsystem.

Identify and resolve only gaps that cannot be answered from the codebase exploration:
- Ambiguous terminology
- Missing implementation details not visible in code
- Unclear scope edge cases

If codebase exploration answered all questions → state that explicitly and skip interview.

Continue until you can articulate:
- Exact problem to solve
- Scope boundaries
- Testing strategy

### 3e. Create Plan

Write `plan.md` directly to `.solution-factory/epics/[EPIC_ID]/stories/active/[STORY_ID]/plan.md` using all context gathered so far (story JSON, YAGNI exclusions, complexity re-assessment, interview clarifications, exploration findings). Do NOT output the plan contents to the user — write the file silently, then proceed immediately to step 3f.

Use this structure:

```markdown
# Story [ID]: [Title]

**Complexity:** [original score] → [post-YAGNI score]  (delta: [+N / -N / unchanged])

## Objective
[Clear statement of what this story delivers — must match Minimum Viable Scope from YAGNI pre-filter]

## NOT Doing (YAGNI)
<!-- Populated verbatim from the YAGNI Pre-Filter exclusion list in step 3b.5 -->
- [Thing NOT being built] — [reason]
- ...

## Clarifications
[Q&A from requirements interview]

## Approach
[Technical approach chosen]

## Files to Create/Modify
[List of files]

## Implementation Steps
<!-- Each step must name the acceptance criterion it satisfies. Steps with no criterion mapping are CUT. -->

### Step 1: [Name] — satisfies AC: [criterion #]
- [ ] Action item 1
- [ ] Action item 2

### Step 2: [Name] — satisfies AC: [criterion #]
- [ ] Action item 1
...

## Testing Strategy
[How this will be tested]

## Acceptance Criteria Validation
- [ ] Criterion 1 (from story JSON)
- [ ] Criterion 2
...
```

### 3f. User Approval

Present ONLY these four items — nothing else:

```
---
**Story [ID]: [Title]**

**Complexity:** [original] → [post-YAGNI] (delta: [unchanged / +N / -N])

**Objective**
[one paragraph from plan.md Objective section]

**NOT Doing (YAGNI)**
[bullet list from plan.md NOT Doing section]
```

Then **WAIT for explicit approval**.

- If rejected → revise based on feedback, re-present
- If approved → **save plan.md (MANDATORY before any code)**

## PHASE 4: Implementation

**Only after plan approval.**

### 4a. Create Feature Branch

Read the merge target branch from config:
```bash
cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/config_loader.py . | python3 -c "import sys,json; c=json.load(sys.stdin); print(c['config']['stories'].get('merge_branch', 'main'))"
```
Capture the output as `MERGE_BRANCH`. Then branch from it:
```bash
git checkout [MERGE_BRANCH]
git checkout -b feature/[STORY_ID]-[slug]
```
- Example: `feature/01.003-user-registration`

**Then commit `plan.md` as the FIRST commit on the branch — before any code:**
```bash
git add .solution-factory/epics/[EPIC_ID]/stories/active/[STORY_ID]/plan.md
git commit -m "Plan story [STORY_ID]: [title]"
```
This makes "plan precedes code" a visible git fact. No implementation commit may
precede the plan commit.

### 4b. Route to Implementation Agent

Determine story type from the plan's **Files to Create/Modify** list:

| Dominant file types | Agent |
|---|---|
| API routes, services, models, workers, jobs | `backend-developer` |
| Components, pages, CSS/styles, hooks, UI utilities | `frontend-developer` |
| Schema files, migrations only | `database-engineer` |
| CI config, Dockerfiles, infra | `devops-engineer` |
| Mixed (significant UI + API work) | Implement inline (step 4c) |

Spawn the appropriate agent (**model=sonnet**) with:
- Full plan.md contents
- Story acceptance criteria (from JSON)
- Feature branch name and current git status
- List of files to create/modify

**Include these mandatory rules in the agent prompt verbatim:**
> - Update plan.md checkboxes as each step completes: `- [ ]` → `- [x]`
> - Commit atomically after each major step: `git add [files] && git commit -m "Step N: [step name] - [brief context]"` — no Claude Code footer, no single mega-commit at the end
> - Log any new architectural discoveries (unexpected constraints, patterns, decisions made) to `.solution-factory/epics/[EPIC_ID]/stories/active/[STORY_ID]/local.md`
> - If blocked at any point, document the blocker in local.md and return a blocker summary — do not guess past it

After the agent completes, verify:
```bash
git log --oneline [MERGE_BRANCH]..HEAD    # confirms incremental commits exist
git status                                # confirms no uncommitted changes remain
```
Check that plan.md step checkboxes are updated. If the agent hit a blocker, present it to the user with 2–3 options before proceeding.

### 4c. Per-Step Workflow (inline implementation)

For mixed stories or any story implemented inline:

1. **Execute** — write code, make changes
2. **Write unit tests alongside** — follow existing project test patterns
3. **Track discoveries** — if you identify new architectural decisions or constraints, add them to `local.md`
4. **Mark checkboxes** — update plan.md as steps complete
5. **Commit incrementally** — after each major file/checkpoint:
   ```bash
   git add [relevant files]
   git commit -m "Step N: [step name] - [brief context]"
   ```
   No Claude Code footer. Atomic commits per step.

### 4d. Implementation Rules

- **Stay on feature branch** — never checkout `[MERGE_BRANCH]` during implementation
- **plan.md is commit #1** — it must be the first commit on the feature branch; no implementation commit may precede it (4a)
- **Incremental commits** — not just at end (mandatory gate)
- **Track blockers** in local.md
- **If blocked**: document in local.md, present to user with 2-3 options, wait for decision
- **No over-engineering** — implement exactly what the plan says

## PHASE 5: Pre-Completion

**Still on feature branch.**

### 5a. Two-Tier Testing

**MANDATORY — both tiers must pass.**

Spawn `test-engineer` agent (**model=sonnet**) with:
- Changed files list: output of `git diff --name-only [MERGE_BRANCH]..HEAD`
- Full diff: output of `git diff [MERGE_BRANCH]..HEAD`
- Project root path
- Request: (1) identify the project's test commands from package.json/Makefile/pyproject.toml, (2) run **Tier 1** — tests scoped to changed files for fast feedback, (3) run **Tier 2** — full test suite as safety net, (4) report pass/fail per tier with specific failure messages and fix suggestions

If the agent reports failures → review the failures → fix (inline or by re-spawning the agent targeted at failing tests) → re-run until both tiers pass. Do NOT move to 5a.5 until clean.

### 5a.5. Code Review

**MANDATORY — runs after tests pass, before demo scripts.**

Spawn `code-reviewer` agent (**model=sonnet**) with:
- Story JSON path: `.solution-factory/epics/[EPIC_ID]/stories/active/[STORY_ID]/[STORY_ID].json`
- Plan path: `.solution-factory/epics/[EPIC_ID]/stories/active/[STORY_ID]/plan.md`
- ADR paths: all ADR files for IDs listed in the story's `decisions.refs` (under `.solution-factory/decisions/`)
- Constraint paths: all constraint files for IDs listed in the story's `constraints.refs` (under `.solution-factory/constraints/`)
- Instruction to run `git diff [MERGE_BRANCH]..HEAD` itself to get the full diff

Review verdict:
- **APPROVED** or **APPROVED WITH NOTES** → proceed to 5a.6. Log any notes as discoveries in `local.md`.
- **NEEDS REWORK** → address all Critical and Important issues → re-run 5a (tests) → re-run 5a.5 (review) until APPROVED.

### 5a.6. Security Review

**MANDATORY — runs after code review passes, before demo scripts.**

Spawn `security-engineer` agent (**model=sonnet**) with:
- Instruction to run `git diff --name-only [MERGE_BRANCH]..HEAD` and `git diff [MERGE_BRANCH]..HEAD` itself
- Story title and description

The agent applies an internal fast-pass rule — if no attack surface is touched (no API routes, auth, data access, external I/O, or user-facing inputs), it returns "SECURITY: N/A" and the step is automatically satisfied.

Security review verdict:
- **APPROVED** or **APPROVED WITH NOTES** → proceed to 5b. Log any medium-severity notes as discoveries in `local.md`.
- **NEEDS REWORK** → address all Critical and High findings → re-run 5a (tests) → re-run 5a.5 (code review) → re-run 5a.6 (security review) until APPROVED.

---

### 5b. Create Demo Scripts (optional)

Check whether demo script generation is enabled:
```bash
cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/config_loader.py . | python3 -c "import sys,json; c=json.load(sys.stdin); print(c['config']['stories'].get('generate_demo_scripts', False))"
```

**If the output is `False` → skip this step entirely and proceed to 5b.5.**

**If the output is `True` → generate all 3 scripts + runner:**

Use Agent tool with **model=sonnet** to generate demo scripts. Provide the agent with:
- Story acceptance criteria
- Files changed (from git diff)
- Story title and description

Prompt: "Generate demo test scripts for story [ID]: [title]. Acceptance criteria: [list]. Files changed: [list]. Create EXACTLY 4 files in `.solution-factory/tests/[EPIC_ID]/[STORY_ID]/`: demo_happy_path.py, demo_edge_cases.py, demo_error_handling.py, run_all_demos.py. DO NOT create any README, index, manifest, output log, or any other files beyond these 4."

Sonnet is required here for precise instruction-following and accurate file path/assertion generation.

After generation:
```bash
chmod +x .solution-factory/tests/[EPIC_ID]/**/run_all_demos.py
```

Run demos to verify:
```bash
python3 .solution-factory/tests/[EPIC_ID]/[STORY_ID]/run_all_demos.py
```

### 5b.5. Documentation Cleanup

Spawn `documentation-writer` agent (**model=sonnet**) with:
- Instruction to run `git diff --name-only [MERGE_BRANCH]..HEAD` and `git diff [MERGE_BRANCH]..HEAD` itself
- Story title and description

The agent scans existing project documentation for stale references to changed areas and updates them. If no existing docs reference the changed area, it returns "DOC: N/A" and no action is taken. Do not generate new documentation beyond what already exists unless an acceptance criterion explicitly requires it.

After the agent completes, if any files were updated:
```bash
git add [updated doc files]
git commit -m "Step docs: update documentation for story [STORY_ID]"
```

### 5c. Stop

Tell user: **"Run `/solution complete [ID]` when ready."**

**STOP — do not proceed to completion inline.**

---

# Command: resume

1. **Check for paused epic run:**
   ```bash
   cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/epic_run_manager.py find --root .
   ```
   - If `found: true` → announce `[RESUMING EPIC] [epic_id]: [title]`, flip to
     active with `resume` (keeps the stored `review_merges` and `mode`; `start`
     would reset them), then re-enter the EPIC-3 orchestration loop using the
     stored `epic_id`, `review_merges` and `mode`:
     ```bash
     cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/epic_run_manager.py resume --epic [epic_id] --root .
     ```
   - If `found: false` → continue to step 2.

2. **Find active single story:**
   ```bash
   cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/story_resolver.py next
   ```
   Should return `status: "active"`.

3. Announce **[RESUMING]**

4. Load context:
   ```bash
   cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/context_loader.py full --story [ID] --epic [EPIC_ID]
   ```

5. Read `plan.md` — check which steps are complete (checked boxes)

6. Check git status — understand current branch state

7. Continue implementation from where it left off

---

# Command: complete

1. **Parse story ID** from arguments. Determine epic ID.

2. **Validate completion:**
   ```bash
   python3 ~/.claude/skills/solution-factory/scripts/story_completer.py validate --story [ID] --epic [EPIC_ID]
   python3 ~/.claude/skills/solution-factory/scripts/check_plan_complete.py --story [ID] --epic [EPIC_ID]
   ```
   If not valid → show errors, **STOP**

3. **Run full test suite** — MANDATORY
   If tests fail → **STOP**, do not merge

4. **Process discoveries from local.md:**

   **4.0 Check for consolidation before scoring — mandatory, do this first:**
   ```bash
   python3 ~/.claude/skills/solution-factory/scripts/discovery_promoter.py list --root .
   ```
   This lists every existing decision/constraint as `{id, type, title, path}` — titles only, so
   it's cheap even on a project with dozens of them. For each discovery in `local.md`, check it
   against this list *before* assigning a relevance score. If a discovery clearly extends,
   corrects, or restates an existing decision/constraint (same topic, same subsystem, a
   follow-up on something already tracked), it must **amend** that entry rather than become a
   new file — this is the fix for constraint/decision sprawl, so do not skip it or treat it as
   optional. Only genuinely new topics get `action: "new"`.

   Read `local.md` from the active story folder. For each discovery:
   - Assess relevance score (1-10) based on how broadly applicable it is
   - Prepare JSON array of scored discoveries using **exactly these field names** (the script raises `KeyError` otherwise):

   ```json
   [
     {
       "title": "Short descriptive title",
       "content": "Full explanation of the discovery",
       "type": "decision | constraint",
       "relevance": 8,
       "source_story": "04.001",
       "action": "new",
       "target_id": null
     },
     {
       "title": "Updated title reflecting the current understanding",
       "content": "What changed or was confirmed about the existing entry",
       "type": "constraint",
       "relevance": 8,
       "source_story": "04.001",
       "action": "amend",
       "target_id": "const-012"
     }
   ]
   ```

   > **Field names are strict:** use `content` (not `body`/`description`), and always include `source_story`.
   > `action`/`target_id` are optional — omit both (or use `"action": "new"`) for a genuinely new
   > decision/constraint. Set `"action": "amend"` with the matching `target_id` from step 4.0's
   > list when consolidating into an existing entry. An amend updates that file's title, its
   > tracking metadata, and its `## Context` section to the current understanding, leaving every
   > other section untouched — it refines one finding, it does not regenerate the file, and it
   > does not append a history log; git already keeps that.

   ```bash
   python3 ~/.claude/skills/solution-factory/scripts/discovery_promoter.py auto \
     --discoveries '[...]'
   ```
   Check the result's `amended` list alongside `promoted` — amended items consolidated into an
   existing file and did not create anything new.

   For items needing confirmation → present to user one at a time with a **Recommendation: Yes / No** and a one-sentence reason based on the discovery's breadth of applicability and relevance score. Ask yes/no.

   > **Scope of this rule:** this ask-every-time behavior applies ONLY when a human directly invoked `/solution complete <id>` — that is inherently an interactive command. **If you are executing this step as part of EPIC-4c (autonomous epic run), IGNORE this instruction entirely.** Do not ask here, do not re-read this paragraph as license to ask. Follow EPIC-4c's own step 4 instead, which auto-promotes/discards/defers without ever asking mid-loop, and only surfaces deferred items at EPIC-5 under the `auto_accept_recommendations` gate.
   For confirmed items — carry the same `action`/`target_id` fields through from the
   `needs_confirmation` entry (an amend stays an amend after confirmation):
   ```bash
   python3 ~/.claude/skills/solution-factory/scripts/discovery_promoter.py confirm \
     --discoveries '[...]'
   ```

5. **Regenerate capsules** (if any discoveries promoted):
   ```bash
   python3 ~/.claude/skills/solution-factory/scripts/capsule_generator.py
   ```

6. **Complete the story:**
   ```bash
   python3 ~/.claude/skills/solution-factory/scripts/story_completer.py complete --story [ID] --epic [EPIC_ID]
   ```
   This single call moves the story folder to `done/` **and** syncs its
   `sequence.json` status (plus `completed` timestamp) in the same operation —
   no separate status-update step, so folder location and status can't drift.

7. **Refresh roadmap progress** (writes only when this story finished an epic
   that an active roadmap covers; a no-op otherwise):
   ```bash
   cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/roadmap_store.py refresh --epic [EPIC_ID] --root . || true
   ```
   A warning or error here never blocks the story — mention it and carry on.

8. **Commit .solution-factory/ artifacts:**
   ```bash
   git add .solution-factory/
   git commit -m "Complete story [ID]: [title]"
   ```

9. **Merge — check automerge config and resolve merge target:**
   ```bash
   cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/config_loader.py . | python3 -c "import sys,json; c=json.load(sys.stdin)['config']['stories']; print('automerge=%s merge_branch=%s' % (c.get('automerge', True), c.get('merge_branch', 'main')))"
   ```
   Capture `MERGE_BRANCH` from the output.
   - **If `automerge=True`** → merge immediately without asking:
     ```bash
     git checkout [MERGE_BRANCH]
     git merge --no-ff feature/[STORY_ID]-[slug] -m "Merge story [ID]: [title]"
     git branch -d feature/[STORY_ID]-[slug]
     ```
   - **If `automerge=False`** → ask user for approval, then merge if approved:
     ```bash
     git checkout [MERGE_BRANCH]
     git merge --no-ff feature/[STORY_ID]-[slug] -m "Merge story [ID]: [title]"
     git branch -d feature/[STORY_ID]-[slug]
     ```

11. **Push .solution-factory/ artifacts:**
    ```bash
    git add .solution-factory/
    git commit -m "Update solution-factory artifacts for story [ID]"
    ```

12. **Check if epic is complete:**
    Check sequence.json — if all stories in this epic are `done`:
    ```bash
    python3 ~/.claude/skills/solution-factory/scripts/generate_sequence.py update-epic-status --epic [EPIC_ID] --status completed
    ```

    Display:
    ```
    Epic [EPIC_ID] Complete!
    All [N] stories implemented and merged.

    Next: Run /create-stories to define the next epic, or /solution next to continue.
    ```

    **Roadmap check** — also run this when no `backlog` or `active` stories
    remain but some were `deferred`:
    ```bash
    cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/roadmap_store.py status --epic [EPIC_ID] --root . || true
    ```
    If `epic_finished` is true and `text` is non-empty, print `text` (which
    milestone moved and the recommended next step) in place of the generic
    "Next:" line. Never start that next step yourself. If the command errors,
    ignore it.

    **Only when a human invoked `/solution complete`** (never inside an epic
    run): for each entry in `pending_confirmations`, ask one question — "Is this
    goal met: [goal]?" Finished stories don't prove it. Only on an explicit yes:
    ```bash
    cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/roadmap_store.py confirm [roadmap] [target] --root .
    git add .solution-factory/roadmaps
    git commit -m "Confirm [roadmap] [target]"
    ```

---

# Command: rollback

```bash
python3 ~/.claude/skills/solution-factory/scripts/story_completer.py rollback --story [ID] --epic [EPIC_ID]
```

This single call moves the story folder back to `active/` **and** syncs its
`sequence.json` status in the same operation — no separate status-update step,
so folder location and status can't drift.

Inform user the story is reopened and active.

---

# Command: consolidate

Backward cleanup for decisions/constraints that were already created as
near-duplicates or overlapping sprawl before consolidation existed (or that
slipped through despite it). This is always interactive — merge grouping is a
judgment call worth a human skim, never run it inside an autonomous epic loop.

1. **List everything:**
   ```bash
   cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/discovery_promoter.py list --root .
   ```

2. **Propose merge groups in one pass, covering BOTH decisions AND constraints
   with equal rigor.** Step 1's `list` output already interleaves `adr-*` and
   `const-*` entries — that's deliberate, not incidental. **Do not scan the
   list once for constraint sprawl and call it done; make a second, explicit
   pass over the `adr-*` entries alone before presenting anything.** Decision
   sprawl looks different from constraint sprawl (a superseded technology
   choice never updated when it changed, a stale "current state" ADR left
   describing what used to be true, an ADR that only ever recorded a
   scoping/finding note for one story rather than a durable architectural
   decision) and is easy to skip past if you're pattern-matching on constraint
   examples alone. Read through the titles (pull full content for any group
   you're unsure about) and group entries that cover the same topic/subsystem
   within each type — e.g. five separate Chakra-UI testing-quirk *constraints*
   that belong in one reference file, **or an ADR recording a now-replaced
   library/routing/testing choice that should be corrected or cross-referenced
   against whatever superseded it**, or a constraint plus a later discovery
   that was mistakenly created as a sibling file instead of an amendment to
   it. Do not propose merging entries that are only loosely related (same
   capsule topic bucket is not sufficient — capsule topics are broad keyword
   buckets, not a duplicate signal), and never merge a decision into a
   constraint or vice versa — they record different kinds of knowledge even
   when they share a topic; cross-reference them in the merged content instead
   (e.g. "implements adr-028"). **State explicitly in the presented batch that
   both types were checked** (e.g. "Decisions: no sprawl found" when a pass
   over `adr-*` turns up nothing) rather than silently presenting only
   constraint groups — that's the only way the user can tell decisions were
   actually reviewed rather than skipped.

3. **Present the full batch of proposed groups at once** — not one at a time:
   ```
   Proposed consolidation (N groups):

   1. [target-id]: [proposed merged title]
      merges: [id] [title], [id] [title], [id] [title]
      reason: [why these are the same topic]

   2. ...
   ```
   Wait for one approval covering the whole batch (the user may accept some
   groups and reject others — apply only what's approved).

4. **For each approved group**, draft the merged markdown (same format as
   `discovery_promoter.py` produces — the `# id: title` header, the `**Key:**`
   metadata block, then `## Context` / `## Decision` / `## Consequences`; that
   convention is shared by decisions and constraints alike) covering the union
   of what the sources said,
   with anything genuinely redundant collapsed. Pick the lowest (oldest) ID in
   the group as `target`, then:
   ```bash
   cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/discovery_promoter.py merge \
     --root . --sources '["const-045","const-046","const-050"]' --target const-045 --content '[merged markdown]'
   ```
   Every source other than `target` is reduced to a one-line `Superseded by`
   stub — file stays in place (old references from `done/` story JSON still
   resolve) but the content lives in one file.

5. **Regenerate capsules:**
   ```bash
   cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/capsule_generator.py
   ```

6. **Commit:**
   ```bash
   git add .solution-factory/
   git commit -m "Consolidate overlapping decisions/constraints"
   ```

7. Report a summary table: groups merged, files reduced to stubs, net file
   count before/after.

---

# Command: plan

Create/review a plan for a story without starting implementation.

1. Run Phase 2 (activation) and Phase 3 (planning) from the `start` workflow
2. Save plan.md
3. **STOP** — do not create branch or begin implementation

---

# Command: stop

Pause an active epic run so the user can close Claude and resume later with
`/solution next`.

1. **Find the active epic run:**
   ```bash
   cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/epic_run_manager.py find --root .
   ```

2. **If not found:** display "No active epic run. Use `/solution status` to see
   current state." and STOP.

3. **If found:** stop the run:
   ```bash
   cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/epic_run_manager.py stop --epic [epic_id] --root .
   ```

4. **Display a summary:**
   ```
   Epic [ID] paused — [Title]
   Completed: [list of done story IDs and titles]
   In progress: [current_story ID and title, or "none"; in concurrent mode list every `active` story]
   Remaining: [count of backlog stories]

   In concurrent mode, workers still running in the background may finish
   after the pause; their branches stay in their slots and `/solution next`
   picks them up (EPIC-3c step 0).

   Run `/solution next` to resume.
   ```

5. **Commit the updated epic JSON:**
   ```bash
   git add .solution-factory/epics/[EPIC_ID]/[EPIC_ID].json
   git commit -m "Pause epic [EPIC_ID] run"
   ```

---

# Command: epic

Autonomously implement **every ready backlog story in a target epic**, one after
another, with a single upfront confirmation. This is the "engine" mode: the user
and Claude do the thinking up front (`/ideate` → `/create-stories`); `epic` then
works the approved backlog with minimal human engagement.

**Design in one sentence:** each story is *implemented* by a fresh **worker
subagent** whose heavy context (exploration, diffs, test loops) is discarded when
it returns a green branch; the **main-thread orchestrator** then runs the
*independent* quality gauntlet (code review, security review, docs) and completion
using the real specialized agents — so reviews keep their specialization AND get
author≠reviewer independence, while the orchestrator's own context stays light
(ledger + compact verdicts only).

> **Why the split (harness nesting limit):** this harness caps agent nesting at
> depth 1 — only the main thread can spawn agents; a spawned worker cannot spawn
> its own. So the specialized review agents (`code-reviewer`, `security-engineer`,
> `documentation-writer`) MUST run from the main-thread orchestrator, not from
> inside the worker. The worker therefore owns implementation + testing only; the
> orchestrator owns review + completion. This is what makes autonomous mode the
> equivalent of interactive mode rather than a degraded inline-everything version.

> **The only-two-gates rule:** once EPIC-2's pre-flight confirmation is
> answered `yes`, this loop pauses for a human reply at exactly one further
> point — EPIC-3a's per-merge review, and ONLY when `--review-merges` was
> passed. Nothing else in Phases 1–5, the `complete` logic, or discovery
> promotion may block on a response. In particular: when
> `stories.auto_accept_recommendations` is `true`, every recommendation
> (discoveries, and any other place this skill computes a Yes/No
> recommendation) is applied immediately and only logged — never asked. If
> you find yourself about to output a question mid-loop outside these two
> named gates, that is a bug in how you're executing this skill: stop, find
> the applicable override in EPIC-4/4b/4c, and apply it instead of asking.

Parse the target from arguments:
- The literal word `all` → **ALL_MODE = true**. Run every epic with ready
  stories, in sequence order, back to back. See the "ALL_MODE" callouts
  throughout EPIC-1 through EPIC-5 for how each step adapts.
- A specific epic id (e.g. `epic-03`) → **ALL_MODE = false**, scoped to that
  one epic (existing behavior, unchanged).
- Nothing given → run `get_status.py` and ask the user which epic to run, or
  whether to run `all` (one question).

**Flags:**
- `--review-merges` — pause before every story's merge and show the user exactly
  what is about to land on `[MERGE_BRANCH]`, requiring a yes/no per merge. This is the
  on-demand equivalent of `automerge=false` for a single run; everything else
  stays autonomous (planning, implementation, tests, review all run unattended —
  only the merge is gated). Without this flag the run merges automatically (the
  user opted into autonomy by entering epic mode). **Not valid with `all`** — if
  both are given, tell the user `epic all` always automerges (run individual
  epics with `epic <id> --review-merges` if you want per-merge approval) and stop.

- `--sequential` — run one story at a time even when `epic_run.max_concurrent`
  allows more. Use it for a project whose tests can't run in two worktrees at
  once, or when you want the simpler transcript.

Capture `REVIEW_MERGES = true|false` from the flag and thread it to every worker.
In ALL_MODE, `REVIEW_MERGES` is always `false`.

## EPIC-1: Build the run manifest

- **Single-epic mode:**
  ```bash
  cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/story_resolver.py list --epic [EPIC_ID]
  ```
  If the epic has no `backlog` stories → report "Nothing to run in [EPIC_ID]" and STOP.

- **ALL_MODE:**
  ```bash
  cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/story_resolver.py list
  ```
  No `--epic` filter — this returns every story across every epic. Group the
  `backlog` and `active` entries by their `epic` field, preserving sequence.json
  array order (both across epics and within each epic). This is the whole
  manifest; no separate "which epics are ready" step exists — an epic is
  implicitly in scope the moment one of its stories is ready or active.
  If there are zero `backlog`/`active` stories anywhere → report "Nothing to
  run — no epic has ready stories" and STOP.

Determine the active config (used in the manifest and by every worker — global,
not per-epic, so this runs once regardless of mode):
```bash
cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/config_loader.py . | python3 -c "import sys,json; c=json.load(sys.stdin)['config']['stories']; print('automerge=%s demo_scripts=%s require_tests=%s merge_branch=%s auto_accept_recommendations=%s' % (c.get('automerge',True), c.get('generate_demo_scripts',False), c.get('require_tests',True), c.get('merge_branch','main'), c.get('auto_accept_recommendations',True)))"
```
Capture `MERGE_BRANCH` from the output for use throughout the run.

**Determine the run mode.** Concurrent mode is the default whenever config
allows it; two flags force sequential:
```bash
cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/config_loader.py . | python3 -c "import sys,json; c=json.load(sys.stdin)['config']['epic_run']; print('max_concurrent=%s worktree_setup=%s' % (c.get('max_concurrent',1), c.get('worktree_setup')))"
```
- `MODE = sequential` if `--sequential` or `--review-merges` was passed, or
  `max_concurrent` is 1.
- Otherwise `MODE = concurrent`, `MAX_CONCURRENT` = that value, and
  `WORKTREE_SETUP` = the setup command (may be `None`). Then compute the first
  schedule for the manifest (single-epic mode now; ALL_MODE does this per epic
  at EPIC-3 step 1a):
  ```bash
  cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/schedule_stories.py --epic [EPIC_ID] --in-flight
  ```
  Keep `open_stories` for the pre-flight table. If every open story has
  `declared: false`, say so at the gate — the run will behave sequentially
  because nothing can be proven disjoint — and continue; do not silently
  switch `MODE`.

## EPIC-2: Pre-flight confirmation (the ONLY human gate)

Present the manifest and the config, then **wait for one yes/no**.

- **Single-epic mode:**
  ```
  Autonomous run — [EPIC_ID]: [Epic title]
  Stories to execute (sequence order):
    [ID]  [Title]   complexity [N]   deps: [list|none]
    ...
  Config: automerge=[..] · demo_scripts=[..] · require_tests=[..] · merge_branch=[..] · auto_accept_recommendations=[..]
  Merges: [auto | review each merge (--review-merges)]
  Mode: [sequential | concurrent, up to N at once · worktree_setup: <cmd | none>]

  Run all [N] ready stories autonomously? (yes / no)
  ```
  In concurrent mode, replace the story list with the schedule table so the
  user sees what will actually run together (one row per `open_stories`
  entry):
  ```
    [ID]  [Title]   complexity [N]   files: [a.py, b.py | (none declared — runs alone)]   waits: [deps_pending | —]
  ```
  and add one line naming the stories that lack outputs, if any.

- **ALL_MODE** — one confirmation for the whole cross-epic run, manifest grouped
  by epic in sequence order:
  ```
  Autonomous run — ALL READY EPICS
  [EPIC_ID_1]: [Epic title]
    [ID]  [Title]   complexity [N]   deps: [list|none]
    ...
  [EPIC_ID_2]: [Epic title]
    [ID]  [Title]   complexity [N]   deps: [list|none]
    ...
  Config: automerge=[..] · demo_scripts=[..] · require_tests=[..] · merge_branch=[..] · auto_accept_recommendations=[..]
  Merges: auto (epic all always automerges)

  Run all [N] ready stories across [M] epics autonomously? (yes / no)
  ```

- If **no** → STOP.
- If **yes** → proceed to the loop. Do not ask anything else until the run ends
  or a story blocks. The `run` block on the epic JSON is written per-epic as
  the loop enters each epic (EPIC-3 step 1a) rather than all upfront, since in
  ALL_MODE the full list of epics that will actually be touched isn't fixed in
  advance — later epics' stories only become ready as earlier ones complete
  their dependencies.

  Single-epic mode writes it here, immediately:
  ```bash
  cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/epic_run_manager.py start --epic [EPIC_ID] [--review-merges] --mode [MODE] --root .
  ```

## EPIC-3: Orchestration loop

Maintain a ledger in the main thread: `[{id, title, result, note}]`.

**`MODE = concurrent` → run EPIC-3c instead of the numbered loop below.**
EPIC-3c reuses steps 0, 3, 4 and 5 of this loop by reference; only the
"which story next" and "where does the worker run" parts differ. The
sequential loop is unchanged. Repeat:

0. **Verify the last completed story actually merged.** A `done` story folder
   only means `story_completer.py complete` ran (steps 1–8/11–12 of `complete`)
   — it does NOT guarantee step 9 (the git merge) executed, since a pause/
   interrupt can land between the two. Check for a leftover, unmerged feature
   branch among `done` stories — scoped to `[EPIC_ID]` in single-epic mode, or
   across every epic (`.solution-factory/epics/*/stories/done/*/`) in ALL_MODE,
   since an earlier epic in this same run could be the one with the dangling
   merge:
   ```bash
   cd $(git rev-parse --show-toplevel) && for d in .solution-factory/epics/[EPIC_ID or *]/stories/done/*/; do
     id=$(basename "$d")
     branch=$(git branch --list "feature/${id}-*" | sed 's/^[* ] //')
     if [ -n "$branch" ] && ! git merge-base --is-ancestor "$branch" [MERGE_BRANCH] 2>/dev/null; then
       echo "UNMERGED: $id -> $branch"
     fi
   done
   ```
   For every `UNMERGED` line → finish the merge before doing anything else this
   iteration, honoring `REVIEW_MERGES` exactly as EPIC-4c step 9 would (preview +
   approval at EPIC-3a if `true`; immediate merge if `false` — in ALL_MODE this
   is always `false`):
   ```bash
   cd $(git rev-parse --show-toplevel) && git checkout [MERGE_BRANCH] \
     && git merge --no-ff [branch] -m "Merge story [id]: [title]" \
     && git branch -d [branch]
   ```
   This is the backstop for the exact failure mode where `/solution stop` (or an
   Escape-interrupt that skips it) lands between the completion-artifact commit
   and the merge — it makes the orchestration loop self-healing on every
   resume/iteration instead of trusting that the previous run finished cleanly.

1. **Resolve the next ready story:**
   - Single-epic mode:
     ```bash
     cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/story_resolver.py next --epic [EPIC_ID]
     ```
   - ALL_MODE — no `--epic` filter, so this naturally walks every epic's stories
     in sequence.json order, honoring cross-epic dependencies exactly as `next`
     already does outside epic mode:
     ```bash
     cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/story_resolver.py next
     ```
     Read `epic_id` off the result as `CURRENT_EPIC_ID` — every `[EPIC_ID]`
     placeholder in the remaining steps for this iteration means `CURRENT_EPIC_ID`.

1a. **(ALL_MODE only) Epic-transition bookkeeping.** If `CURRENT_EPIC_ID` differs
    from the epic the loop was in on the previous iteration (or this is the
    first iteration), that's an epic boundary:
    - If there was a previous epic in this run, close its run block so a later
      `find` never mistakes it for a stalled/paused run:
      ```bash
      cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/epic_run_manager.py complete --epic [PREVIOUS_EPIC_ID] --root .
      ```
    - Print a banner: `▶▶ Entering [CURRENT_EPIC_ID]: [Epic title]`
    - Start the run block on the new epic's own JSON (reuses the exact same
      per-epic tracking single-epic mode uses — no separate ALL_MODE state file):
      ```bash
      cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/epic_run_manager.py start --epic [CURRENT_EPIC_ID] --mode [MODE] --root .
      ```
    - In concurrent mode, the previous epic must be fully drained first (no
      in-flight, no startable stories, nothing quarantined — EPIC-3c exit
      rule); then run EPIC-3c for the new epic. Slots are kept across the
      epic boundary; they are removed once at EPIC-5.
    (Sequence.json's own epic `status` field flips to `completed` separately,
    via the existing `complete` step 12 logic — this bookkeeping only concerns
    the pause/resume `run` block, not that field.)

2. **Branch on status:**
   - `status: "complete"` → single-epic mode: this epic's backlog exhausted →
     go to EPIC-5. ALL_MODE: no ready or active story anywhere → every epic's
     backlog is exhausted → go to EPIC-5 (final summary).
   - `status: "active"` → a story is mid-flight (e.g. a prior interrupted run).
     Hand it to a worker in **resume** mode (see worker contract).
   - `status: "ready"` → hand it to a worker in **start** mode.
3. **Implement (EPIC-4):** spawn the worker subagent and **wait** for its
   `IMPLEMENTED | BLOCKED` result.
   - `BLOCKED` → record, update `run.current_story` to this story, **stop the
     loop**, go to EPIC-5 and surface the blocker. Do NOT attempt further stories.
   - `IMPLEMENTED` → proceed to step 4.
4. **Quality gauntlet (EPIC-4b):** the orchestrator runs the independent
   review/security/docs gauntlet against the worker's branch. If it forces rework
   beyond the retry budget → treat as `BLOCKED` (step 3 blocked path).
5. **Complete (EPIC-4c):** the orchestrator runs the `complete` logic
   (discoveries, status, artifact commit, merge per `REVIEW_MERGES`). When
   `--review-merges` is set, this is where the per-merge gate fires (EPIC-3a).
6. **Record & decide:**
   - Story merged & `done` → update `run.current_story` to the next story ID (or
     `null`), append `DONE` to ledger, **loop**.
   - Merge rejected at EPIC-3a → leave branch unmerged, record as held, go to EPIC-5.

   Update `run.current_story` after every story outcome:
   ```bash
   cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/epic_run_manager.py update --epic [EPIC_ID] --story [NEXT_OR_CURRENT_STORY_ID] --root .
   ```

**Announce only a compact line per story** in the main thread — never echo the
worker's internal exploration, diffs, or test output:
```
▶ [ID] [Title] … [DONE | MERGE_PENDING | BLOCKED]  ([one-line note])
```
In ALL_MODE, prefix with the epic id so the transcript stays readable across
epic boundaries: `▶ [CURRENT_EPIC_ID]/[ID] [Title] … [DONE | MERGE_PENDING | BLOCKED]  ([one-line note])`

### EPIC-3a: Merge review (only when `--review-merges` is set)

By this point the orchestrator has already run the worker (implementation +
tests), the quality gauntlet (code review, security review, docs), and the
`complete` logic through discovery promotion, status update, and the
`.solution-factory/` artifact commit — everything except the git merge. Present
the preview:
```
Merge review — [ID] [Title]
  Branch:  feature/[ID]-[slug] → [MERGE_BRANCH]
  Commits: [N]
  Changes: [git diff --stat summary from the worker]

Merge to [MERGE_BRANCH]? (yes / no)
```
- **yes** → the orchestrator runs the merge (the same commands `complete` step 9
  uses), then continues the loop:
  ```bash
  cd $(git rev-parse --show-toplevel) && git checkout [MERGE_BRANCH] \
    && git merge --no-ff feature/[ID]-[slug] -m "Merge story [ID]: [title]" \
    && git branch -d feature/[ID]-[slug]
  ```
  Then run the epic-complete check (`complete` step 12) before looping.
- **no** → leave the branch unmerged for the user, record the story as held, and
  go to EPIC-5. Do not start the next story.

### EPIC-3c: Concurrent loop (`MODE = concurrent`)

Several stories are worked at once, each in its own git worktree ("slot").
Two rules make this safe without locks: **the main project root stays on
`[MERGE_BRANCH]` for the whole run and is the only place the
`.solution-factory/` ledger is written or a merge happens**, and **two stories
run together only when `schedule_stories.py` says their declared files are
disjoint**. Keep an in-memory map `SLOTS = {slot_path: story_id | free}` and
`IN_FLIGHT = [story ids with a running worker or an unfinished gauntlet]`.

**Slot setup (once, before the first story):** create `MAX_CONCURRENT`
worktrees. Each is created detached (a branch is checked out into it per
story); `worktree_setup` runs once per new slot so the worktree has its
dependencies and env files.
```bash
cd $(git rev-parse --show-toplevel) && grep -qx '.sf-worktrees/' .git/info/exclude 2>/dev/null || echo '.sf-worktrees/' >> .git/info/exclude
cd $(git rev-parse --show-toplevel) && for n in $(seq 1 [MAX_CONCURRENT]); do
  [ -d .sf-worktrees/slot-$n ] || { git worktree add --detach .sf-worktrees/slot-$n [MERGE_BRANCH] && ( cd .sf-worktrees/slot-$n && [WORKTREE_SETUP] ); }
done
```
Drop the `( cd … && [WORKTREE_SETUP] )` subshell when `worktree_setup` is
`None`. If it fails, stop and show the error — every slot would fail the same
way.

Then loop:

0. **Backstops (same as sequential step 0, plus one).** Run the unmerged-
   `done`-branch check exactly as sequential step 0. Additionally, for every
   `active` story whose `feature/[ID]-*` branch is **already an ancestor of
   `[MERGE_BRANCH]`**, the merge landed but completion didn't: run EPIC-4c for
   it now (concurrent variant), then continue. Finally, any `active` story that
   is not in `IN_FLIGHT` (a resumed run) is re-attached: find its worktree via
   `git worktree list` (branch `feature/[ID]-*`); if none, check its branch out
   into a free slot (`git -C [SLOT] checkout feature/[ID]-[slug]`) or, if the
   branch doesn't exist, create it from `[MERGE_BRANCH]`; then spawn its
   worker in `resume` mode with the slot path and add it to `IN_FLIGHT`.

1. **Schedule.**
   ```bash
   cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/schedule_stories.py --epic [EPIC_ID] --in-flight [IN_FLIGHT ids...]
   ```
   Always pass `--in-flight` explicitly (with no ids when nothing is running),
   so a quarantined story that is still `active` in the ledger is not counted
   as running.

2. **Start every `startable` story** — in `sequence.json` order, one
   activation at a time, in the main root:
   ```bash
   cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/story_activator.py --story [ID] --epic [EPIC_ID] \
     && git add .solution-factory/ && git commit -m "Activate story [ID]: [title]" \
     && git -C .sf-worktrees/slot-[N] checkout -b feature/[ID]-[slug] [MERGE_BRANCH]
   ```
   The branch is cut *after* the activation commit, so the slot sees the
   story's `active/` folder. Assign the slot in `SLOTS`, add the id to
   `IN_FLIGHT`, and spawn the worker (EPIC-4) in **`slot` mode** with the slot
   path. Spawn all startable workers in **one message** so they run at the
   same time; the Agent tool runs them in the background and notifies you as
   each finishes.

3. **Wait.** If nothing is startable and `IN_FLIGHT` is non-empty, wait for
   the next worker notification — do not poll, do not start anything else.

4. **On a worker result** (one story at a time, in arrival order):
   - Sanity check as EPIC-4, but against the slot:
     `git -C [SLOT] log --oneline [MERGE_BRANCH]..HEAD | head && git -C [SLOT] status --porcelain`.
   - `BLOCKED` → **quarantine**: append `BLOCKED` to the ledger with the
     blocker text, remove the id from `IN_FLIGHT`, free the slot
     (`git -C [SLOT] checkout --detach`), leave the story `active` and its
     branch in place. Do **not** stop the run — go to step 1. Stories that
     depend on it simply never become ready.
   - `IMPLEMENTED` → run the quality gauntlet (EPIC-4b, concurrent variant:
     reviewers work in the slot). Rework re-spawns the worker in the same slot.
     Budget exhausted → quarantine as above. Clean → step 5.

5. **Merge queue — strictly one story at a time.** Never interleave two
   stories' merge-queue steps; finish one before handling another result.
   1. Bring the branch up to date in the slot:
      `git -C [SLOT] merge [MERGE_BRANCH] -m "Merge [MERGE_BRANCH] into feature/[ID]-[slug]"`.
      On conflict: `git -C [SLOT] merge --abort`, then re-spawn the worker in
      `rework` mode with a **merge-conflict notice** listing the conflicting
      files (`git -C [SLOT] diff --name-only --diff-filter=U` before aborting).
      This counts against the same 3-cycle rework budget as review findings;
      when it runs out, quarantine. On `IMPLEMENTED`, return to 5.1.
   2. **Tier 2 in the slot** — the full suite, synchronous, bounded (same
      rules as the worker's testing override), run from `[SLOT]`. This is the
      one full-suite run per story: the worker didn't run it, and EPIC-4c's
      backstop is skipped in concurrent mode. Failure → rework as in 5.1 with
      the failures as findings.
   3. Validate in the slot:
      `python3 .../story_completer.py validate --story [ID] --epic [EPIC_ID] --root [SLOT]`
      and `python3 .../check_plan_complete.py --story [ID] --epic [EPIC_ID] --root [SLOT]`.
      Failure → quarantine (note: "completion validation failed").
   4. Merge in the main root — no checkout, it is already on `[MERGE_BRANCH]`:
      ```bash
      cd $(git rev-parse --show-toplevel) && git merge --no-ff feature/[ID]-[slug] -m "Merge story [ID]: [title]"
      ```
   5. Free the slot **before** completion so the next schedule can use it:
      `git -C [SLOT] checkout --detach`; mark the slot free, remove the id
      from `IN_FLIGHT`. Keep the branch for now — step 0's backstop uses its
      existence to detect a merge whose completion never ran.
   6. Run **EPIC-4c (concurrent variant)** in the main root, then
      `git branch -d feature/[ID]-[slug]`, append `DONE` to the ledger, print
      the story line, go to step 1.

6. **Exit.** When `IN_FLIGHT` is empty and `startable` is empty → the epic is
   drained. Any `held` entries at that point are stories waiting on a
   quarantined story; list them in EPIC-5 as *not started (waits on [ID])*.
   ALL_MODE: if nothing was quarantined, move to the next epic via step 1a;
   otherwise go to EPIC-5.

Progress lines carry the slot: `▶ S[N] [ID] [Title] … [DONE | BLOCKED]  ([note])`
(ALL_MODE: `▶ S[N] [EPIC_ID]/[ID] …`).

## EPIC-4: Worker subagent contract (implementation + testing only)

Spawn **one worker per story** using the Agent tool with the **story-worker**
agent (**model=sonnet**). The worker runs **Phases 1–4 + 5a (testing)** inline in
its own disposable context and STOPS at a green, merge-ready branch — it does NOT
review, complete, or merge. Its autonomous overrides (plan auto-approval, no-human
interview resolution, inline implementation/testing) are pre-baked in its agent
definition.

**Every Agent call in the epic loop — this worker and every EPIC-4b reviewer —
must pass an explicit `name`** (e.g. `worker-[ID]`, `review-[ID]`,
`secreview-[ID]`, `testreview-[ID]`, `docs-[ID]`; append `-2`, `-3`, … for a
rework/re-review cycle to avoid a name collision with the still-idle prior
instance). This is what makes the cleanup rule below possible — an unnamed
agent can't be cleanly targeted by `TaskStop`.

Pass the worker this prompt (fill in the brackets):

> You are implementing ONE story autonomously as part of an epic run.
> Project root: `[ROOT]`. Story: `[ID]` in epic `[EPIC_ID]`. Mode: `[start|resume|slot]`. Merge branch: `[MERGE_BRANCH]` (use this instead of `main` for all git diff, git log, and branch-creation commands).
> [Concurrent mode only:] Slot: `[SLOT]` — work only inside this worktree; your branch `feature/[ID]-[slug]` is already checked out there. Follow your agent definition's `slot` mode rules (no activation, no ledger writes, Tier 1 only). Declared outputs: `[outputs from the story JSON]`.
>
> Execute the `/solution` skill's **Phases 1 through 5a (Two-Tier Testing)** exactly
> as written in `~/.claude/skills/solution/skill.md`, then STOP. Do NOT run code
> review, security review, demo scripts, docs cleanup, or `complete`, and do NOT
> merge — the orchestrator does those. Your autonomous override rules are in your
> agent definition. Do not wait for human input at any gate.
>
> Return ONLY a compact structured payload — no narration:
> ```
> RESULT: IMPLEMENTED | BLOCKED
> STORY: [ID] — [title]
> SUMMARY: <=2 sentences on what shipped (or why blocked)
> BRANCH: feature/[ID]-[slug]
> COMMITS: <count> on the feature branch
> DIFFSTAT: <git diff --stat [MERGE_BRANCH]..HEAD>
> TESTS: tier1=<pass|fail> tier2=<pass|fail>
> DISCOVERIES: <count logged to local.md>
> BLOCKER: <text>   # only if BLOCKED — what's needed from a human
> ```

> **If the Agent tool call itself is rejected or blocked** — the tool result
> says the user declined the tool use, or the auto-mode permission classifier
> denied it (often with a `Reason:` line) — this is NOT the same as the worker
> returning `BLOCKED`; the worker never ran. Do not silently retry, skip the
> story, or jump straight to a generic question. First **surface the rejection
> verbatim** to the user — quote the full tool-result text, including any
> classifier `Reason:`. Then ask how to proceed (e.g. retry the spawn, run the
> story's phases inline in the main thread instead of via a sub-agent, or pause
> the epic run with `/solution stop`). This applies to every Agent spawn in the
> epic loop — the worker here, and the EPIC-4b review/security/docs agents.

After the worker returns `IMPLEMENTED`, do a **cheap sanity check** before
trusting it: confirm the feature branch exists with commits and a clean tree.
```bash
cd $(git rev-parse --show-toplevel) && git rev-parse --verify feature/[ID]-[slug] >/dev/null 2>&1 && git log --oneline [MERGE_BRANCH]..feature/[ID]-[slug] | head && git status --porcelain
```
(Concurrent mode: run the `log` and `status` with `git -C [SLOT]` so the
clean-tree check looks at the worktree the worker used.)
If the branch is missing, has no commits, or the worker reported `IMPLEMENTED` but
tests as `fail`, treat it as `BLOCKED` (note: "worker reported success but branch
not ready") and stop the loop.

**Stop the worker once its result is sanity-checked and logged:**
`TaskStop({task_id: "worker-[ID]"})`. It is never resumed via `SendMessage` in
this workflow — a rework cycle always spawns a fresh worker (EPIC-4b) rather
than continuing this one — so leaving it idle afterward only accumulates
resident agents with nothing left to do. Stop it whether the result was
`IMPLEMENTED` or `BLOCKED`.

## EPIC-4b: Quality gauntlet (orchestrator-run, independent agents)

The branch is green but **unreviewed**. The orchestrator now runs the independent
review passes from the main thread — these are the specialized agents the worker
cannot spawn itself. Run them against `git diff [MERGE_BRANCH]..feature/[ID]-[slug]` exactly
as Phases **5a (independent test review — risk-tiered, below)**, **5a.5 (code
review)**, **5a.6 (security review)**, **5b (demo scripts, config-gated)**, and
**5b.5 (documentation cleanup)** specify. Check out the feature branch first so the
agents see the changes:
```bash
cd $(git rev-parse --show-toplevel) && git checkout feature/[ID]-[slug]
```
**Concurrent variant:** do **not** check anything out in the main root (it
stays on `[MERGE_BRANCH]`). Instead give every reviewer the slot path and tell
it, verbatim: "Work from `[SLOT]` — `cd` there first; run every git and test
command from that directory; the diff to review is
`git diff [MERGE_BRANCH]..HEAD` run there." The documentation-writer commits
its doc updates in the slot on the feature branch, same as it would on a
checkout. Reviewers for different stories may run at the same time; the
rework budget and verdict rules are per story and unchanged.

- **Independent test review (risk-tiered, optional).** The worker already wrote and
  ran tier-1 + tier-2 tests, and EPIC-4c re-runs the full suite as a backstop — so
  for routine stories that is enough. Spawn `test-engineer` (**model=sonnet**) here
  for an *independent* coverage/quality judgment **only when the story is high-risk**,
  i.e. EITHER condition holds:
  - post-YAGNI complexity (from `plan.md`) is **at or above** the configured
    complexity threshold (the top bucket of allowed stories), OR
  - the diff touches a **critical surface** — auth, data access/migrations,
    payments/money, or external I/O.

  When spawned, `test-engineer` runs Phase 5a as written and additionally judges
  whether coverage is adequate for the acceptance criteria. For routine stories
  below both triggers, **skip it** — do not spawn (keeps trivial stories cheap).
- **Spawn `code-reviewer` (5a.5) and `security-engineer` (5a.6) IN PARALLEL** —
  both **model=sonnet**, both in a single message (two Agent calls). They are
  independent and read-only against the same frozen `[MERGE_BRANCH]..feature/[ID]-[slug]`
  diff, so there is no reason to serialize them. Collect both verdicts before
  deciding.
  - Neither reviewer should independently re-run the full test suite as part of
    its review — this is enforced in their own agent definitions
    (`code-reviewer.md`, `security-engineer.md`). The worker's reported
    `tier2=pass`, the risk-tiered `test-engineer` pass above (when run), and
    EPIC-4c's conditional full-suite backstop already cover verification.
    Redundant suite runs from parallel reviewers buy no additional confidence
    and risk colliding on a shared test port with each other or with a
    concurrently-running `test-engineer`.
- **If any of the spawned reviewers returns NEEDS REWORK** (test-engineer included,
  when run) → re-spawn the **story-worker in `rework` mode** on the same branch,
  passing the combined Critical/Important/High findings verbatim. The worker fixes,
  re-runs tests, and returns `IMPLEMENTED`. Then re-run the gauntlet. **Retry
  budget: 3 rework cycles.** If still not clean after 3 → treat as `BLOCKED` (note:
  "gauntlet could not reach clean after 3 rework cycles") and stop the loop.
  **Set `REWORKED = true` for this story if ≥1 rework cycle ran** — EPIC-4c uses
  this to decide whether the full-suite backstop is needed.
- Once code review AND security review are clean → run 5b (if enabled) and 5b.5.
- **Stop each reviewer agent once its verdict is captured and logged** —
  `TaskStop({task_id: "review-[ID]"})`, `secreview-[ID]`, `testreview-[ID]`,
  `docs-[ID]`, whichever ran. Do this immediately after reading the verdict,
  including a `NEEDS REWORK` one: re-review after a rework cycle always spawns
  a fresh, differently-named reviewer (per EPIC-4's naming rule) rather than
  resuming the one that just returned, so nothing is lost by stopping it right
  away. By the time a story reaches EPIC-4c, no agent from its gauntlet should
  still be idle.

This gives reviews their specialization **and** author≠reviewer independence — the
reviewer never sees the worker's reasoning, only the committed diff.

## EPIC-4c: Completion (orchestrator-run)

With the branch green and reviewed, the orchestrator runs the **`complete`
command** logic from the main thread (the worker did NOT do this):

- Steps 1–3: validate completion + `check_plan_complete`, then the full-suite
  backstop **conditionally**: re-run the full suite **only if `REWORKED == true`**
  (the gauntlet forced ≥1 rework cycle) **or any commit changed source since the
  worker returned**. Otherwise the working tree is byte-identical to the worker's
  already-green Tier 2, so the re-run is a guaranteed-pass repeat — **skip it and
  trust the worker's recorded `tier2=pass`**. Always run the cheap
  `validate_completion` + `check_plan_complete` checks regardless.
- Step 4: **first run the same consolidation check as `complete` step 4.0** —
  `discovery_promoter.py list --root .` — and compare each `local.md` discovery
  against existing titles before scoring. This is a deterministic judgment call
  (does this discovery extend/restate something already tracked?), not a
  question for the user, so it runs unchanged inside the autonomous loop: mark
  matches `"action": "amend"` with the matching `target_id`, everything else
  `"action": "new"`. Then read `local.md` and **auto-promote** discoveries
  at/above the `auto_create` relevance threshold (amends update the existing
  file in place instead of creating a new one — check the result's `amended`
  list); **discard** those at/below `auto_discard`; collect in-between items
  into the run's deferred list for EPIC-5, keeping their `action`/`target_id` so
  a later `confirm` still consolidates correctly. **Never ask the user here,
  under any circumstance** — mid-tier items are only collected, never
  presented, during this step. Build each discovery as JSON with exactly these
  field names (the script raises `KeyError` otherwise): `title`, `content` (not
  `body`/`description`), `type` (`decision` | `constraint`), `relevance`
  (1-10), `source_story` (required), plus `action`/`target_id` per the
  consolidation check above. Run:
  ```bash
  cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/discovery_promoter.py auto --discoveries '[...]'
  ```
- Steps 5–8, 11–12: regenerate capsules if needed, flip story status to `done`,
  refresh roadmap progress, commit `.solution-factory/` artifacts, run the
  epic-complete check. **Never ask about a roadmap goal and never run
  `roadmap_store.py confirm` here** — pending confirmations are listed at EPIC-5.
- **Step 9 (merge) — honor `REVIEW_MERGES`:**
  - `false` → merge automatically (the `complete` step 9 commands).
  - `true` → STOP before merge and present the preview at **EPIC-3a**; merge only
    on approval.

**Concurrent variant (EPIC-3c step 5.6):** the merge already happened in the
merge queue and Tier 2 already ran on the integrated branch, so from the list
above: skip step 3 (full-suite backstop) entirely; skip step 9 (merge); run
steps 4–8 and 11–12 in the **main root on `[MERGE_BRANCH]`**, where the merged
`local.md` and `plan.md` now live. Steps 8 and 11 collapse into one commit
(`Complete story [ID]: [title]`) directly on `[MERGE_BRANCH]`; that is the
single-writer rule at work, not a shortcut.

After completion, sanity-check the story is actually `done` before looping:
```bash
cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/story_resolver.py list --epic [EPIC_ID] --status done | python3 -c "import sys,json; print([s['id'] for s in json.load(sys.stdin)['stories']])"
```
If the story is not `done`, treat as `BLOCKED` (note: "completion did not update
status") and stop.

## EPIC-5: Final summary

Mark the run complete (or stopped if blocked) in the epic JSON. In ALL_MODE
this applies to whichever epic was `CURRENT_EPIC_ID` when the loop stopped —
every earlier epic in the run was already closed out by step 1a's
epic-transition bookkeeping, so only the last one is still open:
```bash
# On clean finish:
cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/epic_run_manager.py complete --epic [EPIC_ID] --root .
# On blocker (leaves status=stopped so /solution next can resume):
cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/epic_run_manager.py stop --epic [EPIC_ID] --root .
git add .solution-factory/epics/[EPIC_ID]/[EPIC_ID].json
git commit -m "Finalize epic [EPIC_ID] run status"
```

**Concurrent mode teardown:** remove the slots; keep the branches of
quarantined stories so `/solution next` or an interactive `/solution resume`
can pick them up.
```bash
cd $(git rev-parse --show-toplevel) && for w in .sf-worktrees/slot-*/; do git worktree remove --force "$w"; done; git worktree prune
```

Print a table and next steps. Single-epic mode:
```
Autonomous run complete — [EPIC_ID]
  ✓ [ID] [Title]
  ✓ [ID] [Title]
  ✗ [ID] [Title] — BLOCKED: [reason]   (if any)
  · [ID] [Title] — not started (waits on [blocked ID])   (concurrent mode, if any)

Done: [X]/[N]   Blocked: [Y]   Remaining backlog: [Z]
```

ALL_MODE — group the same ledger by epic instead:
```
Autonomous run complete — ALL EPICS
[EPIC_ID_1]: [Epic title]
  ✓ [ID] [Title]
  ✓ [ID] [Title]
[EPIC_ID_2]: [Epic title]
  ✓ [ID] [Title]
  ✗ [ID] [Title] — BLOCKED: [reason]   (if any, and only in the epic where the run stopped)

Done: [X]/[N] stories across [K] epics   Blocked: [Y]   Remaining backlog: [Z]
```

**Deferred discoveries** (collected by the orchestrator during each story's
EPIC-4c completion): for each one, determine a **Recommendation: Yes / No** and
a one-sentence reason based on the discovery's breadth of applicability and
relevance score.

- **If `stories.auto_accept_recommendations` is `true`** (the default) → you
  MUST NOT output a question or wait for a reply for these items — that would
  pause an autonomous run for a decision the config already made. Apply the
  recommendation automatically — `Yes` → promote it (run `confirm` below),
  `No` → discard it, no script call needed. Log one compact line per item in
  the final summary instead of a per-item prompt, e.g.
  `→ [title]: auto-accepted (Yes) — [reason]` or
  `→ [title]: auto-discarded (No) — [reason]`.
- **If `false`** → present each one at a time to the user with its
  Recommendation and reason, and wait for yes/no as before.

For promoted items (confirmed by the user, or auto-accepted as `Yes`) run
(same strict JSON schema as the `complete` command step 4 — `content` field,
not `body`; `source_story` required; keep whatever `action`/`target_id` EPIC-4c
step 4 already assigned to each item — an item flagged as an amend at
collection time must still amend, not spawn a new file, when confirmed here):
```bash
cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/discovery_promoter.py confirm --discoveries '[...]'
```
Then regenerate capsules if any were promoted:
```bash
cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/capsule_generator.py
```

**Roadmaps:** for each epic this run worked on, run:
```bash
cd $(git rev-parse --show-toplevel) && python3 ~/.claude/skills/solution-factory/scripts/roadmap_store.py status --epic [EPIC_ID] --root . || true
```
If `text` is non-empty, include it in the summary (milestones moved and the next
step) and list any `pending_confirmations` as "waiting for you: run `/roadmap`".
Read only: do not ask or confirm anything. Skip silently on error.

**If a story blocked:** show its `BLOCKER` text and offer 2–3 options (e.g. answer
the open question and re-run `/solution epic [EPIC_ID]`; split the story via
`/create-stories`; or implement it interactively with `/solution start [ID]`).
In ALL_MODE, the blocker stops the entire cross-epic run, not just the epic it
occurred in — any later epics that were queued but not yet reached are left
untouched, exactly as they were before the run started. (Concurrent mode: the
blocker only quarantines that story within its epic — every independent story
in the same epic still ran to completion — but the run still does not advance
to the next epic.)

**If the epic is fully done**, the last story's EPIC-4c completion already flipped
the epic to `completed` (complete step 12). Confirm and suggest `/create-stories`
for the next epic. In ALL_MODE, if every epic that had ready/active stories is
now `completed`, say so explicitly (e.g. "All ready epics complete").

## Epic-runner rules

- **One epic at a time, file-disjoint stories within it** — in sequential mode
  (`--sequential`, `--review-merges`, or `max_concurrent = 1`) exactly one story
  runs at a time. In concurrent mode, stories run together only when
  `schedule_stories.py` proves their declared outputs share no file; a story
  without outputs runs alone. Never run two epics in parallel in either mode.
- **Single writer** — in concurrent mode the main root stays on
  `[MERGE_BRANCH]`; only the orchestrator writes `.solution-factory/` (workers
  touch just their own `plan.md`/`local.md`) and only the orchestrator merges,
  one story at a time through the merge queue. No locks are needed because
  nothing else writes.
- **Stop on first blocker (sequential) / quarantine (concurrent)** — sequential
  mode stops the loop at the first blocker, predictable over "maximize
  throughput." Concurrent mode leaves the blocked story `active`, frees its
  slot, and drains everything that doesn't depend on it; in ALL_MODE either
  way the run does not advance to the next epic after a blocker.
- **Split of duties** — the worker owns implementation + testing (its heavy
  exploration/diff context dies with it); the orchestrator owns the independent
  review/security/docs gauntlet and completion, holding only the ledger and
  compact verdicts. This is forced by the depth-1 nesting limit and is what keeps
  reviews specialized + independent rather than self-reviewed inline.
- **No new gates, no changed processing rules** — `epic` reuses Phases 1–5 and
  `complete` verbatim; it only relocates the review/completion phases to the
  orchestrator and swaps human gates for the overrides above.
- **Spawn rejections are surfaced, not swallowed** — if any Agent tool call in
  the loop is rejected or denied before the agent runs, show the user the raw
  rejection/denial text (including any classifier `Reason:`) before asking how
  to proceed. See EPIC-4 for the exact handling.
- **No idle agents left behind** — every worker and reviewer is spawned with
  an explicit name (EPIC-4) and stopped with `TaskStop` right after its result
  is consumed (EPIC-4/EPIC-4b), because none of them are ever resumed via
  `SendMessage` in this workflow. A run of N stories should exit EPIC-5 with
  zero idle teammates from this epic, not a pile the user has to clean up by
  hand.

