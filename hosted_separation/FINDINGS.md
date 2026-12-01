# Hosted-Model Separation: Findings and Report Addendum

目的：在近天花板精度上把 DeepSeek-V3 与 Doubao-2.1-lite 拉开区分度。三个零成本判别器（只用现有 k=5 日志，无新 run）。

## 核心发现（可直接写进 final report 的 Discussion）

### 1. 重复运行稳定性是主要分离维度（最重要发现）

Macro 类别上（30 任务 × k=5）：

| 模型 | 跨 run 答案不一致任务数 | 最差单 run 相对误差 |
|---|---|---|
| DeepSeek-V3 | 12/30（40.0%） | **857.7%** |
| Doubao-2.1-lite | 15/30（50.0%） | 0.062% |

- 两个模型在 Macro 上都出现跨 run 不一致（temp=0.3 下采样随机性），但**幅度差四个数量级以上**：DeepSeek 的不一致表现为偶发的方向性错误（如 mac_0002：-1.0665 vs ground truth -0.1114，恰为已知的 2 个 invalid-MAPE run），Doubao 的不一致只是末位小数抖动。
- European/American/Hedging 上两个模型 0 不一致、答案 std=0——完全确定性。
- 报告写法建议："Under temperature 0.3, both hosted models are deterministic on single-step pricing tasks (0 inconsistent tasks, answer std = 0), but on Macro tasks DeepSeek produced 12 tasks with cross-run answer discrepancies including a worst-case relative error of 857.7%, whereas Doubao's discrepancies (15 tasks) were confined to last-digit noise (worst 0.06%). **Repetition stability therefore separates the two near-ceiling models more sharply than aggregate accuracy.**"

### 2. 容差收紧：Macro 参数精确度最先掉

| 容差 | DeepSeek Macro | Doubao Macro |
|---|---|---|
| 0.01（现行） | 98.67% | 100% |
| 1e-3 / 1e-4 | 98.67%（不变） | 100%（不变） |
| **参数 1e-6** | **66.67%** | **66.67%** |

- Final-answer 层面收紧 100 倍容差两个模型都不掉分（因为任务要求 round to 4 decimal places，答案都在容差内）。
- 但把参数比对收紧到 1e-6（浮点级精确匹配）时，**两个模型在 Macro 上都从 ~100% 掉到 66.67%**——说明近天花板精度之下，两个模型传入工具的参数仍有约 1/3 存在末位浮点偏差（如 0.0025 vs 0.00249999…）。这是"容差参数化"作为难度旋钮的实证：DerivBench 可以通过容差设定调节任务难度。
- 报告写法建议："Tolerance tightening acts as a difficulty knob: tightening the parameter-match tolerance from 1e-4 to 1e-6 lowers both hosted models' Macro argument pass rate to 66.67%, revealing sub-precision parameter deviations invisible at the default tolerance."

### 3. Call 行为指纹

| 维度 | DeepSeek | Doubao |
|---|---|---|
| Malformed-call run 占比 | 0%（全类别） | Hedging 1.00%、Macro 0.67% |
| Macro 工具序列变体数 | 1（统一 bs_price\|bs_price） | 2 |
| American 延迟 std | 0.13s | **21.50s**（长尾） |

- DeepSeek 行为指纹完全一致（单一序列、零 malformed）；Doubao 有零星 malformed 后成功恢复 + 双倍序列变体 + 显著延迟长尾。这与已有结论一致，但这里给了正式指标化版本。

## 结论：区分度排序

**重复稳定性 > 延迟长尾 ≈ call 一致性 > 收紧容差 > 均值精度**。均值精度（MAPE 中位数）确认无法分离两个 hosted 模型；稳定性与最差情况分析才是报告应主打的 hosted 对比维度。

## 建议并入 final report 的位置

1. Discussion 3.1.2（Hosted Pair Comparison）——加入稳定性表格和 857.7% vs 0.062% 对比，改写该节结论为"latency separates them consistently; repetition stability separates them sharply"。
2. Methodology 2.4（Evaluation）——补一句容差参数化说明。
3. Limitations ——把"Macro suite separation power limited"的表述改为：分离度已由稳定性、容差参数化与 call 行为指纹提供，均值精度有限是任务设计属性。

复现命令：`.venv/bin/python hosted_separation/analyze_hosted_separation.py`
输出文件：`repetition_stability.csv`、`tolerance_tightening.csv`、`call_behaviour_fingerprint.csv`、`hosted_separation_report.md`
