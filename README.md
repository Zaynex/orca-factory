# Orca Factory

[English](README.md) | [简体中文](README.zh-CN.md)

A practical, battle-tested **5-role multi-bot AI software factory prompt framework** with tiered routing, cross-model independent review, structured handoffs, stop-loss escalation, and efficiency accounting. A lighter single-controller variant is included as an experiment.

Built for [Orca](https://github.com/stablyai/orca) (or any multi-agent orchestrator that supports isolated role bots, persistent chats, sub-items, and supervised workers).

---

## Pick a Variant

| | 5-role [`roles/`](roles/) | Lean [`lean/`](lean/) (experimental) |
|---|---|---|
| Persistent bots | 5 | 1 controller that starts reviewer and implementer workers directly |
| Who writes acceptance | Whoever writes the spec | The reviewer model, first; it is then locked |
| Up-front tiering | Query / A / B / C | Small vs. normal only |
| Best for | Keeping full specs, or research-heavy product work | Solo use with fewer handoffs and interruptions |

Both share one layer: [`decisions.md`](templates/decisions-template.md) (your past calls), the [risk script](tools/risk-check.py) and its [rules](config/risk-rules.example.json), [worker permission rules](config/worker-permissions.example.json), and the same test for when to ask you.

[`docs/design.md`](docs/design.md) (in Chinese) explains the reasoning: when to split agents, when to switch models, where each rule belongs, and how to compare the two variants.

---

## Why a 5-Role Software Factory?

Single-agent loops blur product judgment, architecture, coding, and self-review — leading to silent scope creep, self-approved bugs, runaway retries, and wasted frontier-model quota waiting on CI.

This framework splits responsibilities across **5 strictly isolated roles** coordinated through files (`intent.md`, `spec.md`, fixed commit SHAs) and a single human decision boundary:

```mermaid
flowchart TD
    Owner["Owner (Product, Budget & Production Release)"] --> Controller["Controller (Factory 管家)"]
    Controller -.->|"1. Only for direction, pricing or research"| Advisor["Product Advisor (产品顾问)"]
    Advisor -.->|"intent.md"| Controller
    Controller -->|"2. Tier A / B / C Routing"| Router{"Tier Router"}
    Router -->|"Query"| Controller
    Router -->|"A: Direct"| Implementer["Implementer (实施工程师)"]
    Router -->|"B / C (non-integrated)"| Architect["Architect (架构师)"]
    Architect -->|"spec.md"| Controller
    Controller -->|"C-tier spec review"| Reviewer["Independent Reviewer (独立审核员)"]
    Controller -->|"Active spec (C is reviewed first)"| Implementer
    Implementer -->|"Push & PR (exit without watching CI)"| Controller
    Controller -->|"Fixed SHA cross-model review"| Reviewer
    Reviewer -->|"PASS / BLOCK (with evidence)"| Controller
    Controller -->|"Risk script + merge / deploy recommendation (batched)"| Owner
```

---

## Roles & Strict Boundaries

| Role | Directory | Owns | Strictly Forbidden |
|---|---|---|---|
| **Controller** (`Factory 管家`) | [`roles/controller/SOUL.md`](roles/controller/SOUL.md) | Intake, tiering, routing, ticket tracking, CI event watching, efficiency ledger, merge/deploy recommendations | Writing `intent.md`/`spec.md`, coding, reviewing, spawning implementation workers |
| **Product Advisor** (`产品顾问`) | [`roles/product-advisor/SOUL.md`](roles/product-advisor/SOUL.md) | Woken only for direction, pricing or research: evidence, user scenarios, trade-offs, [`intent.md`](templates/intent-template.md) | Choosing tech stacks, writing code, approving scope/budget/launch |
| **Architect** (`架构师`) | [`roles/architect/SOUL.md`](roles/architect/SOUL.md) | Read-only baseline investigation, [`spec.md`](templates/spec-template.md) (intent, trade-offs, slice table, runnable test specs), stop-loss diagnosis | Editing `intent.md`, writing fix code, opening PRs, reviewing own design |
| **Implementer** (`实施工程师`) | [`roles/implementer/SOUL.md`](roles/implementer/SOUL.md) | Implementing per spec, local tests, rebasing, opening PRs (plus writing `spec.md` in integrated mode) | Editing `intent.md`, self-reviewing, merging PRs, unapproved deploys |
| **Independent Reviewer** (`独立审核员`) | [`roles/reviewer/SOUL.md`](roles/reviewer/SOUL.md) | Independent read-only verification on a fixed SHA & C-tier `spec.md` review using a **different model family** | Writing fixes, opening PRs, merging, diagnosing for the implementer |

---

## Tiered Routing & Execution Modes

Before coding, the Controller records **6 factual checks** (scope, interface/schema changes, testability, existing coverage, risk domain such as auth/payments/migrations/deletion/release config, and one-click rollback):

| Tier | Trigger | Non-Integrated (`saving`) | Integrated (`sota`, `merge_plan_and_impl: true`) |
|---|---|---|---|
| **Query** | Read-only status, lookup, PR/CI check, archiving | Controller directly | Same |
| **A (Direct)** | Single module, no API change, testable, covered, low risk | Implementer → Reviewer | Same |
| **B (Spec first)** | Cross-module, API/schema change, hard-to-test, uncovered, unclear root cause | Architect → Implementer → Reviewer | Implementer (spec → code in same chat) → Reviewer |
| **C (Spec reviewed first)** | Auth, payments, migrations, deletion, release config, or non-reversible | Architect → Reviewer (spec) → Implementer → Reviewer → Owner before merge | Implementer (spec) → Reviewer (spec) → Implementer → Reviewer → Owner before merge |

Configure profiles and model bindings in [`config/orca-modes.example.yaml`](config/orca-modes.example.yaml) (copy to `config/orca-modes.yaml`, which is gitignored).

---

## Key Governance Mechanisms

1. **Ask by cost of a wrong guess** — Before work starts, ask only when a wrong guess wastes the whole ticket, a stated requirement cannot be met, or direction/pricing is at stake. High-risk changes are shown with the finished result before merge. Irreversible actions (release, production data) are asked before they run. Everything else proceeds conservatively and is listed as an assumption on delivery.
2. **Intent lives in section one of `spec.md`** — It takes effect once written. The reviewer checks it against the original request before checking the code.
3. **Hard Cross-Model Constraint** — The reviewer must use a different vendor's model from whoever wrote the spec or code; otherwise the review is voided and re-run.
4. **2-Strike Stop-Loss** — Two consecutive self-verification failures on the same issue stop blind retries (upgrade the model first in `saving` mode; otherwise a read-only diagnosis by a model **different from the implementer's**). Review rounds are counted separately (max 2 before escalating to the Owner).
5. **Merge risk from the actual diff** — [`tools/risk-check.py`](tools/risk-check.py) flags payment, permission, data, dependency and release-config changes. Flagged changes are never auto-merged.
6. **12-Field Structured Handoffs** — Defined in [`skills/factory-sop/SKILL.md`](skills/factory-sop/SKILL.md). No history dumping.
7. **Push-and-Exit CI Decoupling** — Implementers push, open the PR and exit. The Controller waits on host events and wakes them only if CI fails.
8. **Deduplicated Efficiency & Cache Protocol** — See [`protocols/worker-efficiency-protocol.md`](protocols/worker-efficiency-protocol.md). Tokens are `unknown` when unavailable, never guessed.

---

## Repository Structure

```text
.
├── docs/
│   └── design.md                          # Principles, decision tables, how to compare variants, known trade-offs
├── roles/                                 # 5-role prompts
│   ├── controller/SOUL.md                 # Controller / dispatcher
│   ├── product-advisor/SOUL.md            # Product advisor (on demand → intent.md)
│   ├── architect/SOUL.md                  # Architect (intent and design → spec.md, stop-loss diagnosis)
│   ├── implementer/SOUL.md                # Implementer (code, PR, integrated mode)
│   └── reviewer/SOUL.md                   # Independent cross-model reviewer
├── lean/                                  # Lean variant (experimental)
│   ├── SOUL.md                            # Single controller
│   ├── briefs/                            # Reviewer and implementer briefs
│   └── factory.example.json               # Models and concurrency cap
├── config/
│   ├── orca-modes.example.yaml            # 5-role: modes, cross-model and escalation rules
│   ├── risk-rules.example.json            # Shared: risk rules
│   └── worker-permissions.example.json    # Shared: deny rules for Claude Code workers
├── tools/
│   ├── risk-check.py                      # Shared: merge risk from the actual diff
│   └── test_risk_check.py
├── templates/                             # intent, spec and decisions templates
├── skills/factory-sop/SKILL.md            # 5-role on-demand SOP
└── protocols/worker-efficiency-protocol.md  # Token/wall-clock ledger, CI and cache reuse
```

---

## Quick Start

### Shared setup (both variants)

1. Copy and fill in:

```sh
cp config/risk-rules.example.json config/risk-rules.json   # list your hot paths under "高并发" (high concurrency)
cp templates/decisions-template.md decisions.md            # write down a few standing principles
```

2. **Add hard limits.** Prompts are not guaranteed to be followed, so rules that must never break belong where workers cannot reach them:
   - **GitHub branch protection (primary)**: on your product repo, require pull requests and passing CI on the default branch, and disallow force pushes. Keep production deploy credentials out of the workers' environment.
   - **Worker permission rules (guard against slips)**: if workers run in Claude Code, merge [`config/worker-permissions.example.json`](config/worker-permissions.example.json) into the product repo's `.claude/settings.json`. Rename `main` if needed and add your own deploy commands. These rules match only the usual command forms (`git -C . push` gets through), so they do not replace branch protection.
   - **Controller merge permission**: in Claude Code auto mode, merging a PR may be blocked by default. To enable auto-merge, describe the allowed scope under `autoMode.allow` in your own `~/.claude/settings.json` and keep `"$defaults"`; project settings are ignored for this.
3. Replace the prompt placeholders:

| Placeholder | Meaning |
|---|---|
| `<OWNER>` | Your name or handle (final say on direction, budget, merges and releases) |
| `<FACTORY_HOME>` | Absolute path to your Controller bot's home directory, where this repo's contents live |
| `<CONTROLLER_BOT>` | *(Lean only)* The controller bot's name in your orchestrator |
| `<ENGINEERING_PLAYBOOK_PATH>` | *(Optional)* Path to your shared engineering principles guide; remove or leave unset if unused |
| `<HOST_PNPM_STORE>` / `<HOST_PLAYWRIGHT_CACHE>` | Host-level package store and browser cache paths for worktree reuse |

### 5-role

1. Create 5 role bots in your orchestrator (e.g., Orca) and load each role's `SOUL.md` from `roles/`.
2. Copy `config/orca-modes.example.yaml` to `config/orca-modes.yaml` and replace the model placeholders. `<frontier-model-a>` and `<frontier-model-b>` must come from **different** vendors.
3. Load `skills/factory-sop/SKILL.md` as an on-demand skill in your Controller bot.

### Lean (experimental, not battle-tested yet)

1. Create a test bot from [`lean/SOUL.md`](lean/SOUL.md).
2. Copy `lean/factory.example.json` to `lean/factory.json` and fill in two models from different vendors.
3. Run one small and one normal ticket, then compare with the 5-role variant as described in section 4 of [`docs/design.md`](docs/design.md).

### Upgrading an existing 5-role setup

1. Reload the five `SOUL.md` files, the SOP skill and both templates.
2. In your `config/orca-modes.yaml`, add `max_active_items`, `escalation.diagnosis_model`, and `owner_questions` and `assumptions_rejected` under `ledger.fields`.
3. Let open tickets finish under the old rules; use the new rules for new tickets.

Personal state stays out of git: `.gitignore` excludes `MEMORY.md`, `memory/`, `reports/`, `tasks.jsonl`, `bot.json`, `decisions.md` and the three filled-in config files. The risk script needs only Python 3 and git; test it with `python3 tools/test_risk_check.py`.

> **Language note**: The core prompt files (`SOUL.md`, `SKILL.md`, briefs, templates, protocol and design doc) are written in Simplified Chinese as originally designed. Modern LLMs follow them natively, or you can translate them to match your team's language.

---

## License

Released under the [MIT License](LICENSE). Copyright (c) 2026 Vincent (Zaynex).
