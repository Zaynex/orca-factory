# Orca Factory

[English](README.md) | [简体中文](README.zh-CN.md)

一套经过实战验证的 **5 角色多 Bot AI 软件工厂提示词框架**，内置分级路由、异模型独立复审、12 字段结构化交接、两连败止损升级、推送即退 CI 解耦与效率记账协议；另附一套更轻的单主控精简版（实验中）。

基于 [Orca](https://github.com/stablyai/orca) 设计，也可直接迁移到任何支持独立角色会话、持久化聊天、子工单与受监督 worker 的多 Agent 编排器。

---

## 先选一套

| | 5 角色版 [`roles/`](roles/) | 精简版 [`lean/`](lean/)（实验中） |
|---|---|---|
| 常驻 bot | 5 个 | 1 个主控，直接派审核和实施两种 worker |
| 验收由谁写 | 写 spec 的一方 | 审核模型先写并锁定，实施方不能改 |
| 事前分级 | 查询 / A / B / C | 只分大小单 |
| 适合 | 要留下完整 spec，或产品调研较多 | 一个人用，想少交接、少打扰 |

两套共用一层：[`decisions.md`](templates/decisions-template.md)（你以前的判断）、[风险脚本](tools/risk-check.py)和[规则](config/risk-rules.example.json)、[worker 权限规则](config/worker-permissions.example.json)，以及同一套“什么时候问你”的标准。

为什么这样设计、什么时候该拆 agent 或换模型、怎么比较两套，见 [`docs/design.md`](docs/design.md)。

---

## 5 角色版：为什么拆成 5 个隔离角色？

单 Agent 闭环容易把产品判断、技术方案、编码实现和自审混在同一条上下文里，常见后果是需求悄悄变形、自己给自己放行 bug、失败盲重试、以及让旗舰模型干等 CI 白烧额度。

本框架将职责严格拆给 **5 个互不越权的角色**，通过版本化文档（`intent.md`、`spec.md`）与固定提交 SHA 协作，把最终拍板权留给人类负责人 `<OWNER>`：

```mermaid
flowchart TD
    Owner["<OWNER>（产品方向、预算与生产发布）"] --> Controller["主控（Factory 管家）"]
    Controller -.->|"1. 仅产品方向、定价或需调研时"| Advisor["产品顾问"]
    Advisor -.->|"intent.md"| Controller
    Controller -->|"2. 查询 / A / B / C 定档路由"| Router{"分级路由"}
    Router -->|"查询"| Controller
    Router -->|"A 档直做"| Implementer["实施工程师"]
    Router -->|"B / C 档（非一体）"| Architect["架构师"]
    Architect -->|"spec.md"| Controller
    Controller -->|"C 档 spec 审查"| Reviewer["独立审核员"]
    Controller -->|"生效 spec（C 档先过审）"| Implementer
    Implementer -->|"推送并开 PR（不前台等 CI）"| Controller
    Controller -->|"固定 SHA 跨模型独立复审"| Reviewer
    Reviewer -->|"通过 / 不通过（附证据）"| Controller
    Controller -->|"风险脚本 + 合并与发布建议（攒成一批）"| Owner
```

---

## 5 个角色与职责边界

| 角色 | 文件 | 负责什么 | 明确禁止 |
|---|---|---|---|
| **主控**（Factory 管家） | [`roles/controller/SOUL.md`](roles/controller/SOUL.md) | 接单、定档、路由、维护工单、事件等待盯 CI、效率记账、给合并与发布建议 | 写 `intent.md`/`spec.md`、写代码、复审、直接派实施 worker |
| **产品顾问** | [`roles/product-advisor/SOUL.md`](roles/product-advisor/SOUL.md) | 只在产品方向、定价或需要调研时唤起：调研证据、用户场景、取舍与商业化，产出 [`intent.md`](templates/intent-template.md) | 做技术选型、写代码、代批立项/预算/上线 |
| **架构师** | [`roles/architect/SOUL.md`](roles/architect/SOUL.md) | 只读核查固定基线，产出 [`spec.md`](templates/spec-template.md)（意图、技术取舍、切片表、可运行验收规格），止损诊断 | 改 `intent.md`、写修复代码、开 PR、自审 |
| **实施工程师** | [`roles/implementer/SOUL.md`](roles/implementer/SOUL.md) | 按 spec 开发、本地验收、rebase、开 PR（一体模式下先写 `spec.md` 再实现） | 改 `intent.md`、自审、合并 PR、未经授权部署 |
| **独立审核员** | [`roles/reviewer/SOUL.md`](roles/reviewer/SOUL.md) | 固定 SHA 独立只读复审与 C 档 `spec.md` 审查，**必须使用异家异模型** | 写修复代码、开 PR、合并、替实施诊断 |

---

## 分级路由与双模式

主控在定档时先填写 **6 项实查事实**（改动范围、接口与数据结构、能否写成可运行测试、现有测试覆盖、风险领域如权限/支付/迁移/删除/发布配置、能否一键回滚），命中任一项取最高档：

| 档位 | 判定条件 | 非一体模式（`saving`） | 一体模式（`sota`，`merge_plan_and_impl: true`） |
|---|---|---|---|
| **查询** | 只读查询、状态、归档、PR/CI 核对 | 主控直接处理 | 同左 |
| **A 直接实现** | 单模块、不改接口、可测有覆盖、无风险领域 | 实施工程师 → 独立审核员 | 同左 |
| **B 先出 spec** | 跨模块、改接口/schema、难测/无覆盖/根因不清 | 架构师 → 实施工程师 → 独立审核员 | 实施工程师（同会话先 spec 后实现）→ 独立审核员 |
| **C spec 先审后做** | 涉权限/支付/迁移/删除/发布配置，或不能一键回滚 | 架构师 → 审核员审 spec → 实施 → 审核 → `<OWNER>` 合并前看 | 实施出 spec → 审核员审 spec → 原会话实现 → 审核 → `<OWNER>` 合并前看 |

模式与模型配对模板见 [`config/orca-modes.example.yaml`](config/orca-modes.example.yaml)（复制为 `config/orca-modes.yaml` 后启用，已被 `.gitignore` 忽略）。

---

## 核心治理机制

1. **按猜错的代价决定问不问**：开工前只问猜错会整单白做、做不到、或涉及产品方向和定价的；高风险改动合并前连同成品一起看；发布、动线上数据等收不回来的动作执行前问。其余按最保守的做法继续，记为“假设”，交付时一并列出。
2. **意图写在 `spec.md` 第一节**，写完即生效；审核员先拿需求原话核对意图，再核对实现。
3. **异模型硬约束**：审核必须与写 spec、写代码的一方用不同厂商的模型，否则结论作废重审。
4. **两连败止损**：同一问题连续两次自验失败即停止盲试（省钱模式先换升级模型，再败或 SOTA 模式换**不同于实施的模型**做只读诊断）；审核往返独立计数（同一阻断两轮未闭或有争议交 `<OWNER>` 拍板）。
5. **按实际 diff 判断合并风险**：[`tools/risk-check.py`](tools/risk-check.py) 检查付费、权限、数据、依赖、发布配置等改动，命中的不自动合并。
6. **12 字段结构化交接**：沉淀在按需加载技能 [`skills/factory-sop/SKILL.md`](skills/factory-sop/SKILL.md) 中，禁止粘贴整段聊天历史。
7. **推送即退，解耦 CI 等待**：实施方推送并开 PR 后立即退出；主控用原生事件等待跟进，仅 CI 失败需改代码时再唤醒。
8. **去重效率与缓存复用协议**：见 [`protocols/worker-efficiency-protocol.md`](protocols/worker-efficiency-protocol.md)。按互斥口径记录 token（无则填 `unknown`，绝不估算）、墙钟耗时、等待时间与共享缓存复用。

---

## 目录结构

```text
.
├── docs/
│   └── design.md                          # 设计说明：原则、决策表、两套对比方法、已知取舍
├── roles/                                 # 5 角色版提示词
│   ├── controller/SOUL.md                 # 主控（Factory 管家）
│   ├── product-advisor/SOUL.md            # 产品顾问（按需唤起 → intent.md）
│   ├── architect/SOUL.md                  # 架构师（意图与方案 → spec.md，止损诊断）
│   ├── implementer/SOUL.md                # 实施工程师（编码、PR、一体模式）
│   └── reviewer/SOUL.md                   # 独立审核员（固定 SHA 跨模型复审）
├── lean/                                  # 精简版（实验中）
│   ├── SOUL.md                            # 单主控
│   ├── briefs/                            # 审核、实施两份任务书
│   └── factory.example.json               # 模型与并行上限
├── config/
│   ├── orca-modes.example.yaml            # 5 角色版：双模式、异模型约束与止损配置
│   ├── risk-rules.example.json            # 共用：风险规则
│   └── worker-permissions.example.json    # 共用：Claude Code worker 禁止规则
├── tools/
│   ├── risk-check.py                      # 共用：按实际 diff 判断合并风险
│   └── test_risk_check.py
├── templates/                             # intent、spec、decisions 模板
├── skills/factory-sop/SKILL.md            # 5 角色版按需加载 SOP
└── protocols/worker-efficiency-protocol.md  # Token/墙钟台账、CI 与缓存复用协议
```

---

## 快速上手

### 共用部分（两套都要）

1. 复制并填写：

```sh
cp config/risk-rules.example.json config/risk-rules.json   # 在“高并发”里填核心接口、队列等路径
cp templates/decisions-template.md decisions.md            # 写几条你长期不变的原则
```

2. **加硬限制**。提示词不保证每次都被遵守，不能破的规则要放在 worker 够不到的地方：
   - **GitHub 分支保护（主要防线）**：在业务仓库给主干开启“必须走 PR”和“CI 必须通过”，并禁止强推。生产部署凭据不要放在 worker 能读到的环境里。
   - **worker 权限规则（防误操作）**：worker 用 Claude Code 时，把 [`config/worker-permissions.example.json`](config/worker-permissions.example.json) 合并进业务仓库的 `.claude/settings.json`，主干不叫 `main` 的要改名，并补上你自己的部署命令。它只匹配常见写法，例如 `git -C . push` 就拦不住，不能代替分支保护。
   - **主控的合并权限**：主控跑在 Claude Code 自动模式时，合并 PR 可能被默认拦下。要启用自动合并，在你自己的 `~/.claude/settings.json` 的 `autoMode.allow` 里写明允许的范围，并保留 `"$defaults"`；写在项目设置里不生效。
3. 替换提示词占位符：

| 占位符 | 含义 |
|---|---|
| `<OWNER>` | 你的称呼/用户名（产品方向、预算、合并与发布的最终决策人） |
| `<FACTORY_HOME>` | 主控 bot 的本地家目录绝对路径，本仓库的内容放在这里 |
| `<CONTROLLER_BOT>` | *（仅精简版）* 主控 bot 在编排器里的名字 |
| `<ENGINEERING_PLAYBOOK_PATH>` | *（可选）* 你自己的通用工程工作准则文件路径；不用可删除相关小节 |
| `<HOST_PNPM_STORE>` / `<HOST_PLAYWRIGHT_CACHE>` | 目标主机上共享的包管理器 store 与浏览器缓存路径 |

### 5 角色版

1. 在编排器（如 Orca）中创建 5 个角色 bot，分别导入 `roles/` 下对应的 `SOUL.md`。
2. 将 `config/orca-modes.example.yaml` 复制为 `config/orca-modes.yaml`，填入运行时与模型 ID（确保 `sota_b` 与 `sota_a`/`budget` 来自不同厂商）。
3. 把 `skills/factory-sop/SKILL.md` 挂载为主控 bot 的按需加载技能。

### 精简版（实验中，尚未经过实战验证）

1. 用 [`lean/SOUL.md`](lean/SOUL.md) 建一个测试 bot。
2. 将 `lean/factory.example.json` 复制为 `lean/factory.json`，填两个不同厂商的模型。
3. 先跑一张小单和一张普通单，再按 [`docs/design.md`](docs/design.md) 第 4 节和 5 角色版对比。

### 从旧版 5 角色升级

1. 重新导入 5 份 `SOUL.md`、SOP 技能和两份模板。
2. 在你的 `config/orca-modes.yaml` 里加上 `max_active_items`、`escalation.diagnosis_model`，以及 `ledger.fields` 里的 `owner_questions` 和 `assumptions_rejected`。
3. 已经开着的工单按旧规则走完，新工单再用新规则。

个人状态不入库：`.gitignore` 已排除 `MEMORY.md`、`memory/`、`reports/`、`tasks.jsonl`、`bot.json`、`decisions.md` 和三份填好的配置。风险脚本只依赖 Python 3 和 git，测试：`python3 tools/test_risk_check.py`。

---

## 开源协议

本项目基于 [MIT License](LICENSE) 开源。Copyright (c) 2026 Vincent (Zaynex)。
