# DerivBench Final Report — 周报旧值 vs 当前值替换清单
对照基线：DerivBench Weekly Progress Report (28 Oct 2026) ↔ 当前仓库数据（2026-11-28）
原则：以当前重评/重跑数据为准；周报数字仅在“历史叙述”段落中出现，正文结果一律用新值。
每条给出：位置 → 旧值 → 新值 → 原因。老师看过周报，报告里要保留一句“数据在 scoring 规则修订后统一重评”的说明（放 Methods 的 Scoring 一节）。

## 1. 结果主表（周报 Table 1）逐条替换

| # | 位置（模型×类别×指标） | 28 Oct 旧值 | 当前值 | 替换原因 |
|---|---|---|---|---|
| 1 | DeepSeek Hedging Tool Acc | 80.00% | **100.00%** | 周报表是旧口径（仅工具名），重评后（工具名+参数严口径）Hedging 全对 |
| 2 | Doubao Hedging Tool Acc | 80.00% | **100.00%** | 同上 |
| 3 | Doubao Hedging Valid Runs | 499/500 | **500/500** | 重跑/重评后 500 run 全有效 |
| 4 | Doubao Hedging MAPE 中位 | 0.0051 | **0.0056** | 同 DeepSeek 对齐（当前 evaluation_completeness 表） |
| 5 | Doubao Hedging Latency | 17.26s | **15.09s** | 当前表数值，均值口径 |
| 6 | Llama Tool Acc（欧/美/对冲/宏观） | 64.72 / 37.78 / 57.00 / 47.78 | **10.56 / 1.11 / 9.00 / 0.00** | 旧值是“仅工具名”口径（虚高），新值是“工具名+参数”严口径，正确反映其真实能力 |
| 7 | Llama Macro 有效 run | 38/90 | **62（judge 记 90 已评）** | macro_rescore 之后按 90 run 重新计分 |
| 8 | Llama Macro 失败率 | 57.78% | **43.33% invalid MAPE**（326/360→详见 completeness 表） | 旧值含大量 unparseable；新口径区分 parse 失败 vs MAPE 无效 |
| 9 | DeepSeek Macro Latency | 2.85s | **4.27s** | 配对重测后的当前值 |
| 10 | DeepSeek Macro MAPE 中位 | 0.0205% | **0.0006%** | 重评后修正（旧值含 hg_0088 类 outlier 干扰口径） |
| 11 | Doubao Macro Latency | 7.93s | **20.46s** | 同上，当前配对日志口径 |
| 12 | Doubao Macro MAPE 中位 | 0.0215% | **0.0001%** | 同上 |
| 13 | Qwen Macro 有效 run | 65/90 | **62/90**（judge 计 87 scored） | 重评口径；3 个缺失 run 已列出（mac_0021 r1, mac_0025 r2, mac_0030 r1），不计 0 分 |
| 14 | Qwen Macro Tool Acc | 100.00% | **65.56%** | 旧值仅工具名；新值严口径 |
| 15 | Qwen Hedging MAPE 中位 | 0.0137% | **0.0043%** | 当前 completeness 表 |
| 16 | Qwen Hedging 失败率 | 7.33% | **12.33% failure + 13.67% invalid MAPE** | 新口径拆分 parse 失败 / MAPE 无效 |

## 2. 周报第 5 节 k=3 敏感性 → 用新跑的结论替换

| # | 位置 | 旧表述 | 新表述（run_k3_sensitivity.py, 2026-11-28） |
|---|---|---|---|
| 17 | DeepSeek k3 vs k5 | 0.0614% vs 0.0607% | 各类别中位 MAPE **完全一致**（0.0004/0.0003/0.0056/0.0006→0.0008 Macro），Tool Acc 不变 |
| 18 | Doubao k3 vs k5 | 差 0.047%（hg_0088 outlier 解释） | 各类别中位 MAPE **完全一致**，Tool Acc 不变；唯一有意义差异是 American latency 8.88→7.12s（k=3 少数慢 run 被剔除），延迟结论不变 |
| 19 | 结论句 | “k=3 足以观察趋势，k=5 更稳方差” | **“k=3 与 k=5 在所有类别上趋势完全一致；主结论对重复次数不敏感”**（更干净，直接支持 Methods 里的 k 分层选择） |

数据文件：`research_package/k3_vs_k5_sensitivity.csv` + `k3_vs_k5_trend_verdict.txt`（脚本 `run_k3_sensitivity.py`，固定取 run_index<3，非按分数挑选）。

## 3. 周报附录 B trace 案例的两处修正

| # | 位置 | 旧表述 | 建议替换 | 原因 |
|---|---|---|---|---|
| 20 | Trace 1 (am_0010) "MAPE = 106,505%" | 106,505% | 保留案例但注明这是“answer-parsing 失败被计为极端 MAPE”的展示 | 老师 2.3 要求说明失败如何计分，这个案例正好用来说明近零分母爆炸 |
| 21 | Trace 2 (hg_0088) "Doubao 用 bs_gamma + 捏造公式" | Vega 案例 | 保留，并补一句：该 run 的 MAPE>100 已按 valid_mape≤100 规则排除出中位数 | 与新口径一致性 |

## 4. 周报其他需同步更新的点

| # | 位置 | 说明 |
|---|---|---|
| 22 | 第 2 节 scoring 对比 | 规则描述仍准确，但要补一句：**该规则已进一步扩展为 macro_rubric_v3.md 冻结版**（六维：tool selection / argument / final answer 0-1 + economic / tool invocation / risk 0-3），并注明 κ 结果（argument 0.894、final 1.0、econ 0.925、risk 0.792、tool_invocation 0.589 未达标已标注） |
| 23 | 第 6 节 Macro rubric 初稿 | 整节替换为 v3 六维版 + judge pilot 校准结果（econ 80%、risk 80% exact agreement；tool invocation 60% 未达标，作辅助标签不作独立结论） |
| 24 | 第 1 节 Setup | 基本仍准确；补充 Ollama 版本号、量化方式、测试日期区间（老师 3.2 要的），以及 hard distractor 套件的配置（45 任务×5 类干扰源×k=5） |
| 25 | 图表 | MAPE/MAE/Latency/ToolAcc 四图建议用 research_package/figures 里当前版；新增 hard distractor 两图（paired latency、hard-distractor latency）作为 robustness 小节配图 |

## 5. 新增章节素材映射（周报里没有、final report 需要加）

| 素材 | 去处 |
|---|---|
| hard distractor 套件（suite comparison + by_type） | Discussion 里单独 robustness 小节 |
| Macro qualitative 全量 judge 结果（macro_full_model_table 等 4 表 2 图） | Discussion 的 Macro 小节 |
| macro_results_discussion_draft.md 的 Limitations 6 条 | Limitation & Future Work |
| 配对延迟 150/150 + P90 数据 | Hosted comparison 小节 |
| run_k3_sensitivity.py + CSV | Methods 的 Reproducibility 小节（复现性证据） |
