"""
Concurrent batch evaluation.
Runs the task suite through the harness for a given model, K repeats per task,
with resume support and rate-limit-safe concurrency.

Usage:
    python run_eval.py deepseek --k 5 --concurrency 5
    python run_eval.py  # 进入交互菜单
"""
import argparse
import json
import os
import re
import sys
import time
import getpass
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

from harness import run_task


# ============================================================
# 模型配置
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
    "qwen": {
        "base_url": "http://localhost:11434/v1",
        "model": "qwen3:1.7b", 
        "api_key_env": None,
    },
    "llama": {
        "base_url": "http://localhost:11434/v1",
        "model": "llama3.2:3b",
        "api_key_env": None,
    },
}

# ============================================================
# 工具函数
# ============================================================
def extract_number(text):
    if not text:
        return None
        
    # 1. 优先寻找官方标记
    m = re.search(r"ANSWER\s*:\s*([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)", text)
    if m:
        return float(m.group(1))
        
    # 2. 寻找特定的宏观差值表达 (针对没写 ANSWER 的兜底)
    patterns = [
    r"[Cc]hange\s*(?:is|was|of)?\s*[:=]?\s*([-+]?\d+(?:\.\d+)?)",
    r"[Dd]ifference\s*(?:is|was|of)?\s*[:=]?\s*([-+]?\d+(?:\.\d+)?)",
    r"([-+]?\d+(?:\.\d+)?)\s*per option",
    r"pnl_std\s*(?:is|=|:)?\s*([-+]?\d+(?:\.\d+)?)",         # ← 新增
    r"[Tt]heta\s*(?:is|=|:)?\s*([-+]?\d+(?:\.\d+)?)",        # ← 新增
    ]
    
    for p in patterns:
        m = re.search(p, text)
        if m:
            return float(m.group(1))

    # 3. 最原始的兜底：去掉 markdown 和特定短语，抓最后一个数字
    text = re.sub(r"[*_`]", "", text)
    text = re.sub(r"rounded to \d+ decimal places?", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\b\d+ decimal places?\b", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\b\d+\s*(?:d\.?p\.?|decimal)\b", "", text, flags=re.IGNORECASE)
    matches = re.findall(r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", text)
    if not matches:
        return None
    nums = [float(m) for m in matches]
    return nums[-1]

def extract_used_tools(transcript):
    tools = []
    for turn in transcript.get("turns", []):
        for tc in turn.get("tool_calls", []):
            tools.append(tc.get("name"))
    return tools

# ============================================================
# 单次运行
# ============================================================
def run_single(cfg, task, run_idx, output_dir, verbose=True):
    task_id = task["task_id"]
    out_file = os.path.join(output_dir, f"{task_id}_run{run_idx}.json")

    if os.path.exists(out_file):
        return ("skipped", task_id, run_idx)

    try:
        transcript = run_task(
            task_prompt=task["prompt"],
            model=cfg["model"],
            api_key=cfg["api_key"],
            base_url=cfg["base_url"],
            task_id=task_id,
        )
    except Exception as e:
        err_record = {
            "task_id": task_id,
            "run_index": run_idx,
            "error": str(e),
            "error_type": type(e).__name__,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        with open(out_file, "w") as f:
            json.dump(err_record, f, indent=2)
        if verbose:
            print(f"  ✗ {task_id} run{run_idx} FAILED: {type(e).__name__}: {e}")
        return ("failed", task_id, run_idx)

    if not transcript.get("success", False):
        if os.path.exists(out_file):
            os.remove(out_file)
        if verbose:
            err = transcript.get("turns", [{}])[0].get("error", "unknown error")
            print(f"  ✗ {task_id} run{run_idx} SILENT FAIL: {err[:100]}")
        return ("failed", task_id, run_idx)

    parsed = extract_number(transcript.get("final_answer") or "")
    gt = task.get("ground_truth_value")
    used_tools = extract_used_tools(transcript)
    expected_tool = task.get("expected_tool")
    tool_correct = (used_tools[0] == expected_tool) if (used_tools and expected_tool) else None

    mape = None
    if parsed is not None and gt is not None and gt != 0:
        mape = abs(parsed - gt) / abs(gt) * 100.0

    transcript["parsed_answer"] = parsed
    transcript["ground_truth"] = gt
    transcript["mape_percent"] = mape
    transcript["category"] = task["category"]
    transcript["subcategory"] = task.get("subcategory")
    transcript["expected_tool"] = expected_tool
    transcript["used_tools"] = used_tools
    transcript["tool_correct"] = tool_correct
    transcript["run_index"] = run_idx
    transcript["task_prompt"] = task["prompt"]

    with open(out_file, "w") as f:
        json.dump(transcript, f, indent=2, ensure_ascii=False)

    if verbose:
        status = "✓" if mape is not None and mape < 1 else "~"
        tool_icon = "🔧" if tool_correct else ("❌" if tool_correct is False else "?")
        print(f"  {status} {task_id} run{run_idx} {tool_icon} mape={mape:.4f}%" if mape is not None
              else f"  {status} {task_id} run{run_idx} {tool_icon} mape=N/A")

    return ("ok", task_id, run_idx)


# ============================================================
# 主入口
# ============================================================
def main():
    parser = argparse.ArgumentParser()
    # 把 model 改为可选参数 (nargs='?')，不加的话进入菜单
    parser.add_argument("model", nargs='?', choices=list(MODEL_CONFIGS.keys()), help="Which model to evaluate")
    parser.add_argument("--k", type=int, default=5, help="Repeats per task (default 5)")
    parser.add_argument("--concurrency", type=int, default=5, help="Parallel workers (default 5)")
    parser.add_argument("--tasks", default="data/frozen/tasks_full.json", help="Path to task suite JSON")
    parser.add_argument("--limit", type=int, default=None, help="Only run first N tasks (for smoke tests)")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    # ---- 交互式菜单逻辑 ----
    if not args.model:
        available_models = list(MODEL_CONFIGS.keys())
        print("Please select a model to evaluate:")
        for idx, m in enumerate(available_models, 1):
            print(f"  {idx}. {m}")
        
        while True:
            try:
                choice = input("\nEnter the number of your choice: ")
                args.model = available_models[int(choice) - 1]
                break
            except (ValueError, IndexError):
                print("Invalid input. Please enter a valid number.")
    
    # 👇 新增：如果是本地模型，强制将并发调整为 1
    if args.model in ["qwen", "llama"] and args.concurrency > 1:
        #print(f"检测到本地模型 {args.model}，为防止跑崩，自动将并发调整为 1。")
        args.concurrency = 1

    # 新增：如果是本地模型，且没在命令行强行指定 k，自动降级为 3
    if args.model in ["qwen", "llama"] and args.k == 5:
        #print(f"检测到本地模型 {args.model}，为防内存溢出，自动将 k 调整为 3。")
        args.k = 3

    # ---- 安全获取 API Key ----
    cfg = MODEL_CONFIGS[args.model].copy()
    if cfg.get("api_key_env"):
        api_key = os.environ.get(cfg["api_key_env"])
        if not api_key:
            print(f"\n[!] Environment variable {cfg['api_key_env']} is not set.")
            api_key = getpass.getpass(f"Please enter your {args.model.upper()} API Key (input will be hidden): ")
            if not api_key:
                raise ValueError("API Key is required to proceed.")
        cfg["api_key"] = api_key
    else:
        cfg["api_key"] = "ollama"

    # 加载任务
    with open(args.tasks) as f:
        tasks = json.load(f)
    if args.limit:
        tasks = tasks[:args.limit]

    output_dir = os.path.join("eval_results", args.model)
    os.makedirs(output_dir, exist_ok=True)
    jobs = [(task, r) for task in tasks for r in range(args.k)]

    print("=" * 70)
    print(f"DerivBench evaluation")
    print(f"  Model:         {cfg['model']}")
    print(f"  Base URL:      {cfg['base_url']}")
    print(f"  Tasks:         {len(tasks)}")
    print(f"  Runs/task:     {args.k}")
    print(f"  Total calls:   {len(jobs)}")
    print(f"  Concurrency:   {args.concurrency}")
    print(f"  Output dir:    {output_dir}")
    print("=" * 70)

    t0 = time.time()
    counts = {"ok": 0, "failed": 0, "skipped": 0}

    with ThreadPoolExecutor(max_workers=args.concurrency) as executor:
        futures = {
            executor.submit(run_single, cfg, task, r, output_dir, not args.quiet): (task["task_id"], r)
            for task, r in jobs
        }
        for i, fut in enumerate(as_completed(futures), 1):
            try:
                status, task_id, run_idx = fut.result()
                counts[status] += 1
            except Exception as e:
                counts["failed"] += 1
                if not args.quiet:
                    print(f"  !! worker error: {e}")

            if i % 50 == 0 or i == len(jobs):
                elapsed = time.time() - t0
                rate = i / elapsed if elapsed > 0 else 0
                eta = (len(jobs) - i) / rate if rate > 0 else 0
                print(f"\n--- Progress {i}/{len(jobs)} | "
                      f"ok={counts['ok']} failed={counts['failed']} skipped={counts['skipped']} | "
                      f"elapsed={elapsed:.0f}s | ETA={eta:.0f}s ---\n")

    elapsed = time.time() - t0
    print("=" * 70)
    print(f"Done in {elapsed:.1f}s")
    print(f"  ✓ ok:      {counts['ok']}")
    print(f"  ✗ failed:  {counts['failed']}")
    print(f"  - skipped: {counts['skipped']}")
    print(f"Results saved in: {output_dir}")
    print("=" * 70)
    print(f"\nNext: run `python scoring.py` to aggregate metrics.")

if __name__ == "__main__":
    main()