# plot_results.py
"""
Visualize DerivBench Evaluation Results.

Reads summary_report.csv and generates three panels for each metric:
  - ALL     : all 4 models together (same log scale, shows ~3-order-of-magnitude gap
              between hosted and local models; demonstrates that the benchmark
              scores both deployment regimes on a single common scale);
  - HOSTED  : DeepSeek + Doubao only (zoom-in for hosted-API comparison);
  - LOCAL   : Qwen + Llama only (zoom-in for small local-model comparison).

Outputs (12 PNG files in figures/):
  fig1_mape_comparison.png / fig1a_mape_hosted.png / fig1b_mape_local.png
  fig2_latency_vs_mape.png / fig2a_latency_vs_mape_hosted.png / fig2b_latency_vs_mape_local.png
  fig3_tool_accuracy.png / fig3a_tool_accuracy_hosted.png / fig3b_tool_accuracy_local.png
  fig4_mae_comparison.png / fig4a_mae_hosted.png / fig4b_mae_local.png

Notes:
  - On log-scale panels, zero-valued MAPE / MAE entries are dropped (a log axis
    cannot render 0). This is why e.g. DeepSeek-Macro (MAPE = 0.00%) has no bar
    in the ALL panel — that zero is genuinely 0, not a plotting bug.
"""
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

sns.set_theme(style="whitegrid")
plt.rcParams["font.sans-serif"] = ["Arial"]
plt.rcParams["axes.unicode_minus"] = False

# ---------- model groupings & fixed colour mapping ----------
HOSTED = ["DeepSeek-V3", "Doubao-2.1-lite"]
LOCAL  = ["Qwen3-1.7B", "Llama-3.2-3B"]
MODEL_ORDER = ["DeepSeek-V3", "Doubao-2.1-lite", "Llama-3.2-3B", "Qwen3-1.7B"]
COLORS = {
    "DeepSeek-V3":     "#2ecc71",   # green
    "Doubao-2.1-lite": "#3498db",   # blue
    "Llama-3.2-3B":    "#f1c40f",   # yellow
    "Qwen3-1.7B":      "#e74c3c",   # red
}
NUMERIC_COLS = ["MAPE Mean (%)", "MAE", "Latency (s)", "Tool Acc (%)"]


# ---------- helpers ----------
def _clean(df, metrics, log_scale=False):
    """
    N/A -> NaN. If log_scale, also drop <= 0 entries (log axis cannot show 0).
    Returns a *filtered* copy ready for plotting.
    """
    d = df.copy()
    for m in metrics:
        d[m] = pd.to_numeric(d[m], errors="coerce")
    if log_scale:
        for m in metrics:
            d.loc[d[m] <= 0, m] = np.nan
    return d.dropna(subset=metrics)


def _barpanel(df, metric, log_scale, title, ylabel, outfile, fmt=".2f", ylim=None):
    if df.empty:
        print(f"  [skip] {outfile} (no data)")
        return
    models = [m for m in MODEL_ORDER if m in df["Model"].unique()]
    if not models:
        print(f"  [skip] {outfile} (no models)")
        return

    plt.figure(figsize=(11, 6))
    g = sns.barplot(
        data=df, x="Category", y=metric, hue="Model",
        hue_order=models,
        palette={m: COLORS[m] for m in models},
        edgecolor="black",
    )
    if log_scale:
        plt.yscale("log")
    if ylim:
        plt.ylim(*ylim)

    plt.title(title, fontsize=14, fontweight="bold")
    plt.ylabel(ylabel, fontsize=12)
    plt.xlabel("Task Category", fontsize=12)
    plt.legend(title="Model", bbox_to_anchor=(1.02, 1), loc="upper left")

    is_pct = ("%" in ylabel) or ("Acc" in ylabel)
    for p in g.patches:
        h = p.get_height()
        if np.isfinite(h) and h > 0:
            txt = format(h, fmt) + ("%" if is_pct else "")
            g.annotate(txt, (p.get_x() + p.get_width() / 2.0, h),
                       ha="center", va="bottom", fontsize=8, rotation=45)

    plt.tight_layout()
    plt.savefig(outfile, dpi=300)
    plt.close()
    print(f"Saved: {outfile}")


def _scatterpanel(df, title, outfile):
    if df.empty:
        print(f"  [skip] {outfile} (no data)")
        return
    models = [m for m in MODEL_ORDER if m in df["Model"].unique()]
    if not models:
        print(f"  [skip] {outfile} (no models)")
        return

    plt.figure(figsize=(10, 6))
    sns.scatterplot(
        data=df, x="Latency (s)", y="MAPE Mean (%)",
        hue="Model", style="Category",
        hue_order=models,
        palette={m: COLORS[m] for m in models},
        s=180, edgecolor="black",
    )
    plt.xscale("log")
    plt.yscale("log")
    plt.title(title, fontsize=14, fontweight="bold")
    plt.xlabel("Mean Latency per Task (s, log scale)", fontsize=12)
    plt.ylabel("MAPE Mean (%) - Log Scale", fontsize=12)
    plt.legend(bbox_to_anchor=(1.02, 1), loc="upper left")
    plt.tight_layout()
    plt.savefig(outfile, dpi=300)
    plt.close()
    print(f"Saved: {outfile}")


def _render_bar_metric(df, metric, log_scale, title_base, ylabel,
                       stem_all, stem_hosted, stem_local, fmt=".2f", ylim=None):
    """Render ALL / HOSTED / LOCAL panels for a bar-chart metric."""
    df_clean = _clean(df, [metric], log_scale=log_scale)

    _barpanel(
        df_clean, metric, log_scale,
        f"{title_base} — All Models", ylabel,
        f"figures/{stem_all}.png", fmt=fmt, ylim=ylim,
    )
    _barpanel(
        df_clean[df_clean["Model"].isin(HOSTED)], metric, log_scale,
        f"{title_base} — Hosted Models (DeepSeek / Doubao)", ylabel,
        f"figures/{stem_hosted}.png", fmt=fmt, ylim=ylim,
    )
    _barpanel(
        df_clean[df_clean["Model"].isin(LOCAL)], metric, log_scale,
        f"{title_base} — Local Models (Qwen / Llama)", ylabel,
        f"figures/{stem_local}.png", fmt=fmt, ylim=ylim,
    )


def _render_scatter_metric(df, stem_all, stem_hosted, stem_local):
    df_clean = _clean(df, ["MAPE Mean (%)", "Latency (s)"], log_scale=True)

    _scatterpanel(
        df_clean, "Efficiency vs. Accuracy — All Models",
        f"figures/{stem_all}.png",
    )
    _scatterpanel(
        df_clean[df_clean["Model"].isin(HOSTED)],
        "Efficiency vs. Accuracy — Hosted Models",
        f"figures/{stem_hosted}.png",
    )
    _scatterpanel(
        df_clean[df_clean["Model"].isin(LOCAL)],
        "Efficiency vs. Accuracy — Local Models",
        f"figures/{stem_local}.png",
    )


# ---------- entry ----------
def main():
    csv_path = "eval_results/summary_report.csv"
    if not os.path.exists(csv_path):
        print("Summary report not found. Please run scoring.py first.")
        return

    df = pd.read_csv(csv_path)
    for c in NUMERIC_COLS:
        df[c] = pd.to_numeric(df[c], errors="coerce")

    os.makedirs("figures", exist_ok=True)

    # ---- Fig 1: MAPE (bar, log) ----
    _render_bar_metric(
        df, "MAPE Mean (%)", log_scale=True,
        title_base="Mean Absolute Percentage Error (MAPE)",
        ylabel="MAPE Mean (%) - Log Scale",
        stem_all="fig1_mape_comparison",
        stem_hosted="fig1a_mape_hosted",
        stem_local="fig1b_mape_local",
        fmt=".2f",
    )

    # ---- Fig 2: Latency vs MAPE (scatter, log-log) ----
    _render_scatter_metric(
        df,
        stem_all="fig2_latency_vs_mape",
        stem_hosted="fig2a_latency_vs_mape_hosted",
        stem_local="fig2b_latency_vs_mape_local",
    )

    # ---- Fig 3: Tool Accuracy (bar, linear) ----
    _render_bar_metric(
        df, "Tool Acc (%)", log_scale=False,
        title_base="Tool-Name & Parameter Selection Accuracy",
        ylabel="Tool Accuracy (%)",
        stem_all="fig3_tool_accuracy",
        stem_hosted="fig3a_tool_accuracy_hosted",
        stem_local="fig3b_tool_accuracy_local",
        fmt=".1f", ylim=(0, 110),
    )

    # ---- Fig 4: MAE (bar, log) ----
    _render_bar_metric(
        df, "MAE", log_scale=True,
        title_base="Mean Absolute Error (MAE)",
        ylabel="MAE - Log Scale",
        stem_all="fig4_mae_comparison",
        stem_hosted="fig4a_mae_hosted",
        stem_local="fig4b_mae_local",
        fmt=".3f",
    )


if __name__ == "__main__":
    main()