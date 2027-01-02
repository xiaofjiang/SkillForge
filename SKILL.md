---
name: skillforge
description: Create a new skill, or split or merge skills; first checks whether an existing one already covers it. Triggers, make a skill for. NOT for changing an existing skill (skill-edit).
license: MIT
metadata:
  version: 4.0.0
  status: active
  review-by: 2027-06-11
  model: claude-opus-5-6
  subagent_model: claude-opus-5-6
  domains: [meta-skill, automation, skill-creation, orchestration, agentic, routing]
  type: orchestrator
  inputs: [any-input, user-goal, domain-hints]
  outputs: [SKILL.md, references/, scripts/, SKILL_SPEC.md, recommendations]
---

# SkillForge 4.0 - Intelligent Skill Router & Creator

*Last updated: 2026-12-25 (every outside model has full clearance; Xiao, chat); 2026-12-24 (Astra 6.3 replaces Sol as the standing GPT model; Xiao, chat, bead claude-code-elw8); 2026-12-24 (packing shows the file list first, waits for her yes, and refuses private files; Xiao, hub card q644 D10 A, bead claude-code-9ui9); 2026-12-24 (last small fixes of the skills audit: triage finds a skill by its own name; hub card q612 A, bead claude-code-9ui9); 2026-12-24 (skills audit fixes: commands that run here, index rebuilt before triage, Thin-Skill Standard, who builds scripts, what blocks the panel, no improvement mode, her yes on name and folder; hub card q612 A, bead claude-code-9ui9); 2026-12-24 (skills audit fixes: a new skill is built and tested outside the live skills folder, then copied in; hub card q612 A, bead claude-code-9ui9); 2026-12-22 (description shortened after a trigger test; Xiao, hub card q478 A, bead claude-code-k7et.7); 2026-12-22 (superpowers pointers replaced: the plugin is off; hub card q480-superpowers-leftovers A, bead claude-code-k7et.7); 2026-12-21 (Opus 5.6 model ids; Xiao, card q440, bead claude-code-en97); 2026-12-11 (validate-skill.py parses frontmatter as real YAML through Ruby when PyYAML is missing, and checks top-level keys plus metadata status and review-by; this skill's own metadata gained both; review r3); 2026-12-11 (template description double-quoted so a ": " in it still parses, review r3; template frontmatter: version, status and review-by under metadata so quick_validate passes; validate-skill.py reads the same shape; review r2); 2026-12-11 (model ids moved from Opus 4.5 to Opus 5.5 here, in the config reference and the synthesis diagram; the new-skill template no longer pins a model; bead claude-code-q162.4)*

Analyzes ANY input to find or create the right skill; a change to an existing skill goes to `skill-edit`.

Trimmed 2026-07 (System-Audit AUDIT-028) to its used core: Phase-0 triage, the create/improve decision, the spec+generation workflow, and output conventions. The deep analysis ceremony (11 thinking lenses, regression questioning, multi-agent synthesis panel, consensus protocol, evolution/timelessness scoring, architecture pattern selection, config, changelog) moved to `references/`: load a reference when you need the full framework, not on every invocation. This repo is forked to `xiaofjiang/SkillForge` (AUDIT-049) so local edits like this one persist and sync via normal machine setup instead of living only in an untracked clone (`~/.claude/.gitignore` still excludes `skills/skillforge/`; clone the fork, not upstream: see Extension Points).

---

## Quick Start

**Any input works.** SkillForge figures out what you need:

```
SkillForge: create a skill for birthday gifts   → creates (after duplicate check)
improve the ticktick skill                      → goes to skill-edit
do I have a skill for web design mocks?         → recommends web-design
```

## Triggers

**Creation:** `SkillForge: {goal}` · `create skill` · `design skill for {purpose}` · `ultimate skill` · `skillforge --plan-only`
**Routing:** `{any input}` · `do I have a skill for` · `which skill` / `what skill` · `help me with` / `I need to`

## Process Overview

```
ANY INPUT → Phase 0: Triage (classify, scan ecosystem, decide) →
  USE_EXISTING → done
  IMPROVE_EXISTING → hand to skill-edit
  CREATE_NEW → Phase 1 Analysis → Phase 2 Spec → Phase 3 Generate → Phase 4 Synthesis Panel → done
  COMPOSE / CLARIFY → hand off / ask
```

Phase 1 (deep analysis: 11 thinking lenses, regression questioning, automation analysis) and Phase 4 (multi-agent synthesis panel) are full frameworks documented in `references/`: see the References section below. This file covers Phase 0 (below, in full), and the spec+generation workflow (Phase 2/3) that most invocations actually need.

## Commands

| Command | Action |
|---------|--------|
| `SkillForge: {goal}` | Full run, stopping for Xiao's yes on the skill's name and folder |
| `SkillForge --plan-only {goal}` | Generate specification only |
| `SkillForge --quick {goal}` | Reduced depth (not recommended) |
| `SkillForge --triage {input}` | Run Phase 0 triage only |

---

## Step 0: Change-loop on-ramp (do this FIRST, before Phase 0)

Before creating or materially editing a skill, load `~/.claude/references/Change-Loop.md` and state three things up front (the build-new on-ramp from the global CLAUDE.md, mechanized here so it fires by trigger, not memory):

1. **Expectation**, one sentence: "after this skill exists / this edit lands, X should happen."
2. **Reversibility plan**: dry-run the edit, archive-not-delete, one atomic commit per change.
3. **Verification step**: how you will confirm it worked, which for skills is the pre-deploy subagent test below.

Then proceed to triage.

## Standards every skill must meet (enforce at generation)

These are non-negotiable and apply to every skill made here, a split or a merge included. Check them in the Phase-4 panel review, not just at the end.

- **Never embed an integration recipe. Point at the Integration Registry.** If the skill touches ANY external service (TickTick, Notion, Monday, BrightData, Gmail, Dropbox, email, the Photo/Video Bank), it must NOT copy the call mechanics (token load, curl/API syntax, MCP-vs-script choice, endpoint, version headers) into the skill. It says "do X per the Integration-Registry [Service] section" and keeps only its own workflow logic (which board/DB/column, when, formatting). The mechanics live in exactly one place: `~/.claude/references/Integration-Registry.md`. If the service has no registry section yet, add the section there first, then point at it. This is the registry-first rule from System-Audit I-10; embedding a recipe is the drift bug the registry exists to kill (one MCP rename used to rot ~12 skills silently).
- **Guardrails are not a procedure. Ship both.** A skill made only of gates, refusals, anti-pattern tables and error classes tells a session when it has gone WRONG but never what to DO, in what order, checking what, before moving on. Every session then improvises the path between the gates, and each improvises differently because it cannot see what the last one chose, so the errors rhyme without repeating. Any skill with more than a couple of gates needs numbered, mostly-required steps stated concretely enough that two different sessions produce the same artifacts in the same places. Two constraints that come with it: branch by SHAPE rather than writing one long file, because a runbook long enough to cover everything becomes a document nobody reads and is then decoration that also lies; and every human-review step carries a note saying what would have to be true to retire it. One step earns its place by default: before editing any file, state what is BOUND to it, because on 2026-08-25 a correct five-string fix silently invalidated three receipts when nothing in the process asked what points at this. Diagnosis is Xiao's, 2026-08-25, carried here from bead claude-code-9m6f (catalog runbook) when that bead was closed under ruling D5-B on 2026-09-07: the catalog pipeline it was written for is retired, the observation about skills is not.
- **Lifecycle frontmatter at birth (I-13).** Every new skill gets a `metadata:` block with `status: active` and `review-by: YYYY-MM-DD` (default +6 months; a time-boxed skill gets its real end date). `/system-health` flags overdue ones, so this is the mechanism that keeps the library from accreting dead skills. Scripts you generate get a `# status: active | review-by: YYYY-MM-DD` header line. Full rule + the status vocabulary: infrastructure-guide "Lifecycle fields" section.

## Phase 0: Skill Triage

Before creating anything, SkillForge intelligently analyzes your input to determine the best action. This is the used core of the skill: nearly every invocation ends here.

### Decision Matrix

The triage script below prints the action, its reason and the closest skills. Its thresholds live in one place, `make_triage_decision` in `scripts/triage_skill_request.py`. It matches on words only and can say CREATE_NEW when a skill already exists, so the overlap check in "Before drafting" below still runs. It can also say USE_EXISTING because the request holds an everyday word that is a skill's name (message, close, meeting): read that skill's description before you stop.

### Triage Script

```bash
# Rebuild the skill index first, every time: nothing else does, and it takes under a second
python3 ~/.claude/skills/skillforge/scripts/discover_skills.py
python3 ~/.claude/skills/skillforge/scripts/triage_skill_request.py "do I have a skill for web design mocks?"
python3 ~/.claude/skills/skillforge/scripts/triage_skill_request.py "create a skill for reviewing application pdfs" --json

# → USE_EXISTING: recommends web-design
# → CLARIFY: application-pdf-review may already handle this, create anyway?
```

### Ecosystem Index

- Location: `~/.cache/skillrecommender/skill_index.json`
- Scans `~/.claude/skills/` only. Commands and the plugins on this Mac are not indexed: check `~/.claude/commands/` by hand.

### Integration with Phases 1-4

- **USE_EXISTING**: Exits early, no creation needed
- **IMPROVE_EXISTING**: hand a contained edit to the `skill-edit` skill (its protocol, placement and relic sweep included). skillforge stays involved only if the enhancement turns out to need a split, merge, or new sibling skill.
- **CREATE_NEW**: Full pipeline (Phase 1 → 2 → 3 → 4)
- **COMPOSE**: name the existing skills to run, in order; build nothing
- **CLARIFY**: Pauses for user input before proceeding

---

## Spec + Generation Workflow (Phase 2-3)

### Before drafting: gather requirements

Explicit (what was literally asked) + implicit (unstated but expected) + unknown-unknowns (expert-level considerations) + domain context (related/overlapping skills: `ls ~/.claude/skills/`, grep existing triggers). Full 11-lens deep-analysis version of this step: `references/multi-lens-framework.md` and `references/regression-questions.md`.

### Specification structure

Captures the analysis as an XML spec: metadata (name, iterations, timelessness score), context (problem statement, existing landscape), requirements (explicit/implicit/discovered), architecture (pattern + WHY, phases, decision points), scripts (decision + inventory + agentic capabilities), evolution analysis (score, extension points, obsolescence triggers), anti-patterns, success criteria. Full XML template: `assets/templates/skill-spec-template.xml`. What goes in each section: `references/specification-template.md` (its own copy of the template has no scripts section).

Validate before Phase 3: all sections present, every decision has a WHY, timelessness score with justification (aim for ≥7; reported, does not block), ≥2 extension points, scripts section complete if applicable.

### Generation order

```
1. Show Xiao the skill's name and folder (~/.claude/skills/{skill-name}); step 6 waits for
   her yes. The build folder needs no yes.
   Create directory structure in a gitignored build folder, never in ~/.claude/skills:
   every open chat can use a skill the moment it is saved there, tested or not.
   mkdir -p ~/Personal/.{skill-name}-work/{skill-name}/references
   mkdir -p ~/Personal/.{skill-name}-work/{skill-name}/assets/templates
   mkdir -p ~/Personal/.{skill-name}-work/{skill-name}/scripts  # if scripts needed
   Add .{skill-name}-work/ to ~/Personal/.gitignore at once.

2. Write SKILL.md from assets/templates/skill-md-template.md, to the Thin-Skill Standard
   (infrastructure-guide, "The Thin-Skill Standard"): only what is needed to decide, target
   80 to 180 lines. That is when to use it, when not to (naming the neighbour skill), the
   mode router and the rules true in every mode. Each mode's procedure goes in references/.
   Keep the headings validate-skill.py fails without: Triggers (3-5 phrases), Process (the
   mode router can sit here), Verification, and Scripts if there are any.

3. Generate reference documents (deep documentation, templates, checklists) if needed.

4. Create assets (templates for generated outputs) if needed.

5. Scripts if needed. Who builds them: model-routing Step 1, the Scripts row
   (Claude writes the spec and hidden checks, Astra builds, Claude tests and reviews before
   it goes live). Starter: assets/templates/script-template.py. Each has the
   "# status: active | review-by: YYYY-MM-DD" line, Result dataclass pattern, exit codes
   (0=success, 1=failure, 10=validation failure, 11=verification failure), self-verification,
   documented in SKILL.md with usage examples. See references/script-integration-framework.md
   for the decision tree (script vs no script) and the 5 agentic patterns
   (self-verification, error recovery, state persistence, structured output,
   graceful degradation).

6. Go live last, only after Xiao's yes to the name and folder, and only after the
   validators, the pre-deploy subagent test and the reviews below have passed on the
   build folder:
   test -e ~/.claude/skills/{skill-name} && echo "name taken, stop" || cp -R ~/Personal/.{skill-name}-work/{skill-name} ~/.claude/skills/
   diff -r ~/Personal/.{skill-name}-work/{skill-name} ~/.claude/skills/{skill-name}  # must print nothing
   Then run python3 ~/.claude/scripts/skill_list_size.py again: it counts only live
   skills, so a pass before this step does not include the new one. If it does not
   exit 0, or lists the new skill under "over the length guide", take the new folder
   back out and shorten first.
```

### Quality checks during generation

| Check | Requirement |
|-------|-------------|
| Frontmatter | Only allowed properties (name, description, license, allowed-tools, metadata); metadata carries `status: active` + `review-by:` (I-13) |
| Name | Hyphen-case, ≤64 chars |
| Description | Three parts, the last a NOT for that names the nearest skill (`infrastructure-guide`, "The Thin-Skill Standard"); ≤285 chars (about 210 is the norm; more triggers go in the body), no angle brackets |
| Triggers | 3-5 distinct, natural language |
| Phases | 1-3 max, not over-engineered |
| Verification | Concrete, measurable |
| Tables over prose | Structured information in tables |
| No placeholder text | Every section fully written |
| Scripts (if present) | Shebang, `# status:` line, docstring, argparse, exit codes, Result pattern |

### Panel review (Phase 4)

3-4 Opus agents (Design/Architecture, Audience/Usability, Evolution/Timelessness, + Script agent if scripts present) review against distinct criteria; unanimous APPROVED required or it returns to Phase 1 with issues (two rounds: a second pass on the fixes, then the simpler version ships with its limits written down, per `verify-harness` "Proportionality"). Only real harm sends it back (wrong content a reader would not notice, lost work, a wrong send or live write, unapproved spending, a secret let out); everything else goes on Xiao's list (same section, rule 4; Xiao, 2026-11-27). Full panel definitions, scoring rubrics, and the consensus protocol: `references/synthesis-protocol.md`. Timelessness scoring (1-10, aim for ≥7; reported, does not block) and anti-obsolescence patterns: `references/evolution-scoring.md`. Architecture pattern selection (single-phase / checklist / generator / multi-phase / multi-agent / orchestrator) and the aspirational config block: `references/architecture-and-config.md`.

---

## Validation & Packaging

```bash
python3 ~/.claude/skills/skillforge/scripts/quick_validate.py ~/Personal/.my-skill-work/my-skill/     # required for packaging
python3 ~/.claude/skills/skillforge/scripts/validate-skill.py ~/Personal/.my-skill-work/my-skill/     # full structural validation
python3 ~/.claude/skills/skillforge/scripts/package_skill.py ~/Personal/.my-skill-work/my-skill/ ./dist               # 1. prints the file list, writes nothing
python3 ~/.claude/skills/skillforge/scripts/package_skill.py ~/Personal/.my-skill-work/my-skill/ ./dist --confirm     # 2. writes the package, only after Xiao's yes
```

**Packing a skill to share takes two runs** (Xiao, hub card q644 D10, 2026-12-24: she sees the file list first, and private files are refused).

1. Run it without `--confirm`. Show Xiao both lists in chat, the files that would be packed and the files left out, and wait for her yes. Read the packed list yourself too: the script judges names, not what a file says.
2. On her yes, run it with `--confirm`. It prints the list again: if it is not the list she approved, move the package to the Trash and show her the new list.

It packs only `SKILL.md`, a top-level README or LICENSE, and `references/`, `scripts/` and `assets/`. It refuses, and writes nothing, when a file or folder is named like private material (student, client, roster, data, state, token, secret, password and the like), when a link leads outside the skill, or when the output folder is inside the skill. Move private files out. Rename a file only when you have opened it and it holds nothing private (a script called `state.py` is stopped too). No option skips this.

### Frontmatter Requirements

| Property | Required | Description |
|----------|----------|--------------|
| `name` | Yes | Hyphen-case, max 64 chars |
| `description` | Yes | Max 285 chars (the format allows 1024, the start list does not have the room), no angle brackets; one line inside double quotes (the template has them), with any `"` inside written as `\"` |
| `license` | No | MIT, Apache-2.0, etc. |
| `allowed-tools` | No | Restrict tool access |
| `metadata` | Yes (lifecycle) | Custom fields; MUST include `status: active` + `review-by: YYYY-MM-DD` at birth (I-13, flagged by /system-health). Also version, model, etc. |

## Skill Output Structure

```
~/.claude/skills/{skill-name}/  # its place once live (Generation order, step 6)
├── SKILL.md                    # Main entry point (required)
├── references/                 # Deep documentation (optional)
├── assets/                     # Templates (optional)
└── scripts/                    # Automation scripts (optional)
    ├── validate.py             # Validation/verification
    ├── generate.py             # Artifact generation
    └── state.py                # State management
```

Scripts enable a skill to be agentic (autonomous, self-verifying). Categories: validation, generation, state management, transformation, calculation. Requirements: Python 3.x stdlib-only with graceful fallbacks, `Result` dataclass pattern, exit codes as above, self-verification where applicable, documented usage in SKILL.md. Full catalog of standard patterns: `references/script-patterns-catalog.md`.

---

## Pre-deploy subagent test (REQUIRED before declaring any skill done)

Every NEW skill is substantive per the `verify-harness` size gate and takes its skill-authoring lane; the subagent test below is that lane's minimum stage. For a skill whose failure would cost real data or trust (data pipelines, live-write wrappers, verification/gate skills), run the lane's full sequence (adversarial panel to unanimous, fresh-subagent trigger test with counts, cross-model audit with pre-mortem). vollis-catalog and verify-harness itself were both validated that way.

Any skill this session CREATED or MATERIALLY edited (trigger/description changes, new modes, restructured steps) must be tested with the method in `references/testing-skills.md` BEFORE it is declared done (audit I-2). This is TDD for skills: a fresh subagent gets realistic trigger phrases and we watch whether the right skill fires and its steps get followed, before the skill goes live. Skills are Xiao's real codebase; the recurring pain classes here (trigger misfires, wrong-pathway defaults surviving an edit) are exactly what a pre-deploy test catches.

- A new skill is still in its build folder, so it is not on the live list: give the tester its name and description beside that list, and the build folder's `SKILL.md` to follow if it picks it.
- Run it on the just-built/edited skill; feed it the trigger phrases a real user would type plus one or two neighbor-skill phrases that should NOT fire it.
- If the wrong skill fires, or a step is skipped or misread, fix the SKILL.md and re-test, two rounds at most; then narrow the skill to what passes (`verify-harness`, "Proportionality"). Do not close the work on a failing test.
- Trivial cosmetic edits (a typo, a one-word description tweak) are exempt; anything touching triggers, routing, or steps is not.
- `skill-edit` carries a related step, "Test if material", but scoped tighter (a quick subagent test only for boundary/routing edits). This skillforge gate is broader: it applies on the CREATE path and to any material edit (new modes, restructured steps), and follows `references/testing-skills.md` in full.

---

## Anti-Patterns

| Avoid | Why | Instead |
|-------|-----|---------|
| Duplicate skills | Bloats registry | Check existing first |
| Single trigger | Hard to discover | 3-5 varied phrases |
| No verification | Can't confirm success | Measurable outcomes |
| Over-engineering | Complexity without value | Start simple |
| Missing WHY | Can't evolve | Document rationale |
| Invalid frontmatter | Can't package | Use allowed properties only |

## Verification Checklist

- [ ] Frontmatter valid (only allowed properties)
- [ ] Name is hyphen-case, ≤64 chars
- [ ] Description has its three parts, ending in a NOT for that names the nearest skill, and is ≤285 chars (about 210 is the norm), no `<` or `>`, and `python3 ~/.claude/scripts/skill_list_size.py` exits 0 and does not list this skill under "over the length guide"; it still exits 0 when it does (`skill-edit` Step 7 says why)
- [ ] 3-5 trigger phrases defined
- [ ] Timelessness score reported (aim for ≥ 7; a lower score does not block)
- [ ] `python3 ~/.claude/skills/skillforge/scripts/quick_validate.py <skill folder>` passes, and the YAML parse command in `skill-edit` Step 7 prints no error (quick_validate passes a description holding ": " without quotes)
- [ ] Created/materially-edited skill passed the `references/testing-skills.md` test (right skill fires, steps followed)
- [ ] Second review ran on Astra, with Gemini and DeepSeek in parallel (2026-12-05), from the reusable brief, one round plus one confirm, then the simpler version, no third round (`model-routing` Step 4, "The second reviewer of a skill build is Astra"; card D8, 2026-11-22)
- [ ] The build report ends with the thread-tree cost line, given at each milestone too (`skill-edit` Step 11, the one owner of that line; card D8, 2026-11-22)

---

## References

- [Multi-Lens Framework](references/multi-lens-framework.md) - 11 thinking models, full Phase 1 analysis
- [Regression Questions](references/regression-questions.md) - Complete question bank (7 categories)
- [Specification Template](references/specification-template.md) - Guidelines for each spec section; the full template is `assets/templates/skill-spec-template.xml`
- [Script Integration Framework](references/script-integration-framework.md) - When and how to create scripts
- [Script Patterns Catalog](references/script-patterns-catalog.md) - Standard Python patterns
- [Synthesis Protocol](references/synthesis-protocol.md) - Multi-agent panel + consensus protocol
- [Evolution Scoring](references/evolution-scoring.md) - Timelessness scoring rubric
- [Architecture & Config](references/architecture-and-config.md) - Pattern selection + aspirational config block
- [Changelog](references/changelog.md) - Full version history

## Related Skills

| Skill | Relationship |
|-------|--------------|
| `skill-edit` | Changes to an existing skill |
| `infrastructure-guide` | Owns the Thin-Skill Standard and the lifecycle fields |
| `verify-harness` | Checks before a skill is called done, and the round budget |
| `model-routing` | Which model builds, tests and reviews |

## Extension Points

1. **Additional lenses:** add to `references/multi-lens-framework.md`
2. **New synthesis agents:** extend the panel beyond 4 in `references/synthesis-protocol.md`
3. **Custom architecture patterns:** add to `references/architecture-and-config.md`
4. **Script patterns:** add to `references/script-patterns-catalog.md`
5. **Machine setup:** this skill is not vendored (`.gitignore` excludes `skills/skillforge/`); clone the fork, not upstream: `git clone https://github.com/xiaofjiang/SkillForge ~/.claude/skills/skillforge` (AUDIT-049). Fork exists so local edits (like this trim, and the `discover_skills.py` case-insensitivity fix) persist across machines instead of living only in one untracked clone. After any edit here, commit and push in `~/.claude/skills/skillforge` itself (`skill-edit`, Commit): `backup`, `close` and `close_runner.py` do not cover this repo.
