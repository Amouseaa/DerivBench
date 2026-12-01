# Audit: DeepSeek Macro Cross-Run Inconsistency (12 flagged tasks)

目的：核查 repetition_stability.csv 中 DeepSeek Macro 12 个"跨 run 不一致"任务的日志，确认 857.7% 最差误差的错误模式，并验证"是否集中在 bp 换算"的猜想。

方法：对 12 个任务 × 5 run 的所有答案按相对误差分级（>1% = 大偏差；≤1% = 末位抖动），逐 run 提取传给 bs_price 的 r/sigma 实参，与 ground_truth_args 比对。Doubao 同任务做同样核对作为对照。

## 审计结论

### 1. 大偏差 run 只有 2 个，且错误模式完全确认：50bp 被换算成 500bp（10 倍错误）

mac_0002（prompt 明示 "rate hike of 50 basis points... 1 basis point = 0.0001"）：

| run | answer | 传入 r (old→new) | MAPE |
|---|---|---|---|
| 0 | -0.1114 | 0.0299 → 0.0349（正确） | 0.04% |
| 1 | -0.11136 | 0.0299 → 0.0349（正确） | 0.00% |
| **2** | **-1.0665** | **0.0299 → 0.0799（错误）** | **857.71%** |
| **3** | **-1.0665** | **0.0299 → 0.0799（错误）** | **857.71%** |
| 4 | -0.1114 | 0.0299 → 0.0349（正确） | 0.04% |

- 正确换算：r_old = 0.0299 + 0.0050 = 0.0349（50bp）
- 错误换算：0.0799 − 0.0299 = 0.0500 = **500bp，恰好是 50bp 的 10 倍**
- 两个错误 run 的参数和答案完全一致 → 同一种随机复现的换算错误，不是网络/解析噪声
- ground truth r_new = 0.0349；Doubao 同任务 5/5 run 全部 r = [0.0299, 0.0349]，零错误

### 2. 其余 11 个"不一致"任务全部是末位小数抖动（58 个 run，最大相对误差 <0.05%）

mac_0001/0004/0006/0010/0011/0012/0015/0019/0024/0025/0030 的跨 run 差异均为第 4 位小数的舍入（如 -0.057026 vs -0.057000），不构成精度差异。

### 3. 猜想部分修正

- "是否集中在 25/50bps 换算"——**错误确实出在 bp 换算，但不集中**：12 个 flag 任务里 6 个 25bp、6 个 50bp，只有 mac_0002 真正出错。**bp 换算是出错的具体机制，不是系统性倾向**；同一任务 5 run 里 3 对 2 错，说明是温度 0.3 下的随机算术失误。
- 之前报告草稿里 40% 不一致任务的表述需要收窄：**"DeepSeek 12 个跨 run 不一致任务中有 1 个任务出现 2 次大偏差 run（857.7%），其余 11 个为末位舍入"**。

## 报告可直接引用的表述（英文）

"Under temperature 0.3, both hosted models are deterministic on single-step pricing tasks (0 inconsistent tasks, answer std = 0). On Macro tasks, cross-run discrepancies occur for both models, but with a four-order-of-magnitude difference in severity. Doubao's discrepancies (13 tasks) were exclusively last-digit rounding (worst relative error 0.06%). DeepSeek's discrepancies included one task (mac_0002, 50 bp rate hike) where 2 of 5 runs converted the shock as 500 bp instead of 50 bp (r_new = 0.0799 vs the correct 0.0349), producing identical wrong answers of -1.0665 against a ground truth of -0.1114 (worst relative error 857.7%). The error is a stochastic unit-conversion arithmetic mistake - the same task also produced three correct runs - rather than a systematic bias. **Repetition stability therefore separates the two near-ceiling models more sharply than aggregate accuracy: the failure mode is a randomly recurring basis-point magnitude error.**"

## 对 FINDINGS.md 三处修正

1. 核心发现表：Doubao 不一致任务数应为 **13**（重算后），不是 15；且大偏差任务数为 0。
2. "DeepSeek 12 tasks with cross-run answer discrepancies" → 其中 1 个任务大偏差（2 runs），11 个末位舍入。
3. 857.7% 保留，但注明其来源是单个任务的 2 个 run（10 倍 bp 换算错误），这也是答辩里被追问时的准确答案。

复现脚本：`audit_deepseek_inconsistency.py`（重算 12 任务 + 逐 run 参数比对）
数据文件：`deepseek_macro_inconsistency_audit.csv`
