# plot_results.py
"""
Visualize DerivBench Evaluation Results.
Reads summary_report.csv and generates publication-quality charts.
"""
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os

# 设置图表风格
sns.set_theme(style="whitegrid")
plt.rcParams['font.sans-serif'] = ['Arial'] # 避免中文乱码
plt.rcParams['axes.unicode_minus'] = False

def main():
    csv_path = "eval_results/summary_report.csv"
    if not os.path.exists(csv_path):
        print("Summary report not found. Please run scoring.py first.")
        return

    df = pd.read_csv(csv_path)

    # 创建保存图表的文件夹
    os.makedirs("figures", exist_ok=True)

    # ============================================================
    # 图 1：各模型在各任务类别下的 MAPE (对数坐标轴)
    # ============================================================
    plt.figure(figsize=(12, 6))
    
    g = sns.barplot(
        data=df, x="Category", y="Mean MAPE (%)", hue="Model",
        palette=["#2ecc71", "#3498db", "#f1c40f", "#e74c3c"], # 绿，蓝，黄，红
        edgecolor="black"
    )
    
    plt.yscale("log") # 开启对数坐标
    plt.title("Mean Absolute Percentage Error (MAPE) by Category", fontsize=16, fontweight='bold')
    plt.ylabel("Mean MAPE (%) - Log Scale", fontsize=12)
    plt.xlabel("Task Category", fontsize=12)
    plt.legend(title="Model", bbox_to_anchor=(1.05, 1), loc='upper left')
    
    for p in g.patches:
        if p.get_height() > 0:
            g.annotate(f"{p.get_height():.2f}%", 
                       (p.get_x() + p.get_width() / 2., p.get_height()), 
                       ha='center', va='bottom', fontsize=8, rotation=45)

    plt.tight_layout()
    plt.savefig("figures/fig1_mape_comparison.png", dpi=300)
    print("Saved: figures/fig1_mape_comparison.png")


    # ============================================================
    # 图 2：延迟 (Latency) vs. 误差 (MAPE) 的权衡散点图
    # ============================================================
    plt.figure(figsize=(10, 6))
    
    sns.scatterplot(
        data=df, x="Latency (s)", y="Mean MAPE (%)", hue="Model", 
        style="Category", s=150, palette=["#2ecc71", "#3498db", "#f1c40f", "#e74c3c"]
    )
    
    plt.yscale("log")
    plt.title("Efficiency vs. Accuracy Trade-off", fontsize=16, fontweight='bold')
    plt.xlabel("Mean Latency per Task (seconds)", fontsize=12)
    plt.ylabel("Mean MAPE (%) - Log Scale", fontsize=12)
    plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    
    plt.tight_layout()
    plt.savefig("figures/fig2_latency_vs_mape.png", dpi=300)
    print("Saved: figures/fig2_latency_vs_mape.png")


    # ============================================================
    # 图 3：Tool Accuracy (工具名 + 参数 准确率)
    # ============================================================
    plt.figure(figsize=(12, 6))
    
    # 这里不需要对数坐标，因为是百分比
    g = sns.barplot(
        data=df, x="Category", y="Tool Acc (%)", hue="Model",
        palette=["#2ecc71", "#3498db", "#f1c40f", "#e74c3c"],
        edgecolor="black"
    )
    
    plt.title("Tool-Name & Parameter Selection Accuracy by Category", fontsize=16, fontweight='bold')
    plt.ylabel("Tool Accuracy (%)", fontsize=12)
    plt.xlabel("Task Category", fontsize=12)
    plt.ylim(0, 110) # Y轴留出空间放数字标签
    plt.legend(title="Model", bbox_to_anchor=(1.05, 1), loc='upper left')
    
    # 在柱子上标出具体数字
    for p in g.patches:
        if p.get_height() > 0:
            g.annotate(f"{p.get_height():.1f}%", 
                       (p.get_x() + p.get_width() / 2., p.get_height()), 
                       ha='center', va='bottom', fontsize=10, fontweight='bold')

    plt.tight_layout()
    plt.savefig("figures/fig3_tool_accuracy.png", dpi=300)
    print("Saved: figures/fig3_tool_accuracy.png")

    # ============================================================
    # 图 4：各模型在各任务类别下的 MAE (绝对误差)
    # ============================================================
    plt.figure(figsize=(12, 6))
    
    # 由于不同任务的绝对误差量级差距很大（期权价格误差可能是几块钱，希腊字母误差可能是 0.001），依然使用对数坐标
    g = sns.barplot(
        data=df, x="Category", y="Mean MAE", hue="Model",
        palette=["#2ecc71", "#3498db", "#f1c40f", "#e74c3c"],
        edgecolor="black"
    )
    
    plt.yscale("log")
    plt.title("Mean Absolute Error (MAE) by Category", fontsize=16, fontweight='bold')
    plt.ylabel("Mean MAE - Log Scale", fontsize=12)
    plt.xlabel("Task Category", fontsize=12)
    plt.legend(title="Model", bbox_to_anchor=(1.05, 1), loc='upper left')
    
    # 在柱子上标出具体数字（保留科学计数法或小数）
    for p in g.patches:
        if p.get_height() > 0:
            g.annotate(f"{p.get_height():.3f}", 
                       (p.get_x() + p.get_width() / 2., p.get_height()), 
                       ha='center', va='bottom', fontsize=8, rotation=45)

    plt.tight_layout()
    plt.savefig("figures/fig4_mae_comparison.png", dpi=300)
    print("Saved: figures/fig4_mae_comparison.png")

if __name__ == "__main__":
    main()