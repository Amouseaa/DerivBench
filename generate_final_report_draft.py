# DerivBench Final Report draft generator (follows EMIA 4991 reference format)
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from pathlib import Path

ROOT = Path(__file__).parent
FIG = ROOT / "figures"
PKG = ROOT / "research_package" / "figures"
OUT = ROOT / "research_package" / "DerivBench_Final_Report_Draft.docx"


def set_base(doc):
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), "SimSun")
    pf = style.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    pf.space_after = Pt(6)


def add_page_number_footer(doc):
    footer = doc.sections[0].footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = "PAGE"
    f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "end")
    run._r.append(f1); run._r.append(it); run._r.append(f2)


def add_toc(doc):
    p = doc.add_paragraph()
    run = p.add_run()
    f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve")
    it.text = 'TOC \\o "1-3" \\h \\z \\u'
    f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t"); t.text = "Table of Contents (right-click and Update Field in Word)"
    f3 = OxmlElement("w:fldChar"); f3.set(qn("w:fldCharType"), "end")
    for el in (f1, it, f2, t, f3):
        run._r.append(el)


def h1(doc, text):
    p = doc.add_heading(text, level=1)
    for r in p.runs:
        r.font.name = "Times New Roman"; r.font.size = Pt(16); r.font.color.rgb = RGBColor(0, 0, 0)
    return p


def h2(doc, text):
    p = doc.add_heading(text, level=2)
    for r in p.runs:
        r.font.name = "Times New Roman"; r.font.size = Pt(14); r.font.color.rgb = RGBColor(0, 0, 0)
    return p


def h3(doc, text):
    p = doc.add_heading(text, level=3)
    for r in p.runs:
        r.font.name = "Times New Roman"; r.font.size = Pt(12); r.font.color.rgb = RGBColor(0, 0, 0)
    return p


def body(doc, text, italic=False):
    p = doc.add_paragraph(text)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for r in p.runs:
        r.font.name = "Times New Roman"
        r.italic = italic
    return p


def bullet(doc, text, level=0):
    p = doc.add_paragraph(text, style="List Bullet")
    for r in p.runs:
        r.font.name = "Times New Roman"
    return p


def numitem(doc, text):
    p = doc.add_paragraph(text, style="List Number")
    for r in p.runs:
        r.font.name = "Times New Roman"
    return p


def make_table(doc, header, rows, caption=None, col_widths=None, font_size=9):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, htxt in enumerate(header):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        run = p.add_run(htxt)
        run.bold = True
        run.font.name = "Times New Roman"; run.font.size = Pt(font_size)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            run = p.add_run(str(val))
            run.font.name = "Times New Roman"; run.font.size = Pt(font_size)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i > 0 else WD_ALIGN_PARAGRAPH.LEFT
    if caption:
        cp = doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = cp.add_run(caption)
        r.font.size = Pt(10); r.font.name = "Times New Roman"
    return t


def figure(doc, path, caption, width=5.9):
    doc.add_picture(str(path), width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp = doc.add_paragraph()
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cp.add_run(caption)
    r.font.size = Pt(10); r.font.name = "Times New Roman"; r.italic = True


def shade(cell, color="D9E2F3"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:fill"), color)
    tcPr.append(shd)


doc = Document()
set_base(doc)
add_page_number_footer(doc)

# ---------------- Cover ----------------
for _ in range(4):
    doc.add_paragraph()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("The Hong Kong University of Science and Technology"); r.font.size = Pt(16); r.bold = True
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("EMIA 4991 - Interdisciplinary Capstone Project"); r.font.size = Pt(14)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("DerivBench: A Reproducible Benchmark for Evaluating LLM Agents on Derivatives Tool-Use and Hedging (EMIA-DMCA-12)")
r.font.size = Pt(14); r.bold = True
for _ in range(6):
    doc.add_paragraph()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Final Report"); r.font.size = Pt(16); r.bold = True
for _ in range(8):
    doc.add_paragraph()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("HUANG Liangshuang (SID: 21035747)"); r.font.size = Pt(14)
doc.add_page_break()

p = h1(doc, "Table of Contents")
add_toc(doc)
doc.add_page_break()

# ---------------- 1. Introduction ----------------
h1(doc, "1. Introduction")

h2(doc, "1.1 Background")
body(doc, "Large Language Models (LLMs) have gradually demonstrated noticeable capabilities across specialized domains. Within finance, studies have shown the potential of advanced LLMs such as GPT-4 on financial text analysis and prediction tasks (Lopez-Lira & Tang, 2023; Xie et al., 2023). However, as LLMs move from passive question-answering to active, agentic workflows - where they autonomously invoke tools, execute computations and make decisions - the need for rigorous evaluation becomes apparent. In derivatives work in particular, an agent must do more than recall knowledge: it must extract numerical parameters from natural-language scenarios, select the correct pricing tool, supply correctly typed arguments and integrate tool outputs into a final answer. Errors at any of these steps produce financially meaningless results even when the underlying model appears to select the right tool.")
body(doc, "Existing financial benchmarks do not test this combination. Most evaluate reading comprehension, sentiment or classification over fixed datasets, rely on live market data or third-party APIs whose outputs cannot be analytically verified, and typically compare only two models. Among the benchmarks reviewed, none combines (1) quantitative tool-use evaluation, (2) mathematically grounded ground truth and (3) full reproducibility. DerivBench was designed to fill this gap for derivatives pricing, hedging-related Greeks computation and macroeconomic shock interpretation. A further design goal, motivated by early results in which both hosted models scored near ceiling, is that the benchmark must remain informative when aggregate accuracy saturates: DerivBench therefore complements accuracy with repetition stability, tolerance sensitivity and call-behaviour fingerprints, so that near-ceiling models can still be separated on run-stability and deployment dimensions.")

h2(doc, "1.2 Objectives")
body(doc, "The project is guided by one research question: how can we design a reproducible benchmark to evaluate LLM-based agents on quantitative derivatives tool-use, including pricing, hedging and macroeconomic interpretation? The question decomposes into two sub-questions:")
numitem(doc, "Accuracy: how accurately can LLM agents invoke pricing functions (Black-Scholes) and volatility models with correct parameter extraction?")
numitem(doc, "Robustness: how consistently do these agents perform across repeated runs and under realistic prompt complications (hard distractors)?")
body(doc, "Concretely, this report delivers: (1) a 280-task parametric benchmark suite with closed-form ground truth; (2) a standardized agent harness with structured interaction logging; (3) a four-model capability-ladder evaluation; (4) a 45-task hard distractor robustness suite for the two hosted models; (5) a frozen six-dimension Macro scoring rubric with inter-rater reliability statistics and a calibrated LLM judge; and (6) a Streamlit demonstration package that reproduces all results without live API calls.")

h2(doc, "1.3 Literature Review")
body(doc, "FinBen (Xie et al., 2024) demonstrates that a benchmark's statistical power depends on task diversity and difficulty stratification: without difficulty-aware selection, easy tasks dominate and mask model weaknesses. FinToolBench (Lu et al., 2026) establishes a unified harness that decouples agent implementation from tool execution and instruments the agent's decision process through structured logs, evaluating across multiple dimensions. TraderBench (Yuan et al., 2026) reveals the core reproducibility challenge of market-scenario benchmarks tied to historical time windows, motivating data-freezing protocols. Table 1 compares existing benchmarks with DerivBench on the three defining dimensions.")

make_table(
    doc,
    ["Benchmark", "Tool-Use", "Math Ground Truth", "Reproducible"],
    [
        ["FinBen (Xie et al., 2024)", "No", "No (human-annotated)", "Yes (fixed datasets)"],
        ["FinToolBench (Lu et al., 2026)", "Yes", "No (API-dependent)", "No (API drift)"],
        ["TraderBench (Yuan et al., 2026)", "Partial", "No (historical returns)", "No (time-window dependent)"],
        ["InvestorBench (Li et al., 2024)", "No", "No (human judgment)", "Yes (fixed datasets)"],
        ["BizFinBench (Guo et al., 2025)", "No", "No (human-annotated)", "Yes (fixed datasets)"],
        ["MultiFinBen (Peng et al., 2025)", "No", "No (human-annotated)", "Yes (fixed datasets)"],
        ["DerivBench (this project)", "Yes", "Yes (Black-Scholes)", "Yes (frozen snapshots)"],
    ],
    caption="Table 1: Positioning of DerivBench against existing financial benchmarks.",
)
body(doc, "Three methodological inspirations were adopted directly: difficulty stratification and balanced instance allocation from FinBen; standardized interfaces, isolated execution, structured logging and multi-dimensional scoring from FinToolBench; and decoupling of data collection from evaluation execution via a frozen, versioned market-data snapshot from the forecasting-benchmark literature. The Black-Scholes framework (Black & Scholes, 1973) provides the mathematically exact foundation for ground truth, and the ReAct formulation (Yao et al., 2023) structures the agent interaction loop.")

# ---------------- 2. Methodology ----------------
h1(doc, "2. Methodology")

h2(doc, "2.1 Design")

h3(doc, "2.1.1 Parametric Task Generation")
body(doc, "The core suite contains 280 tasks across four categories. European option pricing (120 tasks) samples S, K from U(80,120), T from U(0.1,1.0), r from U(0.01,0.06) and sigma from U(0.15,0.40), with ground truth computed by the closed-form Black-Scholes formula. American option tasks (30 tasks) are American puts whose prompts explicitly signal the early-exercise right; ground truth uses a Cox-Ross-Rubinstein (CRR) binomial tree (Cox, Ross & Rubinstein, 1979). The early-exercise premium was verified on all 30 tasks by re-pricing each one as a European option under identical CRR settings (N = 200, reproducing the frozen ground truth exactly): the premium ranges from USD 0.0000 to 1.2523 with a median of 0.2289, and 24 of 30 tasks carry a premium of at least 1% of the European value (median 1.95%, maximum 11.19%). The six exceptions (am_0007, am_0009, am_0017, am_0027, am_0028, am_0029; premium 0.47-0.96%) therefore test tool selection and parameter extraction rather than early-exercise magnitude, and am_0010 (European value USD 0.0018, premium USD 0.0001) is retained only as a near-zero-reference case. The category is thus a tool-use and parameter-extraction test with an economically visible exercise premium in most, but not all, tasks. Hedging tasks (100 tasks) comprise 40 Delta, 15 Gamma, 15 Vega, 15 Theta and 15 dynamic delta-hedging tasks under varied volatility regimes (sigma = 0.15, 0.25, 0.35), so dynamic hedging is included in the benchmark; the dynamic tasks are executed with a seeded Monte Carlo simulator as described in Section 2.2.3. Macro tasks (30 tasks) present templated rate and volatility shocks in explicit and semi-explicit prompt forms, requiring the agent to price an option before and after the shock and report the change.")
body(doc, "A supplementary hard distractor suite contains 45 additional tasks (15 per category for European, American and Hedging), embedding five families of realistic complications: compound unit expressions, implicit rate extraction from bond yields, implicit time expressions, spot recovery from a stated return, and strike recovery from moneyness; the American and Hedging variants add cached-versus-live quote framing, bid-ask spread plus stale quote, Greek selection from a stated requirement and volatility quoted in basis points.")

h3(doc, "2.1.2 Financial Toolkit")
body(doc, "The toolkit is a fixed set of deterministic, black-box Python functions: bs_price(), bs_delta(), bs_gamma(), bs_vega() for exact European pricing and Greeks; garch_forecast() via the arch library (Bollerslev, 1986); american_pricer() implemented as a CRR binomial tree with N = 200 steps; and the Monte Carlo dynamic delta-hedging simulator simulate_dynamic_hedging(), which serves the 15 dynamic Hedging tasks under a fixed random seed for reproducibility (Section 2.2.3, Appendix A).")
body(doc, "Because American options have no closed-form solution, the binomial approximation error was quantified to separate tool error from agent error. Using N = 10,000 steps as the reference price (6.0903), the default N = 200 setting yields an absolute error of approximately 0.0039. Parameter-extraction errors made by LLMs - such as truncating 110.96 to 110 or omitting volatility - typically produce absolute price errors exceeding 1.0, so tool approximation error is negligible relative to agent error.")

h3(doc, "2.1.3 Agent Harness and Protocol")
body(doc, "All models are accessed through a single standardized function-calling interface. The harness implements a ReAct-style loop (Yao et al., 2023) with a maximum of 3 tool-call turns per task; on the third turn the harness prompts for a final response, and failure to output an answer is marked incorrect. Malformed tool calls are caught and returned to the agent as error messages, allowing one retry, which mimics real-world API interactions. A fixed system prompt and parameter schema are applied uniformly across models so that observed differences reflect model capability rather than harness variation. The harness records structured JSON logs of every turn, tool call, argument, tool output, parsed answer, ground truth, MAPE and elapsed time for every run.")
body(doc, "All market data comes from a frozen, versioned snapshot of S&P 500 (^GSPC) daily history (1970-01-02 to 2026-06-26; 14,243 daily closes, i.e. 14,242 daily returns) obtained via kagglehub; no live API calls occur during evaluation, eliminating API drift and temporal non-stationarity.")

h2(doc, "2.2 Implementation")

h3(doc, "2.2.1 Model Selection and Substitutions")
body(doc, "The evaluation follows a four-model capability ladder spanning deployment configurations: DeepSeek-V3 as the strong hosted baseline; Doubao-2.1-lite as a second hosted cross-validation point; and Qwen3-1.7B and Llama-3.2-3B as local open-weight models run through Ollama. Two substitutions were made against the original proposal and are documented here for transparency. First, Gemini Flash was replaced by Doubao-2.1-lite due to VPN and API cost barriers: at an estimated 2,000 input and 500 output tokens per call across roughly 1,400 calls per hosted model (about 2,800 calls across both hosted models), Gemini 2.5 Flash would cost approximately USD 2.59 while Doubao-2.1-lite costs approximately CNY 4.13 (about USD 0.58), roughly 22% of the Gemini token expense before even considering proxy fees. Second, the planned approximately-8B local models were reduced to Qwen3-1.7B and Llama-3.2-3B because memory pressure and swap on the 8 GB test machine made 8B inference impractical at the required repetition counts.")
body(doc, "A corresponding limitation is acknowledged: model size, model family, quantisation and runtime environment vary together across the ladder, so observed differences should not be attributed to parameter count or local deployment alone.")

h3(doc, "2.2.2 Setup and Configuration")
make_table(
    doc,
    ["Item", "Configuration"],
    [
        ["Hosted models", "DeepSeek-V3 (deepseek-chat, DeepSeek API); Doubao-2.1-lite (doubao-seed-2-1-lite-260915, Volcano Ark API)"],
        ["Local models", "Qwen3-1.7B and Llama-3.2-3B via Ollama 0.40.19, both Q4_K_M (4-bit) quantisation, model-default context windows (40,960 and 131,072 tokens)"],
        ["Hardware", "MacBook Air (Apple M2, 8 GB unified memory)"],
        ["Temperature", "0.3 (fixed for all models)"],
        ["Interaction limits", "Max 3 tool-call turns per task; max 1 retry after a malformed call; max_tokens = 1024 per completion"],
        ["Concurrency", "1 (sequential runs)"],
        ["Repetitions", "k = 5 for hosted models; k = 3 for local models (memory and swap constraints)"],
    ["Context isolation", "Each run starts a fresh conversation: the message list is rebuilt per run, so no answer, tool result or dialogue history is carried across repetitions"],
        ["Latency definition", "From API request dispatch to final response parsing, including network, tool execution, retries and context accumulation"],
    ["Repetition statistic", "Standard deviation of answers across the k runs of a single task (across repetitions, not across tasks); the 'Std MAPE' of the progress reports is this same across-repetition statistic"],
        ["Data snapshot", "Frozen S&P 500 daily history, 1970-01-02 to 2026-06-26 (14,243 closes), versioned"],
        ["Test dates", "Baseline suite 14 October - 11 November 2026; hard distractor suite 11 November 2026 (UTC timestamps in the run logs)"],
    ],
    caption="Table 2: Setup and configuration summary.",
    col_widths=None,
)

h3(doc, "2.2.3 Planned versus Implemented Scope, and Scoring Revision")
body(doc, "The 100-task Hedging category comprises 40 Delta, 15 Gamma, 15 Vega, 15 Theta and 15 dynamic delta-hedging tasks, so dynamic hedging is indeed part of the implemented benchmark. The 85 static Greeks tasks carry closed-form ground truth. The 15 dynamic tasks are executed with the GBM-based Monte Carlo simulator under a fixed random seed (seed = 42) so that every run replays identical paths; the seeded simulator's hedge P&L statistics serve as reproducible reference values (validation in Appendix A). The neural-network American-option approximator planned in the proposal was likewise replaced by the CRR binomial tree (N = 200) described in Section 2.1.2; because the evaluation tests whether an agent invokes the tool correctly, tool quality is held constant across models. Two constraints shaped this composition: Monte Carlo simulation multiplies per-task latency, which limited the dynamic share to 15 tasks at the required repetition counts, and path-dependent simulation yields seeded-approximate rather than analytical references, which is acknowledged as a limitation in Section 3.2. The dynamic sub-category therefore measures whether an agent can reproduce the toolkit's seeded hedge statistics - the residual P&L standard deviation and mean P&L - rather than the economic value of hedging as a strategy; no unhedged-position baseline is computed or scored, and a hedged-versus-unhedged dispersion comparison is outside the scope of this evaluation.")
body(doc, "Scoring rules were revised once during the project and then frozen. Before revision, Tool Accuracy checked only whether the correct tool name was invoked, which produced a misleading 100% for Llama. After revision, Tool Accuracy requires correct tool selection and correct arguments, with a strict numerical tolerance of 1e-4 applied to all extracted parameters (S, K, T, r, sigma). For Macro tasks, two bs_price calls (old and new state) are accepted as a valid equivalent implementation of a wrapper that does not exist; correctness additionally verifies the baseline and shocked parameters, correct unit conversion (e.g., 25 basis points = 0.0025), unchanged inputs, and the final price change and its direction within a tolerance of 0.01. All existing logs for all models were rescored under the frozen rule; no model reruns were required. All result tables in this report use the revised, frozen rule.")

h3(doc, "2.2.4 Macro Rubric v3 and LLM Judge")
body(doc, "Macro scoring uses a frozen six-dimension rubric (macro_rubric_v3). Three mechanical dimensions are binary (0-1): tool selection, argument correctness and final-answer correctness. Three qualitative dimensions are 0-3 anchored scales: economic reasoning, tool invocation and risk communication. The rubric was frozen after three pilot blind-rating rounds between two independent human raters, with adjudication of disagreements. Table 3 reports the final-round inter-rater statistics on 20 double-scored cases.")
make_table(
    doc,
    ["Dimension", "N cases", "Exact agreement", "Cohen's kappa (linear-weighted for 0-3 dims)", "Weighting"],
    [
        ["Tool selection (0-1)", "20", "75.0%", "0.000", "unweighted"],
        ["Argument correctness (0-1)", "20", "95.0%", "0.894", "unweighted"],
        ["Final answer (0-1)", "20", "100.0%", "1.000", "unweighted"],
        ["Economic reasoning (0-3)", "20", "90.0%", "0.925", "linear"],
        ["Tool invocation (0-3)", "20", "60.0%", "0.589", "linear"],
        ["Risk communication (0-3)", "20", "70.0%", "0.792", "linear"],
    ],
    caption="Table 3: Macro rubric v3 final-round inter-rater agreement (20 double-scored cases).",
)
body(doc, "The tool-selection kappa of 0.000 with 75% agreement reflects a ceiling effect: nearly all pilot responses selected a valid tool, leaving almost no variance to agree upon. Argument correctness, final answer, economic reasoning and risk communication meet or approach the proposed reliability threshold (kappa >= 0.70). Tool invocation agreement (kappa = 0.589) falls below the threshold and is reported as a known limitation.")
body(doc, "A GLM-based LLM judge (glm-5-2-260617, temperature 1.0, JSON output mode) was then calibrated against 20 human-adjudicated cases before scoring the full corpus. In the calibrated pilot the judge reached 90% exact agreement with the human-adjudicated scores for economic reasoning (weighted kappa 0.926, linear weights, the same convention as Table 3), 60% for tool invocation (0.689) and 80% for risk communication (0.819). These judge-versus-human agreement statistics are distinct from the human third-round inter-rater reliabilities of Table 3 and are reported separately to avoid conflating the two. Judge tool-invocation scores are therefore treated as auxiliary labels anchored to the mechanical checks, while economic-reasoning and risk-communication scores are reported as GLM-assisted qualitative results validated against human adjudication.")

h3(doc, "2.2.5 Run Coverage")
body(doc, "Run accounting distinguishes planned runs from valid, scored runs. Each hosted model was planned for 1,400 baseline runs (280 tasks x 5 repetitions) and each local model for 840 (280 tasks x 3), giving 4,480 planned runs in total across the four models. Valid, scored runs per model and category are reported in Table 4. All hosted baseline runs completed as planned, with the exception of two DeepSeek Macro runs excluded from MAPE by the invalid-value rule. Local-model coverage gaps are concentrated in Hedging and Macro: Qwen3-1.7B completed 259/300 Hedging runs and 62/90 Macro runs; Llama-3.2-3B completed 326/360 European, 81/90 American, 143/300 Hedging and 51/90 Macro runs. The three missing Qwen Macro runs (mac_0021 run 1, mac_0025 run 2, mac_0030 run 1) are reported separately and were not assigned zero qualitative scores.")

h3(doc, "2.2.6 Reproducibility and the k = 3 Sensitivity Check")
body(doc, "To verify that the different repetition counts (k = 5 hosted, k = 3 local) do not drive the observed trends, a fixed-rule sensitivity check was applied to the hosted logs: for each task, the first three completed runs (run indices 0-2) were selected - selection is not score-based - and category-level aggregates were recomputed and compared with the five-run results. Across all eight model-category combinations, the median MAPE and Tool Accuracy are identical between k = 3 and k = 5; the only notable difference is the Doubao American mean latency (8.88 s at k = 5 versus 7.12 s at k = 3, caused by a few slow runs outside the first three). The main conclusions are therefore insensitive to the repetition count; k = 5 is retained for hosted models to stabilize variance estimates. The full comparison table appears in Appendix D.")

h2(doc, "2.3 Testing")
body(doc, "The toolkit functions are covered by unit tests (tests/ directory) verifying Black-Scholes values against known analytical cases and CRR convergence behaviour. The dynamic hedging simulator was validated end-to-end through the agent harness with a fixed seed (Appendix A). A 10-task end-to-end pilot validated the harness before full evaluation. The GLM judge was smoke-tested on a small set before the full corpus run.")

h2(doc, "2.4 Evaluation")
body(doc, "For pricing-type categories the primary metric is MAPE against closed-form ground truth. Because percentage errors explode when reference prices or Greeks approach zero (a common situation for at-the-money Greeks), three complementary measures are reported: median MAPE, the 90th percentile (P90) of MAPE, and mean absolute error (MAE). No task has a zero reference value: the smallest |ground truth| in the suite is USD 0.00016 (hg_0077), so MAPE is computed for every parsed answer as |predicted - ground truth| / |ground truth| x 100 and the division-by-zero case never arises. Because 43 of 280 tasks have |ground truth| below USD 0.05, small absolute errors become large percentages there; these tasks are not dropped, they are handled by the validity rule below. MAPE values above 100% are treated as invalid for median and percentile statistics but retained in failure-rate accounting; the invalid-MAPE rate is reported separately from the parse-failure rate. As a check that this rule does not drive the headline numbers, a floored variant using |predicted - ground truth| / max(|ground truth|, 0.05) leaves every model-category median unchanged except Llama-3.2-3B Hedging (81.39% to 72.79%). Tool Accuracy uses the frozen strict rule of Section 2.2.3. Latency follows the definition in Table 2. For the distractor suite, results are compared at the category level between the 280-task baseline aggregates and the 45-task distractor suite; because distractor tasks do not carry a base_task_id, this is a suite-level matched-category comparison rather than exact task-pair matching, and it is labelled as such wherever reported. Macro tasks additionally receive the six-dimension rubric scores of Section 2.2.4. Categories are reported separately and are never pooled into a single score; where a cross-category figure appears it is an unweighted per-category summary, so the category sizes (120 European, 30 American, 100 Hedging, 30 Macro) act as within-category sample sizes rather than as weights.")

# ---------------- 3. Discussion ----------------
h1(doc, "3. Discussion")

h2(doc, "3.1 Results and Analysis")

h3(doc, "3.1.1 Baseline Four-Model Results")
body(doc, "Table 4 summarises the 280-task baseline evaluation. The four models separate into two clear tiers. Both hosted models are near ceiling across all four categories: valid-run coverage is essentially complete, median MAPE is at or below 0.006% in every category, and Tool Accuracy is 100% everywhere except DeepSeek Macro (98.67%). Qwen3-1.7B forms an intermediate tier: it handles standard European and American pricing at hosted-level accuracy (median MAPE 0.0004% and 0.0003%, Tool Accuracy 100% and 98.89%) but degrades sharply on Hedging (12.33% failure rate, 13.67% invalid MAPE) and collapses on Macro (31.11% invalid MAPE, median MAPE 0.0705%, Tool Accuracy 65.56%). Llama-3.2-3B occupies the lowest tier: even where it completes runs, its median MAPE is 96.09% on European, 100% on American and 81.39% on Hedging, with Tool Accuracy between 0% and 10.56% under the strict rule - its failures are systematic parameter hallucination rather than occasional outliers, as the P90 of 100% in most categories shows.")
make_table(
    doc,
    ["Model", "Category", "Valid runs", "Failure rate (%)", "Invalid MAPE (%)", "MAPE median (%)", "MAPE P90 (%)", "MAE", "Tool acc (%)", "Latency (s)"],
    [
        ["DeepSeek-V3", "European", "600/600", "0.00", "0.00", "0.0004", "0.0163", "0.0000", "100.00", "2.24"],
        ["DeepSeek-V3", "American", "150/150", "0.00", "0.00", "0.0003", "0.0008", "0.0000", "100.00", "2.29"],
        ["DeepSeek-V3", "Hedging", "500/500", "0.00", "0.00", "0.0056", "0.5289", "0.0000", "100.00", "4.35"],
        ["DeepSeek-V3", "Macro", "148/150", "0.00", "1.33", "0.0006", "0.0387", "0.0000", "98.67", "4.27"],
        ["Doubao-2.1-lite", "European", "600/600", "0.00", "0.00", "0.0004", "0.0163", "0.0000", "100.00", "5.82"],
        ["Doubao-2.1-lite", "American", "150/150", "0.00", "0.00", "0.0003", "0.0008", "0.0000", "100.00", "8.88"],
        ["Doubao-2.1-lite", "Hedging", "500/500", "0.00", "0.00", "0.0056", "0.5289", "0.0000", "100.00", "15.09"],
        ["Doubao-2.1-lite", "Macro", "150/150", "0.00", "0.00", "0.0001", "0.0016", "0.0000", "100.00", "20.46"],
        ["Qwen3-1.7B (k=3)", "European", "360/360", "0.00", "0.00", "0.0004", "0.0163", "0.0000", "100.00", "15.26"],
        ["Qwen3-1.7B (k=3)", "American", "90/90", "0.00", "0.00", "0.0003", "0.0008", "0.0000", "98.89", "11.13"],
        ["Qwen3-1.7B (k=3)", "Hedging", "259/300", "12.33", "13.67", "0.0043", "0.3478", "0.0003", "91.33", "70.18"],
        ["Qwen3-1.7B (k=3)", "Macro", "62/90", "3.33", "31.11", "0.0705", "90.0797", "0.4166", "65.56", "127.92"],
        ["Llama-3.2-3B (k=3)", "European", "326/360", "0.83", "9.44", "96.0920", "100.0", "7.4948", "10.56", "9.22"],
        ["Llama-3.2-3B (k=3)", "American", "81/90", "7.78", "10.00", "100.0", "100.0", "11.1024", "1.11", "9.99"],
        ["Llama-3.2-3B (k=3)", "Hedging", "143/300", "1.33", "52.33", "81.3904", "99.5045", "5.1675", "9.00", "23.40"],
        ["Llama-3.2-3B (k=3)", "Macro", "51/90", "0.00", "43.33", "93.6809", "100.0", "2.1606", "0.00", "23.79"],
    ],
    caption="Table 4: Baseline evaluation results and run coverage (revised frozen scoring rule; local models k = 3).",
    font_size=8,
)
figure(doc, FIG / "fig1_mape_comparison.png", "Figure 1: Median MAPE by model and category (baseline suite). Logarithmic y-axis (log10); no plotted category median is zero (the smallest is 0.0001%), so no value is clipped to an axis floor.")
figure(doc, FIG / "fig3_tool_accuracy.png", "Figure 2: Tool Accuracy (tool name plus strict argument correctness) by model and category.")
figure(doc, FIG / "fig2_latency_vs_mape.png", "Figure 3: Latency versus error across the four models (tested configurations).")
body(doc, "The pricing-versus-Greeks contrast is one of the two clearest capability findings: every model except Llama prices vanilla options essentially perfectly, while Greeks computation under multi-step prompts and near-zero reference values exposes failure modes (Section 3.1.6). The second finding is the gap between tool-name selection and numerical accuracy, analysed through interaction traces: Llama frequently selects the correct tool by name but supplies hallucinated arguments, which is exactly why the revised strict Tool Accuracy was necessary.")

h3(doc, "3.1.2 Hosted Pair Comparison")
body(doc, "DeepSeek-V3 and Doubao-2.1-lite are near-identical on final Macro accuracy (mechanical correctness 98.67% versus 100.00%), so aggregate accuracy cannot separate them. The operational contrasts are latency, call-level error profiles and - most sharply - repetition stability. Across all 150 paired Macro runs, DeepSeek was faster in 150/150 pairs, with a median of 4.240 s (P90 4.724 s) against a Doubao median of 18.763 s (P90 27.239 s), a paired median latency ratio of 4.433. Call-quality errors differ in kind and must be reported as separate categories - format/API call errors versus valid-format argument errors. In the 150 paired Macro logs, DeepSeek recorded zero format/API call errors but two argument errors (the mac_0002 conversion failures analysed below), and did not recover after the error; Doubao recorded one argument error and one format/API call error (mac_0024 run 4: one malformed call, then a corrected retry producing the exact ground-truth value) and recovered from both. The most defensible summary is therefore that Doubao's Macro numeric accuracy is marginally higher (100.00% versus 98.67% final-answer accuracy), DeepSeek's latency is significantly lower, and the two models' log-recorded call-error types differ, with no single model dominating all call-quality metrics. Because token usage and API expenditure were not measured, no cost-optimality claim is made.")
figure(doc, PKG / "deepseek_doubao_paired_latency.png", "Figure 4: Paired hosted latency contrast in the Macro logs.")
body(doc, "Repetition stability separates the two models more sharply than aggregate accuracy. Under temperature 0.3, both hosted models are fully deterministic on single-step pricing tasks: across European, American and Hedging, zero tasks show cross-run answer variation and the answer standard deviation is exactly 0 for both models. On Macro tasks, cross-run discrepancies occur for both models, but with a four-order-of-magnitude difference in severity:")
make_table(
    doc,
    ["Model", "Macro tasks with cross-run discrepancy", "Worst single-run relative error", "Nature of discrepancy"],
    [
        ["DeepSeek-V3", "12 / 30", "857.7%", "1 task with large deviation (2 runs); 11 tasks last-digit rounding only"],
        ["Doubao-2.1-lite", "13 / 30", "0.062%", "All discrepancies last-digit rounding"],
    ],
    caption="Table 5: Macro repetition stability, hosted models (k = 5, temperature 0.3).",
)
body(doc, "A manual audit of all twelve DeepSeek inconsistency cases traced the single large-deviation task to a concrete, randomly recurring arithmetic failure. In mac_0002 (a 50-basis-point rate hike with the conversion note '1 basis point = 0.0001' included in the prompt), 2 of 5 runs passed r_new = 0.0799 instead of the correct 0.0349 - converting the 50 bp shock as 500 bp, a factor-of-ten magnitude error - and both runs produced the identical wrong answer of -1.0665 against a ground truth of -0.1114 (relative error 857.7%). The same task produced three correct runs with r_new = 0.0349, so the failure is a stochastic unit-conversion mistake, not a systematic bias. The remaining eleven flagged tasks deviate only at the fourth decimal place (worst relative error below 0.05%). Doubao's thirteen discrepancy tasks are exclusively last-digit rounding, with zero large-deviation runs.")
body(doc, "Interpretation: when aggregate accuracy saturates, the benchmark's separation power shifts to worst-case behaviour. DeepSeek's failure mode is a low-frequency but catastrophic basis-point magnitude error that recurs identically across runs; Doubao's is bounded last-digit noise. For deployment decisions, this distinction - tail risk versus rounding noise - is more actionable than any difference in median MAPE.")

h3(doc, "3.1.3 Zero-Cost Separation Framework for Near-Ceiling Models")
body(doc, "Because both hosted models saturate the accuracy metrics, three post-hoc discriminators were developed, all computed from the frozen structured logs without any new model runs. Together they form the benchmark's separation framework for near-ceiling models.")
bullet(doc, "Repetition stability (Section 3.1.2): cross-run answer consistency and worst-run error, which separate the models by four orders of magnitude in tail severity.")
bullet(doc, "Tolerance tightening: re-scoring final answers and tool arguments under progressively tighter tolerances. Final-answer pass rates remain at 100% for both models from 0.01 down to 1e-4, because answers are reported at 4-decimal precision and fall well within tolerance. Tightening the argument-match tolerance from the default 1e-4 to 1e-6, however, drops both models' Macro argument pass rate to 66.67%, revealing sub-precision parameter deviations invisible at the default setting. Tolerance thus acts as a difficulty knob: DerivBench can expose latent parameter noise by tightening a single parameter, without rerunning anything.")
bullet(doc, "Call behaviour fingerprint: malformed-call incidence, retry recovery, tool-sequence variants and latency dispersion. Two error categories are reported separately and must not be conflated: format/API call errors and valid-format argument errors. DeepSeek shows zero format/API call errors across all hosted runs and a single tool sequence per category, but this does not mean zero tool-call errors - it recorded valid-format argument errors (mac_0002) that were not caught by the malformed-call statistics. Doubao shows occasional format errors (1.0% of Hedging runs, 0.67% of Macro runs) with successful recovery, two Macro tool-sequence variants, and a heavy latency tail (American latency standard deviation 21.5 s versus DeepSeek's 0.13 s). Error types differ across the models; neither dominates all call-quality metrics.")
make_table(
    doc,
    ["Discriminator", "DeepSeek-V3", "Doubao-2.1-lite", "Separation"],
    [
        ["Median MAPE (all categories)", "0.0003-0.0056%", "0.0001-0.0056%", "None (both at ceiling)"],
        ["Macro final-answer accuracy", "98.67%", "100.00%", "Doubao marginally higher"],
        ["Macro worst-run relative error", "857.7% (1 task, 2 runs)", "0.062%", "Four orders of magnitude"],
        ["Macro arg pass rate at 1e-6", "66.67%", "66.67%", "Both drop from ceiling; equal"],
        ["Format/API call errors (Macro, 150 pairs)", "0", "1 (recovered)", "DeepSeek cleaner on format only"],
        ["Valid-format argument errors (Macro)", "2 (mac_0002, unrecovered)", "1 (recovered)", "Neither dominates"],
        ["Latency std (American)", "0.13 s", "21.50 s", "DeepSeek far tighter"],
    ],
    caption="Table 6: Summary of the zero-cost separation framework (all values from frozen logs; format errors and argument errors are separate categories).",
    font_size=8,
)
body(doc, "The framework's practical significance is methodological: structured logging is not merely bookkeeping but the enabling design that allows a benchmark to grow new discriminators after the experiment has finished. The three analyses above were added to this report without a single additional API call.")

h3(doc, "3.1.4 Hard Distractor Robustness")
body(doc, "The 45-task hard distractor suite tests whether the hosted models' near-ceiling accuracy survives realistic prompt complications. Table 7 compares the baseline category aggregates with the distractor suite (suite-level matched-category comparison; the distractor tasks do not carry base_task_id).")
make_table(
    doc,
    ["Model", "Category", "Base MAPE med. (%)", "Distr. MAPE med. (%)", "Base tool acc (%)", "Distr. tool acc (%)", "Base latency (s)", "Distr. latency (s)", "Valid runs (distr.)"],
    [
        ["DeepSeek-V3", "European", "0.0004", "0.0005", "100.0", "97.33", "2.24", "4.21", "75/75"],
        ["DeepSeek-V3", "American", "0.0003", "0.0002", "100.0", "96.00", "2.29", "4.34", "75/75"],
        ["DeepSeek-V3", "Hedging", "0.0056", "0.0128", "100.0", "100.0", "4.35", "4.46", "70/75"],
        ["Doubao-2.1-lite", "European", "0.0004", "0.0003", "100.0", "100.0", "5.82", "13.29", "75/75"],
        ["Doubao-2.1-lite", "American", "0.0003", "0.0002", "100.0", "100.0", "8.88", "16.63", "75/75"],
        ["Doubao-2.1-lite", "Hedging", "0.0056", "0.0049", "100.0", "100.0", "15.09", "18.19", "69/75"],
    ],
    caption="Table 7: Baseline versus hard distractor suite, hosted models (suite-level category comparison).",
    font_size=8,
)
figure(doc, PKG / "hard_distractor_latency.png", "Figure 5: Hosted-model latency under the hard distractor suite.")
body(doc, "Final accuracy is remarkably robust: median MAPE stays at or below 0.013% in every category for both models, and Tool Accuracy only dips below 100% for DeepSeek (97.33% European, 96.00% American). What the distractors separate is operational behaviour rather than final answers: per-task latency roughly doubles for both models (DeepSeek 2.24 to 4.21 s on European; Doubao 5.82 to 13.29 s), reflecting longer reasoning chains over implicit parameters. Per-distractor-type results show where the residual failures concentrate: Spot_from_return is the hardest type for DeepSeek on American (mean MAPE 0.1055%, Tool Accuracy 80%); Hedging Greek_from_requirement reduces valid runs to 11/15 for DeepSeek and 10/15 for Doubao; and Cached_vs_live produces an identical mean MAPE of 7.06% for both models on one Hedging task group, indicating a shared misreading of the cached-versus-live framing rather than a model-specific weakness. Because this is a suite-level comparison on 15 tasks per category, these per-type observations should be read as indicative rather than statistically settled.")

h3(doc, "3.1.5 Macro Qualitative Results")
body(doc, "The full-corpus GLM judge scored 477 runs with complete qualitative dimensions. Table 8 reports the model-level results together with the mechanical rates from the frozen rescore.")
make_table(
    doc,
    ["Model", "Scored runs", "Economic reasoning (0-3)", "Tool invocation (0-3)", "Risk communication (0-3)", "Argument rate (%)", "Final-answer rate (%)"],
    [
        ["DeepSeek-V3", "150", "2.947", "2.973", "2.993", "98.67", "98.67"],
        ["Doubao-2.1-lite", "150", "2.873", "2.987", "2.933", "100.00", "100.00"],
        ["Qwen3-1.7B", "87", "1.287", "1.966", "1.184", "67.82", "52.87"],
        ["Llama-3.2-3B", "90", "0.278", "0.022", "0.356", "0.00", "0.00"],
    ],
    caption="Table 8: Macro qualitative (GLM judge) and mechanical results by model.",
)
figure(doc, FIG / "macro_full_qualitative_scores.png", "Figure 6: GLM-judged qualitative scores by model (Macro suite).")
figure(doc, FIG / "macro_full_mechanical_accuracy.png", "Figure 7: Macro mechanical accuracy by model.")
body(doc, "The qualitative and mechanical results separate the models consistently: DeepSeek and Doubao hold means of 2.87-2.99 on all three qualitative dimensions with mechanical rates above 98%; Qwen sits at 1.29, 1.97 and 1.18 with argument and final-answer rates of 67.82% and 52.87%; Llama is near zero on every dimension. By shock type, both hosted models stay above 2.8 in every rate/volatility and explicit/semi-explicit combination, with Doubao's weakest cell being semi-explicit volatility (mean economic reasoning and risk communication both 2.92). Qwen's sharpest drop is in semi-explicit rate tasks, where argument and final-answer correctness fall to 20.83% and 16.67% - it can invoke a tool but frequently selects the wrong old/new shock state or fails to integrate the final difference. Llama records zero argument and final-answer correctness in every task group.")
body(doc, "The judge-versus-mechanical comparison shows strong consistency for the hosted models, but one nuance matters for interpretation: several DeepSeek runs with argument failures still received strong economic-reasoning and risk-communication scores, because the macroeconomic narrative remained coherent even though the calculation was wrong. Quantitative failure therefore does not automatically eliminate qualitative reasoning. Conversely, Llama fails both computation and qualitative integration simultaneously. Given the 60% pilot agreement on tool invocation, judge tool-invocation scores are reported as auxiliary labels anchored to the mechanical tool_name_correct, argument_correct and final-answer checks.")

h3(doc, "3.1.6 Failure-Case Analysis")
body(doc, "Fifteen high-error interaction logs were manually inspected across task categories, following the full chain from task prompt, selected tool, arguments, tool output to final answer. Three failure modes emerged.")
bullet(doc, "Type and format hallucination (Llama-3.2-3B): numeric parameters passed as strings (e.g., S = '105.48'), or entire parameters replaced by zero. In am_0010, the agent called american_pricer with S='114', K='80', T='0', r='0', sigma='0' after a prompt containing S=114.33, K=80.18, r=0.0439, sigma=0.1574, dropping time, rate and volatility entirely. After tool errors it assumed the argument order was wrong and emitted raw JSON instead of retrying with corrected types. In am_0021 all three runs passed T, r and sigma as '0' and returned 0.0 against a ground truth of 5.2080; in eu_0079 run 2 the agent announced it would convert the arguments to numbers and still reported 8.4933 against 0.0917. Thirteen of the 90 Llama Macro runs answered exactly zero.")
bullet(doc, "Tool substitution and mathematical hallucination (Doubao-2.1-lite): in hg_0088 (Vega calculation), the agent mistakenly called bs_gamma and then fabricated an algebraic relationship, Vega = S^2 * sigma * sqrt(T) * Gamma, computing 2.1484 and reporting it as the final answer instead of retrying with bs_vega. The fabricated formula is not a Black-Scholes identity.")
bullet(doc, "Arithmetic scaling errors (Doubao-2.1-lite): in hg_0100, the agent correctly used finite differences (bs_price at sigma +/- 0.001) but scaled the final answer by 100x, failing the final arithmetic step.")
bullet(doc, "Stochastic unit-conversion error (DeepSeek-V3, mac_0002): 2 of 5 runs converted a 50 bp rate hike as 500 bp (r_new = 0.0799 instead of 0.0349), producing identical wrong answers of -1.0665 against a ground truth of -0.1114; the same task's other three runs were correct. This is the audited worst-case behind the 857.7% stability figure of Section 3.1.2.")
body(doc, "The common implication is that models understand the semantic intent of a task but lack instruction-following precision for strict type adherence and multi-step arithmetic. Tool-name selection was correct in most inspected cases while the final numerical errors remained large - consistent with the finding that failures concentrate in argument handling and result integration rather than tool choice. The ten-case summary table and three complete traces are reproduced in Appendix B.")

h3(doc, "3.1.7 Streamlit Demonstration")
body(doc, "A Streamlit demo (demo/ directory) makes the results explorable without live model calls: an Overview page for the 280-task baseline and valid-run coverage; a Hosted comparison page for the DeepSeek/Doubao baseline and hard distractor results; a Macro qualitative analysis page combining GLM-assisted dimensions with mechanical accuracy; and an Interaction traces page showing representative task prompts, tool calls and final answers, including failure cases. The demo reads only the frozen CSV and JSON outputs under eval_results/ and research_package/, requires no API keys, and is launched with the commands in demo/README.md together with demo/requirements.txt.")

h2(doc, "3.2 Limitation & Future Work")
bullet(doc, "Judge validation scope: the GLM judge was assessed against only 20 human-adjudicated pilot cases; tool invocation reached 60% exact agreement and is not fully validated, so it is anchored to mechanical checks.")
bullet(doc, "Distractor pairing: the hard distractor suite lacks base_task_id, so robustness is assessed by suite-level category comparison rather than exact task-pair matching; a paired design is straightforward future work.")
bullet(doc, "Macro separation power: the 30-task Macro suite consists of ATM European options with a single rate or volatility shock, so its difficulty range is limited. It separates Qwen/Llama from the hosted pair but cannot separate the two near-ceiling models by mean scores. The analyses of Section 3.1.3 therefore separate them on run-stability and deployment dimensions rather than Macro mean ability; a wider shock-task bank (moneyness, multi-shock, non-European structures) would raise separation power further.")
bullet(doc, "Stability statistics: the stability analysis rests on k = 5 runs; tail-error rates such as 2-in-5 have wide confidence intervals, and the 857.7% case is a single audited task (2 runs).")
bullet(doc, "Model-ladder confounding: model size, family, quantisation and runtime environment vary together, so differences cannot be attributed to parameter count or local deployment alone.")
bullet(doc, "Single hardware environment: local-model latency reflects one 8 GB laptop under sequential execution and is not directly comparable to hosted API latency.")
bullet(doc, "Dynamic-hedging ground truth and future work: the 15 dynamic Hedging tasks use seeded-simulator references rather than analytical ground truth. Future work: a larger noise-controlled dynamic share, additional distractor types, a second human rating round to raise tool-invocation reliability, judge prompt and version documentation, token accounting for cost claims, and expansion of the Macro task bank beyond ATM European shocks.")
bullet(doc, "Statistical testing: DeepSeek/Doubao aggregate differences of a few tenths of a point are not tested for significance; repeated-run confidence intervals would be required before such claims.")

# ---------------- 4. Conclusion ----------------
h1(doc, "4. Conclusion")
body(doc, "DerivBench delivers a reproducible benchmark combining quantitative tool-use evaluation, mathematically grounded ground truth and a frozen data protocol, evaluated across a four-model capability ladder on 280 tasks plus a 45-task hard distractor suite. The accuracy sub-question is answered with a clear two-tier result: hosted models (DeepSeek-V3, Doubao-2.1-lite) achieve near-ceiling pricing accuracy, complete old/new state tool calls and correct result integration on nearly all tasks; Qwen3-1.7B shows partial tool-use ability that degrades on semi-explicit parameter extraction; Llama-3.2-3B's performance is dominated by malformed arguments and integration failures despite frequently correct tool-name selection. The robustness sub-question is answered by two results: main trends are insensitive to repetition count (k = 3 versus k = 5 medians are identical across all categories), and hard distractors barely move final accuracy for hosted models but double latency and expose concentrated failure pockets (spot-from-return, Greek-from-requirement).")
body(doc, "For the two hosted models specifically, the benchmark's separation power lies in operational behaviour rather than final answers. When aggregate accuracy saturates entirely, the structured logs still separate the two models on run-stability and deployment dimensions: repetition stability (a randomly recurring 500-bp conversion error producing an 857.7% worst-run error in DeepSeek versus bounded 0.06% rounding noise in Doubao), tolerance tightening (both models' Macro argument pass rate drops to 66.67% at 1e-6, exposing latent parameter noise) and call-error profiles that differ in kind (DeepSeek: zero format errors but two unrecovered argument errors; Doubao: one format error and one argument error, both recovered; latency dispersion 0.13 s versus 21.5 s) - a run-stability and deployment contrast, not a significant difference in Macro mean ability. DeepSeek was faster in 150/150 paired Macro runs while Doubao achieved marginally higher mechanical accuracy and demonstrated recovery from malformed calls. The Macro rubric with its six frozen dimensions, three-round human reliability statistics and calibrated GLM judge extends numerical evaluation to economic reasoning and risk communication. All code, frozen logs, scoring scripts and the Streamlit demo are packaged for reproduction without API keys. Future work should pair distractor tasks with baseline identifiers, validate the judge further, and widen the Macro task bank to increase separation power among near-ceiling models.")

# ---------------- 5. Project Planning ----------------
h1(doc, "5. Project Planning")

body(doc, "The following table summarises the executed project timeline (September-December 2026).")
make_table(
    doc,
    ["Activity", "Sep 26", "Oct 26", "Nov 26", "Dec 17"],
    [
        ["Literature review and proposal", "X", "", "", ""],
        ["Environment setup and frozen data snapshot", "X", "", "", ""],
        ["Toolkit development and unit tests", "", "X", "", ""],
        ["Task generation (280 tasks) and harness finalisation", "", "X", "", ""],
        ["Full four-model evaluation (4 models x 280 tasks)", "", "X", "", ""],
        ["Scoring revision, rescore, k=3 sensitivity check, failure analysis", "", "X", "", ""],
        ["Hard distractor suite (45 tasks) and evaluation", "", "", "X", ""],
        ["Macro rubric v1-v3, blind rating rounds, GLM judge calibration and full scoring", "", "", "X", ""],
        ["Hosted paired comparison and figures", "", "", "X", ""],
        ["Hosted separation analyses (stability, tolerance, behaviour fingerprints)", "", "", "X", ""],
        ["Streamlit demo development", "", "", "X", ""],
        ["Final report writing and code packaging", "", "", "X", "X"],
        ["Presentation preparation", "", "", "", "X"],
    ],
    caption="Table 9: Executed project timeline (Gantt summary).",
)
body(doc, "Development progress by month:")
bullet(doc, "September 2026: literature review completed; project proposal drafted and finalised; Python/Ollama evaluation environment set up; S&P 500 data snapshot frozen and characterised (14,243 closes, 1970-2026).")
bullet(doc, "October 2026: financial toolkit implemented and unit-tested; 280-task suite generated; agent harness finalised after a 10-task pilot; full four-model evaluation executed (1,400 planned runs per hosted model, 840 per local model, 4,480 planned runs in total); scoring script and visualisations produced; first weekly progress report; scoring rules revised and all logs rescored; k=3 sensitivity check and 15-case failure analysis completed following supervisor review.")
bullet(doc, "November 2026: hard distractor suite generated (45 tasks, 5 distractor families) and evaluated on both hosted models; Macro rubric developed through three blind-rating rounds to the frozen v3; GLM judge calibrated on 20 human-adjudicated cases and run over the full Macro corpus; existing Macro logs mechanically rescored; paired hosted comparison produced; Streamlit demo built; results and discussion drafts written; second progress package assembled.")
bullet(doc, "December 2026: final report writing, code packaging with API keys removed, presentation slides and demonstration preparation.")

# ---------------- 6. Hardware and Software ----------------
h1(doc, "6. Hardware and Software Requirements")

h2(doc, "6.1 Hardware Requirements")
make_table(
    doc,
    ["Hardware", "Specification", "Usage"],
    [
        ["Computer", "MacBook Air, Apple M2, 8 GB unified memory", "Development, local model inference and evaluation"],
        ["Network", "Reliable internet connection", "Hosted API access (DeepSeek, Volcano Ark)"],
        ["Storage", "Approximately 20 GB used for models, frozen data and logs", "Code, snapshots and experimental logs"],
    ],
    caption="Table 10: Hardware used in this project.",
)

h2(doc, "6.2 Software Requirements")
bullet(doc, "Operating system: macOS.")
bullet(doc, "Programming language: Python 3.11.")
bullet(doc, "LLM platforms: DeepSeek API (deepseek-chat); Volcano Ark API (doubao-seed-2-1-lite-260915); Ollama (Qwen3-1.7B, Llama-3.2-3B); Volcano Ark chat completions endpoint for the GLM judge.")
bullet(doc, "Core libraries: NumPy, SciPy, pandas; arch for GARCH(1,1) volatility forecasting; scikit-learn evaluation utilities.")
bullet(doc, "Reporting and demo: matplotlib for figures; Streamlit for the demonstration interface; python-docx and ReportLab for report packaging.")
bullet(doc, "Version control: Git.")
bullet(doc, "Demonstration dependencies are listed in demo/requirements.txt; the demo runs without API keys.")

# ---------------- 7. References ----------------
h1(doc, "7. References")
refs = [
    "Bigeard, G., Nashold, L., Krishnan, R., & Wu, S. (2025, May 20). Finance Agent Benchmark: Benchmarking LLMs on real-world financial research tasks. arXiv preprint, arXiv:2508.00828. https://arxiv.org/abs/2508.00828",
    "Black, F., & Scholes, M. (1973). The pricing of options and corporate liabilities. Journal of Political Economy, 81(3), 637-654. https://www.jstor.org/stable/1831029",
    "Bollerslev, T. (1986, April). Generalized autoregressive conditional heteroskedasticity. Journal of Econometrics, 31(3), 307-327.",
    "Bubeck, S., Chandrasekaran, V., Eldan, R., et al. (2023, March 22). Sparks of artificial general intelligence: Early experiments with GPT-4. arXiv preprint, arXiv:2303.12712. https://arxiv.org/abs/2303.12712",
    "Cohen, J. (1960). A coefficient of agreement for nominal scales. Educational and Psychological Measurement, 20(1), 37-46.",
    "Cox, J. C., Ross, S. A., & Rubinstein, M. (1979). Option pricing: A simplified approach. Journal of Financial Economics, 7(3), 229-263.",
    "Guo, Y., Zhang, R., Lu, G., Guo, X., Jia, S., Yang, Z., & Zhang, L. (2025, May). BizFinBench: A business-driven real-world financial benchmark for evaluating LLMs. arXiv preprint, arXiv:2505.19457. https://arxiv.org/abs/2505.19457",
    "Li, H., Cao, Y., Yu, Y., et al. (2024). InvestorBench: A benchmark for financial decision-making tasks with LLM-based agent. arXiv preprint, arXiv:2412.18174. https://arxiv.org/abs/2412.18174",
    "Lopez-Lira, A., & Tang, Y. (2023). Can ChatGPT forecast stock price movements? Return predictability and large language models. arXiv preprint, arXiv:2304.07619. https://arxiv.org/abs/2304.07619",
    "Lu, J., Wang, K., Wang, Y., et al. (2026). FinToolBench: Evaluating LLM agents for real-world financial tool use. arXiv preprint, arXiv:2603.08262. https://arxiv.org/abs/2603.08262",
    "Peng, X., Qian, L., Wang, Y., et al. (2025, June). MultiFinBen: Benchmarking large language models for multilingual and multimodal financial application. arXiv preprint, arXiv:2506.14028. https://arxiv.org/abs/2506.14028",
    "Schick, T., Dwivedi-Yu, J., Dessi, R., et al. (2024). Toolformer: Language models can teach themselves to use tools. Advances in Neural Information Processing Systems (NeurIPS).",
    "Xiao, Y., Sun, E., Luo, D., & Wang, W. (2025, June 3). TradingAgents: Multi-agents LLM financial trading framework. arXiv preprint, arXiv:2412.20138. https://arxiv.org/abs/2412.20138",
    "Xie, Q., Han, W., Chen, Z., et al. (2024, February 20). FinBen: A holistic financial benchmark for large language models. Advances in Neural Information Processing Systems. arXiv preprint, arXiv:2402.12659. https://arxiv.org/abs/2402.12659",
    "Xie, Q., Han, W., Zhang, X., et al. (2023, June 8). PIXIU: A large language model, instruction data and evaluation benchmark for finance. arXiv preprint, arXiv:2306.05443. https://arxiv.org/abs/2306.05443",
    "Yao, S., Zhao, J., Yu, D., et al. (2023, March 10). ReAct: Synergizing reasoning and acting in language models. arXiv preprint, arXiv:2210.03629. https://arxiv.org/abs/2210.03629",
    "Yuan, X., Xu, H., Xu, S., Zou, C., & Xiong, J. (2026, February 27). TraderBench: How robust are AI agents in adversarial capital markets? arXiv preprint, arXiv:2603.00285. https://arxiv.org/abs/2603.00285",
]
for ref in refs:
    p = doc.add_paragraph(ref)
    p.paragraph_format.left_indent = Inches(0.4)
    p.paragraph_format.first_line_indent = Inches(-0.4)
    p.paragraph_format.space_after = Pt(6)
    for r in p.runs:
        r.font.name = "Times New Roman"; r.font.size = Pt(11)

doc.add_page_break()

# ---------------- Appendices ----------------
h1(doc, "Appendix A: Validation of the Dynamic Hedging Simulator")
body(doc, "The Monte Carlo dynamic delta-hedging simulator (simulate_dynamic_hedging) is used by the 15 dynamic Hedging tasks of the 280-task benchmark. A fixed random seed (seed = 42) guarantees that every run replays identical simulated paths, so the simulator's reference statistics are reproducible across models and repetitions. To validate its integration with the agent harness, a pilot was run on an at-the-money European call (S = 100, K = 100, T = 1.0, r = 0.05, sigma = 0.2): the agent correctly invoked the tool, extracted the structured JSON output, and reported the residual P&L standard deviation (pnl_std) as 2.1545. The remaining 85 Hedging tasks are static Greeks with closed-form ground truth, as described in Section 2.2.3.")

h1(doc, "Appendix B: Qualitative Failure-Mode Analysis")
make_table(
    doc,
    ["No.", "Task ID", "Model", "Error type"],
    [
        ["1", "am_0010", "Llama-3.2-3B", "Type error and parameter omission"],
        ["2", "hg_0063", "Llama-3.2-3B", "Type error"],
        ["3", "eu_0079", "Llama-3.2-3B", "Argument confusion"],
        ["4", "hg_0088", "Doubao-2.1-lite", "Tool substitution and fabricated formula"],
        ["5", "hg_0100", "Doubao-2.1-lite", "Arithmetic scaling"],
        ["6", "eu_0111", "Llama-3.2-3B", "Argument confusion"],
        ["7", "hg_0050", "Llama-3.2-3B", "Type error (passed strings)"],
        ["8", "eu_0065", "Llama-3.2-3B", "Type error (passed strings)"],
        ["9", "hg_0035", "Llama-3.2-3B", "Type error (passed strings)"],
        ["10", "hg_0099", "Llama-3.2-3B", "Other hallucination"],
    ],
    caption="Table B1: Ten inspected failure cases (from 15 manually inspected high-error traces).",
)
body(doc, "Trace 1 - Data-type hallucination and parameter omission (Llama-3.2-3B, am_0010, American put). Prompt included S=114.33, K=80.18, r=0.0439, sigma=0.1574. The agent called american_pricer(S='114', K='80', T='0', r='0', sigma='0'): S and K passed as strings, and T, r and sigma replaced by zero. The resulting MAPE exceeded 100,000%; the run is retained in failure accounting as an invalid-MAPE case.")
body(doc, "Trace 3 - Stochastic unit-conversion error (DeepSeek-V3, mac_0002, 50 bp rate hike). Runs 2 and 3 passed r_new = 0.0799 instead of 0.0349 (50 bp converted as 500 bp) and both returned -1.0665 against the ground truth of -0.1114; runs 0, 1 and 4 passed the correct r_new = 0.0349 and returned -0.1114. The audited single source of the 857.7% worst-run stability figure.")
body(doc, "Trace 2 - Tool substitution and fabricated formula (Doubao-2.1-lite, hg_0088, Vega). Prompt: compute the Black-Scholes vega with S=114.42, K=86.71. The agent called bs_gamma (wrong tool) and, instead of retrying with bs_vega, fabricated the relationship Vega = S^2 * sigma * sqrt(T) * Gamma, reporting 2.1484 as the final answer (MAPE 201.51%, excluded from median statistics by the validity rule).")

h1(doc, "Appendix C: Macro Rubric v3 Summary")
body(doc, "The frozen rubric scores each Macro case on six dimensions. Tool selection (0-1): a valid implementation of the old/new prices, including compute_macro_delta, two bs_price calls or an equivalent Black-Scholes path; wrong-tool or no-tool responses score 0; a later-corrected malformed call or rounding difference does not reduce the score. Argument correctness (0-1): both old and new states contain correct S, K, T, r, sigma and option type with correct units and unchanged parameters held unchanged; explicit unit rules fix 25 bps = 0.0025 and 50 bps = 0.0050, and rate shocks change r while volatility shocks change sigma. Final-answer correctness (0-1): the new-minus-old price change with correct direction within a tolerance of 0.01. Economic reasoning (0-3): complete, mainly correct, partial, or absent explanation of the shock, transmission mechanism, price effect and at least one limitation. Tool invocation (0-3) and risk communication (0-3) follow the same anchored style; the full descriptor text is frozen in macro_rubric_v3.md and the three-round rating artefacts are retained. The judge prompt itself (six-dimension instruction plus JSON output schema) is embedded in run_macro_judge_full.py, and macro_rubric_v3.md holds the anchored descriptors; both files are retained with the submission so a marker can re-run the judge.")

h1(doc, "Appendix D: k = 3 versus k = 5 Sensitivity Check")
make_table(
    doc,
    ["Model", "Category", "k=5 MAPE median (%)", "k=3 MAPE median (%)", "k=5 tool acc (%)", "k=3 tool acc (%)", "k=5 latency (s)", "k=3 latency (s)"],
    [
        ["DeepSeek-V3", "European", "0.0004", "0.0004", "100.0", "100.0", "2.24", "2.26"],
        ["DeepSeek-V3", "American", "0.0003", "0.0003", "100.0", "100.0", "2.29", "2.30"],
        ["DeepSeek-V3", "Hedging", "0.0056", "0.0056", "100.0", "100.0", "4.35", "4.33"],
        ["DeepSeek-V3", "Macro", "0.0006", "0.0008", "100.0", "100.0", "4.27", "4.30"],
        ["Doubao-2.1-lite", "European", "0.0004", "0.0004", "100.0", "100.0", "5.82", "5.81"],
        ["Doubao-2.1-lite", "American", "0.0003", "0.0003", "100.0", "100.0", "8.88", "7.12"],
        ["Doubao-2.1-lite", "Hedging", "0.0056", "0.0056", "100.0", "100.0", "15.09", "15.03"],
        ["Doubao-2.1-lite", "Macro", "0.0001", "0.0001", "100.0", "100.0", "20.46", "20.76"],
    ],
    caption="Table D1: k = 3 versus k = 5 comparison (fixed rule: first three completed runs per task; selection not score-based).",
    font_size=8,
)
body(doc, "Median MAPE and Tool Accuracy are identical in every model-category combination; the only notable difference is the Doubao American mean latency (8.88 s to 7.12 s). The main trends are unchanged, supporting the k = 5 / k = 3 repetition split documented in Table 2. Reproducing script: run_k3_sensitivity.py.")

h1(doc, "Appendix E: Hosted Separation Analysis Artefacts")
body(doc, "The zero-cost separation analyses of Section 3.1.3 are reproduced by hosted_separation/analyze_hosted_separation.py, which writes repetition_stability.csv, tolerance_tightening.csv and call_behaviour_fingerprint.csv. The manual audit of DeepSeek's twelve Macro inconsistency tasks is reproduced by hosted_separation/audit_deepseek_inconsistency.py, which writes deepseek_macro_inconsistency_audit.csv. The audit classified eleven tasks as last-digit rounding and one task (mac_0002) as the audited 500-bp conversion error described in Sections 3.1.2 and 3.1.6.")

doc.save(str(OUT))
print("Saved:", OUT)
