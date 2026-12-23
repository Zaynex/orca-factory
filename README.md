# Orca Factory

[English](README.md) | [简体中文](README.zh-CN.md)

A practical, battle-tested **5-role multi-bot AI software factory prompt framework** with tiered routing, cross-model independent review, structured handoffs, stop-loss escalation, and efficiency accounting.

Built for [Orca](https://github.com/stablyai/orca) (or any multi-agent orchestrator that supports isolated role bots, persistent chats, sub-items, and supervised workers).

---

## Why a 5-Role Software Factory?

Single-agent loops blur product judgment, architecture, coding, and self-review — leading to silent scope creep, self-approved bugs, runaway retries, and wasted frontier-model quota waiting on CI.

This framework splits responsibilities across **5 strictly isolated roles** coordinated through files (`intent.md`, `spec.md`, fixed commit SHAs) and a single human decision boundary:

```mermaid
flowchart TD
    Owner["Owner (Product, Budget & Production Release)"] --> Controller["Controller (Factory 管家)"]
    Controller -->|"1. Why & UX (when needed)"| Advisor["Product Advisor (产品顾问)"]
    Advisor -->|"intent.md (confirmed by Owner)"| Controller
    Controller -->|"2. Tier A / B / C Routing"| Router{"Tier Router"}
    Router -->|"Query"| Controller
    Router -->|"A: Direct"| Implementer["Implementer (实施工程师)"]
    Router -->|"B / C (non-integrated)"| Architect["Architect (架构师)"]
    Architect -->|"spec.md"| Controller
    Controller -->|"C-tier spec review"| Reviewer["Independent Reviewer (独立审核员)"]
    Controller -->|"Approved spec (C needs Owner OK)"| Implementer
    Implementer -->|"Push & PR (exit without watching CI)"| Controller
    Controller -->|"Fixed SHA cross-model review"| Reviewer
    Reviewer -->|"PASS / BLOCK (with evidence)"| Controller
    Controller -->|"Merge / Deploy Recommendation"| Owner
```

---

## Roles & Strict Boundaries

| Role | Directory | Owns | Strictly Forbidden |
|---|---|---|---|
| **Controller** (`Factory 管家`) | [`roles/controller/SOUL.md`](roles/controller/SOUL.md) | Intake, tiering, routing, ticket tracking, CI event watching, efficiency ledger, merge/deploy recommendations | Writing `intent.md`/`spec.md`, coding, reviewing, spawning implementation workers |
| **Product Advisor** (`产品顾问`) | [`roles/product-advisor/SOUL.md`](roles/product-advisor/SOUL.md) | Problem evidence, user scenarios, UX states, trade-offs, pricing/positioning, [`intent.md`](templates/intent-template.md) | Choosing tech stacks, writing code, approving scope/budget/launch |
| **Architect** (`架构师`) | [`roles/architect/SOUL.md`](roles/architect/SOUL.md) | Read-only baseline investigation, technical trade-offs, slice table, runnable test specs, [`spec.md`](templates/spec-template.md), stop-loss diagnosis | Editing `intent.md`, writing fix code, opening PRs, reviewing own design |
| **Implementer** (`实施工程师`) | [`roles/implementer/SOUL.md`](roles/implementer/SOUL.md) | Implementing per spec/intent, local tests, rebasing, opening PRs (plus writing `spec.md` in integrated mode) | Editing `intent.md`, self-reviewing, merging PRs, unapproved deploys |
| **Independent Reviewer** (`独立审核员`) | [`roles/reviewer/SOUL.md`](roles/reviewer/SOUL.md) | Independent read-only verification on a fixed SHA & C-tier `spec.md` review using a **different model family** | Writing fixes, opening PRs, merging, diagnosing for the implementer |

---

## Tiered Routing & Execution Modes

Before coding, the Controller records **6 factual checks** (scope, interface/schema changes, testability, existing coverage, risk domain such as auth/payments/migrations/deletion/release config, and one-click rollback):

| Tier | Trigger | Non-Integrated (`saving`) | Integrated (`sota`, `merge_plan_and_impl: true`) |
|---|---|---|---|
| **Query** | Read-only status, lookup, PR/CI check, archiving | Controller directly | Same |
| **A (Direct)** | Single module, no API change, testable, covered, low risk | Implementer → Reviewer | Same |
| **B (Spec first)** | Cross-module, API/schema change, hard-to-test, uncovered, unclear root cause | Architect → Implementer → Reviewer | Implementer (spec → code in same chat) → Reviewer |
| **C (Spec + human gate)** | Auth, payments, migrations, deletion, release config, or non-reversible | Architect → Reviewer (spec) → Owner OK → Implementer → Reviewer | Implementer (spec) → Reviewer (spec) → Owner OK → Implementer → Reviewer |

Configure profiles and model bindings in [`config/orca-modes.example.yaml`](config/orca-modes.example.yaml) (copy to `config/orca-modes.yaml`, which is gitignored).

---

## Lean Variant: One Controller + Two Worker Briefs (Experimental)

[`lean/`](lean/) is a lighter pipeline that lives alongside the 5-role framework for comparison. **It has not been battle-tested yet.**

| | 5-role | Lean |
|---|---|---|
| Persistent bots | 5 | 1 controller that starts reviewer and implementer workers directly |
| Who writes acceptance | Whoever writes the spec | The reviewer model, first; it is then locked and the implementer cannot edit it |
| Where risk is controlled | Tiering before coding | [`risk-check.py`](lean/risk-check.py) reads the actual diff before merge |
| When `<OWNER>` is asked | `intent.md` and C-tier spec confirmation | Only when the goal itself is unclear, an action is irreversible, or rework and diagnosis still fail; questions arrive as one multiple-choice message and pending merges are batched |
| Past decisions | Not kept | Recorded in `decisions.md` and read before each task |

1. Create a test bot from [`lean/SOUL.md`](lean/SOUL.md), replace the placeholders from Quick Start, and set `<CONTROLLER_BOT>` to that bot's name.
2. Copy `lean/factory.example.json` to `lean/factory.json`, fill in two **different** models, and list your hot paths (core APIs, queues) under `risk.path_globs.高并发`.
3. Copy `lean/decisions.example.md` to `lean/decisions.md`.
4. Put hard limits behind your red lines (see below).
5. Run one small and one normal ticket first, then replay the same past tickets through both variants and compare rework, tokens, and interruptions.

**Hard limits**: prompts are not guaranteed to be followed, so rules that must never break belong where workers cannot reach them.

- **GitHub branch protection (primary)**: on your product repo, require pull requests and passing CI on the default branch, and disallow force pushes. Keep production deploy credentials out of the workers' environment.
- **Worker permission rules (guard against slips)**: if workers run in Claude Code, merge [`lean/worker-permissions.example.json`](lean/worker-permissions.example.json) into the product repo's `.claude/settings.json`. Rename `main` if needed and add your own deploy commands. These rules match only the usual command forms (`git -C . push` gets through), so they do not replace branch protection.
- **Controller merge permission**: in Claude Code auto mode, merging a PR may be blocked by default. To enable auto-merge, describe the allowed scope under `autoMode.allow` in your own `~/.claude/settings.json` and keep `"$defaults"`; project settings are ignored for this.

The risk script needs only Python 3 and git. Test it with `python3 lean/test_risk_check.py`.

---

## Key Governance Mechanisms

1. **Human-confirmed `intent.md` Gate** — User-visible changes missing goals, success criteria, or UX trade-offs go through the Product Advisor first and only become active once marked `已确认（<OWNER>，日期）`.
2. **Hard Cross-Model Constraint** — `reviewer_must_differ_from: [planner, implementer]`. A review whose actual runtime model violates this rule is voided and re-run.
3. **12-Field Structured Handoffs** — Defined in [`skills/factory-sop/SKILL.md`](skills/factory-sop/SKILL.md). Prevents history dumping and keeps worker contexts compact.
4. **2-Strike Stop-Loss & Escalation** — Two consecutive self-verification failures on the same issue stop blind retries and escalate (upgrade model in `saving` mode, or hand off to Architect for read-only diagnosis in `sota` mode). Review rounds are tracked separately (max 2 before escalating disagreements to the Owner).
5. **Push-and-Exit CI Decoupling** — Implementers finish local verification, push, open the PR, and exit immediately instead of blocking a frontier-model session on `gh run watch`. The Controller watches CI via host event waits and only wakes the implementer if CI fails.
6. **Deduplicated Efficiency & Cache Protocol** — See [`protocols/worker-efficiency-protocol.md`](protocols/worker-efficiency-protocol.md). Tracks mutually exclusive tokens (`unknown` when unavailable — never guessed), wall clock, CI waits, retries, and host cache reuse across worktrees.

---

## Repository Structure

```text
.
├── LICENSE                                # MIT License
├── README.md                              # English documentation
├── README.zh-CN.md                        # 简体中文文档
├── config/
│   └── orca-modes.example.yaml            # Model profiles, tier overrides, cross-model & escalation rules
├── lean/                                  # Lean variant (experimental): controller, two briefs, risk script
├── roles/
│   ├── controller/SOUL.md                 # Controller / dispatcher system prompt
│   ├── product-advisor/SOUL.md            # Product advisor prompt (why & UX → intent.md)
│   ├── architect/SOUL.md                  # Architect prompt (how → spec.md)
│   ├── implementer/SOUL.md                # Implementer prompt (code, PR, integrated mode)
│   └── reviewer/SOUL.md                   # Independent cross-model reviewer prompt
├── skills/
│   └── factory-sop/SKILL.md               # On-demand SOP: 12-field handoff, C-tier loop, exception matrix
├── templates/
│   ├── intent-template.md                 # Product intent template (I-1, I-2, ...)
│   └── spec-template.md                   # Technical spec template (slices, T1..Tn, rollback)
└── protocols/
    └── worker-efficiency-protocol.md      # Token/wall-clock ledger, push-and-exit CI, cache reuse
```

---

## Quick Start

1. **Create 5 isolated role bots** in your orchestrator (e.g., Orca) and load each role's `SOUL.md` from `roles/`.
2. **Copy the mode config example** to `config/orca-modes.yaml` and replace the model placeholders:
   - `<agent-a>`, `<agent-b>`, `<agent-c>`: your local CLI/agent runtimes
   - `<frontier-model-a>`, `<frontier-model-b>`: two **different** frontier model families (to enforce cross-model review)
   - `<budget-coding-model>`, `<fast-model>`: lower-cost models for `saving` mode and lightweight orchestration
3. **Replace prompt placeholders** across `roles/`, `skills/`, `templates/`, and `protocols/`:

| Placeholder | Meaning |
|---|---|
| `<OWNER>` | Your name or handle (decision authority for scope, budget, C-tier specs, merges, releases) |
| `<FACTORY_HOME>` | Absolute path to your Controller bot's home directory |
| `<ENGINEERING_PLAYBOOK_PATH>` | *(Optional)* Path to your shared engineering principles guide; remove or leave unset if unused |
| `<HOST_PNPM_STORE>` / `<HOST_PLAYWRIGHT_CACHE>` | Host-level package store and browser cache paths for worktree reuse |

4. **Load `skills/factory-sop/SKILL.md`** as an on-demand skill in your Controller bot so it is only read when triggering handoffs, intent revisions, C-tier spec reviews, stop-loss escalations, or closeouts.
5. **Keep personal state out of git** — `.gitignore` already excludes `MEMORY.md`, `memory/`, `reports/`, `tasks.jsonl`, `bot.json`, and your live `config/orca-modes.yaml`, `lean/factory.json`, and `lean/decisions.md`.

> **Language note**: The core prompt files (`SOUL.md`, `SKILL.md`, templates, and protocol) are written in Simplified Chinese as originally designed and battle-tested. Modern LLMs follow them natively, or you can translate them to match your team's language.

---

## License

Released under the [MIT License](LICENSE). Copyright (c) 2026 Vincent (Zaynex).
