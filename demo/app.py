"""DerivBench interactive demo.

Reads frozen logs and CSVs only - no API keys, no live model calls.
Run:  .venv/bin/python -m streamlit run demo/app.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "eval_results"
SEP = ROOT / "hosted_separation"

COLORS = {"DeepSeek-V3": "#2ecc71", "Doubao-2.1-lite": "#3498db",
          "Qwen3-1.7B": "#e74c3c", "Llama-3.2-3B": "#f1c40f"}
MODEL_FOLDER = {"DeepSeek-V3": "deepseek", "Doubao-2.1-lite": "doubao",
                "Qwen3-1.7B": "qwen", "Llama-3.2-3B": "llama"}
CATS = ["European", "American", "Hedging", "Macro"]

st.set_page_config(page_title="DerivBench demo", layout="wide")
st.title("DerivBench")
st.caption("A 280-task derivatives benchmark for tool-using LLM agents - priced to the cent, "
           "then separated on behaviour once accuracy saturates.")


@st.cache_data
def load_csv(*parts):
    return pd.read_csv(ROOT.joinpath(*parts))


@st.cache_data
def load_run_index():
    rows = []
    for disp, folder in MODEL_FOLDER.items():
        for p in sorted((EVAL / folder).glob("*_run*.json")):
            rows.append({"Model": disp, "Path": str(p),
                         "Task_ID": p.name.split("_run")[0],
                         "Run_Index": int(p.stem.split("_run")[1])})
    return pd.DataFrame(rows)


@st.cache_data
def load_paired_macro():
    """Pair hosted models run-by-run on the same Macro task."""
    recs = {}
    for disp, folder in {"DeepSeek-V3": "deepseek", "Doubao-2.1-lite": "doubao"}.items():
        for p in sorted((EVAL / folder).glob("mac_*_run*.json")):
            d = json.loads(p.read_text())
            recs.setdefault((d["task_id"], d.get("run_index")), {})[disp] = d
    rows = []
    for (tid, run), d in recs.items():
        if len(d) < 2:
            continue
        rows.append({"Task_ID": tid, "Run_Index": run,
                     "DeepSeek_s": d["DeepSeek-V3"].get("elapsed_seconds"),
                     "Doubao_s": d["Doubao-2.1-lite"].get("elapsed_seconds"),
                     "Ground_Truth": d["DeepSeek-V3"].get("ground_truth")})
    df = pd.DataFrame(rows).dropna(subset=["DeepSeek_s", "Doubao_s"])
    df["Ratio"] = df["Doubao_s"] / df["DeepSeek_s"]
    return df


@st.cache_data
def load_run(model, task_id, run_index):
    path = EVAL / MODEL_FOLDER[model] / f"{task_id}_run{run_index}.json"
    return json.loads(path.read_text())


def rel_error(pred, gt):
    if pred is None or gt in (None, 0):
        return None
    return abs(pred - gt) / abs(gt) * 100


summary = load_csv("eval_results", "summary_report.csv")
stability = load_csv("hosted_separation", "repetition_stability.csv")
tolerance = load_csv("hosted_separation", "tolerance_tightening.csv")
fingerprint = load_csv("hosted_separation", "call_behaviour_fingerprint.csv")
audit = load_csv("hosted_separation", "deepseek_macro_inconsistency_audit.csv")
distractor = load_csv("eval_results", "hosted_model_performance_with_distraction",
                      "summary_distraction.csv")
distractor_by_type = load_csv("eval_results", "hosted_model_performance_with_distraction",
                              "summary_distraction_by_type.csv")
paired = load_paired_macro()

PAGES = ["Overview", "Separation at the ceiling", "Audit: mac_0002",
         "Hosted comparison", "Macro qualitative analysis", "Interaction traces"]
_view = st.query_params.get("view", "")
_default = PAGES.index(_view) if _view in PAGES else 0
page = st.sidebar.radio("View", PAGES, index=_default)
st.sidebar.markdown("---")
st.sidebar.caption("Frozen snapshot: summary_report.csv (11 Nov 2026), "
                   "hosted_separation/*.csv and eval_results logs. No API keys required.")

# ---------------------------------------------------------------- Overview
if page == "Overview":
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Base tasks", "280", "120 Eu / 30 Am / 100 Hdg / 30 Macro")
    c2.metric("Planned runs", "4,480", "1,400 hosted x2 + 840 local x2")
    c3.metric("Models", "4", "2 hosted, 2 local")
    c4.metric("Hard distractor tasks", "45", "5 family variations")

    st.subheader("Model performance by task family")
    left, right = st.columns([2, 1])
    metric = left.selectbox("Metric", ["MAPE Median (%)", "MAPE Mean (%)", "MAE",
                                       "Tool Acc (%)", "Latency (s)"])
    log_y = right.checkbox("Log scale", value=metric.startswith("MAPE"))
    fig = px.bar(summary, x="Category", y=metric, color="Model", barmode="group",
                 category_orders={"Category": CATS, "Model": list(COLORS)},
                 color_discrete_map=COLORS, text_auto=".4~g")
    fig.update_traces(textposition="outside", cliponaxis=False)
    if log_y:
        fig.update_yaxes(type="log")
    fig.update_layout(template="plotly_white", height=520, legend_title="",
                      yaxis_title=metric, xaxis_title="",
                      legend=dict(orientation="h", yanchor="bottom", y=1.02,
                                  xanchor="right", x=1))
    st.plotly_chart(fig, width="stretch")

    st.subheader("Valid run coverage")
    st.dataframe(summary[["Model", "Category", "N Tasks", "Valid Runs", "Failure Rate (%)",
                          "Invalid MAPE Rate (%)", "MAPE Median (%)", "Tool Acc (%)",
                          "Latency (s)"]],
                 width="stretch", hide_index=True)
    st.caption("Valid Runs is scored runs against planned runs. Hosted models were sampled "
               "5 times per task, local models 3 times.")

# ------------------------------------------------------------ Separation view
elif page == "Separation at the ceiling":
    st.subheader("When accuracy saturates, behaviour still separates")
    st.markdown(
        "Three of four models sit within one hundredth of a percent of ground truth on median "
        "error, so MAPE cannot rank them. The four discriminators below are recomputed from the "
        "same frozen logs at zero cost - no new model runs.")

    st.markdown("#### 1. Repetition stability (Macro, k = 5, temperature 0.3)")
    macro_stab = stability[stability.Category == "Macro"].copy()
    macro_stab["Nature of discrepancy"] = [
        "1 task with a large deviation (2 runs); 11 tasks last-digit rounding",
        "All discrepancies last-digit rounding"]
    macro_stab["Worst single-run relative error"] = macro_stab[
        "Worst_single_run_rel_err_pct"].map(lambda v: f"{v:.3f}%")
    st.dataframe(
        macro_stab[["Model", "Tasks_with_inconsistent_answers",
                    "Worst single-run relative error", "Mean_answer_std",
                    "Nature of discrepancy"]]
        .rename(columns={"Tasks_with_inconsistent_answers": "Tasks with cross-run discrepancy",
                              "Mean_answer_std": "Mean answer std"}),
        width="stretch", hide_index=True)
    st.caption("A task counts as discrepant when the relative spread across its five runs "
               "exceeds 1e-8. Two further Doubao tasks differ only in the last bit of a float "
               "(relative spread below 1e-8) and are not counted. European, American and Hedging "
               "show zero cross-run variation for both models.")

    st.markdown("#### 2. Tolerance tightening")
    tol_num = tolerance[tolerance.Tolerance.isin(["0.01", "0.001", "0.0001"])].copy()
    tol_num["Tolerance"] = tol_num["Tolerance"].astype(float)
    fig = px.line(tol_num, x="Tolerance", y="Final_answer_pass_pct", color="Model",
                  line_dash="Category", markers=True, color_discrete_map=COLORS,
                  category_orders={"Category": CATS})
    fig.update_xaxes(type="log", dtick=1, title="Final-answer tolerance (relative)")
    fig.update_yaxes(title="Final-answer pass rate (%)", range=[40, 102])
    fig.update_layout(template="plotly_white", height=420, legend_title="",
                      legend=dict(orientation="h", yanchor="bottom", y=0.02,
                                  xanchor="center", x=0.5, font_size=9))
    st.plotly_chart(fig, width="stretch")

    c1, c2, c3 = st.columns(3)
    c1.metric("DeepSeek-V3, Macro args @ 1e-6", "66.67%", "parameter noise exposed")
    c2.metric("Doubao-2.1-lite, Macro args @ 1e-6", "66.67%", "parameter noise exposed")
    c3.metric("Hosted pair, final answers @ 1e-4", "98.67% vs 100%", "cannot separate")
    with st.expander("Argument-level pass rates"):
        st.dataframe(tolerance[tolerance.Tolerance == "arg 1e-6"], width="stretch",
                     hide_index=True)

    st.markdown("#### 3. Paired latency (150 Macro run pairs)")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Pairs", f"{len(paired)}")
    c2.metric("DeepSeek faster", f"{int((paired.DeepSeek_s < paired.Doubao_s).sum())}/{len(paired)}")
    c3.metric("Median latency", f"{paired.DeepSeek_s.median():.2f}s vs {paired.Doubao_s.median():.2f}s")
    c4.metric("Median paired ratio", f"{paired.Ratio.median():.2f}x")

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=paired.DeepSeek_s, y=paired.Doubao_s, mode="markers",
                             marker=dict(size=7, color="#3498db", opacity=0.75),
                             text=paired.Task_ID, name="run pair"))
    lim = [min(paired.DeepSeek_s.min(), paired.Doubao_s.min()) * 0.9,
           max(paired.DeepSeek_s.max(), paired.Doubao_s.max()) * 1.05]
    fig.add_trace(go.Scatter(x=lim, y=lim, mode="lines", line=dict(color="#999", dash="dash"),
                             name="equal latency"))
    fig.update_xaxes(type="log", dtick=1, title="DeepSeek-V3 latency (s)")
    fig.update_yaxes(type="log", dtick=1, title="Doubao-2.1-lite latency (s)")
    fig.update_layout(template="plotly_white", height=420, legend_title="")
    st.plotly_chart(fig, width="stretch")
    st.caption("Every point sits above the identity line: Doubao is slower on all 150 pairs. "
               "P90: 4.72 s against 27.24 s.")

    st.markdown("#### 4. Call-behaviour fingerprint")
    st.dataframe(fingerprint, width="stretch", hide_index=True)
    st.caption("Same tool schema, same prompt. Doubao shows 21.5 s latency dispersion on "
               "American tasks; DeepSeek stays within 0.13 s. DeepSeek's Hedging runs carry the "
               "1.0% malformed-call rate.")

# --------------------------------------------------------------------- Audit
elif page == "Audit: mac_0002":
    st.subheader("How one task exposes an execution defect")
    st.markdown("Five runs of the same Macro task, same prompt, temperature 0.3. Two runs "
                "convert a 50 bp hike into 500 bp and the answer moves by a factor of ten.")
    row = audit[audit.task_id == "mac_0002"].iloc[0]
    c1, c2, c3 = st.columns(3)
    c1.metric("Ground truth", f"{row.ground_truth:.4f}")
    c2.metric("Majority answer, 3 of 5 runs", f"{row.majority_answer:.4f}")
    c3.metric("Minority answer, 2 of 5 runs", "-1.0665", "relative error 857.7%")
    st.markdown(f"**Suspected mode:** {row.suspected_mode}")
    with st.expander("Prompt (truncated)"):
        st.code(row.prompt_head, language="text")
    runs = []
    for i in range(5):
        d = load_run("DeepSeek-V3", "mac_0002", i)
        rate = None
        for t in d.get("turns", []):
            for c in (t.get("tool_calls") or []):
                if c.get("name") == "bs_price":
                    rate = (c.get("arguments") or {}).get("r")
        runs.append({"Run": i, "r passed to bs_price": rate,
                     "Answer": d.get("parsed_answer"),
                     "Relative error %": round(rel_error(d.get("parsed_answer"),
                                                         d.get("ground_truth")), 3),
                     "Elapsed (s)": round(d.get("elapsed_seconds"), 2)})
    st.dataframe(pd.DataFrame(runs), width="stretch", hide_index=True)
    st.caption("Runs 2 and 3 converted the 50 bp hike into 500 bp (r_new = 0.0799 instead of "
               "0.0349) and returned -1.0665 against a true -0.1114; the other three runs passed "
               "the correct rate. A stochastic unit-conversion error, not a systematic bias.")


# ---------------------------------------------------------- Hosted comparison
elif page == "Hosted comparison":
    hosted = summary[summary.Model.isin(["DeepSeek-V3", "Doubao-2.1-lite"])]

    st.subheader("Baseline, median MAPE")
    fig = px.bar(hosted, x="Category", y="MAPE Median (%)", color="Model", barmode="group",
                 category_orders={"Category": CATS}, color_discrete_map=COLORS, text_auto=".4~g")
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_yaxes(type="log")
    fig.update_layout(template="plotly_white", height=360, legend_title="")
    st.plotly_chart(fig, width="stretch")

    st.subheader("Hard distractor suite (45 tasks)")
    fig = px.bar(distractor, x="Category", y="MAPE Mean (%)", color="Model", barmode="group",
                 color_discrete_map=COLORS, text_auto=".2~g")
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(template="plotly_white", height=330, legend_title="")
    st.plotly_chart(fig, width="stretch")

    c1, c2 = st.columns(2)
    c1.metric("DeepSeek mean latency", f"{hosted[hosted.Model == 'DeepSeek-V3']['Latency (s)'].mean():.2f}s")
    c2.metric("Doubao mean latency", f"{hosted[hosted.Model == 'Doubao-2.1-lite']['Latency (s)'].mean():.2f}s")

    st.subheader("Distractor by family")
    drop = [c for c in distractor_by_type.columns if c.startswith("_")]
    st.dataframe(distractor_by_type.drop(columns=drop, errors="ignore"),
                 width="stretch", hide_index=True)
    st.caption("Distractor tasks are generated variants and carry no base-task identifier, so "
               "they support suite-level comparison only - a limitation stated in the report.")

# ----------------------------------------------------------- Macro qualitative
elif page == "Macro qualitative analysis":
    st.subheader("GLM-assisted Macro rubric, 3 dimensions")
    st.warning("The judge is auxiliary, not authoritative. The calibrated 20-case pilot reached "
               "only 60% exact agreement (kappa 0.689) on Tool Invocation; Economic Reasoning "
               "reached 90% (0.926) and Risk Communication 80% (0.819).")

    macro_summary = load_csv("macro_judge_full_model_summary.csv")
    melt = macro_summary.melt(id_vars=["Model", "Scored_Runs"],
                              value_vars=["Economic", "Tool", "Risk"],
                              var_name="Dimension", value_name="Mean score (0-3)")
    fig = px.bar(melt, x="Model", y="Mean score (0-3)", color="Dimension", barmode="group",
                 range_y=[0, 3.2], text_auto=".2f")
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(template="plotly_white", height=420, legend_title="",
                      legend=dict(orientation="h", yanchor="bottom", y=0.02,
                                  xanchor="center", x=0.5, font_size=9))
    st.plotly_chart(fig, width="stretch")

    st.dataframe(macro_summary, width="stretch", hide_index=True)
    st.caption("Mechanical correctness on the same 150 Macro runs is 98.67% for DeepSeek and "
               "100% for Doubao, so the rubric separates models that accuracy treats as tied.")

    st.subheader("Scoring coverage")
    st.dataframe(load_csv("macro_full_coverage_table.csv"), width="stretch",
                 hide_index=True)

# ----------------------------------------------------------- Interaction traces
else:
    st.subheader("Inspect a logged run")
    index = load_run_index()
    c1, c2, c3 = st.columns(3)
    model = c1.selectbox("Model", list(MODEL_FOLDER))
    tasks = sorted(index[index.Model == model].Task_ID.unique())
    task = c2.selectbox("Task", tasks, index=0)
    runs = sorted(index[(index.Model == model) & (index.Task_ID == task)].Run_Index.unique())
    run = c3.selectbox("Run", runs)

    d = load_run(model, task, run)
    cols = st.columns(4)
    cols[0].metric("Category", d.get("category", ""))
    cols[1].metric("Answer", f"{d.get('parsed_answer'):.4f}" if d.get("parsed_answer") is not None else "-")
    cols[2].metric("Ground truth", f"{d.get('ground_truth'):.4f}" if d.get("ground_truth") is not None else "-")
    e = rel_error(d.get("parsed_answer"), d.get("ground_truth"))
    cols[3].metric("Relative error", f"{e:.2f}%" if e is not None else "-")

    st.markdown("**Prompt**")
    st.code(d.get("task_prompt", ""), language="text")

    st.markdown("**Tool calls**")
    calls = []
    for ti, t in enumerate(d.get("turns", [])):
        for c in (t.get("tool_calls") or []):
            res = c.get("result")
            calls.append({"turn": ti, "tool": c.get("name"),
                          "arguments": json.dumps(c.get("arguments"), ensure_ascii=False),
                          "result": (res[:220] if isinstance(res, str)
                                     else json.dumps(res, ensure_ascii=False)[:220])})
    st.dataframe(pd.DataFrame(calls), width="stretch", hide_index=True)

    st.markdown("**Final answer**")
    st.code(d.get("final_answer", ""), language="text")

    if task == "mac_0002":
        st.info("mac_0002 is the audited worst case: runs 2 and 3 pass r = 0.0799 (500 bp) "
                "instead of 0.0349 (50 bp). See the 'Audit: mac_0002' view.")
