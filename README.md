# Orca Factory

[English](README.md) | [简体中文](README.zh-CN.md)

Prompts for running AI development work on [Orca](https://github.com/stablyai/orca): **one controller bot that starts short-lived workers on demand**. One model writes the code, a different vendor's model reviews it, and you are asked only about decisions that matter.

> Experimental and not battle-tested yet. The earlier 5-role version is in [`legacy/five-role/`](legacy/five-role/).

## How a Ticket Flows

```mermaid
flowchart TD
    A["You: request"] --> B["Controller: intake, queue"]
    B -.->|"direction or research needed"| P["Product advisor worker"]
    P -.->|"you decide"| C
    B --> C["Test critical assumptions and pin acceptance criteria"]
    C -->|"Complex only"| S["One design review, author addresses blockers"]
    S --> D
    C -->|"Routine"| D["Implement, test and pin base and candidate"]
    D --> E["Check batch risk and review code in isolation"]
    E -->|"Blocked"| D
    E -->|"Passed"| F["Implementer verifies SHA, pushes and opens or updates PR"]
    F --> G["Controller checks CI on events"]
    G -->|"Fix needed"| D
    G -->|"Passed"| H["Report and merge decision"]
```

- Run the smallest test that could invalidate the plan. Reuse existing criteria. The implementer fills gaps and the controller records a SHA-256 digest. Routine work needs no separate criteria writer or reviewer. For complex designs, the author provides evidence for fixes and brings unresolved issues to you. Explanations, reports, checklists and copy edits need no separate review.
- Local commits trigger nothing. Before each push, a different vendor's model verifies real behavior using local Git objects. For rework and CI fixes, review only the delta and affected behavior. An unchanged retry or passing CI needs no new review. Skip subsets covered by a full run on the same version and environment.
- Without a remote, package or deliver locally as authorized. With a remote but no CI, submit a PR and flag missing checks. Only authorized minor copy edits and low-impact or urgent bug fixes qualify for auto-merge with low risk, passing review and CI, and branch protection satisfied.
- The controller schedules up to 3 workers across all tickets by default and queues overlapping work. Successful starts are silent. Keep receipts to 300 characters by default and save evidence in files. Stop and report after two failed fixes for the same issue.

## When You Are Asked

| When | Only about |
|---|---|
| Before work starts | An unclear goal where a wrong guess wastes the ticket; a requirement that cannot be met; direction, pricing or removing features |
| Before merge | Pending merges, in one batch, with risk, assumptions and rollback |
| Before execution | Production releases, changing live data, price changes, external messages or commitments |

Questions arrive as multiple choice, so you can reply "1A 2B" or "go with the recommendations". Everything else proceeds conservatively and is listed as an assumption you can veto later. Your decisions are kept in `decisions.md` and not asked again.

## Quick Start

1. Put this repo in your controller bot's home directory, then copy and fill in:

   ```sh
   cp config/factory.example.json config/factory.json         # two models from different vendors, e.g. Claude Code and Codex
   cp config/risk-rules.example.json config/risk-rules.json   # list hot paths under "高并发" (high concurrency)
   cp templates/decisions-template.md decisions.md            # write down a few standing principles
   ```

2. Replace the placeholders in `SOUL.md` and `briefs/`:

   | Placeholder | Meaning |
   |---|---|
   | `<OWNER>` | Your name or handle |
   | `<FACTORY_HOME>` | Absolute path of this repo |
   | `<CONTROLLER_BOT>` | The controller bot's name in Orca |
   | `<ENGINEERING_PLAYBOOK_PATH>` | *(Optional)* Your shared engineering principles file |

3. Create one bot in Orca and load `SOUL.md`.
4. Add the hard limits below.
5. Run one routine and one complex ticket before you retire any existing bots.

### Hard Limits

Prompts are not guaranteed to be followed, so rules that must never break belong where workers cannot reach them.

- **GitHub branch protection (primary)**: on your product repo, require pull requests and passing CI on the default branch, and disallow force pushes. Keep production deploy credentials out of the workers' environment.
- **Worker permission rules (guard against slips)**: if workers run in Claude Code, merge [`config/worker-permissions.example.json`](config/worker-permissions.example.json) into the product repo's `.claude/settings.json`. Rename `main` if needed and add your own deploy commands. These rules match only the usual command forms (`git -C . push` gets through), so they do not replace branch protection.
- **Controller merge permission**: in Claude Code auto mode, merging a PR may be blocked by default. To enable auto-merge, describe the allowed scope under `autoMode.allow` in your own `~/.claude/settings.json` and keep `"$defaults"`; project settings are ignored for this.

## Layout

```text
.
├── SOUL.md                 # Controller prompt, the only one you load
├── briefs/                 # Worker briefs: implementer, reviewer (incl. spec review and diagnosis), product advisor
├── config/                 # Models and worker cap, risk rules, worker permissions
├── tools/                  # Risk script and tests
├── templates/              # decisions template
├── docs/design.md          # Why it is built this way (in Chinese)
└── legacy/five-role/       # Earlier 5-role version, no longer maintained
```

The risk script needs only Python 3 and git; test it with `python3 tools/test_risk_check.py`. Filled-in config, `decisions.md` and `reports/` are gitignored.

> **Language note**: the prompts and design doc are written in Simplified Chinese. Modern LLMs follow them natively, or you can translate them.

## License

Released under the [MIT License](LICENSE). Copyright (c) 2026 Vincent (Zaynex).
