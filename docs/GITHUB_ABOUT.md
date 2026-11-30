# GitHub 发布：About / Topics / Releases / Packages

这份文件只给**上传仓库时**用；内容可以直接复制到 GitHub 网页。

## About（右侧栏，350 字符以内）

推荐英文（可同时放中文在 README 首段）：

> Reproducible APMCM 2026 Problem A: 40-page paper, 61 scripts, 118 checked numbers, 17 tables, 13 figures; plus the skills, pitfalls, past problems and award papers behind it. Data and weights are external; the reproduction kit is self-contained.

中文备选：

> 2026 亚太杯 A 题的可复现工作仓库：40 页论文、61 个脚本、118 条可核验数字、17 张表、13 张图；以及背后的技能、82 条坑位、历年题面与优秀论文。数据/权重外置，复现包自包含。

**Website** 留空或填仓库地址；不要填本机路径。

## Topics（至少这些）

```text
apmcm
mathematical-modeling
latex
xelatex
remote-sensing
flood-mapping
sentinel-1
reproducibility
python
research-toolkit
```

GitHub CLI：

```bash
gh repo edit <owner>/apmcm-2026 \
  --description "Reproducible APMCM 2026 Problem A: 40-page paper, 61 scripts, 118 checked numbers, 17 tables, 13 figures; skills, pitfalls, past problems and award papers." \
  --add-topic apmcm \
  --add-topic mathematical-modeling \
  --add-topic latex \
  --add-topic xelatex \
  --add-topic remote-sensing \
  --add-topic flood-mapping \
  --add-topic sentinel-1 \
  --add-topic reproducibility \
  --add-topic python \
  --add-topic research-toolkit
```

## Releases

只发一个：`v1.0.0`。资产见 `release/v1.0.0/`；正文用 `release/v1.0.0/RELEASE_NOTES.md`。

```bash
git tag -a v1.0.0 -m "APMCM 2026 Problem A final submission"
git push origin v1.0.0
gh release create v1.0.0 release/v1.0.0/* \
  --title "v1.0.0 · APMCM 2026 Problem A 提交版" \
  --notes-file release/v1.0.0/RELEASE_NOTES.md
```

## Packages

发 GHCR 容器 `apmcm-repro`，不是 PyPI 包。步骤见 `packages/apmcm-repro/README.md`：

```bash
docker build -f packages/apmcm-repro/Dockerfile -t ghcr.io/<owner>/apmcm-repro:2026 .
echo "$GITHUB_TOKEN" | docker login ghcr.io -u <owner> --password-stdin
docker push ghcr.io/<owner>/apmcm-repro:2026
```

推完后在仓库 → Packages 关联该容器。**不要**声称镜像已在本机构建验证；本次只写了 Dockerfile，未执行 `docker build`。

## 建仓库的命令（若还没建）

```bash
cd apmcm-2026
git init -b main
git add .
git commit -m "APMCM 2026: final Problem A, alternate Problem C, skills, audits and reproduction kit"
gh repo create <owner>/apmcm-2026 --public --source=. --remote=origin --push
```

如果仓库已存在：

```bash
git remote add origin git@github.com:<owner>/apmcm-2026.git
git push -u origin main
```

## 上传前最后检查

1. `git status --short` 为空；`git ls-files | wc -l` 约 700+（加入历年题面/论文后会更多）。
2. 没有 `data/`、`work/`、`*.pt`、`*.npy`、`__pycache__`、`_tmp`、`.bak`。
3. 没有 `<workspace>`、`C:\Users\`、`<modex-install>` 这类本机绝对路径；`grep -R` 自查。
4. `cd solutions/A && python check_reproduction.py` → `tables: 17/17`、`numbers: 118/118`、`verdict: PASS`。
5. `release/v1.0.0/SHA256SUMS.txt` 与四个文件一致；`cns.pdf` 是手签版。
