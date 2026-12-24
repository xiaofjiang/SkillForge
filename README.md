# SkillForge v3.2

The ultimate meta-skill for generating best-in-class Claude Code skills.

![SkillForge v3.2](assets/images/01-title.png)

## The Problem

The challenge with AI skills is the gap between a good idea and engineered quality.

![The Quality Gap](assets/images/02-quality-gap.png)

## The Solution

**Quality is not tested at the end; it is built in at every phase.**

SkillForge implements this through a rigorous 4-phase architecture, ensuring comprehensive analysis, thorough specification, clean generation, and unanimous approval for every skill produced.

![Four Phase Principle](assets/images/03-four-phase-principle.png)

## Quick Start

```bash
# Installation
cp -r skillforge ~/.claude/skills/

# Usage - invoke with a simple goal
SkillForge: create a skill for automated code review
```

That's it. The system runs the entire 4-phase process and stops for Xiao's yes on the skill's name and folder.

## The Methodology

### Phase 1: Deep Analysis

Achieve maximum depth before a single line is generated.

![Phase 1: Deep Analysis](assets/images/04-phase1-deep-analysis.png)

#### The 11 Thinking Lenses

Every problem is systematically analyzed through 11 distinct thinking models, forcing a holistic and unbiased evaluation:

![The 11 Thinking Lenses](assets/images/05-eleven-thinking-lenses.png)

### Phases 2 & 3: Specification and Generation

Deep analysis is translated into a flawless build.

![Phases 2 & 3](assets/images/06-phases-2-3.png)

### Phase 4: Multi-Agent Synthesis

The generated skill is submitted to a panel of specialized Opus 5.6 agents for evaluation. **Unanimous approval is required.**

![Phase 4: Multi-Agent Synthesis](assets/images/07-phase4-synthesis-panel.png)

(The diagrams predate the move to Opus 5.6 and still say 4.5; the text is current.)

Each agent evaluates the skill against rigorous, specialized criteria:

![Agent Criteria](assets/images/08-agent-criteria.png)

### The Evolution Mandate

Skills are designed for a multi-year lifespan. The Evolution/Timelessness Agent scores every skill. The target is ≥7/10; a lower score is reported and does not block.

![Evolution Mandate](assets/images/09-evolution-mandate.png)

## What's New in v3.2

SkillForge 3.2 introduces a comprehensive script integration framework, enabling fully agentic skills.

![v3.2 Enhancements](assets/images/10-v32-enhancements.png)

**Key Additions:**
- **Phase 1D: Automation Analysis** - Proactively identifies opportunities for Python scripts
- **Conditional 4th Agent** - Script Agent validates code quality when scripts are present
- Skills can now possess agentic capabilities like self-verification, error recovery, and state persistence

## Core Principles

The SkillForge methodology is guided by three core principles:

![Core Principles](assets/images/11-core-principles.png)

| Principle | Implementation |
|-----------|----------------|
| **Engineer for Agents** | Standardized directory structure, XML-based templates, automated validation |
| **Systematize Rigor** | 4-phase architecture, regression questioning, 11 thinking lenses, multi-agent synthesis |
| **Design for Evolution** | Dedicated Evolution agent, a reported timelessness score (target ≥7/10), required extension points |

## Directory Structure

A blueprint for agent-centric codebases:

![Directory Structure](assets/images/12-directory-structure.png)

```
skillforge/
├── SKILL.md                          # Main skill definition
├── README.md                         # This file
├── LICENSE                           # MIT License
├── references/
│   ├── regression-questions.md       # Question bank for deep analysis
│   ├── multi-lens-framework.md       # 11 thinking model application guide
│   ├── specification-template.md     # XML spec template documentation
│   ├── evolution-scoring.md          # Timelessness scoring rubric
│   ├── synthesis-protocol.md         # Multi-agent panel protocol
│   ├── script-integration-framework.md  # When/how to create scripts (NEW)
│   └── script-patterns-catalog.md    # Standard Python patterns (NEW)
├── assets/
│   ├── images/                       # Documentation images
│   └── templates/
│       ├── skill-spec-template.xml   # Structured specification template
│       ├── skill-md-template.md      # Output skill markdown template
│       └── script-template.py        # Python script starter (NEW)
└── scripts/
    ├── validate-skill.py             # Full structural validation
    ├── quick_validate.py             # Packaging validation
    └── package_skill.py              # Create .skill distribution files (shows the list first)
```

## Installation & Usage

![Installation and Usage](assets/images/13-installation-usage.png)

```bash
# Installation
cp -r skillforge ~/.claude/skills/
```

**Usage Patterns:**
- `SkillForge: {goal}` - Full run, stopping for Xiao's yes on the skill's name and folder
- `create skill for {purpose}` - Natural language activation
- `skillforge --plan-only` - Generates specification only

## Automated Validation

Quality is verified with automated validation scripts.

![Validation Scripts](assets/images/14-validation-scripts.png)

```bash
# Quick validation (required for packaging)
python3 scripts/quick_validate.py /path/to/skill/

# Full structural validation
python3 scripts/validate-skill.py /path/to/skill/

# Package for distribution: the first run prints the file list and writes nothing.
# Run the second only after Xiao has seen that list and said yes.
# Files named like private material (students, tokens, data) are refused.
python3 scripts/package_skill.py /path/to/skill/ ./dist
python3 scripts/package_skill.py /path/to/skill/ ./dist --confirm
```

## Conclusion

SkillForge is more than a tool; it is a systematic methodology for quality.

![Closing](assets/images/15-closing-methodology.png)

By codifying expert analysis, rigorous specification, and multi-agent peer review into a system that stops only for Xiao's yes on the skill's name and folder, SkillForge provides a blueprint for building the next generation of robust, reliable, and evolution-aware AI skills.

**It transforms skill creation from an art into an engineering discipline.**

## Requirements

- Claude Code CLI
- Claude Opus 5.6 model access
- Python 3.8+ (for validation scripts)

## License

MIT License - see [LICENSE](LICENSE)
