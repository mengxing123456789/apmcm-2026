# 本次实际使用的技能

这些是比赛期间真正调用过的技能，保留原始目录结构，便于下一次直接加载。

| 技能 | 用途 |
|---|---|
| `mathmodeling/` | 主工作台：RULES / WORKFLOW / RUNBOOK、八步流水线、20 道闸门、评审队 brief、mmkit 检查器 |
| `paper-kit/` | 从商业建模软件明文工具层迁移出的 42 个离线检查/导出脚本（已中性化命名与路径） |
| `academic-figure-skill/` | Nature/Cell/Science 级配图规范：一图一信息、克制配色、矢量、4 遍 QA |
| `paper-figures-captions/` | 按数据形态选图型、写图注/表注、画架构图提示词 |
| `paper-language-pass/` | 最小干预润色、长短调整、逻辑红线、去 AI 味 |
| `paper-results-review/` | 结果段写作、审稿人视角问题清单 |
| `paper-cn2en-draft/` | 中文草稿转英文学术段落 |
| `contracts/` | 任务契约与交付约定 |

## 从哪里开始

1. `mathmodeling/RULES.md` — 656 条判据的来源与口径。
2. `mathmodeling/WORKFLOW.md` — 八步流水线怎么串。
3. `mathmodeling/RUNBOOK.md` — 每一步的命令与产物。
4. `mathmodeling/squads/` — 13 + 13 人的建模队/评审队 brief。
5. `paper-kit/SKILL.md` — 离线工具包的入口。

技能里的示例路径可能仍写着作者机器上的工作区；复用时用 `MM_PAPER` 环境变量或把论文目录
放在技能所在工作区下，即可让 `find_paper()` 找到。
