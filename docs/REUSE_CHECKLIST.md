# 下一次 APMCM / 同类竞赛的复用清单

## 开赛前

- [ ] 读 `official/` 的当年题面与提交规范；把页数、字体、命名、承诺书、AI 声明逐条抄进检查脚本。
- [ ] 确认 `data_manifest.json` 的文件数 / 字节 / tree hash；数据不进仓库。
- [ ] 用 `skills/mathmodeling/RULES.md` 的 R-E/R-M/R-T/R-W/R-V 清单做一次空跑。
- [ ] 先跑 `reproduce.ps1 -Stage 02_audit`，确认环境、数据、cache builder 都通。

## 比赛中

- [ ] 先写 `PROBLEM_ANALYSIS.md`，再写模型；每个问题至少留一个可复核指标。
- [ ] 每个数字进 `number_ledger.json`，不要事后补。
- [ ] 图表先生成、先过 `fig_qa`，不要等论文写完再修。
- [ ] 正文 25 页是硬约束：长推导、数据字典、复现清单放附录。
- [ ] 每完成一问就 `check_paper` + `numbers_check`，不要攒到最后。

## 提交前

- [ ] `check_paper` 0 FAIL；`gauntlet` 16/16；`figfont` 0 违规。
- [ ] `numbers_check` 全过；`gates.json` OVERALL PASS。
- [ ] 从**最终 zip** 解压到空目录，跑 `check_reproduction.py`。
- [ ] 四件命名、页眉、页脚、书签、CJK、个人信息逐项人工复核。
- [ ] 承诺书手签后覆盖 `cns.pdf`（pack 会覆盖成空白版，顺序不能反）。
- [ ] 留 30–60 分钟余量上传。
