# regenerate_figures.py — 用当前冻结口径(summary_report.csv)重画 fig1-fig4
# 说明：原 figures/fig1..fig4 生成于 11-10，早于 11-11 的评分规则修订与 Macro 重评，
# 画的是"仅工具名正确"的旧 Tool Accuracy，且图1 为 mean MAPE。此脚本按 median 重画。
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eval_results", "summary_report.csv")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures")
os.makedirs(OUT, exist_ok=True)

MODEL_ORDER = ["DeepSeek-V3", "Doubao-2.1-lite", "Qwen3-1.7B", "Llama-3.2-3B"]
CATS = ["European", "American", "Hedging", "Macro"]
COLORS = {"DeepSeek-V3": "#2ecc71", "Doubao-2.1-lite": "#3498db",
          "Qwen3-1.7B": "#e74c3c", "Llama-3.2-3B": "#f1c40f"}

df = pd.read_csv(CSV)
for c in ["MAPE Median (%)", "MAPE Mean (%)", "MAE", "Tool Acc (%)", "Latency (s)"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")


def grouped_bars(metric, title, ylabel, outfile, log=False, fmt="{:.2f}", suffix="", ylim=None):
    fig, ax = plt.subplots(figsize=(11.5, 5.6))
    n = len(MODEL_ORDER)
    w = 0.8 / n
    x = np.arange(len(CATS))
    for i, m in enumerate(MODEL_ORDER):
        vals = []
        for c in CATS:
            v = df[(df["Model"] == m) & (df["Category"] == c)][metric]
            vals.append(float(v.iloc[0]) if len(v) else np.nan)
        vals = np.array(vals, dtype=float)
        plot_vals = np.where((vals <= 0) & log, np.nan, vals)
        bars = ax.bar(x + (i - (n - 1) / 2) * w, plot_vals, w,
                      label=m, color=COLORS[m], edgecolor="black", linewidth=0.6)
        for b, v in zip(bars, vals):
            if not np.isfinite(v):
                continue
            h = b.get_height()
            if not np.isfinite(h):
                # 0 值在 log 轴无法显示，标注在轴底
                ax.annotate("0", (b.get_x() + b.get_width() / 2, ax.get_ylim()[0] if log else 0),
                            ha="center", va="bottom", fontsize=7.5, rotation=90)
                continue
            ax.annotate(fmt.format(v) + suffix,
                        (b.get_x() + b.get_width() / 2,
                         h * 1.08 if log else h + (1.2 if h < 3 else 0)),
                        ha="center", va="bottom", fontsize=7.5,
                        rotation=0 if (not log and h < 3) else 90)
    if log:
        ax.set_yscale("log")
        lo = np.nanmin([df[metric].min()]) if np.isfinite(df[metric].min()) else 1e-5
        hi = np.nanmax([df[metric].max()])
        ax.set_ylim(max(lo * 0.7, 1e-6), hi * 8)
    if ylim:
        ax.set_ylim(*ylim)
    ax.set_xticks(x)
    ax.set_xticklabels(CATS)
    ax.set_xlabel("Task Category", fontsize=11)
    ax.set_ylabel(ylabel, fontsize=11)
    ax.set_title(title, fontsize=13, fontweight="bold")
    ax.legend(title="Model", bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=9)
    ax.grid(axis="y", alpha=0.35)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, outfile), dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Saved:", outfile)


# Fig1: 中位 MAPE（与报告 Table 4 的 MAPE med. 一致）
grouped_bars("MAPE Median (%)",
             "Median MAPE (%) by Model and Category",
             "Median MAPE (%) - Log Scale",
             "fig1_mape_comparison.png", log=True, fmt="{:.4f}")

# Fig3: 工具准确率（工具名 + 严格参数匹配）
grouped_bars("Tool Acc (%)",
             "Tool Accuracy (%) - Correct Tool Name AND Correct Arguments",
             "Tool Accuracy (%)",
             "fig3_tool_accuracy.png", log=False, fmt="{:.1f}", suffix="%", ylim=(0, 112))

# Fig4: MAE
grouped_bars("MAE", "Mean Absolute Error (MAE) by Model and Category",
             "MAE - Log Scale", "fig4_mae_comparison.png", log=True, fmt="{:.4f}")

# Fig2: 延迟 vs 中位 MAPE 散点（颜色=模型，形状=类别；图例放入独立侧栏，避免裁切）
from matplotlib.lines import Line2D

fig = plt.figure(figsize=(11.6, 5.4))
gs = fig.add_gridspec(1, 2, width_ratios=[3.5, 1.0], wspace=0.02)
ax = fig.add_subplot(gs[0])
axl = fig.add_subplot(gs[1])
axl.axis("off")

markers = {"European": "o", "American": "X", "Hedging": "s", "Macro": "P"}
for _, row in df.iterrows():
    mape = row["MAPE Median (%)"]
    lat = row["Latency (s)"]
    if not np.isfinite(mape) or not np.isfinite(lat):
        continue
    ax.scatter(lat, max(mape, 1e-5), s=140, color=COLORS[row["Model"]],
               marker=markers[row["Category"]], alpha=0.9, zorder=3)

ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlabel("Mean Latency per Task (s, log scale)", fontsize=10.5)
ax.set_ylabel("Median MAPE (%) - Log Scale", fontsize=10.5)
ax.set_title("Efficiency vs. Accuracy - Latency versus Median MAPE", fontsize=12.5, fontweight="bold")
ax.grid(alpha=0.35)

model_handles = [Line2D([0], [0], marker="o", color="none", markerfacecolor=COLORS[m],
                        markeredgecolor=COLORS[m], markersize=9, label=m) for m in MODEL_ORDER]
cat_handles = [Line2D([0], [0], marker=markers[c], color="black", linestyle="none",
                      markersize=8, label=c) for c in CATS]
leg1 = axl.legend(handles=model_handles, title="Model", loc="upper left", fontsize=9,
                  title_fontsize=10, frameon=False, borderaxespad=0.0)
axl.add_artist(leg1)
axl.legend(handles=cat_handles, title="Category", loc="center left", fontsize=9,
           title_fontsize=10, frameon=False, borderaxespad=0.0)

fig.savefig(os.path.join(OUT, "fig2_latency_vs_mape.png"), dpi=300, bbox_inches="tight")
plt.close(fig)
print("Saved: fig2_latency_vs_mape.png")
