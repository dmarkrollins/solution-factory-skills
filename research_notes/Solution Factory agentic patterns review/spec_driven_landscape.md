# Spec-Driven and Structured-Workflow Approaches to Agentic Development (landscape as of Nov 2026)

Research date: 2026-11-22. About 25 tool calls. Primary sources were used where possible: Thoughtworks Radar pages, martinfowler.com, arXiv, AAIF, and the benchmark page. Some tool details come from secondary aggregators and are marked as such.

## 1. Leading frameworks/tools and how they work

### Takeaway
By late 2026 the field has split three ways. The first is heavy, phase-gated spec toolkits (Spec Kit, BMAD, Kiro). The second is a lighter spec-anchored or delta approach (OpenSpec, now Thoughtworks "Trial"). The third is a skills-and-loop approach that drops dedicated spec tooling for agent plan modes plus reusable skills (Superpowers, Every's Compound Engineering, Agent OS v3, Tessl's 2026 pivot, Matt Pocock's skills). The overall trend in 2026 is toward the lighter end.

### Cited Findings
**GitHub Spec Kit**
- It is an MIT-licensed CLI and template set that runs inside existing agents (Copilot, Claude Code, Cursor, Gemini CLI, and others). Its artifacts are prose Markdown: spec.md, plan.md, tasks.md. — [SSOJet comparison](https://ssojet.com/blog/best-spec-driven-development-tools)
- 1.0.0 shipped on 2026-08-21, one year after the first commit. The maintainer says 1.0 does not promise API stability, and a four-layer customization system had grown around the core. — [GitHub releases](https://github.com/github/spec-kit/releases); [tproger](https://tproger.ru/news/spec-kit-1-0-i-eshhyo-desyat-ii-repozitoriev-sobravwih-zvyozdy-za-n)
- Secondary/vendor source: v1.4.0 was current on 2026-11-12 with 40+ agents. It lists nine steps: constitution, specify, clarify, plan, checklist, tasks, analyze, implement, converge. It says `--integration` replaced `--ai`, steps install as agent skills, Git is optional, and tests are optional unless requested. Stars were about 149.5k. I could not confirm the "converge" step in primary docs. — [Taskade blog](https://www.taskade.com/blog/spec-driven-development)
- Thoughtworks Radar (Apr 2026, Assess): its "central idea is a constitution" that captures scope, domain context, versions, coding standards, and repo structure. Teams were mostly using it on brownfield code. They hit **instruction bloat and context rot**, and one team fixed it by moving reusable guidance into skills. The spec → plan → tasks → coding → review lifecycle surfaced issues earlier. Teams saw verbose output and unnecessary defensive checks, which they cut by customizing templates. "Experienced engineers with strong architectural practices get the most value." — [Thoughtworks Radar: GitHub Spec Kit](https://www.thoughtworks.com/en-au/radar/languages-and-frameworks/github-spec-kit)
- Böckeler (Oct 2025, older): Spec Kit produces a constitution plus about 8 files per spec, which she found verbose. Because it creates a branch per spec, she judged it spec-first rather than spec-anchored. — [martinfowler.com](https://www.martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html)

**AWS Kiro**
- It is a VS Code-based IDE plus CLI. The spec workflow is Requirements (user stories plus EARS / GIVEN-WHEN-THEN acceptance criteria) → Design → Tasks, stored in `.kiro/specs/`. "Steering" files are its memory bank: product.md, tech.md, structure.md. — [martinfowler.com](https://www.martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html); [SSOJet](https://ssojet.com/blog/best-spec-driven-development-tools)
- GA added **property-based testing**: it extracts properties from the spec and generates many test cases against them. It also added a CLI that shares steering and config with the IDE, checkpointing, and team plans. — [CIOL](https://www.ciol.com/generative-ai/kiro-reaches-ga-with-property-based-tests-cli-and-team-controls-10799180); [Kiro GA blog](https://kiro.dev/blog/general-availability/)
- Hooks are event-driven automation, with global hooks in `~/.kiro/hooks/`. "Powers" bundle MCP servers, steering, and hooks, and activate on demand. — [Kiro docs: hooks](https://kiro.dev/docs/ide/whats-new-v1/hooks/); [Tessl blog on Kiro CLI](https://tessl.io/blog/kiro-spec-driven-development-platform-hits-prime-time-with-cli-support-in-tow/)
- Pricing: a free tier with 50 credits, and paid tiers from $20 to $200 a month. — [SSOJet](https://ssojet.com/blog/best-spec-driven-development-tools)
- Not confirmed in sources: an exact GA date (sources conflict; Taskade says Nov 2025).

**BMAD Method**
- A role-based, persona-driven framework with product owner, architect, developer, and other agents. — [Taskade](https://www.taskade.com/blog/spec-driven-development)
- v6.0.0 ("The End of Beta!") went stable after alphas in late 2025. Later 6.x releases converted brainstorming to a native skill (6.1), added a UX skill, a **spec-distillation tool**, and Gemini Gem/Custom GPT bundles (6.8), and added more installers (6.12). "Quick Dev" was renamed "Build", with shims kept until v7. — [BMAD releases](https://github.com/bmad-code-org/BMAD-METHOD/releases); [v6.8.0](https://newreleases.io/project/github/bmad-code-org/BMAD-METHOD/release/v6.8.0); [v6.12.0](https://newreleases.io/project/github/bmad-code-org/BMAD-METHOD/release/v6.12.0)
- Stars were about 55.3k on 2026-11-12 (secondary). — [Taskade](https://www.taskade.com/blog/spec-driven-development)

**OpenSpec**
- Thoughtworks Radar placed it at Assess in Apr 2026 and moved it to **Trial in Nov 2026**. It is lightweight and tool-agnostic. The minimal workflow is **propose → apply → archive**. Changes are **deltas against a persistent source-of-truth spec**, not full upfront specs. Teams reported success on brownfield code, including retrofitting specs onto existing code, with more predictable output and fewer unintended changes. Caution: maintaining the persistent spec "still takes discipline". Archiving deltas helps contain the Markdown sprawl. The Radar also advises checking whether native agent capabilities make SDD tooling unnecessary. — [Thoughtworks Radar: OpenSpec](https://www.thoughtworks.com/radar/tools/openspec)
- Stars were about 74.7k (secondary). — [Taskade](https://www.taskade.com/blog/spec-driven-development)

**Tessl**
- It started as "spec-as-source": a 1:1 spec-to-file mapping with a "GENERATED FROM SPEC - DO NOT EDIT" header (Böckeler, 2025). — [martinfowler.com](https://www.martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html)
- On 2026-01-29 it pivoted to "Skills on Tessl: the package manager for agent skills" and now calls itself an "Agent Enablement Platform". It has review evals and task evals (baseline vs with-skill score), with repo evals in beta. The registry had 3,000+ skills by June 2026, and a Snyk partnership (Mar 2026) attaches security scores to skills. The spec-as-source regeneration engine is reportedly still closed beta. — [Tessl skills launch](https://tessl.io/blog/skills-are-software-and-they-need-a-lifecycle-introducing-skills-on-tessl/); [Tessl task evals](https://tessl.io/blog/introducing-task-evals-measure-whether-your-skills-actually-work/); [CodeMySpec Tessl review](https://codemyspec.com/blog/tessl-review)
- Funding of $125M and the "software factories built from agent skills" positioning come from a secondary source. — [Taskade](https://www.taskade.com/blog/spec-driven-development)

**Agent OS (Builder Methods)**
- v3.0.0 (Jan 2026) **moved spec creation into the agent's native plan mode**, such as Claude Code's, which it calls "the recommended 2026+ approach". It retired the v2 implementation and orchestration phases. v2 had a six-phase flow from product planning to implementation. — [Agent OS releases](https://github.com/buildermethods/agent-os/releases); [Agent OS v2 workflow](https://buildermethods.com/agent-os/v2/workflow); [everydev.ai](https://www.everydev.ai/tools/agent-os/llms.txt)

**Superpowers (obra / Jesse Vincent)**
- It is a skills library with this pipeline: brainstorm → write plans → set up git worktree → **subagent-driven development** (a fresh subagent per task, with a two-stage review between tasks: spec compliance first, then code quality) or executing-plans (batched, with checkpoints) → debug → verify → code review → finish branch. It is installed per harness (Claude Code, Codex, OpenCode). Versions 6.2 and 6.3 are referenced in 2026 materials. — [Mintlify: Superpowers workflow](https://mintlify.com/obra/superpowers/concepts/workflow); [skills.sh subagent-driven-development](https://www.skills.sh/obra/superpowers/subagent-driven-development)

**Every's Compound Engineering plugin**
- The loop is plan → work → review → **compound**. A newer version is brainstorm → plan → work → simplify → review → compound. `/ce-compound` writes learnings that later `/ce-brainstorm` and `/ce-plan` read as grounding. Every says plan plus review should be about 80% of engineer time. Co-maintained by Kieran Klaassen and Trevin Chow, with 10k+ stars. — [Every guide](https://every.to/guides/compound-engineering); [GitHub repo](https://github.com/EveryInc/compound-engineering-plugin); [Will Larson commentary](https://lethain.com/everyinc-compound-engineering/)

**Matt Pocock skills / "Grilling"**
- The Thoughtworks Radar lists **"Grilling"** as a technique: the agent interviews you about a plan before acting, to resolve ambiguity and avoid guessing. It "counters codebase cognitive debt". The best-known version is mattpocock/skills (grill-me, grill-with-docs; the latter leaves files on disk). Secondary sources put Grilling in Trial in Nov 2026. — [Thoughtworks Radar: Grilling](https://www.thoughtworks.com/radar/techniques/grilling); [AI Hero](https://aihero.dev/skills-grilling); [Taskade](https://www.taskade.com/blog/spec-driven-development)
- The mattpocock skills repo reportedly has about 323k stars, far more than any SDD framework (secondary, unverified). — [Taskade](https://www.taskade.com/blog/spec-driven-development)

**Research and academic workflows (2026)**
- "A Gated Spec-Driven Workflow" (arXiv 2611.05094, Nov 3 2026) studies a Claude Code workflow very close to Solution Factory. The user approves each stage (spec → plan → tasks). A reviewer subagent checks artifacts against a fixed defect list. An executor subagent may only modify files declared in its task. A file-inventory check runs after each task block. — [arXiv](https://arxiv.org/abs/2611.05094)
- Other 2026 arXiv entries were seen only by title: "The Spec Growth Engine: Spec-Anchored, Code-Coupled, Drift-Enforced Architecture" (2606.27045) and "SDAD: Spec-Driven Agentic Development for the AI-Native SDLC" (2608.20341). — [arXiv 2606.27045](https://arxiv.org/pdf/2606.27045); [arXiv 2608.20341](https://arxiv.org/pdf/2608.20341)

### Inferences
- Solution Factory sits closest to BMAD and Spec Kit on weight: many phases and many artifacts. Its per-story subagent workers plus independent review gates resemble Superpowers' subagent-driven development and the gated arXiv workflow.
- The vendors that moved in 2026 moved toward lighter workflows. Agent OS handed spec creation to plan mode. Tessl pivoted from specs to skills. Spec Kit steps became skills. BMAD converted features to skills. Packaging workflow steps as skills is now the common format, and Solution Factory already uses it.

### Gaps
- Taskmaster (claude-task-master) and cc-sdd: searches returned nothing usable, so I have no 2026 status.
- AI Engineer World's Fair 2026 talks: only a Tessl/Patrick Debois listing was found ([ai.engineer](https://www.ai.engineer/orgs/tessl)). There is no talk content.
- I could not confirm a Kiro GA date or Spec Kit's "converge" step from primary docs.

## 2. Converging standard artifacts

### Takeaway
The de facto standard is a three-file per-feature split (requirements/spec → design/plan → tasks) on top of a persistent, always-loaded context layer: AGENTS.md/CLAUDE.md, steering files, or a constitution. Acceptance criteria are written as EARS or Given/When/Then. ADRs are present but less central, and Thoughtworks now flags stale ADRs and specs as a hazard.

### Cited Findings
- Kiro: requirements.md (EARS / Given-When-Then), design.md, tasks.md. Spec Kit: spec.md, plan.md, tasks.md plus a constitution. — [SSOJet](https://ssojet.com/blog/best-spec-driven-development-tools); [martinfowler.com](https://www.martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html)
- Böckeler separates feature-specific **specs** from a cross-session **memory bank**: Kiro steering (product.md, tech.md, structure.md) or the Spec Kit constitution. — [martinfowler.com](https://www.martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html)
- AGENTS.md: released by OpenAI in Aug 2025 and a founding project of the Linux Foundation's Agentic AI Foundation (Dec 9 2025), alongside MCP and goose. It is plain Markdown with no schema and no required fields. Reported adoption is 60k+ projects, read by Cursor, Copilot, Gemini CLI, Devin, Amp, and VS Code. Claude Code reads CLAUDE.md natively rather than AGENTS.md. — [Linux Foundation press](https://www.linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation); [IT Brief](https://itbrief.news/story/linux-foundation-launches-agentic-ai-open-standards-hub); [AAIF blog](https://aaif.io/blog/measuring-agents-md-what-five-runs-show-that-one-doesn-t)
- SPECMINE corpus (Agarwal & Vasilescu, Aug 2026): about 470,795 spec files across 73k+ repos. Kiro, Spec Kit, and OpenSpec are the dominant tools, and 81.2% of spec-touching PRs also modified code. — [AlphaXiv 2608.25202](https://www.alphaxiv.org/abs/2608.25202)
- OpenSpec adds a distinct artifact type: **change deltas** (proposals) separate from the persistent "current truth" spec, which are archived after apply. — [Thoughtworks Radar: OpenSpec](https://www.thoughtworks.com/radar/tools/openspec)
- Skills (SKILL.md) are becoming the packaging unit for workflow steps and reusable guidance (Spec Kit steps as skills, Tessl registry, BMAD native skills, the Thoughtworks team moving constitution content into skills). — [Thoughtworks Radar: Spec Kit](https://www.thoughtworks.com/en-au/radar/languages-and-frameworks/github-spec-kit); [Tessl](https://tessl.io/blog/skills-are-software-and-they-need-a-lifecycle-introducing-skills-on-tessl/)

### Inferences
- Solution Factory's artifacts line up with these patterns. Its constraints/ADRs work like a constitution or steering layer. Its stories plus plan.md work like spec/design/tasks. Its story-as-JSON with dependency sequencing is less common, though Taskmaster historically used JSON tasks (not verified for 2026).
- No major tool uses demo scripts as a standard artifact. Kiro's property-based tests derived from specs are the closest "prove the spec" artifact.

### Gaps
- I found no source on whether ADRs specifically, as opposed to specs in general, measurably help agents.

## 3. Criticisms and lighter-weight alternatives

### Takeaway
The main criticisms are consistent across sources. SDD imposes one heavy workflow regardless of task size, its Markdown is tedious to review, it gives a false sense of control, it risks a waterfall regression that blocks learning, it costs about 30–45% more tokens in the spec phase, and its documents sprawl and go stale. The response is "right-size the ceremony": plan mode, grilling interviews, a short AGENTS.md, spec deltas, and skills.

### Cited Findings
- Thoughtworks Radar **"AI-driven documentation sprawl" was placed in CAUTION on Nov 4 2026**. It says Spec-kit, BMAD, and similar tools flood repos with Markdown that creates "an illusion of quality and progress" yet faces no automated checks. Repos fill with verbose, contradictory specs, a "big ball of documentation mud". Agents reading stale or conflicting docs and **outdated decision records** waste context and write weaker code. The recommendation is to treat Markdown as first-class, and to have humans prune, refine, and consolidate it. — [Thoughtworks Radar](https://www.thoughtworks.com/radar/techniques/ai-driven-documentation-sprawl)
- Thoughtworks Radar SDD blip (Nov 2025, Assess, older): the workflows are "elaborate and opinionated", some "generate lengthy spec files that are hard to review", the intended user is unclear, and "handcrafting detailed rules for AI ultimately doesn't scale." — [Thoughtworks Radar: SDD](https://www.thoughtworks.com/radar/techniques/spec-driven-development)
- Böckeler (Oct 2025): Kiro turned a small bug into 4 user stories with 16 acceptance criteria, "like using a sledgehammer to crack a nut". "I'd rather review code than all these markdown files". Agents ignored instructions, for example by duplicating existing classes, which creates a false sense of control. She draws a model-driven development analogy and warns of "the downsides of both MDD and LLMs", closing with "Verschlimmbesserung". — [martinfowler.com](https://www.martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html)
- Kent Beck: a full upfront spec "encodes the (to me bizarre) assumption" that nothing is learned during implementation. Martin Fowler: "the learning loop of experimentation is essential." Matt Pocock: spec frameworks "take away your control", and he stopped keeping large specs. Francois Zaninotto (Marmelab, Nov 2025): a small date-display feature generated 8 files and about 1,300 lines of docs, and it "reminds me of the Waterfall model". All quotes are via secondary source; I did not verify them against originals. — [Taskade](https://www.taskade.com/blog/spec-driven-development)
- Thoughtworks blog: spec drift and hallucination are "inherently difficult to avoid", so deterministic CI/CD is still needed. Over-formalized specs can slow feedback as in early waterfall. — [Thoughtworks blog](https://www.thoughtworks.com/en-us/insights/blog/agile-engineering-practices/spec-driven-development-unpacking-2025-new-engineering-practices)
- Yuval Yeret: SDD becomes waterfall "when it helps us avoid the learning that product discovery requires". Roger Wong (Mar 2026): it looks like waterfall, but AI shrinks the build cycle, which changes the calculus. Utsab Pant: hotfixes go straight to code, and "a stale spec is worse than no spec" because the agent trusts it. — [Yeret](https://yuvalyeret.com/blog/spec-driven-development-isnt-waterfall-unless-youre-using-it-that-way/); [Wong](https://rogerwong.me/2026/03/spec-driven-development); [Pant](https://utsabpant.com/blog/spec-driven-development-without-the-hype)
- Token cost: the spec phase takes 28% (OpenSpec) to 44% (BMAD) of median per-ticket tokens. BMAD costs $4.23 per merged ticket against $2.43 for no-spec. — [Uvik benchmark](https://uvik.net/blog/spec-driven-development-benchmark/)
- Lighter alternatives:
  - Agent OS v3 uses native plan mode. — [Agent OS releases](https://github.com/buildermethods/agent-os/releases)
  - OpenSpec uses propose/apply/archive deltas. — [Thoughtworks](https://www.thoughtworks.com/radar/tools/openspec)
  - Grilling is an interview before acting. — [Thoughtworks](https://www.thoughtworks.com/radar/techniques/grilling)
  - Short, concrete AGENTS.md files outperform long ones. — [AAIF](https://aaif.io/blog/measuring-agents-md-what-five-runs-show-that-one-doesn-t)
  - Plan modes and execution plans are the "lightest form of spec-first". — [Taskade](https://www.taskade.com/blog/spec-driven-development)

### Inferences
- Solution Factory's full gauntlet (ideate → ADRs → epics → stories → plan → implement → test → three reviews → demo) is exposed to the "sledgehammer for a nut" critique unless it has a fast path for small or bug-fix work. The /ideas skill may partly serve this role. The benchmark shows no spec benefit on bug fixes, refactors, or tickets touching fewer than 3 files.
- The documentation-sprawl Caution applies directly to accumulating ADRs, capsules, and per-story plans. A pruning or consolidation step, like the existing "discovery consolidation" commit, matches what Thoughtworks recommends.

### Gaps
- No primary Simon Willison 2026 commentary on SDD was found in this pass.
- Hacker News threads were not reviewed.

## 4. Living documentation, spec/code sync, and capturing discoveries

### Takeaway
Most tools are still effectively "spec-first" and leave maintenance vague. The approaches that actually tackle sync are OpenSpec (persistent spec plus archived deltas), Kiro (property-based tests derived from specs, plus hooks), Tessl's original spec-as-source idea (largely unrealized), and drift-enforcement research. Capturing learnings across tasks is handled best by Compound Engineering's explicit "compound" step, which writes learnings back into the agent's context files.

### Cited Findings
- Böckeler: all the tools she reviewed are spec-first, few aim for spec-anchored or spec-as-source, and the maintenance strategy is "left vague or totally open". — [martinfowler.com](https://www.martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html)
- OpenSpec's spec-anchored deltas against persistent specs are its main difference from Spec Kit and Kiro, but maintenance "still requires discipline". — [Thoughtworks Radar: OpenSpec](https://www.thoughtworks.com/radar/tools/openspec)
- Spec Kit and Kiro both assume greenfield specification, so brownfield use needs reconstruction of current behavior first. OpenSpec is built for modifying existing systems. — [SSOJet](https://ssojet.com/blog/best-spec-driven-development-tools)
- Kiro property-based testing extracts general properties from specs and tests code against them, a mechanical spec-to-code check. Critics note that Spec Kit has no verification loop and that passing unit tests is not proof the feature works. — [CIOL](https://www.ciol.com/generative-ai/kiro-reaches-ga-with-property-based-tests-cli-and-team-controls-10799180); [SSOJet](https://ssojet.com/blog/best-spec-driven-development-tools)
- Uvik benchmark measured drift: merged code diverged from its spec in 7.9% of spec-arm tickets overall. Drift ranged from 2.4% (OpenSpec) and 4.9% (Kiro) to 12.2% (BMAD) and 12.5% (Spec Kit). The benchmark **did not test long-term living-spec maintenance**. — [Uvik](https://uvik.net/blog/spec-driven-development-benchmark/)
- Compound Engineering: `/ce-compound` writes learnings that later brainstorm and plan steps read, and Every's guide says to fold new patterns into CLAUDE.md and create new agents when warranted. — [GitHub](https://github.com/EveryInc/compound-engineering-plugin); [Every guide](https://every.to/guides/compound-engineering)
- Thoughtworks recommends that humans prune and consolidate generated context to prevent contradictory, stale docs. — [Thoughtworks Radar](https://www.thoughtworks.com/radar/techniques/ai-driven-documentation-sprawl)
- BMAD 6.8 added a "spec-distillation" tool. Its exact function is unverified, but the name suggests condensing specs. — [v6.8.0](https://newreleases.io/project/github/bmad-code-org/BMAD-METHOD/release/v6.8.0)

### Inferences
- Solution Factory's discovery tracking with consolidation corresponds to Compound Engineering's compound step. Few SDD toolkits (Spec Kit, Kiro) have an equivalent first-class "learnings" artifact, so this looks like a real strength.
- The weak spot, as across the field, is keeping ADRs, constraints, and story specs true after code changes. The approaches with evidence are delta-plus-archive (OpenSpec) and executable checks derived from specs (Kiro PBT).

### Gaps
- I found no rigorous evidence on how well any tool keeps specs in sync over months.

## 5. Evidence of results

### Takeaway
The evidence is thin and mixed. The only peer-reviewed large-scale study (ESEM 2026) found **no defect reduction** from spec artifacts in open-source PRs, though it did not test Spec Kit or Kiro output. A vendor-run 50-ticket benchmark found spec frameworks raised merge rate (72% → 80–84%) and cut review defects (0.86 → 0.39–0.57 per ticket), but only on multi-file features and pipelines, not on bug fixes or refactors. Qualitative reports are consistent: agent behavior becomes more predictable, at the cost of more planning and review.

### Cited Findings
- **ESEM 2026, Brenn Hill**, "Specification Artifacts in Open-Source Pull Request Workflows Do Not Reduce Defects": 88,052 PRs from 119 repos. Spec quality had no relationship with defects (p=0.164) or rework (p=0.860), and specs did not constrain the scope of AI-tagged changes (p=0.997). The raw link disappeared after controlling for task complexity. The measured artifacts were mostly issue references, and **no repo in the sample committed Spec Kit or Kiro output**. — [Dagstuhl LIPIcs ESEM 2026.84](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ESEM.2026.84)
- **Uvik SDD Benchmark (Oct 15 2026, vendor-run)**: 50 brownfield Python tickets, claude-sonnet-5, blind senior reviewer, noise about ±10pp on merge rate.

  | Arm | Merge rate | Cost per merged ticket | Defects per merged ticket | Median time | Spec overhead |
  |---|---|---|---|---|---|
  | No-spec control | 72% | $2.43 | 0.86 | 29 min | n/a |
  | Spec Kit | 80% | $3.33 | 0.57 | 44 min | 18 min |
  | Kiro | 82% | $2.35 | 0.39 | 41 min | 16 min |
  | BMAD | 82% | $4.23 | 0.49 | 55 min | 28 min |
  | OpenSpec | 84% | $2.71 | 0.40 | 36 min | 12 min |

  Gains of about 30pp came on feature and data-pipeline tickets, with **no gain on bug fixes or refactors**. Gains were meaningful on tickets touching 3+ files, and on small tickets the control matched the best spec arm. Specs covering 6+ of 8 checklist items merged 89.3% of the time vs 60% for weaker specs. Caveats: single team, Python only, Kiro tested in its own IDE, and the publisher sells services. — [Uvik](https://uvik.net/blog/spec-driven-development-benchmark/)
- The ESEM and Uvik results conflict. ESEM measured real-world, mostly issue-link "specs" at scale. Uvik measured structured SDD tools in a small controlled setting.
- **Agarwal et al. 2026 (SPECMINE)**: 21 interviews plus 470,795 spec files. Practitioners report "more reliable agent behavior alongside greater planning and review costs." — [AlphaXiv](https://www.alphaxiv.org/abs/2608.25202); [Taskade](https://www.taskade.com/blog/spec-driven-development)
- **Gated workflow audit study (arXiv 2611.05094, Nov 2026)**: 9 features across 7 projects. 5 of 9 features completed fully, and 288 of 581 planned tasks were completed block by block. The executor left only 1 undeclared change, which the check caught, though its reports show other protocol departures. Orchestrator checks flagged undeclared changes in 11 of 247 block checks. Work was stopped in only 4 cases. Key limitation: **the orchestrator is the same model that runs and judges its own checks.** — [arXiv](https://arxiv.org/abs/2611.05094)
- **AAIF AGENTS.md test (Jul 22 2026)**: a 12-line AGENTS.md, Copilot CLI, five runs per condition. On an ambiguous task it gave a median 27% less wall time, 24% fewer credits, and 26% smaller diffs. On a multi-file task the gain was about 9–10%, and it eliminated tail-run wandering. A single run had misleadingly shown it 44% slower. Conclusions: short, concrete files beat long ones, and the file is guidance, not enforcement. — [AAIF](https://aaif.io/blog/measuring-agents-md-what-five-runs-show-that-one-doesn-t)
- Anecdotal: a live Spec Kit session (Aug 2026) took about 1 hour, with about 25 minutes of implement, and ended with 77 passing tests (secondary). — [Taskade](https://www.taskade.com/blog/spec-driven-development)

### Inferences
- The best-supported claims Solution Factory can make are narrow. Structured specs help on multi-file features. A good AGENTS.md/CLAUDE.md-style context helps, and short beats long. Independent gates catch scope creep. The audit study's "self-judging orchestrator" limit argues for gates run by separate reviewer agents or deterministic checks, which Solution Factory's separate review/security/docs agents partly do.
- Spec quality matters more than spec presence (89% vs 60% merge). A completeness checklist for stories may be worth more than extra phases.

### Gaps
- No credible independent (non-vendor) controlled benchmark of the SDD tools was found.
- No primary Kent Beck or Simon Willison 2026 pieces were retrieved; the Beck quote is secondhand.
- No long-horizon (multi-month) studies of living-spec maintenance exist that I could find.
