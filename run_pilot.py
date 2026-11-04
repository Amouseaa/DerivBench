# run_pilot.py
"""
Pilot test runner.
Runs all pilot tasks through the harness for a given model,
extracts the numeric answer, and computes MAPE against ground truth.
"""

import json
import os
import re
import sys
from datetime import datetime

from harness import run_task
from tools import bs_price, bs_delta, american_pricer


# ============================================================
# 模型配置表（后续扩展其他模型时只需加一行）
# ============================================================
MODEL_CONFIGS = {
    "deepseek": {
        "base_url": "https://api.deepseek.com",
        "model": "deepseek-chat",
        "api_key_env": "DEEPSEEK_API_KEY",
    },
    "doubao": {
        "base_url": "https://ark.cn-beijing.volces.com/api/v3",
        "model": "doubao-seed-2-1-lite-260915",
        "api_key_env": "DOUBAO_API_KEY",
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "model": "gemini-3.5-flash-lite",
        "api_key_env": "GEMINI_API_KEY",
    },
    "qwen": {
        "base_url": "http://localhost:11434/v1",
        "model": "qwen3:8b",
        "api_key_env": None,
    },
    "llama": {
        "base_url": "http://localhost:11434/v1",
        "model": "llama3.1:8b",
        "api_key_env": None,
    },
}



# ============================================================
# Ground-truth 计算器
# ============================================================

def compute_macro_delta(S, K, T, sigma, r_old, r_new, option_type):
    """Price change due to a rate move (for the macro task)."""
    old_price = bs_price(S, K, T, r_old, sigma, option_type)
    new_price = bs_price(S, K, T, r_new, sigma, option_type)
    return new_price - old_price


GT_FUNCTIONS = {
    "bs_price": bs_price,
    "bs_delta": bs_delta,
    "american_pricer": american_pricer,
    "compute_macro_delta": compute_macro_delta,
}


# ============================================================
# 从 LLM 的最终答案里提取数字
# ============================================================

def extract_number(text):
    """
    Extract the numeric answer from a text response.
    Robust against trailing phrases like '(rounded to 4 decimal places)'.
    """
    if not text:
        return None

    # 1. 优先匹配显式的 ANSWER: <number> 标记（如果以后加强 prompt 的话）
    m = re.search(r"ANSWER\s*:\s*([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)", text)
    if m:
        return float(m.group(1))

    # 2. 清掉 markdown
    text = re.sub(r"[*_`]", "", text)

    # 3. 删掉所有 'rounded to N decimal places' / 'N decimal places' 这类短语
    #    （否则里面的 N 会被当成答案）
    text = re.sub(r"rounded to \d+ decimal places?", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\b\d+ decimal places?\b", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\b\d+\s*(?:d\.?p\.?|decimal)\b", "", text, flags=re.IGNORECASE)

    # 4. 抓所有数字
    matches = re.findall(r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", text)
    if not matches:
        return None

    nums = [float(m) for m in matches]
    # 5. 取“最后一个”数字（final answer 通常在结尾）
    return nums[-1]


# ============================================================
# 主运行器
# ============================================================

def run_pilot(model_name="deepseek", tasks_path="pilot_tasks.json"):
    if model_name not in MODEL_CONFIGS:
        raise ValueError(f"Unknown model: {model_name}. "
                         f"Choose from {list(MODEL_CONFIGS.keys())}")

    cfg = MODEL_CONFIGS[model_name].copy()
    if cfg["api_key_env"] is not None:
        cfg["api_key"] = os.environ.get(cfg["api_key_env"], "")
        if not cfg["api_key"]:
            raise ValueError(
                f"API key for '{model_name}' not set. "
                f"Please run: export {cfg['api_key_env']}=\"your-key\""
            )
    else:
        cfg["api_key"] = "ollama"  # Ollama 不需要 key

    # 1. 加载任务
    with open(tasks_path, "r") as f:
        tasks = json.load(f)
    print(f"Loaded {len(tasks)} tasks from {tasks_path}")
    print(f"Model: {model_name} ({cfg['model']})")
    print("=" * 70)

    # 2. 逐题运行
    all_results = []
    for i, task in enumerate(tasks, 1):
        # 计算 ground truth
        gt_fn = GT_FUNCTIONS[task["ground_truth_fn"]]
        gt_value = gt_fn(**task["ground_truth_args"])

        print(f"\n[{i}/{len(tasks)}] {task['task_id']} ({task['category']})")
        print(f"  Ground truth: {gt_value:.6f}")

        # 跑 agent
        transcript = run_task(
            task_prompt=task["prompt"],
            model=cfg["model"],
            api_key=cfg["api_key"],
            base_url=cfg["base_url"],
            task_id=task["task_id"],
        )

        # 提取答案
        final_text = transcript.get("final_answer") or ""
        parsed = extract_number(final_text)

        # 计算指标
        if parsed is not None and gt_value != 0:
            mape = abs(parsed - gt_value) / abs(gt_value) * 100.0
        else:
            mape = None

        # 记录
        transcript["ground_truth"] = gt_value
        transcript["parsed_answer"] = parsed
        transcript["mape_percent"] = mape
        transcript["category"] = task["category"]
        transcript["expected_tool"] = task["ground_truth_fn"]
        all_results.append(transcript)

        if parsed is not None:
            print(f"  Agent answer: {parsed}")
            print(f"  MAPE: {mape:.4f}%")
        else:
            print(f"  Agent answer: (could not parse from '{final_text[:80]}...')")
            print(f"  MAPE: N/A")
        print(f"  Turns: {transcript['total_turns']}, "
              f"Time: {transcript['elapsed_seconds']}s, "
              f"Success: {transcript['success']}")

    # 3. 保存
    os.makedirs("pilot_results", exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = f"pilot_results/{model_name}_pilot_{timestamp}.json"
    with open(out_path, "w") as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)

    # 4. 汇总
    print("\n" + "=" * 70)
    print(f"Summary for {model_name}")
    print("=" * 70)
    valid_mapes = [r["mape_percent"] for r in all_results if r["mape_percent"] is not None]
    n_success = sum(1 for r in all_results if r["success"])
    if valid_mapes:
        print(f"  Success rate:      {n_success}/{len(all_results)}")
        print(f"  Mean MAPE:         {sum(valid_mapes)/len(valid_mapes):.4f}%")
        print(f"  Max MAPE:          {max(valid_mapes):.4f}%")
    print(f"  Results saved to:  {out_path}")

    return all_results


# ============================================================
# CLI 入口
# ============================================================

if __name__ == "__main__":
    model = sys.argv[1] if len(sys.argv) > 1 else "deepseek"
    run_pilot(model_name=model)