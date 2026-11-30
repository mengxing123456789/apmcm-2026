# APMCM 2026 A 题论文 PDF 独立审计报告

- 审计对象：`solutions/A\submit\Aapmcm00000000.pdf`
- 文件大小：2,038,969 bytes
- SHA-256：`F9BB2CC483EEDEDF23EC412AAEC356BF17489F4438C363B6627E24A7FBD8704D`
- 文件修改时间：2026-11-29 18:09:08
- 审计时间：2026-11-29 18:37–18:45（UTC+8）
- 工具：PyMuPDF 2.1 / MuPDF 1.28.6，Python 3.11.18
- 只读说明：未修改被审 PDF 及论文源文件。本次新增文件仅为 `review/verify_p1.png`、`review/verify_p2.png`、`review/verify_p3.png` 与本报 `review/verify_paper.md`。

## 0. 结论总表

| # | 检查项 | 结果 | 关键数字 / 证据 |
|---|---|---|---|
| 1 | 页数与页码结构 | **PASS** | 40 页；摘要页/目录页无页码；正文 Page 1–25 of 25；附录 A-1–A-13 |
| 2 | 首页 Summary Sheet 字段 | **PASS** | Team Number=apmcm00000000；Problem Chosen=A；标题与 Keywords 均在 |
| 3 | 第 2 页 Contents、目录单页 | **PASS（附注）** | 首行 `Contents`；13 条一级目录；第 3 页即为正文 Page 1 of 25 |
| 4 | 个人信息 | **PASS** | 5 个指定词各 0 命中；邮箱正则 0 命中 |
| 5 | 中文字符 | **PASS** | CJK 汉字 0；CJK 标点 0；全角字符 0 |
| 6 | 正文 Figure/Table/Equation 数量 | **PASS（统计完成）** | 正文 12 图 / 12 表 / 15 个编号公式 |
| 7 | `\ref` 未解析标记 `??` | **PASS** | 全文 `??` 0 处 |
| 8 | TODO / placeholder / dummy / fabricat | **PASS** | 8 个关键词全部 0 命中 |
| 9 | 第 1、2、3 页目检 | **PASS** | 三页排版正常；文字未越界；无重叠/截断 |
| 10 | PDF 大纲书签 | **PASS** | 59 条，层级 1–2 |
| 11 | 第 2 页内部链接 | **PASS** | 14 条，全部为内部 GOTO 链接 |

统计：**11 项 PASS，0 项 FAIL，0 项 NA，0 项 `??`**。

---

## 1. 页数、页眉与页脚

### 1.1 基本页数

- PDF 物理页数：**40**
- 页面尺寸：全部为 **595.3 × 841.9 pt**（A4），旋转角 0
- 结构拆分：

| 区段 | PDF 物理页 | 打印页码 | 页数 |
|---|---:|---|---:|
| Summary Sheet | 1 | 无 | 1 |
| Contents | 2 | 无 | 1 |
| 正文 | 3–27 | Page 1 of 25 – Page 25 of 25 | 25 |
| 附录 | 28–40 | A-1 – A-13 | 13 |
| 合计 | 1–40 | — | 40 |

### 1.2 页码序列核验

- 正文页码从 `Page 1 of 25` 到 `Page 25 of 25` 连续，无缺号、无重号：
  `[1, 2, 3, …, 23, 24, 25]`，共 25 个。
- 附录页码从 `A-1` 到 `A-13` 连续：
  `[A-1, A-2, …, A-12, A-13]`，共 13 个。
- 摘要页（PDF 第 1 页）与目录页（PDF 第 2 页）：
  - 全文均无 `Page N of 25` 字符串；
  - 页面底部 40 pt 区域内无任何文本；
  - 页面顶部也没有页码。
- **页脚文本：40 页全部为空**（底部 40 pt 无文本块）。页码实际位于页眉右侧，而非页脚。

### 1.3 页眉/页脚样本

| PDF 页 | 首行文本 | 页眉块（含页码） | 页脚文本 |
|---:|---|---|---|
| 1 | `Team # apmcm00000000` | `Team # apmcm00000000` | （空） |
| 2 | `Contents` | `Contents` | （空） |
| 3 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 1 of 25` | （空） |
| 27 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 25 of 25` | （空） |
| 28 | `Team # apmcm00000000` | `Team # apmcm00000000  A-1` | （空） |
| 40 | `Team # apmcm00000000` | `Team # apmcm00000000  A-13` | （空） |

### 1.4 逐页首行/页眉/页脚清单

| PDF 页 | 首行 | 页眉/页码 | 页脚 |
|---:|---|---|---|
| 1 | `Team # apmcm00000000` | `Team # apmcm00000000`（无页码） | （空） |
| 2 | `Contents` | `Contents`（无页码） | （空） |
| 3 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 1 of 25` | （空） |
| 4 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 2 of 25` | （空） |
| 5 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 3 of 25` | （空） |
| 6 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 4 of 25` | （空） |
| 7 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 5 of 25` | （空） |
| 8 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 6 of 25` | （空） |
| 9 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 7 of 25` | （空） |
| 10 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 8 of 25` | （空） |
| 11 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 9 of 25` | （空） |
| 12 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 10 of 25` | （空） |
| 13 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 11 of 25` | （空） |
| 14 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 12 of 25` | （空） |
| 15 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 13 of 25` | （空） |
| 16 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 14 of 25` | （空） |
| 17 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 15 of 25` | （空） |
| 18 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 16 of 25` | （空） |
| 19 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 17 of 25` | （空） |
| 20 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 18 of 25` | （空） |
| 21 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 19 of 25` | （空） |
| 22 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 20 of 25` | （空） |
| 23 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 21 of 25` | （空） |
| 24 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 22 of 25` | （空） |
| 25 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 23 of 25` | （空） |
| 26 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 24 of 25` | （空） |
| 27 | `Team # apmcm00000000` | `Team # apmcm00000000  Page 25 of 25` | （空） |
| 28 | `Team # apmcm00000000` | `Team # apmcm00000000  A-1` | （空） |
| 29 | `Team # apmcm00000000` | `Team # apmcm00000000  A-2` | （空） |
| 30 | `Team # apmcm00000000` | `Team # apmcm00000000  A-3` | （空） |
| 31 | `Team # apmcm00000000` | `Team # apmcm00000000  A-4` | （空） |
| 32 | `Team # apmcm00000000` | `Team # apmcm00000000  A-5` | （空） |
| 33 | `Team # apmcm00000000` | `Team # apmcm00000000  A-6` | （空） |
| 34 | `Team # apmcm00000000` | `Team # apmcm00000000  A-7` | （空） |
| 35 | `Team # apmcm00000000` | `Team # apmcm00000000  A-8` | （空） |
| 36 | `Team # apmcm00000000` | `Team # apmcm00000000  A-9` | （空） |
| 37 | `Team # apmcm00000000` | `Team # apmcm00000000  A-10` | （空） |
| 38 | `Team # apmcm00000000` | `Team # apmcm00000000  A-11` | （空） |
| 39 | `Team # apmcm00000000` | `Team # apmcm00000000  A-12` | （空） |
| 40 | `Team # apmcm00000000` | `Team # apmcm00000000  A-13` | （空） |

---

## 2. 首页 Summary Sheet 字段

首页（PDF 第 1 页）文本中逐项确认：

| 字段 | 结果 | 证据 |
|---|---|---|
| Team Number | **PASS** | `Team Number:` 后为 `apmcm00000000`；页眉亦为 `Team # apmcm00000000` |
| Problem Chosen | **PASS** | `Problem Chosen:` 后为 `A` |
| 标题 | **PASS** | 页面正文中存在精确字符串 `2026 APMCM summary sheet` |
| Keywords | **PASS** | 存在 `Keywords:` 行：`flood mapping  SAR–optical fusion  cross-attention  uncertainty propagation  ro-bust facility location`（`robust` 因换行断词显示为 `ro-bust`） |

补充事实：

- 首页文字块 40 个，最后文字 bbox 下沿 `y = 761.0`。
- 首页无 `Page N of 25` 字符串，底部 40 pt 无文本，确认无页码。
- 首页未出现作者姓名、学校、邮箱、电话等字段；仅有 Team Number 与 Problem Chosen。

---

## 3. 第 2 页 Contents

- 第 2 页首行：`Contents`，**PASS**。
- 目录为一级目录，共 **13 条**，页码依次为：
  `1, 2, 3, 5, 12, 15, 18, 19, 24, 24, 25, 25, A-1`
- 末条为 `13 Appendix ... A-1`。
- 第 3 页首行页眉为 `Team # apmcm00000000  Page 1 of 25`，即正文第 1 页，目录没有续到第 3 页。**目录本身只有一页，PASS**。
- 附注（事实，非判 FAIL）：第 2 页目录条目之后、同一页下半部还有一节 `How to Read This Paper` 及其两段说明文字（约占页面下半部）。这不影响“目录单页”的判定；若赛规要求第 2 页只允许出现目录内容，则该说明段属于版式偏差，应另行核对规则。

### 3.1 第 2 页链接

- 第 2 页链接总数：**14**
- 链接类型：**14 条全部为 `LINK_GOTO`（kind=4）内部链接**；URI 链接 0，launch 链接 0。
- 构成：
  - 13 条来自目录条目（`section.1` … `section.13`）；
  - 1 条来自 `How to Read This Paper` 中的 `Section 4` 交叉链接（目标同为 `section.4`）。
- 目标页（PyMuPDF 0 基页号）：`2, 3, 4, 6, 13, 16, 19, 20, 25, 26, 27`。
  - 其中 `27` 对应 PDF 第 28 页（附录 A-1），即目录最后一条 Appendix 的目标；
  - 其余目标落在正文 PDF 第 3–27 页；`How to Read This Paper` 的 `section.4` 链接落在 PDF 第 7 页（正文 Page 5）。

### 3.2 大纲书签

- PDF 大纲条数：**59**
- 层级：1–2 级
- 首条：`1 Introduction` → PDF 第 3 页
- 末条：`13.13 Software and Source Code` → PDF 第 35 页

---

## 4. 个人信息与中文字符

### 4.1 指定个人信息词

对 40 页全文（共 98,912 个抽取字符）做不区分大小写检索：

| 检索词 | 命中数 | 前后文 |
|---|---:|---|
| `[Author Name]` | **0** | 无命中，无前后文 |
| `[University]` | **0** | 无命中，无前后文 |
| `[Student ID]` | **0** | 无命中，无前后文 |
| `[Email]` | **0** | 无命中，无前后文 |
| `@qq.com` | **0** | 无命中，无前后文 |
| `QQ`（补充） | **0** | 无命中，无前后文 |

补充检索：

- 邮箱正则 `[\w.+-]+@[\w.-]+\.\w+`：**0 命中**。
- 8 位以上连续数字仅两组：
  - `00000000`：队号；
  - `53765096`：正文/附录中的 built-up area 数值 53,765,096 m²，不是电话或账号。
- PDF 元数据：`author = Team # apmcm00000000`，`title = 2026 APMCM Problem A — Team # apmcm00000000`；无个人姓名、学校、邮箱。
- XMP 元数据：空；注释（annotations）：0；嵌入附件：0；URI 链接中无 `mailto:`。

**结论：个人信息 0 命中，PASS。**

### 4.2 中文字符

| 类别 | 命中数 |
|---|---:|
| CJK 汉字（`\u4e00-\u9fff`、`\u3400-\u4dbf`） | **0** |
| CJK 标点（`\u3000-\u303f`） | **0** |
| 全角字符（`\uff00-\uffef`） | **0** |

全文文本抽取量：98,912 字符。**未出现任何中文字符，PASS。**

---

## 5. 正文 Figure / Table / Equation 数量

统计范围：正文 PDF 第 3–27 页（打印页 Page 1–25 of 25）。

| 对象 | 正文数量 | 编号范围 | 说明 |
|---|---:|---|---|
| Figure（图对象） | **12** | Figure 1–12 | 均有图题；Figure 13 为附录图，正文 Page 2（PDF p4）有交叉引用 |
| Table（表对象） | **12** | Table 1–12 | 均有表题；正文 Page 23–24（PDF p25–26）引用附录 Table 15/16 |
| Equation（编号公式） | **15** | (1)–(15) | 编号连续，无缺号、无重号 |

全文范围（含附录）：

| 对象 | 全文数量 | 编号范围 |
|---|---:|---|
| Figure | **13** | Figure 1–13（Figure 13 在附录 A-2） |
| Table | **23** | Table 1–23（Table 13–23 在附录） |
| Equation | **15** | (1)–(15)（附录无新增编号公式） |

### 5.1 图题分布（正文）

`Figure 1` PDF p5、`Figure 2` PDF p6、`Figure 3` PDF p8、`Figure 4` PDF p9、`Figure 5` PDF p10、`Figure 6` PDF p11、`Figure 7` PDF p14、`Figure 8` PDF p17、`Figure 9` PDF p19、`Figure 10` PDF p19、`Figure 11` PDF p22、`Figure 12` PDF p24。

### 5.2 表题分布（正文）

`Table 1` PDF p7、`Table 2` PDF p9、`Table 3` PDF p11、`Table 4` PDF p12、`Table 5` PDF p12、`Table 6` PDF p15、`Table 7` PDF p16、`Table 8` PDF p18、`Table 9` PDF p22、`Table 10` PDF p23、`Table 11` PDF p24、`Table 12` PDF p25。

### 5.3 公式编号分布

`(1)–(3)` PDF p7；`(4)` PDF p14；`(5)–(8)` PDF p15；`(9)` PDF p17；`(10)–(11)` PDF p21；`(12)–(14)` PDF p22；`(15)` PDF p25。

补充：正文中 `Figure N` 字样出现 24 次（含交叉引用），`Table N` 字样出现 23 次（含对附录 Table 15/16 的引用）；`Equation` 作为英文单词出现 0 次，但存在 15 个编号显示公式。

---

## 6. 交叉引用与占位文本

| 检查项 | 命中数 | 结果 |
|---|---:|---|
| `??`（未解析 `\ref` 的典型渲染） | **0** | PASS |
| `TODO` | **0** | PASS |
| `TBD` | **0** | PASS |
| `placeholder` | **0** | PASS |
| `dummy` | **0** | PASS |
| `fabricat`（含 fabricated/fabrication） | **0** | PASS |
| `lorem` | **0** | PASS |
| `FIXME` | **0** | PASS |
| `XXX` | **0** | PASS |

检索均不区分大小写，覆盖全部 40 页文本。未发现未解析引用或占位文本。

---

## 7. 第 1、2、3 页目检与空白比例

### 7.1 渲染文件

- `review/verify_p1.png`：PDF 第 1 页，144 dpi，1191 × 1684 px
- `review/verify_p2.png`：PDF 第 2 页，144 dpi，1191 × 1684 px
- `review/verify_p3.png`：PDF 第 3 页（正文 Page 1 of 25），144 dpi，1191 × 1684 px

### 7.2 量化结果

“空白比例”按任务给定口径计算为 **每页最后文字 bbox 下沿 y / 842**；同时给出底部空白比例与白色像素占比（RGB 三通道均 ≥245 视为白）。

| 页 | 内容 | 最后文字 y | `y/842` | 底部空白 `(842-y)/842` | 白色像素占比 | 目检结论 |
|---:|---|---:|---:|---:|---:|---|
| 1 | Summary Sheet | 761.0 | **90.38%** | 9.62% | 91.21% | 正常 |
| 2 | Contents | 709.8 | **84.30%** | 15.70% | 96.66% | 正常 |
| 3 | 正文 Page 1 of 25 | 763.4 | **90.67%** | 9.33% | 91.62% | 正常 |

### 7.3 目检结论

- **第 1 页**：Team Number / Problem Chosen 表格、标题 `2026 APMCM summary sheet`、摘要正文、Keywords 均完整落在页边距内；无文字重叠、无截断、无页码；表格与正文分栏正常。
- **第 2 页**：`Contents` 标题、13 条目录条目、页码列对齐正常；目录下方 `How to Read This Paper` 两段说明完整；无重叠、无截断、无页码。页面上方有模板横线（目录标题上方一条、标题下方两条），未压住文字。
- **第 3 页**：页眉 `Team # apmcm00000000  Page 1 of 25` 正常；`I. Introduction` 与 `1.1 Background` 层级正常；正文两端对齐，行距与页边距一致；最后一行在页面底部自然续到下一页，无截断。
- 全 40 页文本块越界检查：**0 个文本块超出页面边界**（x/y 均未越界）。

---

## 8. 链接与书签汇总

| 项目 | 数量 | 说明 |
|---|---:|---|
| PDF 大纲书签 | **59** | 1–2 级；首条 `1 Introduction`，末条 `13.13 Software and Source Code` |
| 第 2 页内部链接 | **14** | 全部 `LINK_GOTO`；13 条目录 + 1 条 `Section 4` 交叉链接 |
| 全文档链接总数 | 80 | 77 条内部 GOTO + 3 条 URI（P27：WorldPop、GHSL×2） |
| 第 2 页 URI / launch 链接 | 0 / 0 | — |

第 2 页 14 条链接的命名目标：
`section.1`、`section.2`、`section.3`、`section.4`、`section.5`、`section.6`、`section.7`、`section.8`、`section.9`、`section.10`、`section.11`、`section.12`、`section.13`、`section.4`（最后一条为 How to Read 中的交叉链接，重复指向 section.4）。

---

## 9. 其他事实

- PDF 版本：1.7；生成器：`LaTeX with hyperref`；生产者：`MiKTeX-dvipdfmx (20250413)`。
- PDF 元数据 `keywords` 字段为空字符串；首页正文中的 `Keywords:` 行存在（见第 2 节），二者不矛盾。
- 页面无注释、无嵌入附件、无 XMP 元数据。
- 抽取全文共 98,912 字符、16,147 个 word token（PyMuPDF `get_text("words")` 计数）。
- 本次审计未修改 PDF 文件；PDF 的 SHA-256 与文件大小见报告开头。

---

## 10. 最终判定

| 判定 | 数量 |
|---|---:|
| PASS | **11** |
| FAIL | **0** |
| NA | **0** |
| `??` | **0** |

**总判定：PASS。**

唯一需要在提交前自行核对规则的点（不构成本次 FAIL）：第 2 页在目录条目下方包含 `How to Read This Paper` 说明段；目录本身为单页、13 条，未续页。如果赛规明确要求第 2 页只能出现目录内容，应把该说明段移到正文或删除；若只要求“目录只有一页”，当前结构满足。
