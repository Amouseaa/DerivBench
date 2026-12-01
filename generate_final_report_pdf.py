# DerivBench Final Report — PDF generator with hosted-separation findings integrated
# Output: ~/Desktop/EMIA4991/DerivBench_Final_Report_draft1.pdf
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image,
    PageBreak, KeepTogether,
)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.platypus.tables import TableStyle as TSTableStyle

ROOT = Path(__file__).parent
FIG = ROOT / "figures"
PKG = ROOT / "research_package" / "figures"
OUT = Path("/tmp/DerivBench_Final_Report_draft1.pdf")
OUT.parent.mkdir(parents=True, exist_ok=True)

styles = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=styles["Normal"], fontName="Times-Roman",
                      fontSize=11, leading=15.5, spaceAfter=8, alignment=4)
BULLET = ParagraphStyle("bullet", parent=BODY, leftIndent=18, bulletIndent=6, spaceAfter=5)
NUM = ParagraphStyle("num", parent=BODY, leftIndent=18, bulletIndent=6, spaceAfter=5)
H1 = ParagraphStyle("h1", parent=styles["Heading1"], fontName="Times-Bold",
                    fontSize=16, leading=20, spaceBefore=14, spaceAfter=8, textColor=colors.black)
H2 = ParagraphStyle("h2", parent=styles["Heading2"], fontName="Times-Bold",
                    fontSize=13.5, leading=18, spaceBefore=12, spaceAfter=6, textColor=colors.black)
H3 = ParagraphStyle("h3", parent=styles["Heading3"], fontName="Times-Bold",
                    fontSize=12, leading=16, spaceBefore=10, spaceAfter=5, textColor=colors.black)
CAP = ParagraphStyle("cap", parent=BODY, fontSize=9.5, alignment=1, spaceBefore=2, spaceAfter=10)
REF = ParagraphStyle("ref", parent=BODY, fontSize=10, leading=13,
                     firstLineIndent=-24, leftIndent=24, spaceAfter=5)
TITLE = ParagraphStyle("title", parent=BODY, fontSize=17, leading=22, alignment=1,
                       fontName="Times-Bold", spaceAfter=4)
SUB = ParagraphStyle("sub", parent=BODY, fontSize=13, leading=18, alignment=1)


BODYLEFT = ParagraphStyle("bodyleft", parent=BODY, alignment=0)


def h1(t): return Paragraph(t, H1)
def h2(t): return Paragraph(t, H2)
def h3(t): return Paragraph(t, H3)
def body(t): return Paragraph(t, BODY)
def bullet(t): return Paragraph(t, BULLET, bulletText="•")
_num_counter = [0]
def numitem(t):
    _num_counter[0] += 1
    return Paragraph(t, NUM, bulletText=f"{_num_counter[0]}.")
def reset_num():
    _num_counter[0] = 0


def table(header, rows, caption=None, fs=7.5, colWidths=None, keep=False):
    data = [[Paragraph(f"<b>{h}</b>", ParagraphStyle("th", fontName="Times-Bold", fontSize=fs, leading=fs+2, alignment=1)) for h in header]]
    for row in rows:
        data.append([Paragraph(str(v), ParagraphStyle("td", fontName="Times-Roman", fontSize=fs, leading=fs+2)) for v in row])
    t = Table(data, hAlign="CENTER", repeatRows=1, colWidths=[w * inch for w in colWidths] if colWidths else None)
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D9E2F3")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]))
    out = [t]
    if caption:
        out.append(Paragraph(caption, CAP))
    return [KeepTogether(out)] if keep else out


def figure(path, caption, width=6.1):
    from PIL import Image as PILImage
    w_px, h_px = PILImage.open(str(path)).size
    h = width * inch * h_px / w_px
    max_h = 6.4 * inch
    if h > max_h:                      # 过高的图按高度反算宽度
        width = width * max_h / h
        h = max_h
    img = Image(str(path), width=width * inch, height=h)
    return [img, Paragraph(caption, CAP)]


def header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Times-Roman", 9)
    canvas.drawCentredString(A4[0] / 2, 0.45 * inch, f"{canvas.getPageNumber()}")
    canvas.restoreState()


# ---------------- Table of contents ----------------
TOCHEAD = ParagraphStyle("tochead", parent=H1, fontSize=15, alignment=0,
                         spaceBefore=0, spaceAfter=9)
TOC0 = ParagraphStyle("TOC0", fontName="Times-Bold", fontSize=10.5, leading=13.5,
                      spaceBefore=7, spaceAfter=0, leftIndent=0, alignment=0)
TOC1 = ParagraphStyle("TOC1", fontName="Times-Roman", fontSize=10, leading=12.5,
                      leftIndent=18, alignment=0)
TOC2 = ParagraphStyle("TOC2", fontName="Times-Roman", fontSize=9.5, leading=11.5,
                      leftIndent=36, alignment=0)


class TOCDoc(SimpleDocTemplate):
    """Collects h1/h2/h3 headings into the table of contents."""

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph):
            lvl = {"h1": 0, "h2": 1, "h3": 2}.get(flowable.style.name)
            if lvl is not None:
                key = "h%s" % self.seq.nextf("heading")
                self.canv.bookmarkPage(key)
                self.notify("TOCEntry", (lvl, flowable.getPlainText(), self.page, key))


toc = TableOfContents()
toc.levelStyles = [TOC0, TOC1, TOC2]
toc.dotsMinLevel = 1
toc.tableStyle = TSTableStyle([
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("LEFTPADDING", (0, 0), (-1, -1), 0),
    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ("TOPPADDING", (0, 0), (-1, -1), 0),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
])
toc.rightColumnWidth = 34


story = []

# ---------------- Cover ----------------
for _ in range(5):
    story.append(Spacer(1, 20))
story.append(Paragraph("The Hong Kong University of Science and Technology", TITLE))
story.append(Paragraph("EMIA 4991 - Interdisciplinary Capstone Project", SUB))
story.append(Spacer(1, 16))
story.append(Paragraph("DerivBench: A Reproducible Benchmark for Evaluating LLM Agents on Derivatives Tool-Use and Hedging (EMIA-DMCA-12)", TITLE))
story.append(Spacer(1, 60))
story.append(Paragraph("Final Report", TITLE))
story.append(Spacer(1, 80))
story.append(Paragraph("HUANG Liangshuang (SID: 21035747)", SUB))
story.append(PageBreak())

# ---------------- Table of Contents ----------------
story.append(Paragraph("Table of Contents", TOCHEAD))
story.append(toc)
story.append(PageBreak())

# ---------------- 1. Introduction ----------------
story += [h1("1. Introduction"), h2("1.1 Background")]
story += [body("Large Language Models (LLMs) have gradually demonstrated noticeable capabilities across specialized domains. Within finance, studies have shown the potential of advanced LLMs such as GPT-4 on financial text analysis and prediction tasks (Lopez-Lira & Tang, 2023; Xie et al., 2023). However, as LLMs move from passive question-answering to active, agentic workflows - where they autonomously invoke tools, execute computations and make decisions - the need for rigorous evaluation becomes apparent. In derivatives work in particular, an agent must do more than recall knowledge: it must extract numerical parameters from natural-language scenarios, select the correct pricing tool, supply correctly typed arguments and integrate tool outputs into a final answer. Errors at any of these steps produce financially meaningless results even when the underlying model appears to select the right tool.")]
story += [body("Existing financial benchmarks do not test this combination. Most evaluate reading comprehension, sentiment or classification over fixed datasets, rely on live market data or third-party APIs whose outputs cannot be analytically verified, and typically compare only two models. Among the benchmarks reviewed, none combines (1) quantitative tool-use evaluation, (2) mathematically grounded ground truth and (3) full reproducibility. DerivBench was designed to fill this gap for derivatives pricing, hedging-related Greeks computation and macroeconomic shock interpretation. A further design goal, motivated by early results in which both hosted models scored near ceiling, is that the benchmark must remain informative when aggregate accuracy saturates: DerivBench therefore complements accuracy with repetition stability, tolerance sensitivity and call-behaviour fingerprints, so that near-ceiling models can still be separated on run-stability and deployment dimensions.")]
story += [h2("1.2 Objectives")]
reset_num()
story += [body("The project is guided by one research question: how can we design a reproducible benchmark to evaluate LLM-based agents on quantitative derivatives tool-use, including pricing, hedging and macroeconomic interpretation? The question decomposes into two sub-questions: (1) Accuracy: how accurately can LLM agents invoke pricing functions (Black-Scholes) and volatility models with correct parameter extraction? (2) Robustness: how consistently do these agents perform across repeated runs and under realistic prompt complications (hard distractors)? The project delivers:")]
story += [numitem("A 280-task parametric benchmark suite with closed-form ground truth, plus a 45-task hard distractor robustness suite.")]
story += [numitem("A standardized agent harness with structured interaction logging that supports both primary scoring and zero-cost post-hoc discriminators (stability, tolerance and behaviour analyses).")]
story += [numitem("A four-model capability-ladder evaluation, a frozen six-dimension Macro rubric with inter-rater reliability statistics, and a calibrated LLM judge.")]
story += [numitem("A separation framework for near-ceiling hosted models: repetition stability, tolerance tightening and call behaviour fingerprints.")]
story += [numitem("A Streamlit demonstration package that reproduces all results without live API calls.")]
story += [h2("1.3 Literature Review")]
story += [body("FinBen (Xie et al., 2024) demonstrates that a benchmark's statistical power depends on task diversity and difficulty stratification: without difficulty-aware selection, easy tasks dominate and mask model weaknesses. FinToolBench (Lu et al., 2026) establishes a unified harness that decouples agent implementation from tool execution and instruments the agent's decision process through structured logs, evaluating across multiple dimensions. TraderBench (Yuan et al., 2026) reveals the core reproducibility challenge of market-scenario benchmarks tied to historical time windows, motivating data-freezing protocols. Table 1 compares existing benchmarks with DerivBench on the three defining dimensions.")]
story += table(["Benchmark", "Tool-Use", "Math Ground Truth", "Reproducible"], [
    ["FinBen (Xie et al., 2024)", "No", "No (human-annotated)", "Yes (fixed datasets)"],
    ["FinToolBench (Lu et al., 2026)", "Yes", "No (API-dependent)", "No (API drift)"],
    ["TraderBench (Yuan et al., 2026)", "Partial", "No (historical returns)", "No (time-window dependent)"],
    ["InvestorBench (Li et al., 2024)", "No", "No (human judgment)", "Yes (fixed datasets)"],
    ["BizFinBench (Guo et al., 2025)", "No", "No (human-annotated)", "Yes (fixed datasets)"],
    ["MultiFinBen (Peng et al., 2025)", "No", "No (human-annotated)", "Yes (fixed datasets)"],
    ["DerivBench (this project)", "Yes", "Yes (Black-Scholes)", "Yes (frozen snapshots)"],
], caption="Table 1: Positioning of DerivBench against existing financial benchmarks.")
story += [body("Three methodological inspirations were adopted directly: difficulty stratification and balanced instance allocation from FinBen; standardized interfaces, isolated execution, structured logging and multi-dimensional scoring from FinToolBench; and decoupling of data collection from evaluation execution via a frozen, versioned market-data snapshot from the forecasting-benchmark literature. The Black-Scholes framework (Black & Scholes, 1973) provides the mathematically exact foundation for ground truth, and the ReAct formulation (Yao et al., 2023) structures the agent interaction loop.")]
story += [PageBreak()]

# ---------------- 2. Methodology ----------------
story += [h1("2. Methodology"), h2("2.1 Design"), h3("2.1.1 Parametric Task Generation")]
story += [body("The core suite contains 280 tasks across four categories. European option pricing (120 tasks) samples S, K from U(80,120), T from U(0.1,1.0), r from U(0.01,0.06) and sigma from U(0.15,0.40), with ground truth computed by the closed-form Black-Scholes formula. American option tasks (30 tasks) are American puts whose prompts explicitly signal the early-exercise right; ground truth uses a Cox-Ross-Rubinstein (CRR) binomial tree (Cox, Ross & Rubinstein, 1979). The early-exercise premium was verified on all 30 tasks by re-pricing each one as a European option under identical CRR settings (N = 200, reproducing the frozen ground truth exactly): the premium ranges from USD 0.0000 to 1.2523 with a median of 0.2289, and 24 of 30 tasks carry a premium of at least 1% of the European value (median 1.95%, maximum 11.19%). The six exceptions (am_0007, am_0009, am_0017, am_0027, am_0028, am_0029; premium 0.47-0.96%) therefore test tool selection and parameter extraction rather than early-exercise magnitude, and am_0010 (European value USD 0.0018, premium USD 0.0001) is retained only as a near-zero-reference case. The category is thus a tool-use and parameter-extraction test with an economically visible exercise premium in most, but not all, tasks. Hedging tasks (100 tasks) comprise 40 Delta, 15 Gamma, 15 Vega, 15 Theta and 15 dynamic delta-hedging tasks under varied volatility regimes, so dynamic hedging is included in the benchmark; the dynamic tasks are executed with a seeded Monte Carlo simulator as described in Section 2.2.3. Macro tasks (30 tasks) present templated rate and volatility shocks in explicit and semi-explicit prompt forms, requiring the agent to price an option before and after the shock and report the change.")]
story += [body("A supplementary hard distractor suite contains 45 additional tasks (15 per category for European, American and Hedging), embedding five families of realistic complications: compound unit expressions, implicit rate extraction from bond yields, implicit time expressions, spot recovery from a stated return, and strike recovery from moneyness; the American and Hedging variants add cached-versus-live quote framing, bid-ask spread plus stale quote, Greek selection from a stated requirement and volatility quoted in basis points.")]
story += [h3("2.1.2 Financial Toolkit")]
story += [body("The toolkit is a fixed set of deterministic, black-box Python functions: bs_price(), bs_delta(), bs_gamma(), bs_vega() for exact European pricing and Greeks; garch_forecast() via the arch library (Bollerslev, 1986); american_pricer() implemented as a CRR binomial tree with N = 200 steps; and the Monte Carlo dynamic delta-hedging simulator (simulate_dynamic_hedging), which serves the 15 dynamic Hedging tasks under a fixed random seed for reproducibility (Section 2.2.3, Appendix A). Because American options have no closed-form solution, the binomial approximation error was quantified to separate tool error from agent error: using N = 10,000 steps as the reference price (6.0903), the default N = 200 setting yields an absolute error of approximately 0.0039, while parameter-extraction errors made by LLMs typically produce absolute price errors exceeding 1.0, so tool approximation error is negligible relative to agent error.")]
story += [h3("2.1.3 Agent Harness and Protocol")]
story += [body("All models are accessed through a single standardized function-calling interface. The harness implements a ReAct-style loop (Yao et al., 2023) with a maximum of 3 tool-call turns per task; on the third turn the harness prompts for a final response, and failure to output an answer is marked incorrect. Malformed tool calls are caught and returned to the agent as error messages, allowing one retry. A fixed system prompt and parameter schema are applied uniformly across models so that observed differences reflect model capability rather than harness variation.")]
story += [body("A central design decision is that the harness records structured JSON logs of every turn, tool call, argument, tool output, parsed answer, ground truth, MAPE and elapsed time for every run. Beyond supporting the primary scoring, this log design is what makes the post-hoc separation analyses of Section 3.1.3 possible at zero cost: repetition-stability, tolerance-tightening and call-behaviour discriminators are all recomputed from the same frozen logs without any new model runs. The harness was therefore designed not only to score answers but to preserve the evidence needed to diagnose how the answers were produced.")]
story += [body("All market data comes from a frozen, versioned snapshot of S&amp;P 500 (^GSPC) daily history (1970-01-02 to 2026-06-26; 14,243 daily closes, i.e. 14,242 daily returns) obtained via kagglehub; no live API calls occur during evaluation, eliminating API drift and temporal non-stationarity.")]
story += [h2("2.2 Implementation"), h3("2.2.1 Model Selection and Substitutions")]
story += [body("The evaluation follows a four-model capability ladder spanning deployment configurations: DeepSeek-V3 as the strong hosted baseline; Doubao-2.1-lite as a second hosted cross-validation point; and Qwen3-1.7B and Llama-3.2-3B as local open-weight models run through Ollama. Two substitutions were made against the original proposal and are documented for transparency. First, Gemini Flash was replaced by Doubao-2.1-lite due to VPN and API cost barriers: at an estimated 2,000 input and 500 output tokens per call across roughly 1,400 calls per hosted model (about 2,800 calls across both hosted models), Gemini 2.5 Flash would cost approximately USD 2.59 while Doubao-2.1-lite costs approximately CNY 4.13 (about USD 0.58), roughly 22% of the Gemini token expense. Second, the planned approximately-8B local models were reduced to Qwen3-1.7B and Llama-3.2-3B because memory pressure and swap on the 8 GB test machine made 8B inference impractical at the required repetition counts. A corresponding limitation is acknowledged: model size, model family, quantisation and runtime environment vary together across the ladder, so observed differences should not be attributed to parameter count or local deployment alone.")]
story += [h3("2.2.2 Setup and Configuration")]
story += table(["Item", "Configuration"], [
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
    ["Data snapshot", "Frozen S&amp;P 500 daily history, 1970-01-02 to 2026-06-26 (14,243 closes), versioned"],
    ["Test dates", "Baseline suite 14 October - 11 November 2026; hard distractor suite 11 November 2026 (UTC timestamps in the run logs)"],
], caption="Table 2: Setup and configuration summary.")
story += [h3("2.2.3 Planned versus Implemented Scope, and Scoring Revision")]
story += [body("The 100-task Hedging category comprises 40 Delta, 15 Gamma, 15 Vega, 15 Theta and 15 dynamic delta-hedging tasks, so dynamic hedging is indeed part of the implemented benchmark. The 85 static Greeks tasks carry closed-form ground truth. The 15 dynamic tasks are executed with the GBM-based Monte Carlo simulator under a fixed random seed (seed = 42) so that every run replays identical paths; the seeded simulator's hedge P&amp;L statistics serve as reproducible reference values (validation in Appendix A). The neural-network American-option approximator planned in the proposal was likewise replaced by the CRR binomial tree (N = 200) described in Section 2.1.2; because the evaluation tests whether an agent invokes the tool correctly, tool quality is held constant across models. Two constraints shaped this composition: Monte Carlo simulation multiplies per-task latency, which limited the dynamic share to 15 tasks at the required repetition counts, and path-dependent simulation yields seeded-approximate rather than analytical references, which is acknowledged as a limitation in Section 3.2. The dynamic sub-category therefore measures whether an agent can reproduce the toolkit's seeded hedge statistics - the residual P&L standard deviation and mean P&L - rather than the economic value of hedging as a strategy; no unhedged-position baseline is computed or scored, and a hedged-versus-unhedged dispersion comparison is outside the scope of this evaluation.")]
story += [body("Scoring rules were revised once during the project and then frozen. Before revision, Tool Accuracy checked only whether the correct tool name was invoked, which produced a misleading 100% for Llama. After revision, Tool Accuracy requires correct tool selection and correct arguments, with a strict numerical tolerance of 1e-4 applied to all extracted parameters (S, K, T, r, sigma). For Macro tasks, two bs_price calls (old and new state) are accepted as a valid equivalent implementation; correctness additionally verifies the baseline and shocked parameters, correct unit conversion (e.g., 25 basis points = 0.0025), unchanged inputs, and the final price change and its direction within a tolerance of 0.01. All existing logs for all models were rescored under the frozen rule; no model reruns were required. All result tables in this report use the revised, frozen rule.")]
story += [h3("2.2.4 Macro Rubric v3 and LLM Judge")]
story += [body("Macro scoring uses a frozen six-dimension rubric. Three mechanical dimensions are binary (0-1): tool selection, argument correctness and final-answer correctness. Three qualitative dimensions are 0-3 anchored scales: economic reasoning, tool invocation and risk communication. The rubric was frozen after three pilot blind-rating rounds between two independent human raters, with adjudication of disagreements. Table 3 reports the final-round inter-rater statistics on 20 double-scored cases.")]
story += table(["Dimension", "N cases", "Exact agreement", "Cohen's kappa (linear-weighted for 0-3 dims)", "Weighting"], [
    ["Tool selection (0-1)", "20", "75.0%", "0.000", "unweighted"],
    ["Argument correctness (0-1)", "20", "95.0%", "0.894", "unweighted"],
    ["Final answer (0-1)", "20", "100.0%", "1.000", "unweighted"],
    ["Economic reasoning (0-3)", "20", "90.0%", "0.925", "linear"],
    ["Tool invocation (0-3)", "20", "60.0%", "0.589", "linear"],
    ["Risk communication (0-3)", "20", "70.0%", "0.792", "linear"],
], caption="Table 3: Macro rubric v3 final-round inter-rater agreement (20 double-scored cases).", fs=7.5, colWidths=[2.05,0.55,0.95,2.05,0.8], keep=True)
story += [body("The tool-selection kappa of 0.000 with 75% agreement reflects a ceiling effect: nearly all pilot responses selected a valid tool, leaving almost no variance to agree upon. Argument correctness, final answer, economic reasoning and risk communication meet or approach the proposed reliability threshold (kappa >= 0.70); tool invocation agreement (kappa = 0.589) falls below the threshold and is reported as a known limitation. A GLM-based LLM judge (glm-5-2-260617, temperature 1.0, JSON output mode) was then calibrated against 20 human-adjudicated cases before scoring the full corpus: in the calibrated pilot the judge reached 90% exact agreement with the human-adjudicated scores for economic reasoning (weighted kappa 0.926, linear weights, the same weighting convention as Table 3), 60% for tool invocation (0.689) and 80% for risk communication (0.819). These judge-versus-human agreement statistics are distinct from the human third-round inter-rater reliabilities of Table 3 and are reported separately to avoid conflating the two. Judge tool-invocation scores are therefore treated as auxiliary labels anchored to the mechanical checks, while economic-reasoning and risk-communication scores are reported as GLM-assisted qualitative results validated against human adjudication.")]
story += [h3("2.2.5 Run Coverage")]
story += [body("Run accounting distinguishes planned runs from valid, scored runs. Each hosted model was planned for 1,400 baseline runs (280 tasks x 5 repetitions) and each local model for 840 (280 tasks x 3), giving 4,480 planned runs in total across the four models. Valid, scored runs per model and category are reported in Table 4. All hosted baseline runs completed as planned except two DeepSeek Macro runs excluded from MAPE by the invalid-value rule. Local-model coverage gaps are concentrated in Hedging and Macro: Qwen3-1.7B completed 259/300 Hedging runs and 62/90 Macro runs; Llama-3.2-3B completed 326/360 European, 81/90 American, 143/300 Hedging and 51/90 Macro runs. The three missing Qwen Macro runs (mac_0021 run 1, mac_0025 run 2, mac_0030 run 1) are reported separately and were not assigned zero qualitative scores.")]
story += [h3("2.2.6 Reproducibility and the k = 3 Sensitivity Check")]
story += [body("To verify that the different repetition counts (k = 5 hosted, k = 3 local) do not drive the observed trends, a fixed-rule sensitivity check was applied to the hosted logs: for each task, the first three completed runs (run indices 0-2) were selected - selection is not score-based - and category-level aggregates were recomputed and compared with the five-run results. Across all eight model-category combinations, the median MAPE and Tool Accuracy are identical between k = 3 and k = 5; the only notable difference is the Doubao American mean latency (8.88 s at k = 5 versus 7.12 s at k = 3, caused by a few slow runs outside the first three). The main conclusions are therefore insensitive to the repetition count; k = 5 is retained for hosted models to stabilize variance estimates. The full comparison table appears in Appendix D.")]
story += [h2("2.3 Testing")]
story += [body("The toolkit functions are covered by unit tests verifying Black-Scholes values against known analytical cases and CRR convergence behaviour. The dynamic hedging simulator was validated end-to-end through the agent harness with a fixed seed (Appendix A). A 10-task end-to-end pilot validated the harness before full evaluation. The GLM judge was smoke-tested on a small set before the full corpus run.")]
story += [h2("2.4 Evaluation")]
story += [body("For pricing-type categories the primary metric is MAPE against closed-form ground truth. Because percentage errors explode when reference prices or Greeks approach zero, three complementary measures are reported: median MAPE, the 90th percentile (P90) of MAPE, and mean absolute error (MAE). No task has a zero reference value: the smallest |ground truth| in the suite is USD 0.00016 (hg_0077), so MAPE is computed for every parsed answer as |predicted - ground truth| / |ground truth| x 100 and the division-by-zero case never arises. Because 43 of 280 tasks have |ground truth| below USD 0.05, small absolute errors become large percentages there; these tasks are not dropped, they are handled by the validity rule below. MAPE values above 100% are treated as invalid for median and percentile statistics but retained in failure-rate accounting; the invalid-MAPE rate is reported separately from the parse-failure rate. As a check that this rule does not drive the headline numbers, a floored variant using |predicted - ground truth| / max(|ground truth|, 0.05) leaves every model-category median unchanged except Llama-3.2-3B Hedging (81.39% to 72.79%). Tool Accuracy uses the frozen strict rule of Section 2.2.3. Latency follows the definition in Table 2. For the distractor suite, results are compared at the category level between the 280-task baseline aggregates and the 45-task distractor suite; because distractor tasks do not carry a base_task_id, this is a suite-level matched-category comparison rather than exact task-pair matching, and it is labelled as such wherever reported. Macro tasks additionally receive the six-dimension rubric scores of Section 2.2.4. Categories are reported separately and are never pooled into a single score; where a cross-category figure appears it is an unweighted per-category summary, so the category sizes (120 European, 30 American, 100 Hedging, 30 Macro) act as within-category sample sizes rather than as weights.")]
story += [body("The scoring tolerance is treated as a parameter rather than a constant: the final-answer tolerance (default 0.01) and the argument-match tolerance (default 1e-4) can be tightened post hoc on the frozen logs. Section 3.1.3 shows that tolerance tightening acts as a difficulty knob that separates models which are indistinguishable at the default tolerance - a property enabled directly by the structured-log design of Section 2.1.3.")]
story += [PageBreak()]

# ---------------- 3. Discussion ----------------
story += [h1("3. Discussion"), h2("3.1 Results and Analysis"), h3("3.1.1 Baseline Four-Model Results")]
story += [body("Table 4 summarises the 280-task baseline evaluation. The four models separate into two clear tiers. Both hosted models are near ceiling across all four categories: valid-run coverage is essentially complete, median MAPE is at or below 0.006% in every category, and Tool Accuracy is 100% everywhere except DeepSeek Macro (98.67%). Qwen3-1.7B forms an intermediate tier: it handles standard European and American pricing at hosted-level accuracy but degrades sharply on Hedging (12.33% failure rate, 13.67% invalid MAPE) and collapses on Macro (31.11% invalid MAPE, Tool Accuracy 65.56%). Llama-3.2-3B occupies the lowest tier: even where it completes runs, its median MAPE is 96.09% on European, 100% on American and 81.39% on Hedging, with Tool Accuracy between 0% and 10.56% under the strict rule - systematic parameter hallucination rather than occasional outliers, as the P90 of 100% in most categories shows.")]
story += table(["Model", "Category", "Valid runs", "Fail. rate (%)", "Inv. MAPE (%)", "MAPE med. (%)", "MAPE P90 (%)", "MAE", "Tool acc (%)", "Latency (s)"], [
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
    ["Qwen3-1.7B (k=3)", "Macro", "62/90", "3.33", "31.11", "0.0705", "90.08", "0.4166", "65.56", "127.92"],
    ["Llama-3.2-3B (k=3)", "European", "326/360", "0.83", "9.44", "96.09", "100.0", "7.4948", "10.56", "9.22"],
    ["Llama-3.2-3B (k=3)", "American", "81/90", "7.78", "10.00", "100.0", "100.0", "11.10", "1.11", "9.99"],
    ["Llama-3.2-3B (k=3)", "Hedging", "143/300", "1.33", "52.33", "81.39", "99.50", "5.17", "9.00", "23.40"],
    ["Llama-3.2-3B (k=3)", "Macro", "51/90", "0.00", "43.33", "93.68", "100.0", "2.16", "0.00", "23.79"],
], caption="Table 4: Baseline evaluation results and run coverage (revised frozen scoring rule; local models k = 3).", fs=8.0,
   colWidths=[1.14, 0.62, 0.60, 0.58, 0.64, 0.62, 0.62, 0.54, 0.60, 0.64])
story += [body("The pricing-versus-Greeks contrast is one of the two clearest capability findings: every model except Llama prices vanilla options essentially perfectly, while Greeks computation under multi-step prompts and near-zero reference values exposes failure modes (Section 3.1.6). The second finding is the gap between tool-name selection and numerical accuracy, analysed through interaction traces: Llama frequently selects the correct tool by name but supplies hallucinated arguments, which is exactly why the revised strict Tool Accuracy was necessary.")]
story += figure(FIG / "fig1_mape_comparison.png", "Figure 1: Median MAPE by model and category (baseline suite). Logarithmic y-axis (log10); no plotted category median is zero (the smallest is 0.0001%), so no value is clipped to an axis floor.", width=5.65)
story += figure(FIG / "fig3_tool_accuracy.png", "Figure 2: Tool Accuracy (tool name plus strict argument correctness) by model and category.", width=5.65)
story += figure(FIG / "fig2_latency_vs_mape.png", "Figure 3: Latency versus error across the four models (tested configurations).", width=5.65)

story += [h3("3.1.2 Hosted Pair Comparison: Accuracy, Latency and Stability")]
story += [body("DeepSeek-V3 and Doubao-2.1-lite are near-identical on final Macro accuracy (mechanical correctness 98.67% versus 100.00%), so aggregate accuracy cannot separate them. The operational contrasts are latency, call-level error profiles and - most sharply - repetition stability. Across all 150 paired Macro runs, DeepSeek was faster in 150/150 pairs, with a median of 4.240 s (P90 4.724 s) against a Doubao median of 18.763 s (P90 27.239 s), a paired median latency ratio of 4.433. Call-quality errors differ in kind and must be reported as separate categories - format/API call errors versus valid-format argument errors. In the 150 paired Macro logs, DeepSeek recorded zero format/API call errors but two argument errors (the mac_0002 conversion failures analysed below), and did not recover after the error; Doubao recorded one argument error and one format/API call error (mac_0024 run 4: one malformed call, then a corrected retry producing the exact ground-truth value) and recovered from both. The most defensible summary is therefore that Doubao's Macro numeric accuracy is marginally higher (100.00% versus 98.67% final-answer accuracy), DeepSeek's latency is significantly lower, and the two models' log-recorded call-error types differ, with no single model dominating all call-quality metrics. Because token usage and API expenditure were not measured, no cost-optimality claim is made.")]
story += figure(PKG / "deepseek_doubao_paired_latency.png", "Figure 4: Paired hosted latency contrast in the Macro logs.")
story += [body("Repetition stability separates the two models more sharply than aggregate accuracy. Under temperature 0.3, both hosted models are fully deterministic on single-step pricing tasks: across European, American and Hedging, zero tasks show cross-run answer variation and the answer standard deviation is exactly 0 for both models. On Macro tasks, cross-run discrepancies occur for both models, but with a four-order-of-magnitude difference in severity:")]
story += table(["Model", "Macro tasks with cross-run discrepancy", "Worst single-run relative error", "Nature of discrepancy"], [
    ["DeepSeek-V3", "12 / 30", "857.7%", "1 task with large deviation (2 runs); 11 tasks last-digit rounding only"],
    ["Doubao-2.1-lite", "13 / 30", "0.062%", "All discrepancies last-digit rounding"],
], caption="Table 5: Macro repetition stability, hosted models (k = 5, temperature 0.3).")
story += [body("A manual audit of all twelve DeepSeek inconsistency cases traced the single large-deviation task to a concrete, randomly recurring arithmetic failure. In mac_0002 (a 50-basis-point rate hike with the conversion note '1 basis point = 0.0001' included in the prompt), 2 of 5 runs passed r_new = 0.0799 instead of the correct 0.0349 - converting the 50 bp shock as 500 bp, a factor-of-ten magnitude error - and both runs produced the identical wrong answer of -1.0665 against a ground truth of -0.1114 (relative error 857.7%). The same task produced three correct runs with r_new = 0.0349, so the failure is a stochastic unit-conversion mistake, not a systematic bias. The remaining eleven flagged tasks deviate only at the fourth decimal place (worst relative error below 0.05%). Doubao's thirteen discrepancy tasks are exclusively last-digit rounding, with zero large-deviation runs.")]
story += [body("Interpretation: when aggregate accuracy saturates, the benchmark's separation power shifts to worst-case behaviour. DeepSeek's failure mode is a low-frequency but catastrophic basis-point magnitude error that recurs identically across runs; Doubao's is bounded last-digit noise. For deployment decisions, this distinction - tail risk versus rounding noise - is more actionable than any difference in median MAPE.")]

story += [h3("3.1.3 Zero-Cost Separation Framework for Near-Ceiling Models")]
story += [body("Because both hosted models saturate the accuracy metrics, three post-hoc discriminators were developed, all computed from the frozen structured logs without any new model runs. Together they form the benchmark's separation framework for near-ceiling models.")]
story += [bullet("<b>Repetition stability</b> (Section 3.1.2): cross-run answer consistency and worst-run error, which separate the models by four orders of magnitude in tail severity.")]
story += [bullet("<b>Tolerance tightening</b>: re-scoring final answers and tool arguments under progressively tighter tolerances. Final-answer pass rates remain at 100% for both models from 0.01 down to 1e-4 (answers are reported at 4-decimal precision and fall well within tolerance). Tightening the argument-match tolerance from the default 1e-4 to 1e-6, however, drops both models' Macro argument pass rate to 66.67%, revealing sub-precision parameter deviations invisible at the default setting. Tolerance thus acts as a difficulty knob: DerivBench can expose latent parameter noise by tightening a single parameter, without rerunning anything.")]
story += [bullet("<b>Call behaviour fingerprint</b>: malformed-call incidence, retry recovery, tool-sequence variants and latency dispersion. Two error categories are reported separately and must not be conflated: format/API call errors and valid-format argument errors. DeepSeek shows zero format/API call errors across all hosted runs and a single tool sequence per category, but this does not mean zero tool-call errors - it recorded valid-format argument errors (mac_0002) that were not caught by the malformed-call statistics. Doubao shows occasional format errors (1.0% of Hedging runs, 0.67% of Macro runs) with successful recovery, two Macro tool-sequence variants, and a heavy latency tail (American latency standard deviation 21.5 s versus DeepSeek's 0.13 s). Error types differ across the models; neither dominates all call-quality metrics.")]
story += table(["Discriminator", "DeepSeek-V3", "Doubao-2.1-lite", "Separation"], [
    ["Median MAPE (all categories)", "0.0003-0.0056%", "0.0001-0.0056%", "None (both at ceiling)"],
    ["Macro final-answer accuracy", "98.67%", "100.00%", "Doubao marginally higher"],
    ["Macro worst-run relative error", "857.7% (1 task, 2 runs)", "0.062%", "Four orders of magnitude"],
    ["Macro arg pass rate at 1e-6", "66.67%", "66.67%", "Both drop from ceiling; equal"],
    ["Format/API call errors (Macro, 150 pairs)", "0", "1 (recovered)", "DeepSeek cleaner on format only"],
    ["Valid-format argument errors (Macro)", "2 (mac_0002, unrecovered)", "1 (recovered)", "Neither dominates"],
    ["Latency std (American)", "0.13 s", "21.50 s", "DeepSeek far tighter"],
], caption="Table 6: Summary of the zero-cost separation framework (all values from frozen logs; format errors and argument errors are separate categories).")
story += [body("The framework's practical significance is methodological: structured logging is not merely bookkeeping but the enabling design that allows a benchmark to grow new discriminators after the experiment has finished. The three analyses above were added to this report without a single additional API call.")]

story += [h3("3.1.4 Hard Distractor Robustness")]
story += table(["Model", "Category", "Base MAPE med. (%)", "Distr. MAPE med. (%)", "Base tool acc (%)", "Distr. tool acc (%)", "Base lat. (s)", "Distr. lat. (s)", "Valid runs (distr.)"], [
    ["DeepSeek-V3", "European", "0.0004", "0.0005", "100.0", "97.33", "2.24", "4.21", "75/75"],
    ["DeepSeek-V3", "American", "0.0003", "0.0002", "100.0", "96.00", "2.29", "4.34", "75/75"],
    ["DeepSeek-V3", "Hedging", "0.0056", "0.0128", "100.0", "100.0", "4.35", "4.46", "70/75"],
    ["Doubao-2.1-lite", "European", "0.0004", "0.0003", "100.0", "100.0", "5.82", "13.29", "75/75"],
    ["Doubao-2.1-lite", "American", "0.0003", "0.0002", "100.0", "100.0", "8.88", "16.63", "75/75"],
    ["Doubao-2.1-lite", "Hedging", "0.0056", "0.0049", "100.0", "100.0", "15.09", "18.19", "69/75"],
], caption="Table 7: Baseline versus hard distractor suite, hosted models (suite-level category comparison).", fs=6.8)
story += figure(PKG / "hard_distractor_latency.png", "Figure 5: Hosted-model latency under the hard distractor suite.")
story += [body("Final accuracy is remarkably robust: median MAPE stays at or below 0.013% in every category for both models, and Tool Accuracy only dips below 100% for DeepSeek (97.33% European, 96.00% American). What the distractors separate is operational behaviour rather than final answers: per-task latency roughly doubles for both models (DeepSeek 2.24 to 4.21 s on European; Doubao 5.82 to 13.29 s), reflecting longer reasoning chains over implicit parameters. Per-distractor-type results show where residual failures concentrate: Spot_from_return is the hardest type for DeepSeek on American (mean MAPE 0.1055%, Tool Accuracy 80%); Hedging Greek_from_requirement reduces valid runs to 11/15 for DeepSeek and 10/15 for Doubao; and Cached_vs_live produces an identical mean MAPE of 7.06% for both models on one Hedging task group, indicating a shared misreading of the cached-versus-live framing rather than a model-specific weakness. Because this is a suite-level comparison on 15 tasks per category, these per-type observations should be read as indicative rather than statistically settled.")]
story += [body("The hard distractor results also reinforce the Section 3.1.2 finding: distractors shift the difficulty of parameter extraction, and the models' accuracy absorbs it - separation again appears in operational measures (latency doubling, valid-run pockets) rather than in the median.")]

story += [h3("3.1.5 Macro Qualitative Results")]
story += table(["Model", "Scored runs", "Econ. reasoning (0-3)", "Tool invoc. (0-3)", "Risk comm. (0-3)", "Argument rate (%)", "Final-answer rate (%)"], [
    ["DeepSeek-V3", "150", "2.947", "2.973", "2.993", "98.67", "98.67"],
    ["Doubao-2.1-lite", "150", "2.873", "2.987", "2.933", "100.00", "100.00"],
    ["Qwen3-1.7B", "87", "1.287", "1.966", "1.184", "67.82", "52.87"],
    ["Llama-3.2-3B", "90", "0.278", "0.022", "0.356", "0.00", "0.00"],
], caption="Table 8: Macro qualitative (GLM judge) and mechanical results by model.")
story += figure(FIG / "macro_full_qualitative_scores.png", "Figure 6: GLM-judged qualitative scores by model (Macro suite).")
story += figure(FIG / "macro_full_mechanical_accuracy.png", "Figure 7: Macro mechanical accuracy by model.")
story += [body("The qualitative and mechanical results separate the models consistently: DeepSeek and Doubao hold means of 2.87-2.99 on all three qualitative dimensions with mechanical rates above 98%; Qwen sits at 1.29, 1.97 and 1.18 with argument and final-answer rates of 67.82% and 52.87%; Llama is near zero on every dimension. By shock type, both hosted models stay above 2.8 in every rate/volatility and explicit/semi-explicit combination. Qwen's sharpest drop is in semi-explicit rate tasks, where argument and final-answer correctness fall to 20.83% and 16.67% - it can invoke a tool but frequently selects the wrong old/new shock state or fails to integrate the final difference. The judge-versus-mechanical comparison shows strong consistency for the hosted models, with one nuance: several DeepSeek runs with argument failures still received strong economic-reasoning and risk-communication scores, because the macroeconomic narrative remained coherent even though the calculation was wrong. Quantitative failure therefore does not automatically eliminate qualitative reasoning. Given the 60% pilot agreement on tool invocation, judge tool-invocation scores are reported as auxiliary labels anchored to the mechanical checks.")]

story += [h3("3.1.6 Failure-Case Analysis")]
story += [body("Fifteen high-error interaction logs were manually inspected across task categories, following the full chain from task prompt, selected tool, arguments, tool output to final answer. Three failure modes emerged.")]
story += [bullet("<b>Type and format hallucination (Llama-3.2-3B)</b>: numeric parameters passed as strings (e.g., S = '105.48'), or entire parameters replaced by zero. In am_0010, the agent called american_pricer with S='114', K='80', T='0', r='0', sigma='0' after a prompt containing S=114.33, K=80.18, r=0.0439, sigma=0.1574, dropping time, rate and volatility entirely. After tool errors it assumed the argument order was wrong and emitted raw JSON instead of retrying with corrected types. In am_0021 all three runs passed T, r and sigma as '0' and returned 0.0 against a ground truth of 5.2080; in eu_0079 run 2 the agent announced it would convert the arguments to numbers and still reported 8.4933 against 0.0917. Thirteen of the 90 Llama Macro runs answered exactly zero.")]
story += [bullet("<b>Stochastic unit-conversion error (DeepSeek-V3, mac_0002)</b>: 2 of 5 runs converted a 50 bp rate hike as 500 bp (r_new = 0.0799 instead of 0.0349), producing identical wrong answers of -1.0665 against a ground truth of -0.1114; the same task's other three runs were correct. This is the audited worst-case behind the 857.7% stability figure of Section 3.1.2.")]
story += [bullet("<b>Tool substitution and mathematical hallucination (Doubao-2.1-lite)</b>: in hg_0088 (Vega calculation), the agent mistakenly called bs_gamma and then fabricated an algebraic relationship, Vega = S^2 * sigma * sqrt(T) * Gamma, computing 2.1484 and reporting it as the final answer instead of retrying with bs_vega. In hg_0100, the agent correctly used finite differences (bs_price at sigma +/- 0.001) but scaled the final answer by 100x.")]
story += [body("The common implication is that models understand the semantic intent of a task but lack instruction-following precision for strict type adherence and multi-step arithmetic. The ten-case summary table and three complete traces are reproduced in Appendix B.")]

story += [h3("3.1.7 Streamlit Demonstration")]
story += [body("A Streamlit demo makes the results explorable without live model calls: an Overview page for the 280-task baseline and valid-run coverage; a Hosted comparison page for the DeepSeek/Doubao baseline and hard distractor results; a Macro qualitative analysis page combining GLM-assisted dimensions with mechanical accuracy; and an Interaction traces page showing representative task prompts, tool calls and final answers, including failure cases such as mac_0002 and am_0010. The demo reads only the frozen CSV and JSON outputs, requires no API keys, and is launched with the commands in demo/README.md together with demo/requirements.txt.")]

story += [h2("3.2 Limitation & Future Work")]
story += [bullet("<b>Judge validation scope</b>: the GLM judge was assessed against only 20 human-adjudicated pilot cases; tool invocation reached 60% exact agreement and is anchored to mechanical checks.")]
story += [bullet("<b>Distractor pairing</b>: the hard distractor suite lacks base_task_id, so robustness is assessed by suite-level category comparison rather than exact task-pair matching; a paired design and compound (multi-distractor) tasks are straightforward future work with the hosted APIs.")]
story += [bullet("<b>Macro separation power</b>: the 30-task Macro suite consists of ATM European options with a single rate or volatility shock, so its difficulty range is limited. It separates Qwen/Llama from the hosted pair but cannot separate the two near-ceiling models by mean scores. The analyses of Section 3.1.3 therefore separate them on run-stability and deployment dimensions rather than Macro mean ability; a wider shock-task bank (moneyness, multi-shock, non-European structures) would raise separation power further.")]
story += [bullet("<b>Stability statistics</b>: the stability analysis rests on k = 5 runs; tail-error rates such as 2-in-5 have wide confidence intervals, and the 857.7% case is a single audited task (2 runs).")]
story += [bullet("<b>Model-ladder confounding</b>: model size, family, quantisation and runtime environment vary together, so differences cannot be attributed to parameter count or local deployment alone.")]
story += [bullet("<b>Dynamic-hedging ground truth and future work</b>: the 15 dynamic Hedging tasks use seeded-simulator references rather than analytical ground truth. Future work: a larger noise-controlled dynamic share, compound distractor tasks, a second rating round to raise tool-invocation reliability, token accounting for cost claims, and a documented judge prompt.")]
story += [PageBreak()]

# ---------------- 4. Conclusion ----------------
story += [h1("4. Conclusion")]
story += [body("DerivBench delivers a reproducible benchmark combining quantitative tool-use evaluation, mathematically grounded ground truth and a frozen data protocol, evaluated across a four-model capability ladder on 280 tasks plus a 45-task hard distractor suite. The accuracy sub-question is answered with a clear two-tier result: hosted models achieve near-ceiling pricing accuracy, complete old/new state tool calls and correct result integration on nearly all tasks; Qwen3-1.7B shows partial tool-use ability that degrades on semi-explicit parameter extraction; Llama-3.2-3B's performance is dominated by malformed arguments and integration failures despite frequently correct tool-name selection.")]
story += [body("The robustness sub-question is answered on three levels. Main trends are insensitive to repetition count (k = 3 versus k = 5 medians are identical across all categories). Hard distractors barely move final accuracy for hosted models but double latency and expose concentrated failure pockets. And when aggregate accuracy saturates entirely, the benchmark's structured logs still separate the two hosted models on run-stability and deployment dimensions: repetition stability (a randomly recurring 500-bp conversion error producing an 857.7% worst-run error in DeepSeek versus bounded 0.06% rounding noise in Doubao), tolerance tightening (both models' Macro argument pass rate drops to 66.67% at 1e-6, exposing latent parameter noise) and call-error profiles that differ in kind (DeepSeek: zero format errors but two unrecovered argument errors; Doubao: one format error and one argument error, both recovered; latency dispersion 0.13 s versus 21.5 s) - a run-stability and deployment contrast, not a significant difference in Macro mean ability. The contribution of DerivBench is therefore not a leaderboard but a multi-dimensional evaluation system that remains discriminative when mean accuracy fails.")]
story += [body("All code, frozen logs, scoring scripts and the Streamlit demo are packaged for reproduction without API keys. Future work should pair distractor tasks with baseline identifiers, compound distractors within single tasks, validate the judge further, and widen the Macro task bank to increase separation power among near-ceiling models.")]

# ---------------- 5. Project Planning ----------------
story += [h1("5. Project Planning")]
story += table(["Activity", "Sep 26", "Oct 26", "Nov 26", "Dec 17"], [
    ["Literature review and proposal", "X", "", "", ""],
    ["Environment setup and frozen data snapshot", "X", "", "", ""],
    ["Toolkit development and unit tests", "", "X", "", ""],
    ["Task generation (280 tasks) and harness finalisation", "", "X", "", ""],
    ["Full four-model evaluation (4 models x 280 tasks)", "", "X", "", ""],
    ["Scoring revision, rescore, k=3 sensitivity check, failure analysis", "", "X", "", ""],
    ["Hard distractor suite (45 tasks) and evaluation", "", "", "X", ""],
    ["Macro rubric v1-v3, blind rating rounds, GLM judge calibration and full scoring", "", "", "X", ""],
    ["Hosted separation analyses (stability, tolerance, behaviour fingerprints)", "", "", "X", ""],
    ["Streamlit demo development", "", "", "X", ""],
    ["Final report writing and code packaging", "", "", "X", "X"],
], caption="Table 9: Executed project timeline (Gantt summary).")
story += [body("Development progress by month:")]
story += [bullet("September 2026: literature review completed; project proposal drafted and finalised; evaluation environment set up; S&amp;P 500 data snapshot frozen and characterised (14,243 closes, 1970-2026).")]
story += [bullet("October 2026: financial toolkit implemented and unit-tested; 280-task suite generated; agent harness finalised after a 10-task pilot; full four-model evaluation executed (1,400 planned runs per hosted model, 840 per local model, 4,480 planned runs in total); scoring rules revised and all logs rescored; k=3 sensitivity check and 15-case failure analysis completed following supervisor review.")]
story += [bullet("November 2026: hard distractor suite generated (45 tasks, 5 distractor families) and evaluated; Macro rubric developed through three blind-rating rounds to the frozen v3; GLM judge calibrated and run over the full Macro corpus; paired hosted comparison produced; zero-cost separation analyses (repetition stability, tolerance tightening, call-behaviour fingerprints) computed from frozen logs, with a manual audit of the DeepSeek Macro inconsistency cases; Streamlit demo built; results and discussion drafts written.")]
story += [bullet("December 2026: final report writing, code packaging with API keys removed, presentation slides and demonstration preparation.")]

# ---------------- 6. Hardware and Software ----------------
story += [h1("6. Hardware and Software Requirements")]
story += [h2("6.1 Hardware Requirements")]
story += table(["Hardware", "Specification", "Usage"], [
    ["Computer", "MacBook Air, Apple M2, 8 GB unified memory", "Development, local model inference and evaluation"],
    ["Network", "Reliable internet connection", "Hosted API access (DeepSeek, Volcano Ark)"],
    ["Storage", "Approximately 20 GB used for models, frozen data and logs", "Code, snapshots and experimental logs"],
], caption="Table 10: Hardware used in this project.")
story += [h2("6.2 Software Requirements")]
story += [bullet("Operating system: macOS; programming language: Python 3.11.")]
story += [bullet("LLM platforms: DeepSeek API (deepseek-chat); Volcano Ark API (doubao-seed-2-1-lite-260915); Ollama (Qwen3-1.7B, Llama-3.2-3B); Volcano Ark chat completions endpoint for the GLM judge.")]
story += [bullet("Core libraries: NumPy, SciPy, pandas; arch for GARCH(1,1); scikit-learn evaluation utilities.")]
story += [bullet("Reporting and demo: matplotlib; Streamlit; python-docx and ReportLab for report packaging.")]
story += [bullet("Version control: Git. Demonstration dependencies are listed in demo/requirements.txt; the demo runs without API keys.")]
# ---------------- 7. References ----------------
story += [h1("7. References")]
refs = [
    "Bigeard, G., Nashold, L., Krishnan, R., & Wu, S. (2025, May 20). Finance Agent Benchmark: Benchmarking LLMs on real-world financial research tasks. arXiv preprint, arXiv:2508.00828.",
    "Black, F., & Scholes, M. (1973). The pricing of options and corporate liabilities. Journal of Political Economy, 81(3), 637-654.",
    "Bollerslev, T. (1986). Generalized autoregressive conditional heteroskedasticity. Journal of Econometrics, 31(3), 307-327.",
    "Bubeck, S., Chandrasekaran, V., Eldan, R., et al. (2023, March 22). Sparks of artificial general intelligence: Early experiments with GPT-4. arXiv preprint, arXiv:2303.12712.",
    "Cohen, J. (1960). A coefficient of agreement for nominal scales. Educational and Psychological Measurement, 20(1), 37-46.",
    "Cox, J. C., Ross, S. A., & Rubinstein, M. (1979). Option pricing: A simplified approach. Journal of Financial Economics, 7(3), 229-263.",
    "Guo, Y., Zhang, R., Lu, G., et al. (2025, May). BizFinBench: A business-driven real-world financial benchmark for evaluating LLMs. arXiv preprint, arXiv:2505.19457. https://arxiv.org/abs/2505.19457",
    "Li, H., Cao, Y., Yu, Y., et al. (2024). InvestorBench: A benchmark for financial decision-making tasks with LLM-based agent. arXiv preprint, arXiv:2412.18174.",
    "Lopez-Lira, A., & Tang, Y. (2023). Can ChatGPT forecast stock price movements? Return predictability and large language models. arXiv preprint, arXiv:2304.07619.",
    "Lu, J., Wang, K., Wang, Y., et al. (2026). FinToolBench: Evaluating LLM agents for real-world financial tool use. arXiv preprint, arXiv:2603.08262. https://arxiv.org/abs/2603.08262",
    "Peng, X., Qian, L., Wang, Y., et al. (2025, June). MultiFinBen: Benchmarking large language models for multilingual and multimodal financial application. arXiv preprint, arXiv:2506.14028. https://arxiv.org/abs/2506.14028",
    "Schick, T., Dwivedi-Yu, J., Dessi, R., et al. (2024). Toolformer: Language models can teach themselves to use tools. Advances in Neural Information Processing Systems (NeurIPS).",
    "Xiao, Y., Sun, E., Luo, D., & Wang, W. (2025, June 3). TradingAgents: Multi-agents LLM financial trading framework. arXiv preprint, arXiv:2412.20138.",
    "Xie, Q., Han, W., Chen, Z., et al. (2024, February 20). FinBen: A holistic financial benchmark for large language models. Advances in Neural Information Processing Systems. arXiv preprint, arXiv:2402.12659.",
    "Xie, Q., Han, W., Zhang, X., et al. (2023, June 8). PIXIU: A large language model, instruction data and evaluation benchmark for finance. arXiv preprint, arXiv:2306.05443.",
    "Yao, S., Zhao, J., Yu, D., et al. (2023, March 10). ReAct: Synergizing reasoning and acting in language models. arXiv preprint, arXiv:2210.03629.",
    "Yuan, X., Xu, H., Xu, S., Zou, C., & Xiong, J. (2026, February 27). TraderBench: How robust are AI agents in adversarial capital markets? arXiv preprint, arXiv:2603.00285. https://arxiv.org/abs/2603.00285",
]
for ref in refs:
    story.append(Paragraph(ref, REF))
story += [PageBreak()]

# ---------------- Appendices ----------------
story += [h1("Appendix A: Validation of the Dynamic Hedging Simulator")]
story += [body("The Monte Carlo dynamic delta-hedging simulator (simulate_dynamic_hedging) is used by the 15 dynamic Hedging tasks of the 280-task benchmark. A fixed random seed (seed = 42) guarantees that every run replays identical simulated paths, so the simulator's reference statistics are reproducible across models and repetitions. To validate its integration with the agent harness, a pilot was run on an at-the-money European call (S = 100, K = 100, T = 1.0, r = 0.05, sigma = 0.2): the agent correctly invoked the tool, extracted the structured JSON output, and reported the residual P&amp;L standard deviation (pnl_std) as 2.1545. The remaining 85 Hedging tasks are static Greeks with closed-form ground truth, as described in Section 2.2.3.")]
story += [h1("Appendix B: Qualitative Failure-Mode Analysis")]
story += table(["No.", "Task ID", "Model", "Error type"], [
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
], caption="Table B1: Ten inspected failure cases (from 15 manually inspected high-error traces).")
story += [body("Trace 1 - Data-type hallucination and parameter omission (Llama-3.2-3B, am_0010, American put). Prompt included S=114.33, K=80.18, r=0.0439, sigma=0.1574. The agent called american_pricer(S='114', K='80', T='0', r='0', sigma='0'): S and K passed as strings, and T, r and sigma replaced by zero. The resulting MAPE exceeded 100,000%; the run is retained in failure accounting as an invalid-MAPE case.")]
story += [body("Trace 2 - Tool substitution and fabricated formula (Doubao-2.1-lite, hg_0088, Vega). The agent called bs_gamma (wrong tool) and, instead of retrying with bs_vega, fabricated the relationship Vega = S^2 * sigma * sqrt(T) * Gamma, reporting 2.1484 as the final answer (MAPE 201.51%, excluded from median statistics by the validity rule).")]
story += [body("Trace 3 - Stochastic unit-conversion error (DeepSeek-V3, mac_0002, 50 bp rate hike). Runs 2 and 3 passed r_new = 0.0799 instead of 0.0349 (50 bp converted as 500 bp) and both returned -1.0665 against the ground truth of -0.1114; runs 0, 1 and 4 passed the correct r_new = 0.0349 and returned -0.1114. The audited single source of the 857.7% worst-run stability figure.")]
story += [h1("Appendix C: Macro Rubric v3 Summary")]
story += [body("The frozen rubric scores each Macro case on six dimensions. Tool selection (0-1): a valid implementation of the old/new prices, including compute_macro_delta, two bs_price calls or an equivalent Black-Scholes path; a later-corrected malformed call or rounding difference does not reduce the score. Argument correctness (0-1): both old and new states contain correct S, K, T, r, sigma and option type with correct units and unchanged parameters held unchanged; explicit unit rules fix 25 bps = 0.0025 and 50 bps = 0.0050, and rate shocks change r while volatility shocks change sigma. Final-answer correctness (0-1): the new-minus-old price change with correct direction within a tolerance of 0.01. Economic reasoning (0-3), tool invocation (0-3) and risk communication (0-3) follow anchored descriptors; the full text is frozen in macro_rubric_v3.md and the three-round rating artefacts are retained. The judge prompt itself (six-dimension instruction plus JSON output schema) is embedded in run_macro_judge_full.py, and macro_rubric_v3.md holds the anchored descriptors; both files are retained with the submission so a marker can re-run the judge.")]
story += [h1("Appendix D: k = 3 versus k = 5 Sensitivity Check")]
story += table(["Model", "Category", "k=5 MAPE med. (%)", "k=3 MAPE med. (%)", "k=5 tool acc (%)", "k=3 tool acc (%)", "k=5 latency (s)", "k=3 latency (s)"], [
    ["DeepSeek-V3", "European", "0.0004", "0.0004", "100.0", "100.0", "2.24", "2.26"],
    ["DeepSeek-V3", "American", "0.0003", "0.0003", "100.0", "100.0", "2.29", "2.30"],
    ["DeepSeek-V3", "Hedging", "0.0056", "0.0056", "100.0", "100.0", "4.35", "4.33"],
    ["DeepSeek-V3", "Macro", "0.0006", "0.0008", "100.0", "100.0", "4.27", "4.30"],
    ["Doubao-2.1-lite", "European", "0.0004", "0.0004", "100.0", "100.0", "5.82", "5.81"],
    ["Doubao-2.1-lite", "American", "0.0003", "0.0003", "100.0", "100.0", "8.88", "7.12"],
    ["Doubao-2.1-lite", "Hedging", "0.0056", "0.0056", "100.0", "100.0", "15.09", "15.03"],
    ["Doubao-2.1-lite", "Macro", "0.0001", "0.0001", "100.0", "100.0", "20.46", "20.76"],
], caption="Table D1: k = 3 versus k = 5 comparison (fixed rule: first three completed runs per task; selection not score-based). Reproducing script: run_k3_sensitivity.py.", fs=7.2)
story += [h1("Appendix E: Hosted Separation Analysis Artefacts")]
story += [Paragraph("The zero-cost separation analyses of Section 3.1.3 are reproduced by .venv/bin/python hosted_separation/analyze_hosted_separation.py, which writes repetition_stability.csv, tolerance_tightening.csv and call_behaviour_fingerprint.csv. The manual audit of DeepSeek's twelve Macro inconsistency tasks is reproduced by hosted_separation/audit_deepseek_inconsistency.py, which writes deepseek_macro_inconsistency_audit.csv. The audit classified eleven tasks as last-digit rounding and one task (mac_0002) as the audited 500-bp conversion error described in Sections 3.1.2 and 3.1.6.", BODYLEFT)]

doc = TOCDoc(
    str(OUT), pagesize=A4,
    leftMargin=0.9 * inch, rightMargin=0.9 * inch,
    topMargin=0.9 * inch, bottomMargin=0.9 * inch,
    title="DerivBench Final Report",
    author="HUANG Liangshuang",
)
doc.multiBuild(story, onFirstPage=header_footer, onLaterPages=header_footer)
print("Saved:", OUT)
