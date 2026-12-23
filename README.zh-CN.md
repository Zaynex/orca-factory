# Orca Factory

[English](README.md) | [简体中文](README.zh-CN.md)

一套给 [Orca](https://github.com/stablyai/orca) 用的 AI 开发流程提示词：**1 个主控 bot，按需派用完就关的 worker**。一个模型写代码，另一家的模型审，只有关键决定才来问你。

> 实验中，还没有经过实战验证。旧的 5 角色版在 [`legacy/five-role/`](legacy/five-role/)。

## 一张工单怎么走

```mermaid
flowchart TD
    A["你：提需求"] --> B["主控：接单、排队"]
    B -.->|"要定方向或调研"| P["产品顾问 worker"]
    P -.->|"你来定"| C
    B --> C["验证关键假设，沿用并锁定验收"]
    C -->|"仅复杂需求"| S["集中审一次方案，作者修订附证"]
    S --> D
    C -->|"普通需求"| D["实施、自测，固定基线和候选"]
    D --> E["整批风险检查，异模型隔离审代码"]
    E -->|"阻断"| D
    E -->|"通过"| F["原实施核对版本，推送并开或更新 PR"]
    F --> G["主控按事件核对 CI"]
    G -->|"需修复"| D
    G -->|"通过"| H["汇报和合并决定"]
```

- 先用最小实验验证会推翻方案的假设。已有验收直接用，缺项由实施补齐，主控记 SHA-256。普通需求不另派模型写或审验收。复杂方案未解决的分歧交你决定。说明、报告、清单和纯文案修订不单独派审。
- 本地提交不触发审核。每批推送前从本地 Git 对象独立验收，返工和 CI 修复只补审变化及影响面。同版重推或 CI 通过不重审。同环境同版全量测试覆盖的子集不重跑。
- 无远端按授权打包或本地交付。有远端无 CI 则交 PR 并标明未配置，不能算通过。只有获准的小文案、低影响或紧急缺陷修复，在风险低、审核和 CI 通过且符合分支保护时才可自动合并。
- 所有工单合计默认最多 3 个 worker，同域排队。正常启动静默，回执默认 ≤300 字，详证存文件。同一问题连续两次修复失败就停下回报。

## 什么时候会问你

| 时机 | 只问这些 |
|---|---|
| 开工前 | 做什么不清楚，猜错会整单白做；你要求的做不到；要定方向、价格或砍功能 |
| 合并前 | 待合并的改动攒成一批，附风险、假设和怎么回滚 |
| 执行前 | 生产发布、删改线上数据、改价格、对外发送或承诺 |

问题合成选择题，回“1A 2B”或“全按推荐”就行。其他疑问它自己按最保守的做法处理，记为“假设”，你可以事后否决。你的决定会记进 `decisions.md`，下次不再问。

## 快速上手

1. 把本仓库放到主控 bot 的家目录，复制并填写：

   ```sh
   cp config/factory.example.json config/factory.json         # 两个不同厂商的模型，例如 Claude Code 和 Codex 各一个
   cp config/risk-rules.example.json config/risk-rules.json   # 在“高并发”里填核心接口、队列等路径
   cp templates/decisions-template.md decisions.md            # 写几条你长期不变的原则
   ```

2. 替换 `SOUL.md` 和 `briefs/` 里的占位符：

   | 占位符 | 含义 |
   |---|---|
   | `<OWNER>` | 你的称呼 |
   | `<FACTORY_HOME>` | 本仓库所在的绝对路径 |
   | `<CONTROLLER_BOT>` | 主控 bot 在 Orca 里的名字 |
   | `<ENGINEERING_PLAYBOOK_PATH>` | *（可选）* 你的通用工程准则文件 |

3. 在 Orca 里新建一个 bot，导入 `SOUL.md`。
4. 加上下面的硬限制。
5. 先跑一张普通单和一张复杂单，没问题再停掉旧的 bot。

### 硬限制

提示词不保证每次都被遵守，不能破的规则要放在 worker 够不到的地方。

- **GitHub 分支保护（主要防线）**：在业务仓库给主干开启“必须走 PR”和“CI 必须通过”，并禁止强推。生产部署凭据不要放在 worker 能读到的环境里。
- **worker 权限规则（防误操作）**：worker 用 Claude Code 时，把 [`config/worker-permissions.example.json`](config/worker-permissions.example.json) 合并进业务仓库的 `.claude/settings.json`，主干不叫 `main` 的要改名，并补上你自己的部署命令。它只匹配常见写法，例如 `git -C . push` 就拦不住，不能代替分支保护。
- **主控的合并权限**：主控跑在 Claude Code 自动模式时，合并 PR 可能被默认拦下。要启用自动合并，在你自己的 `~/.claude/settings.json` 的 `autoMode.allow` 里写明允许的范围，并保留 `"$defaults"`；写在项目设置里不生效。

## 目录

```text
.
├── SOUL.md                 # 主控 bot 的提示词，唯一需要导入的
├── briefs/                 # worker 任务书：实施、审核（含审 spec、止损诊断）、产品顾问
├── config/                 # 模型与 worker 上限、风险规则、worker 权限规则
├── tools/                  # 风险脚本和测试
├── templates/              # decisions 模板
├── docs/design.md          # 为什么这样设计
└── legacy/five-role/       # 旧的 5 角色版，已停止维护
```

设计理由、什么时候该拆 agent 或换模型、怎么验证效果，见 [`docs/design.md`](docs/design.md)。风险脚本只依赖 Python 3 和 git，测试：`python3 tools/test_risk_check.py`。

填好的配置、`decisions.md` 和 `reports/` 已被 `.gitignore` 排除，不会提交。

## 开源协议

本项目基于 [MIT License](LICENSE) 开源。Copyright (c) 2026 Vincent (Zaynex)。
