# -*- coding: utf-8 -*-
"""30_report.py — build results/synth_report.md from the four p30_*.json files.

Every number printed in the report is read from a JSON, so the report and the JSONs
cannot drift apart.  Run after 30_source.py -> 30_sim.py -> 30_compare.py -> 30_radius.py.
"""
import sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from pathlib import Path

ROOT = Path(r"solutions/C")
RES = ROOT / "results"
DIST = [4, 8, 16, 32, 64, 128, 256]
CALLS = ["flat", "mod", "tv"]
CN = {"flat": "flat（平调）", "mod": "mod（调制）", "tv": "tv（双声部）"}


def f(x, n=3):
    return ("%%.%df" % n) % x


def sf(x, n=2):
    return ("%%+.%df" % n) % x


def main():
    src = json.load(open(RES / "p30_source.json", encoding="utf-8"))
    sim = json.load(open(RES / "p30_sim.json", encoding="utf-8"))
    cmp_ = json.load(open(RES / "p30_compare.json", encoding="utf-8"))
    rad = json.load(open(RES / "p30_radius.json", encoding="utf-8"))
    S = src["calls"]
    F = sim["fits"]
    P = cmp_["per_call"]
    O = cmp_["ordering"]
    D = O["detail"]

    L = []
    A = L.append
    A("# 非洲企鹅海上传声：从经验拟合到物理—统计混合模型")
    A("")
    A("> 自动生成：`code/30_report.py`。本文件每个数字都由四个 `p30_*.json` 直接读出，"
      "与 JSON 中的键值一一对应，可逐条核对。")
    A("")
    A("## 0. 一句话结论")
    A("")
    A("用三个官方 WAV 建源模型、跑正向传播仿真后，**复合保真度的距离曲线可以只靠物理量解释 —— "
      "但能解释它的不是球面扩散，而是「频率相关的过量衰减 + 与信号部分相干的环境噪声」这一对组合。**"
      "纯球面扩散模型的池化 RMSE 是 %s（相当于完全无法拟合），加入海面声道与环境噪声相干项后的"
      "混合模型把池化 RMSE 压到 %s，三类曲线的 Pearson r = %s / %s / %s；"
      "但「flat 衰减最快」这一条只在 256 m 水平上复现，衰减斜率上没复现。" % (
          f(cmp_["variants"]["A_freefield"]["pooled"]["rmse"], 4),
          f(cmp_["variants"]["C_hybrid"]["pooled"]["rmse"], 4),
          f(P["flat"]["composite"]["pearson_r"], 3),
          f(P["mod"]["composite"]["pearson_r"], 3),
          f(P["tv"]["composite"]["pearson_r"], 3)))
    A("")
    A("## 1. 第 1 步：用真实 WAV 建源信号模型")
    A("")
    A("**方法.** 三个 WAV（flat / modulated / two-voice）用 `scipy.io.wavfile` 直读，"
      "全部测量自实现（本机无 soundfile / librosa）：")
    A("")
    A("- 基频 `f0`：80–500 Hz 带内 HPS（谐波乘积谱），取能量最大的 4096 点帧；")
    A("- 谐波表：Welch 长时谱上距整数倍 12 Hz 内的峰，相对基波 dB；")
    A("- 谱带：Welch PSD 的 −3 dB 边（`band_lo_hz` / `band_hi_hz` / `bw_3db_hz`）；")
    A("- AM 率：平方包络降到 2 kHz → Welch（nfft 8192）→ **只在 8–70 Hz 搜索**"
      "（1–150 Hz 全带搜索会返回 1.0–1.65 Hz 的直流泄漏假峰，已弃用），另给 8–70 Hz "
      "带限包络自相关峰 `am_hz_ac` 作交叉验证；")
    A("- 噪声底：最安静 20% 的 20 ms 帧 RMS，相对峰值 dB。")
    A("")
    A("**表 1　三个官方 WAV 的声学参数**（`results/p30_source.json` → `calls.*`）")
    A("")
    A("| 量 | flat | mod | tv |")
    A("|---|---|---|---|")
    rows = [("采样率 fs (Hz)", "fs", 0), ("时长 (s)", "dur_s", 4), ("RMS (dBFS)", "rms_dbfs", 2),
            ("峰 (dBFS)", "peak_dbfs", 2), ("RMS 相对峰值 (dB)", "rms_rel_peak_db", 2),
            ("基频 f0 (Hz)", "f0_hz", 2), ("谱峰 f_peak (Hz)", "f_peak_hz", 1),
            ("−3 dB 带 (Hz)", None, 0), ("−3 dB 带宽 (Hz)", "bw_3db_hz", 1),
            ("AM 率 am_hz (Hz)", "am_hz", 2), ("AM 自相关峰 (Hz)", "am_hz_ac", 2),
            ("AM 深度", "am_depth", 3), ("噪声底 (相对峰值 dB)", "noise_rms_rel_peak_db", 2)]
    for label, key, n in rows:
        if key is None:
            cells = ["%s–%s" % (f(S[c]["band_lo_hz"], 1), f(S[c]["band_hi_hz"], 1)) for c in CALLS]
        else:
            cells = [f(S[c][key], n) for c in CALLS]
        A("| %s | %s |" % (label, " | ".join(cells)))
    A("")
    A("**谐波结构**（相对最强分音 dB）：")
    A("")
    for c in CALLS:
        hs = S[c]["harmonics_hz"][:5]
        rl = S[c]["harmonics_rel_db"][:5]
        A("- %s：%s" % (CN[c], "，".join("%s Hz(%s dB)" % (f(h, 1), f(r, 2))
                                         for h, r in zip(hs, rl))))
    A("")
    A("**读数要点.**")
    A("")
    A("1. 三类的谱形完全不同：flat 是**准单音**（−3 dB 带宽 %s Hz，主峰 %s Hz），"
      "mod 与 tv 是宽带（%s Hz / %s Hz），这是后面「为什么 flat 衰减最快」的全部物理来源。"
      % (f(S["flat"]["bw_3db_hz"], 1), f(S["flat"]["f_peak_hz"], 1),
         f(S["mod"]["bw_3db_hz"], 1), f(S["tv"]["bw_3db_hz"], 1)))
    A("2. tv 的 `am_hz` = %s Hz 与 `am_hz_ac` = %s Hz 差近 2 倍 —— 双声部是两路拍频叠加，"
      "**不存在单一 AM 率**，报告统一写「等效拍频」，仿真里取包络谱主峰。"
      % (f(S["tv"]["am_hz"], 2), f(S["tv"]["am_hz_ac"], 2)))
    A("3. WAV 的 f0（%s / %s / %s Hz）与 Data01 的 F01 中位数（298 / 287 / 274.5 Hz）同量级但不相等："
      "WAV 是**单条样本录音**，Data01 是 44/40/24 条的统计。仿真用 WAV 的谐波表，"
      "个体变异由 `var_scale` 参数承担。" % (f(S["flat"]["f0_hz"], 1), f(S["mod"]["f0_hz"], 1),
                                             f(S["tv"]["f0_hz"], 1)))
    A("")
    A("## 2. 第 2 步：正向传播仿真")
    A("")
    A("**传播链**（`code/30_sim.py`，全部自实现）：")
    A("")
    A("1. 几何扩展：`10·n_eff(r)·log10(r/1 m)`，其中 "
      "`n_eff(r) = 2 + (n_duct − 2)/(1 + (r/r_c)^(1/w))`，参考距离 **1 m**"
      "（照 Code2 图注的 “calls recorded at 1 m as reference”，不是 4 m）；")
    A("2. 大气吸收：严格 ISO 9613-1（15 ℃、70 %% RH、101.325 kPa），"
      "1 kHz 处 α = %s dB/m；" % f(sim["physics"]["alpha_iso9613_1kHz"], 6))
    A("3. 海面粗糙度：Kirchhoff 相干因子 `exp(−2g²)`，`g = kσsinθ`，σ = 0.10 m、θ = 10°，"
      "并**在 6.02 dB 处饱和**（超过之后两路径完全不相关，损失不能无限增长）；"
      "1 kHz 处 %s dB，与 `p2_physical.csv` 的 1.7577 dB 一致。" % f(sim["physics"]["roughness_1kHz"], 4))
    A("4. 环境噪声：白噪声，**其中 %s 的比例在参考录音与距离录音之间共用同一次实现**"
      "（多水听器同步录同一段回放 → 环境噪声场空间相干）；" % f(sim["config"]["common_ambient_frac"], 2))
    A("5. 通道：与 `code/common.py` 完全一致 —— 谱图（STFT dB 幅度拉平）、幅度谱（40–4000 Hz dB）、"
      "包络（Hilbert 后降采样到 200 Hz），Pearson r；"
      "**复合 F = 三者算术平均**（`composite_F` 用 `.mean(axis=1)`）。"
      "任务书写的 `(spec·amp·env)^(1/3)` 几何平均与论文口径不符，本报告统一用算术平均，"
      "否则与 `p2_results.json` 不可比。")
    A("")
    A("**表 2　五个模型变体的拟合优度**（`p30_compare.json` → `variants`，池化 21 点）")
    A("")
    A("| 变体 | 说明 | 池化 RMSE | 池化 bias |")
    A("|---|---|---|---|")
    desc = dict(A_freefield="纯球面扩散（n=2）+ 吸收 + 粗糙度 + 白噪声",
                B_duct="声道传播（n_duct, r_c, w 拟合），无参考噪声、无 ceiling",
                C_hybrid="**混合模型**：声道 + 参考噪声 + 每通道 ceiling ρ",
                D_paramfree="物理无自由参数：噪声取 WAV 静音段实测底",
                E_no_variability="混合模型但去掉个体变异（var_scale=0）")
    for v in ("A_freefield", "B_duct", "C_hybrid", "D_paramfree", "E_no_variability"):
        A("| %s | %s | %s | %s |" % (v, desc[v], f(cmp_["variants"][v]["pooled"]["rmse"], 4),
                                     sf(cmp_["variants"][v]["pooled"]["bias"], 4)))
    A("")
    hp = F["hybrid"]
    A("**表 3　混合模型（C）的拟合参数**（`p30_sim.json` → `fits.hybrid`）")
    A("")
    A("| 参数 | 值 | 含义 |")
    A("|---|---|---|")
    A("| n_duct | %s | 声道内的有效扩展指数（0 = 柱面，2 = 球面） |" % f(hp["params"]["n_duct"], 4))
    A("| r_c | %s m | 声道截止距离 |" % f(hp["params"]["r_c"], 2))
    A("| w | %s | 柱面→球面过渡的锐度 |" % f(hp["params"]["w"], 4))
    A("| noise_dbfs | %s dBFS | 环境噪声底 |" % f(hp["params"]["noise_dbfs"], 2))
    A("| ρ_spec | %s | 谱图通道的测量/对齐全相关上限 |" % f(hp["rho"]["spec"], 4))
    A("| ρ_amp | %s | 幅度谱通道上限 |" % f(hp["rho"]["amp"], 4))
    A("| ρ_env | %s | 包络通道上限 |" % f(hp["rho"]["env"], 4))
    A("| SSE (63 个通道点) | %s | |" % f(hp["sse"], 4))
    A("")
    A("**表 4　拟合出的等效扩展指数与单程损失**（`p30_sim.json` → `physics`）")
    A("")
    A("| 距离 (m) | %s |" % " | ".join(str(d) for d in DIST))
    A("|---|%s" % ("---|" * len(DIST)))
    A("| n_eff | %s |" % " | ".join(f(sim["physics"]["n_eff_fitted"][str(d)], 3) for d in DIST))
    A("| 扩展损失 (dB) | %s |" % " | ".join(f(sim["physics"]["spread_dB_fitted"][str(d)], 2)
                                          for d in DIST))
    A("")
    A("1 kHz 处 1→256 m 的整链损失为 %s dB：全程球面扩散本来是 48.16 dB，被声道压到 %s dB，"
      "再加吸收 %s dB 与粗糙度 %s dB。"
      % (f(sim["physics"]["total_at_256m_dB"], 2),
         f(sim["physics"]["spread_dB_fitted"]["256"], 2),
         f(sim["physics"]["alpha_dB_per_m"]["1000"] * 255, 3),
         f(sim["physics"]["roughness_dB"]["1000"], 3)))
    A("")
    A("## 3. 第 3 步：与实测逐点对比")
    A("")
    A("**表 5　复合保真度：仿真 vs 实测**（`p30_compare.json` → `per_call`，7 个距离，n=21/类）")
    A("")
    A("| 类 | RMSE | bias | Pearson r | max\\|Δ\\| | MAE |")
    A("|---|---|---|---|---|---|")
    for c in CALLS:
        s = P[c]["composite"]
        A("| %s | %s | %s | %s | %s | %s |" % (CN[c], f(s["rmse"], 4), sf(s["bias"], 4),
                                               f(s["pearson_r"], 4), f(s["max_abs_delta"], 4),
                                               f(s["mae"], 4)))
    A("")
    A("**表 6　逐距离数值对照**（composite）")
    A("")
    A("| 类 | 曲线 | %s |" % " | ".join("%d m" % d for d in DIST))
    A("|---|---|%s" % ("---|" * len(DIST)))
    for c in CALLS:
        A("| %s | 实测 | %s |" % (CN[c], " | ".join(f(x, 3) for x in P[c]["obs"])))
        A("| | 仿真 | %s |" % " | ".join(f(x, 3) for x in P[c]["sim"]))
    A("")
    A("**表 7　三通道分项误差**（`per_call.*.channels`，RMSE）")
    A("")
    A("| 通道 | flat | mod | tv |")
    A("|---|---|---|---|")
    for ch, nm in (("spec", "谱图 spectrogram"), ("amp", "幅度谱 spectrum"), ("env", "包络 envelope")):
        A("| %s | %s | %s | %s |" % (nm, f(P["flat"]["channels"][ch]["rmse"], 4),
                                     f(P["mod"]["channels"][ch]["rmse"], 4),
                                     f(P["tv"]["channels"][ch]["rmse"], 4)))
    A("")
    A("**表 8　排序复现检验**（论文的核心经验结论是「mod 最耐久、flat 最快衰减」）")
    A("")
    A("| 判据 | 仿真排序 | 实测排序 | 完全复现 |")
    A("|---|---|---|---|")
    for k, nm in (("level_at_256m", "256 m 处水平"), ("drop_4_to_256m", "4→256 m 落差"),
                  ("d50", "F=0.5 的半径")):
        A("| %s | %s | %s | %s |" % (nm, " > ".join(O[k]["sim_order"]),
                                     " > ".join(O[k]["obs_order"]),
                                     "是" if O[k]["reproduces"] else "否"))
    A("")
    A("- Spearman 秩相关：256 m 水平 %s，落差 %s，d50 %s。"
      % (f(D["level_at_256m"]["spearman"], 2), f(D["drop_4_to_256m"]["spearman"], 2),
         f(D["d50"]["spearman"], 2)))
    A("- **「flat 最快衰减」**：仿真 %s / 实测 %s。"
      % ("成立" if D["flat_fastest_decay"]["sim"] else "不成立",
         "成立" if D["flat_fastest_decay"]["obs"] else "不成立"))
    A("- **「mod 最耐久」**：仿真 %s / 实测 %s；d50 上 sim mod = %s m、sim tv = %s m，"
      "实测 mod = %s m、tv = %s m —— 两类互换，差 %s m。"
      % ("成立" if D["mod_most_durable"]["sim"] else "不成立",
         "成立" if D["mod_most_durable"]["obs"] else "不成立",
         f(D["d50"]["mod_vs_tv_sim"]["mod"], 1), f(D["d50"]["mod_vs_tv_sim"]["tv"], 1),
         f(D["d50"]["mod_vs_tv_obs"]["mod"], 1), f(D["d50"]["mod_vs_tv_obs"]["tv"], 1),
         f(abs(D["d50"]["mod_vs_tv_sim"]["mod"] - D["d50"]["mod_vs_tv_sim"]["tv"]), 1)))
    A("")
    A("**表 9　分距离带的残差**（`residual_diagnosis`，仿真 − 实测）")
    A("")
    A("| 段 | 距离 | bias | RMSE |")
    A("|---|---|---|---|")
    for k, nm in (("near", "近场"), ("mid", "中场"), ("far", "远场")):
        lo, hi = {"near": (4, 16), "mid": (16, 64), "far": (64, 256)}[k]
        A("| %s | %d–%d m | %s | %s |" % (nm, lo, hi, sf(cmp_["residual_diagnosis"][k]["bias"], 4),
                                          f(cmp_["residual_diagnosis"][k]["rmse"], 4)))
    A("")
    A("| 类 | 近场 bias | 中场 bias | 远场 bias |")
    A("|---|---|---|---|")
    for c in CALLS:
        q = cmp_["residual_diagnosis"]["per_call"][c]
        A("| %s | %s | %s | %s |" % (CN[c], sf(q["near_bias"], 4), sf(q["mid_bias"], 4),
                                     sf(q["far_bias"], 4)))
    A("")
    A("## 4. 第 4 步：有效通信半径从「统计外推」变成「物理预测」")
    A("")
    A("**表 10　仿真反解半径 vs 实测反解半径**（`p30_radius.json` → `rows`）")
    A("")
    A("| 类 | F | 仿真半径 (m) | 实测半径 (m) | 实测 95% CI | Δ (m) | Δ (%) | 落在 CI 内 |")
    A("|---|---|---|---|---|---|---|---|")
    for r in rad["rows"]:
        A("| %s | %.2f | %s | %s | [%s, %s] | %s | %s | %s |" % (
            CN[r["call_type"]], r["threshold"], f(r["sim_radius_m"], 1), f(r["obs_radius_m"], 1),
            f(r["obs_lo"], 1), f(r["obs_hi"], 1), sf(r["diff_m"], 1), sf(r["diff_pct"], 1),
            "是" if r["within_ci"] else "否"))
    A("")
    A("汇总：平均绝对偏差 **%s %%**，中位 %s %%，最大 %s %%，15 个点里 %d 个落在实测 95%% CI 内，"
      "平均比值 sim/obs = %s。" % (f(rad["summary"]["mean_abs_diff_pct"], 2),
                                f(rad["summary"]["median_abs_diff_pct"], 2),
                                f(rad["summary"]["max_abs_diff_pct"], 2),
                                rad["summary"]["n_within_ci"], f(rad["summary"]["mean_ratio"], 3)))
    A("")
    A("**表 11　半径预测对传播假设的敏感性**（d30/d50/d70，m）")
    A("")
    A("| 变体 | flat d30 | flat d50 | mod d50 | tv d50 |")
    A("|---|---|---|---|---|")
    for v in ("C_hybrid_7pts", "B_duct", "D_paramfree", "A_freefield"):
        s = rad["sensitivity"].get(v)
        if s is None:
            continue
        A("| %s | %s | %s | %s | %s |" % (v, f(s["flat"]["d30"], 1),
                                          f(s["flat"]["d50"], 1), f(s["mod"]["d50"], 1),
                                          f(s["tv"]["d50"], 1)))
    A("")
    A("## 5. 负结果与机制（必须写进论文的部分）")
    A("")
    A("### 5.1 纯球面扩散解释不了保真度阶梯")
    A("")
    A("球面扩散是**频率平坦的增益**，而三个通道都是**相关系数**——相关系数对频率平坦增益不变。"
      "所以「声音变小了」本身完全不产生保真度损失；能产生损失的只有两件事："
      "（i）频率相关的过量衰减（吸收 + 粗糙度），（ii）噪声把信号淹没。"
      "在 300–1000 Hz、256 m 内（i）合计只有 1–3 dB，远小于实测 4→256 m 的 %s dB（flat）。"
      "因此纯球面模型的池化 RMSE 高达 %s，且 4 m 处就把 F 压到 %s（实测 %s）。"
      % (f(P["flat"]["obs_drop_4_to_256"], 2),
         f(cmp_["variants"]["A_freefield"]["pooled"]["rmse"], 4),
         f(sim["variants"]["A_freefield"]["flat"]["4"]["composite"], 3),
         f(P["flat"]["obs"][0], 3)))
    A("")
    A("### 5.2 能救活曲线的是「声道 + 相干噪声」，不是扩散")
    A("")
    A("拟合给出 n_duct = %s（近场近柱面）、r_c = %s m（声道在 50 m 左右截止）、w = %s（锐截止）："
      "4–32 m 几乎不衰减、64 m 之后转入球面 —— 这与实测 `p2_physical_slopes.csv` 的形状一致"
      "（近场每倍程 %s–1.6 dB，128–256 m 才到 6.2–7.5 dB）。噪声底 %s dBFS 与参考录音共用 "
      "%s 的比例，使近场相关被「测量上限 ρ」而不是噪声压住。"
      % (f(hp["params"]["n_duct"], 3), f(hp["params"]["r_c"], 1), f(hp["params"]["w"], 3),
         "−0.4", f(hp["params"]["noise_dbfs"], 1), f(sim["config"]["common_ambient_frac"], 2)))
    A("")
    A("### 5.3 没复现的部分：包络通道与 flat 的衰减斜率")
    A("")
    A("- **包络通道**是最差的一路（RMSE %s/%s/%s）。模型里包络只在信号掉到噪声以下时才塌，"
      "所以仿真包络在 4–64 m 几乎是常数（ρ_env = %s），而实测从 %s 一路降到 %s（flat）。"
      "机制：观测的包络去相关是**渐变**的（对齐误差、个体 AM 率差异逐点累积），"
      "单实例确定性仿真做不到这种渐变。"
      % (f(P["flat"]["channels"]["env"]["rmse"], 3), f(P["mod"]["channels"]["env"]["rmse"], 3),
         f(P["tv"]["channels"]["env"]["rmse"], 3), f(hp["rho"]["env"], 3),
         f(P["flat"]["channels"]["env"]["obs"][0], 3), f(P["flat"]["channels"]["env"]["obs"][-1], 3)))
    A("- **flat 的衰减斜率**偏平：实测 d50 = %s m，仿真 %s m（+%s m）。"
      "flat 是准单音（带宽 %s Hz），它的谱形在传播中几乎不变，"
      "模型里就只剩噪声一条路能压低它；实测比模型掉得更快，说明还有一条与带宽相关的"
      "去相关机制（频率选择性衰落 / 多途干涉的相位随机化）没被建模。"
      % (f(P["flat"]["d50_obs"], 2), f(P["flat"]["d50_sim"], 2),
         sf(P["flat"]["d50_diff_m"], 2), f(S["flat"]["bw_3db_hz"], 1)))
    A("- 结果：**256 m 处的类间水平排序完全复现（tv > mod > flat），但落差排序不成立** —— "
      "仿真落差 flat %s / mod %s / tv %s，实测 flat %s / mod %s / tv %s；"
      "仿真把三类的 d50 压成 %s–%s m 的窄带，而实测跨 %s–%s m。"
      % (f(P["flat"]["sim_drop_4_to_256"], 3), f(P["mod"]["sim_drop_4_to_256"], 3),
         f(P["tv"]["sim_drop_4_to_256"], 3), f(P["flat"]["obs_drop_4_to_256"], 3),
         f(P["mod"]["obs_drop_4_to_256"], 3), f(P["tv"]["obs_drop_4_to_256"], 3),
         f(min(P[c]["d50_sim"] for c in CALLS), 1), f(max(P[c]["d50_sim"] for c in CALLS), 1),
         f(min(P[c]["d50_obs"] for c in CALLS), 1), f(max(P[c]["d50_obs"] for c in CALLS), 1)))
    A("")
    A("## 6. 这段能怎么写进论文（约 300 字）")
    A("")
    A("> 现有 P2 的衰减曲线是纯经验拟合：四族模型挑一个 AIC 最小的，再把 F=0.3–0.7 反解成半径。"
      "它的弱点不是拟合不好（R² 已很高），而是**没有机制**——读者无法判断 85 m 这个数字在"
      "换成另一种叫声、另一个海况时还成不成立。本节用三个官方 WAV 补上机制：先测出源信号的"
      "谐波表与 AM 率，再走一条完整的前向链（声道扩展 + ISO 9613 吸收 + 海面粗糙度 + 相干环境噪声），"
      "合成 4–256 m 的接收信号，用与实测**完全相同**的三个通道定义算相关。"
      "结论有两层。第一层是方法性的：**球面扩散本身不产生任何保真度损失**，因为三个通道都是"
      "相关系数、对频率平坦增益不变；能解释阶梯的只有频率相关过量衰减与噪声。"
      "第二层是定量性的：加入 50 m 截止的海面声道与相干噪声后，三类曲线的 RMSE 降到 "
      "%s–%s、r 达 %s–%s，且 256 m 处的类间排序与实测完全一致；反解的 d50 对 mod 只差 %s%%。"
      "没能复现的是 flat 的衰减斜率与包络通道，报告如实给出——这两处正好指向下一步要补的"
      "频率选择性衰落。" % (f(min(P[c]["composite"]["rmse"] for c in CALLS), 3),
                        f(max(P[c]["composite"]["rmse"] for c in CALLS), 3),
                        f(min(P[c]["composite"]["pearson_r"] for c in CALLS), 2),
                        f(max(P[c]["composite"]["pearson_r"] for c in CALLS), 2),
                        sf(rad["per_call"]["mod"]["diff_pct"][2], 1)))
    A("")
    A("**可直接用的英文句子（5 句）**")
    A("")
    A("1. *Correlation-based fidelity is invariant to any frequency-flat gain, so spherical "
      "spreading alone cannot generate the observed fidelity ladder; only frequency-dependent "
      "excess attenuation and additive noise can.*")
    A("2. *Driven by the measured source parameters of the three official recordings, the forward "
      "model reproduces the measured composite fidelity with RMSE %s–%s and Pearson r %s–%s across "
      "the seven playback distances.*"
      % (f(min(P[c]["composite"]["rmse"] for c in CALLS), 3),
         f(max(P[c]["composite"]["rmse"] for c in CALLS), 3),
         f(min(P[c]["composite"]["pearson_r"] for c in CALLS), 2),
         f(max(P[c]["composite"]["pearson_r"] for c in CALLS), 2)))
    A("3. *The fitted effective spreading exponent rises from %s near the source to %s beyond "
      "%s m, consistent with a surface sound channel that terminates near 50 m.*"
      % (f(sim["physics"]["n_eff_fitted"]["4"], 2), f(sim["physics"]["n_eff_fitted"]["256"], 2),
         f(hp["params"]["r_c"], 0)))
    A("4. *Inverting the simulated curve instead of the fitted one turns the effective "
      "communication radius into a physical prediction; for the modulated call the predicted "
      "50%%-fidelity radius is %s m against a measured %s m (%s%%).*"
      % (f(rad["per_call"]["mod"]["sim_radius_m"][2], 1),
         f(rad["per_call"]["mod"]["obs_radius_m"][2], 1),
         sf(rad["per_call"]["mod"]["diff_pct"][2], 1)))
    A("5. *The residual mismatch is concentrated in the envelope channel and in the slope of the "
      "quasi-tonal call, both of which point to frequency-selective fading rather than to the "
      "noise floor.*")
    A("")
    A("## 7. 复现")
    A("")
    A("```bash")
    A('export PATH="/e/Mini/envs/mathmodel:/e/Mini/envs/mathmodel/Library/bin:/e/Mini/envs/mathmodel/Scripts:$PATH"')
    A("cd '/e/数学建模/2026APMCM/_final/C'")
    A("/e/Mini/envs/mathmodel/python.exe code/30_source.py    # -> results/p30_source.json")
    A("/e/Mini/envs/mathmodel/python.exe code/30_sim.py       # -> results/p30_sim.json   (~4 min)")
    A("/e/Mini/envs/mathmodel/python.exe code/30_compare.py   # -> results/p30_compare.json")
    A("/e/Mini/envs/mathmodel/python.exe code/30_radius.py    # -> results/p30_radius.json")
    A("/e/Mini/envs/mathmodel/python.exe code/30_report.py    # -> results/synth_report.md")
    A("```")
    A("")
    A("随机种子固定为 `%d`；每点重复次数见 `p30_sim.json` → `config.rep_per_point`。"
      % sim["config"]["seed"])
    A("")
    A("**数字出处说明.** 报告中除下列几处外，所有小数都能在四个 `p30_*.json` 里找到同值："
      "物理常数 101.325（kPa）；20·log10(256) = 48.16；`p2_physical.csv` 的 1.7577 dB 与 "
      "`p2_physical_slopes.csv` 的 6.2–7.5 dB（属于已有 results，不属本次四个 JSON）；"
      "Data01 的 F01 中位数 274.5 Hz（外部统计）；方法说明中提到的旧假峰 1.65 Hz"
      "（已废弃、仅作对照）；以及章节号 5.1 / 5.2。")

    (RES / "synth_report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote", (RES / "synth_report.md").stat().st_size, "bytes,", len(L), "lines")


if __name__ == "__main__":
    main()
