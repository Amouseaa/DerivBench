# plot_distraction.py
"""
Plot the distractor sub-suite results.
Two figures:
  fig1: MAPE by distractor type (log scale, grouped bar)
  fig2: Tool Accuracy by distractor type
"""
import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

BASE_OUT = "eval_results/hosted_model_performance_with_distraction"
CSV = os.path.join(BASE_OUT, "summary_distraction_by_type.csv")
FIG_DIR = os.path.join(BASE_OUT, "figures")

sns.set_theme(style="whitegrid")
plt.rcParams["font.sans-serif"] = ["Arial"]
plt.rcParams["axes.unicode_minus"] = False

PALETTE = {"DeepSeek-V3": "#2ecc71", "Doubao-2.1-lite": "#3498db"}


def main():
    if not os.path.exists(CSV):
        print(f"{CSV} not found. Run scoring_distraction.py first.")
        return

    df = pd.read_csv(CSV)
    df["MAPE Mean (%)"] = pd.to_numeric(df["MAPE Mean (%)"], errors="coerce")
    df["Tool Acc (%)"] = pd.to_numeric(df["Tool Acc (%)"], errors="coerce")

    os.makedirs(FIG_DIR, exist_ok=True)

    # ----------------- 图 1：MAPE -----------------
    plt.figure(figsize=(12, 6))
    plot_df = df.dropna(subset=["MAPE Mean (%)"]).copy()
    plot_df["label"] = plot_df["Category"] + " / " + plot_df["Distractor_type"]

    g = sns.barplot(
        data=plot_df, x="label", y="MAPE Mean (%)", hue="Model",
        palette=PALETTE, edgecolor="black",
    )
    plt.yscale("log")
    plt.title("MAPE by Distractor Type (Hosted Models)", fontsize=15, fontweight="bold")
    plt.ylabel("MAPE Mean (%) - Log Scale", fontsize=12)
    plt.xlabel("Category / Distractor Type", fontsize=11)
    plt.xticks(rotation=35, ha="right", fontsize=9)
    plt.legend(title="Model", bbox_to_anchor=(1.02, 1), loc="upper left")

    for p in g.patches:
        h = p.get_height()
        if h and h > 0:
            g.annotate(f"{h:.2f}%",
                       (p.get_x() + p.get_width() / 2, h),
                       ha="center", va="bottom", fontsize=8, rotation=45)

    plt.tight_layout()
    out1 = os.path.join(FIG_DIR, "fig1_mape_by_distractor.png")
    plt.savefig(out1, dpi=300)
    print(f"Saved: {out1}")
    plt.close()

    # ----------------- 图 2：Tool Accuracy -----------------
    plt.figure(figsize=(12, 6))
    g = sns.barplot(
        data=plot_df, x="label", y="Tool Acc (%)", hue="Model",
        palette=PALETTE, edgecolor="black",
    )
    plt.title("Tool-Name & Parameter Accuracy by Distractor Type (Hosted Models)",
              fontsize=15, fontweight="bold")
    plt.ylabel("Tool Accuracy (%)", fontsize=12)
    plt.xlabel("Category / Distractor Type", fontsize=11)
    plt.ylim(0, 110)
    plt.xticks(rotation=35, ha="right", fontsize=9)
    plt.legend(title="Model", bbox_to_anchor=(1.02, 1), loc="upper left")

    for p in g.patches:
        h = p.get_height()
        if h and h > 0:
            g.annotate(f"{h:.1f}%",
                       (p.get_x() + p.get_width() / 2, h),
                       ha="center", va="bottom", fontsize=9, fontweight="bold")

    plt.tight_layout()
    out2 = os.path.join(FIG_DIR, "fig2_tool_acc_by_distractor.png")
    plt.savefig(out2, dpi=300)
    print(f"Saved: {out2}")
    plt.close()


if __name__ == "__main__":
    main()