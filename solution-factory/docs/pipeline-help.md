## SOLUTION FACTORY PIPELINE

  /ideate or /bootstrap  →  /create-stories  →  /solution
                 /ideas  →  /create-stories --from-idea  ↗
      /roadmap orders ideas into milestones toward an objective

  /ideate          Greenfield: Q&A-driven brainstorming to design a project from scratch
  /bootstrap       Brownfield: scans an existing codebase and infers all context
  /ideas           Lightweight backlog: capture → triage → plan a single idea, then
                   hand it to /create-stories --from-idea when ready to build
  /roadmap         Orders ideas into outcome milestones for one objective and
                   tracks progress from your ideas and epics
  /create-stories  Breaks an epic into complexity-scored, dependency-tracked stories
  /solution        Implements stories with planning gates, tests, reviews, and merges

## .SOLUTION-FACTORY/ STRUCTURE

  decisions/    ADRs capturing architectural choices with context and trade-offs
  constraints/  Constraint files for tech limits, compliance, and integrations
  docs/         Architecture and requirements docs from ideation or bootstrap
  context/      Capsules auto-injected per story for architectural context
  ideas/        Backlog ideas (IDEA-NNN) from /ideas — raw/triaged/planning/
                planned/promoted/discarded, each with idea.md and (once
                planned) a plan.md
  roadmaps/     ROADMAP-NNN folders from /roadmap, each with roadmap.md and
                roadmap.json (milestones and confirmations)
  epics/        Epic and story JSON files, plans, and completion artifacts
  tests/        Demo scripts generated per story (when generate_demo_scripts=true)
  config.json   Project-level configuration (see KEY CONFIG VALUES below)
  manifest.json Project metadata (name, description, schema version)
  sequence.json Master execution ledger — story order, status, and dependencies

## KEY CONFIG VALUES (config.json)

  stories.merge_branch           Branch stories merge to after /solution complete
                                 Default: "main" — set to "develop" for staging-based CI
                                 or to avoid collisions on shared codebases
  stories.automerge              Merge automatically on /solution complete (default: true)
                                 Set false to require manual approval per story
  stories.require_tests          Enforce tests before a story can complete (default: true)
  stories.generate_demo_scripts  Generate demo scripts per story (default: false)
  stories.max_stories_per_epic   Per-epic story cap — scope beyond the cap splits into
                                 sequential epics rather than dropping work (default: 10)
  stories.auto_accept_recommendations
                                 In autonomous /solution epic runs, auto-apply the
                                 Yes/No recommendation for deferred discoveries at
                                 EPIC-5 instead of asking (default: true). Does not
                                 affect the interactive /solution complete command,
                                 which always asks.
  epic_run.max_concurrent        How many stories /solution epic may work at once, each in
                                 its own worktree slot. Only stories whose declared outputs
                                 don't share a file run together (default: 3; 1 = sequential)
  epic_run.shared_paths          Glob patterns for files every story touches (lockfiles,
                                 CLAUDE.md, ...) ignored by the shared-file check
                                 (default: [".solution-factory/**"])
  epic_run.worktree_setup        Shell command run once per new worktree slot, e.g.
                                 "npm ci && cp ../../.env ." (default: none)
  complexity.threshold           Max complexity score per story (default: 3)
                                 Scores are 1-based: 1 (trivial) up to the threshold,
                                 never 0. Stories over threshold are split — no exceptions
  relevance.auto_create          Discovery relevance score that triggers auto-promotion
                                 to a new ADR or constraint (default: 8)
  relevance.prompt               Score range requiring manual confirmation (default: 5)
  relevance.auto_discard         Score at or below which discoveries are discarded (default: 4)
