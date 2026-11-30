# Release 说明

GitHub 右侧栏的 **Releases** 建议只发布这一份：`v1.0.0`。发布资产就是四个提交件，不再额外打包，避免“Release 里一份、仓库里另一份”对不上。

## 资产

`release/v1.0.0/`：

- `Aapmcm00000000.pdf`
- `Aapmcm00000000cns.pdf`
- `Aapmcm00000000ai.pdf`
- `Aapmcm00000000fj.zip`
- `SHA256SUMS.txt`
- `RELEASE_NOTES.md`（直接作为 Release 正文）

## 用 GitHub CLI 发布

```bash
git tag -a v1.0.0 -m "APMCM 2026 Problem A final submission"
git push origin v1.0.0
gh release create v1.0.0 release/v1.0.0/* \
  --title "v1.0.0 · APMCM 2026 Problem A 提交版" \
  --notes-file release/v1.0.0/RELEASE_NOTES.md
```

## 用网页发布

1. 仓库 → Releases → Draft a new release；
2. tag 选 `v1.0.0`（或新建）；
3. 标题用 `v1.0.0 · APMCM 2026 Problem A 提交版`；
4. 正文粘贴 `RELEASE_NOTES.md`；
5. 附件拖入 `release/v1.0.0/` 下除 `RELEASE_NOTES.md` 外的 5 个文件（四个提交件 + `SHA256SUMS.txt`）。

## 不要做什么

- 不要把 15 个 checkpoint 或 1 GB 原始数据放进 Release；GitHub 单文件 100 MB 限制会直接拒绝。
- 不要把 `release/` 再复制进 `solutions/A/submit/`；两处只保留一份源，`release/v1.0.0/` 是发布快照。

## 完整仓库 zip

GitHub Release 页面会自动提供 `Source code (zip)`。如果你希望在资产列表里也有一个
带版本号、目录前缀为 `apmcm-2026/` 的完整包，运行：

```powershell
.\release\build_source_zip.ps1
```

它生成 `release/v1.0.0/apmcm-2026-v1.0.0-source.zip`（不提交到 git，作为 Release 资产上传）。
