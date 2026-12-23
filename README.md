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
    B --> C["Reviewer worker (model B): write acceptance"]
    B -->|"small ticket"| D
    C --> D["Implementer worker (model A): code, open PR"]
    C -.->|"data model, migration or public API"| S["Implementer writes spec → reviewer checks it"]
    S -.-> D
    D --> E["CI + risk script"]
    E --> F["Fresh reviewer worker (model B): review the code"]
    F -.->|"blocked"| D
    F --> G["Controller: batched report"]
    G --> H["You: decide on merge"]
```

- **Small tickets**: copy, styling, clearly reproduced single-point bugs, CI fixes. They skip the acceptance step.
- **Spec**: written only for data model changes, data migrations and public API changes. Work starts once the reviewer passes it, without waiting for you.
- **Auto-merge**: only small copy changes and low-impact or urgent bug fixes, with a low risk result and passing review and CI.
- **When stuck**: after two failed fixes on the same problem, the other vendor's model diagnoses it once. You are asked only if that fails.
- **Concurrency**: no cap on tickets; at most 4 workers run at once by default. Tickets touching the same code queue up.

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
5. Run one small and one normal ticket before you retire any existing bots.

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
