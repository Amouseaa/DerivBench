#this file is solely for verifying the results from k=3 is as plausible as k=5.
import pandas as pd
import glob, json

# 我们要对比 DeepSeek 和 豆包 这两个云端模型
models = ["deepseek", "doubao"]

for model in models:
    files = glob.glob(f"eval_results/{model}/*.json")
    records = []
    for f in files:
        with open(f) as fp:
            d = json.load(fp)
            # 只取有有效误差的数据
            if d.get("mape_percent") is not None and d["mape_percent"] <= 100:
                records.append({"run": d.get("run_index"), "mape": d["mape_percent"]})
    
    df = pd.DataFrame(records)
    
    if not df.empty:
        # 算 k=5 的总平均（所有跑过的次数）
        k5_mean = df["mape"].mean()
        # 算 k=3 的总平均（只保留第 0, 1, 2 次运行）
        k3_mean = df[df["run"] < 3]["mape"].mean()
        
        print(f"=== {model.capitalize()} ===")
        print(f"k=5 (全部 5 次) 平均 MAPE: {k5_mean:.4f}%")
        print(f"k=3 (仅前 3 次) 平均 MAPE: {k3_mean:.4f}%")
        print(f"差异: {abs(k5_mean - k3_mean):.4f}%\n")

#发现豆包在k=3 & k=5 表现差异稍大：
# 豆包到底在哪道题上发生了波动
import pandas as pd, glob, json
files = glob.glob("eval_results/doubao/*.json")
records = [{"task": d["task_id"], "run": d["run_index"], "mape": d["mape_percent"]} for f in files for d in [json.load(open(f))] if d.get("mape_percent") is not None]
df = pd.DataFrame(records)
print(df.groupby("task")["mape"].agg(["count", "mean", "std"]).sort_values("std", ascending=False).head(5))