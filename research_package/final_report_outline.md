# DerivBench Final Report — 写作骨架（按 EMIA 4991 参考格式）

参考格式：FinalReport_WONGOiLing（封面→目录→Introduction→Methodology→Discussion→Conclusion→Project Planning→Hardware & Software→References）
封面信息：The Hong Kong University of Science and Technology / EMIA 4991 – Interdisciplinary Capstone Project / DerivBench: A Reproducible Benchmark for Evaluating LLM Agents on Derivatives Tool-Use and Hedging (EMIA-DMCA-12) / Final Report / HUANG Liangshuang (SID: 21035747)

## 1. Introduction
- 1.1 Background — 可从 proposal Introduction 改写（LLM agent 金融工具调用背景 + 评测缺口）
- 1.2 Objectives — proposal 的两问（Accuracy/Robustness）+ 本报告新增：robustness under hard distractors、qualitative macro rubric
- 1.3 Literature Review — proposal 综述表（FinBen/FinToolBench/TraderBench/InvestorBench/BizFinBench/MultiFinBench 对比）直接迁移，终稿时核对 arXiv 编号与链接（老师 3.4 要求）

## 2. Methodology
- 2.1 Design
  - 2.1.1 Parametric Task Generation（280 tasks: 120 EU + 30 AM + 100 Hedging(Greeks) + 30 Macro；hard distractor 45 任务×5 类）素材：proposal §2.1、generate_distractor_task.py
  - 2.1.2 Financial Toolkit（bs_price/bs_delta/bs_gamma/bs_vega/garch_forecast/american_pricer=CRR N=200，收敛误差 0.0039）素材：周报 2.2 + proposal
  - 2.1.3 Agent Harness（ReAct 循环、max 3 tool turns、error retry=1、temp=0.3、并发=1）素材：周报 §1
- 2.2 Implementation
  - 2.2.1 Models & Substitutions（DeepSeek-V3、Doubao-2.1-lite（原 Gemini Flash，含成本论证 ¥4.13 vs $2.59）、Qwen3-1.7B、Llama-3.2-3B（内存→换小模型））素材：周报 §1
  - 2.2.2 Setup & Configuration（老师 P1#1：版本/量化/k/温度/tool 限制/MacBook 8GB/Ollama/延迟口径）素材：周报 §1 + 补 Ollama 版本和测试日期
  - 2.2.3 Scoring Rules（before: 仅工具名 → after: 工具名+参数严口径 1e-4 + Macro 等价路径 → 冻结版 macro_rubric_v3 六维）素材：周报 §2 + macro_rubric_v3.md
  - 2.2.4 Macro Rubric v3 & Judge（六维、三轮盲评+仲裁、κ 表、GLM judge 校准 pilot）素材：macro_rubric_v3.md、macro_judge_pilot_assessment.md
  - 2.2.5 Run Coverage（每模型×类别 valid runs 表）素材：evaluation_completeness_k3_k5.csv
  - 2.2.6 Reproducibility（冻结数据、k 分层理由、k3 vs k5 敏感性检查——固定取前 3 run，趋势完全一致）素材：run_k3_sensitivity.py + research_package/k3_vs_k5_*
- 2.3 Testing — toolkit 单元测试（tests/ 目录）、CRR 收敛测试、动态对冲模拟器验证（seed=42, Appendix 素材）
- 2.4 Evaluation — 指标定义：MAPE（含近零分母处理：valid_mape≤100）、MAE、P90、Tool Acc 严口径、延迟口径、hard distractor 设计（5 类干扰源）

## 3. Discussion
- 3.1 Results and Analysis
  - 3.1.1 Baseline Four-Model Results（主结果表：MAPE/MAE/ToolAcc/延迟/valid runs）素材：evaluation_completeness_k3_k5.csv + 周报 Table 1（按替换清单刷新数字）
  - 3.1.2 Hosted Pair Comparison（DeepSeek vs Doubao：accuracy 都接近天花板 → 区分靠延迟 150/150 配对、malformed call/retry 行为）素材：deepseek_doubao_* CSV + 2 张延迟图
  - 3.1.3 Hard Distractor Robustness（5 类干扰源×3 类别的 MAPE/ToolAcc/延迟变化；注明套件级配对的局限）素材：hard_distractor_*.csv + 图
  - 3.1.4 Macro Qualitative Results（机械×judge 6 表 + qualitative vs quantitative 一致性讨论）素材：macro_full_* 4 表 2 图 + macro_results_discussion_draft.md
  - 3.1.5 Failure-Case Analysis（15 例三类失败模式 + 2 完整 trace：am_0010 类型幻觉、hg_0088 工具替换+捏造公式）素材：周报 §4 + Appendix B
  - 3.1.6 Streamlit Demo（4 页结构、无 API key、README）素材：demo/
- 3.2 Limitation & Future Work
  - 素材：macro_results_discussion_draft.md Limitations 6 条 + 套件级配对局限 + tool_invocation κ 未达标 + 单一硬件 + 未来：动态对冲纳入、更多干扰源、双评分员扩样、LLM judge 版本记录

## 4. Conclusion — 素材：macro_report_txt_draft.txt Conclusion 段 + 总体回答两个研究问题

## 5. Project Planning
- Gantt（proposal timeline 更新为实际发生时间轴）+ 按月开发进度（参考 WONG 报告按月分点的写法：9 月环境搭建→10 月任务套件+评测→11 月 hard distractor + macro rubric + demo→12 月 final report）

## 6. Hardware and Software Requirements
- 6.1 Hardware（MacBook Air M2 8GB 统一内存——本地模型约束的直接原因）
- 6.2 Software（Python 3.11、Ollama、依赖清单接 demo/requirements.txt + 评测依赖）

## 7. References
- proposal 的参考文献表直接迁移；终稿逐条核对标题/年份/arXiv 号（老师 3.4 点名）

## Appendix（建议）
- A: 动态对冲模拟器验证（周报 Appendix A 素材）
- B: 失败案例明细表（周报 Appendix B + trace 候选 CSV）
- C: Macro rubric v3 全文
- D: k3 vs k5 敏感性完整表
