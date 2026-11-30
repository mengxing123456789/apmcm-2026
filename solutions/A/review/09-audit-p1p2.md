只读核查完成，未修改任何文件。

## Critical

### C1 P1 缺官方要求的简单可复现基线，且 L176 的 all-water 说法与数据相反

- **问题**：P1 只有 SAR-only、Optical-only、Early/Dual 融合，没有 all-water、all-dry、常数预测或简单线性模型基线；`tables/tab_p1.tex` 只有 5 行模型，全文 P1 无 `baseline/constant/linear/logistic` 实验。
- **证据**：`paper/main.tex:258-367`；`tables/tab_p1.tex:8-14`；`paper/main.tex:176` 只写 “A model that predicts all water would score well on aggregate pixel accuracy...”，但没有数字。用 `work/cache/label.npy` + `work/split.json` 在 261 个验证 patch 上复算：
  - 验证总像素 17,104,896；真实水像素 2,398,249；正水率 14.0208%。
  - **All-water**：aggregate IoU = **0.1402**，mean per-patch IoU = **0.1402**，面积偏差 = **+613.2%**（预测 1,354.71 km²，真值 189.94 km²，7.13 倍）。
  - **All-dry**：aggregate IoU = **0.0000**，mean per-patch IoU = **0.0000**，面积偏差 = **-100.0%**。
  - 11/261 个验证 patch 全干；非零水 patch 上 all-water 的平均 IoU = 0.1464。
- **为什么会被评委抓**：评委第一个问题就是“0.8413 比全水/全干强多少”。论文没有表。更糟的是 L176 说 all-water 会在 pixel accuracy 上“score well”，实际 all-water 像素准确率只有 **14.02%**，all-dry 才是 **85.98%**；这句话方向反了，评委会直接怀疑作者没算过基线。
  - 备注：`problem_A.txt` 原文检索不到 `baseline`/`基线` 字样；“至少一个简单可复现基线”更像是评审细则。无论按题面还是按细则，论文都没有给。
- **最小修复**：在 `tab_p1.tex` 增加两行，并在正文 L176 改写：

| Baseline | Aggregate IoU | Mean per-patch IoU | Area bias |
|---|---:|---:|---:|
| All-water | 0.1402 | 0.1402 | +613.2% |
| All-dry | 0.0000 | 0.0000 | -100.0% |

  正文写：“The all-water baseline over-predicts the inundated area by 7.13× and reaches only 14.02% pixel accuracy; all-dry reaches 85.98% pixel accuracy but zero IoU. The six-checkpoint ensemble reaches 0.8413 aggregate IoU, so the gain over both trivial baselines is real but must be stated against them.”

---

### C2 P1 面积误差表整体低报 100 倍，结论反转

- **问题**：`tab_p1_ens.tex` 的 “Mean area error (%)” 列把 `area_rel_err_mean` 的原始分数直接当百分数打印。真实值是 **197%–4,237%**，表中写成 **1.97%–42.37%**，整体低报 100 倍。
- **证据**：
  - `tables/tab_p1_ens.tex:9-17`：表头 `Mean area error (%)`；Best single 1.97、Ensemble six 2.09、Hysteresis 1.93、Calibrated soft sum 42.37。
  - `code/20_tab_ens.py:28-35`：`row()` 直接 `f"{d['area_rel_err_mean']:.2f}"`，没有乘 100；`:56` 表头写 `%`。
  - `results/p1_ensemble.json`：`ens_all_good.area_rel_err_mean=2.0928068784` → **209.28%**，不是 2.09%。
  - `results/p1_adaptive.json`：`hysteresis.area_rel_err_mean=1.9265125` → **192.65%**，不是 1.93%。
  - `results/p1_area_estimator.json`：`calibrated_soft.area_rel_err_mean=42.3698199` → **4,237%**；`hard_t0.60.area_abs_rel_mean=77.8122587` → **7,781%**。
  - `paper/numbers.tex:108-109`：`\PoneAbsMeanHard=77.8`、`\PoneAbsMeanCal=42.9` 是分数；`paper/main.tex:345` 写成 “77.8 to 42.9 percent”，正确应为 **7,781% 到 4,293%**。`\PoneHystErr=1.93` 也应为 **192.65%**。
  - 只有 median/p90 路径乘了 100（`code/11_numbers.py:115-118`、`:124-125`），所以 median 24.6%、p90 117% 是对的；错误集中在 mean 路径。
- **为什么会被评委抓**：评委只需打开 `p1_ensemble.json` 对照表 2，2.09 与 209.28 是 100 倍关系；再看 L345 的 “mean absolute relative area error 77.8%” 实际是 7,781%，会判断作者对面积误差量级完全失控。更严重的是：修正后 P1 的平均相对面积误差是 **197%–209%**，不是 2%，这直接推翻“面积估计已经很好”的叙事。
- **最小修复**：在 `20_tab_ens.py` 和 `11_numbers.py` 的 mean 路径统一乘 100；表头改成 `Mean absolute relative area error (%)`；L345 改为 “7,781% to 4,293%”？更好的做法是同时报告 **wMAPE 7.94%**、**median 13.1%→24.6%**、**p90 381%→117%**，明确说明 mean 被极小面积 patch 支配，不能单独作为“校准成功”的证据。

---

### C3 摘要 “nine-checkpoint” 与正文 “six checkpoints” 直接矛盾；0.8413 只对应六个成员

- **问题**：摘要两次写 nine，正文/附录统一 six；0.8413 实际是 `ens_all_good` 六成员，九成员是 0.83698；摘要的 `PoneArchRange=0.0411` 还是由两组 v3 成员算出，不是 “three architecture means”。
- **证据**：
  - `paper/main.tex:106`：“A nine-checkpoint ensemble... nine checkpoints span only \PoneArchRange{} and the three architecture means differ by \PoneArchMeanGap{}”。
  - `paper/main.tex:335`：“same six checkpoints”；`L341`：“averaging the six checkpoints”；附录 `L661/L695` 均 six；`L775` 台账 “six-member ensemble 0.8413”。
  - `results/p1_ensemble.json`：`ens_all_good=0.8413477`，成员正好六个：`early7_s2026_v3`、`early7_s2027_v3`、`early7_s2028_v3`、`dual_cross_s2026_v3`、`dual_cross_s2027_v3`、`dual_cross_s2028_v3`。
  - `results/p1_ensemble.json`：`ens_everything=0.8423362`，八个成员 = 上述六个 + `sar1_s2026` + `opt6_s2026`；Brier 从 0.0186268 恶化到 0.0209323。它是“加两个弱单模态控制”的消融，不是主模型。
  - `results/p1_ensemble_v3.json`：真正的九成员 `ens_v1_nine=0.836980`，不是 0.8413；17 成员 `ens_v3_all=0.8413657`，与六成员 0.8413477 只差 **0.000018**。
  - `code/11_numbers.py:318-326`：`PoneArchRange` 从 `p1_ensemble.json` 的 `single` 里取 early7/dual_concat/dual_cross；但该文件的 `single` 没有 `dual_concat`，实际只比较 early7 与 dual_cross 两组。`0.0411=0.8371-0.7960`，`0.0077=0.8292-0.8215`，不是“三个架构均值差”。
- **为什么会被评委抓**：摘要与正文差一个数量级；评委数一下成员就能抓。更致命的是 `PoneArchRange=4.11` 个百分点是 `PoneEnsGain=0.42` 个百分点的 **约 10 倍**，`PoneArchMeanGap=0.77` 也大于 0.42；摘要却说“gain comes from the ensemble, not the architecture”，用自己的宏就自相矛盾。
- **准确修正文案（可直接替换摘要 L106 整段）**：

> An ensemble of six checkpoints—three Early7 and three DualCross members—reaches an aggregate IoU of \PoneEnsAllIoU{} and a Brier score of \PoneEnsAllBrier{}, versus \PoneBestSingleIoU{} for the best single checkpoint (a gain of \PoneEnsGain{} points). Adding the two weak single-modality controls raises aggregate IoU only to \PoneEnsEverythingIoU{} but worsens the Brier score to \PoneEnsEverythingBrier{}, so the six-member ensemble is retained. The nine v1 fusion checkpoints span 0.0224 in aggregate IoU and their three architecture means span 0.0081; both exceed the 0.0042 ensemble gain, so the gain is modest and seed-sensitive rather than evidence that architecture is irrelevant.

  同时把 `PoneArchRange` / `PoneArchMeanGap` 重新定义为九 v1 的 `0.0224` / `0.0081`，或删掉这两个宏；不要再把六 v3 的两组差写成“three architecture means”。

---

### C4 P2 只做了分级，题面要求的“多源信息融合与模型改进”缺一整块

- **问题**：P2 正文 L369-411 只定义 `S_i=p_i(0.4+0.6T_i)exp(-λσ_i)`、选 λ、做四级 DP 分级；没有新训练、没有新增数据源、没有 P1 失败样本的重训/融合实验。它实质上是 P1 六成员概率图的后处理，不是“模型改进”。
- **证据**：
  - `paper/main.tex:369-411`；P2 标题 `Problem 2: Uncertainty-Aware Intensity Grading`，L372 起只讨论 composite score。
  - `results/p2_grading.json` 的 `tags` 是 P1 六成员 `early7_s2026_v3/27_v3/28_v3 + dual_cross_s2026_v3/27_v3/28_v3`；没有 P2 独立模型。
  - `paper/main.tex:397` 自认 “They are score thresholds, not the area or area-share thresholds the problem asks for”；`L399` 自认 reference grades 是 “self-consistent construction, not an independent validation”。
  - 官方 P2 原文明确要求 “investigate multi-source information fusion and model improvement methods... improving the accuracy of newly inundated area estimation and reducing area estimation errors”，然后才 “On this basis” 分级。
- **为什么会被评委抓**：按题面逐问对应，P1 有融合；P2 第一问 **0 分**，第二问只有分级。评委会问“P2 的新模型在哪里？和 P1 比改进多少？”论文只能指回 P1 的 ensemble，等于没有回答 P2。
- **最小修复**：在 P2 增加一节真实的改进实验：以 P1 的失败 strata（小面积、低水位、SAR 饱和、光学缺失）为训练/加权对象，做一个新的多源融合模型（如 Tversky + water-weighted + hard-example reweighting），在同一 261 patch 上与 P1 六成员比 aggregate IoU、mean per-patch IoU、面积偏差、FP/FN；然后在这张改进概率图上做分级。若改进不显著，也要报告负结果，而不是把后处理写成“model improvement”。

---

### C5 P2 的阈值是 score thresholds，不是题面要求的 area / area-share thresholds

- **问题**：P2 给出的 0.5000、0.7200、0.8281、0.8544 全部是 composite score 阈值；正文自己承认“not the area or area-share thresholds the problem asks for”。题面要求的是“area or proportion thresholds”，评委要的是“general ≥ 多少 km² 或多少 %”。
- **证据**：`paper/main.tex:397` 原文；`p2_grading.json` `thresholds=[0.5,0.72,0.828125,0.854375]`；`thresholds_quantile=[0.5,0.734522,0.852275,0.871135]`；`PtwoTone..PtwoTfour` 宏；全文没有 km² 或 % 的等级阈值表。
- **为什么会被评委抓**：直接问题错配。评委问“general 级的面积阈值是多少？”，论文回答“score 0.72”。即使补充“areas they imply are reported below”，那些面积是分类结果，不是可复现的阈值规则；换一张 score map 就无法复现分级。
- **最小修复**：把 DP 的 score 阈值映射为验证集上的 **area thresholds**：例如 general ≥ A1 km² 或 ≥ p1% of footprint；relatively strong ≥ A2；strong ≥ A3；extremely strong ≥ A4。表中同时列 “score threshold / implied area threshold / implied area share”，并明确分级用哪一套；如果 area 映射不单调，要说明并给出实际规则。

---

### C6 P2 四级面积合计 122.43 km²，比真实水面积 189.94 km² 少 35.5%，与“提高面积估计”相反

- **问题**：`p2_grading.json` 的 `area_km2` 四级合计 59.8206+29.0626+17.7715+15.7736=**122.4282 km²**；真实水面积 2,398,249 px × 7.92e-5 = **189.9413 km²**；P2 总淹没面积偏差 **-35.54%**，而 P1 hard mask 的总面积偏差是 **+2.71%**。论文只列各级面积，从不报总淹没面积，也不与真值对比。
- **证据**：`results/p2_grading.json` `area_km2` 各键；`work/cache/label.npy` + `work/split.json` 复算真实水面积；`results/p1_attrib.json` 的 `total true=2,398,249`、`fp=241,920`、`fn=176,949` → P1 预测 195.087 km²，bias +2.71%。
- **为什么会被评委抓**：P2 的核心卖点是“提高新淹没面积估计精度”。评委把表里四级面积相加，得到 122.43 km²，再对比 P1 的 195.09 km² 和真值 189.94 km²，会发现 P2 把面积缩小了约三分之一；这不是改进，是更严重的低估。这个数字不需要跑代码，只需表内相加就能抓。
- **最小修复**：在 `tab_p2.tex` 增加 “Total inundated area” 行：P2 122.43 km²，truth 189.94 km²，bias -35.54%；P1 hard mask 195.09 km²，bias +2.71%。如果 P2 确实有意收缩面积（因为高强度等级只保留 confident flood），必须明确写成“P2 估计的是 confident flood core，不是总淹没面积”，否则不能声称“提高面积估计”。

---

## Major

### M1 P1 实际提交的六成员是未披露的 v3 Tversky/water-weighted 检查点，不是正文描述的五个架构/三 seeds

- **问题**：正文 L289 只描述五架构、seeds 2026–2028、BCE/Dice 训练；实际 `p1_ensemble` 的六成员全部是 `_v3` 检查点，来自另一套 Tversky(α=0.7,β=0.3)+water-weighted 损失，论文没有给出配方与选择过程。
- **证据**：`code/members.py:4-13`：`V1_NINE` 是九个 BCE+Dice 检查点；`V3_SIX` 是六个 Tversky(α=0.7,β=0.3)+water-weighted 检查点，`selected on 0.5*aggregate IoU + 0.5*mean per-image IoU`；`results/p1_ensemble.json` 的 `members` 全是 `_v3`；`paper/main.tex:289` 没有 v2/v3 字样。
- **为什么会被评委抓**：评委按正文配方复现，只能得到 v1 九成员 0.83698，不是 0.8413；问“Tversky 权重、water-weighted 怎么来的”论文没有答案。这是最直接的复现性缺口。
- **最小修复**：在 P1 方法中增加 “v3 checkpoint recipe” 小节：损失公式、α/β、water weight、训练数据、选择规则；明确 `V1_NINE` 与 `V3_SIX` 两条线；把 `ens_v1_nine=0.83698` 与 `ens_v3_all=0.84137` 的对比放进表；或者干脆统一用 v1 九成员，不要暗换模型。

---

### M2 P1 的验证集被用于 early stopping、checkpoint 选择、ensemble 成员选择、阈值选择，官方要求的“independent samples”没有成立

- **问题**：空间块划分本身没有标签泄漏，但 261 个验证 patch 同时承担 early stopping、best checkpoint、v3 成员选择、ensemble 组合搜索、阈值选择；这不是独立测试集。
- **证据**：
  - `code/01_p1_train.py:267-275`：每 epoch 在验证集算 `viou`，`if viou>best: torch.save(...)`；`bad>=10` early stop。
  - `code/members.py:4-13`：`V3_SIX selected on 0.5*aggregate IoU + 0.5*mean per-image IoU`，同一 261 val。
  - `code/14b_ensemble_v3.py:4-12`：`Nothing is retrained here`，在 same 261 val 上搜索 17 成员组合。
  - `paper/main.tex:343`：作者自己写 “Every operating point was chosen and scored on the same 261 patches, so a nested split would lower all three numbers together”。
  - `paper/main.tex:187`：`p1_split_balance.json` 的 `zero_share_val=7.66%` vs `zero_share_train=1.08%`，验证集明显更偏向全干 patch，KS p=0.0505 处于边缘。
- **为什么会被评委抓**：评委看到 L343 的“same 261 patches”就会说“那 0.8413/0.8438 不是 test metric”。官方 P1 又明确写 “using independent samples”；这句话会被当成作者自己承认没有独立样本。
- **最小修复**：做三层划分：train / validation / test（按空间块）；所有 checkpoint、ensemble、阈值只在 validation 选，test 只评一次；或者至少留出第三个 block 作为 locked test，报告一次最终数字，不再回头调。若做不到，就把所有数字改称 “validation-selected”，不要写 “independent”。

---

### M3 “gain comes from ensemble, not architecture” 不成立：architecture spread 和 seed SD 都大于 0.42 点增益

- **问题**：`PoneEnsGain=0.42` 个百分点，但九 v1 的 aggregate IoU range 是 **2.24 个百分点**，三架构均值极差 **0.81 个百分点**；六 v3 的 range 是 **4.11 个百分点**，两组均值差 **0.77 个百分点**。ensemble gain 小于 seed SD（0.41–0.98）和 architecture spread，不能支持“architecture 不重要”。
- **证据**：
  - `paper/numbers.tex:83` `PoneEnsGain=0.42`；`:307-308` `PoneArchRange=0.0411`、`PoneArchMeanGap=0.0077`。
  - 九 v1 由 `p1_metrics_*` 复算：max 0.831236，min 0.808875，range **0.02236**；三组均值 0.82655/0.82682/0.81870，极差 **0.00812**。
  - 六 v3：`ens_all_good=0.8413477`，`ens_everything=0.8423362`，`ens_v1_nine=0.836980`；`p1_ensemble_repro.json` 重跑 0.842881 vs submitted 0.841348，差 **+0.00153**（约为 0.42 点增益的 36%）。
  - `p1_ensemble_v3.json` 的 17 成员 `ens_v3_all=0.8413657`，与六成员差 **0.000018**，没有实质增益。
- **为什么会被评委抓**：摘要把 0.0411 和 0.0077 摆在自己旁边，0.0411 是 0.42 的 10 倍；任何一个懂 IoU 的评委都会问“architecture spread 比 ensemble gain 大一个数量级，你怎么能说 gain 来自 ensemble？”重跑 0.8429 也说明 0.8413 在 seed/checkpoint 噪声内。
- **最小修复**：把“gain comes from ensemble, not architecture”删掉，改成“the six-member ensemble improves aggregate IoU by 0.42 points over the best single checkpoint, which is smaller than the seed SD (0.41–0.98) and the architecture spread (0.81–4.11 points); the gain is therefore modest and seed-sensitive.” 同时报告 paired per-patch bootstrap CI，而不是只报点估计。

---

### M4 表 1 是 v1 三 seed 均值，表 2 是 v3 六成员；两套模型谱系混用，0.8371 在表 1 里根本不存在

- **问题**：`tab_p1.tex` 的 Early/Dual 融合是 v1 三 seed 均值（Early 0.8265、Dual cross 0.8187），`tab_p1_ens.tex` 的 Best single 0.8371 是 `dual_cross_s2027_v3`；表 1 的最大值是 0.8268，表 2 却写 0.8371，读者无法从表 1 找到这个“best single”。
- **证据**：
  - `tables/tab_p1.tex:10-14`：Early 0.8265±0.0047，Dual concat 0.8268±0.0041，Dual cross 0.8187±0.0098。
  - `results/p1_ensemble.json`：`dual_cross_s2027_v3=0.8371037`；六 v3 的 dual_cross 均值 0.82151、SD 0.02224，不是表 1 的 0.8187±0.0098。
  - `tables/tab_p1_ens.tex:11`：Best single 0.8371。
  - `paper/main.tex:775-777`：附录却把 `p1_metrics_early7_s2028_v3` 的 0.8272 写成 “P1 best single-model aggregate IoU (adopted objective)”，与 0.8371 冲突；若按 0.8272，gain 应是 **1.41 点**，不是 0.42 点。
- **为什么会被评委抓**：评委会问“你到底用哪个模型作为 best single？表 1 的 dual_cross 是 0.8187，表 2 的 best single 是 0.8371，附录又说是 0.8272。” 三个数字三套口径，表 1/表 2 不能互相解释。
- **最小修复**：把表 1 明确标成 “v1 architecture comparison”，表 2 标成 “v3 ensemble members”；增加 v3 三成员均值/SD 行（early7 0.8292±0.0021，dual_cross 0.8215±0.0222）；删除附录 0.8272 或改成 “best v3 early7 checkpoint for reference”，不要称 best single。

---

### M5 P1 的 `PoneCrossBrier=0.0227` 与 TTA 段用的是单模型数字，不是六成员 ensemble

- **问题**：L360 写 “The ensemble mean has a Brier score of \PoneCrossBrier{}” = 0.0227，但六成员 ensemble 的 Brier 是 **0.0186**；0.0227 是 v1 dual_cross 三个种子的平均 Brier。L351 的 TTA 数字也是 early7_s2026 单模型，不是 ensemble。
- **证据**：
  - `paper/numbers.tex:60` `\PoneCrossBrier=0.0227`；`:78` `\PoneEnsAllBrier=0.0186`。
  - `p1_metrics_dual_cross_s2026/27/28` 的 Brier 0.02028/0.02514/0.02279，均值 **0.02274**。
  - `results/p1_tta.json`：`ens_tta` agg 0.838557、Brier **0.025823**；`early7_s2026` 单模型 0.82664→0.83235、Brier 0.02152→0.02665。论文 L351 写 0.8266→0.8323、0.0215→0.0258，正好是 early7_s2026 单模型。
- **为什么会被评委抓**：同一页出现 `PoneEnsAllBrier=0.0186` 和 `PoneCrossBrier=0.0227`，都叫 ensemble mean；评委会问“到底是哪一个？” TTA 段如果被当成 ensemble 的 TTA，Brier 变差 0.0072，结论会反转。
- **最小修复**：把 L360 改为 “the six-member ensemble has Brier 0.0186; the v1 dual_cross single-model mean is 0.0227, shown only as a diagnostic”；L351 明确写 “single-model TTA (early7_s2026)”，或者补六成员 ensemble TTA 的数字（`ens_tta` 0.8386/0.0258），不要混用。

---

### M6 P1 土地覆盖分析与误差归因用了不同模型总体；L326 的 “31.5 vs 5.77, three times” 不成立

- **问题**：`p1_landcover.json` 是 **9 个 v1 checkpoint** 的均值；`p1_attrib.json` 是 **6 个 v3 成员**。L326 的 `\PoneLcWaterComm=31.5` 来自 `p1_attrib.total.commission_pct=31.47`（gross commission），而 landcover 表里 water 的 `area_bias_pct=20.52`、vegetation=5.77；31.5/5.77≈5.46×，20.52/5.77≈3.56×，都不是 “three times”。
- **证据**：`code/23_landcover.py` 的 `GOOD` 为 9 个 v1；`results/p1_landcover.json` `members=9`、water `area_bias_pct=20.52`、vegetation `5.77`；`results/p1_attrib.json` `total.commission_pct=31.47`；`paper/main.tex:326`。
- **为什么会被评委抓**：评委把 landcover 表的 20.52% 与正文 31.5% 对上，发现不是同一个量；再算 31.5/5.77 不是三倍。更深层是“land cover 对 FP/FN 的影响”用的是 v1，主模型是 v3，结论不能直接拼。
- **最小修复**：用六 v3 成员重算 `p1_landcover`；正文改用 `20.52%`，并写 “about 3.6× the vegetation figure (5.77%)”；如果坚持用 31.47%，就明确写 “gross commission 31.5% of predicted water, not net over-prediction”，并解释它与 landcover 的 20.52% 是不同分母。

---

### M7 P1 的 wMAPE/MdAPE 方向写反：ensemble 0.0794 比 best single 0.0791 更差

- **问题**：L349 说 “ensemble beats the best single model (\PoneWMAPESingle{})”，但 `\PoneWMAPE=0.0794` 大于 `\PoneWMAPESingle=0.0791`；MdAPE 0.1341 也高于 best single 的 0.1280。ensemble 在面积指标上不是最佳。
- **证据**：`results/p1_area_metrics.json`：`dual_cross_s2027_v3.wmape=0.0791077`、`ens_hard_t0.50.wmape=0.0793867`；`paper/numbers.tex:114-117`；`paper/main.tex:349`。
- **为什么会被评委抓**：两个小数并排，0.0794 > 0.0791 是小学算术；评委只要看这句就会标记“结论与数据反向”。
- **最小修复**：改成 “ensemble is within 0.0003 wMAPE of the best single checkpoint (0.0794 vs 0.0791), not better; it is retained for its lower Brier score and spatial stability, not for area accuracy.” 如果不想承认，就删掉这句。

---

### M8 P2 代价矩阵公式与代码/JSON 的 `a/k` 定义、条件权重不一致

- **问题**：论文 L383-388 定义 `a=reference grade`、`k=predicted grade`，写 `C(a,k)=w_under(a)|a-k|²`，没有 `if a<k` 条件；代码 `03_p2_grading.py:75-83` 定义 `a=assigned/predicted`、`k=reference/true`，且 `C[a,k]=d*d*(w_under[k] if a<k else 1.0)`。两者在中间等级会给出不同数值，例如 `ref=2,pred=3`：论文 `1.5×1=1.5`，代码 `1×1=1.0`。
- **证据**：`paper/main.tex:383-388`；`code/03_p2_grading.py:75-83`；`results/p2_grading.json` `cost_matrix=[[0,1,6,36],[1,0,1.5,16],[4,1,0,4],[9,4,1,0]]`；`C[0,3]=36`、`C[3,0]=9` 与论文的 “36 vs 9” 一致，但中间单元格不一致。
- **为什么会被评委抓**：评委按论文公式算 `C(2,3)` 得 1.5，按 JSON 矩阵得 1.0；再发现矩阵行是 assigned、列是 reference，与正文的 `a=reference` 相反。代价矩阵是 DP 分级的目标函数，公式错了，整套阈值就不可复现。
- **最小修复**：与代码对齐，写成：

> Let `a` be the assigned (predicted) grade and `k` the reference grade. Define  
> `C(a,k)=(a-k)^2 [ w(k) · 1{a<k} + 1{a≥k} ]`, with `w=(0,1,1.5,4)` indexed by reference grade `k`.  
> Rows are assigned grades, columns reference grades; `C(0,3)=3²×4=36`, `C(3,0)=3²×1=9`.

  若保留 `a=reference`，则写 `C(a,k)=(a-k)^2 [w(a)·1{k<a}+1{k≥a}]` 并把 JSON 矩阵转置；二选一，不能混。

---

### M9 P2 的 λ 数字与 JSON 不一致；默认脚本 tags 是 v1，JSON 是 v3，复现命令跑不出论文结果

- **问题**：论文 L380 写 λ=1 时 validation IoU **0.583**、λ=0 时 **0.604**；`p2_grading.json` 的 `lambda_grid` 是 λ=0 **0.63618**、λ=1 **0.61344**。两套数都差约 2.3 点，但绝对水平差 3.0 点，不能同时成立。`03_p2_grading.py:123` 默认 tags 是三个 v1 dual_cross，JSON tags 是六个 v3，按默认命令复现不出论文结果。
- **证据**：`paper/main.tex:380`；`results/p2_grading.json` `lambda_grid`；`code/03_p2_grading.py:123`；`p2_grading.json` `tags`。
- **为什么会被评委抓**：评委按论文命令跑 `python 03_p2_grading.py`，得到的是 v1 三成员结果，不是文章里的六 v3；再对 λ 数字，0.583 与 0.613 对不上。复现性直接失败。
- **最小修复**：把 L380 改成 JSON 的实际值（λ=1 **0.6134** vs λ=0 **0.6362**），或重跑脚本生成与论文一致的新 JSON；把 `--tags` 默认值改成六个 v3 成员并写进附录命令；确保 `lambda_grid` 与正文同源。

---

### M10 P2 reference grade 是同一 score 的分位数伪标签，论文虽承认但埋得太深；代码与正文的采样口径还不一致

- **问题**：reference grade 由 `S_ref=p(0.4+0.6T)` 自身的 50/75/90 分位数构造，是自洽伪标签；论文 L399 有一句 “self-consistent construction, not an independent validation”，但摘要/P2 开头仍把它当 “reference grades”，没有在标题、摘要、表注中提示。代码 L166 用 `S_ref>=0.5` 取候选，论文 L394 写 `p>=0.5`，样本口径不同。
- **证据**：`code/03_p2_grading.py:165-170`；`paper/main.tex:394`；`paper/main.tex:399`。
- **为什么会被评委抓**：评委问“reference grade 的真值从哪来？”答案是用待评估模型自己的分数分位数；这叫循环验证，不是 accuracy。L399 的承认会被视为“作者知道但没改”，比完全不写更伤。
- **最小修复**：全文改称 **“pseudo-reference grades”**；在摘要和 P2 第一段就写 “no independent grade labels exist; the following partition is an internal consistency analysis, not validation”；补充至少 20–30 个 patch 的人工分级或外部标签做 sanity check；代码和正文统一用 `S_ref>=0.5` 或 `p>=0.5`，并说明 `S_ref` 与 `p` 的关系。

---

### M11 P2 的 Monte Carlo 只有 100 次，extreme 类的 CV=1.048、p05=0、P(disappear)=0.30，尾部估计不稳且没有 MC 标准误

- **问题**：`p2_grading.json` `mc=100`；extreme 的 `mean=14.60`、`std=15.31`、`CV=1.048`、`p05=0`、`p_disappear=0.30`。100 次抽样下，P(disappear)=0.30 的二项标准误约 0.046，95% CI 约 ±0.09；p05/p95 更不稳。论文把这些当成确定性结论，没有给 MC 误差。
- **证据**：`results/p2_grading.json` `mc=100`、`area_mc`；`code/03_p2_grading.py:183-205`。
- **为什么会被评委抓**：评委会问“0.30 的消失概率，100 次里就是 30 次，误差多大？”论文没有标准误；extreme 的 CV 超过 1，均值本身没有意义，评委可据此否定“extremely strong 15.77 km²”的稳定性。
- **最小修复**：至少 10,000 次 MC，或报告 100 次的二项/MC 标准误与 95% CI；对 extreme 只报区间和 P(disappear)，不报单点 15.77；说明 `p_disappear=(a<0.01)` 是“面积小于 0.01 km²”的离散事件，不是连续概率。

---

### M12 P2 四级 share 的分母在正文和脚本之间切换：4.41+2.14+1.31+1.16=9.02%，不是 100%

- **问题**：论文 L397 用 footprint 1,355.5 km² 做分母，四级 share 为 4.41/2.14/1.31/1.16%，合计 **9.02%**；剩余 90.98% 是 `none`，但正文/表没有 `none` 行。`31_couple_table.py` 用 flood-area 分母，得到 48.65/24.32/14.36/12.67%，合计 100%。两套 share 都合理，但正文没有说明切换。
- **证据**：`paper/main.tex:397`；`paper/numbers.tex:154-160`；`results/p2_grading.json` `area_km2`；`31_couple_table.py` 的 grade shares。
- **为什么会被评委抓**：评委把四个百分数相加得 9.02%，会问“剩下 91% 是什么？为什么四级不到 100%？”如果按 flood-area 读，又会问“为什么 general 是 48.65%，与正文 4.41% 差 11 倍？”这是典型的“口径未标”。
- **最小修复**：`tab_p2.tex` 增加 `none` 行，并给两列：`share of footprint`（none 90.97, general 4.41, rel 2.14, strong 1.31, ext 1.16）与 `share of inundated area`（none 0, 48.65, 24.32, 14.36, 12.67）；表注明确 “the first sums to 100% over the footprint, the second over the 122.43 km² inundated area”。摘要只用其中一套并写明。

---

### M13 附录 `12_ledger.py` 的旧台账与当前 JSON 不一致，claim table 会带旧数字

- **问题**：`code/12_ledger.py` 仍写 `p2_general=56.43`、`p2_relatively=28.21`、`p2_strong=16.66`、`p2_extreme=14.69`、`p2_cv_extreme=0.860`、`p2_disappear=0.16`、`p1_wmape=0.0793`、`p1_mdape=0.1222`、`p1_cal_err=63.4`、`p1_hyst_err=2.00`，与 `p2_grading.json`（59.82/29.06/17.77/15.77/1.048/0.30）和 `p1_area_metrics.json`（0.0794/0.1341）不一致。
- **证据**：`code/12_ledger.py` 对应键；`results/p2_grading.json`；`results/p1_area_metrics.json`；`results/p1_area_estimator.json`。
- **为什么会被评委抓**：如果附录 claim table 由 `12_ledger.py` 生成，评委会看到 P2 面积和 P1 误差与正文差 3–5 km²、CV 0.86 vs 1.048、disappear 0.16 vs 0.30；这是可直接对表的硬冲突。
- **最小修复**：重跑 `12_ledger.py` 从当前 JSON 生成；或者删除旧台账，改用 `results/numbers_check.json` 作为唯一数据源；在附录标注 “all numbers generated at commit X from results/*.json”。

---

## Minor

- **P1 split balance 的 p 值写法**：`p1_split_balance.json` `ks_p=0.0504588`，正文 L187 写 `p=0.051`；应为 `0.0505`。更重要的是 `zero_share_val=7.66%` vs train `1.08%`，验证集全干 patch 比例高 7 倍，说明验证集更难；只写 KS p=0.05 不够，建议在表注写 “validation has 7.66% all-dry patches vs 1.08% in training, so it is intentionally harder.”
- **P1 `tab_p1.tex` 的 `Bias` 列没有单位**：+0.5287 是 **+52.87%**，不是 +0.53%；`tab_p1_buckets` 的 3.137/17.432 也是比例（313.7%/1743.2%），表头只写 `area err`。建议全表统一用 `%` 或明确 “fraction”。
- **P1 `PoneAdaptGain=0.05` 的实际含义**：0.05 thousandths of a point ≈ 0.005 个百分点（0.000054 IoU），不是有意义的改进；L343 应写 “statistically indistinguishable from the global rule”，不要把它当作 adaptive 方法有效的证据。
- **P1 `PoneCalErr=24.6` / `PoneHardBestErr=13.1` 的中位数方向**：校准把 median 从 13.1% 提高到 24.6%（变差），论文 L345 只强调 mean 降低；应明确 “calibration reduces mean but worsens median”，并说明这是小数 patch 的尾部权衡。
- **P1 `PoneHardBestPninety=381` 与 `PoneCalPninety=117`**：p90 从 381% 降到 117%，这是真实改进；但 mean 7,781%→4,293% 仍然巨大，说明分布长尾，建议同时给 p95/p99 和面积加权指标。
- **P1 `tab_p1_buckets` 与主模型不一致**：caption 写 “cross-attention model, seed 2026”（v1, agg 0.8285），不是六成员 ensemble；v3 seed2026 的 <1% IoU 只有 0.1265，不是 0.1670。至少把 caption 改为 “v1 cross-attention seed 2026 diagnostic, not the submitted ensemble”，否则评委会以为这是主模型的分层结果。
- **P1 `PoneCrossIoU=0.8187` / `PoneCrossIoUSd=0.0098`**：这是 v1 dual_cross 三 seed 的统计，不是 ensemble 的 v3 六成员（v3 dual_cross 均值 0.8215，SD 0.0222）；与 M4 同源，表 1 和表 2 的口径要统一。
- **P2 `PtwoExtQshare=0.24` vs `PtwoExtShare=1.16`**：0.24% 是 quantile reference 的 extreme share，1.16% 是 cost-optimal 的 extreme share；两者差 4.8 倍，论文 L399 有承认，但建议在摘要中也写 “quantile rule gives 0.24%, cost-optimal gives 1.16%”，否则评委会误以为 extreme 级稳定在 1.16%。
- **P2 `PtwoFootprint=1355.5` 与 P3 3251.7 的口径**：L397 已明确 “deliberately not 3,251.70 of Problem 3”，这是好的；但 P2 只覆盖 261 个验证 patch（约 41.7% 的 P3 面积），读者会问“剩余 58% 的区域分级在哪里”。建议在表注写 “P2 is validated on the 261 held-out patches only; full-scene inference is a separate task”，不要把 1,355.5 km² 与 P3 的 3,251.7 km² 并列在同一段而不解释。
- **P2 `PtwoGenShare` 等四个 share**：见 M12；如果只想保留一套，建议用 “share of total study region” 做正文，因为题面问的是 proportion of total area；同时给 none 90.97%，避免“四级 share 只有 9%”。

---

## P1/P2 距一等奖最缺的 3 件事

1. **一个冻结的独立测试协议**  
   现在所有 checkpoint、v3 成员、ensemble 组合、阈值都在同一 261 patch 上选；必须按空间块留出第三个 locked test，先固定模型/阈值/ensemble，再只评一次。否则 0.8413、0.8438 都只是 validation-selected，评委有理由把 P1 的核心结论降级。

2. **P2 真正做一次“多源融合 + 模型改进”**  
   不是把 P1 的 probability map 乘一个 score 再做 DP。需要以 P1 的失败样本（小面积、低水位、SAR 饱和、光学缺失）为对象，做一个新的融合/重训模型，报告 before/after 的 aggregate IoU、mean per-patch IoU、面积偏差和 FP/FN；然后再分级。否则 P2 第一问在题面上是空的。

3. **全篇一套可核对的数字真源**  
   先修 C2 的 100× 面积误差、C3 的 nine/six、M4 的 v1/v3 混用、M9 的 λ 与 tags、M13 的旧台账；再把所有 `numbers.tex` 宏改成从当前 `results/*.json` 自动生成，并在附录给出 `sha256`/生成命令。现在论文里同一个“mean area error”有 1.97、197.17、42.37、4,237 四种读法，评委只需抽查一处就会失去信任。
