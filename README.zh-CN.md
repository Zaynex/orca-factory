# Orca Factory

[English](README.md) | [简体中文](README.zh-CN.md)

一套经过实战验证的 **5 角色多 Bot AI 软件工厂提示词框架**，内置分级路由、异模型独立复审、12 字段结构化交接、两连败止损升级、推送即退 CI 解耦与效率记账协议。

基于 [Orca](https://github.com/stablyai/orca) 设计，也可直接迁移到任何支持独立角色会话、持久化聊天、子工单与受监督 worker 的多 Agent 编排器。

---

## 为什么拆成 5 个隔离角色？

单 Agent 闭环容易把产品判断、技术方案、编码实现和自审混在同一条上下文里，常见后果是需求悄悄变形、自己给自己放行 bug、失败盲重试、以及让旗舰模型干等 CI 白烧额度。

本框架将职责严格拆给 **5 个互不越权的角色**，通过版本化文档（`intent.md`、`spec.md`）与固定提交 SHA 协作，把最终拍板权留给人类负责人 `<OWNER>`：

```mermaid
flowchart TD
    Owner["<OWNER>（产品方向、预算与生产发布）"] --> Controller["主控（Factory 管家）"]
    Controller -->|"1. 需要澄清 why 与体验时"| Advisor["产品顾问"]
    Advisor -->|"intent.md（经 <OWNER> 确认生效）"| Controller
    Controller -->|"2. 查询 / A / B / C 定档路由"| Router{"分级路由"}
    Router -->|"查询"| Controller
    Router -->|"A 档直做"| Implementer["实施工程师"]
    Router -->|"B / C 档（非一体）"| Architect["架构师"]
    Architect -->|"spec.md"| Controller
    Controller -->|"C 档 spec 审查"| Reviewer["独立审核员"]
    Controller -->|"生效 spec（C 档须 <OWNER> 确认）"| Implementer
    Implementer -->|"推送并开 PR（不前台等 CI）"| Controller
    Controller -->|"固定 SHA 跨模型独立复审"| Reviewer
    Reviewer -->|"通过 / 不通过（附证据）"| Controller
    Controller -->|"合并与发布建议"| Owner
```

---

## 5 个角色与职责边界

| 角色 | 文件 | 负责什么 | 明确禁止 |
|---|---|---|---|
| **主控**（Factory 管家） | [`roles/controller/SOUL.md`](roles/controller/SOUL.md) | 接单、定档、路由、维护工单、事件等待盯 CI、效率记账、给合并与发布建议 | 写 `intent.md`/`spec.md`、写代码、复审、直接派实施 worker |
| **产品顾问** | [`roles/product-advisor/SOUL.md`](roles/product-advisor/SOUL.md) | 调研证据、用户场景、关键体验状态、取舍与商业化，产出 [`intent.md`](templates/intent-template.md) | 做技术选型、写代码、代批立项/预算/上线 |
| **架构师** | [`roles/architect/SOUL.md`](roles/architect/SOUL.md) | 只读核查固定基线、技术取舍、切片表与可运行验收规格，产出 [`spec.md`](templates/spec-template.md)，止损复核 | 改 `intent.md`、写修复代码、开 PR、自审 |
| **实施工程师** | [`roles/implementer/SOUL.md`](roles/implementer/SOUL.md) | 按 spec/intent 开发、本地验收、rebase、开 PR（一体模式下先写 `spec.md` 再实现） | 改 `intent.md`、自审、合并 PR、未经授权部署 |
| **独立审核员** | [`roles/reviewer/SOUL.md`](roles/reviewer/SOUL.md) | 固定 SHA 独立只读复审与 C 档 `spec.md` 审查，**必须使用异家异模型** | 写修复代码、开 PR、合并、替实施诊断 |

---

## 分级路由与双模式

主控在定档时先填写 **6 项实查事实**（改动范围、接口与数据结构、能否写成可运行测试、现有测试覆盖、风险领域如权限/支付/迁移/删除/发布配置、能否一键回滚），命中任一项取最高档：

| 档位 | 判定条件 | 非一体模式（`saving`） | 一体模式（`sota`，`merge_plan_and_impl: true`） |
|---|---|---|---|
| **查询** | 只读查询、状态、归档、PR/CI 核对 | 主控直接处理 | 同左 |
| **A 直接实现** | 单模块、不改接口、可测有覆盖、无风险领域 | 实施工程师 → 独立审核员 | 同左 |
| **B 先出 spec** | 跨模块、改接口/schema、难测/无覆盖/根因不清 | 架构师 → 实施工程师 → 独立审核员 | 实施工程师（同会话先 spec 后实现）→ 独立审核员 |
| **C spec 加人审** | 涉权限/支付/迁移/删除/发布配置，或不能一键回滚 | 架构师 → 审核员审 spec → `<OWNER>` 确认 → 实施 → 审核 | 实施出 spec → 审核员审 spec → `<OWNER>` 确认 → 原会话实现 → 审核 |

模式与模型配对模板见 [`config/orca-modes.example.yaml`](config/orca-modes.example.yaml)（复制为 `config/orca-modes.yaml` 后启用，已被 `.gitignore` 忽略）。

---

## 精简版：单主控 + 两种 worker（实验中）

[`lean/`](lean/) 是另一套更轻的流程，和 5 角色版并存，用来对比。**尚未经过实战验证。**

| | 5 角色版 | 精简版 |
|---|---|---|
| 常驻 bot | 5 个 | 1 个主控，直接派审核和实施两种 worker |
| 验收由谁写 | 写 spec 的一方 | 审核模型先写并锁定，实施方不能改 |
| 风险在哪里控制 | 开工前按事实定档 | 合并前由 [`risk-check.py`](lean/risk-check.py) 按实际 diff 判断 |
| 什么时候问 `<OWNER>` | `intent.md` 确认、C 档 spec 确认 | 只在做什么本身不清楚、有不可撤回的操作，或返工和诊断后仍解决不了时；问题合成一次选择题，待合并的攒成一批 |
| 历史判断 | 无 | 记进 `decisions.md`，下次先读 |

用法：

1. 用 [`lean/SOUL.md`](lean/SOUL.md) 建一个测试 bot，按“快速上手”替换占位符，另外把 `<CONTROLLER_BOT>` 换成这个 bot 的名字。
2. 把 `lean/factory.example.json` 复制为 `lean/factory.json`，填两个不同的模型，并在 `risk.path_globs.高并发` 里填上你的核心接口、队列等路径。
3. 把 `lean/decisions.example.md` 复制为 `lean/decisions.md`。
4. 给红线加上硬限制（见下）。
5. 先跑一张小单和一张普通单，再用同一批旧工单和 5 角色版比较返工次数、token 和打断次数。

**硬限制**：提示词不保证每次都被遵守，不能破的规则要放在 worker 够不到的地方。

- **GitHub 分支保护（主要防线）**：在业务仓库给主干开启“必须走 PR”和“CI 必须通过”，并禁止强推。生产部署凭据不要放在 worker 能读到的环境里。
- **worker 权限规则（防误操作）**：worker 用 Claude Code 时，把 [`lean/worker-permissions.example.json`](lean/worker-permissions.example.json) 合并进业务仓库的 `.claude/settings.json`，主干不叫 `main` 的要改名，并补上你自己的部署命令。它只匹配常见写法，例如 `git -C . push` 就拦不住，所以不能代替分支保护。
- **主控的合并权限**：主控跑在 Claude Code 自动模式时，合并 PR 可能被默认拦下。要启用自动合并，在你自己的 `~/.claude/settings.json` 的 `autoMode.allow` 里写明允许的范围，并保留 `"$defaults"`；写在项目设置里不生效。

风险脚本只依赖 Python 3 和 git，测试：`python3 lean/test_risk_check.py`。

---

## 核心治理机制

1. **`intent.md` 人类确认门禁**：有用户可见变化且原话缺目标/成功标准/体验取舍时，先经产品顾问产出 `intent.md`，经 `<OWNER>` 确认并标为“已确认（`<OWNER>`，日期）”后再定档。
2. **异模型硬约束**：`reviewer_must_differ_from: [planner, implementer]`。审核实际运行模型若与编写方相同，该结论直接作废并重审。
3. **12 字段结构化交接**：沉淀在按需加载技能 [`skills/factory-sop/SKILL.md`](skills/factory-sop/SKILL.md) 中，禁止粘贴整段聊天历史，控制上下文体积。
4. **两连败止损与分级升级**：同一问题连续两次自验失败即停止盲试（省钱模式先升升级模型，再败或 SOTA 模式交架构师只读诊断）；审核往返独立计数（同一阻断两轮未闭或有争议交 `<OWNER>` 拍板）。
5. **推送即退，解耦 CI 等待**：实施方本地验收通过、推送分支并开 PR 后立即退出，不再前台 `gh run watch` 干等远端 CI；改由主控用原生事件等待跟进，仅 CI 失败需改代码时再唤醒。
6. **去重效率与缓存复用协议**：见 [`protocols/worker-efficiency-protocol.md`](protocols/worker-efficiency-protocol.md)。按互斥口径记录 token（无则填 `unknown`，绝不估算）、墙钟耗时、等待时间与跨 worktree 包/浏览器共享缓存复用。

---

## 目录结构

```text
.
├── LICENSE                                # MIT 开源协议
├── README.md                              # 英文说明文档
├── README.zh-CN.md                        # 简体中文说明文档
├── config/
│   └── orca-modes.example.yaml            # 双模式、档位覆写、异模型约束与止损配置示例
├── lean/                                  # 精简版（实验中）：主控、两份任务书、风险脚本
├── roles/
│   ├── controller/SOUL.md                 # 主控（Factory 管家）提示词
│   ├── product-advisor/SOUL.md            # 产品顾问提示词（负责 why 与体验 → intent.md）
│   ├── architect/SOUL.md                  # 架构师提示词（负责 how → spec.md）
│   ├── implementer/SOUL.md                # 实施工程师提示词（编码、PR、一体模式）
│   └── reviewer/SOUL.md                   # 独立审核员提示词（固定 SHA 跨模型复审）
├── skills/
│   └── factory-sop/SKILL.md               # 按需加载 SOP：12 字段交接、C 档往返、异常矩阵
├── templates/
│   ├── intent-template.md                 # 产品 intent 模板（I-1、I-2…）
│   └── spec-template.md                   # 技术 spec 模板（切片表、T1..Tn、回滚）
└── protocols/
    └── worker-efficiency-protocol.md      # Token/墙钟台账、推送即退 CI 与缓存复用协议
```

---

## 快速上手

1. **创建 5 个独立角色 bot**：在编排器（如 Orca）中分别导入 `roles/` 下对应的 `SOUL.md`。
2. **启用模式配置**：将 `config/orca-modes.example.yaml` 复制为 `config/orca-modes.yaml`，填入你本机可用的运行时与模型 ID（确保 `sota_b` 与 `sota_a`/`budget` 来自不同模型家族）。
3. **替换提示词占位符**：

| 占位符 | 含义 |
|---|---|
| `<OWNER>` | 你的称呼/用户名（范围、预算、C 档规格、合并与发布最终决策人） |
| `<FACTORY_HOME>` | 主控 bot 的本地家目录绝对路径 |
| `<ENGINEERING_PLAYBOOK_PATH>` | *（可选）* 你自己的通用工程工作准则文件路径；不用可删除相关小节 |
| `<HOST_PNPM_STORE>` / `<HOST_PLAYWRIGHT_CACHE>` | 目标主机上共享的包管理器 store 与浏览器缓存路径 |

4. **挂载 SOP 技能**：把 `skills/factory-sop/SKILL.md` 挂载为主控 bot 的按需加载技能，避免每次对话常驻塞入全部细则。
5. **保持个人状态不入库**：`.gitignore` 已默认排除 `MEMORY.md`、`memory/`、`reports/`、`tasks.jsonl`、`bot.json`、`config/orca-modes.yaml`、`lean/factory.json` 与 `lean/decisions.md`。

---

## 开源协议

本项目基于 [MIT License](LICENSE) 开源。Copyright (c) 2026 Vincent (Zaynex)。
