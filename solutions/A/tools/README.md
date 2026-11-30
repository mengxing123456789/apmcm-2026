# tools/

只有一个文件：`numbers_check.py`。

`code/verify_numbers.py` 是薄适配器，它用 `HERE.parent / "tools" / "numbers_check.py"` 找到本文件，再把 `../paper` 作为参数传进去。`check_reproduction.py` 调用 `code/verify_numbers.py`，所以**这个目录不能少**：

- 缺 `tools/numbers_check.py` → `check_reproduction.py` 打印空的 `numbers:`，`verdict: FAIL`；
- 论文数字本身没有问题，缺的是核对器。

`numbers_check.py` 读 `results/number_ledger.json`（118 条），展开 `main.tex` 的 `\input`，把每个宏的期望值与论文渲染值比对；它不依赖数据或权重。
